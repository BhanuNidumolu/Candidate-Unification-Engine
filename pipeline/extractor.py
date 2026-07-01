"""
Module for extracting raw data from files and parsing it into structured candidate profiles.
Supports PDF extraction via pdfplumber, JSON parsing, and plain text processing using spaCy and regex.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional
import pdfplumber
import spacy
from spacy.tokens import Doc

logger = logging.getLogger("resume_pipeline.extractor")

# Load spaCy model
try:
    nlp = spacy.load("en_core_web_sm")
except Exception as e:
    logger.warning("Could not load spaCy model 'en_core_web_sm'. NER features will be limited: %s", e)
    nlp = None

# Regex patterns
EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_REGEX = re.compile(
    r"(?:\+?\d{1,4}[-.\s]?)?\(?\d{2,6}\)?[-.\s]?\d{3,5}[-.\s]?\d{3,5}"
)
LINKEDIN_REGEX = re.compile(r"https?://(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+")
GITHUB_REGEX = re.compile(r"https?://(?:www\.)?github\.com/[a-zA-Z0-9_-]+")
GPA_REGEX = re.compile(r"(?:gpa|cgpa)[:\s]*([0-9.]+)(?:\s*/\s*[0-9.]+)?", re.IGNORECASE)
DATE_RANGE_REGEX = re.compile(
    r"(\b\d{4}-\d{2}\b|\b\d{4}\b|\b[a-zA-Z]+\s+\d{4}\b)\s*(?:to|-)\s*(\b\d{4}-\d{2}\b|\b\d{4}\b|\b[a-zA-Z]+\s+\d{4}\b|present|current|now)",
    re.IGNORECASE
)

# Common skills lexicon for scanning (augmented case-insensitively)
SKILLS_LEXICON = {
    "java", "spring boot", "springboot", "fastapi", "kafka", "mongodb", "docker", "aws", "redis", "react", "angular",
    "vue", "javascript", "js", "typescript", "ts", "python", "py", "kubernetes", "k8s", "machine learning", "ml",
    "deep learning", "dl", "natural language processing", "nlp", "sql", "postgres", "mysql", "git", "ci/cd", "go",
    "golang", "c++", "c#", "net", "spring", "microservices", "rest api", "graphql", "html", "css", "node", "nodejs"
}

def create_empty_profile() -> Dict[str, Any]:
    """Return a fresh empty canonical profile structure."""
    return {
        "full_name": None,
        "emails": [],
        "phones": [],
        "links": {
            "linkedin": None,
            "github": None
        },
        "skills": [],
        "education": [],
        "experience": []
    }

def extract_from_pdf(file_path: str) -> Dict[str, Any]:
    """
    Extract resume data from a PDF file using pdfplumber.
    
    If the PDF is corrupted, empty, or unreadable, logs a warning and returns
    an empty profile structure.
    """
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        logger.warning("Failed to parse PDF '%s' (corrupted or invalid format): %s", file_path, e)
        return create_empty_profile()

    if not text.strip():
        logger.warning("PDF file '%s' contains no readable text.", file_path)
        return create_empty_profile()

    return parse_raw_text(text)

def extract_from_txt(file_path: str) -> Dict[str, Any]:
    """Extract resume data from a plain text file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception as e:
        logger.warning("Failed to read TXT file '%s': %s", file_path, e)
        return create_empty_profile()

    if not text.strip():
        logger.warning("TXT file '%s' is empty.", file_path)
        return create_empty_profile()

    return parse_raw_text(text)

