"""
BEGINNER NOTE:
- File: config.py
- Purpose: This file is part of the placement system and contains core logic for that module.
- How it works: Read top-to-bottom. Imports -> configuration/setup -> helper functions/classes -> feature logic.
- Tip: Start by understanding function names and route names, then trace inputs/outputs.
"""

import os
from datetime import timedelta

class Config:
    # Secret key for session management
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database Configuration
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or 'root123'
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'placement_system'
    
    # SQLAlchemy Configuration
    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}/{MYSQL_DB}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session Configuration
    SESSION_TYPE = 'filesystem'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    
    # File Upload Configuration
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}
    
    # ML/NLP Configuration
    MIN_MATCH_SCORE = 30.0  # Minimum match percentage for recommendations
    TOP_RECOMMENDATIONS = 10  # Number of top recommendations to show
    
    # Admin Configuration
    AUTO_APPROVE_JOBS = True  # Set to False to require admin approval for jobs