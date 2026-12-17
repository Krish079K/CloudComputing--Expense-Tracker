#!/usr/bin/env python3
"""
Automated Unit Tests for Cloud-Based Expense Tracker
Student: GOWDA KRISHNAKUMAR MANJAPPA (USN: 4MH24CA016)
"""

import os
import tempfile
import unittest

from app import (
    add_expense_logic,
    create_category_logic,
    delete_expense_logic,
    get_dashboard_state,
    init_db,
)


class TestExpenseTracker(unittest.TestCase):
    def setUp(self):
        fd, self.temp_db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        init_db(self.temp_db)

    def tearDown(self):
        if os.path.exists(self.temp_db):
            os.remove(self.temp_db)

    def test_category_creation_and_expense_totals(self):
        cat = create_category_logic(
            self.temp_db,
            name="Lab Hardware",
            color="#0284c7",
            description="IoT boards and cloud storage media",
        )
        add_expense_logic(
            self.temp_db,
            category_id=cat["id"],
            title="Raspberry Pi Power Supply",
            amount=650.00,
            expense_date="2026-12-15",
            payment_mode="UPI",
        )
        add_expense_logic(
            self.temp_db,
            category_id=1,
            title="Team Lunch at Mysuru",
            amount=420.50,
            expense_date="2026-12-16",
            payment_mode="Debit Card",
        )

        state = get_dashboard_state(self.temp_db)
        self.assertEqual(state["metrics"]["total_transactions"], 2)
        self.assertAlmostEqual(state["metrics"]["overall_expenditure"], 1070.50, places=2)

        lab_summary = next(
            row for row in state["category_summary"] if row["category_name"] == "Lab Hardware"
        )
        self.assertAlmostEqual(lab_summary["category_total"], 650.00, places=2)

    def test_invalid_amount_and_date_raise_error(self):
        with self.assertRaises(ValueError):
            add_expense_logic(
                self.temp_db,
                category_id=1,
                title="Invalid Zero Expense",
                amount=0,
                expense_date="2026-12-15",
            )
        with self.assertRaises(ValueError):
            add_expense_logic(
                self.temp_db,
                category_id=1,
                title="Invalid Date Format",
                amount=150.0,
                expense_date="15-12-2026",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
