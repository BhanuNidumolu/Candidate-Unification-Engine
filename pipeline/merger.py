"""
Module for merging candidate profiles extracted from multiple sources.
Performs candidate matching using identifiers (email > phone > name).
If no match keys overlap, treats them as separate candidates.
Resolves conflicts using field-level confidence scores and records provenance.
"""

import logging
from typing import Any, Dict, List, Tuple
from pipeline.scorer import score_field_confidence

logger = logging.getLogger("resume_pipeline.merger")

def clean_name(name: Any) -> str:
    """Clean name string for matching."""
    if not name:
        return ""
    return "".join(name.split()).lower()

def profiles_match(p1: Dict[str, Any], p2: Dict[str, Any]) -> bool:
    """
    Check if two profiles refer to the same candidate based on match keys.
    
    Priority order: email > phone > full_name.
    """
    # 1. Match by Email
    emails1 = set(p1.get("emails", []) or [])
    emails2 = set(p2.get("emails", []) or [])
    if emails1 and emails2 and (emails1 & emails2):
        logger.debug("Profiles matched by email: %s", emails1 & emails2)
        return True

    # 2. Match by Phone
    phones1 = set(p1.get("phones", []) or [])
    phones2 = set(p2.get("phones", []) or [])
    if phones1 and phones2 and (phones1 & phones2):
        logger.debug("Profiles matched by phone: %s", phones1 & phones2)
        return True

    # 3. Match by Name
    name1 = clean_name(p1.get("full_name"))
    name2 = clean_name(p2.get("full_name"))
    if name1 and name2 and name1 == name2:
        logger.debug("Profiles matched by full name: %s", p1.get("full_name"))
        return True

    return False

def merge_profiles(profiles_with_sources: List[Tuple[Dict[str, Any], str]]) -> List[Dict[str, Any]]:
    """
    Match and merge profiles from different sources.
    
    If profiles represent different candidates (no matching identifier),
    keeps them separate and returns a list of canonical merged profiles.

    Args:
        profiles_with_sources: List of tuples (profile_dict, source_type).
                               e.g., [(profile1, 'pdf'), (profile2, 'json')]

    Returns:
        List of merged canonical profiles.
    """
    if not profiles_with_sources:
        return []

    # Group profiles that match
    groups: List[List[Tuple[Dict[str, Any], str]]] = []
    
    for profile, source in profiles_with_sources:
        matched_group = None
        for group in groups:
            # Check if this profile matches any profile in the group
            if any(profiles_match(profile, g_prof) for g_prof, _ in group):
                matched_group = group
                break
        
        if matched_group is not None:
            matched_group.append((profile, source))
            logger.info("Added source '%s' to matched candidate group.", source)
        else:
            groups.append([(profile, source)])
            logger.info("Created new candidate group for source '%s'.", source)

    merged_results = []
    for group in groups:
        merged_results.append(merge_group(group))

    return merged_results

