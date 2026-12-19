"""Gateway-served skills follow the front matter convention in docs/decisions/gateway-skill-front-matter.md.
A skill is gateway-served when its front matter has `roles`. Such a skill is named `iris-...`, lists its roles in the
one-line form the gateway reads, carries a whole-number `version`, installs on no machine (systems.json `[]`) and is
not served by the Claude plugin (.claude-plugin/marketplace.json).
Run: python3 -m unittest scripts.tests.test_gateway_skills -v
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
MANIFEST = ROOT / "manifests" / "systems.json"
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
# The gateway's own pattern for one group name; a name it refuses hides the skill from everyone.
GROUP = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,99}$")
VERSION = re.compile(r"^[1-9][0-9]*$")


def front_matter(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        return {}
    fields = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line and not line.startswith((" ", "-")):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


def roles(value):
    """The groups of a one-line `[a, b]` list, or None when the value is not in that form."""
    if not (value.startswith("[") and value.endswith("]")):
        return None
    return [item.strip() for item in value[1:-1].split(",")]


def gateway_skills():
    return {p.parent.name: front_matter(p) for p in sorted(SKILLS.glob("*/SKILL.md")) if "roles" in front_matter(p)}


class GatewaySkillsTest(unittest.TestCase):
    def test_there_is_at_least_one_gateway_skill(self):
        self.assertTrue(gateway_skills(), "no skill has roles; the convention is untested")

    def test_name_has_the_iris_prefix(self):
        for name in gateway_skills():
            with self.subTest(skill=name):
                self.assertTrue(name.startswith("iris-"), "a gateway-served skill is named iris-<name>")

    def test_roles_are_a_one_line_list_of_group_names(self):
        for name, fields in gateway_skills().items():
            with self.subTest(skill=name):
                groups = roles(fields["roles"])
                self.assertIsNotNone(groups, "write roles as [group-a, group-b] on one line")
                self.assertTrue(groups and all(groups), "roles is empty or has an empty item")
                for group in groups:
                    self.assertRegex(group, GROUP)
                self.assertEqual(len(groups), len(set(groups)), "a group is listed twice")

    def test_version_is_a_whole_number(self):
        for name, fields in gateway_skills().items():
            with self.subTest(skill=name):
                self.assertRegex(fields.get("version", ""), VERSION, "version: 1, then 2, 3, ... on each change")

    def test_version_only_with_roles(self):
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            fields = front_matter(path)
            with self.subTest(skill=path.parent.name):
                self.assertFalse("version" in fields and "roles" not in fields, "version without roles")

    def test_gateway_skills_install_on_no_machine(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))["skills"]
        for name in gateway_skills():
            with self.subTest(skill=name):
                self.assertEqual(manifest.get(name), [], "a gateway-served skill has no local copy")

    def test_gateway_skills_are_not_in_the_plugin(self):
        plugins = json.loads(MARKETPLACE.read_text(encoding="utf-8"))["plugins"]
        served = {Path(entry).name for plugin in plugins for entry in plugin.get("skills", [])}
        for name in gateway_skills():
            with self.subTest(skill=name):
                self.assertNotIn(name, served, "a gateway-served skill is not also served by the Claude plugin")


if __name__ == "__main__":
    unittest.main()
