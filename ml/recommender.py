"""
BEGINNER NOTE:
- File: ml/recommender.py
- Purpose: This file is part of the placement system and contains core logic for that module.
- How it works: Read top-to-bottom. Imports -> configuration/setup -> helper functions/classes -> feature logic.
- Tip: Start by understanding function names and route names, then trace inputs/outputs.
"""

import re
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Beginner: This class converts profile/job text into vectors and scores similarity for recommendations.
class JobRecommender:
    """ML-based job recommendation system using TF-IDF and Cosine Similarity"""
    
    # Beginner: Configure TF-IDF settings (vocabulary size, stop words, and n-grams).
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words='english',
            ngram_range=(1, 2),
            min_df=1
        )
    
    # Beginner: Normalize text so matching is cleaner (lowercase, remove noisy symbols, normalize spaces).
    def preprocess_text(self, text):
        """Clean and preprocess text data"""
        if not text:
            return ""
        
        # Convert to lowercase
        text = str(text).lower()
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^a-zA-Z0-9\s+#]', ' ', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    # Beginner: Build one combined text document from student profile fields for ML matching.
    def create_resume_text(self, profile):
        """Convert student profile to resume text"""
        resume_parts = []
        
        # Add technical skills (highest weight)
        if profile.get('technical_skills'):
            skills = str(profile['technical_skills'])
            # Repeat skills for higher weight in TF-IDF
            resume_parts.append(skills + ' ' + skills)
        
        # Add degree and branch
        if profile.get('degree'):
            resume_parts.append(str(profile['degree']))
        if profile.get('branch'):
            resume_parts.append(str(profile['branch']))
        
        # Add CGPA
        if profile.get('cgpa'):
            resume_parts.append(str(profile['cgpa']))
        
        # Add projects
        if profile.get('projects'):
            resume_parts.append(str(profile['projects']))
        
        # Add certifications
        if profile.get('certifications'):
            resume_parts.append(str(profile['certifications']))
        
        # Add internships
        if profile.get('internships'):
            resume_parts.append(str(profile['internships']))
        
        # Add career interests
        if profile.get('career_interests'):
            resume_parts.append(str(profile['career_interests']))
        
        # Add non-technical skills
        if profile.get('non_technical_skills'):
            resume_parts.append(str(profile['non_technical_skills']))
        
        resume_text = ' '.join(resume_parts)
        return self.preprocess_text(resume_text)
    
    # Beginner: Build one combined text document from job details for ML matching.
    def create_job_text(self, job):
        """Convert job posting to searchable text"""
        job_parts = []
        
        # Add job title
        if job.get('job_title'):
            job_parts.append(job['job_title'])
        
        # Add required skills (highest weight)
        if job.get('required_skills'):
            skills = job['required_skills']
            # Repeat skills for higher weight
            job_parts.append(skills + ' ' + skills)
        
        # Add description
        if job.get('description'):
            job_parts.append(job['description'])
        
        # Add qualification
        if job.get('qualification'):
            job_parts.append(job['qualification'])
        
        job_text = ' '.join(job_parts)
        return self.preprocess_text(job_text)
    
    # Beginner: Turn texts into vectors and compute cosine similarity (0 to 100%).
    def calculate_similarity(self, resume_texts, job_texts):
        """Calculate cosine similarity between resumes and jobs"""
        if not resume_texts or not job_texts:
            return np.array([])
        
        # Combine all texts for fitting the vectorizer
        all_texts = resume_texts + job_texts
        
        try:
            # Fit and transform
            tfidf_matrix = self.vectorizer.fit_transform(all_texts)
            
            # Split back into resume and job matrices
            n_resumes = len(resume_texts)
            resume_vectors = tfidf_matrix[:n_resumes]
            job_vectors = tfidf_matrix[n_resumes:]
            
            # Calculate cosine similarity
            similarity_matrix = cosine_similarity(resume_vectors, job_vectors)
            
            # Convert to percentage
            similarity_matrix = similarity_matrix * 100
            
            return similarity_matrix
        
        except Exception as e:
            print(f"Error in similarity calculation: {e}")
            return np.array([])
    
    # Beginner: Rank jobs for one student by similarity score and return top matches.
    def recommend_jobs_for_student(self, student_profile, all_jobs, top_n=10):
        """Recommend top N jobs for a student"""
        if not all_jobs:
            return []
        
        resume_text = self.create_resume_text(student_profile)
        job_texts = [self.create_job_text(job) for job in all_jobs]
        
        # Calculate similarities
        similarities = self.calculate_similarity([resume_text], job_texts)
        
        if similarities.size == 0:
            return []
        
        # Get similarity scores for this student
        scores = similarities[0]
        
        # Create recommendations list
        recommendations = []
        for idx, job in enumerate(all_jobs):
            if idx < len(scores):
                recommendations.append({
                    'job_id': job['job_id'],
                    'job_title': job['job_title'],
                    'company_name': job.get('company_name', 'Unknown'),
                    'required_skills': job['required_skills'],
                    'location': job.get('location', 'Not specified'),
                    'match_score': round(float(scores[idx]), 2)
                })
        
        # Sort by match score
        recommendations.sort(key=lambda x: x['match_score'], reverse=True)
        
        # Return top N recommendations
        return recommendations[:top_n]
    
    # Beginner: Rank students for one job by similarity score and return top matches.
    def recommend_candidates_for_job(self, job_posting, all_students, top_n=10):
        """Recommend top N candidates for a job"""
        if not all_students:
            return []
        
        job_text = self.create_job_text(job_posting)
        resume_texts = [self.create_resume_text(student) for student in all_students]
        
        # Calculate similarities
        similarities = self.calculate_similarity(resume_texts, [job_text])
        
        if similarities.size == 0:
            return []
        
        # Get similarity scores for this job
        scores = similarities[:, 0]
        
        # Create recommendations list
        recommendations = []
        for idx, student in enumerate(all_students):
            if idx < len(scores):
                recommendations.append({
                    'student_id': student['profile_id'],
                    'full_name': student['full_name'],
                    'degree': student.get('degree', 'Not specified'),
                    'branch': student.get('branch', 'Not specified'),
                    'cgpa': student.get('cgpa', 0),
                    'technical_skills': student.get('technical_skills', ''),
                    'match_score': round(float(scores[idx]), 2)
                })
        
        # Sort by match score
        recommendations.sort(key=lambda x: x['match_score'], reverse=True)
        
        # Return top N recommendations
        return recommendations[:top_n]
    
    # Beginner: Utility helper to convert text into a numeric vector payload for optional storage/debugging.
    def vectorize_text(self, text):
        """Convert text to vector representation (for storage)"""
        processed_text = self.preprocess_text(text)
        try:
            vector = self.vectorizer.fit_transform([processed_text])
            return json.dumps(vector.toarray().tolist())
        except:
            return None