"""The morning skill reads due dates from the shared report by name and says so when it is empty or unreadable.
Run: python3 -m unittest scripts.tests.test_skill_morning -v"""
import datetime
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = (ROOT / "skills" / "morning" / "SKILL.md").read_text()
TEXT = re.sub(r"\s+", " ", RAW)
SCENARIOS = json.loads((ROOT / "evals" / "morning" / "scenarios.json").read_text())
LINK = "https://iris.specterrealm.com/tickets/"


def due_line(row):
    """The due-section line the skill's step 3 describes, built from one report row."""
    due = datetime.date.fromisoformat(row["due_date"])
    days = row["days_left"]
    if days == -1:
        left = "1 day overdue"
    elif days < 0:
        left = f"{-days} days overdue"
    elif days == 0:
        left = "due today"
    elif days == 1:
        left = "1 day left"
    else:
        left = f"{days} days left"
    date = f"{due:%a} {due.day} {due:%b %Y}"
    return f"- [{row['ref']}]({LINK}{row['ref']}) {row['title']}: due {date} (Mountain), {left}"


def due_section(rows):
    overdue = [due_line(r) for r in rows if r["days_left"] < 0]
    soon = [due_line(r) for r in rows if r["days_left"] >= 0]
    if not rows:
        return ["Nothing due in the next 30 days."]
    return (["**Overdue**", *overdue] if overdue else []) + (["**Due soon**", *soon] if soon else [])


class MorningSkill(unittest.TestCase):
    def test_frontmatter_is_name_and_description_only(self):
        head = RAW.split("---")[1]
        keys = [l.split(":")[0] for l in head.strip().splitlines()]
        self.assertEqual(keys, ["name", "description"])
        self.assertIn("name: morning", head)

    def test_due_section_follows_waiting_on_you(self):
        self.assertLess(RAW.index("### 1. Waiting on you"), RAW.index("### 2. Due in the next 30 days"))

    def test_calls_the_shared_report_by_name_and_writes_no_query_of_its_own(self):
        self.assertIn("Call `iris_tickets_shared_search_run` with the name `due-next-30-days` and no query of your own", TEXT)
        self.assertIn("Never write your own due-date query", TEXT)
        self.assertNotRegex(RAW, r"due\s*[<>=]")

    def test_overdue_first_with_link_mountain_date_and_days_left(self):
        self.assertIn("**Overdue** for rows with `days_left` below 0, then **Due soon**", TEXT)
        self.assertIn(f"[<REF>]({LINK}<REF>)", TEXT)
        self.assertIn("(Mountain)", TEXT)
        self.assertIn("never from your own arithmetic", TEXT)
        self.assertIn("`1 day overdue` when it is -1", TEXT)

    def test_empty_report_is_one_line_and_a_failed_read_is_not_empty(self):
        self.assertIn("write exactly one line and nothing else in the section: `Nothing due in the next 30 days.`", TEXT)
        self.assertIn("Never write the empty line for a failed read", TEXT)

    def test_example_line_in_the_skill_matches_the_format(self):
        example = re.search(r"^\s*`(- \[LAB-12\].*)`$", RAW, re.M).group(1)
        row = {"ref": "LAB-12", "title": "Renew the hub subscription", "due_date": "2026-12-15", "days_left": 7}
        self.assertEqual(example, due_line(row))

    def test_scenarios_match_the_format(self):
        for s in SCENARIOS:
            with self.subTest(s["name"]):
                if "report_error" in s:
                    self.assertEqual(s["expect_lines"], [f"Could not read the due-next-30-days report: {s['report_error']}."])
                else:
                    self.assertEqual(s["expect_lines"], due_section(s["report_rows"]))

    def test_scenarios_cover_overdue_soon_empty_and_error(self):
        lines = [l for s in SCENARIOS for l in s["expect_lines"]]
        for needle in ("days overdue", "1 day overdue", "due today", "1 day left", "days left", "Nothing due in the next 30 days.", "Could not read"):
            self.assertTrue(any(needle in l for l in lines), needle)

    def test_scenario_rows_are_in_report_order(self):
        for s in SCENARIOS:
            dates = [r["due_date"] for r in s.get("report_rows", [])]
            self.assertEqual(dates, sorted(dates), s["name"])


if __name__ == "__main__":
    unittest.main()
