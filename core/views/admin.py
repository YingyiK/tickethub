"""Admin pages: review queue (events, refunds, cancellations, organizers) and
venue management (venues, sections, price zones, seats)."""
import re

from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render

from .. import db
from ..auth import require_role
from ..validate import Form

ZIP_RE = re.compile(r'^\d{5}(-\d{4})?$')


# ---------------------------------------------------------------- review queue

@require_role('Admin')
def review(request):
    events = db.query("""
        SELECT E.EventID, E.EventName, E.Category, E.StartTime, E.SubmittedAt,
               V.VenueName, O.CompanyName,
               (SELECT COUNT(*) FROM PRICE_ZONE Z WHERE Z.VenueID = E.VenueID) AS ZoneCnt,
               (SELECT COUNT(*) FROM PRICED_FOR P WHERE P.EventID = E.EventID) AS PricedCnt,
               fn_event_capacity(E.EventID) AS Capacity
          FROM EVENT E
          JOIN VENUE V     ON V.VenueID = E.VenueID
          JOIN ORGANIZER O ON O.AccountID = E.OrganizerID
         WHERE E.Status = 'Pending'
         ORDER BY E.SubmittedAt""")
    refunds = db.query("""
        SELECT R.RefundID, R.RefundAmount, R.RequestedAt, O.OrderID, O.OrderStatus,
               E.EventName, A.Name AS Customer
          FROM REFUND R
          JOIN ORDERS O  ON O.OrderID = R.OrderID
          JOIN EVENT E   ON E.EventID = O.EventID
          LEFT JOIN ACCOUNT A ON A.AccountID = O.UserID
         WHERE R.RefundStatus = 'Pending'
         ORDER BY R.RequestedAt""")
    cancellations = db.query("""
        SELECT C.RequestID, C.Reason, C.RequestedAt, E.EventID, E.EventName, E.StartTime,
               A.Name AS OrganizerName,
               (SELECT COUNT(*) FROM ORDERS O
                 WHERE O.EventID = E.EventID AND O.OrderStatus = 'Paid') AS PaidOrders
          FROM CANCELLATION_REQUEST C
          JOIN EVENT E   ON E.EventID = C.EventID
          JOIN ACCOUNT A ON A.AccountID = C.OrganizerID
         WHERE C.Status = 'Pending'
         ORDER BY C.RequestedAt""")
    organizers = db.query("""
        SELECT O.AccountID, O.CompanyName, A.Name, A.Email, A.CreatedAt
          FROM ORGANIZER O JOIN ACCOUNT A ON A.AccountID = O.AccountID
         WHERE O.IsVerified = FALSE
         ORDER BY A.CreatedAt""")
    return render(request, 'core/review.html', {
        'events': events, 'refunds': refunds,
        'cancellations': cancellations, 'organizers': organizers,
    })


def decision(request):
    value = request.POST.get('decision')
    if value not in ('approve', 'reject'):
        messages.error(request, 'Unknown decision.')
        return None
    return value


@require_role('Admin')
def decide_event(request, event_id):
    if request.method != 'POST' or not (choice := decision(request)):
        return redirect('review')
    admin_id = request.account['id']
    event = db.query_one('SELECT EventName, Status, VenueID FROM EVENT WHERE EventID = %s',
                         [event_id])
    if event is None or event['Status'] != 'Pending':
        messages.error(request, 'That event is not waiting for review.')
        return redirect('review')

    if choice == 'reject':
        db.execute("""UPDATE EVENT SET Status = 'Rejected', Decision = 'Rejected',
                                       ReviewedBy = %s, ReviewedAt = NOW()
                       WHERE EventID = %s""", [admin_id, event_id])
        messages.success(request, f"Rejected “{event['EventName']}”.")
        return redirect('review')

    missing = [r['ZoneName'] for r in db.query("""
        SELECT Z.ZoneName FROM PRICE_ZONE Z
         WHERE Z.VenueID = %s
           AND NOT EXISTS (SELECT 1 FROM PRICED_FOR P
                            WHERE P.EventID = %s AND P.ZoneName = Z.ZoneName)""",
        [event['VenueID'], event_id])]
    if missing:
        messages.error(request, f"Cannot approve: no price set for zone(s) {', '.join(missing)}.")
        return redirect('review')
    if not db.scalar('SELECT COUNT(*) FROM SEAT WHERE VenueID = %s', [event['VenueID']]):
        messages.error(request, 'Cannot approve: the venue has no seats yet.')
        return redirect('review')
    try:
        with transaction.atomic():
            db.execute("""UPDATE EVENT SET Status = 'Scheduled', Decision = 'Approved',
                                           ReviewedBy = %s, ReviewedAt = NOW()
                           WHERE EventID = %s""", [admin_id, event_id])
            # Stored procedure from dbDDL.sql: one Available row per venue seat.
            db.execute('CALL sp_create_inventory(%s)', [event_id])
    except db.DatabaseError as exc:
        messages.error(request, db.friendly_error(exc))
    else:
        seats = db.scalar('SELECT COUNT(*) FROM EVENT_SEAT_INVENTORY WHERE EventID = %s',
                          [event_id])
        messages.success(request, f"Approved “{event['EventName']}”. "
                                  f"sp_create_inventory created {seats} seats for sale.")
    return redirect('review')


