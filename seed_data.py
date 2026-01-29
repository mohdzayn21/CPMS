import os
import pymysql
from werkzeug.security import generate_password_hash
from config import Config

ROOT = os.path.dirname(__file__)
SCHEMA_PATH = os.path.join(ROOT, 'database', 'schema.sql')

def run_sql_file(cursor, path):
    import pymysql.err as _pym_err
    with open(path, 'r', encoding='utf-8') as f:
        sql = f.read()
    # Simple split on ';' to execute statements
    statements = [s.strip() for s in sql.split(';') if s.strip()]
    for stmt in statements:
        try:
            cursor.execute(stmt)
        except _pym_err.OperationalError as e:
            # Ignore 'table already exists' errors so script is idempotent
            if e.args and e.args[0] in (1050,):
                continue
            raise

def main():
    cfg = Config()

    # Connect to MySQL server (no DB specified) to create DB if necessary
    conn = pymysql.connect(host=cfg.MYSQL_HOST, user=cfg.MYSQL_USER,
                           password=cfg.MYSQL_PASSWORD, charset='utf8mb4', autocommit=True)
    cur = conn.cursor()

    # Create database if not exists
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {cfg.MYSQL_DB} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    cur.execute(f"USE {cfg.MYSQL_DB};")

    # Apply schema
    print('Applying schema...')
    run_sql_file(cur, SCHEMA_PATH)
    print('Schema applied.')

    # Insert sample company users
    companies = [
        {'email': 'acme@company.com', 'password': 'AcmePass123', 'company_name': 'Acme Corporation'},
        {'email': 'byteworks@company.com', 'password': 'Byte12345', 'company_name': 'ByteWorks LLC'},
        {'email': 'nakabat@uae.com', 'password': 'nakabat123', 'company_name': 'Nakabat UAE'}
    ]

    inserted_companies = []

    for comp in companies:
        # If user exists, reuse; otherwise insert
        cur.execute("SELECT user_id FROM users WHERE email = %s", (comp['email'],))
        row = cur.fetchone()
        if row:
            user_id = row[0]
        else:
            pwd_hash = generate_password_hash(comp['password'])
            cur.execute("INSERT INTO users (email, password_hash, role, is_approved) VALUES (%s, %s, %s, %s)",
                        (comp['email'], pwd_hash, 'company', True))
            user_id = cur.lastrowid

        # Ensure company profile exists
        cur.execute("SELECT company_id FROM company_profiles WHERE user_id = %s", (user_id,))
        row = cur.fetchone()
        if row:
            company_id = row[0]
        else:
            cur.execute("INSERT INTO company_profiles (user_id, company_name) VALUES (%s, %s)", (user_id, comp['company_name']))
            company_id = cur.lastrowid

        inserted_companies.append({'email': comp['email'], 'password': comp['password'], 'company_id': company_id, 'user_id': user_id, 'company_name': comp['company_name']})

    # Insert sample job postings for each company
    jobs = [
        {
            'company_index': 0,
            'job_title': 'Backend Engineer',
            'description': 'Work on scalable backend services using Python and MySQL.',
            'required_skills': 'python, flask, mysql, sql, rest',
            'qualification': 'B.Tech/B.E',
            'experience_required': '0-2 years',
            'location': 'Remote',
            'salary_min': 30000,
            'salary_max': 60000,
            'job_type': 'full-time'
        },
        {
            'company_index': 0,
            'job_title': 'Data Scientist Intern',
            'description': 'Assist in building ML pipelines and data analysis.',
            'required_skills': 'python, numpy, pandas, scikit-learn',
            'qualification': 'Any degree',
            'experience_required': 'Internship',
            'location': 'On-site',
            'salary_min': 0,
            'salary_max': 0,
            'job_type': 'internship'
        },
        {
            'company_index': 1,
            'job_title': 'Frontend Developer',
            'description': 'Develop responsive UIs using React or similar frameworks.',
            'required_skills': 'javascript, react, css, html',
            'qualification': 'Diploma/Any',
            'experience_required': '1-3 years',
            'location': 'Hybrid',
            'salary_min': 25000,
            'salary_max': 50000,
            'job_type': 'full-time'
        }
    ]

    for job in jobs:
        comp = inserted_companies[job['company_index']]
        # Avoid duplicate job postings (by company + title)
        cur.execute("SELECT job_id FROM job_postings WHERE company_id = %s AND job_title = %s", (comp['company_id'], job['job_title']))
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO job_postings (company_id, job_title, description, required_skills, qualification, experience_required, location, salary_min, salary_max, job_type, is_active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (comp['company_id'], job['job_title'], job['description'], job['required_skills'], job['qualification'], job['experience_required'], job['location'], job['salary_min'], job['salary_max'], job['job_type'], True)
        )

    # Insert sample student users and profiles
    students = [
        {'email': 'zayn@gmail.com', 'password': 'zayn123', 'full_name': 'Zayn Khan', 'college_name': 'ABC Institute', 'degree': 'B.Tech', 'branch': 'Computer Science', 'graduation_year': 2024, 'cgpa': 8.2, 'technical_skills': 'python, sql, pandas, numpy, flask', 'projects': 'Resume parser; Job recommender', 'career_interests': 'Data Science'},
        {'email': 'shathima@pvr.com', 'password': 'afrin123', 'full_name': 'Shathima Afrin', 'college_name': 'PVR College', 'degree': 'B.E', 'branch': 'Information Technology', 'graduation_year': 2025, 'cgpa': 7.6, 'technical_skills': 'javascript, react, css, html', 'projects': 'Portfolio site; E-commerce UI', 'career_interests': 'Frontend Development'}
    ]

    for st in students:
        # Reuse existing user if present
        cur.execute("SELECT user_id FROM users WHERE email = %s", (st['email'],))
        row = cur.fetchone()
        if row:
            user_id = row[0]
        else:
            pwd_hash = generate_password_hash(st['password'])
            cur.execute("INSERT INTO users (email, password_hash, role, is_approved) VALUES (%s, %s, %s, %s)",
                        (st['email'], pwd_hash, 'student', True))
            user_id = cur.lastrowid

        # Ensure student profile exists
        cur.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
        if cur.fetchone():
            continue
        cur.execute(
            "INSERT INTO student_profiles (user_id, full_name, phone, college_name, degree, branch, graduation_year, cgpa, technical_skills, non_technical_skills, projects, certifications, internships, career_interests, preferred_location, profile_completion, skills, experience, qualification, resume_path) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (user_id, st['full_name'], '', st['college_name'], st['degree'], st['branch'], st['graduation_year'], st['cgpa'], st['technical_skills'], '', st['projects'], '', '', st['career_interests'], '', 80, '', '', '', '')
        )

    conn.commit()
    cur.close()
    conn.close()

    print('\nInserted companies and job postings:')
    for comp in inserted_companies:
        print(f"- {comp['company_name']}: login -> email: {comp['email']}  password: {comp['password']}")

    print('\nRun the Flask app and login with the above company credentials to test job recommendation flows.')

if __name__ == '__main__':
    main()
