"""
Module for projecting and reshaping the canonical profile using a runtime config.
Supports field renaming, path-based extraction (nested fields, array indexes,
and list projections like 'skills[].name'), and on_missing policies.
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("resume_pipeline.projector")

class ProjectionError(Exception):
    """Exception raised when a projection requirement is violated (e.g. required field missing)."""
    pass

def parse_path_component(component: str) -> Tuple[str, Optional[str], Optional[int]]:
    """
    Parse a path component to identify array projections or indexes.
    
    Returns a tuple of (clean_name, array_type, index).
    - array_type: 'projection' (for '[]') or 'index' (for '[N]'), or None
    - index: integer value of index if array_type is 'index', else None
    """
    match_proj = re.match(r"^([a-zA-Z0-9_-]+)\[\]$", component)
    if match_proj:
        return match_proj.group(1), "projection", None

    match_idx = re.match(r"^([a-zA-Z0-9_-]+)\[(\d+)\]$", component)
    if match_idx:
        return match_idx.group(1), "index", int(match_idx.group(2))

    return component, None, None

def resolve_path(data: Any, path: str) -> Tuple[Any, bool]:
    """
    Evaluate a path string against a data structure.
    
    Supports:
    - Dot notation: 'links.linkedin'
    - Array indexes: 'emails[0]'
    - Array projections: 'skills[].name'

    Returns:
        A tuple: (value, exists_boolean)
    """
    if not path or data is None:
        return None, False

    parts = path.split(".")
    current = data

    for idx, part in enumerate(parts):
        if current is None:
            return None, False

        clean_name, arr_type, arr_idx = parse_path_component(part)

        # 1. Fetch current key
        if isinstance(current, dict):
            if clean_name not in current:
                return None, False
            current = current[clean_name]
        elif hasattr(current, clean_name):
            current = getattr(current, clean_name)
        else:
            return None, False

        # 2. Process array subscript if any
        if arr_type == "index":
            if not isinstance(current, list):
                logger.warning("Path component '%s' expects a list, but found %s", part, type(current))
                return None, False
            if arr_idx < 0 or arr_idx >= len(current):
                logger.debug("Array index out of bounds in path component '%s'", part)
                return None, False
            current = current[arr_idx]

        elif arr_type == "projection":
            if not isinstance(current, list):
                logger.warning("Path component '%s' expects a list for projection, but found %s", part, type(current))
                return None, False

            # If this is the last component, return the list itself
            if idx == len(parts) - 1:
                return current, True

            # Otherwise, evaluate the remaining path on each element of the list
            remaining_path = ".".join(parts[idx + 1:])
            projected_list = []
            for item in current:
                # If item is a dict, evaluate path
                if isinstance(item, dict):
                    val, exists = resolve_path(item, remaining_path)
                    if exists and val is not None:
                        projected_list.append(val)
                elif isinstance(item, str) and remaining_path in ("name", "value"):
                    # Fallback: if list is of strings and we want name/value, return string
                    projected_list.append(item)
                else:
                    # Generic fallback
                    projected_list.append(item)
            return (projected_list, True) if projected_list else ([], True)

    return current, True

def project_profile(canonical_profile: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Project the canonical profile into a reshaped dict according to the configuration.

    Args:
        canonical_profile: The canonical profile dict.
        config: The projection config dict.

    Returns:
        The projected profile.
    """
    from pipeline.normalizer import normalize_phone, normalize_skills

    projected = {}
    on_missing = config.get("on_missing", "null").lower()
    errors = list(canonical_profile.get("errors", []))

    fields = config.get("fields", [])
    for field_conf in fields:
        target_path = field_conf.get("path")
        source_path = field_conf.get("from", target_path)
        is_required = field_conf.get("required", False)
        norm_type = field_conf.get("normalize")

        # Resolve the source value
        value, exists = resolve_path(canonical_profile, source_path)

        if not exists or value is None or (isinstance(value, list) and not value):
            if is_required:
                msg = f"Missing required field: '{target_path}' (resolved from '{source_path}')"
                logger.warning(msg)
                if on_missing == "error":
                    errors.append(msg)
                    projected[target_path] = None
                    continue
                elif on_missing == "omit":
                    continue
                else:  # "null"
                    projected[target_path] = None
            else:
                if on_missing == "omit":
                    continue
                else:  # "null"
                    projected[target_path] = None
        else:
            # Apply field-level normalization if requested at the projection layer
            if norm_type:
                norm_type = norm_type.lower()
                if norm_type == "e164":
                    if isinstance(value, list):
                        value = [normalize_phone(v) for v in value]
                    else:
                        value = normalize_phone(value)
                elif norm_type == "canonical":
                    if isinstance(value, list):
                        value = normalize_skills(value)
                    else:
                        value = normalize_skills([value])[0] if value else value
            
            projected[target_path] = value

    # Include confidence if configured
    if config.get("include_confidence", False) and "confidence" in canonical_profile:
        projected["confidence"] = canonical_profile["confidence"]

    # Include provenance if configured (default to True if not specified)
    if config.get("include_provenance", True) and "provenance" in canonical_profile:
        # Filter provenance to only match fields that exist in projected output
        projected_provenance = {}
        for k, v in canonical_profile["provenance"].items():
            for target_field in projected:
                if k.startswith(target_field) or target_field.startswith(k.split(".")[0]):
                    projected_provenance[target_field] = v
        projected["provenance"] = projected_provenance
        
    projected["errors"] = errors

    return projected
