"""Sales report (view + function) and the preset query runner.

The query runner only runs the fixed, parameterized queries below (taken from
sql/dbSQL.sql); users choose a query and fill in its parameters, but cannot
type SQL.
"""
from datetime import date

from django.contrib import messages
from django.shortcuts import render

from .. import db
from ..auth import require_role
from ..validate import Form


@require_role('Admin', 'Organizer')
def sales_report(request):
    """Rows of the view v_event_sales plus fn_event_capacity per event."""
    sql = """SELECT S.EventID, S.EventName, S.Status, S.SoldCnt, S.Revenue,
                    fn_event_capacity(S.EventID) AS Capacity,
                    ROUND(S.SoldCnt / NULLIF(fn_event_capacity(S.EventID), 0) * 100, 1)
                        AS OccupancyPct
               FROM v_event_sales S"""
    params = []
    if request.account['role'] == 'Organizer':
        sql += ' WHERE S.OrganizerID = %s'
        params.append(request.account['id'])
    sql += ' ORDER BY S.Revenue DESC, S.EventID'
    rows = db.query(sql, params)
    totals = {
        'sold': sum(r['SoldCnt'] for r in rows),
        'revenue': sum(r['Revenue'] for r in rows),
    }
    return render(request, 'core/sales_report.html', {'rows': rows, 'totals': totals, 'sql': sql})


def _events():
    return [(str(r['EventID']), f"{r['EventID']} – {r['EventName']}")
            for r in db.query('SELECT EventID, EventName FROM EVENT ORDER BY EventID')]


def _organizers():
    return [(str(r['AccountID']), f"{r['AccountID']} – {r['CompanyName']}")
            for r in db.query('SELECT AccountID, CompanyName FROM ORGANIZER ORDER BY AccountID')]


# Each preset: title, SQL with %s placeholders, and its parameters in order.
# A parameter is (name, label, kind, default) where kind is
# 'event' | 'organizer' | 'date' | 'int' | 'money' | 'percent'.
PRESETS = {
    'pending-cancellations': {
        'title': 'Pending cancellation requests with event, organizer and reason',
        'sql': """SELECT C.RequestID, E.EventName, A.Name AS OrganizerName, C.Reason
  FROM CANCELLATION_REQUEST C
  JOIN EVENT E   ON C.EventID = E.EventID
  JOIN ACCOUNT A ON C.OrganizerID = A.AccountID
 WHERE C.Status = 'Pending'
 ORDER BY C.RequestID""",
        'params': [],
    },
    'available-by-section': {
        'title': 'Seats still available for an event, by section',
        'sql': """SELECT S.SectionName, COUNT(I.SeatID) AS AvailableSeats
  FROM EVENT_SEAT_INVENTORY I
  JOIN SEAT S ON I.SeatID = S.SeatID
 WHERE I.EventID = %s AND I.SeatStatus = 'Available'
 GROUP BY S.SectionName
 ORDER BY S.SectionName""",
        'params': [('event', 'Event', 'event', '101')],
    },
    'venue-revenue': {
        'title': 'Revenue per venue in a date range, excluding refunded orders',
        'sql': """SELECT V.VenueID, V.VenueName, SUM(P.Amount) AS TotalRevenue
  FROM ORDERS O
  JOIN PAYMENT P ON O.OrderID = P.OrderID
  JOIN EVENT E   ON O.EventID = E.EventID
  JOIN VENUE V   ON E.VenueID = V.VenueID
 WHERE O.OrderStatus = 'Paid'
   AND O.OrderTime >= %s AND O.OrderTime < %s
 GROUP BY V.VenueID, V.VenueName
HAVING SUM(P.Amount) >= %s
 ORDER BY TotalRevenue DESC""",
        'params': [('from', 'From (inclusive)', 'date', '2026-10-01'),
                   ('to', 'To (exclusive)', 'date', '2027-01-01'),
                   ('min', 'Minimum revenue ($)', 'money', '500')],
    },
    'top-events': {
        'title': 'Top events by tickets sold in a year',
        'sql': """SELECT E.EventID, E.EventName, V.VenueName, COUNT(T.TicketID) AS TicketsSold
  FROM TICKET T
  JOIN EVENT E ON T.EventID = E.EventID
  JOIN VENUE V ON E.VenueID = V.VenueID
 WHERE T.TicketStatus = 'Active'
   AND YEAR(E.StartTime) = %s
 GROUP BY E.EventID, E.EventName, V.VenueName
HAVING COUNT(T.TicketID) >= %s
 ORDER BY TicketsSold DESC
 LIMIT %s""",
        'params': [('year', 'Year', 'int', '2026'),
                   ('min', 'At least this many tickets', 'int', '4'),
                   ('limit', 'Show top', 'int', '5')],
    },
    'refund-rate': {
        'title': 'Events whose refund rate is above a threshold',
        'sql': """SELECT E.EventID, E.EventName, A.TotalCnt, R.RefCnt,
       ROUND(R.RefCnt / A.TotalCnt, 2) AS RefundRate
  FROM EVENT E
  JOIN (SELECT EventID, COUNT(*) AS TotalCnt
          FROM TICKET GROUP BY EventID) A ON E.EventID = A.EventID
  JOIN (SELECT EventID, COUNT(*) AS RefCnt
          FROM TICKET WHERE TicketStatus = 'Refunded'
         GROUP BY EventID) R ON E.EventID = R.EventID
 WHERE R.RefCnt > %s / 100 * A.TotalCnt
 ORDER BY RefundRate DESC, E.EventID""",
        'params': [('pct', 'Refund rate above (%)', 'percent', '10')],
    },
    'organizer-performance': {
        'title': "An organizer's approved events: tickets sold, revenue, occupancy",
        'sql': """WITH SOLD AS (
    SELECT EventID, COUNT(*) AS SoldCnt
      FROM TICKET WHERE TicketStatus = 'Active' GROUP BY EventID
), REV AS (
    SELECT O.EventID, SUM(P.Amount) AS Revenue
      FROM ORDERS O JOIN PAYMENT P ON O.OrderID = P.OrderID
     WHERE O.OrderStatus = 'Paid' GROUP BY O.EventID
)
SELECT E.EventID, E.EventName,
       COALESCE(S.SoldCnt, 0) AS TicketsSold,
       COALESCE(R.Revenue, 0) AS Revenue,
       ROUND(COALESCE(S.SoldCnt, 0) / fn_event_capacity(E.EventID), 4) AS OccupancyRate
  FROM EVENT E
  LEFT JOIN SOLD S ON E.EventID = S.EventID
  LEFT JOIN REV  R ON E.EventID = R.EventID
 WHERE E.OrganizerID = %s AND E.Status IN ('Scheduled', 'Completed')
 ORDER BY E.EventID""",
        'params': [('organizer', 'Organizer', 'organizer', '301')],
    },
}