def merge_group(group: List[Tuple[Dict[str, Any], str]]) -> Dict[str, Any]:
    """
    Merge a group of matching profiles into a single canonical profile.
    
    Calculates field confidence scores to resolve string conflicts.
    """
    if len(group) == 1:
        # Single source profile: build default provenance and return
        profile, source = group[0]
        merged = dict(profile)
        # Add basic confidence and provenance
        provenance = {}
        for k in ["full_name", "emails", "phones", "skills", "education", "experience"]:
            if k == "links":
                provenance["links.linkedin"] = source
                provenance["links.github"] = source
            else:
                provenance[k] = source
        merged["provenance"] = provenance
        merged["errors"] = []
        return merged

    # Compute confidence scores for all fields in each source profile
    scored_profiles = []
    for profile, source in group:
        scores = {}
        # Email score
        scores["emails"] = score_field_confidence("emails", profile.get("emails"), source)
        # Phone score
        scores["phones"] = score_field_confidence("phones", profile.get("phones"), source)
        # Name score
        scores["full_name"] = score_field_confidence("full_name", profile.get("full_name"), source)
        # Skills score
        scores["skills"] = score_field_confidence("skills", profile.get("skills"), source)
        # Links score
        scores["linkedin"] = score_field_confidence("links.linkedin", profile.get("links", {}).get("linkedin"), source)
        scores["github"] = score_field_confidence("links.github", profile.get("links", {}).get("github"), source)
        
        scored_profiles.append((profile, source, scores))

    merged = {
        "full_name": None,
        "emails": [],
        "phones": [],
        "links": {"linkedin": None, "github": None},
        "skills": [],
        "education": [],
        "experience": [],
        "provenance": {},
        "errors": []
    }

    # Resolve Strings: full_name
    best_name_score = -1.0
    best_name_source = None
    for profile, source, scores in scored_profiles:
        score = scores.get("full_name", 0.0)
        val = profile.get("full_name")
        if val and score > best_name_score:
            best_name_score = score
            merged["full_name"] = val
            best_name_source = source
    merged["provenance"]["full_name"] = best_name_source or group[0][1]

    # Resolve Links: linkedin, github
    for link_type in ["linkedin", "github"]:
        best_link_score = -1.0
        best_link_source = None
        for profile, source, scores in scored_profiles:
            score = scores.get(link_type, 0.0)
            val = profile.get("links", {}).get(link_type)
            if val and score > best_link_score:
                best_link_score = score
                merged["links"][link_type] = val
                best_link_source = source
        merged["provenance"][f"links.{link_type}"] = best_link_source or group[0][1]

    # Resolve Lists (Skills): Union merge and deduplicate case-insensitively
    all_skills = []
    skill_sources = []
    for profile, source, _ in scored_profiles:
        skills = profile.get("skills", [])
        if skills:
            all_skills.extend(skills)
            skill_sources.append(source)
    # Deduplicate preserving case of the first occurrence (already normalized, but double check)
    seen_skills = set()
    deduped_skills = []
    for skill in all_skills:
        if skill.lower() not in seen_skills:
            seen_skills.add(skill.lower())
            deduped_skills.append(skill)
    merged["skills"] = deduped_skills
    merged["provenance"]["skills"] = ", ".join(sorted(set(skill_sources))) if skill_sources else group[0][1]

    # Resolve Lists (Emails and Phones): Union and deduplicate
    all_emails = []
    email_sources = []
    for profile, source, _ in scored_profiles:
        emails = profile.get("emails", [])
        if emails:
            all_emails.extend(emails)
            email_sources.append(source)
    merged["emails"] = list(sorted(set(all_emails)))
    merged["provenance"]["emails"] = ", ".join(sorted(set(email_sources))) if email_sources else group[0][1]

    all_phones = []
    phone_sources = []
    for profile, source, _ in scored_profiles:
        phones = profile.get("phones", [])
        if phones:
            all_phones.extend(phones)
            phone_sources.append(source)
    merged["phones"] = list(sorted(set(all_phones)))
    merged["provenance"]["phones"] = ", ".join(sorted(set(phone_sources))) if phone_sources else group[0][1]

    # Resolve Structured Lists: Education
    # Match on (institution, degree) keys case-insensitively
    edu_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    edu_sources: Dict[Tuple[str, str], List[str]] = {}
    
    for profile, source, _ in scored_profiles:
        for edu in profile.get("education", []):
            inst = edu.get("institution", "").strip()
            deg = edu.get("degree", "").strip()
            key = (inst.lower(), deg.lower())
            
            if key not in edu_map:
                edu_map[key] = dict(edu)
                edu_sources[key] = [source]
            else:
                # Merge fields: take values if existing is empty
                existing = edu_map[key]
                if not existing.get("field") and edu.get("field"):
                    existing["field"] = edu["field"]
                if not existing.get("start") and edu.get("start"):
                    existing["start"] = edu["start"]
                if not existing.get("end") and edu.get("end"):
                    existing["end"] = edu["end"]
                if existing.get("gpa") is None and edu.get("gpa") is not None:
                    existing["gpa"] = edu["gpa"]
                edu_sources[key].append(source)

    merged["education"] = list(edu_map.values())
    
    # Provenance for education: compile all sources involved
    all_edu_sources = set()
    for src_list in edu_sources.values():
        all_edu_sources.update(src_list)
    merged["provenance"]["education"] = ", ".join(sorted(all_edu_sources)) if all_edu_sources else group[0][1]

    # Resolve Structured Lists: Experience
    # Match on (company, title) keys case-insensitively
    exp_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    exp_sources: Dict[Tuple[str, str], List[str]] = {}
    
    for profile, source, _ in scored_profiles:
        for exp in profile.get("experience", []):
            comp = exp.get("company", "").strip()
            tit = exp.get("title", "").strip()
            key = (comp.lower(), tit.lower())
            
            if key not in exp_map:
                exp_map[key] = dict(exp)
                exp_sources[key] = [source]
            else:
                # Merge fields: take longer description
                existing = exp_map[key]
                desc_existing = existing.get("description", "")
                desc_new = exp.get("description", "")
                if len(desc_new) > len(desc_existing):
                    existing["description"] = desc_new
                if not existing.get("start") and exp.get("start"):
                    existing["start"] = exp["start"]
                if not existing.get("end") and exp.get("end"):
                    existing["end"] = exp["end"]
                if not existing.get("location") and exp.get("location"):
                    existing["location"] = exp["location"]
                exp_sources[key].append(source)

    merged["experience"] = list(exp_map.values())
    
    # Provenance for experience: compile all sources involved
    all_exp_sources = set()
    for src_list in exp_sources.values():
        all_exp_sources.update(src_list)
    merged["provenance"]["experience"] = ", ".join(sorted(all_exp_sources)) if all_exp_sources else group[0][1]

    # Clean conflicts logs
    for key, src_str in merged["provenance"].items():
        if "," in src_str:
            logger.info("Conflict resolved or fields merged for path '%s' from multiple sources: %s", key, src_str)

    return merged
