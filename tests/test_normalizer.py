"""
Unit tests for the normalizer module.
Tests date conversion, phone E.164 normalization, and skill canonicalization.
"""

import unittest
from pipeline.normalizer import normalize_date, normalize_phone, normalize_skills

class TestNormalizer(unittest.TestCase):
    """Test cases for normalizer.py functions."""

    def test_phone_normalization(self) -> None:
        """Test that different phone formats normalize to standard E.164."""
        # Standard US format
        self.assertEqual(normalize_phone("1-212-456-7890"), "+12124567890")
        self.assertEqual(normalize_phone("+1 (212) 456-7890"), "+12124567890")
        
        # Standard Indian formats
        self.assertEqual(normalize_phone("+916305065459"), "+916305065459")
        self.assertEqual(normalize_phone("06305065459"), "+916305065459")
        self.assertEqual(normalize_phone("6305065459"), "+916305065459")
        self.assertEqual(normalize_phone("+91 63050-65459"), "+916305065459")
        
        # Fallback for unrecognizable format
        self.assertEqual(normalize_phone("12345"), "12345")
        self.assertEqual(normalize_phone(""), "")

    def test_date_iso_conversion(self) -> None:
        """Test arbitrary date string parsing into YYYY-MM ISO format."""
        # Simple year-month
        self.assertEqual(normalize_date("2024-04"), "2024-04")
        self.assertEqual(normalize_date("2024/04"), "2024-04")
        
        # Written months
        self.assertEqual(normalize_date("April 2024"), "2024-04")
        self.assertEqual(normalize_date("Apr 2024"), "2024-04")
        
        # Year only fallback (defaults to January of that year)
        self.assertEqual(normalize_date("2022"), "2022-01")
        
        # Present/Current normalization
        self.assertEqual(normalize_date("Present"), "present")
        self.assertEqual(normalize_date("current"), "present")
        self.assertEqual(normalize_date("now"), "present")
        self.assertEqual(normalize_date(""), "present")
        
        # Fallback for unrecognized formats
        self.assertEqual(normalize_date("some-random-date"), "some-random-date")

    def test_skill_canonicalization(self) -> None:
        """Test skill mapping to standard values and case normalization."""
        skills_input = ["ML", "JS", "k8s", "DL", "NLP", "Java", "fastapi"]
        expected_output = [
            "Machine Learning", 
            "JavaScript", 
            "Kubernetes", 
            "Deep Learning", 
            "Natural Language Processing", 
            "Java", 
            "FastAPI"
        ]
        self.assertEqual(normalize_skills(skills_input), expected_output)

    def test_skill_case_deduplication(self) -> None:
        """Test that duplicate skills with different casing are merged."""
        skills_input = ["Machine Learning", "ml", "ML", "java", "Java"]
        expected_output = ["Machine Learning", "Java"]
        self.assertEqual(normalize_skills(skills_input), expected_output)

    def test_unknown_skill_passthrough(self) -> None:
        """Test that unknown abbreviations are preserved as-is."""
        skills_input = ["CustomSkillABC", "ANOTHER_SKILL"]
        expected_output = ["CustomSkillABC", "ANOTHER_SKILL"]
        self.assertEqual(normalize_skills(skills_input), expected_output)

if __name__ == "__main__":
    unittest.main()
