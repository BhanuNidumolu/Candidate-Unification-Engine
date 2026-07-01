"""
Unit tests for the merger module.
Tests candidate matching, conflict resolution, union lists, and separate candidates fallback.
"""

import unittest
from pipeline.merger import merge_profiles, clean_name, profiles_match

class TestMerger(unittest.TestCase):
    """Test cases for merger.py functions."""

    def setUp(self) -> None:
        """Set up sample profiles for test cases."""
        self.profile_pdf = {
            "full_name": "Nidumolu Bhanu Prasad",
            "emails": ["bhanunidumolu@gmail.com"],
            "phones": ["+916305065459"],
            "links": {"linkedin": "https://linkedin.com/in/bhanunidumolu", "github": None},
            "skills": ["Java", "FastAPI", "Docker"],
            "education": [
                {
                    "institution": "VIT Amaravati",
                    "degree": "B.Tech",
                    "field": "CSE",
                    "start": "2018-07",
                    "end": "2022-05",
                    "gpa": 8.7
                }
            ],
            "experience": [
                {
                    "title": "Backend Developer",
                    "company": "Tech Corp",
                    "start": "2022-06",
                    "end": "2024-03",
                    "description": "Short description from PDF",
                    "location": None
                }
            ]
        }

        self.profile_json = {
            "full_name": "Bhanu Prasad",  # Conflicting name
            "emails": ["bhanunidumolu@gmail.com"], # Matching email
            "phones": ["+916305065459"],
            "links": {"linkedin": "https://linkedin.com/in/bhanunidumolu", "github": "https://github.com/bhanunidumolu"},
            "skills": ["Spring Boot", "FastAPI", "AWS", "Kafka"],
            "education": [],
            "experience": [
                {
                    "title": "Backend Developer",
                    "company": "Tech Corp",
                    "start": "2022-06",
                    "end": "2024-03",
                    "description": "Richer, much longer description extracted from JSON structured import.",
                    "location": "Bangalore, India"
                }
            ]
        }

    def test_profiles_match(self) -> None:
        """Test candidate matching based on priority identifier overlap."""
        # Match by email
        self.assertTrue(profiles_match(self.profile_pdf, self.profile_json))
        
        # Match by phone only
        p1 = {"phones": ["+916305065459"], "emails": [], "full_name": "A"}
        p2 = {"phones": ["+916305065459"], "emails": [], "full_name": "B"}
        self.assertTrue(profiles_match(p1, p2))

        # Match by name only
        p3 = {"phones": [], "emails": [], "full_name": "Bhanu Prasad"}
        p4 = {"phones": [], "emails": [], "full_name": "bhanuprasad"}
        self.assertTrue(profiles_match(p3, p4))

        # No match
        p5 = {"phones": ["+1111"], "emails": ["a@b.com"], "full_name": "Alice"}
        p6 = {"phones": ["+2222"], "emails": ["c@d.com"], "full_name": "Bob"}
        self.assertFalse(profiles_match(p5, p6))

    def test_merge_conflicting_names(self) -> None:
        """Test conflict resolution for strings (picking higher confidence source)."""
        # Profile from JSON has structural correctness (1.0 name score)
        # PDF NER gets lower score. Let's merge pdf and json.
        merged = merge_profiles([(self.profile_pdf, "pdf"), (self.profile_json, "json")])[0]
        
        # Name should resolve to JSON source name or PDF depending on scores.
        # JSON name confidence is 1.0. PDF name confidence is 0.8.
        # So name should resolve to JSON name: "Bhanu Prasad"
        self.assertEqual(merged["full_name"], "Bhanu Prasad")
        self.assertEqual(merged["provenance"]["full_name"], "json")

    def test_union_merge_skills(self) -> None:
        """Test union merge of list fields (skills, emails, phones)."""
        merged = merge_profiles([(self.profile_pdf, "pdf"), (self.profile_json, "json")])[0]
        
        # Skills union: Java, FastAPI, Docker, Spring Boot, AWS, Kafka
        expected_skills = {"Java", "FastAPI", "Docker", "Spring Boot", "AWS", "Kafka"}
        self.assertEqual(set(merged["skills"]), expected_skills)
        
        # Provenance should indicate multiple sources
        self.assertIn("pdf", merged["provenance"]["skills"])
        self.assertIn("json", merged["provenance"]["skills"])

    def test_experience_deduplicate_and_merge(self) -> None:
        """Test that duplicate experience entries are merged, taking the richer description."""
        merged = merge_profiles([(self.profile_pdf, "pdf"), (self.profile_json, "json")])[0]
        
        self.assertEqual(len(merged["experience"]), 1)
        exp = merged["experience"][0]
        self.assertEqual(exp["company"], "Tech Corp")
        # Should pick the longer description
        self.assertEqual(exp["description"], "Richer, much longer description extracted from JSON structured import.")
        # Should merge location
        self.assertEqual(exp["location"], "Bangalore, India")

    def test_separate_candidates_fallback(self) -> None:
        """Test fallback policy: profiles with no shared identifiers are kept separate."""
        profile_alice = {
            "full_name": "Alice Smith",
            "emails": ["alice@gmail.com"],
            "phones": ["+12061112222"],
            "skills": ["Python"]
        }
        profile_bob = {
            "full_name": "Bob Jones",
            "emails": ["bob@gmail.com"],
            "phones": ["+12063334444"],
            "skills": ["Java"]
        }
        
        merged_list = merge_profiles([(profile_alice, "pdf"), (profile_bob, "json")])
        
        # Output should be list of 2 separate profiles, not merged
        self.assertEqual(len(merged_list), 2)
        names = {p["full_name"] for p in merged_list}
        self.assertEqual(names, {"Alice Smith", "Bob Jones"})

if __name__ == "__main__":
    unittest.main()
