"""Organizer pages: create / edit / delete events, set prices and performers,
and ask an admin to cancel a scheduled event."""
from datetime import datetime

from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render

from .. import db
from ..auth import require_role
from ..validate import Form
from .public import load_event

EDITABLE = ('Pending', 'Rejected')


def own_event(request, event_id):
    event = load_event(event_id)
    if event['OrganizerID'] != request.account['id']:
        raise Http404('No such event')
    return event


def is_verified(organizer_id):
    return bool(db.scalar('SELECT IsVerified FROM ORGANIZER WHERE AccountID = %s',
                          [organizer_id]))


@require_role('Organizer')
def my_events(request):
    events = db.query("""
        SELECT E.EventID, E.EventName, E.Category, E.StartTime, E.Status, E.Decision,
               V.VenueName, S.SoldCnt, S.Revenue, fn_event_capacity(E.EventID) AS Capacity
          FROM EVENT E
          JOIN VENUE V         ON V.VenueID = E.VenueID
          JOIN v_event_sales S ON S.EventID = E.EventID
         WHERE E.OrganizerID = %s
         ORDER BY E.StartTime DESC""", [request.account['id']])
    for e in events:
        e['editable'] = e['Status'] in EDITABLE
    return render(request, 'core/org_events.html', {
        'events': events, 'verified': is_verified(request.account['id'])})


def read_event_form(request):
    form = Form(request.POST)
    data = {
        'EventName': form.text('name', 'Event name', 100),
        'Category': form.text('category', 'Category', 30),
        'StartTime': form.datetime('start', 'Start time'),
        'EndTime': form.datetime('end', 'End time'),
        'VenueID': form.integer('venue', 'Venue', minimum=1),
    }
    if data['StartTime'] and data['EndTime'] and data['EndTime'] <= data['StartTime']:
        form.add('End time must be after the start time.')
    if data['StartTime'] and data['StartTime'] <= datetime.now():
        form.add('Start time must be in the future.')
    if data['VenueID'] and not db.scalar('SELECT 1 FROM VENUE WHERE VenueID = %s',
                                         [data['VenueID']]):
        form.add('Choose a venue from the list.')
    return form, data


def form_values(request):
    return {k: (request.POST.get(k) or '').strip()
            for k in ('name', 'category', 'start', 'end', 'venue')}


def render_form(request, values, event=None):
    return render(request, 'core/event_form.html', {
        'v': values, 'event': event,
        'venues': db.query('SELECT VenueID, VenueName, City FROM VENUE ORDER BY VenueName'),
        'categories': [r['Category'] for r in db.query(
            'SELECT DISTINCT Category FROM EVENT ORDER BY Category')],
    })


@require_role('Organizer')
def event_create(request):
    organizer_id = request.account['id']
    if not is_verified(organizer_id):
        messages.error(request, 'Your organizer account is not verified yet, '
                                'so you cannot submit events.')
        return redirect('org_events')
    if request.method == 'POST':
        form, d = read_event_form(request)
        if form.ok:
            try:
                _, event_id = db.execute("""
                    INSERT INTO EVENT (EventName, Category, StartTime, EndTime, VenueID, OrganizerID)
                    VALUES (%s, %s, %s, %s, %s, %s)""",
                    [d['EventName'], d['Category'], d['StartTime'], d['EndTime'],
                     d['VenueID'], organizer_id])
            except db.DatabaseError as exc:
                messages.error(request, db.friendly_error(exc))
            else:
                messages.success(request, 'Event submitted. Set a price for every zone so '
                                          'an admin can approve it.')
                return redirect('org_event_manage', event_id=event_id)
        for error in form.errors:
            messages.error(request, error)
        return render_form(request, form_values(request))
    return render_form(request, {})


