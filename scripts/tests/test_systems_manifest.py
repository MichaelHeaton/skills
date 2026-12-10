"""The systems manifest: every skill is flagged, every flag points at a real skill and system.
Run: python3 -m unittest scripts.tests.test_systems_manifest -v
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "manifests" / "systems.json"
SKILLS = ROOT / "skills"


def load():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


class SystemsManifestTest(unittest.TestCase):
    def setUp(self):
        self.data = load()
        self.systems = self.data["systems"]
        self.skills = self.data["skills"]

    def test_manifest_is_a_map_of_skills_to_systems(self):
        self.assertIsInstance(self.systems, list)
        self.assertTrue(self.systems, "the systems list is empty")
        self.assertIsInstance(self.skills, dict)

    def test_systems_are_named_once(self):
        self.assertEqual(len(self.systems), len(set(self.systems)), "a system is listed twice")
        for system in self.systems:
            self.assertIsInstance(system, str)
            self.assertTrue(system.strip(), "a system has an empty name")

    def test_every_skill_on_disk_is_flagged(self):
        on_disk = {p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()}
        missing = sorted(on_disk - set(self.skills))
        self.assertEqual(missing, [], f"skills with no manifest row: {', '.join(missing)}")

    def test_every_flag_points_at_a_real_skill(self):
        on_disk = {p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()}
        unknown = sorted(set(self.skills) - on_disk)
        self.assertEqual(unknown, [], f"manifest ids with no skills/<id>/SKILL.md: {', '.join(unknown)}")

    def test_every_skill_names_at_least_one_known_system(self):
        for skill, assigned in self.skills.items():
            with self.subTest(skill=skill):
                self.assertIsInstance(assigned, list)
                self.assertTrue(assigned, f"{skill} is listed but goes to no system")
                unknown = sorted(set(assigned) - set(self.systems))
                self.assertEqual(unknown, [], f"{skill} names unknown systems: {', '.join(unknown)}")


if __name__ == "__main__":
    unittest.main()
