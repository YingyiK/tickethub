# TicketHub

A ticketing system database project for CS 5200 Database Management Systems (Fall 2026).

TicketHub models how organizers publish events at venues, how admins review them, and how registered users or guests hold seats, place orders, pay, and request refunds.

## Architecture

| Component | Technology |
|-----------|------------|
| Web application server | Django on Google App Engine (Standard, Python 3.12) |
| Database server | MySQL 8.0 on a Google Compute Engine VM (Ubuntu 22.04) |

The Django app connects to MySQL over the network, so all data lives on the Compute Engine VM.

## Repository structure

```
mysite/          Django project settings, URLs, WSGI
core/            Django app mapping the TicketHub tables (models generated with inspectdb)
sql/
  dbDDL.sql      Creates all tables, indexes, view, function, procedure, and triggers
  dbDML.sql      Inserts sample data
  dbDROP.sql     Drops all project objects for a clean rebuild
  dbSQL.sql      Sample queries with English descriptions and expected output
app.yaml         App Engine configuration
requirements.txt Python dependencies
```

## Database highlights

- 20 tables covering accounts (admin / organizer / registered user), venues, sections, seats, price zones, events, performers, seat inventory, seat holds, orders, tickets, payments, refunds, and cancellation requests
- View `v_event_sales`: tickets sold and revenue per event
- Function `fn_event_capacity`: total capacity of an event's venue
- Procedure `sp_create_inventory`: generates seat inventory for an event
- Triggers on `TICKET`: prevent selling an already-sold seat, keep seat status in sync on purchase and refund

## Setting up the database

Run the scripts on the MySQL server in this order:

```bash
sudo mysql < sql/dbDROP.sql
sudo mysql < sql/dbDDL.sql
sudo mysql < sql/dbDML.sql
sudo mysql -t < sql/dbSQL.sql
```

## Running the web app

Secrets are read from environment variables and are not committed. Create an `env.yaml` file in the project root:

```yaml
env_variables:
  DB_PASSWORD: 'your-database-password'
  DJANGO_SECRET_KEY: 'your-secret-key'
```

Update `HOST` in `mysite/settings.py` to your database server's IP, then:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export DB_PASSWORD='your-database-password'
python manage.py runserver        # run locally
gcloud app deploy                 # deploy to App Engine
```

## Team

- Group #: 4
- Members: Chuanhui He, Yingyi Kong, Xiao Yang, Yitai Huang