@require_role('Organizer')
def event_edit(request, event_id):
    event = own_event(request, event_id)
    if event['Status'] not in EDITABLE:
        messages.error(request, f"A {event['Status'].lower()} event can no longer be edited.")
        return redirect('org_event_manage', event_id=event_id)
    if request.method == 'POST':
        form, d = read_event_form(request)
        if form.ok:
            try:
                with transaction.atomic():
                    if d['VenueID'] != event['VenueID']:
                        # Zone prices belong to the old venue.
                        db.execute('DELETE FROM PRICED_FOR WHERE EventID = %s', [event_id])
                    # Editing a rejected event sends it back for review.
                    db.execute("""
                        UPDATE EVENT
                           SET EventName = %s, Category = %s, StartTime = %s, EndTime = %s,
                               VenueID = %s, Status = 'Pending', Decision = NULL,
                               ReviewedBy = NULL, ReviewedAt = NULL, SubmittedAt = NOW()
                         WHERE EventID = %s AND OrganizerID = %s""",
                        [d['EventName'], d['Category'], d['StartTime'], d['EndTime'],
                         d['VenueID'], event_id, request.account['id']])
            except db.DatabaseError as exc:
                messages.error(request, db.friendly_error(exc))
            else:
                messages.success(request, 'Event updated and waiting for review.')
                return redirect('org_event_manage', event_id=event_id)
        for error in form.errors:
            messages.error(request, error)
        return render_form(request, form_values(request), event)
    fmt = '%Y-%m-%dT%H:%M'
    return render_form(request, {
        'name': event['EventName'], 'category': event['Category'],
        'start': event['StartTime'].strftime(fmt), 'end': event['EndTime'].strftime(fmt),
        'venue': str(event['VenueID']),
    }, event)


@require_role('Organizer')
def event_delete(request, event_id):
    if request.method != 'POST':
        return redirect('org_events')
    event = own_event(request, event_id)
    if event['Status'] not in EDITABLE:
        messages.error(request, 'Only pending or rejected events can be deleted. '
                                'Ask an admin to cancel a scheduled event instead.')
        return redirect('org_events')
    try:
        with transaction.atomic():
            for table in ('FEATURES', 'PRICED_FOR', 'CANCELLATION_REQUEST'):
                db.execute(f'DELETE FROM {table} WHERE EventID = %s', [event_id])
            db.execute('DELETE FROM EVENT WHERE EventID = %s AND OrganizerID = %s',
                       [event_id, request.account['id']])
    except db.DatabaseError as exc:
        messages.error(request, db.friendly_error(exc))
    else:
        messages.success(request, f"Deleted “{event['EventName']}”.")
    return redirect('org_events')


@require_role('Organizer')
def event_manage(request, event_id):
    event = own_event(request, event_id)
    zones = db.query("""
        SELECT Z.ZoneName, P.Price,
               (SELECT COUNT(*) FROM SEAT S
                 WHERE S.VenueID = Z.VenueID AND S.ZoneName = Z.ZoneName) AS SeatCnt
          FROM PRICE_ZONE Z
          LEFT JOIN PRICED_FOR P ON P.EventID = %s AND P.ZoneName = Z.ZoneName
         WHERE Z.VenueID = %s
         ORDER BY Z.ZoneName""", [event_id, event['VenueID']])
    performers = db.query("""
        SELECT P.PerformerID, P.PerformerName, P.Genre, F.PerformanceOrder
          FROM FEATURES F JOIN PERFORMER P ON P.PerformerID = F.PerformerID
         WHERE F.EventID = %s ORDER BY F.PerformanceOrder""", [event_id])
    requests = db.query("""
        SELECT RequestID, Reason, Status, RequestedAt, DecidedAt
          FROM CANCELLATION_REQUEST WHERE EventID = %s ORDER BY RequestedAt DESC""",
        [event_id])
    stats = db.query_one("""
        SELECT SoldCnt, Revenue, fn_event_capacity(%s) AS Capacity
          FROM v_event_sales WHERE EventID = %s""", [event_id, event_id])
    open_status = event['Status'] in ('Pending', 'Rejected', 'Scheduled')
    return render(request, 'core/org_event_manage.html', {
        'event': event, 'zones': zones, 'performers': performers, 'requests': requests,
        'stats': stats, 'editable': event['Status'] in EDITABLE, 'open_status': open_status,
        'all_performers': db.query(
            'SELECT PerformerID, PerformerName, Genre FROM PERFORMER ORDER BY PerformerName'),
        'next_order': len(performers) + 1,
        'can_request_cancel': (event['Status'] == 'Scheduled' and event['IsFuture']
                               and not any(r['Status'] == 'Pending' for r in requests)),
    })