@require_role('Admin')
def decide_refund(request, refund_id):
    if request.method != 'POST' or not (choice := decision(request)):
        return redirect('review')
    admin_id = request.account['id']
    refund = db.query_one("""
        SELECT R.RefundStatus, R.OrderID, O.OrderStatus
          FROM REFUND R JOIN ORDERS O ON O.OrderID = R.OrderID
         WHERE R.RefundID = %s""", [refund_id])
    if refund is None or refund['RefundStatus'] != 'Pending':
        messages.error(request, 'That refund is not waiting for review.')
        return redirect('review')
    if choice == 'approve' and refund['OrderStatus'] != 'Paid':
        messages.error(request, 'The order is already refunded, so this request was rejected.')
        choice = 'reject'
    try:
        with transaction.atomic():
            status = 'Approved' if choice == 'approve' else 'Rejected'
            db.execute("""UPDATE REFUND SET RefundStatus = %s, ProcessedBy = %s,
                                            ProcessedAt = NOW()
                           WHERE RefundID = %s""", [status, admin_id, refund_id])
            if choice == 'approve':
                db.execute("UPDATE ORDERS SET OrderStatus = 'Refunded' WHERE OrderID = %s",
                           [refund['OrderID']])
                # trg_ticket_after_refund puts each seat back on sale.
                db.execute("""UPDATE TICKET SET TicketStatus = 'Refunded'
                               WHERE OrderID = %s AND TicketStatus = 'Active'""",
                           [refund['OrderID']])
    except db.DatabaseError as exc:
        messages.error(request, db.friendly_error(exc))
    else:
        if choice == 'approve':
            messages.success(request, f"Refund approved for order #{refund['OrderID']}; "
                                      'its seats are available again.')
        else:
            messages.success(request, f"Refund for order #{refund['OrderID']} rejected.")
    return redirect('review')


@require_role('Admin')
def decide_cancellation(request, request_id):
    if request.method != 'POST' or not (choice := decision(request)):
        return redirect('review')
    admin_id = request.account['id']
    req = db.query_one("""SELECT Status, EventID FROM CANCELLATION_REQUEST
                           WHERE RequestID = %s""", [request_id])
    if req is None or req['Status'] != 'Pending':
        messages.error(request, 'That request is not waiting for review.')
        return redirect('review')
    event_id = req['EventID']
    try:
        with transaction.atomic():
            if choice == 'reject':
                db.execute("""UPDATE CANCELLATION_REQUEST
                                 SET Status = 'Rejected', DecidedBy = %s, DecidedAt = NOW()
                               WHERE RequestID = %s""", [admin_id, request_id])
            else:
                db.execute("""UPDATE CANCELLATION_REQUEST
                                 SET Status = 'Approved', DecidedBy = %s, DecidedAt = NOW()
                               WHERE RequestID = %s""", [admin_id, request_id])
                db.execute("""UPDATE EVENT SET Status = 'Cancelled', CancelledAt = NOW()
                               WHERE EventID = %s""", [event_id])
                # Customer requests still waiting are replaced by automatic refunds.
                db.execute("""UPDATE REFUND R JOIN ORDERS O ON O.OrderID = R.OrderID
                                 SET R.RefundStatus = 'Rejected', R.ProcessedBy = %s,
                                     R.ProcessedAt = NOW()
                               WHERE O.EventID = %s AND R.RefundStatus = 'Pending'""",
                           [admin_id, event_id])
                db.execute("""INSERT INTO REFUND (RefundType, RefundAmount, RefundStatus,
                                                  OrderID, ProcessedBy, ProcessedAt)
                              SELECT 'Automatic', COALESCE(P.Amount, 0), 'Approved',
                                     O.OrderID, %s, NOW()
                                FROM ORDERS O LEFT JOIN PAYMENT P ON P.OrderID = O.OrderID
                               WHERE O.EventID = %s AND O.OrderStatus = 'Paid'""",
                           [admin_id, event_id])
                refunded, _ = db.execute("""UPDATE ORDERS SET OrderStatus = 'Refunded'
                                             WHERE EventID = %s AND OrderStatus = 'Paid'""",
                                         [event_id])
                db.execute("""UPDATE TICKET SET TicketStatus = 'Refunded'
                               WHERE EventID = %s AND TicketStatus = 'Active'""", [event_id])
    except db.DatabaseError as exc:
        messages.error(request, db.friendly_error(exc))
    else:
        if choice == 'approve':
            messages.success(request, f'Event cancelled; {refunded} paid order(s) '
                                      'refunded automatically.')
        else:
            messages.success(request, 'Cancellation request rejected.')
    return redirect('review')


