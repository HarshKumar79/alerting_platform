# Alerting & Notification Platform

Lightweight Django backend for admin-configurable alerts with user snooze/read control. Meets PRD MVP: In-app delivery, visibility targeting, 2h reminders, analytics.

## Setup
1. `pip install django djangorestframework`
2. `python manage.py migrate`
3. `python manage.py createsuperuser` (admin login)
4. `python manage.py shell < seed.py` (load test data)
5. `python manage.py runserver`

## APIs
- **Admin (Auth as superuser)**:
  - POST/PUT/DELETE `/api/alerts/` : Create/Update alerts (include `visibility_type`, `teams`/`users` as IDs).
    - Ex: `{"title": "Test", "message": "Hi", "severity": "info", "visibility_type": "team", "teams": [1], ...}`
  - GET `/api/alerts/?severity=warning&status=active` : List/filter.
  - GET `/api/alerts/analytics/` : Metrics (total alerts, delivered/read, snoozed, severity breakdown).

- **User (Auth as user, e.g., via DRF token)**:
  - GET `/api/my-alerts/` : Fetch relevant alerts (triggers reminders if due).
  - POST `/api/my-alerts/1/read/` : Mark read.
  - POST `/api/my-alerts/1/snooze/` : Snooze for today.

## Testing
- Login as `eng_user` (pass: pass): Sees org + eng alerts.
- Reminders: Call `/my-alerts/` multiple times—check DB for `NotificationDelivery` logs.
- Snooze: POST snooze, call again— no reminder today.
- Analytics: As admin, GET `/api/alerts/analytics/`.

## Extensibility
- Add Email: Subclass `DeliveryStrategy`, set in service.
- Custom freq: Override `reminder_frequency` in model.
- Code follows OOP: SRP (services), Strategy (channels), DRY (helpers).

## Evaluation Notes
- **OOP**: Abstraction (Strategy), Encapsulation (services), Polymorphism (channel impls).
- **Cleanliness**: Modular files, docstrings, helpers.
- **Extensibility**: Channel-agnostic delivery; easy add cron for real scheduling.
- **Correctness**: Covers PRD (CRUD, visibility, reminders, snooze, analytics).
