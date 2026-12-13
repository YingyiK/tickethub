"""Event browsing (anyone) and ticket purchase / refund requests (role User)."""
from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render

from .. import auth, db
from ..auth import require_role
from ..validate import Form

PAY_METHODS = ['Credit Card', 'Debit Card', 'PayPal']
MAX_SEATS_PER_ORDER = 10

# A seat counts as held only while a SEAT_HOLD on it has not expired yet.
SEAT_STATE_SQL = """
    CASE
      WHEN I.SeatStatus = 'Sold' THEN 'Sold'
      WHEN EXISTS (SELECT 1 FROM SEAT_HOLD H
                    WHERE H.EventID = I.EventID AND H.SeatID = I.SeatID
                      AND H.ExpiresAt > NOW()) THEN 'Held'
      ELSE 'Available'
    END
"""


def home(request):
    """List events, with search by name, category, city and time."""
    q = (request.GET.get('q') or '').strip()
    category = (request.GET.get('category') or '').strip()
    city = (request.GET.get('city') or '').strip()
    when = request.GET.get('when') or 'upcoming'

    where = ["E.Status IN ('Scheduled', 'Completed', 'Cancelled')"]
    params = []
    if q:
        where.append('E.EventName LIKE %s')
        params.append(f'%{q}%')
    if category:
        where.append('E.Category = %s')
        params.append(category)
    if city:
        where.append('V.City = %s')
        params.append(city)
    if when == 'upcoming':
        where.append("E.Status = 'Scheduled' AND E.StartTime > NOW()")

    events = db.query(f"""
        SELECT E.EventID, E.EventName, E.Category, E.StartTime, E.EndTime, E.Status,
               V.VenueName, V.City, V.State,
               (SELECT MIN(P.Price) FROM PRICED_FOR P WHERE P.EventID = E.EventID) AS MinPrice,
               (SELECT COUNT(*) FROM EVENT_SEAT_INVENTORY I
                 WHERE I.EventID = E.EventID AND I.SeatStatus <> 'Sold') AS SeatsLeft
          FROM EVENT E JOIN VENUE V ON V.VenueID = E.VenueID
         WHERE {' AND '.join(where)}
         ORDER BY E.StartTime""", params)

    return render(request, 'core/home.html', {
        'events': events,
        'categories': [r['Category'] for r in db.query(
            'SELECT DISTINCT Category FROM EVENT ORDER BY Category')],
        'cities': [r['City'] for r in db.query('SELECT DISTINCT City FROM VENUE ORDER BY City')],
        'f': {'q': q, 'category': category, 'city': city, 'when': when},
    })


def load_event(event_id):
    event = db.query_one("""
        SELECT E.*, V.VenueName, V.Street, V.City, V.State, V.ZipCode,
               O.CompanyName, A.Name AS OrganizerName,
               (E.StartTime > NOW()) AS IsFuture
          FROM EVENT E
          JOIN VENUE V     ON V.VenueID = E.VenueID
          JOIN ORGANIZER O ON O.AccountID = E.OrganizerID
          JOIN ACCOUNT A   ON A.AccountID = E.OrganizerID
         WHERE E.EventID = %s""", [event_id])
    if event is None:
        raise Http404('No such event')
    return event


def can_see(account, event):
    if event['Status'] in ('Scheduled', 'Completed', 'Cancelled'):
        return True
    if not account:
        return False
    return account['role'] == 'Admin' or account['id'] == event['OrganizerID']


