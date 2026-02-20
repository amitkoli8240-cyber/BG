# Bank Guarantee Reminder App

A lightweight command-line app to track your bank guarantees and remind you daily when any guarantee is within **30 days of expiry** (or custom reminder days per guarantee).

## Features

- Store bank guarantees in a local SQLite database.
- Add guarantees one by one or import in bulk via CSV.
- Daily check command to show guarantees nearing expiry.
- Avoid duplicate reminders on the same day using `--mark-notified`.

## 1) Setup

```bash
python3 bg_reminder.py --db reminders.db init
```

## 2) Add guarantees

### Add one guarantee

```bash
python3 bg_reminder.py --db reminders.db add BG001 "ABC Infra" 250000 2025-01-01 2025-12-31 --remind-days 30
```

### Bulk import from CSV

```bash
python3 bg_reminder.py --db reminders.db import sample_bank_guarantees.csv
```

Required columns in CSV:

- `bg_number`
- `beneficiary`
- `amount`
- `issue_date` (YYYY-MM-DD)
- `expiry_date` (YYYY-MM-DD)

Optional column:

- `remind_days` (defaults to 30)

## 3) Daily reminder check

```bash
python3 bg_reminder.py --db reminders.db check
```

If you want to mark today's reminders as sent (so repeated checks the same day do not re-alert):

```bash
python3 bg_reminder.py --db reminders.db check --mark-notified
```

## 4) Automate daily check

Use cron on Linux/macOS:

```bash
crontab -e
```

Add this line to run every day at 9 AM:

```cron
0 9 * * * cd /workspace/BG && /usr/bin/python3 bg_reminder.py --db reminders.db check --mark-notified >> reminders.log 2>&1
```

For Windows, use Task Scheduler to run the same command daily.
