# HireTrack

A self-hosted job application tracker that keeps opportunities, interview preparation, and follow-ups in one private workspace.


![Application interface with optional fictional demonstration data](docs/overview.jpg)

## Features

- Account registration, sign-in, hashed passwords, and private per-user records.
- Application pipeline: saved, applied, interview, offer, and closed.
- Company, role, location, job URL, contact, role notes, and follow-up date.
- Search and stage filters, with counts calculated from stored applications.
- Interview scheduling with explicit IANA time zones and preparation notes.
- Interview completion/reopening and an application activity log.
- JSON export of applications, interview plans, and notes.
- Responsive server-rendered interface with no JavaScript dependency.

## Run locally

Requires Python 3.11+.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5059**, create an account, and add an opportunity. The ignored `instance/` directory stores SQLite data and a persistent local session secret.

Optional fictional demo data:

```sh
python seed_demo.py
DEMO_MODE=1 python app.py
```

Visit `/demo` locally. Seven fictional opportunities demonstrate the pipeline and interview schedule. The seed never runs automatically. Keep `DEMO_MODE` disabled on public deployments.

## Everyday workflow

Save a role, record the contact and next follow-up, and move it through the pipeline as the process changes. Add interviews with a date, local wall-clock time, and an IANA zone such as `America/Toronto`. Keep preparation and conversation notes beside the role. Closing an application retains its history.

This product does not submit applications, contact employers, send reminders, or sync calendars. Interview times are displayed in their stored time zone, not converted into the viewer's zone. Dates in the follow-up view use the server's calendar date.

## Docker and deployment

```sh
docker compose up --build
```

Docker binds localhost port 5059 and stores data in a named volume. Gunicorn runs as a non-root user. Serve through a TLS reverse proxy and set `COOKIE_SECURE=1` for remote HTTPS access.

`APP_DATA` sets the database/secret directory; `SECRET_KEY` supplies an optional externally managed session secret; `PORT` changes the development port. A direct deployment can run:

```sh
COOKIE_SECURE=1 gunicorn --bind 127.0.0.1:5059 --workers 1 --threads 4 app:app
```

## Verification

```sh
python -m unittest discover -s tests -v
```

Tests cover authentication/CSRF, private records, pipeline transitions, notes, interview validation and completion, URL/date validation, HTML escaping, and security headers. GitHub Actions runs Python 3.11 and 3.13.

## Architecture and scope

`app.py` holds application, interview, and export workflows. `core.py` provides session authentication, CSRF, validation, and database helpers. Jinja renders the interface, with locally served Instrument Sans. SQLite statements bind user-provided values; job URLs accept only HTTP(S) and are never fetched by the server.

This is a working MVP for personal use. It does not include billing, password recovery, email verification, attachments, account deletion, or a schema migration framework. Data is loaded as a complete personal application list. Protect the persistent data directory, back up SQLite with its backup API, and enforce request limits at the trusted reverse proxy for a public deployment. No production security certification is claimed.

## History and assets

HireTrack was implemented on **November 27, 2026**. Earlier retained commits are synthetic calendar entries from a previous contribution experiment; they do not represent prior-year development of HireTrack.

Instrument Sans is distributed under the SIL Open Font License included in `static/FONT-LICENSE.txt`. Fictional sample data is in `seed_demo.py`.