def event_detail(request, event_id):
    event = load_event(event_id)
    account = auth.current(request)
    if not can_see(account, event):
        raise Http404('No such event')

    performers = db.query("""
        SELECT P.PerformerName, P.Genre, F.PerformanceOrder
          FROM FEATURES F JOIN PERFORMER P ON P.PerformerID = F.PerformerID
         WHERE F.EventID = %s ORDER BY F.PerformanceOrder""", [event_id])
    prices = db.query("""
        SELECT ZoneName, Price FROM PRICED_FOR WHERE EventID = %s ORDER BY Price DESC""",
        [event_id])
    seats = db.query(f"""
        SELECT S.SeatID, S.SectionName, S.RowNo, S.SeatNumber, S.ZoneName, P.Price,
               {SEAT_STATE_SQL} AS State
          FROM EVENT_SEAT_INVENTORY I
          JOIN SEAT S ON S.SeatID = I.SeatID
          LEFT JOIN PRICED_FOR P ON P.EventID = I.EventID AND P.ZoneName = S.ZoneName
         WHERE I.EventID = %s
         ORDER BY S.SectionName, S.RowNo, S.SeatNumber""", [event_id])
    stats = db.query_one("""
        SELECT SoldCnt, Revenue, fn_event_capacity(%s) AS Capacity
          FROM v_event_sales WHERE EventID = %s""", [event_id, event_id])

    on_sale = event['Status'] == 'Scheduled' and bool(event['IsFuture'])
    return render(request, 'core/event_detail.html', {
        'event': event, 'performers': performers, 'prices': prices, 'seats': seats,
        'stats': stats, 'on_sale': on_sale, 'pay_methods': PAY_METHODS,
        'can_buy': on_sale and account and account['role'] == 'User',
    })


@require_role('User')
def buy(request, event_id):
    """Create ORDERS + TICKET rows + PAYMENT for the chosen seats in one transaction.

    The app deliberately does not re-check whether a seat is already sold:
    trg_ticket_before_insert enforces that, and its error is shown to the user
    (for example when the same seat was bought in another tab).
    """
    if request.method != 'POST':
        return redirect('event_detail', event_id=event_id)
    event = load_event(event_id)
    back = redirect('event_detail', event_id=event_id)

    form = Form(request.POST)
    method = form.choice('method', 'Payment method', PAY_METHODS)
    raw_ids = request.POST.getlist('seat')
    try:
        seat_ids = sorted({int(s) for s in raw_ids})
    except ValueError:
        seat_ids = []
        form.add('The seat selection is not valid.')
    if form.ok and not seat_ids:
        form.add('Choose at least one seat.')
    if len(seat_ids) > MAX_SEATS_PER_ORDER:
        form.add(f'You can buy at most {MAX_SEATS_PER_ORDER} seats in one order.')
    if event['Status'] != 'Scheduled' or not event['IsFuture']:
        form.add('Tickets for this event are not on sale.')
    if not form.ok:
        for error in form.errors:
            messages.error(request, error)
        return back

    user_id = request.account['id']
    marks = ', '.join(['%s'] * len(seat_ids))
    try:
        with transaction.atomic():
            # Lock the chosen inventory rows so two buyers cannot interleave.
            seats = db.query(f"""
                SELECT S.SeatID, S.SectionName, S.RowNo, S.SeatNumber, P.Price,
                       EXISTS (SELECT 1 FROM SEAT_HOLD H
                                WHERE H.EventID = I.EventID AND H.SeatID = I.SeatID
                                  AND H.ExpiresAt > NOW()
                                  AND (H.UserID IS NULL OR H.UserID <> %s)) AS HeldByOther
                  FROM EVENT_SEAT_INVENTORY I
                  JOIN SEAT S ON S.SeatID = I.SeatID
                  LEFT JOIN PRICED_FOR P ON P.EventID = I.EventID AND P.ZoneName = S.ZoneName
                 WHERE I.EventID = %s AND I.SeatID IN ({marks})
                 FOR UPDATE""", [user_id, event_id, *seat_ids])
            if len(seats) != len(seat_ids):
                raise ValueError('One of the chosen seats does not belong to this event.')
            for s in seats:
                label = f"{s['SectionName']} row {s['RowNo']} seat {s['SeatNumber']}"
                if s['HeldByOther']:
                    raise ValueError(f'{label} is on hold by another customer right now.')
                if s['Price'] is None:
                    raise ValueError(f'{label} has no price set yet.')

            _, order_id = db.execute(
                'INSERT INTO ORDERS (EventID, UserID) VALUES (%s, %s)', [event_id, user_id])
            for s in seats:
                db.execute("""INSERT INTO TICKET (TicketPrice, EventID, SeatID, OrderID)
                              VALUES (%s, %s, %s, %s)""",
                           [s['Price'], event_id, s['SeatID'], order_id])
            total = sum(s['Price'] for s in seats)
            db.execute("""INSERT INTO PAYMENT (Amount, Method, PayStatus, PaidAt, OrderID)
                          VALUES (%s, %s, 'Completed', NOW(), %s)""", [total, method, order_id])
    except ValueError as exc:
        messages.error(request, str(exc))
        return back
    except db.DatabaseError as exc:
        messages.error(request, 'Purchase failed. ' + db.friendly_error(exc))
        return back

    messages.success(request, f'Order #{order_id} is paid: {len(seats)} ticket(s), ${total}.')
    return redirect('my_tickets')


