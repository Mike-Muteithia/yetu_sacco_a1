# Yetu SACCO Financial Management System

Desktop-based SACCO financial management application built with Python, Tkinter/ttk, SQLAlchemy, and SQLite for IST1025.

## Setup & Run Instructions

1. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Initialize and seed the SQLite database:
   ```bash
   python3 seed.py
   ```

4. Launch the application:
   ```bash
   python3 main.py
   ```

## Default Staff Credentials
- **System Admin:** `admin_01` / `pass123` (full access, including loan approvals & member removal)
- **Teller:** `teller_01` / `pass123` (member management, transactions, loan applications & reports)