@require_role('Admin')
def verify_organizer(request, organizer_id):
    if request.method == 'POST':
        count, _ = db.execute("""UPDATE ORGANIZER SET IsVerified = TRUE, VerifiedBy = %s,
                                                      VerifiedAt = NOW()
                                  WHERE AccountID = %s AND IsVerified = FALSE""",
                              [request.account['id'], organizer_id])
        if count:
            messages.success(request, 'Organizer verified.')
        else:
            messages.error(request, 'That organizer is already verified or does not exist.')
    return redirect('review')


# ---------------------------------------------------------------------- venues

@require_role('Admin')
def venues(request):
    rows = db.query("""
        SELECT V.*,
               (SELECT COUNT(*) FROM SECTION S WHERE S.VenueID = V.VenueID) AS SectionCnt,
               (SELECT COALESCE(SUM(S.Capacity), 0) FROM SECTION S
                 WHERE S.VenueID = V.VenueID) AS Capacity,
               (SELECT COUNT(*) FROM SEAT S WHERE S.VenueID = V.VenueID) AS SeatCnt,
               (SELECT COUNT(*) FROM EVENT E WHERE E.VenueID = V.VenueID) AS EventCnt
          FROM VENUE V ORDER BY V.VenueName""")
    return render(request, 'core/venues.html', {'venues': rows})


def read_venue_form(request):
    form = Form(request.POST)
    data = {
        'VenueName': form.text('name', 'Venue name', 100),
        'Street': form.text('street', 'Street', 100),
        'City': form.text('city', 'City', 50),
        'State': form.text('state', 'State', 2),
        'ZipCode': form.text('zip', 'ZIP code', 10),
    }
    if data['State']:
        data['State'] = data['State'].upper()
        if not re.fullmatch(r'[A-Z]{2}', data['State']):
            form.add('State must be a two-letter code such as CA.')
    if data['ZipCode'] and not ZIP_RE.match(data['ZipCode']):
        form.add('ZIP code must look like 95113 or 95113-1234.')
    return form, data


@require_role('Admin')
def venue_form(request, venue_id=None):
    venue = None
    if venue_id is not None:
        venue = db.query_one('SELECT * FROM VENUE WHERE VenueID = %s', [venue_id])
        if venue is None:
            raise Http404('No such venue')
    if request.method == 'POST':
        form, d = read_venue_form(request)
        if form.ok:
            params = [d['VenueName'], d['Street'], d['City'], d['State'], d['ZipCode']]
            try:
                if venue:
                    db.execute("""UPDATE VENUE SET VenueName = %s, Street = %s, City = %s,
                                                   State = %s, ZipCode = %s
                                   WHERE VenueID = %s""", params + [venue_id])
                else:
                    _, venue_id = db.execute("""INSERT INTO VENUE
                                                (VenueName, Street, City, State, ZipCode)
                                                VALUES (%s, %s, %s, %s, %s)""", params)
            except db.DatabaseError as exc:
                messages.error(request, db.friendly_error(exc))
            else:
                messages.success(request, 'Venue saved.')
                return redirect('venue_detail', venue_id=venue_id)
        for error in form.errors:
            messages.error(request, error)
        values = {k: (request.POST.get(k) or '').strip()
                  for k in ('name', 'street', 'city', 'state', 'zip')}
    elif venue:
        values = {'name': venue['VenueName'], 'street': venue['Street'], 'city': venue['City'],
                  'state': venue['State'], 'zip': venue['ZipCode']}
    else:
        values = {}
    return render(request, 'core/venue_form.html', {'v': values, 'venue': venue})


@require_role('Admin')
def venue_delete(request, venue_id):
    if request.method == 'POST':
        try:
            with transaction.atomic():
                # SEAT -> SECTION has no ON DELETE CASCADE, so remove seats first.
                # Seats or a venue that any event uses are still protected by
                # their foreign keys (error 1451), and the whole delete rolls back.
                db.execute('DELETE FROM SEAT WHERE VenueID = %s', [venue_id])
                count, _ = db.execute('DELETE FROM VENUE WHERE VenueID = %s', [venue_id])
        except db.DatabaseError as exc:
            # e.g. error 1451: events or seats still reference the venue.
            messages.error(request, 'Cannot delete this venue: ' + db.friendly_error(exc))
        else:
            if count:
                messages.success(request, 'Venue deleted.')
            else:
                messages.error(request, 'That venue does not exist.')
    return redirect('venues')


