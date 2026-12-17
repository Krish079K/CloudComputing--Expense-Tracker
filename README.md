# Cloud-Based Expense Tracker (Ubuntu VM / OpenStack DevStack)

- **Student Name:** GOWDA KRISHNAKUMAR MANJAPPA
- **USN:** 4MH24CA016 (Sl. No. 17)
- **Course:** Cloud Computing (`M23BCS505B`) — V Semester, Dept. of CSE (AI), MIT Mysore

## Features
1. **Create Expense Categories:** Add custom categories with accent colors and descriptions persisted in SQLite.
2. **Persistent Expense Logging:** Record amount, date, category, payment mode, and description in `expense_tracker.db`.
3. **Real-Time Aggregation:** Computes per-category totals, percentage shares, transaction counts, and overall expenditure.
4. **Zero-Dependency Ubuntu Stack:** Runs natively on Ubuntu 22.04/24.04 LTS using Python 3 standard library (`http.server`, `sqlite3`, `json`).

## Ubuntu Quick Start
```bash
chmod +x run_ubuntu.sh
./run_ubuntu.sh
```
Open `http://<UBUNTU_VM_IP>:8080` in your browser.

## Run Unit Tests
```bash
python3 test_expense_tracker.py
```