@require_role('Organizer')
def set_prices(request, event_id):
    event = own_event(request, event_id)
    back = redirect('org_event_manage', event_id=event_id)
    if request.method != 'POST':
        return back
    if event['Status'] not in ('Pending', 'Rejected', 'Scheduled'):
        messages.error(request, 'Prices cannot change after an event is cancelled or completed.')
        return back
    zones = [z['ZoneName'] for z in db.query(
        'SELECT ZoneName FROM PRICE_ZONE WHERE VenueID = %s', [event['VenueID']])]
    form = Form(request.POST)
    prices = {z: form.money(f'price_{z}', f'Price for {z}', required=False) for z in zones}
    if event['Status'] == 'Scheduled' and any(p is None for p in prices.values()):
        form.add('A scheduled event must keep a price for every zone.')
    if not form.ok:
        for error in form.errors:
            messages.error(request, error)
        return back
    try:
        with transaction.atomic():
            for zone, price in prices.items():
                if price is None:
                    db.execute('DELETE FROM PRICED_FOR WHERE EventID = %s AND ZoneName = %s',
                               [event_id, zone])
                else:
                    db.execute("""
                        INSERT INTO PRICED_FOR (EventID, VenueID, ZoneName, Price)
                        VALUES (%s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE Price = VALUES(Price)""",
                        [event_id, event['VenueID'], zone, price])
    except db.DatabaseError as exc:
        messages.error(request, db.friendly_error(exc))
    else:
        messages.success(request, 'Prices saved.')
    return back


@require_role('Organizer')
def add_performer(request, event_id):
    event = own_event(request, event_id)
    back = redirect('org_event_manage', event_id=event_id)
    if request.method != 'POST':
        return back
    if event['Status'] not in ('Pending', 'Rejected', 'Scheduled'):
        messages.error(request, 'The line-up cannot change for this event any more.')
        return back
    form = Form(request.POST)
    order = form.integer('order', 'Performance order', minimum=1, maximum=100)
    performer_id = form.integer('performer', 'Performer', required=False)
    new_name = form.text('new_name', 'New performer name', 100, required=False)
    genre = form.text('genre', 'Genre', 50, required=False)
    if not performer_id and not new_name:
        form.add('Pick a performer or type the name of a new one.')
    if performer_id and new_name:
        form.add('Pick an existing performer or type a new one, not both.')
    if performer_id and db.scalar('SELECT 1 FROM FEATURES WHERE EventID = %s AND PerformerID = %s',
                                  [event_id, performer_id]):
        form.add('That performer is already in this event.')
    if not form.ok:
        for error in form.errors:
            messages.error(request, error)
        return back
    try:
        with transaction.atomic():
            if new_name:
                _, performer_id = db.execute(
                    'INSERT INTO PERFORMER (PerformerName, Genre) VALUES (%s, %s)',
                    [new_name, genre])
            db.execute("""INSERT INTO FEATURES (EventID, PerformerID, PerformanceOrder)
                          VALUES (%s, %s, %s)""", [event_id, performer_id, order])
    except db.DatabaseError as exc:
        messages.error(request, db.friendly_error(exc))
    else:
        messages.success(request, 'Performer added.')
    return back


@require_role('Organizer')
def remove_performer(request, event_id, performer_id):
    event = own_event(request, event_id)
    if request.method == 'POST':
        if event['Status'] not in ('Pending', 'Rejected', 'Scheduled'):
            messages.error(request, 'The line-up cannot change for this event any more.')
        else:
            db.execute('DELETE FROM FEATURES WHERE EventID = %s AND PerformerID = %s',
                       [event_id, performer_id])
            messages.success(request, 'Performer removed.')
    return redirect('org_event_manage', event_id=event_id)


@require_role('Organizer')
def request_cancellation(request, event_id):
    event = own_event(request, event_id)
    back = redirect('org_event_manage', event_id=event_id)
    if request.method != 'POST':
        return back
    form = Form(request.POST)
    reason = form.text('reason', 'Reason', 255)
    if reason and len(reason) < 5:
        form.add('Please give a reason of at least 5 characters.')
    if event['Status'] != 'Scheduled' or not event['IsFuture']:
        form.add('Only a scheduled event that has not started can be cancelled.')
    if db.scalar("""SELECT 1 FROM CANCELLATION_REQUEST
                     WHERE EventID = %s AND Status = 'Pending'""", [event_id]):
        form.add('A cancellation request for this event is already waiting for review.')
    if not form.ok:
        for error in form.errors:
            messages.error(request, error)
        return back
    db.execute("""INSERT INTO CANCELLATION_REQUEST (Reason, EventID, OrganizerID)
                  VALUES (%s, %s, %s)""", [reason, event_id, request.account['id']])
    messages.success(request, 'Cancellation requested. An admin will review it.')
    return back
