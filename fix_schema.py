"""
BEGINNER NOTE:
- File: fix_schema.py
- Purpose: This file is part of the placement system and contains core logic for that module.
- How it works: Read top-to-bottom. Imports -> configuration/setup -> helper functions/classes -> feature logic.
- Tip: Start by understanding function names and route names, then trace inputs/outputs.
"""

import MySQLdb
from config import Config

try:
    conn = MySQLdb.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        passwd=Config.MYSQL_PASSWORD,
        db=Config.MYSQL_DB
    )
    cursor = conn.cursor()
    
    # Step 1: Convert ENUM to VARCHAR temporarily
    cursor.execute("""ALTER TABLE job_applications MODIFY status VARCHAR(20)""")
    print("Step 1: Converted status column to VARCHAR")
    
    # Step 2: Update existing values
    cursor.execute("""UPDATE job_applications SET status = 'applied' WHERE status = 'pending'""")
    print(f"Step 2: Updated {cursor.rowcount} rows from 'pending' to 'applied'")
    
    # Step 3: Convert back to new ENUM
    cursor.execute("""ALTER TABLE job_applications MODIFY status ENUM('applied', 'shortlisted', 'rejected', 'selected') DEFAULT 'applied'""")
    print("Step 3: Converted status column back to ENUM with new values")
    
    conn.commit()
    cursor.close()
    conn.close()
    print('Database table updated successfully!')
except Exception as e:
    print(f'Error: {e}')
