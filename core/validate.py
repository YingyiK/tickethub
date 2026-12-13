"""Server-side checks for form input, run before anything reaches MySQL.

Each check reads one field from the POST data, records a readable error when
the value is bad, and returns the cleaned value (or None).
"""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


class Form:
    def __init__(self, data):
        self.data = data
        self.errors = []

    @property
    def ok(self):
        return not self.errors

    def raw(self, name):
        return (self.data.get(name) or '').strip()

    def text(self, name, label, max_len, required=True):
        value = self.raw(name)
        if not value:
            if required:
                self.errors.append(f'{label} is required.')
            return None
        if len(value) > max_len:
            self.errors.append(f'{label} must be at most {max_len} characters.')
            return None
        return value

    def email(self, name, label='Email'):
        value = self.text(name, label, 100)
        if value and not EMAIL_RE.match(value):
            self.errors.append(f'{label} is not a valid email address.')
            return None
        return value

    def integer(self, name, label, minimum=None, maximum=None, required=True):
        value = self.raw(name)
        if not value:
            if required:
                self.errors.append(f'{label} is required.')
            return None
        try:
            number = int(value)
        except ValueError:
            self.errors.append(f'{label} must be a whole number.')
            return None
        if minimum is not None and number < minimum:
            self.errors.append(f'{label} must be at least {minimum}.')
            return None
        if maximum is not None and number > maximum:
            self.errors.append(f'{label} must be at most {maximum}.')
            return None
        return number

    def money(self, name, label, required=True):
        value = self.raw(name)
        if not value:
            if required:
                self.errors.append(f'{label} is required.')
            return None
        try:
            amount = Decimal(value)
        except InvalidOperation:
            self.errors.append(f'{label} must be a number.')
            return None
        if not amount.is_finite() or amount < 0:
            self.errors.append(f'{label} cannot be negative.')
            return None
        if amount >= Decimal('1000000'):
            self.errors.append(f'{label} is too large.')
            return None
        return amount.quantize(Decimal('0.01'))

    def datetime(self, name, label):
        value = self.raw(name)
        if not value:
            self.errors.append(f'{label} is required.')
            return None
        for fmt in ('%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M', '%Y-%m-%dT%H:%M:%S'):
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                pass
        self.errors.append(f'{label} is not a valid date and time.')
        return None

    def choice(self, name, label, choices):
        value = self.raw(name)
        if value not in choices:
            self.errors.append(f'{label} must be one of: {", ".join(choices)}.')
            return None
        return value

    def add(self, message):
        self.errors.append(message)