@require_role('User')
def my_tickets(request):
    user_id = request.account['id']
    orders = db.query("""
        SELECT O.OrderID, O.OrderTime, O.OrderStatus, E.EventID, E.EventName, E.StartTime,
               E.Status AS EventStatus, (E.StartTime > NOW()) AS IsFuture,
               P.Amount, P.Method,
               (SELECT R.RefundStatus FROM REFUND R WHERE R.OrderID = O.OrderID
                 ORDER BY R.RequestedAt DESC, R.RefundID DESC LIMIT 1) AS RefundStatus
          FROM ORDERS O
          JOIN EVENT E        ON E.EventID = O.EventID
          LEFT JOIN PAYMENT P ON P.OrderID = O.OrderID
         WHERE O.UserID = %s
         ORDER BY O.OrderTime DESC""", [user_id])
    tickets = db.query("""
        SELECT T.OrderID, T.TicketID, T.TicketPrice, T.TicketStatus,
               S.SectionName, S.RowNo, S.SeatNumber, S.ZoneName
          FROM TICKET T
          JOIN ORDERS O ON O.OrderID = T.OrderID
          JOIN SEAT S   ON S.SeatID = T.SeatID
         WHERE O.UserID = %s
         ORDER BY S.SectionName, S.RowNo, S.SeatNumber""", [user_id])
    by_order = {}
    for t in tickets:
        by_order.setdefault(t['OrderID'], []).append(t)
    for o in orders:
        o['tickets'] = by_order.get(o['OrderID'], [])
        o['can_refund'] = (o['OrderStatus'] == 'Paid' and o['EventStatus'] == 'Scheduled'
                           and o['IsFuture'] and o['RefundStatus'] != 'Pending')
    return render(request, 'core/my_tickets.html', {'orders': orders})


@require_role('User')
def request_refund(request, order_id):
    if request.method != 'POST':
        return redirect('my_tickets')
    order = db.query_one("""
        SELECT O.OrderStatus, E.Status AS EventStatus, (E.StartTime > NOW()) AS IsFuture,
               P.Amount,
               (SELECT COUNT(*) FROM REFUND R
                 WHERE R.OrderID = O.OrderID AND R.RefundStatus = 'Pending') AS PendingCnt
          FROM ORDERS O
          JOIN EVENT E        ON E.EventID = O.EventID
          LEFT JOIN PAYMENT P ON P.OrderID = O.OrderID
         WHERE O.OrderID = %s AND O.UserID = %s""", [order_id, request.account['id']])
    if order is None:
        messages.error(request, 'That order is not yours.')
    elif order['OrderStatus'] != 'Paid':
        messages.error(request, 'This order is already refunded.')
    elif order['EventStatus'] != 'Scheduled' or not order['IsFuture']:
        messages.error(request, 'Refunds can only be requested before a scheduled event starts.')
    elif order['PendingCnt']:
        messages.error(request, 'A refund request for this order is already waiting for review.')
    else:
        try:
            db.execute("""INSERT INTO REFUND (RefundType, RefundAmount, OrderID)
                          VALUES ('Customer', %s, %s)""", [order['Amount'] or 0, order_id])
        except db.DatabaseError as exc:
            messages.error(request, db.friendly_error(exc))
        else:
            messages.success(request, f'Refund requested for order #{order_id}. '
                                      'An admin will review it.')
    return redirect('my_tickets')
