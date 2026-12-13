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

Set `DB_HOST` (or edit the default in `mysite/settings.py`) to your database server's IP, then:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export DB_PASSWORD='your-database-password'
python manage.py runserver        # run locally
gcloud app deploy                 # deploy to App Engine
```

## Using the web app

Everything a user does goes through the app's own pages; each page runs
parameterized SQL against the TicketHub schema (`core/views/`). Log in with an
`ACCOUNT` email and password (passwords are checked with `SHA2(..., 256)`).

| Role | Sample login | What they can do |
|------|--------------|------------------|
| Admin | `alice.chen@tickethub.com` / `admin1pw` | Approve or reject events (approval calls `sp_create_inventory`), approve refunds and cancellations, verify organizers, manage venues / sections / zones / seats, sales report, preset queries |
| Organizer | `henry.zhao@baylive.com` / `org301pw` | Create, edit and delete pending events, set zone prices, manage the line-up, request a cancellation, see sales for their events |
| Organizer (unverified) | `nathan.scott@newstage.com` / `org307pw` | Blocked from submitting events until an admin verifies them |
| User | `olivia.martin@gmail.com` / `user5001pw` | Browse and search events, buy seats, see their tickets, request refunds |

Anyone can sign up as a customer or an organizer at `/signup/`.

Where the database objects show up:

- `v_event_sales` and `fn_event_capacity`: event pages, "My events" and the sales report
- `sp_create_inventory`: called when an admin approves an event
- `trg_ticket_before_insert`: buying a seat that was just sold shows its error message
- `trg_ticket_after_insert` / `trg_ticket_after_refund`: seats turn Sold on purchase and Available again when a refund is approved
- `sql/dbSQL.sql`: the "Queries" page runs those queries with parameters you choose

Invalid input is checked in the app (`core/validate.py`) before it reaches MySQL,
and database errors (duplicate keys, foreign keys, CHECK constraints, trigger
`SIGNAL`s) are caught and shown as messages on the page (`core/db.py`).

Sessions are kept in a signed cookie, so the app needs no Django tables in the
database and `migrate` is not required.

### Running against a local MySQL

```bash
docker run -d --name tickethub-mysql -e MYSQL_ROOT_PASSWORD=rootpw -p 3307:3306 mysql:8.0
docker exec -i tickethub-mysql mysql -uroot -prootpw < sql/dbDDL.sql
docker exec -i tickethub-mysql mysql -uroot -prootpw < sql/dbDML.sql
docker exec -i tickethub-mysql mysql -uroot -prootpw -e "CREATE USER 'djangouser'@'%' IDENTIFIED WITH mysql_native_password BY 'devpw'; GRANT ALL ON tickethub.* TO 'djangouser'@'%';"
DB_HOST=127.0.0.1 DB_PORT=3307 DB_PASSWORD=devpw python manage.py runserver
```

`DB_HOST`, `DB_PORT`, `DB_NAME` and `DB_USER` are read from the environment and
default to the course server. `DEBUG` is off on App Engine unless `DJANGO_DEBUG=1`.

## Team

- Group #: 4
- Members: Chuanhui He, Yingyi Kong, Xiao Yang, Yitai Huang

