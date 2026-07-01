"""
Unit tests for the projector module.
Tests path evaluation syntax (index, projection, nesting), field renaming,
and on_missing strategies (null, omit, error).
"""

import unittest
from pipeline.projector import project_profile, resolve_path

class TestProjector(unittest.TestCase):
    """Test cases for projector.py functions."""

    def setUp(self) -> None:
        """Set up standard canonical profile for testing."""
        self.profile = {
            "full_name": "Nidumolu Bhanu Prasad",
            "emails": ["bhanunidumolu@gmail.com", "secondary@gmail.com"],
            "phones": ["+916305065459"],
            "links": {
                "linkedin": "https://linkedin.com/in/bhanunidumolu",
                "github": "https://github.com/bhanunidumolu"
            },
            "skills": ["Java", "FastAPI", "Kafka"],
            "education": [
                {"institution": "VIT Amaravati", "degree": "B.Tech"}
            ],
            "confidence": {
                "overall": 0.95,
                "per_field": {"full_name": 1.0, "skills": 0.9}
            },
            "provenance": {
                "full_name": "json",
                "emails": "json"
            },
            "errors": []
        }

    def test_path_resolver_simple(self) -> None:
        """Test simple path resolutions."""
        val, exists = resolve_path(self.profile, "full_name")
        self.assertTrue(exists)
        self.assertEqual(val, "Nidumolu Bhanu Prasad")

    def test_path_resolver_nested(self) -> None:
        """Test dot notation path resolutions."""
        val, exists = resolve_path(self.profile, "links.linkedin")
        self.assertTrue(exists)
        self.assertEqual(val, "https://linkedin.com/in/bhanunidumolu")

    def test_path_resolver_index(self) -> None:
        """Test array index path resolutions."""
        val, exists = resolve_path(self.profile, "emails[0]")
        self.assertTrue(exists)
        self.assertEqual(val, "bhanunidumolu@gmail.com")

        val_second, exists_second = resolve_path(self.profile, "emails[1]")
        self.assertTrue(exists_second)
        self.assertEqual(val_second, "secondary@gmail.com")

        val_oob, exists_oob = resolve_path(self.profile, "emails[5]")
        self.assertFalse(exists_oob)
        self.assertIsNone(val_oob)

    def test_path_resolver_projection(self) -> None:
        """Test array projection syntax (field[].name)."""
        val, exists = resolve_path(self.profile, "education[].institution")
        self.assertTrue(exists)
        self.assertEqual(val, ["VIT Amaravati"])

        # Test on simple list of strings
        val_skills, exists_skills = resolve_path(self.profile, "skills[].name")
        self.assertTrue(exists_skills)
        # Fallback maps simple string lists back
        self.assertEqual(val_skills, ["Java", "FastAPI", "Kafka"])

    def test_projector_renaming(self) -> None:
        """Test field renaming and confidence/provenance inclusion."""
        config = {
            "fields": [
                {"path": "name", "from": "full_name", "type": "string"},
                {"path": "primary_email", "from": "emails[0]", "type": "string"},
                {"path": "github_link", "from": "links.github", "type": "string"}
            ],
            "include_confidence": True,
            "on_missing": "null"
        }
        
        projected = project_profile(self.profile, config)
        
        self.assertEqual(projected["name"], "Nidumolu Bhanu Prasad")
        self.assertEqual(projected["primary_email"], "bhanunidumolu@gmail.com")
        self.assertEqual(projected["github_link"], "https://github.com/bhanunidumolu")
        self.assertIn("confidence", projected)
        self.assertEqual(projected["confidence"]["overall"], 0.95)

    def test_on_missing_null(self) -> None:
        """Test that missing fields map to null under the null strategy."""
        config = {
            "fields": [
                {"path": "middle_name", "from": "middle_name", "required": False},
                {"path": "missing_phone", "from": "phones[5]", "required": False}
            ],
            "on_missing": "null"
        }
        
        projected = project_profile(self.profile, config)
        
        self.assertIn("middle_name", projected)
        self.assertIsNone(projected["middle_name"])
        self.assertIn("missing_phone", projected)
        self.assertIsNone(projected["missing_phone"])

    def test_on_missing_omit(self) -> None:
        """Test that missing fields are omitted under the omit strategy."""
        config = {
            "fields": [
                {"path": "middle_name", "from": "middle_name", "required": False},
                {"path": "missing_phone", "from": "phones[5]", "required": False}
            ],
            "on_missing": "omit"
        }
        
        projected = project_profile(self.profile, config)
        
        self.assertNotIn("middle_name", projected)
        self.assertNotIn("missing_phone", projected)

    def test_on_missing_error(self) -> None:
        """Test that missing required fields append error messages under the error strategy."""
        config = {
            "fields": [
                {"path": "missing_required", "from": "nonexistent_field", "required": True}
            ],
            "on_missing": "error"
        }
        
        projected = project_profile(self.profile, config)
        
        # Should not crash, but should append error
        self.assertIn("errors", projected)
        self.assertTrue(any("missing_required" in err for err in projected["errors"]))

    def test_projector_normalization_and_provenance(self) -> None:
        """Test field-level normalization and enabling/disabling provenance."""
        # Unnormalized input phone and skill
        unnormalized_profile = {
            "full_name": "Test Name",
            "phones": ["6305065459"],  # Needs E164
            "skills": ["ml", "k8s"],   # Needs canonical mapping
            "provenance": {
                "full_name": "txt",
                "phones": "txt",
                "skills": "txt"
            },
            "errors": []
        }
        
        # Config 1: Normalize and include provenance
        config_with_prov = {
            "fields": [
                {"path": "phone", "from": "phones[0]", "normalize": "E164"},
                {"path": "skills", "from": "skills", "normalize": "canonical"}
            ],
            "include_provenance": True
        }
        
        proj1 = project_profile(unnormalized_profile, config_with_prov)
        self.assertEqual(proj1["phone"], "+916305065459")
        self.assertEqual(proj1["skills"], ["Machine Learning", "Kubernetes"])
        self.assertIn("provenance", proj1)
        
        # Config 2: Disable provenance
        config_no_prov = {
            "fields": [
                {"path": "phone", "from": "phones[0]", "normalize": "E164"}
            ],
            "include_provenance": False
        }
        proj2 = project_profile(unnormalized_profile, config_no_prov)
        self.assertNotIn("provenance", proj2)

if __name__ == "__main__":
    unittest.main()
