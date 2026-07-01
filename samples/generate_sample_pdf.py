"""
Script to generate a sample resume PDF using reportlab.
This is used to construct a valid sample PDF for pipeline verification.
"""

import os
import sys

def generate_pdf():
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError:
        print("reportlab is not installed. Skipping PDF generation.", file=sys.stderr)
        return

    current_dir = os.path.dirname(os.path.abspath(__file__))
    output_path = os.path.join(current_dir, "sample_resume.pdf")
    
    print(f"Generating PDF at {output_path}...", file=sys.stderr)
    
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter
    
    # Simple formatting coordinates
    y = height - 50
    
    # Name
    c.setFont("Helvetica-Bold", 20)
    c.drawString(50, y, "Nidumolu Bhanu Prasad")
    y -= 25
    
    # Contact Info
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "Email: bhanunidumolu@gmail.com  |  Phone: +91 63050 65459")
    y -= 15
    c.drawString(50, y, "LinkedIn: https://linkedin.com/in/bhanunidumolu  |  GitHub: https://github.com/bhanunidumolu")
    y -= 30
    
    # Experience
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "EXPERIENCE")
    c.line(50, y-4, width-50, y-4)
    y -= 20
    
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, "Software Engineer  -  Innovate LLC")
    c.setFont("Helvetica-Oblique", 10)
    c.drawRightString(width-50, y, "2024-04 to present")
    y -= 15
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "Built high-performance APIs with FastAPI and integrated MongoDB database. Managed Docker deployments on AWS ECS.")
    y -= 25
    
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, "Backend Developer  -  Tech Corp")
    c.setFont("Helvetica-Oblique", 10)
    c.drawRightString(width-50, y, "2022-06 to 2024-03")
    y -= 15
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "Developed backend microservices using Java and Spring Boot. Maintained REST APIs and processed stream data using Kafka.")
    y -= 30
    
    # Education
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "EDUCATION")
    c.line(50, y-4, width-50, y-4)
    y -= 20
    
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, "B.Tech in CSE  -  VIT Amaravati")
    c.setFont("Helvetica-Oblique", 10)
    c.drawRightString(width-50, y, "2018-07 to 2022-05")
    y -= 15
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "GPA: 8.7/10")
    y -= 30
    
    # Skills
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "SKILLS")
    c.line(50, y-4, width-50, y-4)
    y -= 20
    
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "Java, Spring Boot, FastAPI, Kafka, MongoDB, Docker, AWS, Redis, React, Kubernetes, ML, JS, k8s, DL, NLP")
    
    c.showPage()
    c.save()
    print("PDF Generation complete.", file=sys.stderr)

if __name__ == "__main__":
    generate_pdf()
