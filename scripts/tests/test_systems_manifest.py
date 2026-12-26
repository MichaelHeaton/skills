"""The systems manifest: every skill is flagged, every flag points at a real skill and system.
Run: python3 -m unittest scripts.tests.test_systems_manifest -v
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "manifests" / "systems.json"
SKILLS = ROOT / "skills"


def no_duplicate_keys(pairs):
    """A repeated key in one JSON object is an edit mistake, not a last-wins override."""
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"duplicate key in the manifest: {key}")
        seen[key] = value
    return seen


def gateway_served(skill):
    """A skill whose front matter has `roles` is served by the gateway, so its row is `[]` (manifests/README.md)."""
    path = SKILLS / skill / "SKILL.md"
    if not path.is_file():
        return False
    head = path.read_text(encoding="utf-8").split("\n---", 1)[0]
    return any(line.startswith("roles:") for line in head.splitlines())


def load(path=MANIFEST):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicate_keys)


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

    def test_every_plugin_skill_has_a_skill_file(self):
        marketplace = load(ROOT / ".claude-plugin" / "marketplace.json")
        listed = [path for plugin in marketplace["plugins"] for path in plugin["skills"]]
        self.assertTrue(listed, "the plugin lists no skills")
        missing = [path for path in listed if not (ROOT / path / "SKILL.md").is_file()]
        self.assertEqual(missing, [], f"plugin skills with no SKILL.md: {', '.join(missing)}")

    def test_every_skill_names_at_least_one_known_system(self):
        for skill, assigned in self.skills.items():
            with self.subTest(skill=skill):
                self.assertIsInstance(assigned, list)
                if not gateway_served(skill):
                    self.assertTrue(assigned, f"{skill} is listed but goes to no system")
                unknown = sorted(set(assigned) - set(self.systems))
                self.assertEqual(unknown, [], f"{skill} names unknown systems: {', '.join(unknown)}")

    def test_a_skill_is_not_listed_for_a_system_twice(self):
        for skill, assigned in self.skills.items():
            with self.subTest(skill=skill):
                self.assertEqual(len(assigned), len(set(assigned)), f"{skill} repeats a system")

    def test_a_repeated_key_is_an_error(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "systems.json"
            path.write_text(
                '{"systems": ["personal"], "skills": {"retro": ["personal"], "retro": ["personal"]}}',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "duplicate key"):
                load(path)


if __name__ == "__main__":
    unittest.main()
