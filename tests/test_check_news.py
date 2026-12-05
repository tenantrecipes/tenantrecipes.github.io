#!/usr/bin/env python3
"""Offline tests for the news/cyber pre-build check (tools/check_news.py) and the evening writers.

  python3 tests/test_check_news.py     exit code != 0 = a check failed.

No live network: external URLs are mocked. Run tools/check_news.py without --no-links
against the real tree to check current content.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from urllib.error import URLError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_news as CN  # noqa: E402

TODAY = date(2026, 12, 5)
TOOLS = ROOT / "tools"


def news_item(**overrides):
    item = {
        "id": "test-item",
        "status": "published",
        "title": "A change in Exchange Online",
        "date": "2026-12-01",
        "category": "M365",
        "summary": "First sentence is about the change. Second sentence says what it means.",
        "why": "Admins need to plan the cutover.",
        "todo": ["Review the message centre post today."],
        "primary": {"title": "Message centre MC1", "url": "https://example.com/mc1"},
        "sources": [{"title": "Message centre MC1", "url": "https://example.com/mc1", "checked": "2026-12-01"}],
        "last_verified": "2026-12-01",
    }
    item.update(overrides)
    return item


def cyber_item(**overrides):
    item = {
        "id": "cve-2026-0001-example",
        "status": "published",
        "type": "vulnerability",
        "area": "services",
        "title": "Example product: crafted input leads to code execution",
        "summary": "Vendor advisory for a remote code execution bug in a supported release.",
        "category": "Web/Runtime",
        "vendor": "Example",
        "product": "Example Server",
        "severity": "Critical",
        "exploited": False,
        "advisory_date": "2026-12-01",
        "kev_added": None,
        "affected": ["Example Server 1.0"],
        "fixed": ["Example Server 1.1"],
        "action": "Upgrade to 1.1 or isolate the service from untrusted networks.",
        "cves": [{"id": "CVE-2026-0001", "cvss": 9.8, "cvss_source": "Example", "cvss_version": "3.1"}],
        "steps": ["Inventory affected builds.", "Apply the vendor fix."],
        "pitfalls": ["The portable zip is often missed by software inventory."],
        "sources": [{"title": "Vendor advisory", "url": "https://example.com/advisory", "checked": "2026-12-01"}],
        "last_verified": "2026-12-01",
        "created": "2026-12-01",
        "updated": "2026-12-01",
    }
    item.update(overrides)
    return item


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1) + "\n")


def tree_with(*entries, recipes=None):
    """entries: (kind, obj). recipes: list of recipe ids to create empty-ish placeholders."""
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    (root / "data" / "news").mkdir(parents=True)
    (root / "data" / "cyber").mkdir(parents=True)
    for kind, obj in entries:
        folder = "news" if kind == "news" else "cyber"
        write_json(root / "data" / folder / f'{obj["id"]}.json', obj)
    for rid in recipes or []:
        write_json(root / "data" / "recipes" / f"{rid}.json", {"id": rid})
    return tmp, root


def run_validate(root, check_links=False, opener=None, today=TODAY, items=None):
    if items is None:
        return CN.validate_tree(root, today=today, check_links=check_links, opener=opener, jobs=1)
    return CN.validate_new(items, root, today=today, check_links=check_links, opener=opener, jobs=1)


class SchemaAndDates(unittest.TestCase):
    def test_valid_news_and_cyber_pass(self):
        tmp, root = tree_with(("news", news_item()), ("cyber", cyber_item()))
        with tmp:
            r = run_validate(root)
            self.assertTrue(r.ok, r.issues)
            self.assertEqual(r.items, 2)

    def test_missing_required_field_fails(self):
        item = news_item()
        del item["why"]
        tmp, root = tree_with(("news", item))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("missing why" in i.message or "missing 'why'" in i.message or "missing why" in i.message
                                or "why" in i.message for i in r.errors), r.errors)

    def test_bad_date_format_fails(self):
        tmp, root = tree_with(("news", news_item(date="01-12-2026")))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("date" in i.message and "YYYY-MM-DD" in i.message for i in r.errors), r.errors)

    def test_invalid_calendar_date_fails(self):
        tmp, root = tree_with(("news", news_item(last_verified="2026-02-31")))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("calendar date" in i.message for i in r.errors), r.errors)

    def test_future_last_verified_fails(self):
        tmp, root = tree_with(("news", news_item(last_verified="2026-12-20")))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("future" in i.message and "last_verified" in i.message for i in r.errors), r.errors)

    def test_future_effective_is_allowed(self):
        tmp, root = tree_with(("news", news_item(effective="2027-04-01")))
        with tmp:
            r = run_validate(root)
            self.assertTrue(r.ok, r.issues)

    def test_future_source_checked_fails(self):
        item = news_item(sources=[{
            "title": "Message centre MC1", "url": "https://example.com/mc1", "checked": "2026-12-31"
        }])
        tmp, root = tree_with(("news", item))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("checked" in i.message and "future" in i.message for i in r.errors), r.errors)

    def test_filename_must_match_id(self):
        tmp, root = tree_with(("news", news_item(id="test-item")))
        with tmp:
            src = root / "data" / "news" / "test-item.json"
            dest = root / "data" / "news" / "other-name.json"
            dest.write_text(src.read_text())
            src.unlink()
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("file name" in i.message or "id" in i.message.lower() for i in r.errors), r.errors)

    def test_summary_sentence_count(self):
        tmp, root = tree_with(("news", news_item(summary="Only one sentence.")))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("summary" in i.message for i in r.errors), r.errors)

    def test_invalid_json_fails(self):
        tmp, root = tree_with()
        with tmp:
            (root / "data" / "news" / "broken.json").write_text("{not json")
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("invalid JSON" in i.message for i in r.errors), r.errors)

    def test_cyber_missing_cve_fails(self):
        tmp, root = tree_with(("cyber", cyber_item(cves=[])))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("CVE" in i.message or "cve" in i.message.lower() for i in r.errors), r.errors)


class UniqueIds(unittest.TestCase):
    def test_duplicate_news_ids_fail(self):
        tmp, root = tree_with(("news", news_item(id="same-id")))
        with tmp:
            write_json(root / "data" / "news" / "other.json", news_item(id="same-id"))
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("duplicate id" in i.message or "file name" in i.message or "must equal id" in i.message
                                or "must match file name" in i.message for i in r.errors), r.errors)

    def test_news_and_cyber_cannot_share_an_id(self):
        shared = "shared-item"
        tmp, root = tree_with(("news", news_item(id=shared)), ("cyber", cyber_item(id=shared)))
        with tmp:
            r = run_validate(root)
            self.assertFalse(r.ok)
            self.assertTrue(any("both news and cyber" in i.message for i in r.errors), r.errors)

    def test_new_item_may_overwrite_same_id(self):
        tmp, root = tree_with(("news", news_item(id="test-item")))
        with tmp:
            updated = news_item(id="test-item", title="Updated title that is still a plain statement")
            r = run_validate(root, items=[("news", updated)])
            self.assertTrue(r.ok, r.issues)

    def test_new_item_cannot_collide_with_the_other_collection(self):
        tmp, root = tree_with(("cyber", cyber_item(id="test-item")))
        with tmp:
            r = run_validate(root, items=[("news", news_item(id="test-item"))])
            self.assertFalse(r.ok)
            self.assertTrue(any("both news and cyber" in i.message for i in r.errors), r.errors)


class Links(unittest.TestCase):
    def test_missing_related_recipe_fails(self):
        item = news_item(related=[{"title": "Missing recipe", "url": "recipes/does-not-exist.html"}])
        tmp, root = tree_with(("news", item))
        with tmp:
            r = run_validate(root, check_links=True)
            self.assertFalse(r.ok)
            self.assertTrue(any("missing" in i.message and "does-not-exist" in i.message for i in r.errors), r.errors)

    def test_existing_related_recipe_passes(self):
        item = news_item(related=[{"title": "A recipe", "url": "recipes/known-recipe.html"}],
                         recipe="known-recipe")
        tmp, root = tree_with(("news", item), recipes=["known-recipe"])
        with tmp:
            r = run_validate(root, check_links=True, opener=lambda u: ("ok", f"{u} -> HTTP 200"))
            self.assertTrue(r.ok, r.issues)

    def test_http_404_is_a_hard_error(self):
        tmp, root = tree_with(("news", news_item()))
        with tmp:
            def opener(url):
                return "error", f"{url} -> HTTP 404"
            r = run_validate(root, check_links=True, opener=opener)
            self.assertFalse(r.ok)
            self.assertTrue(any("HTTP 404" in i.message for i in r.errors), r.errors)
            self.assertEqual(r.warnings, [])

    def test_http_403_is_a_warning_and_does_not_fail(self):
        tmp, root = tree_with(("news", news_item()))
        with tmp:
            def opener(url):
                return "warning", f"{url} -> HTTP 403 (often a bot check; treated as a warning)"
            r = run_validate(root, check_links=True, opener=opener)
            self.assertTrue(r.ok, r.issues)
            self.assertTrue(r.warnings)
            self.assertTrue(any("403" in i.message for i in r.warnings), r.warnings)

    def test_timeout_is_a_warning_and_does_not_fail(self):
        tmp, root = tree_with(("news", news_item()))
        with tmp:
            def opener(url):
                return "warning", f"{url} -> timeout"
            r = run_validate(root, check_links=True, opener=opener)
            self.assertTrue(r.ok, r.issues)
            self.assertTrue(any("timeout" in i.message for i in r.warnings), r.warnings)

    def test_classify_status_matches_the_policy(self):
        self.assertEqual(CN.classify_status(200)[0], "ok")
        self.assertEqual(CN.classify_status(301)[0], "ok")
        self.assertEqual(CN.classify_status(404)[0], "error")
        self.assertEqual(CN.classify_status(410)[0], "error")
        self.assertEqual(CN.classify_status(403)[0], "warning")
        self.assertEqual(CN.classify_status(429)[0], "warning")
        self.assertEqual(CN.classify_status(503)[0], "warning")
        self.assertEqual(CN.classify_status("timeout")[0], "warning")

    def test_real_checker_treats_urlerror_timeout_as_warning(self):
        # Drive the live checker with a stub that raises, without touching the network.
        original = CN._open

        def boom(url, method, timeout):
            raise URLError(TimeoutError("timed out"))

        CN._open = boom
        try:
            level, detail = CN.check_one_url("https://example.com/x", timeout=1)
            self.assertEqual(level, "warning")
            self.assertIn("timeout", detail)
        finally:
            CN._open = original


class CliAndWriters(unittest.TestCase):
    def test_cli_no_links_on_valid_tree_exits_zero(self):
        tmp, root = tree_with(("news", news_item()), ("cyber", cyber_item()))
        with tmp:
            rc = subprocess.call(
                [sys.executable, str(TOOLS / "check_news.py"), "--root", str(root), "--no-links"],
                cwd=str(ROOT),
            )
            self.assertEqual(rc, 0)

    def test_cli_exits_one_on_hard_error(self):
        tmp, root = tree_with(("news", news_item(summary="One sentence only.")))
        with tmp:
            rc = subprocess.call(
                [sys.executable, str(TOOLS / "check_news.py"), "--root", str(root), "--no-links"],
                cwd=str(ROOT),
            )
            self.assertEqual(rc, 1)

    def test_news_writer_writes_only_when_valid(self):
        tmp, root = tree_with()
        with tmp:
            items = root / "items.py"
            items.write_text(
                "items = [dict(id='writer-item', title='Writer item title here',"
                " category='M365',"
                " summary='First sentence is here. Second sentence follows it.',"
                " why='Because admins must act.', todo=['Read the advisory.'],"
                " primary=('Advisory', 'https://example.com/a'),"
                " sources=[src('Advisory', 'https://example.com/a')],\n"
                " effective_note='Rolling out now.')]\n"
            )
            out = root / "data" / "news"
            rc = subprocess.call(
                [sys.executable, str(TOOLS / "news.py"), "--date", "2026-12-05",
                 "--items", str(items), "--out", str(out) + "/", "--root", str(root), "--no-links"],
                cwd=str(ROOT),
            )
            self.assertEqual(rc, 0)
            written = out / "writer-item.json"
            self.assertTrue(written.is_file())
            data = json.loads(written.read_text())
            self.assertEqual(data["id"], "writer-item")
            self.assertEqual(data["date"], "2026-12-05")

    def test_news_writer_does_not_write_on_failure(self):
        tmp, root = tree_with()
        with tmp:
            items = root / "items.py"
            items.write_text(
                "items = [dict(id='bad-item', title='Bad',"
                " category='M365',"
                " summary='Only one sentence.',"
                " why='Because.', todo=['Act.'],"
                " primary=('Advisory', 'https://example.com/a'),"
                " sources=[src('Advisory', 'https://example.com/a')],"
                " effective_note='n')]\n"
            )
            out = root / "out"
            out.mkdir()
            rc = subprocess.call(
                [sys.executable, str(TOOLS / "news.py"), "--date", "2026-12-05",
                 "--items", str(items), "--out", str(out) + "/", "--root", str(root), "--no-links"],
                cwd=str(ROOT),
            )
            self.assertEqual(rc, 1)
            self.assertEqual(list(out.glob("*.json")), [])

    def test_cyber_writer_writes_valid_item(self):
        tmp, root = tree_with()
        with tmp:
            items = root / "items.py"
            # A compact but valid vulnerability, using s() and D from the writer.
            items.write_text(
                "E = [dict(id='cve-2026-9999-writer', area='services',"
                " title='Writer test product: a documented flaw',"
                " summary='A short summary of the advisory.',"
                " category='Web/Runtime', vendor='Example', product='Server',"
                " severity='High', exploited=False, advisory_date=D, kev_added=None,"
                " affected=['1.0'], fixed=['1.1'],"
                " action='Upgrade to 1.1 now and review exposure.',"
                " cves=[{'id':'CVE-2026-9999','cvss':7.5,'cvss_source':'Example','cvss_version':'3.1'}],"
                " steps=['Find it.','Patch it.'], pitfalls=['Inventory misses portable builds.'],"
                " sources=[s('Advisory', 'https://example.com/adv')])]\n"
            )
            out = root / "data" / "cyber"
            rc = subprocess.call(
                [sys.executable, str(TOOLS / "cyber.py"), "--date", "2026-12-05",
                 "--items", str(items), "--out", str(out) + "/", "--root", str(root), "--no-links"],
                cwd=str(ROOT),
            )
            self.assertEqual(rc, 0, "cyber writer should accept a valid item")
            self.assertTrue((out / "cve-2026-9999-writer.json").is_file())


if __name__ == "__main__":
    os.chdir(ROOT)
    result = unittest.main(verbosity=2, exit=False)
    sys.exit(0 if result.result.wasSuccessful() else 1)
