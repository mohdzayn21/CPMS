"""
BEGINNER NOTE:
- File: app.py
- Purpose: This file is part of the placement system and contains core logic for that module.
- How it works: Read top-to-bottom. Imports -> configuration/setup -> helper functions/classes -> feature logic.
- Tip: Start by understanding function names and route names, then trace inputs/outputs.
"""

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os
from datetime import datetime, timedelta
import uuid
import secrets

app = Flask(__name__)

# Configuration
app.config.from_object('config.Config')

# Initialize MySQL
mysql = MySQL(app)

# Import ML and NLP modules
import sys
sys.path.append(os.path.dirname(__file__))
from ml.recommender import JobRecommender
from nlp.resume_generator import ResumeGenerator

# Initialize AI modules
recommender = JobRecommender()
resume_generator = ResumeGenerator()

# ============================================
# AUTHENTICATION DECORATORS
# ============================================

# Beginner: Blocks access unless the user is logged in (session contains user_id).
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Beginner: Reusable guard to allow only one role (student/company/admin) to access a route.
def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please login to access this page', 'warning')
                return redirect(url_for('login'))
            if session.get('role') != role:
                flash('Access denied', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Beginner: Prevents unapproved accounts from using protected pages.
def approved_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('is_approved'):
            flash('Your account is pending approval', 'warning')
            return redirect(url_for('pending_approval'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.route('/')
# Beginner: Entry route; sends logged-in users to dashboard, others to login page.
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
# Beginner: Handles account creation, hashes password, and creates role-specific profile rows.
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')

        if not email or not password or not role:
            flash('Please provide email, password and role', 'warning')
            return redirect(url_for('register'))
        
        cursor = mysql.connection.cursor()
        
        # Check if user exists
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            flash('Email already registered', 'danger')
            return redirect(url_for('register'))
        
        # Hash password
        password_hash = generate_password_hash(password)
        
        # Auto-approve admin, others need approval
        is_approved = (role == 'admin')
        
        # Insert user
        cursor.execute(
            "INSERT INTO users (email, password_hash, role, is_approved) VALUES (%s, %s, %s, %s)",
            (email, password_hash, role, is_approved)
        )
        mysql.connection.commit()
        
        user_id = cursor.lastrowid

        # Create profile based on role
        if role == 'student':
            cursor.execute(
                "INSERT INTO student_profiles (user_id, full_name) VALUES (%s, %s)",
                (user_id, request.form.get('full_name', 'New Student'))
            )
        elif role == 'company':
            cursor.execute(
                "INSERT INTO company_profiles (user_id, company_name) VALUES (%s, %s)",
                (user_id, request.form.get('company_name', 'New Company'))
            )
        
        mysql.connection.commit()
        cursor.close()
        
        flash('Registration successful! Please wait for admin approval.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/api/check-email', methods=['POST'])
# Beginner: Small AJAX endpoint used by register form to check email availability.
def check_email():
    """Check if email already exists - for real-time validation"""
    email = request.form.get('email', '').strip()
    
    if not email:
        return jsonify({'exists': False, 'valid': False})
    
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT user_id FROM users WHERE LOWER(email) = LOWER(%s)", (email,))
    user = cursor.fetchone()
    cursor.close()
    
    exists = user is not None
    return jsonify({'exists': exists, 'email': email})

@app.route('/login', methods=['GET', 'POST'])
# Beginner: Verifies credentials and stores user info in session for future requests.
def login():
    if request.method == 'POST':
        # Support both `email` (used in the template) and `username` (legacy)
        username = request.form.get('username') or request.form.get('email')
        password = request.form.get('password')

        # Validate input exists to avoid BadRequestKeyError
        if not username or not password:
            flash('Please provide email/roll number and password', 'warning')
            return redirect(url_for('login'))
        
        cursor = mysql.connection.cursor()
        
        # Try to find user by email first
        cursor.execute("SELECT * FROM users WHERE email = %s", (username,))
        user = cursor.fetchone()
        
        cursor.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['email'] = user[1]
            session['role'] = user[3]
            session['is_approved'] = bool(user[4])
            
            flash(f'Welcome back!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
# Beginner: Clears session so the user is logged out everywhere.
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('index'))

@app.route('/forgot-password', methods=['GET', 'POST'])
# Beginner: Creates a secure reset token and stores expiry time in DB.
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        
        if not email:
            flash('Please provide your email address', 'warning')
            return redirect(url_for('forgot_password'))
        
        cursor = mysql.connection.cursor()
        
        # Check if user exists
        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        
        if not user:
            # Don't reveal if email exists or not (security best practice)
            flash('If an account exists with this email, you will receive a password reset link shortly.', 'success')
            cursor.close()
            return render_template('forgot_password.html')
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        expiry_time = datetime.now() + timedelta(hours=1)  # Token valid for 1 hour
        
        # Update user with reset token
        cursor.execute(
            "UPDATE users SET reset_token = %s, reset_token_expiry = %s WHERE email = %s",
            (reset_token, expiry_time, email)
        )
        mysql.connection.commit()
        cursor.close()
        
        # In a real application, you would send an email here
        # For now, we'll show a success message
        flash('If an account exists with this email, you will receive a password reset link shortly.', 'success')
        
        # For development: show the reset link (in production, send via email)
        flash(f'Reset Link (for development): {url_for("reset_password", token=reset_token, _external=True)}', 'info')
        
        return render_template('forgot_password.html')
    
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
# Beginner: Validates reset token and writes the new hashed password.
def reset_password(token):
    cursor = mysql.connection.cursor()
    
    # Check if token is valid and not expired
    cursor.execute(
        "SELECT user_id, email FROM users WHERE reset_token = %s AND reset_token_expiry > %s",
        (token, datetime.now())
    )
    user = cursor.fetchone()
    
    if not user:
        flash('Invalid or expired reset link', 'danger')
        cursor.close()
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not password or not confirm_password:
            flash('Please provide both password and confirm password', 'warning')
            return render_template('reset_password.html', token=token)
        
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return render_template('reset_password.html', token=token)
        
        if len(password) < 8:
            flash('Password must be at least 8 characters long', 'warning')
            return render_template('reset_password.html', token=token)
        
        # Hash new password
        password_hash = generate_password_hash(password)
        
        # Update password and clear reset token
        cursor.execute(
            "UPDATE users SET password_hash = %s, reset_token = NULL, reset_token_expiry = NULL WHERE user_id = %s",
            (password_hash, user[0])
        )
        mysql.connection.commit()
        cursor.close()
        
        flash('Password reset successfully! You can now login with your new password.', 'success')
        return redirect(url_for('login'))
    
    cursor.close()
    return render_template('reset_password.html', token=token)

@app.route('/pending-approval')
@login_required
# Beginner: Simple page shown when account exists but admin approval is pending.
def pending_approval():
    return render_template('pending_approval.html')

# ============================================
# DASHBOARD ROUTES
# ============================================

@app.route('/dashboard')
@login_required
@approved_required
# Beginner: Central router; redirects user to role-specific dashboard.
def dashboard():
    role = session.get('role')
    
    if role == 'student':
        return redirect(url_for('student_dashboard'))
    elif role == 'company':
        return redirect(url_for('company_dashboard'))
    elif role == 'admin':
        return redirect(url_for('admin_dashboard'))
    
    return redirect(url_for('index'))

# Continue in next artifact due to length...
# Student Dashboard and Profile Routes

@app.route('/student/dashboard')
@login_required
@approved_required
@role_required('student')
# Beginner: Student home page with profile completion, jobs, and recommendation summary.
def student_dashboard():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile
    cursor.execute("""
        SELECT * FROM student_profiles WHERE user_id = %s
    """, (user_id,))
    profile = cursor.fetchone()
    
    if not profile:
        flash('Please complete your profile first', 'warning')
        return redirect(url_for('student_profile'))
    
    profile_dict = {
        'profile_id': profile[0],
        'full_name': profile[2],
        'technical_skills': profile[9] or '',
        'degree': profile[5] or '',
        'branch': profile[6] or '',
        'cgpa': profile[8] or 0,
        'profile_completion': profile[16] or 0
    }
    
    # Get job recommendations
    cursor.execute("""
        SELECT jr.*, jp.job_title, jp.required_skills, jp.location, 
               cp.company_name
        FROM job_recommendations jr
        JOIN job_postings jp ON jr.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jr.student_id = %s AND jp.is_active = 1
        ORDER BY jr.match_score DESC
        LIMIT 5
    """, (profile[0],))
    recommendations = cursor.fetchall()
    # If no recommendations exist yet, try regenerating them from profile
    if not recommendations:
        try:
            regenerate_recommendations_for_student(profile[0])
            cursor = mysql.connection.cursor()
            cursor.execute("""
                SELECT jr.*, jp.job_title, jp.required_skills, jp.location, 
                       cp.company_name
                FROM job_recommendations jr
                JOIN job_postings jp ON jr.job_id = jp.job_id
                JOIN company_profiles cp ON jp.company_id = cp.company_id
                WHERE jr.student_id = %s AND jp.is_active = 1
                ORDER BY jr.match_score DESC
                LIMIT 5
            """, (profile[0],))
            recommendations = cursor.fetchall()
        except Exception:
            # If recommendation generation fails, proceed without crashing
            recommendations = []
    
    # Get recent applications
    cursor.execute("""
        SELECT ja.*, jp.job_title, cp.company_name
        FROM job_applications ja
        JOIN job_postings jp ON ja.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE ja.student_id = %s
        ORDER BY ja.applied_at DESC
        LIMIT 5
    """, (profile[0],))
    applications = cursor.fetchall()
    
    # Get pending offers
    cursor.execute("""
        SELECT o.*, jp.job_title, cp.company_name
        FROM offers o
        JOIN job_postings jp ON o.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE o.student_id = %s AND o.status = 'pending'
        ORDER BY o.created_at DESC
    """, (profile[0],))
    offers = cursor.fetchall()
    
    cursor.close()
    
    return render_template('student_dashboard.html',
                         profile=profile_dict,
                         recommendations=recommendations,
                         applications=applications,
                         offers=offers)

@app.route('/student/profile', methods=['GET', 'POST'])
@login_required
@approved_required
@role_required('student')
# Beginner: Reads/updates student profile fields used in matching and resume generation.
def student_profile():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    if request.method == 'POST':
        # Update profile
        full_name = request.form.get('full_name', '')
        phone = request.form.get('phone', '')
        college_name = request.form.get('college_name', '')
        degree = request.form.get('degree', '')
        branch = request.form.get('branch', '')
        graduation_year = request.form.get('graduation_year', '')
        cgpa = request.form.get('cgpa', 0)
        technical_skills = request.form.get('technical_skills', '')
        non_technical_skills = request.form.get('non_technical_skills', '')
        projects = request.form.get('projects', '')
        certifications = request.form.get('certifications', '')
        internships = request.form.get('internships', '')
        career_interests = request.form.get('career_interests', '')
        preferred_location = request.form.get('preferred_location', '')
        
        # Clean "None" prefixes from text fields
        def clean_none_prefix(text):
            if text and text.lower().strip().startswith('none'):
                return text[4:].strip()
            return text
        
        non_technical_skills = clean_none_prefix(non_technical_skills)
        projects = clean_none_prefix(projects)
        certifications = clean_none_prefix(certifications)
        career_interests = clean_none_prefix(career_interests)
        
        # Calculate profile completion
        fields = [full_name, phone, college_name, degree, branch, 
                 technical_skills, projects, career_interests]
        filled = sum(1 for f in fields if f)
        completion = int((filled / len(fields)) * 100)
        
        # Update student profile
        cursor.execute("""
            UPDATE student_profiles 
            SET full_name = %s, phone = %s, college_name = %s, degree = %s,
                branch = %s, graduation_year = %s, cgpa = %s,
                technical_skills = %s, non_technical_skills = %s,
                projects = %s, certifications = %s, internships = %s,
                career_interests = %s, preferred_location = %s,
                profile_completion = %s
            WHERE user_id = %s
        """, (full_name, phone, college_name, degree, branch, graduation_year,
              cgpa, technical_skills, non_technical_skills, projects,
              certifications, internships, career_interests, preferred_location,
              completion, user_id))
        
        mysql.connection.commit()
        
        # Regenerate recommendations after profile update
        cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
        profile_id = cursor.fetchone()[0]
        regenerate_recommendations_for_student(profile_id)
        
        flash('Profile updated successfully! Job recommendations refreshed.', 'success')
        return redirect(url_for('student_dashboard'))
    
    # Get current profile
    cursor.execute("SELECT * FROM student_profiles WHERE user_id = %s", (user_id,))
    profile = cursor.fetchone()
    cursor.close()
    
    return render_template('student_profile.html', profile=profile)

@app.route('/student/resume')
@login_required
@approved_required
@role_required('student')
# Beginner: Builds AI-generated resume preview text/html from student profile data.
def student_resume():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile
    cursor.execute("""
        SELECT sp.*, u.email FROM student_profiles sp
        JOIN users u ON sp.user_id = u.user_id
        WHERE sp.user_id = %s
    """, (user_id,))
    profile_data = cursor.fetchone()
    cursor.close()
    
    if not profile_data:
        flash('Please complete your profile first', 'warning')
        return redirect(url_for('student_profile'))
    
    # Convert to dict
    profile = {
        'full_name': profile_data[2],
        'email': profile_data[21],
        'phone': profile_data[3],
        'college_name': profile_data[4],
        'degree': profile_data[5],
        'branch': profile_data[6],
        'graduation_year': profile_data[7],
        'cgpa': profile_data[8],
        'technical_skills': profile_data[9] or '',
        'non_technical_skills': profile_data[10] or '',
        'projects': profile_data[11] or '',
        'certifications': profile_data[12] or '',
        'internships': profile_data[13] or '',
        'career_interests': profile_data[14] or ''
    }
    
    # Generate resume
    resume_text = resume_generator.generate_resume_text(profile)
    resume_html = resume_generator.generate_resume_html(profile)
    
    return render_template('student_resume.html', 
                         resume_text=resume_text,
                         resume_html=resume_html)
# Add these imports at the top of app.py if not already there:
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_file

# ==========================================
# Add this route in the STUDENT ROUTES section
# Add it RIGHT AFTER the @app.route('/student/resume') function
# ==========================================

@app.route('/student/resume/download-pdf')
@login_required
@approved_required
@role_required('student')
# Beginner: Generates PDF in memory and streams it as a downloadable file.
def download_resume_pdf():
    """Download resume as PDF"""
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile
    cursor.execute("""
        SELECT sp.*, u.email FROM student_profiles sp
        JOIN users u ON sp.user_id = u.user_id
        WHERE sp.user_id = %s
    """, (user_id,))
    profile_data = cursor.fetchone()
    cursor.close()
    
    if not profile_data:
        flash('Please complete your profile first', 'warning')
        return redirect(url_for('student_profile'))
    
    # Convert to dict
    profile = {
        'full_name': profile_data[2],
        'email': profile_data[21],
        'phone': profile_data[3],
        'college_name': profile_data[4],
        'degree': profile_data[5],
        'branch': profile_data[6],
        'graduation_year': profile_data[7],
        'cgpa': profile_data[8],
        'technical_skills': profile_data[9] or '',
        'non_technical_skills': profile_data[10] or '',
        'projects': profile_data[11] or '',
        'certifications': profile_data[12] or '',
        'internships': profile_data[13] or '',
        'career_interests': profile_data[14] or ''
    }
    
    # Generate PDF
    pdf_buffer = resume_generator.generate_resume_pdf(profile)
    
    # Return as downloadable PDF
    return send_file(
        pdf_buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"{profile['full_name']}_resume.pdf"
    )

@app.route('/student/jobs')
@login_required
@approved_required
@role_required('student')
# Beginner: Shows active jobs and recommendation scores for the logged-in student.
def student_jobs():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile
    cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
    profile = cursor.fetchone()
    
    if not profile:
        flash('Please complete your profile first', 'warning')
        return redirect(url_for('student_profile'))
    
    student_id = profile[0]
    
    # Get recommended jobs with explicit columns to avoid index confusion
    cursor.execute("""
        SELECT jr.match_score AS match_score,
               jp.job_id AS job_id,
               jp.job_title AS job_title,
               jp.description AS description,
               jp.required_skills AS required_skills,
               jp.location AS location,
               jp.salary_min AS salary_min,
               jp.salary_max AS salary_max,
               jp.job_type AS job_type,
               cp.company_name AS company_name
        FROM job_recommendations jr
        JOIN job_postings jp ON jr.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jr.student_id = %s AND jp.is_active = 1
        ORDER BY jr.match_score DESC
    """, (student_id,))
    jobs = cursor.fetchall()
    
    # Get applied job IDs
    cursor.execute("""
        SELECT job_id FROM job_applications WHERE student_id = %s
    """, (student_id,))
    applied_jobs = [row[0] for row in cursor.fetchall()]
    
    cursor.close()
    
    return render_template('student_jobs.html', jobs=jobs, applied_jobs=applied_jobs)

@app.route('/student/apply/<int:job_id>', methods=['POST'])
@login_required
@approved_required
@role_required('student')
# Beginner: Creates application record (if valid) linking student to selected job.
def apply_job(job_id):
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile
    cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
    profile = cursor.fetchone()
    student_id = profile[0]
    
    # Get job and company info
    cursor.execute("""
        SELECT company_id FROM job_postings WHERE job_id = %s
    """, (job_id,))
    job = cursor.fetchone()
    company_id = job[0]
    
    # Get match score
    cursor.execute("""
        SELECT match_score FROM job_recommendations 
        WHERE student_id = %s AND job_id = %s
    """, (student_id, job_id))
    rec = cursor.fetchone()
    match_score = rec[0] if rec else 0
    
    # Check if already applied
    cursor.execute("""
        SELECT * FROM job_applications 
        WHERE student_id = %s AND job_id = %s
    """, (student_id, job_id))
    
    if cursor.fetchone():
        flash('You have already applied for this job', 'warning')
    else:
        # Apply for job
        cursor.execute("""
            INSERT INTO job_applications 
            (job_id, student_id, company_id, match_score)
            VALUES (%s, %s, %s, %s)
        """, (job_id, student_id, company_id, match_score))
        mysql.connection.commit()
        flash('Application submitted successfully!', 'success')
    
    cursor.close()
    return redirect(url_for('student_jobs'))

@app.route('/student/applications')
@login_required
@approved_required
@role_required('student')
# Beginner: Lists all jobs the student has applied for with statuses.
def student_applications():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile
    cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
    profile = cursor.fetchone()
    student_id = profile[0]
    
    # Get all applications
    cursor.execute("""
        SELECT ja.*, jp.job_title, jp.location, cp.company_name
        FROM job_applications ja
        JOIN job_postings jp ON ja.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE ja.student_id = %s
        ORDER BY ja.applied_at DESC
    """, (student_id,))
    applications = cursor.fetchall()
    
    cursor.close()
    return render_template('student_applications.html', applications=applications)

@app.route('/student/offers')
@login_required
@approved_required
@role_required('student')
# Beginner: Lists offers received by the student and current response status.
def student_offers():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile
    cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
    profile = cursor.fetchone()
    student_id = profile[0]
    
    # Get all offers
    cursor.execute("""
        SELECT o.*, jp.job_title, cp.company_name
        FROM offers o
        JOIN job_postings jp ON o.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE o.student_id = %s
        ORDER BY o.created_at DESC
    """, (student_id,))
    offers = cursor.fetchall()
    
    cursor.close()
    return render_template('student_offers.html', offers=offers)

@app.route('/student/offer/<int:offer_id>/<action>', methods=['POST'])
@login_required
@approved_required
@role_required('student')
# Beginner: Updates offer status to accepted/rejected based on student action.
def respond_offer(offer_id, action):
    if action not in ['accept', 'reject']:
        flash('Invalid action', 'danger')
        return redirect(url_for('student_offers'))
    
    cursor = mysql.connection.cursor()
    
    # Update offer status
    cursor.execute("""
        UPDATE offers SET status = %s WHERE offer_id = %s
    """, (action + 'ed', offer_id))
    
    mysql.connection.commit()
    cursor.close()
    
    flash(f'Offer {action}ed successfully!', 'success')
    return redirect(url_for('student_offers'))

@app.route('/student/offer/<int:offer_id>')
@login_required
@role_required('student')
# Beginner: Shows detailed view for one offer after ownership check.
def view_offer(offer_id):
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get student profile ID
    cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
    student_profile = cursor.fetchone()
    
    if not student_profile:
        flash('Student profile not found', 'danger')
        return redirect(url_for('student_dashboard'))
    
    student_id = student_profile[0]
    
    # Get offer details
    cursor.execute("""
        SELECT o.*, jp.job_title, jp.description, jp.required_skills, jp.location, 
               jp.salary_min, jp.salary_max, cp.company_name, cp.company_id
        FROM offers o
        JOIN job_postings jp ON o.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE o.offer_id = %s AND o.student_id = %s
    """, (offer_id, student_id))
    
    offer = cursor.fetchone()
    cursor.close()
    
    if not offer:
        flash('Offer not found', 'warning')
        return redirect(url_for('student_offers'))
    
    return render_template('offer_detail.html', offer=offer)

# Helper function
# Beginner: Recomputes top job matches for one student using TF-IDF similarity.
def regenerate_recommendations_for_student(student_id):
    """Regenerate job recommendations when student updates profile"""
    cursor = mysql.connection.cursor()
    
    # Get student profile
    cursor.execute("SELECT * FROM student_profiles WHERE profile_id = %s", (student_id,))
    profile_data = cursor.fetchone()
    
    profile = {
        'technical_skills': profile_data[9] or '',
        'degree': profile_data[5] or '',
        'branch': profile_data[6] or '',
        'projects': profile_data[11] or '',
        'certifications': profile_data[12] or '',
        'internships': profile_data[13] or '',
        'career_interests': profile_data[14] or '',
        'non_technical_skills': profile_data[10] or ''
    }
    
    # Get all active jobs
    cursor.execute("""
        SELECT jp.*, cp.company_name 
        FROM job_postings jp
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jp.is_active = 1
    """)
    jobs_data = cursor.fetchall()
    
    jobs = []
    for job in jobs_data:
        jobs.append({
            'job_id': job[0],
            'job_title': job[2],
            'required_skills': job[4] or '',
            'description': job[3] or '',
            'qualification': job[5] or '',
            'company_name': job[13]
        })
    
    # Generate recommendations
    recommendations = recommender.recommend_jobs_for_student(profile, jobs, top_n=20)
    
    # Delete old recommendations
    cursor.execute("DELETE FROM job_recommendations WHERE student_id = %s", (student_id,))
    
    # Insert new recommendations
    inserted = 0
    for rec in recommendations:
        if rec['match_score'] >= app.config['MIN_MATCH_SCORE']:
            cursor.execute("""
                INSERT INTO job_recommendations (student_id, job_id, match_score)
                VALUES (%s, %s, %s)
            """, (student_id, rec['job_id'], rec['match_score']))
            inserted += 1

    # If no recommendations met the threshold, insert top 5 to provide results
    if inserted == 0 and recommendations:
        for rec in recommendations[:5]:
            cursor.execute("""
                INSERT INTO job_recommendations (student_id, job_id, match_score)
                VALUES (%s, %s, %s)
            """, (student_id, rec['job_id'], rec['match_score']))
    
    mysql.connection.commit()
    cursor.close()
    # Company Dashboard and Job Management Routes

@app.route('/company/dashboard')
@login_required
@approved_required
@role_required('company')
# Beginner: Company home page summarizing posted jobs, applications, and shortlist counts.
def company_dashboard():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get company profile
    cursor.execute("SELECT * FROM company_profiles WHERE user_id = %s", (user_id,))
    company_data = cursor.fetchone()
    company_id = company_data[0]
    
    # Get active jobs count
    cursor.execute("""
        SELECT COUNT(*) FROM job_postings 
        WHERE company_id = %s AND is_active = 1
    """, (company_id,))
    active_jobs = cursor.fetchone()[0]
    
    # Get total applications
    cursor.execute("""
        SELECT COUNT(*) FROM job_applications WHERE company_id = %s
    """, (company_id,))
    total_applications = cursor.fetchone()[0]
    
    # Get shortlisted count
    cursor.execute("""
        SELECT COUNT(*) FROM job_applications 
        WHERE company_id = %s AND status = 'shortlisted'
    """, (company_id,))
    shortlisted = cursor.fetchone()[0]
    
    # Get selected count
    cursor.execute("""
        SELECT COUNT(*) FROM job_applications 
        WHERE company_id = %s AND status = 'selected'
    """, (company_id,))
    selected = cursor.fetchone()[0]
    
    # Get recent applications
    cursor.execute("""
        SELECT ja.*, jp.job_title, sp.full_name, sp.cgpa
        FROM job_applications ja
        JOIN job_postings jp ON ja.job_id = jp.job_id
        JOIN student_profiles sp ON ja.student_id = sp.profile_id
        WHERE ja.company_id = %s
        ORDER BY ja.applied_at DESC
        LIMIT 10
    """, (company_id,))
    recent_applications = cursor.fetchall()
    
    cursor.close()
    
    return render_template('company_dashboard.html',
                         company=company_data,
                         stats={
                             'active_jobs': active_jobs,
                             'total_applications': total_applications,
                             'shortlisted': shortlisted,
                             'selected': selected
                         },
                         recent_applications=recent_applications)

@app.route('/company/profile', methods=['GET', 'POST'])
@login_required
@approved_required
@role_required('company')
# Beginner: Reads/updates company profile displayed to students/admin.
def company_profile():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    if request.method == 'POST':
        company_name = request.form.get('company_name', '')
        industry = request.form.get('industry', '')
        website = request.form.get('website', '')
        phone = request.form.get('phone', '')
        address = request.form.get('address', '')
        description = request.form.get('description', '')
        
        cursor.execute("""
            UPDATE company_profiles 
            SET company_name = %s, industry = %s, website = %s,
                phone = %s, address = %s, description = %s
            WHERE user_id = %s
        """, (company_name, industry, website, phone, address, description, user_id))
        
        mysql.connection.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('company_dashboard'))
    
    cursor.execute("SELECT * FROM company_profiles WHERE user_id = %s", (user_id,))
    company = cursor.fetchone()
    cursor.close()
    
    return render_template('company_profile.html', company=company)

@app.route('/company/jobs')
@login_required
@approved_required
@role_required('company')
# Beginner: Lists jobs posted by the logged-in company user.
def company_jobs():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get company ID
    cursor.execute("SELECT company_id FROM company_profiles WHERE user_id = %s", (user_id,))
    company_id = cursor.fetchone()[0]
    
    # Get all jobs
    cursor.execute("""
        SELECT jp.*,
               (SELECT COUNT(*) FROM job_applications WHERE job_id = jp.job_id) as application_count
        FROM job_postings jp
        WHERE jp.company_id = %s
        ORDER BY jp.created_at DESC
    """, (company_id,))
    jobs = cursor.fetchall()
    
    cursor.close()
    return render_template('company_jobs.html', jobs=jobs)

@app.route('/company/job/create', methods=['GET', 'POST'])
@login_required
@approved_required
@role_required('company')
# Beginner: Inserts a new job posting and can trigger candidate recommendation refresh.
def create_job():
    if request.method == 'POST':
        cursor = mysql.connection.cursor()
        user_id = session['user_id']
        
        # Get company ID
        cursor.execute("SELECT company_id FROM company_profiles WHERE user_id = %s", (user_id,))
        company_id = cursor.fetchone()[0]
        
        job_title = request.form.get('job_title')
        description = request.form.get('description', '')
        required_skills = request.form.get('required_skills', '')
        qualification = request.form.get('qualification', '')
        experience_required = request.form.get('experience_required', '')
        location = request.form.get('location', '')
        salary_min = request.form.get('salary_min', 0)
        salary_max = request.form.get('salary_max', 0)
        job_type = request.form.get('job_type', 'full-time')
        
        # Insert job
        cursor.execute("""
            INSERT INTO job_postings 
            (company_id, job_title, description, required_skills, qualification,
             experience_required, location, salary_min, salary_max, job_type, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (company_id, job_title, description, required_skills, qualification,
              experience_required, location, salary_min, salary_max, job_type, True))
        
        job_id = cursor.lastrowid
        mysql.connection.commit()
        
        # Generate recommendations for this job
        regenerate_recommendations_for_job(job_id)
        
        flash('Job posted successfully! Candidate recommendations generated.', 'success')
        cursor.close()
        return redirect(url_for('company_jobs'))
    
    return render_template('create_job.html')

@app.route('/company/job/<int:job_id>/edit', methods=['GET', 'POST'])
@login_required
@approved_required
@role_required('company')
# Beginner: Updates an existing job and refreshes related recommendation data.
def edit_job(job_id):
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Verify ownership
    cursor.execute("""
        SELECT jp.* FROM job_postings jp
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jp.job_id = %s AND cp.user_id = %s
    """, (job_id, user_id))
    job = cursor.fetchone()
    
    if not job:
        flash('Job not found or access denied', 'danger')
        return redirect(url_for('company_jobs'))
    
    if request.method == 'POST':
        job_title = request.form['job_title']
        description = request.form.get('description', '')
        required_skills = request.form['required_skills']
        qualification = request.form.get('qualification', '')
        experience_required = request.form.get('experience_required', '')
        location = request.form.get('location', '')
        salary_min = request.form.get('salary_min', 0)
        salary_max = request.form.get('salary_max', 0)
        is_active = 'is_active' in request.form
        
        cursor.execute("""
            UPDATE job_postings 
            SET job_title = %s, description = %s, required_skills = %s,
                qualification = %s, experience_required = %s, location = %s,
                salary_min = %s, salary_max = %s, is_active = %s
            WHERE job_id = %s
        """, (job_title, description, required_skills, qualification,
              experience_required, location, salary_min, salary_max, is_active, job_id))
        
        mysql.connection.commit()
        
        # Regenerate recommendations
        if is_active:
            regenerate_recommendations_for_job(job_id)
        
        flash('Job updated successfully!', 'success')
        cursor.close()
        return redirect(url_for('company_jobs'))
    
    cursor.close()
    return render_template('edit_job.html', job=job)

@app.route('/company/job/<int:job_id>/delete', methods=['POST'])
@login_required
@approved_required
@role_required('company')
# Beginner: Soft/hard deletes job record depending on route logic and constraints.
def delete_job(job_id):
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Verify ownership
    cursor.execute("""
        SELECT jp.job_id FROM job_postings jp
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jp.job_id = %s AND cp.user_id = %s
    """, (job_id, user_id))
    
    if cursor.fetchone():
        cursor.execute("DELETE FROM job_postings WHERE job_id = %s", (job_id,))
        mysql.connection.commit()
        flash('Job deleted successfully!', 'success')
    else:
        flash('Job not found or access denied', 'danger')
    
    cursor.close()
    return redirect(url_for('company_jobs'))

@app.route('/company/job/<int:job_id>/candidates')
@login_required
@approved_required
@role_required('company')
# Beginner: Shows recommended candidates and applicant list for one job.
def job_candidates(job_id):
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Verify ownership and get job
    cursor.execute("""
        SELECT jp.* FROM job_postings jp
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jp.job_id = %s AND cp.user_id = %s
    """, (job_id, user_id))
    job = cursor.fetchone()
    
    if not job:
        flash('Job not found or access denied', 'danger')
        return redirect(url_for('company_jobs'))
    
    # Get all available students with their profile info
    cursor.execute("""
        SELECT sp.profile_id, sp.full_name, sp.degree, sp.branch, sp.cgpa,
               sp.technical_skills, sp.phone, u.email, sp.graduation_year,
               sp.preferred_location
        FROM student_profiles sp
        JOIN users u ON sp.user_id = u.user_id
        WHERE u.is_approved = TRUE
        ORDER BY sp.cgpa DESC
    """)
    candidates = cursor.fetchall()
    
    cursor.close()
    return render_template('job_candidates.html', job=job, candidates=candidates)

# UPDATED ROUTE - Includes salary_offered field
# Replace the existing create_offer route with this one

@app.route('/company/offer/<int:job_id>/<int:student_id>', methods=['POST'])
@login_required
@approved_required
@role_required('company')
# Beginner: Creates a direct offer for a student against a specific job.
def create_offer(job_id, student_id):
    """Create a job offer for a student"""
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    try:
        # Verify company ownership
        cursor.execute("""
            SELECT cp.company_id FROM company_profiles cp
            WHERE cp.user_id = %s
        """, (user_id,))
        company_result = cursor.fetchone()
        
        if not company_result:
            flash('Company not found', 'danger')
            return redirect(url_for('company_jobs'))
        
        company_id = company_result[0]
        
        # Verify job exists and belongs to this company
        cursor.execute("""
            SELECT job_id FROM job_postings 
            WHERE job_id = %s AND company_id = %s AND is_active = 1
        """, (job_id, company_id))
        
        if not cursor.fetchone():
            flash('Job not found or access denied', 'danger')
            cursor.close()
            return redirect(url_for('company_jobs'))
        
        # Verify student exists
        cursor.execute("""
            SELECT profile_id FROM student_profiles 
            WHERE profile_id = %s
        """, (student_id,))
        
        if not cursor.fetchone():
            flash('Student not found', 'danger')
            cursor.close()
            return redirect(url_for('job_candidates', job_id=job_id))
        
        # Check if offer already exists for this student-job combination
        cursor.execute("""
            SELECT offer_id FROM offers 
            WHERE job_id = %s AND student_id = %s
        """, (job_id, student_id))
        
        if cursor.fetchone():
            flash('Offer already exists for this student', 'warning')
            cursor.close()
            return redirect(url_for('job_candidates', job_id=job_id))
        
        # Get form data
        offer_details = request.form.get('offer_details', '').strip()
        offer_type = request.form.get('offer_type', '').strip()
        salary_offered = request.form.get('salary_offered', None)
        
        # Validate required fields
        if not offer_details:
            flash('Offer details are required', 'warning')
            cursor.close()
            return redirect(url_for('job_candidates', job_id=job_id))
        
        if not offer_type:
            flash('Offer type is required', 'warning')
            cursor.close()
            return redirect(url_for('job_candidates', job_id=job_id))
        
        # Validate offer type
        valid_types = ['internship', 'full-time', 'contract', 'part-time']
        if offer_type not in valid_types:
            flash('Invalid offer type', 'danger')
            cursor.close()
            return redirect(url_for('job_candidates', job_id=job_id))
        
        # Convert salary to decimal if provided
        if salary_offered:
            try:
                salary_offered = float(salary_offered)
            except (ValueError, TypeError):
                salary_offered = None
        else:
            salary_offered = None
        
        # Insert the offer with all fields
        cursor.execute("""
            INSERT INTO offers 
            (job_id, student_id, company_id, offer_details, offer_type, salary_offered, status, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, 'pending', NOW())
        """, (job_id, student_id, company_id, offer_details, offer_type, salary_offered))
        
        mysql.connection.commit()
        
        flash('Job offer sent successfully! 🎉', 'success')
        
    except Exception as e:
        mysql.connection.rollback()
        print(f"Error creating offer: {str(e)}")
        flash(f'Error creating offer: {str(e)}', 'danger')
    
    finally:
        cursor.close()
    
    return redirect(url_for('job_candidates', job_id=job_id))

@app.route('/company/applications')
@login_required
@approved_required
@role_required('company')
# Beginner: Lists incoming applications for all jobs owned by this company.
def company_applications():
    cursor = mysql.connection.cursor()
    user_id = session['user_id']
    
    # Get company ID
    cursor.execute("SELECT company_id FROM company_profiles WHERE user_id = %s", (user_id,))
    company_id = cursor.fetchone()[0]
    
    # Get all applications
    cursor.execute("""
        SELECT ja.*, jp.job_title, sp.full_name, sp.degree, sp.branch,
               sp.cgpa, sp.technical_skills, sp.phone, u.email
        FROM job_applications ja
        JOIN job_postings jp ON ja.job_id = jp.job_id
        JOIN student_profiles sp ON ja.student_id = sp.profile_id
        JOIN users u ON sp.user_id = u.user_id
        WHERE ja.company_id = %s
        ORDER BY ja.applied_at DESC
    """, (company_id,))
    applications = cursor.fetchall()
    
    cursor.close()
    return render_template('company_applications.html', applications=applications)


@app.route('/job/<int:job_id>')
@login_required
@approved_required
# Beginner: Public/shared job details page used by multiple roles.
def job_details(job_id):
    cursor = mysql.connection.cursor()
    user_id = session.get('user_id')

    # Get job and company
    cursor.execute("""
        SELECT jp.*, cp.company_name, cp.company_id
        FROM job_postings jp
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jp.job_id = %s AND jp.is_active = 1
    """, (job_id,))
    job = cursor.fetchone()

    if not job:
        flash('Job not found or is no longer active', 'danger')
        return redirect(url_for('student_jobs'))

    # Check if student applied (if student)
    applied = False
    if session.get('role') == 'student':
        cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
        profile = cursor.fetchone()
        if profile:
            student_id = profile[0]
            cursor.execute("SELECT 1 FROM job_applications WHERE student_id = %s AND job_id = %s", (student_id, job_id))
            applied = bool(cursor.fetchone())

    cursor.close()
    return render_template('job_details.html', job=job, applied=applied)

@app.route('/company/application/<int:app_id>/update', methods=['POST'])
@login_required
@approved_required
@role_required('company')
# Beginner: Company updates application status (shortlisted/rejected/selected).
def update_application(app_id):
    status = request.form.get('status')
    
    if status not in ['applied', 'shortlisted', 'rejected', 'selected']:
        flash('Invalid status', 'danger')
        return redirect(url_for('company_applications'))
    
    cursor = mysql.connection.cursor()
    cursor.execute("""
        UPDATE job_applications SET status = %s WHERE application_id = %s
    """, (status, app_id))
    mysql.connection.commit()
    cursor.close()
    
    flash(f'Application {status} successfully!', 'success')
    return redirect(url_for('company_applications'))


@app.route('/company/application/<int:application_id>')
@login_required
@approved_required
@role_required('company')
# Beginner: Shows full application detail for company review.
def view_application(application_id):
    cursor = mysql.connection.cursor()
    # Fetch application with job and student details
    cursor.execute("""
        SELECT ja.*, jp.job_title, jp.description, jp.required_skills, jp.location, jp.salary_min, jp.salary_max,
               sp.full_name, u.email, sp.cgpa, sp.resume_path
        FROM job_applications ja
        JOIN job_postings jp ON ja.job_id = jp.job_id
        JOIN student_profiles sp ON ja.student_id = sp.profile_id
        JOIN users u ON sp.user_id = u.user_id
        WHERE ja.application_id = %s
    """, (application_id,))
    application = cursor.fetchone()
    cursor.close()

    if not application:
        flash('Application not found', 'warning')
        return redirect(url_for('company_applications'))

    return render_template('application_detail.html', application=application)

@app.route('/company/offer/send', methods=['POST'])
@login_required
@approved_required
@role_required('company')
# Beginner: Form endpoint to send offer details from company portal.
def send_offer():
    cursor = mysql.connection.cursor()
    application_id = request.form.get('application_id')
    offer_type = request.form.get('offer_type', '')
    offer_details = request.form.get('offer_details', '')
    salary_offered = request.form.get('salary_offered', 0)

    if not application_id or not offer_type:
        flash('Missing application id or offer type', 'warning')
        return redirect(url_for('company_applications'))
    
    # Get application details
    cursor.execute("""
        SELECT job_id, student_id, company_id FROM job_applications
        WHERE application_id = %s
    """, (application_id,))
    app = cursor.fetchone()
    
    # Insert offer
    cursor.execute("""
        INSERT INTO offers 
        (application_id, job_id, student_id, company_id, offer_type, 
         offer_details, salary_offered)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (application_id, app[0], app[1], app[2], offer_type, 
          offer_details, salary_offered))
    
    mysql.connection.commit()
    cursor.close()
    
    flash('Offer sent successfully!', 'success')
    return redirect(url_for('company_applications'))

# Helper function
# Beginner: Recomputes top candidate matches for a specific job.
def regenerate_recommendations_for_job(job_id):
    """Generate candidate recommendations when job is created/updated"""
    cursor = mysql.connection.cursor()
    
    # Get job details
    cursor.execute("SELECT * FROM job_postings WHERE job_id = %s", (job_id,))
    job_data = cursor.fetchone()
    
    job = {
        'job_id': job_data[0],
        'job_title': job_data[2],
        'description': job_data[3] or '',
        'required_skills': job_data[4] or '',
        'qualification': job_data[5] or ''
    }
    
    # Get all approved students
    cursor.execute("""
        SELECT sp.*, u.is_approved 
        FROM student_profiles sp
        JOIN users u ON sp.user_id = u.user_id
        WHERE u.is_approved = 1 AND sp.profile_completion > 50
    """)
    students_data = cursor.fetchall()
    
    students = []
    for student in students_data:
        students.append({
            'profile_id': student[0],
            'full_name': student[2],
            'degree': student[5] or '',
            'branch': student[6] or '',
            'cgpa': student[8] or 0,
            'technical_skills': student[9] or '',
            'projects': student[11] or '',
            'certifications': student[12] or '',
            'internships': student[13] or '',
            'career_interests': student[14] or ''
        })
    
    # Generate recommendations
    recommendations = recommender.recommend_candidates_for_job(job, students, top_n=50)
    
    # Delete old recommendations
    cursor.execute("DELETE FROM candidate_recommendations WHERE job_id = %s", (job_id,))
    
    # Insert new recommendations
    for rec in recommendations:
        if rec['match_score'] >= app.config['MIN_MATCH_SCORE']:
            cursor.execute("""
                INSERT INTO candidate_recommendations (job_id, student_id, match_score)
                VALUES (%s, %s, %s)
            """, (job_id, rec['student_id'], rec['match_score']))
    
    mysql.connection.commit()
    cursor.close()
    # Admin Dashboard and Management Routes

@app.route('/admin/dashboard')
@login_required
@role_required('admin')
# Beginner: Admin home with platform totals and high-level activity metrics.
def admin_dashboard():
    cursor = mysql.connection.cursor()
    
    # Get statistics
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'student' AND is_approved = 1")
    total_students = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'company' AND is_approved = 1")
    total_companies = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM job_postings WHERE is_active = 1")
    active_jobs = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM job_applications WHERE status = 'selected'")
    placed_students = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE is_approved = 0")
    pending_approvals = cursor.fetchone()[0]
    
    # Placement rate
    placement_rate = (placed_students / total_students * 100) if total_students > 0 else 0
    
    # Recent registrations
    cursor.execute("""
        SELECT u.user_id, u.email, u.role, u.created_at, u.is_approved,
               COALESCE(sp.full_name, cp.company_name, 'Admin') as name
        FROM users u
        LEFT JOIN student_profiles sp ON u.user_id = sp.user_id
        LEFT JOIN company_profiles cp ON u.user_id = cp.user_id
        WHERE u.role != 'admin'
        ORDER BY u.created_at DESC
        LIMIT 10
    """)
    recent_users = cursor.fetchall()
    
    # Company-wise placement stats
    cursor.execute("""
        SELECT cp.company_name, COUNT(DISTINCT ja.student_id) as hired_count
        FROM job_applications ja
        JOIN company_profiles cp ON ja.company_id = cp.company_id
        WHERE ja.status = 'selected'
        GROUP BY cp.company_id
        ORDER BY hired_count DESC
        LIMIT 5
    """)
    company_stats = cursor.fetchall()
    
    cursor.close()
    
    return render_template('admin_dashboard.html',
                         stats={
                             'total_students': total_students,
                             'total_companies': total_companies,
                             'active_jobs': active_jobs,
                             'placed_students': placed_students,
                             'pending_approvals': pending_approvals,
                             'placement_rate': round(placement_rate, 1)
                         },
                         recent_users=recent_users,
                         company_stats=company_stats)

@app.route('/admin/approvals')
@login_required
@role_required('admin')
# Beginner: Shows users waiting for admin approval decision.
def admin_approvals():
    cursor = mysql.connection.cursor()
    
    # Get pending approvals
    cursor.execute("""
        SELECT u.user_id, u.email, u.role, u.created_at,
               COALESCE(sp.full_name, cp.company_name, 'Unknown') as name,
               COALESCE(sp.college_name, cp.industry, '') as extra_info
        FROM users u
        LEFT JOIN student_profiles sp ON u.user_id = sp.user_id
        LEFT JOIN company_profiles cp ON u.user_id = cp.user_id
        WHERE u.is_approved = 0 AND u.role != 'admin'
        ORDER BY u.created_at DESC
    """)
    pending_users = cursor.fetchall()
    
    cursor.close()
    return render_template('admin_approvals.html', pending_users=pending_users)

@app.route('/admin/approve/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
# Beginner: Marks a pending user as approved so they can access role pages.
def approve_user(user_id):
    cursor = mysql.connection.cursor()
    
    cursor.execute("UPDATE users SET is_approved = 1 WHERE user_id = %s", (user_id,))
    mysql.connection.commit()
    
    # Get user role to generate initial recommendations
    cursor.execute("SELECT role FROM users WHERE user_id = %s", (user_id,))
    role = cursor.fetchone()[0]
    
    if role == 'student':
        # Generate job recommendations for new student
        cursor.execute("SELECT profile_id FROM student_profiles WHERE user_id = %s", (user_id,))
        result = cursor.fetchone()
        if result:
            regenerate_recommendations_for_student(result[0])
    
    cursor.close()
    
    flash('User approved successfully!', 'success')
    return redirect(url_for('admin_approvals'))

@app.route('/admin/reject/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
# Beginner: Rejects/removes a pending user account.
def reject_user(user_id):
    cursor = mysql.connection.cursor()
    
    # Delete user (cascade will handle related records)
    cursor.execute("DELETE FROM users WHERE user_id = %s", (user_id,))
    mysql.connection.commit()
    cursor.close()
    
    flash('User registration rejected and deleted!', 'success')
    return redirect(url_for('admin_approvals'))

@app.route('/admin/users')
@login_required
@role_required('admin')
# Beginner: Lists all users for auditing and account management.
def admin_users():
    cursor = mysql.connection.cursor()
    
    # Get all approved users
    cursor.execute("""
        SELECT u.user_id, u.email, u.role, u.created_at, u.is_approved,
               COALESCE(sp.full_name, cp.company_name, 'Admin') as name,
               COALESCE(sp.college_name, cp.industry, '') as extra_info
        FROM users u
        LEFT JOIN student_profiles sp ON u.user_id = sp.user_id
        LEFT JOIN company_profiles cp ON u.user_id = cp.user_id
        ORDER BY u.created_at DESC
    """)
    users = cursor.fetchall()
    
    cursor.close()
    return render_template('admin_users.html', users=users)

@app.route('/admin/students')
@login_required
@role_required('admin')
# Beginner: Lists student profiles and related placement data for admin view.
def admin_students():
    cursor = mysql.connection.cursor()
    
    # Get all students
    cursor.execute("""
        SELECT u.user_id, u.email, u.created_at, u.is_approved,
               sp.profile_id, sp.full_name, sp.college_name, sp.branch, sp.cgpa,
               COUNT(DISTINCT ja.application_id) as total_applications,
               COUNT(DISTINCT CASE WHEN o.status = 'accepted' THEN o.offer_id END) as offers_accepted
        FROM users u
        JOIN student_profiles sp ON u.user_id = sp.user_id
        LEFT JOIN job_applications ja ON sp.profile_id = ja.student_id
        LEFT JOIN offers o ON sp.profile_id = o.student_id
        WHERE u.role = 'student'
        GROUP BY u.user_id, u.email, u.created_at, u.is_approved, sp.profile_id, 
                 sp.full_name, sp.college_name, sp.branch, sp.cgpa
        ORDER BY u.created_at DESC
    """)
    students = cursor.fetchall()
    
    cursor.close()
    return render_template('admin_students.html', students=students)

@app.route('/admin/companies')
@login_required
@role_required('admin')
# Beginner: Lists company profiles and posting activity for admin review.
def admin_companies():
    cursor = mysql.connection.cursor()
    
    # Get all companies
    cursor.execute("""
        SELECT u.user_id, u.email, u.created_at, u.is_approved,
               cp.company_id, cp.company_name, cp.industry, cp.website,
               COUNT(DISTINCT jp.job_id) as total_jobs,
               COUNT(DISTINCT ja.application_id) as total_applications,
               COUNT(DISTINCT CASE WHEN o.status = 'accepted' THEN o.offer_id END) as offers_accepted
        FROM users u
        JOIN company_profiles cp ON u.user_id = cp.user_id
        LEFT JOIN job_postings jp ON cp.company_id = jp.company_id
        LEFT JOIN job_applications ja ON jp.job_id = ja.job_id
        LEFT JOIN offers o ON cp.company_id = o.company_id
        WHERE u.role = 'company'
        GROUP BY u.user_id, u.email, u.created_at, u.is_approved, cp.company_id,
                 cp.company_name, cp.industry, cp.website
        ORDER BY u.created_at DESC
    """)
    companies = cursor.fetchall()
    
    cursor.close()
    return render_template('admin_companies.html', companies=companies)

@app.route('/admin/job/<int:job_id>/candidates')
@login_required
@role_required('admin')
# Beginner: Admin view of candidate matches for any job.
def admin_job_candidates(job_id):
    cursor = mysql.connection.cursor()
    
    # Get job details
    cursor.execute("""
        SELECT jp.*, cp.company_name
        FROM job_postings jp
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE jp.job_id = %s
    """, (job_id,))
    job = cursor.fetchone()
    
    if not job:
        flash('Job not found', 'danger')
        return redirect(url_for('admin_jobs'))
    
    # Get all applications for this job - matching the order of job_candidates
    cursor.execute("""
        SELECT sp.profile_id, sp.full_name, sp.degree, sp.branch, sp.cgpa,
               sp.technical_skills, sp.phone, u.email, sp.graduation_year,
               sp.preferred_location
        FROM job_applications ja
        JOIN student_profiles sp ON ja.student_id = sp.profile_id
        JOIN users u ON sp.user_id = u.user_id
        WHERE ja.job_id = %s
        ORDER BY ja.applied_at DESC
    """, (job_id,))
    candidates = cursor.fetchall()
    
    cursor.close()
    return render_template('job_candidates.html', job=job, candidates=candidates)

@app.route('/admin/jobs')
@login_required
@role_required('admin')
# Beginner: Lists all jobs across companies for monitoring/control.
def admin_jobs():
    cursor = mysql.connection.cursor()
    
    # Get all jobs
    cursor.execute("""
        SELECT jp.*, cp.company_name,
               (SELECT COUNT(*) FROM job_applications WHERE job_id = jp.job_id) as app_count
        FROM job_postings jp
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        ORDER BY jp.created_at DESC
    """)
    jobs = cursor.fetchall()
    
    cursor.close()
    return render_template('admin_jobs.html', jobs=jobs)

@app.route('/admin/placements')
@login_required
@role_required('admin')
# Beginner: Placement tracking page linking students, jobs, and offer outcomes.
def admin_placements():
    cursor = mysql.connection.cursor()
    
    # Get placement statistics
    cursor.execute("""
        SELECT sp.full_name, sp.degree, sp.branch, sp.cgpa,
               jp.job_title, cp.company_name, ja.status, ja.applied_at
        FROM job_applications ja
        JOIN student_profiles sp ON ja.student_id = sp.profile_id
        JOIN job_postings jp ON ja.job_id = jp.job_id
        JOIN company_profiles cp ON jp.company_id = cp.company_id
        WHERE ja.status IN ('shortlisted', 'selected')
        ORDER BY ja.applied_at DESC
    """)
    placements = cursor.fetchall()
    
    # Get unplaced students
    cursor.execute("""
        SELECT sp.profile_id, sp.full_name, sp.degree, sp.branch, sp.cgpa,
               (SELECT COUNT(*) FROM job_applications WHERE student_id = sp.profile_id) as app_count
        FROM student_profiles sp
        JOIN users u ON sp.user_id = u.user_id
        WHERE u.is_approved = 1
        AND sp.profile_id NOT IN (
            SELECT student_id FROM job_applications WHERE status = 'selected'
        )
        ORDER BY sp.full_name
    """)
    unplaced_students = cursor.fetchall()
    
    cursor.close()
    return render_template('admin_placements.html', 
                         placements=placements,
                         unplaced_students=unplaced_students)

@app.route('/admin/reports')
@login_required
@role_required('admin')
# Beginner: Builds summary data used by admin analytics/report charts.
def admin_reports():
    cursor = mysql.connection.cursor()
    
    # Overall statistics - using offers table for accurate placement data
    cursor.execute("SELECT COUNT(*) FROM student_profiles WHERE user_id IN (SELECT user_id FROM users WHERE is_approved = TRUE)")
    total_students = cursor.fetchone()[0]
    
    # Count placed students (those with accepted offers)
    cursor.execute("""
        SELECT COUNT(DISTINCT student_id) FROM offers WHERE status = 'accepted'
    """)
    placed = cursor.fetchone()[0]
    
    unplaced = total_students - placed
    placement_rate = (placed / total_students * 100) if total_students > 0 else 0
    
    # Branch-wise statistics - using offers table
    cursor.execute("""
        SELECT sp.branch, 
               COUNT(DISTINCT sp.profile_id) as total,
               COUNT(DISTINCT CASE WHEN o.status = 'accepted' THEN sp.profile_id END) as placed
        FROM student_profiles sp
        LEFT JOIN offers o ON sp.profile_id = o.student_id
        WHERE sp.user_id IN (SELECT user_id FROM users WHERE is_approved = TRUE)
        GROUP BY sp.branch
        ORDER BY total DESC
    """)
    branch_stats = cursor.fetchall()
    
    # Company-wise hiring - using offers table
    cursor.execute("""
        SELECT cp.company_name,
               COUNT(DISTINCT o.student_id) as hired_count,
               AVG(jp.salary_min) as avg_salary
        FROM offers o
        JOIN company_profiles cp ON o.company_id = cp.company_id
        JOIN job_postings jp ON o.job_id = jp.job_id
        WHERE o.status = 'accepted'
        GROUP BY cp.company_id, cp.company_name
        ORDER BY hired_count DESC
    """)
    company_hiring = cursor.fetchall()
    
    cursor.close()
    
    return render_template('admin_reports.html',
                         overall={
                             'total': total_students,
                             'placed': placed,
                             'unplaced': unplaced,
                             'rate': round(placement_rate, 1)
                         },
                         branch_stats=branch_stats,
                         company_hiring=company_hiring)

@app.route('/admin/assign', methods=['POST'])
@login_required
@role_required('admin')
# Beginner: Manual admin assignment endpoint for placement management tasks.
def admin_assign():
    """Manually assign student to company"""
    cursor = mysql.connection.cursor()
    student_id = request.form.get('student_id')
    job_id = request.form.get('job_id')

    if not student_id or not job_id:
        flash('Missing student or job id', 'warning')
        return redirect(url_for('admin_dashboard'))
    
    # Get company ID
    cursor.execute("SELECT company_id FROM job_postings WHERE job_id = %s", (job_id,))
    company_id = cursor.fetchone()[0]
    
    # Check if application exists
    cursor.execute("""
        SELECT application_id FROM job_applications 
        WHERE student_id = %s AND job_id = %s
    """, (student_id, job_id))
    
    existing = cursor.fetchone()
    
    if existing:
        # Update existing application
        cursor.execute("""
            UPDATE job_applications SET status = 'selected'
            WHERE application_id = %s
        """, (existing[0],))
    else:
        # Create new application with selected status
        cursor.execute("""
            INSERT INTO job_applications 
            (job_id, student_id, company_id, status, match_score)
            VALUES (%s, %s, %s, 'selected', 100)
        """, (job_id, student_id, company_id))
    
    mysql.connection.commit()
    cursor.close()
    
    flash('Student assigned successfully!', 'success')
    return redirect(url_for('admin_placements'))

@app.route('/admin/student/<int:profile_id>')
@login_required
@role_required('admin')
# Beginner: Detailed admin profile page for one student.
def admin_view_student(profile_id):
    cursor = mysql.connection.cursor()
    
    # Get student profile
    cursor.execute("""
        SELECT sp.*, u.email, u.created_at
        FROM student_profiles sp
        JOIN users u ON sp.user_id = u.user_id
        WHERE sp.profile_id = %s
    """, (profile_id,))
    student = cursor.fetchone()
    
    if not student:
        flash('Student not found', 'danger')
        return redirect(url_for('admin_placements'))
    
    cursor.close()
    return render_template('admin_student_profile.html', student=student)

@app.route('/admin/company/<int:company_id>')
@login_required
@role_required('admin')
# Beginner: Detailed admin profile page for one company.
def admin_view_company(company_id):
    cursor = mysql.connection.cursor()
    
    # Get company profile
    cursor.execute("""
        SELECT cp.*, u.email, u.created_at, u.is_approved
        FROM company_profiles cp
        JOIN users u ON cp.user_id = u.user_id
        WHERE cp.company_id = %s
    """, (company_id,))
    company = cursor.fetchone()
    
    if not company:
        flash('Company not found', 'danger')
        return redirect(url_for('admin_companies'))
    
    cursor.close()
    return render_template('admin_company_profile.html', company=company)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
