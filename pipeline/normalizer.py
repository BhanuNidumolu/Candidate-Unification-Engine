"""
Module for normalizing resume fields:
- Dates to ISO 8601 (YYYY-MM)
- Phones to E.164 format
- Skills to their canonical names (with abbreviation expansion and casing deduplication)
"""

import logging
import re
from typing import List, Optional, Tuple
import dateparser
import phonenumbers

logger = logging.getLogger("resume_pipeline.normalizer")

# Canonical mappings for skills (30+ tech mappings)
CANONICAL_SKILLS_MAP = {
    "ml": "Machine Learning",
    "dl": "Deep Learning",
    "nlp": "Natural Language Processing",
    "js": "JavaScript",
    "ts": "TypeScript",
    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",
    "aws": "Amazon Web Services",
    "gcp": "Google Cloud Platform",
    "sql": "Structured Query Language",
    "html": "HyperText Markup Language",
    "css": "Cascading Style Sheets",
    "ci/cd": "Continuous Integration/Continuous Deployment",
    "cicd": "Continuous Integration/Continuous Deployment",
    "rest": "Representational State Transfer",
    "api": "Application Programming Interface",
    "db": "Database",
    "nosql": "Not Only SQL",
    "qa": "Quality Assurance",
    "ui": "User Interface",
    "ux": "User Experience",
    "cs": "Computer Science",
    "oop": "Object-Oriented Programming",
    "json": "JavaScript Object Notation",
    "xml": "Extensible Markup Language",
    "os": "Operating System",
    "sdk": "Software Development Kit",
    "cli": "Command Line Interface",
    "vm": "Virtual Machine",
    "ide": "Integrated Development Environment",
    "dbms": "Database Management System",
    "orm": "Object-Relational Mapping",
    "mvc": "Model-View-Controller",
    "docker": "Docker",
    "fastapi": "FastAPI",
    "java": "Java",
    "springboot": "Spring Boot",
    "spring boot": "Spring Boot",
    "mongodb": "MongoDB",
    "kafka": "Apache Kafka",
    "redis": "Redis",
    "react": "React",
    "git": "Git"
}

def normalize_date(date_str: str) -> str:
    """
    Normalize any date format to ISO 8601 (YYYY-MM).
    
    If the date is "present", "current", "now", or empty, returns "present".
    If parsing fails, returns the original string.
    """
    if not date_str:
        return "present"
        
    clean_str = date_str.strip().lower()
    if clean_str in ("present", "current", "now", "ongoing", "active", "till date"):
        return "present"

    # Regex check for year-only input (e.g. '2022') to keep it deterministic
    if re.match(r"^\d{4}$", clean_str):
        return f"{clean_str}-01"

    # Use dateparser to parse arbitrary text formats
    try:
        # Prevent dateparser from choosing the current date for relative days
        parsed_date = dateparser.parse(
            date_str, 
            settings={'PREFER_DATES_FROM': 'past'}
        )
        if parsed_date:
            return parsed_date.strftime("%Y-%m")
    except Exception as e:
        logger.debug("Dateparser failed to parse '%s': %s", date_str, e)
        
    # Regex fallback for YYYY-MM
    match = re.search(r"\b(\d{4})[-/](\d{2})\b", date_str)
    if match:
        return f"{match.group(1)}-{match.group(2)}"
        
    # Regex fallback for YYYY
    match_year = re.search(r"\b(\d{4})\b", date_str)
    if match_year:
        return f"{match_year.group(1)}-01"  # Default to January if only year

    logger.warning("Could not normalize date '%s'. Returning as-is.", date_str)
    return date_str

def normalize_phone(phone_str: str) -> str:
    """
    Normalize phone number to E.164 format.
    
    Tries US (+1) and India (+91) parsing as sensible fallbacks.
    If parsing fails, returns the raw stripped string.
    """
    if not phone_str:
        return ""
        
    clean_phone = phone_str.strip()
    
    # Try parsing
    try:
        # If it doesn't start with +, check if it has 10 digits and starts with 6-9 (Indian mobile)
        if not clean_phone.startswith("+"):
            # Try parsing with IN (India) region first, then US (United States)
            parsed = phonenumbers.parse(clean_phone, "IN")
            if phonenumbers.is_valid_number(parsed):
                return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
                
            parsed = phonenumbers.parse(clean_phone, "US")
            if phonenumbers.is_valid_number(parsed):
                return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        else:
            parsed = phonenumbers.parse(clean_phone, None)
            if phonenumbers.is_valid_number(parsed):
                return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except Exception as e:
        logger.debug("phonenumbers library failed to parse '%s': %s", phone_str, e)

    # Secondary regex cleanup fallback if phonenumbers failed
    digits = re.sub(r"\D", "", clean_phone)
    if len(digits) == 10:
        return f"+91{digits}" if clean_phone.startswith("91") or digits.startswith(("6", "7", "8", "9")) else f"+1{digits}"
    elif len(digits) == 12 and digits.startswith("91"):
        return f"+{digits}"
    elif len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"

    logger.warning("Could not parse phone number '%s' to valid E.164. Returning raw.", phone_str)
    return clean_phone

def normalize_skills(skills: List[str]) -> List[str]:
    """
    Normalize and canonicalize skills list.
    
    Maps skills using CANONICAL_SKILLS_MAP case-insensitively.
    Deduplicates skills and preserves unrecognized skills as-is.
    """
    if not skills:
        return []
        
    normalized = []
    seen = set()
    
    for skill in skills:
        if not skill:
            continue
            
        clean_skill = skill.strip()
        lower_skill = clean_skill.lower()
        
        # Check mapping
        if lower_skill in CANONICAL_SKILLS_MAP:
            canonical_name = CANONICAL_SKILLS_MAP[lower_skill]
        else:
            canonical_name = clean_skill
            
        # Deduplicate
        if canonical_name.lower() not in seen:
            seen.add(canonical_name.lower())
            normalized.append(canonical_name)
            
    return normalized

def normalize_profile(profile: dict) -> dict:
    """Normalize all fields in the given profile in-place."""
    # Normalize simple lists
    profile["emails"] = [e.strip().lower() for e in profile.get("emails", []) if e]
    profile["phones"] = [normalize_phone(p) for p in profile.get("phones", []) if p]
    profile["skills"] = normalize_skills(profile.get("skills", []))
    
    # Normalize education dates
    for edu in profile.get("education", []):
        edu["start"] = normalize_date(edu.get("start", ""))
        edu["end"] = normalize_date(edu.get("end", ""))
        
    # Normalize experience dates
    for exp in profile.get("experience", []):
        exp["start"] = normalize_date(exp.get("start", ""))
        exp["end"] = normalize_date(exp.get("end", ""))
        
    return profile
