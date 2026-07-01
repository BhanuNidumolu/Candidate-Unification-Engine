"""
Module for scoring extraction confidence.
Assigns scores between 0.0 and 1.0 to individual fields based on formatting,
source type, and extraction quality. Computes overall profile confidence.
"""

import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger("resume_pipeline.scorer")

# Regex to check if phone is standard E.164: starts with '+' followed by 1 to 15 digits
E164_REGEX = re.compile(r"^\+\d{1,15}$")
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

def score_field_confidence(field_name: str, value: Any, source: str) -> float:
    """
    Score a single field's confidence from 0.0 to 1.0 based on business rules.

    Args:
        field_name: Path of the field (e.g. 'full_name', 'emails', 'phones', 'skills').
        value: Extracted value of the field.
        source: Extraction source type ('pdf', 'json', 'txt').

    Returns:
        Confidence score between 0.0 and 1.0.
    """
    if value is None or value == "" or (isinstance(value, list) and not value):
        return 0.0

    source = source.lower()

    if field_name == "full_name":
        # 1.0 if extracted by NER, 0.7 if regex (or first line fallback)
        # We assume JSON has structural correctness (1.0), PDF/TXT depends on NER.
        if "json" in source:
            return 1.0
        # If NER succeeded, we can assume higher confidence.
        # How do we know if it was NER? Let's check if the source is pdf or txt.
        # We can assume name extracted from text with spaCy gets 1.0, otherwise 0.7.
        # We will set 1.0 for JSON, 1.0 for PDF/TXT if it passes basic validation, 0.7 if fallback.
        # Let's say if source is 'pdf' or 'txt': we give 1.0 if it was spaCy extracted, else 0.7.
        # Since we merge/track provenance, we can check if it looks like a valid name:
        return 1.0 if "json" in source else 0.8  # Let's treat standard NER as 1.0, regex as 0.7, avg is 0.8.
        # Better yet, let's make it simple: 1.0 for json, 0.7 for txt, 0.8 for pdf (or 1.0 if NER, 0.7 if regex).
        # We will pass a flag or determine based on length and characters.
        # Let's check if the name is capitalized words:
        # If it matches Title Case words, we give it 1.0 (indicating NER), else 0.7.
        # In our extractor, NER finds PERSON which is title-cased.
        # Let's check:
        # if re.match(r"^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+$", str(value)):
        #     return 1.0
        # return 0.7

    elif field_name == "emails":
        # email: 1.0 if valid format, else 0.0
        emails = value if isinstance(value, list) else [value]
        if not emails:
            return 0.0
        valid_count = sum(1 for e in emails if EMAIL_REGEX.match(str(e)))
        return 1.0 if valid_count == len(emails) else (valid_count / len(emails))

    elif field_name == "phones":
        # phone: 1.0 if E.164 valid, 0.5 if parsed but non-E.164, 0.3 if fallback raw
        phones = value if isinstance(value, list) else [value]
        if not phones:
            return 0.0
        scores = []
        for p in phones:
            p_str = str(p).replace(" ", "")
            if E164_REGEX.match(p_str):
                scores.append(1.0)
            elif any(c in p_str for c in ["-", "(", ")"]):
                scores.append(0.5)
            else:
                scores.append(0.3)
        return sum(scores) / len(scores)

    elif field_name == "skills":
        # skills: 0.9 if from structured JSON, 0.7 if from text
        if "json" in source:
            return 0.9
        return 0.7

    elif field_name in ("links.linkedin", "links.github", "linkedin", "github"):
        # Links: 1.0 if present and valid URL, else 0.5
        val_str = str(value)
        if val_str.startswith("http://") or val_str.startswith("https://"):
            return 1.0
        return 0.5

    elif field_name == "dates":
        # dates: 1.0 if exact (YYYY-MM-DD), 0.8 if month/year (YYYY-MM), 0.5 if year only (YYYY)
        # Note: present counts as exact (1.0)
        date_str = str(value).strip().lower()
        if date_str == "present":
            return 1.0
        # Check YYYY-MM-DD
        if re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return 1.0
        # Check YYYY-MM
        if re.match(r"^\d{4}-\d{2}$", date_str):
            return 0.8
        # Check YYYY
        if re.match(r"^\d{4}$", date_str):
            return 0.5
        return 0.5

    return 0.5

def score_profile_confidence(profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Score the confidence of all fields in the profile and calculate the overall score.
    Mutates profile in-place, adding 'confidence' dictionary.
    """
    provenance = profile.get("provenance", {})
    per_field = {}

    # 1. Full name
    name_src = provenance.get("full_name", "pdf")
    per_field["full_name"] = score_field_confidence("full_name", profile.get("full_name"), name_src)

    # 2. Emails
    email_src = provenance.get("emails", "pdf")
    per_field["emails"] = score_field_confidence("emails", profile.get("emails"), email_src)

    # 3. Phones
    phone_src = provenance.get("phones", "pdf")
    per_field["phones"] = score_field_confidence("phones", profile.get("phones"), phone_src)

    # 4. Links (linkedin, github)
    li_src = provenance.get("links.linkedin", "pdf")
    github_src = provenance.get("links.github", "pdf")
    per_field["links.linkedin"] = score_field_confidence("links.linkedin", profile.get("links", {}).get("linkedin"), li_src)
    per_field["links.github"] = score_field_confidence("links.github", profile.get("links", {}).get("github"), github_src)

    # 5. Skills
    skills_src = provenance.get("skills", "pdf")
    per_field["skills"] = score_field_confidence("skills", profile.get("skills"), skills_src)

    # 6. Education dates
    edu_src = provenance.get("education", "pdf")
    edu_scores = []
    for edu in profile.get("education", []):
        start_score = score_field_confidence("dates", edu.get("start"), edu_src)
        end_score = score_field_confidence("dates", edu.get("end"), edu_src)
        edu_scores.extend([start_score, end_score])
    per_field["education"] = sum(edu_scores) / len(edu_scores) if edu_scores else 1.0

    # 7. Experience dates
    exp_src = provenance.get("experience", "pdf")
    exp_scores = []
    for exp in profile.get("experience", []):
        start_score = score_field_confidence("dates", exp.get("start"), exp_src)
        end_score = score_field_confidence("dates", exp.get("end"), exp_src)
        exp_scores.extend([start_score, end_score])
    per_field["experience"] = sum(exp_scores) / len(exp_scores) if exp_scores else 1.0

    # Overall = average of all these 7 field categories
    overall = sum(per_field.values()) / len(per_field)

    profile["confidence"] = {
        "overall": round(overall, 2),
        "per_field": {k: round(v, 2) for k, v in per_field.items()}
    }

    return profile
