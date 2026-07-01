"""
Unit tests for the extractor module.
Tests raw text extraction, JSON parsed profiles, and corrupt PDF fallbacks.
"""

import os
import unittest
from pipeline.extractor import extract_from_json, extract_from_pdf, parse_raw_text

class TestExtractor(unittest.TestCase):
    """Test cases for extractor.py functions."""

    def setUp(self) -> None:
        """Set up test environment."""
        # Simple plain text resume sample
        self.raw_resume_text = """
        Nidumolu Bhanu Prasad
        Email: bhanunidumolu@gmail.com
        Phone: +91 63050 65459
        LinkedIn: https://linkedin.com/in/bhanunidumolu
        GitHub: https://github.com/bhanunidumolu

        EXPERIENCE
        Software Engineer
        Innovate LLC
        2024-04 to present
        Built high-performance APIs with FastAPI.

        EDUCATION
        B.Tech in CSE
        VIT Amaravati
        2018-07 to 2022-05
        GPA: 8.7/10

        SKILLS
        Java, Spring Boot, FastAPI, Kafka, MongoDB, Docker, AWS
        """
        
        # Paths for testing file-based extractions
        self.test_dir = os.path.dirname(os.path.abspath(__file__))
        self.json_path = os.path.join(self.test_dir, "..", "samples", "sample_linkedin.json")

    def test_parse_raw_text(self) -> None:
        """Test parsing unstructured plain text resume using regex + NER."""
        parsed = parse_raw_text(self.raw_resume_text)
        
        # Verify simple matches
        self.assertEqual(parsed["full_name"], "Nidumolu Bhanu Prasad")
        self.assertIn("bhanunidumolu@gmail.com", parsed["emails"])
        self.assertIn("+91 63050 65459", parsed["phones"])
        self.assertEqual(parsed["links"]["linkedin"], "https://linkedin.com/in/bhanunidumolu")
        self.assertEqual(parsed["links"]["github"], "https://github.com/bhanunidumolu")
        
        # Verify skills extraction
        self.assertTrue(any(s.lower() == "java" for s in parsed["skills"]))
        self.assertTrue(any(s.lower() == "fastapi" for s in parsed["skills"]))
        self.assertTrue(any(s.lower() == "docker" for s in parsed["skills"]))
        
        # Verify education
        self.assertTrue(len(parsed["education"]) >= 1)
        edu = parsed["education"][0]
        self.assertEqual(edu["institution"], "VIT Amaravati")
        self.assertEqual(edu["gpa"], 8.7)
        
        # Verify experience
        self.assertTrue(len(parsed["experience"]) >= 1)
        exp = parsed["experience"][0]
        self.assertEqual(exp["company"], "Innovate LLC")
        self.assertEqual(exp["start"], "2024-04")
        self.assertEqual(exp["end"], "present")

    def test_extract_from_json(self) -> None:
        """Test parsing standard LinkedIn JSON structure directly."""
        if os.path.exists(self.json_path):
            parsed = extract_from_json(self.json_path)
            self.assertEqual(parsed["full_name"], "Nidumolu Bhanu Prasad")
            self.assertIn("bhanunidumolu@gmail.com", parsed["emails"])
            self.assertIn("+916305065459", parsed["phones"])
            self.assertEqual(parsed["links"]["linkedin"], "https://linkedin.com/in/bhanunidumolu")
            self.assertEqual(parsed["links"]["github"], "https://github.com/bhanunidumolu")
            self.assertIn("Spring Boot", parsed["skills"])
            self.assertEqual(len(parsed["education"]), 1)
            self.assertEqual(parsed["education"][0]["institution"], "VIT Amaravati")
            self.assertEqual(len(parsed["experience"]), 2)
        else:
            self.skipTest(f"JSON test file not found at {self.json_path}")

    def test_corrupt_pdf_graceful_handling(self) -> None:
        """Test that a corrupt PDF logs a warning and returns an empty profile structure without crashing."""
        corrupt_pdf_path = os.path.join(self.test_dir, "corrupt.pdf")
        
        # Create a dummy corrupted file
        with open(corrupt_pdf_path, "w") as f:
            f.write("corrupted content not matching pdf signature")
            
        try:
            parsed = extract_from_pdf(corrupt_pdf_path)
            # Should return empty canonical structure
            self.assertIsNone(parsed.get("full_name"))
            self.assertEqual(parsed.get("emails"), [])
            self.assertEqual(parsed.get("phones"), [])
            self.assertEqual(parsed.get("skills"), [])
            self.assertEqual(parsed.get("education"), [])
            self.assertEqual(parsed.get("experience"), [])
        finally:
            if os.path.exists(corrupt_pdf_path):
                os.remove(corrupt_pdf_path)

if __name__ == "__main__":
    unittest.main()
