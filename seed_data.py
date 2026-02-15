"""
BEGINNER NOTE:
- File: seed_data.py
- Purpose: Recreate the current live database data for demo/testing.
- How it works: applies schema, clears tables, then inserts snapshot rows exactly.
"""

import os
import pymysql
from config import Config

ROOT = os.path.dirname(__file__)
SCHEMA_PATH = os.path.join(ROOT, 'database', 'schema.sql')

TABLES = ['users',
 'student_profiles',
 'company_profiles',
 'job_postings',
 'job_applications',
 'job_recommendations',
 'offers',
 'candidate_recommendations']
INSERT_ORDER = ['users',
 'student_profiles',
 'company_profiles',
 'job_postings',
 'job_applications',
 'job_recommendations',
 'offers',
 'candidate_recommendations']

COLUMNS = {'users': ['user_id',
           'email',
           'password_hash',
           'role',
           'is_approved',
           'created_at',
           'reset_token',
           'reset_token_expiry'],
 'student_profiles': ['profile_id',
                      'user_id',
                      'full_name',
                      'phone',
                      'college_name',
                      'degree',
                      'branch',
                      'graduation_year',
                      'cgpa',
                      'technical_skills',
                      'non_technical_skills',
                      'projects',
                      'certifications',
                      'internships',
                      'career_interests',
                      'preferred_location',
                      'profile_completion',
                      'skills',
                      'experience',
                      'qualification',
                      'resume_path'],
 'company_profiles': ['company_id',
                      'user_id',
                      'company_name',
                      'industry',
                      'website',
                      'phone',
                      'address',
                      'description'],
 'job_postings': ['job_id',
                  'company_id',
                  'job_title',
                  'description',
                  'required_skills',
                  'qualification',
                  'experience_required',
                  'location',
                  'salary_min',
                  'salary_max',
                  'job_type',
                  'is_active',
                  'created_at'],
 'job_applications': ['application_id', 'job_id', 'student_id', 'company_id', 'match_score', 'status', 'applied_at'],
 'job_recommendations': ['recommendation_id', 'student_id', 'job_id', 'match_score', 'created_at'],
 'offers': ['offer_id',
            'job_id',
            'student_id',
            'company_id',
            'offer_details',
            'offer_type',
            'salary_offered',
            'status',
            'created_at'],
 'candidate_recommendations': ['recommendation_id', 'job_id', 'student_id', 'match_score', 'created_at']}

