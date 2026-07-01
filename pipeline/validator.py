"""
Module for validating the canonical or projected resume profile against a JSON schema.
Utilizes the jsonschema library. If validation fails, logs errors and appends them
to the output profile's 'errors' list instead of crashing.
"""

import json
import logging
import os
from typing import Any, Dict, Optional
import jsonschema
from jsonschema import Draft7Validator

logger = logging.getLogger("resume_pipeline.validator")

# Default path to the canonical schema
DEFAULT_SCHEMA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "schemas",
    "canonical.json"
)

def load_schema(schema_path: str) -> Dict[str, Any]:
    """Load JSON schema from file path."""
    try:
        with open(schema_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error("Failed to load schema from '%s': %s. Using fallback simple schema.", schema_path, e)
        # Fallback minimal schema
        return {
            "type": "object",
            "properties": {
                "errors": {"type": "array", "items": {"type": "string"}}
            }
        }

def validate_profile(data: Dict[str, Any], schema_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Validate the profile dictionary against the JSON schema.
    
    If validation fails, logs the warnings, appends all validation errors
    to the profile's 'errors' key, and returns the profile without crashing.
    """
    if not schema_path:
        schema_path = DEFAULT_SCHEMA_PATH

    schema = load_schema(schema_path)
    
    # Ensure errors key exists in profile
    if "errors" not in data:
        data["errors"] = []

    # Create jsonschema validator
    try:
        validator = Draft7Validator(schema)
        # Iterate over all errors
        errors = list(validator.iter_errors(data))
        
        if errors:
            logger.warning("Profile validation failed with %d errors.", len(errors))
            for err in errors:
                # Format path nicely (e.g. 'education[0].gpa' or 'full_name')
                path_str = " -> ".join(str(p) for p in err.path)
                msg = f"Schema validation error at '{path_str}': {err.message}" if path_str else f"Schema validation error: {err.message}"
                logger.warning(msg)
                
                # Append to list of errors if not already present
                if msg not in data["errors"]:
                    data["errors"].append(msg)
        else:
            logger.info("Profile successfully validated against schema.")
            
    except Exception as e:
        msg = f"Internal validation error running jsonschema: {e}"
        logger.error(msg)
        if msg not in data["errors"]:
            data["errors"].append(msg)

    return data
