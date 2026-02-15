"""
BEGINNER NOTE:
- File: nlp/resume_generator.py
- Purpose: This file is part of the placement system and contains core logic for that module.
- How it works: Read top-to-bottom. Imports -> configuration/setup -> helper functions/classes -> feature logic.
- Tip: Start by understanding function names and route names, then trace inputs/outputs.
"""

import re
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib import colors
from io import BytesIO

# Beginner: This class builds ATS-friendly resume content from student profile fields.
class ResumeGenerator:
    """NLP-based ATS-friendly resume generator"""
    
    # Beginner: Action verbs list used to strengthen project descriptions.
    def __init__(self):
        self.action_verbs = [
            'Developed', 'Implemented', 'Designed', 'Created', 'Built',
            'Optimized', 'Managed', 'Led', 'Coordinated', 'Achieved',
            'Improved', 'Analyzed', 'Deployed', 'Configured', 'Automated'
        ]
    
    # Beginner: Create a short summary paragraph from degree, skills, projects, and interests.
    def generate_professional_summary(self, profile):
        """Generate AI-powered professional summary"""
        summaries = []
        
        degree = profile.get('degree', 'Computer Science')
        branch = profile.get('branch', 'Technology')
        year = profile.get('graduation_year', datetime.now().year)
        
        # Base summary
        summaries.append(
            f"Motivated {degree} graduate specializing in {branch}, "
            f"expected to graduate in {year}."
        )
        
        # Add skills focus
        skills = profile.get('technical_skills', '')
        if skills:
            skill_list = [s.strip() for s in skills.split(',')][:3]
            if skill_list:
                summaries.append(
                    f"Proficient in {', '.join(skill_list[:-1])} and {skill_list[-1]}."
                )
        
        # Add project experience
        projects = profile.get('projects', '')
        if projects and len(projects) > 50:
            summaries.append(
                "Demonstrated expertise through hands-on project development and implementation."
            )
        
        # Add career interests
        interests = profile.get('career_interests', '')
        if interests:
            summaries.append(
                f"Seeking opportunities in {interests} to contribute to innovative solutions."
            )
        
        return ' '.join(summaries)
    
    # Beginner: Split raw project text into cleaner project lines for display.
    def enhance_project_descriptions(self, projects_text):
        """Enhance project descriptions with action verbs"""
        if not projects_text or projects_text.lower().strip() in ['none', 'n/a', '']:
            return []
        
        projects = []
        
        # First try to split by semicolon or newline
        project_entries = re.split(r'[;\n]+', projects_text)
        
        # If that gives us only one entry, try splitting by comma
        if len(project_entries) == 1:
            project_entries = re.split(r'[,]+', projects_text)
        
        for entry in project_entries:
            entry = entry.strip()
            if len(entry) < 5 or entry.lower().startswith('none'):
                continue
            
            # Check if starts with action verb
            first_word = entry.split()[0] if entry.split() else ''
            
            if first_word.capitalize() not in self.action_verbs:
                # Don't add action verb, just use as is
                pass
            
            projects.append(entry)
        
        return projects
    
    # Beginner: Convert comma/semicolon separated skills into clean title-cased items.
    def format_skills(self, skills_text):
        """Format skills into ATS-friendly format"""
        if not skills_text:
            return []
        
        # Split by comma or semicolon
        skills = re.split(r'[,;]+', skills_text)
        
        # Clean and capitalize
        formatted_skills = []
        for skill in skills:
            skill = skill.strip()
            if skill:
                formatted_skills.append(skill.title())
        
        return formatted_skills
    
    # Beginner: Build plain-text resume sections in a standard recruiter-friendly order.
    def generate_resume_text(self, profile):
        """Generate complete ATS-friendly resume text"""
        resume_sections = []
        
        # Header (WITHOUT separator lines)
        name = profile.get('full_name', 'Student Name')
        email = profile.get('email', '')
        phone = profile.get('phone', '')
        
        resume_sections.append(name.upper())
        resume_sections.append(f"Email: {email} | Phone: {phone}")
        resume_sections.append("")
        
        # Professional Summary (WITHOUT separator lines)
        summary = self.generate_professional_summary(profile)
        resume_sections.append("PROFESSIONAL SUMMARY")
        resume_sections.append(summary)
        resume_sections.append("")
        
        # Technical Skills (WITHOUT separator lines)
        tech_skills = self.format_skills(profile.get('technical_skills', ''))
        if tech_skills:
            resume_sections.append("TECHNICAL SKILLS")
            resume_sections.append(", ".join(tech_skills))
            resume_sections.append("")
        
        # Education (WITHOUT separator lines)
        resume_sections.append("EDUCATION")
        degree = profile.get('degree', 'Bachelor of Technology')
        branch = profile.get('branch', 'Computer Science')
        college = profile.get('college_name', 'College Name')
        cgpa = profile.get('cgpa', 0)
        grad_year = profile.get('graduation_year', datetime.now().year)
        
        resume_sections.append(f"{degree} in {branch}")
        resume_sections.append(f"{college}")
        resume_sections.append(f"CGPA: {cgpa}/10.0 | Expected Graduation: {grad_year}")
        resume_sections.append("")
        
        # Projects (WITHOUT separator lines and bullets)
        projects = self.enhance_project_descriptions(profile.get('projects', ''))
        if projects:
            resume_sections.append("PROJECTS")
            for project in projects:
                resume_sections.append(f"• {project}")
            resume_sections.append("")
        
        # Internships/Experience (WITHOUT separator lines and bullets)
        internships = profile.get('internships', '')
        if internships:
            resume_sections.append("INTERNSHIPS & EXPERIENCE")
            internship_list = re.split(r'[;\n]+', internships)
            for internship in internship_list:
                internship = internship.strip()
                if internship:
                    resume_sections.append(internship)
            resume_sections.append("")
        
        # Certifications (WITHOUT separator lines and bullets)
        certs = profile.get('certifications', '')
        if certs:
            resume_sections.append("CERTIFICATIONS")
            cert_list = re.split(r'[,;\n]+', certs)
            for cert in cert_list:
                cert = cert.strip()
                if cert:
                    resume_sections.append(cert)
            resume_sections.append("")
        
        # Additional Skills (WITHOUT separator lines)
        non_tech_skills = self.format_skills(profile.get('non_technical_skills', ''))
        if non_tech_skills:
            resume_sections.append("ADDITIONAL SKILLS")
            resume_sections.append(", ".join(non_tech_skills))
            resume_sections.append("")
        
        return "\n".join(resume_sections)
    
    # Beginner: Build HTML preview so users can see resume formatting in browser.
    def generate_resume_html(self, profile):
        """Generate HTML version of resume for preview"""
        name = profile.get('full_name', 'Student Name')
        email = profile.get('email', '')
        phone = profile.get('phone', '')
        
        html = f"""
        <div class="resume-preview">
            <div class="resume-header">
                <h2>{name}</h2>
                <p>{email} | {phone}</p>
            </div>
            
            <div class="resume-section">
                <h3>Professional Summary</h3>
                <p>{self.generate_professional_summary(profile)}</p>
            </div>
        """
        
        # Technical Skills
        tech_skills = self.format_skills(profile.get('technical_skills', ''))
        if tech_skills:
            html += f"""
            <div class="resume-section">
                <h3>Technical Skills</h3>
                <p>{", ".join(tech_skills)}</p>
            </div>
            """
        
        # Education
        degree = profile.get('degree', 'Bachelor of Technology')
        branch = profile.get('branch', 'Computer Science')
        college = profile.get('college_name', 'College Name')
        cgpa = profile.get('cgpa', 0)
        grad_year = profile.get('graduation_year', datetime.now().year)
        
        html += f"""
        <div class="resume-section">
            <h3>Education</h3>
            <p><strong>{degree} in {branch}</strong><br>
            {college}<br>
            CGPA: {cgpa}/10.0 | Expected Graduation: {grad_year}</p>
        </div>
        """
        
        # Projects
        projects = self.enhance_project_descriptions(profile.get('projects', ''))
        if projects:
            html += '<div class="resume-section"><h3>Projects</h3><ul>'
            for project in projects:
                html += f'<li>{project}</li>'
            html += '</ul></div>'
        
        # Certifications
        certifications = profile.get('certifications', '').strip()
        if certifications:
            if certifications.lower().startswith('none'):
                certifications = certifications[4:].strip()
            if certifications:  # Only add section if there's actual content
                html += f"""
                <div class="resume-section">
                    <h3>Certifications</h3>
                    <p>{certifications.replace('\n', '<br>')}</p>
                </div>
                """
        
        # Internships
        internships = profile.get('internships', '').strip()
        if internships:
            if internships.lower().startswith('none'):
                internships = internships[4:].strip()
            if internships:  # Only add section if there's actual content
                html += f"""
                <div class="resume-section">
                    <h3>Internships</h3>
                    <p>{internships.replace('\n', '<br>')}</p>
                </div>
                """
        
        # Non-Technical Skills
        non_tech_skills = profile.get('non_technical_skills', '').strip()
        if non_tech_skills:
            if non_tech_skills.lower().startswith('none'):
                non_tech_skills = non_tech_skills[4:].strip()
            if non_tech_skills:  # Only add section if there's actual content
                html += f"""
                <div class="resume-section">
                    <h3>Soft Skills</h3>
                    <p>{non_tech_skills}</p>
                </div>
                """
        
        html += '</div>'
        return html
    
    # Beginner: Build a downloadable PDF resume using ReportLab styles and sections.
    def generate_resume_pdf(self, profile):
        """Generate PDF version of resume"""
        # Create PDF in memory
        pdf_buffer = BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter,
                              rightMargin=0.5*inch, leftMargin=0.5*inch,
                              topMargin=0.5*inch, bottomMargin=0.5*inch)
        
        # Container for PDF elements
        elements = []
        
        # Define styles
        styles = getSampleStyleSheet()
        name_style = ParagraphStyle(
            'CustomName',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#2E2E2E'),
            spaceAfter=6,
            alignment=1  # Center alignment
        )
        
        contact_style = ParagraphStyle(
            'Contact',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#666666'),
            spaceAfter=12,
            alignment=1  # Center alignment
        )
        
        section_style = ParagraphStyle(
            'SectionTitle',
            parent=styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#2E2E2E'),
            spaceAfter=6,
            spaceBefore=8
        )
        
        content_style = ParagraphStyle(
            'Content',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=4
        )
        
        # Header
        name = profile.get('full_name', 'Student Name')
        email = profile.get('email', '')
        phone = profile.get('phone', '')
        
        elements.append(Paragraph(name.upper(), name_style))
        elements.append(Paragraph(f"{email} | {phone}", contact_style))
        
        # Professional Summary
        summary = self.generate_professional_summary(profile)
        elements.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
        elements.append(Paragraph(summary, content_style))
        elements.append(Spacer(1, 0.1*inch))
        
        # Technical Skills
        tech_skills = self.format_skills(profile.get('technical_skills', ''))
        if tech_skills:
            elements.append(Paragraph("TECHNICAL SKILLS", section_style))
            elements.append(Paragraph(", ".join(tech_skills), content_style))
            elements.append(Spacer(1, 0.1*inch))
        
        # Education
        degree = profile.get('degree', 'Bachelor of Technology')
        branch = profile.get('branch', 'Computer Science')
        college = profile.get('college_name', 'College Name')
        cgpa = profile.get('cgpa', 0)
        grad_year = profile.get('graduation_year', datetime.now().year)
        
        elements.append(Paragraph("EDUCATION", section_style))
        elements.append(Paragraph(f"<b>{degree} in {branch}</b>", content_style))
        elements.append(Paragraph(college, content_style))
        elements.append(Paragraph(f"CGPA: {cgpa}/10.0 | Expected Graduation: {grad_year}", content_style))
        elements.append(Spacer(1, 0.1*inch))
        
        # Projects
        projects = self.enhance_project_descriptions(profile.get('projects', ''))
        if projects:
            elements.append(Paragraph("PROJECTS", section_style))
            for project in projects:
                elements.append(Paragraph(f"• {project}", content_style))
            elements.append(Spacer(1, 0.1*inch))
        
        # Internships/Experience
        internships = profile.get('internships', '')
        if internships:
            elements.append(Paragraph("INTERNSHIPS & EXPERIENCE", section_style))
            internship_list = re.split(r'[;\n]+', internships)
            for internship in internship_list:
                internship = internship.strip()
                if internship:
                    elements.append(Paragraph(internship, content_style))
            elements.append(Spacer(1, 0.1*inch))
        
        # Certifications
        certs = profile.get('certifications', '')
        if certs:
            elements.append(Paragraph("CERTIFICATIONS", section_style))
            cert_list = re.split(r'[,;\n]+', certs)
            for cert in cert_list:
                cert = cert.strip()
                if cert:
                    elements.append(Paragraph(cert, content_style))
            elements.append(Spacer(1, 0.1*inch))
        
        # Additional Skills
        non_tech_skills = self.format_skills(profile.get('non_technical_skills', ''))
        if non_tech_skills:
            elements.append(Paragraph("ADDITIONAL SKILLS", section_style))
            elements.append(Paragraph(", ".join(non_tech_skills), content_style))
        
        # Build PDF
        doc.build(elements)
        pdf_buffer.seek(0)
        return pdf_buffer