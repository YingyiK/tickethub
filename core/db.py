"""Thin helpers for running parameterized SQL against the TicketHub schema.

The app talks to MySQL with hand-written SQL (no ORM) so every operation the
demo shows is a real statement against our own tables, views, functions,
procedures and triggers. Values are always passed as parameters, never
formatted into the SQL string.
"""
import re

from django.db import DatabaseError, connection


def query(sql, params=None):
    """Run a SELECT and return its rows as a list of dicts."""
    with connection.cursor() as cur:
        cur.execute(sql, params or [])
        if cur.description is None:
            return []
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def query_one(sql, params=None):
    rows = query(sql, params)
    return rows[0] if rows else None


def scalar(sql, params=None):
    with connection.cursor() as cur:
        cur.execute(sql, params or [])
        row = cur.fetchone()
        return row[0] if row else None


def execute(sql, params=None):
    """Run an INSERT/UPDATE/DELETE/CALL. Returns (rowcount, lastrowid)."""
    with connection.cursor() as cur:
        cur.execute(sql, params or [])
        return cur.rowcount, cur.lastrowid


def columns_and_rows(sql, params=None):
    """Run a SELECT and keep column order, for generic result tables."""
    with connection.cursor() as cur:
        cur.execute(sql, params or [])
        cols = [c[0] for c in cur.description]
        return cols, cur.fetchall()


# MySQL error numbers we turn into messages a user can act on.
_MESSAGES = {
    1062: 'That record already exists',
    1451: 'This record is still used by other records, so it cannot be deleted',
    1452: 'A referenced record does not exist',
    1048: 'A required value is missing',
    3819: 'A value breaks a rule of the database',
    1406: 'A value is too long',
    1265: 'A value is not allowed for this field',
    1292: 'A date or number is not valid',
}

# Constraint names from dbDDL.sql, explained in plain words.
_CONSTRAINTS = {
    'uq_event_venue_time': 'Another event already starts at this venue at the same time.',
    'chk_event_time': 'The end time must be after the start time.',
    'uq_venue_address': 'A venue already exists at this address.',
    'uq_seat_position': 'One of these seats already exists in that section and row.',
    'uq_features_order': 'Another performer already has that performance order.',
    'Email': 'An account with this email already exists.',
    'PRIMARY': 'A record with this key already exists.',
}


def friendly_error(exc):
    """Turn a database exception into a message for the page.

    Trigger errors (SIGNAL SQLSTATE '45000', MySQL error 1644) carry their
    own message text, which we show as is.
    """
    args = getattr(exc, 'args', ())
    code = args[0] if args and isinstance(args[0], int) else None
    text = str(args[1]) if len(args) > 1 else str(exc)
    if code == 1644:
        return f'Database rule: {text}'
    if code == 1451:
        # "... a foreign key constraint fails (`tickethub`.`EVENT`, CONSTRAINT ..."
        child = re.search(r'`[^`]+`\.`([^`]+)`', text)
        where = f' by rows in {child.group(1)}' if child else ''
        return f'This record is still used{where}, so it cannot be deleted.'
    for name, msg in _CONSTRAINTS.items():
        if f"'{name}'" in text or f'.{name}' in text or f"'{name.lower()}'" in text:
            return msg
    base = _MESSAGES.get(code, 'The database rejected this request')
    return f'{base} ({text}).' if code else f'{base}: {text}'


__all__ = ['query', 'query_one', 'scalar', 'execute', 'columns_and_rows',
           'friendly_error', 'DatabaseError']