DATA = {'users': [(1,
            'zayn@gmail.com',
            'scrypt:32768:8:1$DVlI8vxR2WGMCM8V$2f9eb6ed1fe21a780f79856a494f28b0d7b3fe5b06fb463ea57164840b532bd90b398165c870fff07987c1e6a679d35a982ce0c7eb3dfe9a9f8d7cc61b613bdd',
            'student',
            1,
            '2026-01-15 22:58:20',
            None,
            None),
           (2,
            'admin@placement.com',
            'scrypt:32768:8:1$DkrnElHtMCM23pjz$2a175aab4ac86af8a400a398fd491c5b8ae17d955bed7898b52a44ccba39f453bb2e58649b988690d9281ae8969fcdd5adb418b40a68610e59955aac8ed00056',
            'admin',
            1,
            '2026-01-15 23:00:52',
            None,
            None),
           (3,
            'nakbat@uae.com',
            'scrypt:32768:8:1$9n74ynSPtOjl3SCW$467442223e85bad03c3ddd050c54505f682b647b2940bf557b34a4e955eff15561e8a4bec64b7f6e9e47ff6fa289897499c65cb69c653e221ea62ef160f1e592',
            'company',
            1,
            '2026-01-15 23:40:01',
            None,
            None),
           (4,
            'shathima@pvr.com',
            'scrypt:32768:8:1$G9wiWKWSqV6f3EoB$06d1a5b4d774ec99d3a66839236d12b13c85b84ada3040dfa8016154daed708ecfeeea910292fc218da8c60635fc191a805831554b19a5242610fd84a7881454',
            'student',
            1,
            '2026-01-16 21:54:57',
            None,
            None),
           (5,
            'acme@company.com',
            'scrypt:32768:8:1$Vrjo8nDuQgErhHH6$41436b0ed487ebc072fb9ff3b262ac04b6ab85b56395f092ffd222c5f78b709921fdf529b3820f083af3738ac77790687959a286fe772c6250fb583139d14c3c',
            'company',
            1,
            '2026-01-18 20:51:34',
            None,
            None),
           (6,
            'byteworks@company.com',
            'scrypt:32768:8:1$5SQQ9lsRHB05bi1S$2d985fd51b4bdb176be9574596c1c0ba1667c305db97a3f5ab507c3ef684aa8b550bcd0b102e91e8ce2ddbab037cff39203fe1e987cecbcc63a39329a8b7ec6a',
            'company',
            1,
            '2026-01-18 20:51:34',
            None,
            None),
           (7,
            'nakabat@uae.com',
            'scrypt:32768:8:1$boManJrEhA2Km1Rx$9af6f35caad6fffaf7500e94ca6011e5346d225d8ca32574c7604d5304fa4caa220e953277797cd739aa6f931600d474cb149c458049db13acd2151d42db8f87',
            'company',
            1,
            '2026-01-18 20:51:35',
            None,
            None)],
 'student_profiles': [(1,
                       1,
                       'Mohammed Zayan',
                       '+918129886266',
                       'Al Ameen Collage ',
                       'BCA',
                       'AI / ML',
                       2024,
                       '6.90',
                       'Python, R, SQL, Machine Learning, Deep Learning, NLP, Computer Vision, TensorFlow, PyTorch, Scikit-learn, Pandas, '
                       'NumPy, Flask, Docker, AWS, Git.',
                       'Communication, Teamwork, Problem Solving, Critical Thinking, Time Management, Leadership, Adaptability, '
                       'Creativity, Analytical Thinking, Decision Making, Collaboration, Attention to Detail, Conflict Resolution.',
                       'Hand Gesture Recognition using TensorFlow, AI-Based College Placement System, Image Classification with CNN, '
                       'Sentiment Analysis on Social Media, Resume Parser & Job Recommendation System, Chatbot using Rasa, Stock Price '
                       'Prediction with LSTM, Object Detection using YOLO, Face Recognition Attendance System, Text Summarization with '
                       'Transformers.',
                       'Machine Learning by Andrew Ng (Coursera), Deep Learning Specialization (Coursera), Data Science Professional '
                       'Certificate (IBM), AI & ML with Python (edX), TensorFlow Developer Certificate, Natural Language Processing with '
                       'Python (Udemy), Computer Vision with OpenCV (Udemy), AWS Certified Machine Learning – Specialty, Python for Data '
                       'Science (Coursera), Big Data & Analytics (edX).',
                       'TCS',
                       'Artificial Intelligence, Machine Learning, Data Science, Deep Learning, Natural Language Processing, Computer '
                       'Vision, AI Research, ML Model Deployment, Data Analytics, AI Product Development.',
                       'Kochi',
                       100,
                       None,
                       None,
                       None,
                       None),
                      (2,
                       4,
                       'Afrin C A',
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       None,
                       0,
                       None,
                       None,
                       None,
                       None)],
 'company_profiles': [(1,
                       3,
                       'Nakbat Al Sayyarath ',
                       'Car Rentals',
                       '',
                       '+971566946393',
                       'Al Hamediya',
                       'Nakbat Al Sayyarath is a reliable car rental company offering a diverse fleet of well-maintained vehicles with '
                       'flexible rental plans, competitive pricing, and customer-focused service. We make mobility simple, safe, and '
                       'convenient for every journey.'),
                      (2, 5, 'Acme Corporation', None, None, None, None, None),
                      (3, 6, 'ByteWorks LLC', None, None, None, None, None),
                      (4, 7, 'Nakabat UAE', None, None, None, None, None)],
 'job_postings': [(1,
                   1,
                   'Software Engineer',
                   'We are looking for a passionate Software Engineer to design, develop, test, and maintain scalable software '
                   'applications. The candidate will work closely with cross-functional teams to build high-quality solutions, contribute '
                   'to system architecture, and continuously improve application performance. Freshers with strong fundamentals and a '
                   'learning mindset are encouraged to apply.',
                   'Python, Java, SQL, Data Structures, Algorithms, REST APIs, Git, Problem Solving, Communication Skills',
                   'Bachelor’s Degree in Computer Science',
                   'Fresher',
                   'Kochi',
                   '600000.00',
                   '800000.00',
                   'full-time',
                   1,
                   '2026-01-16 22:00:53'),
                  (3,
                   2,
                   'Backend Engineer',
                   'Work on scalable backend services using Python and MySQL.',
                   'python, flask, mysql, sql, rest',
                   'B.Tech/B.E',
                   '0-2 years',
                   'Remote',
                   '30000.00',
                   '60000.00',
                   'full-time',
                   1,
                   '2026-01-18 20:51:35'),
                  (4,
                   2,
                   'Data Scientist Intern',
                   'Assist in building ML pipelines and data analysis.',
                   'python, numpy, pandas, scikit-learn',
                   'Any degree',
                   'Internship',
                   'On-site',
                   '0.00',
                   '0.00',
                   'internship',
                   1,
                   '2026-01-18 20:51:35'),
                  (5,
                   3,
                   'Frontend Developer',
                   'Develop responsive UIs using React or similar frameworks.',
                   'javascript, react, css, html',
                   'Diploma/Any',
                   '1-3 years',
                   'Hybrid',
                   '25000.00',
                   '50000.00',
                   'full-time',
                   1,
                   '2026-01-18 20:51:35')],
 'job_applications': [(1, 4, 1, 2, '14.09', 'selected', '2026-01-19 17:56:27'), (2, 1, 1, 1, '8.68', 'applied', '2026-01-21 22:23:08')],
 'job_recommendations': [(9, 1, 4, '14.09', '2026-01-24 18:10:07'),
                         (10, 1, 1, '8.68', '2026-01-24 18:10:07'),
                         (11, 1, 3, '5.88', '2026-01-24 18:10:07'),
                         (12, 1, 5, '1.14', '2026-01-24 18:10:07')],
 'offers': [(1, 3, 1, 2, 'This is intern', None, None, 'rejected', '2026-01-21 22:10:53'),
            (2,
             4,
             1,
             2,
             'Congratulations! We are pleased to offer you the position of Data Scientist Intern at Acme Corporation.\n'
             '\n'
             '\n'
             'POSITION DETAILS\n'
             '\n'
             ' Title: Data Scientist Intern\n'
             ' Duration: 6 months\n'
             ' Location: On-site\n'
             ' Employment Type: Full-time Internship\n'
             '\n'
             '\n'
             'COMPENSATION & BENEFITS\n'
             '\n'
             'Monthly Stipend: 70,000\n'
             'Performance Bonus: Available after 3 months of service\n'
             '\n'
             'Additional Benefits:\n'
             ' Certificate of Completion\n'
             ' Letter of Recommendation\n'
             ' Flexible working hours\n'
             ' Lunch and refreshments provided\n'
             ' Professional development opportunities\n'
             '\n'
             '\n'
             'REPORTING STRUCTURE\n'
             '\n'
             'Reports to: ML Team Lead\n'
             'Team Size: 4 interns under supervision\n'
             'Direct Mentorship: Yes\n'
             '\n'
             '\n'
             'KEY RESPONSIBILITIES\n'
             '\n'
             ' Develop and optimize ML pipelines\n'
             ' Perform data analysis and visualization\n'
             ' Collaborate with senior data scientists\n'
             ' Document and present findings\n'
             ' Contribute to real-world ML projects\n'
             ' Participate in code reviews and team discussions\n'
             '\n'
             '\n'
             'JOINING DETAILS\n'
             '\n'
             'Expected Joining Date: Immediate or upon mutual agreement\n'
             '\n'
             'Required Documents:\n'
             ' Resume/CV\n'
             ' Academic Credentials (10th, 12th, Degree marksheets)\n'
             ' Valid ID Proof (Aadhaar/Passport/DL)\n'
             ' Educational Certificate\n'
             ' Medical Fitness Certificate\n'
             '\n'
             'Pre-joining Formalities:\n'
             ' Medical Test: Required before joining\n'
             ' Background Verification: Will be conducted\n'
             ' Document Verification: Will be conducted\n'
             '\n'
             '\n'
             'TERMS & CONDITIONS\n'
             '\n'
             ' This offer is subject to final verification of credentials\n'
             ' Background check clearance is mandatory\n'
             ' Attendance is mandatory with 90% threshold\n'
             ' Compliance with company policies is required\n'
             ' Non-disclosure agreement (NDA) must be signed\n'
             ' Internship period is non-extendable unless mutually agreed\n'
             '\n'
             '\n'
             'ACTION REQUIRED\n'
             '\n'
             'Please confirm your acceptance within 7 days of receiving this offer.\n'
             'For any queries, please contact: hr@acmecorp.com\n'
             'Phone: +91-XXXXXXXXXX\n'
             '\n'
             'We look forward to having you in our team!',
             'full-time',
             '70000.00',
             'accepted',
             '2026-01-21 22:41:37')],
 'candidate_recommendations': []}


