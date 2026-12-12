# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = False` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models


class Account(models.Model):
    accountid = models.AutoField(db_column='AccountID', primary_key=True)  # Field name made lowercase.
    name = models.CharField(db_column='Name', max_length=100)  # Field name made lowercase.
    email = models.CharField(db_column='Email', unique=True, max_length=100)  # Field name made lowercase.
    role = models.CharField(db_column='Role', max_length=9)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'ACCOUNT'


class Event(models.Model):
    eventid = models.AutoField(db_column='EventID', primary_key=True)  # Field name made lowercase.
    eventname = models.CharField(db_column='EventName', max_length=100)  # Field name made lowercase.
    category = models.CharField(db_column='Category', max_length=50, blank=True, null=True)  # Field name made lowercase.
    starttime = models.DateTimeField(db_column='StartTime')  # Field name made lowercase.
    status = models.CharField(db_column='Status', max_length=9, blank=True, null=True)  # Field name made lowercase.
    cancelledat = models.DateTimeField(db_column='CancelledAt', blank=True, null=True)  # Field name made lowercase.
    venueid = models.ForeignKey('Venue', models.DO_NOTHING, db_column='VenueID')  # Field name made lowercase.
    organizerid = models.ForeignKey(Account, models.DO_NOTHING, db_column='OrganizerID')  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'EVENT'


class Ticket(models.Model):
    ticketid = models.AutoField(db_column='TicketID', primary_key=True)  # Field name made lowercase.
    eventid = models.ForeignKey(Event, models.DO_NOTHING, db_column='EventID')  # Field name made lowercase.
    ticketprice = models.DecimalField(db_column='TicketPrice', max_digits=8, decimal_places=2)  # Field name made lowercase.
    ticketstatus = models.CharField(db_column='TicketStatus', max_length=8, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'TICKET'


class Venue(models.Model):
    venueid = models.AutoField(db_column='VenueID', primary_key=True)  # Field name made lowercase.
    venuename = models.CharField(db_column='VenueName', max_length=100)  # Field name made lowercase.
    city = models.CharField(db_column='City', max_length=50)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'VENUE'
