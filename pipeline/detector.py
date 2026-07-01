"""
Module for detecting the source file format (PDF, JSON, TXT).
Provides detection logic using file extensions and file content signatures.
"""

import logging
import os
from typing import Literal

logger = logging.getLogger("resume_pipeline.detector")

class DetectionError(Exception):
    """Exception raised when file detection fails or files are missing/inaccessible."""
    pass

def detect_source_type(file_path: str) -> Literal["pdf", "json", "txt"]:
    """
    Detect the format of the given resume file.
    
    Checks both the file extension and the first few bytes (magic headers) of the file
    to determine whether it is a PDF, JSON, or TXT file.

    Args:
        file_path: Absolute or relative path to the file.

    Returns:
        One of 'pdf', 'json', or 'txt'.

    Raises:
        DetectionError: If the file does not exist, is empty, or has an unrecognized format.
    """
    if not file_path:
        raise DetectionError("No file path provided.")

    if not os.path.exists(file_path):
        raise DetectionError(f"File not found: {file_path}")

    if not os.path.isfile(file_path):
        raise DetectionError(f"Path is not a file: {file_path}")

    # Check file size
    if os.path.getsize(file_path) == 0:
        logger.warning("File %s is empty. Defaulting to txt mapping.", file_path)
        # We can map empty files to txt or raise detection error. Let's return txt for empty file to let extractor handle it.
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            return "pdf"
        elif ext == ".json":
            return "json"
        return "txt"

    # Inspect file contents (magic headers)
    try:
        with open(file_path, "rb") as f:
            header = f.read(512)
    except Exception as e:
        raise DetectionError(f"Unable to read file header for {file_path}: {e}")

    # 1. Check for PDF header (%PDF)
    if header.startswith(b"%PDF"):
        logger.info("Detected PDF format via magic bytes for: %s", file_path)
        return "pdf"

    # 2. Check for JSON header (starts with { or [ after striping whitespace)
    stripped_header = header.strip()
    if stripped_header.startswith(b"{") or stripped_header.startswith(b"["):
        logger.info("Detected JSON format via magic bytes for: %s", file_path)
        return "json"

    # 3. Fallback to extension check
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        logger.info("Detected PDF format via file extension for: %s", file_path)
        return "pdf"
    elif ext == ".json":
        logger.info("Detected JSON format via file extension for: %s", file_path)
        return "json"
    elif ext in (".txt", ".md", ".rtf"):
        logger.info("Detected TXT format via file extension for: %s", file_path)
        return "txt"

    # Try checking if it can be decoded as text
    try:
        header.decode("utf-8")
        logger.info("Detected TXT format via text decodability for: %s", file_path)
        return "txt"
    except UnicodeDecodeError:
        pass

    raise DetectionError(f"Unsupported or unrecognizable file format for: {file_path}")