def run_sql_file(cursor, path):
    import pymysql.err as _pym_err

    with open(path, 'r', encoding='utf-8') as f:
        raw_sql = f.read()

    # Remove comment lines to avoid semicolon parsing issues inside comments.
    lines = []
    for line in raw_sql.splitlines():
        if line.strip().startswith('--'):
            continue
        lines.append(line)

    sql = "\n".join(lines)
    statements = [s.strip() for s in sql.split(';') if s.strip()]

    for stmt in statements:
        try:
            cursor.execute(stmt)
        except _pym_err.OperationalError as e:
            if e.args and e.args[0] in (1050,):
                continue
            raise


def reseed_data(cursor):
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

    # Clear all target tables first.
    for table in reversed(TABLES):
        cursor.execute(f"DELETE FROM `{table}`")

    # Insert snapshot rows in parent->child order.
    for table in INSERT_ORDER:
        rows = DATA.get(table, [])
        if not rows:
            continue

        cols = COLUMNS[table]
        col_sql = ", ".join(f"`{c}`" for c in cols)
        ph = ", ".join(["%s"] * len(cols))
        cursor.executemany(f"INSERT INTO `{table}` ({col_sql}) VALUES ({ph})", rows)

        # Keep auto-increment pointer correct if the table has an *_id PK in first column.
        first_col = cols[0] if cols else None
        if first_col and first_col.endswith('_id'):
            cursor.execute(f"SELECT MAX(`{first_col}`) FROM `{table}`")
            max_id = cursor.fetchone()[0] or 0
            cursor.execute(f"ALTER TABLE `{table}` AUTO_INCREMENT = %s", (int(max_id) + 1,))

    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")


def main():
    cfg = Config()

    conn = pymysql.connect(
        host=cfg.MYSQL_HOST,
        user=cfg.MYSQL_USER,
        password=cfg.MYSQL_PASSWORD,
        charset='utf8mb4',
        autocommit=True,
    )
    cur = conn.cursor()

    cur.execute(f"CREATE DATABASE IF NOT EXISTS {cfg.MYSQL_DB} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    cur.execute(f"USE {cfg.MYSQL_DB};")

    print('Applying schema...')
    run_sql_file(cur, SCHEMA_PATH)
    print('Schema applied.')

    reseed_data(cur)
    conn.commit()

    print('Seed complete. Row counts:')
    for table in TABLES:
        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
        print(f"- {table}: {cur.fetchone()[0]}")

    cur.close()
    conn.close()


if __name__ == '__main__':
    main()
