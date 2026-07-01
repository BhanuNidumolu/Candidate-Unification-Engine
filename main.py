"""
CLI entrypoint for the Resume Parsing Pipeline.
Coordinates the execution of the 7 pipeline steps:
1. DETECT - Identify file format
2. EXTRACT - Extract fields via regex, spaCy NER, or direct JSON keys
3. NORMALIZE - Canonicalize dates, phones, and skills
4. MERGE - Group by candidates and resolve conflicts
5. CONFIDENCE SCORING - Grade fields and calculate overall confidence
6. PROJECT - Apply runtime projection configurations
7. VALIDATE - Validate against JSON Schema
"""

import json
import logging
import sys
from typing import Any, Dict, List, Optional
import click

from pipeline.detector import detect_source_type, DetectionError
from pipeline.extractor import extract_from_pdf, extract_from_json, extract_from_txt
from pipeline.normalizer import normalize_profile
from pipeline.merger import merge_profiles
from pipeline.scorer import score_profile_confidence
from pipeline.projector import project_profile
from pipeline.validator import validate_profile

# Central Logging Configuration
def setup_logging(verbose: bool) -> None:
    """Configure logging format and levels."""
    level = logging.DEBUG if verbose else logging.INFO
    log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    
    # Configure root logger to output to stderr
    logging.basicConfig(
        level=level,
        format=log_format,
        handlers=[logging.StreamHandler(sys.stderr)]
    )

@click.command()
@click.option(
    "--input",
    "-i",
    "inputs",
    multiple=True,
    required=True,
    type=click.Path(exists=True, file_okay=True, dir_okay=False, readable=True),
    help="One or more input resume files (PDF, JSON, TXT). Can be specified multiple times."
)
@click.option(
    "--output",
    "-o",
    required=True,
    type=click.Path(writable=True),
    help="Path to write the final JSON profile output."
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, file_okay=True, dir_okay=False, readable=True),
    help="Path to custom runtime JSON projection configuration file."
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    default=False,
    help="Enable verbose output (DEBUG logging to stderr)."
)
def cli(inputs: List[str], output: str, config: Optional[str], verbose: bool) -> None:
    """Eightfold.ai Resume Parsing Pipeline CLI."""
    # Step 0: Setup logging level
    setup_logging(verbose)
    logger = logging.getLogger("resume_pipeline.main")
    logger.info("Starting Resume Parsing Pipeline...")
    logger.debug("Inputs: %s | Output: %s | Config: %s", inputs, output, config)

    # Step 1 & 2: Detect & Extract
    extracted_profiles = []
    for file_path in inputs:
        logger.info("Processing file: %s", file_path)
        try:
            # 1. Detect
            source_type = detect_source_type(file_path)
            logger.info("Detected source type '%s' for '%s'", source_type, file_path)
            
            # 2. Extract
            if source_type == "pdf":
                profile = extract_from_pdf(file_path)
            elif source_type == "json":
                profile = extract_from_json(file_path)
            else:  # "txt"
                profile = extract_from_txt(file_path)
                
            extracted_profiles.append((profile, source_type))
            logger.info("Successfully extracted fields from '%s'", file_path)
            
        except DetectionError as de:
            logger.error("Detection error for '%s': %s", file_path, de)
            click.echo(f"Error: {de}", err=True)
            sys.exit(1)
        except Exception as e:
            logger.error("Unexpected error during extraction for '%s': %s", file_path, e)
            click.echo(f"Unexpected error: {e}", err=True)
            sys.exit(1)

    # Step 3: Normalize
    logger.info("Step 3: Normalizing all fields...")
    normalized_profiles = []
    for profile, source in extracted_profiles:
        normalized = normalize_profile(profile)
        normalized_profiles.append((normalized, source))

    # Step 4: Merge (match and resolve conflicts)
    logger.info("Step 4: Merging sources...")
    merged_profiles = merge_profiles(normalized_profiles)
    logger.info("Merged into %d distinct candidate profiles.", len(merged_profiles))

    # Step 5: Confidence Scoring
    logger.info("Step 5: Applying confidence scoring...")
    scored_profiles = []
    for profile in merged_profiles:
        scored = score_profile_confidence(profile)
        scored_profiles.append(scored)

    # Load projection config if provided
    projection_config = None
    if config:
        logger.info("Loading projection configuration from '%s'...", config)
        try:
            with open(config, "r", encoding="utf-8") as f:
                projection_config = json.load(f)
        except Exception as e:
            logger.error("Failed to load projection config: %s", e)
            click.echo(f"Error: Invalid configuration file: {e}", err=True)
            sys.exit(1)

    # Step 6 & 7: Project & Validate
    final_outputs = []
    for profile in scored_profiles:
        # 6. Project
        if projection_config:
            logger.info("Step 6: Projecting profile according to runtime config...")
            try:
                final_profile = project_profile(profile, projection_config)
            except Exception as e:
                logger.error("Projection failed: %s", e)
                # Fallback: append error to errors list
                profile["errors"].append(f"Projection failed: {e}")
                final_profile = profile
        else:
            final_profile = profile

        # 7. Validate
        logger.info("Step 7: Validating final profile shape...")
        # If there is a projection, it has a custom shape, but we can validate against the canonical
        # schema if no config was applied. For custom projections, they might not match canonical.json.
        # However, the assignment says: "Validate projected output against a JSON schema. If validation fails: return partial output with errors key."
        # We validate the profile using validator.py
        validated_profile = validate_profile(final_profile)
        final_outputs.append(validated_profile)

    # Write output: if 1 candidate, output a single dict; if multiple, output list of dicts.
    logger.info("Writing output to '%s'...", output)
    try:
        output_data = final_outputs[0] if len(final_outputs) == 1 else final_outputs
        with open(output, "w", encoding="utf-8") as f:
            json.dump(output_data, f, indent=2)
        logger.info("Successfully completed parsing pipeline. Output saved.")
    except Exception as e:
        logger.error("Failed to write output file '%s': %s", output, e)
        click.echo(f"Error: Failed to write output: {e}", err=True)
        sys.exit(1)

if __name__ == "__main__":
    cli()