def extract_from_json(file_path: str) -> Dict[str, Any]:
    """
    Parse a structured JSON resume file directly.
    Maps keys to standard canonical shape and returns it.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        logger.warning("Failed to parse JSON file '%s': %s", file_path, e)
        return create_empty_profile()

    profile = create_empty_profile()
    
    # Direct mappings with defaults if missing
    profile["full_name"] = data.get("full_name") or data.get("name")
    profile["emails"] = data.get("emails", []) or ([data.get("email")] if data.get("email") else [])
    profile["phones"] = data.get("phones", []) or ([data.get("phone")] if data.get("phone") else [])
    
    links = data.get("links", {})
    profile["links"]["linkedin"] = links.get("linkedin") or data.get("linkedin")
    profile["links"]["github"] = links.get("github") or data.get("github")
    
    profile["skills"] = data.get("skills", [])
    
    for edu in data.get("education", []):
        profile["education"].append({
            "institution": edu.get("institution", "Unknown Institution"),
            "degree": edu.get("degree", "Unknown Degree"),
            "field": edu.get("field", "Unknown Field"),
            "start": edu.get("start", ""),
            "end": edu.get("end", "present"),
            "gpa": edu.get("gpa")
        })

    for exp in data.get("experience", []):
        profile["experience"].append({
            "title": exp.get("title", "Unknown Title"),
            "company": exp.get("company", "Unknown Company"),
            "start": exp.get("start", ""),
            "end": exp.get("end", "present"),
            "description": exp.get("description", ""),
            "location": exp.get("location")
        })

    return profile

def parse_raw_text(text: str) -> Dict[str, Any]:
    """
    Perform regex and spaCy NER extraction on plain text resume contents.
    Identifies name, contact info, links, skills, experience, and education sections.
    """
    profile = create_empty_profile()
    
    # 1. Emails
    profile["emails"] = list(set(EMAIL_REGEX.findall(text)))

    # 2. Phones
    profile["phones"] = list(set(PHONE_REGEX.findall(text)))

    # 3. Links
    linkedin_matches = LINKEDIN_REGEX.findall(text)
    profile["links"]["linkedin"] = linkedin_matches[0] if linkedin_matches else None
    github_matches = GITHUB_REGEX.findall(text)
    profile["links"]["github"] = github_matches[0] if github_matches else None

    # 4. Full Name (using spaCy or fallback)
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    extracted_name = None
    
    if nlp and len(text.strip()) > 0:
        # Check first 5 lines for PERSON entities
        snippet = "\n".join(lines[:5])
        doc = nlp(snippet)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                # Ensure it doesn't look like an email or labels
                clean_ent = ent.text.strip().replace("\n", " ")
                if "@" not in clean_ent and len(clean_ent.split()) >= 2 and len(clean_ent) < 50:
                    extracted_name = clean_ent
                    break

    # Fallback to the very first line if NER didn't succeed
    if not extracted_name and lines:
        first_line = lines[0]
        # Ignore titles like "Resume" or contact info
        if len(first_line.split()) >= 2 and "@" not in first_line and len(first_line) < 50:
            extracted_name = first_line

    profile["full_name"] = extracted_name

    # 5. Skills extraction using lexicon
    found_skills = []
    text_lower = text.lower()
    for skill in SKILLS_LEXICON:
        # Use word boundaries for matching skills
        pattern = r"\b" + re.escape(skill) + r"\b"
        if re.search(pattern, text_lower):
            found_skills.append(skill)
    # Map matched lower skills back to their lexicon casing or preserve
    cased_skills = []
    for skill in found_skills:
        # Match casing in the lexicon
        lexicon_match = [s for s in SKILLS_LEXICON if s.lower() == skill.lower()]
        if lexicon_match:
            cased_skills.append(lexicon_match[0])
        else:
            cased_skills.append(skill)
    profile["skills"] = list(set(cased_skills))

    # 6. Parse sections (Experience and Education)
    experience_section = extract_section(text, ["experience", "work history", "employment"])
    education_section = extract_section(text, ["education", "academic history", "qualification"])

    if experience_section:
        profile["experience"] = parse_experience_blocks(experience_section)
    if education_section:
        profile["education"] = parse_education_blocks(education_section)

    return profile

def extract_section(text: str, section_headers: List[str]) -> str:
    """Find a section block based on list of potential section headers."""
    lines = text.split("\n")
    start_idx = -1
    
    # Find start of section
    for i, line in enumerate(lines):
        clean_line = line.strip().lower().rstrip(":")
        if clean_line in section_headers or any(h in clean_line for h in section_headers if len(h) > 5):
            start_idx = i + 1
            break
            
    if start_idx == -1:
        return ""

    # Find end of section (next capital/major header or double newline sequence)
    section_lines = []
    major_headers = ["experience", "education", "skills", "projects", "certifications", "links", "about me", "summary"]
    
    for line in lines[start_idx:]:
        clean_line = line.strip().lower().rstrip(":")
        # Check if line is another header
        if clean_line in major_headers or any(h == clean_line for h in major_headers):
            break
        section_lines.append(line)
        
    return "\n".join(section_lines)

def parse_experience_blocks(section_text: str) -> List[Dict[str, Any]]:
    """Parse experience entries from raw experience section text."""
    blocks = split_into_blocks(section_text)
    experience_list = []
    
    for block in blocks:
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue
        
        # Title is usually the first line
        title = lines[0]
        company = "Unknown Company"
        dates = ("", "present")
        description_lines = []
        
        # Second line often contains company and/or dates
        current_idx = 1
        if len(lines) > 1:
            # Check for company
            company = lines[1]
            current_idx = 2
            
        # Scan for date range
        for i, line in enumerate(lines):
            date_match = DATE_RANGE_REGEX.search(line)
            if date_match:
                dates = (date_match.group(1).strip(), date_match.group(2).strip())
                # If the date match is on the title or company line, keep title/company clean
                if i == 0:
                    title = title.replace(date_match.group(0), "").strip()
                elif i == 1:
                    company = company.replace(date_match.group(0), "").strip()
                break

        # Remainder is description
        for line in lines[current_idx:]:
            if not DATE_RANGE_REGEX.search(line):
                description_lines.append(line)
        
        # Clean company from dates if merged
        company_clean = re.sub(r"\b\d{4}.*$", "", company).strip().rstrip("|").strip()
        if not company_clean:
            company_clean = "Unknown Company"

        experience_list.append({
            "title": title,
            "company": company_clean,
            "start": dates[0],
            "end": dates[1],
            "description": " ".join(description_lines),
            "location": None  # Text parser doesn't extract location reliably without NER, let's keep it null
        })
        
    return experience_list

def parse_education_blocks(section_text: str) -> List[Dict[str, Any]]:
    """Parse education entries from raw education section text."""
    blocks = split_into_blocks(section_text)
    education_list = []
    
    for block in blocks:
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        if not lines:
            continue
            
        first_line = lines[0]
        second_line = lines[1] if len(lines) > 1 else ""
        
        # Heuristic: Check if first line looks like a degree
        degree_keywords = [
            "b.tech", "btech", "b.e", "be", "b.s", "bs", "b.a", "ba", "bachelor",
            "m.s", "ms", "m.tech", "mtech", "mca", "ph.d", "phd", "master", "degree",
            "diploma"
        ]
        
        is_first_degree = any(k in first_line.lower() for k in degree_keywords)
        is_second_degree = any(k in second_line.lower() for k in degree_keywords) if second_line else False
        
        if is_first_degree and not is_second_degree and second_line:
            institution = second_line
            raw_degree = first_line
        else:
            institution = first_line
            raw_degree = second_line
            
        degree = "Unknown Degree"
        field = "Unknown Field"
        dates = ("", "present")
        gpa = None
        
        # Look for GPA
        for line in lines:
            gpa_match = GPA_REGEX.search(line)
            if gpa_match:
                try:
                    gpa = float(gpa_match.group(1))
                except ValueError:
                    pass
                break

        # Look for Dates
        for line in lines:
            date_match = DATE_RANGE_REGEX.search(line)
            if date_match:
                dates = (date_match.group(1).strip(), date_match.group(2).strip())
                break
                
        # Split raw_degree into degree and field if "in" is present
        if raw_degree and raw_degree != "Unknown Degree":
            if " in " in raw_degree:
                parts = raw_degree.split(" in ")
                degree = parts[0].strip()
                field = parts[1].strip()
            else:
                degree = raw_degree
                
        # Clean degree of GPA details if merged
        degree_clean = re.sub(r"gpa.*$", "", degree, flags=re.IGNORECASE).strip().rstrip("|").strip()

        education_list.append({
            "institution": institution,
            "degree": degree_clean,
            "field": field,
            "start": dates[0],
            "end": dates[1],
            "gpa": gpa
        })
        
    return education_list

def split_into_blocks(text: str) -> List[str]:
    """Split section text into candidate blocks based on blank lines."""
    # Split on double newlines
    blocks = re.split(r"\n\s*\n", text)
    cleaned_blocks = [b.strip() for b in blocks if b.strip()]
    
    # If there are no clear double newlines, group lines by patterns
    if len(cleaned_blocks) <= 1:
        dates_count = len(DATE_RANGE_REGEX.findall(text))
        if dates_count <= 1:
            # Only one entry or no dates, treat as single block
            return [text.strip()] if text.strip() else []
            
        # Group lines when there are multiple date ranges
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        temp_blocks = []
        current_block = []
        for line in lines:
            # If line contains a date range and we already have a date in current block, start a new block
            if DATE_RANGE_REGEX.search(line) and any(DATE_RANGE_REGEX.search(l) for l in current_block):
                temp_blocks.append("\n".join(current_block))
                current_block = [line]
            else:
                current_block.append(line)
        if current_block:
            temp_blocks.append("\n".join(current_block))
        return temp_blocks
        
    return cleaned_blocks