@require_role('Admin')
def venue_detail(request, venue_id):
    venue = db.query_one('SELECT * FROM VENUE WHERE VenueID = %s', [venue_id])
    if venue is None:
        raise Http404('No such venue')
    sections = db.query("""
        SELECT S.SectionName, S.Capacity,
               (SELECT COUNT(*) FROM SEAT T
                 WHERE T.VenueID = S.VenueID AND T.SectionName = S.SectionName) AS SeatCnt
          FROM SECTION S WHERE S.VenueID = %s ORDER BY S.SectionName""", [venue_id])
    zones = db.query("""
        SELECT Z.ZoneName,
               (SELECT COUNT(*) FROM SEAT T
                 WHERE T.VenueID = Z.VenueID AND T.ZoneName = Z.ZoneName) AS SeatCnt
          FROM PRICE_ZONE Z WHERE Z.VenueID = %s ORDER BY Z.ZoneName""", [venue_id])
    seats = db.query("""
        SELECT SectionName, RowNo, ZoneName, COUNT(*) AS Cnt,
               MIN(SeatNumber) AS FirstNo, MAX(SeatNumber) AS LastNo
          FROM SEAT WHERE VenueID = %s
         GROUP BY SectionName, RowNo, ZoneName
         ORDER BY SectionName, RowNo""", [venue_id])
    return render(request, 'core/venue_detail.html', {
        'venue': venue, 'sections': sections, 'zones': zones, 'seats': seats})


@require_role('Admin')
def venue_add(request, venue_id, what):
    """Add a section, a price zone, or a row of seats to a venue."""
    back = redirect('venue_detail', venue_id=venue_id)
    if request.method != 'POST':
        return back
    if not db.scalar('SELECT 1 FROM VENUE WHERE VenueID = %s', [venue_id]):
        raise Http404('No such venue')
    form = Form(request.POST)
    try:
        if what == 'section':
            name = form.text('section', 'Section name', 30)
            capacity = form.integer('capacity', 'Capacity', minimum=1, maximum=100000)
            if form.ok:
                db.execute('INSERT INTO SECTION (VenueID, SectionName, Capacity) '
                           'VALUES (%s, %s, %s)', [venue_id, name, capacity])
                messages.success(request, f'Section {name} added.')
        elif what == 'zone':
            name = form.text('zone', 'Zone name', 30)
            if form.ok:
                db.execute('INSERT INTO PRICE_ZONE (VenueID, ZoneName) VALUES (%s, %s)',
                           [venue_id, name])
                messages.success(request, f'Price zone {name} added.')
        elif what == 'seats':
            section = form.text('section', 'Section', 30)
            zone = form.text('zone', 'Price zone', 30)
            row = form.text('row', 'Row', 5)
            first = form.integer('first', 'First seat number', minimum=1, maximum=10000)
            count = form.integer('count', 'Number of seats', minimum=1, maximum=500)
            if form.ok:
                sec = db.query_one("""
                    SELECT Capacity, (SELECT COUNT(*) FROM SEAT T
                                       WHERE T.VenueID = S.VenueID
                                         AND T.SectionName = S.SectionName) AS SeatCnt
                      FROM SECTION S WHERE S.VenueID = %s AND S.SectionName = %s""",
                    [venue_id, section])
                if sec is None:
                    form.add('Choose a section of this venue.')
                elif sec['SeatCnt'] + count > sec['Capacity']:
                    form.add(f"Section {section} holds {sec['Capacity']} seats and already has "
                             f"{sec['SeatCnt']}; you can add at most "
                             f"{sec['Capacity'] - sec['SeatCnt']} more.")
            if form.ok:
                with transaction.atomic():
                    for number in range(first, first + count):
                        db.execute("""INSERT INTO SEAT (RowNo, SeatNumber, VenueID,
                                                        SectionName, ZoneName)
                                      VALUES (%s, %s, %s, %s, %s)""",
                                   [row, number, venue_id, section, zone])
                messages.success(request, f'Added {count} seat(s) in section {section}, '
                                          f'row {row}.')
        else:
            raise Http404('Unknown item')
    except db.DatabaseError as exc:
        messages.error(request, db.friendly_error(exc))
    for error in form.errors:
        messages.error(request, error)
    return back