def _read_params(form, preset):
    values, display = [], {}
    for name, label, kind, default in preset['params']:
        raw = form.raw(name) or default
        display[name] = raw
        if kind in ('event', 'organizer', 'int'):
            value = form.integer(name, label, minimum=0) if form.raw(name) else int(default)
        elif kind == 'money':
            value = form.money(name, label) if form.raw(name) else float(default)
        elif kind == 'percent':
            value = form.integer(name, label, minimum=0, maximum=100) \
                if form.raw(name) else int(default)
        elif kind == 'date':
            try:
                value = date.fromisoformat(raw)
            except ValueError:
                form.add(f'{label} must be a date like 2026-10-01.')
                value = None
        values.append(value)
    if preset is PRESETS.get('venue-revenue') and form.ok and values[0] >= values[1]:
        form.add('“From” must be before “To”.')
    if preset is PRESETS.get('top-events') and form.ok and not 1 <= values[2] <= 100:
        form.add('“Show top” must be between 1 and 100.')
    return values, display


@require_role('Admin')
def queries(request):
    key = request.GET.get('q') or ''
    preset = PRESETS.get(key)
    result = None
    display = {}
    if key and preset is None:
        messages.error(request, 'Unknown query.')
    elif preset:
        form = Form(request.GET)
        values, display = _read_params(form, preset)
        if form.ok:
            try:
                cols, rows = db.columns_and_rows(preset['sql'], values)
            except db.DatabaseError as exc:
                messages.error(request, db.friendly_error(exc))
            else:
                result = {'cols': cols, 'rows': rows}
        for error in form.errors:
            messages.error(request, error)

    options = {'event': _events, 'organizer': _organizers}
    fields = []
    if preset:
        for name, label, kind, default in preset['params']:
            fields.append({
                'name': name, 'label': label, 'kind': kind,
                'value': display.get(name, default),
                'options': options[kind]() if kind in options else None,
            })
    return render(request, 'core/queries.html', {
        'presets': [(k, p['title']) for k, p in PRESETS.items()],
        'key': key, 'preset': preset, 'fields': fields, 'result': result,
    })
