import unittest

from utils.parser import (
    extract_email,
    extract_phone,
    extract_section,
    extract_skills,
    looks_like_name,
    normalize_text,
)


class ResumeParserTests(unittest.TestCase):
    def test_extracts_email(self):
        self.assertEqual(extract_email("Contact: roshan.dev@example.com"), "roshan.dev@example.com")

    def test_extracts_phone_with_country_code(self):
        phone = extract_phone("Phone: +91 98765 43210")
        self.assertTrue(phone)
        self.assertEqual(len("".join(filter(str.isdigit, phone))), 12)

    def test_detects_skill_without_substring_false_positive(self):
        skills = extract_skills("Experienced JavaScript developer")
        self.assertIn("Javascript", skills)
        self.assertNotIn("Java", skills.split(", "))

    def test_detects_java_when_standalone(self):
        skills = extract_skills("Experience with Java and Spring")
        self.assertIn("Java", skills)

    def test_section_stops_at_next_heading_even_when_empty(self):
        text = "Education\nExperience\nSoftware Engineer at Example"
        self.assertEqual(extract_section(text, "education"), "")

    def test_section_collects_content_until_next_heading(self):
        text = "Education\nBSc Computer Science\nExperience\nDeveloper"
        self.assertEqual(extract_section(text, "education"), "BSc Computer Science")

    def test_normalizes_whitespace(self):
        self.assertEqual(normalize_text("  Name   Here  \n\n  Email  "), "Name Here\nEmail")

    def test_name_fallback_rejects_contact_line(self):
        self.assertFalse(looks_like_name("roshan@example.com"))
        self.assertTrue(looks_like_name("Roshan Kumar"))


if __name__ == "__main__":
    unittest.main()
