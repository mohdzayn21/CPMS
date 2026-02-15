# CPMS (Campus Placement Management System)

A Flask + MySQL based placement system with Student, Company, and Admin roles.

## Prerequisites

Install these on your machine first:
- Python 3.11 or newer
- MySQL Server
- Git

## 1) Clone the Project

```cmd
git clone https://github.com/mohdzayn21/CPMS.git
cd CPMS
```

## 2) Create and Activate Virtual Environment

```cmd
python -m venv .venv
.venv\Scripts\activate
```

## 3) Install Dependencies

```cmd
pip install -r requirements.txt
```

## 4) Configure Environment Variables (Windows CMD)

Set these in the same terminal before running the app:

```cmd
set SECRET_KEY=change-me
set MYSQL_HOST=localhost
set MYSQL_USER=root
set MYSQL_PASSWORD=your_mysql_password
set MYSQL_DB=placement_system
```

Notes:
- Replace `your_mysql_password` with your local MySQL password.
- If your MySQL user is not `root`, update `MYSQL_USER`.

## 5) Create DB, Tables, and Seed Data

```cmd
python seed_data.py
```

This will:
- Create the database (if missing)
- Apply schema from `database/schema.sql`
- Insert the current project demo data snapshot

## 6) Run the App

```cmd
python app.py
```

Open in browser:
- http://127.0.0.1:5000

## 7) Demo Accounts

The available accounts are seeded from `seed_data.py` snapshot data in your database.

To view them quickly, you can query MySQL:

```sql
SELECT email, role FROM users;
```

## Common Issues

### MySQL connection error
- Verify MySQL service is running.
- Check `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD` values.

### `ModuleNotFoundError`
- Ensure virtual environment is active: `.venv\Scripts\activate`
- Reinstall dependencies: `pip install -r requirements.txt`

### Port already in use
- Stop the process using port 5000, or run with a different port.

## Daily Git Workflow

After making changes:

```cmd
git add .
git commit -m "your message"
git push
```
