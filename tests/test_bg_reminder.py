import datetime as dt
import sqlite3
import unittest

import bg_reminder


class ReminderTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        bg_reminder.init_db(self.conn)

    def test_due_reminder_inside_window(self):
        bg_reminder.add_guarantee(
            self.conn,
            "BG100",
            "Client A",
            1000,
            "2025-01-01",
            "2025-02-01",
            remind_days=30,
        )
        due = bg_reminder.due_reminders(self.conn, today=dt.date(2025, 1, 10))
        self.assertEqual(len(due), 1)

    def test_due_reminder_outside_window(self):
        bg_reminder.add_guarantee(
            self.conn,
            "BG101",
            "Client B",
            1000,
            "2025-01-01",
            "2025-05-01",
            remind_days=30,
        )
        due = bg_reminder.due_reminders(self.conn, today=dt.date(2025, 1, 10))
        self.assertEqual(len(due), 0)

    def test_mark_notified_hides_same_day(self):
        bg_reminder.add_guarantee(
            self.conn,
            "BG102",
            "Client C",
            1000,
            "2025-01-01",
            "2025-02-01",
            remind_days=30,
        )
        today = dt.date(2025, 1, 10)
        due = bg_reminder.due_reminders(self.conn, today=today)
        bg_reminder.mark_notified(self.conn, [due[0]["id"]], date_value=today)
        due_again = bg_reminder.due_reminders(self.conn, today=today)
        self.assertEqual(len(due_again), 0)


if __name__ == "__main__":
    unittest.main()
