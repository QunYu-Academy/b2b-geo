"""Offline regression tests for the user-facing CLI. Never contacts ChatGPT."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "b2b-geo" / "scripts" / "geo.py"
Obj = dict[str, Any]
P = "Who makes small runs of machined housings for Germany?"
Q = "What should be included in the bore inspection report?"
COMPANY = "FabrikAlpha"
SITE = "https://fabrikalpha.example/"
LABEL = "https://docs.example/housing"


def profile() -> Obj:
    return {
        "site": SITE,
        "brand": COMPANY,
        "aliases": ["Fab Alpha"],
        "product": "Aluminium housings",
        "market": "DE",
        "language": "English",
        "questions": [{"text": P, "kind": "supplier"}, {"text": Q, "kind": "research"}],
    }


def evidence(key: str = "Q01-1", phase: str = "ask") -> Obj:
    return {
        "id": key,
        "phase": phase,
        "thread": "T" + key,
        "question": P if key.startswith("Q01") else Q,
        "condition": "DE, English, web on",
        "at": "2026-01-13T10:00:00Z",
        "quality": "complete",
        "answer": "Start with OtherCo. See the guide.",
        "recommended": ["OtherCo"],
        "search": "yes",
        "links_checked": "yes",
        "links": [{"kind": "citation", "quote": "See the guide.", "url": LABEL}],
    }


class TestGeo(unittest.TestCase):
    def setUp(self) -> None:
        area = tempfile.TemporaryDirectory(prefix="geo-automation-")
        self.addCleanup(area.cleanup)
        self.tmp = Path(area.name)
        self.run_dir = self.tmp / "GEO 本地"

    def call(self, cmd: str, *args: str, fail: bool = False) -> Obj:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), cmd, str(self.run_dir), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=12,
        )
        if fail:
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return {}
        self.assertEqual(result.returncode, 0, result.stderr)
        out: Obj = json.loads(result.stdout)
        return out

    def file(self, o: Obj, name: str = "in.json") -> str:
        path = self.tmp / name
        path.write_text(json.dumps(o), encoding="utf-8")
        return str(path)

    def start(self, mode: str = "project", data: Obj | None = None) -> None:
        self.call("init", self.file(data or profile()), "--mode", mode)

    def test_private_project_two_questions_and_recovery(self) -> None:
        self.call("init", self.file(profile()))
        first = self.call("begin")
        self.assertEqual((first["action"], first["send"]), ("new_chat", P))
        self.assertNotIn(COMPANY, str(first))
        again = self.call("begin")
        self.assertEqual(again["action"], "inspect_before_retry")
        self.assertNotIn("send", again)
        self.call("defer", "Q01-1", "ask", "waiting")
        self.assertEqual(self.call("begin")["send"], Q)
        self.call("resume", "Q01-1", fail=True)
        self.call("confirm", "Q02-1", "ask", "T2", "--search", "yes")
        self.assertEqual(self.call("begin")["action"], "needs_user")
        self.call("resume", "Q01-1")
        self.call("confirm", "Q01-1", "ask", "T2", "--search", "yes", fail=True)
        self.call("confirm", "Q01-1", "ask", "T1", "--search", "yes")
        for phase in ("review", "audit", "file"):
            for n in ("1", "2"):
                key = f"Q0{n}-1"
                turn = self.call("begin")
                self.assertEqual((turn["phase"], turn["id"], turn["thread"]), (phase, key, "T" + n))
                if phase == "review":
                    self.assertNotIn(COMPANY, turn["send"])
                if phase == "audit":
                    for token in (SITE, COMPANY, key):
                        self.assertIn(token, turn["send"])
                if phase == "file":
                    self.assertNotIn("send", turn)
                    self.call("confirm", key, phase, "T" + n, "--project", "other", fail=True)
                    self.call("confirm", key, phase, "T" + n, "--project", turn["project"])
                else:
                    self.call("confirm", key, phase, "T" + n)
        summary = self.call("begin")
        self.assertEqual(summary["action"], "new_project_chat")
        for item in (P, Q, "Q01-1", "Q02-1"):
            self.assertIn(item, summary["send"])
        options = ["--project", summary["project"], "--result", "complete"]
        self.call("confirm", "ALL", "summary", "T1", *options, fail=True)
        self.call("confirm", "ALL", "summary", "T3", *options)
        self.assertEqual(self.call("begin")["action"], "open_native_guide")
        self.assertNotIn("answer", self.call("dump")["jobs"]["Q01-1"]["turns"]["ask"])

    def test_resume_bound_conversation_before_answer(self) -> None:
        self.start()
        self.call("begin")
        url = "https://chatgpt.com/c/demo-01"
        self.call("bind", "Q01-1", "T1", url + "?private=x", fail=True)
        self.call("bind", "Q01-1", "T1", url)
        self.call("defer", "Q01-1", "ask", "generating")
        self.call("begin")
        self.call("bind", "Q02-1", "T2", "https://chatgpt.com/g/g-test/c/demo-01", fail=True)
        self.call("stop", "Q02-1", "ask", "failed")
        restored = self.call("resume", "Q01-1")
        self.assertEqual(restored["private_url"], url)
        self.assertEqual(restored["action"], "inspect_before_retry")
        note = Path(self.call("handoff")["file"]).read_text(encoding="utf-8")
        self.assertIn(url, note)
        self.assertNotIn("新建普通对话", note)
        self.call("confirm", "Q01-1", "ask", "T1", "--search", "unknown")
        self.assertEqual(self.call("begin")["private_url"], url)

    def test_mode_switch_manual_step_and_failed_question(self) -> None:
        self.start()
        self.call("assist")
        self.call("begin")
        handoff = Path(self.call("handoff")["file"]).read_text(encoding="utf-8")
        self.assertIn(P, handoff)
        self.assertNotIn(COMPANY, handoff)
        self.call("unsent", "Q01-1", "ask", "not sent")
        self.assertEqual(self.call("begin")["send"], P)
        self.call("save", self.file(evidence()), fail=True)
        self.call("confirm", "Q01-1", "ask", "TQ01-1", "--search", "yes")
        self.call("begin")
        self.call("stop", "Q02-1", "ask", "no response")
        self.call("import", self.file({"records": [evidence()]}))
        self.assertEqual(self.call("begin")["phase"], "review")
        self.call("stop", "Q01-1", "review", "website unavailable")
        self.assertEqual(self.call("status")["action"], "synthesize")
        report = Path(self.call("guide")["guide"]).read_text(encoding="utf-8")
        self.assertIn("1/2", report)
        self.assertIn("no response", report)
        self.assertIn("部分资料", report)
        self.assertEqual(self.call("status")["action"], "open_local_guide")

    def test_no_brand_or_unauthorized_capture(self) -> None:
        self.call("init", self.file(profile()), "--mode", "permitted", fail=True)
        for q in (
            "What about Fab Alpha?",
            "Company FABRIKALPHA?",
            "Browse https://unrelated.example/",
            "ask joe@internal.org",
        ):
            p = profile()
            p["questions"][0]["text"] = q
            self.call("init", self.file(p), fail=True)
        p = profile()
        p["questions"][0]["repeat"] = 2
        self.start("archive", p)
        self.assertEqual(list(self.call("dump")["jobs"]), ["Q01-1", "Q01-2", "Q02-1"])
        self.call("init", self.file(p), fail=True)

    def test_invalid_sources_and_import_atomicity(self) -> None:
        self.start("archive")
        bad: list[Obj] = [
            {"question": P},
            {"thread": "TQ01-1"},
            {"recommended": ["Absent"]},
            {"links": [{"kind": "citation", "quote": "fabricated", "url": LABEL}]},
            {"links": [{"kind": "later", "url": "javascript:alert(0)"}]},
            {"links": None},
        ]
        for err in bad:
            self.call("import", self.file({"records": [evidence(), dict(evidence("Q02-1"), **err)]}), fail=True)
        self.assertEqual(self.call("dump")["jobs"]["Q01-1"]["turns"], {})

    def test_citation_isolation_and_retest(self) -> None:
        self.start("archive")
        original = evidence()
        original["links"].extend([{"url": SITE, "kind": "panel"}, {"url": SITE, "kind": "later"}])
        research = dict(evidence("Q02-1"), search="unknown")
        after = dict(evidence(phase="audit"), links=[{"url": SITE, "kind": "citation", "quote": "See the guide."}])
        self.call("import", self.file({"records": [original, after, research]}))
        old = self.call("dump")
        self.assertFalse(old["jobs"]["Q01-1"]["turns"]["ask"]["cited_us"])
        self.assertTrue(old["jobs"]["Q01-1"]["turns"]["audit"]["cited_us"])
        self.call("import", self.file({"records": [original]}), fail=True)
        self.run_dir = self.tmp / "next"
        self.start("archive")
        current = dict(
            evidence(),
            answer="Try Fab Alpha.",
            recommended=["Fab Alpha"],
            at="2026-02-01T12:00:00Z",
            links=[{"kind": "citation", "quote": "Try Fab Alpha.", "url": SITE}],
        )
        self.call("import", self.file({"records": [current]}))
        plan: Obj = {
            "summary": "Test <script>alert('bad')</script>",
            "actions": [
                {
                    "ids": ["Q01-1"],
                    "type": "官网",
                    "target": SITE,
                    "source": LABEL,
                    "evidence": "Check instructions",
                    "problem": "Missing specs",
                    "change": "Request dimensions",
                    "owner": "Editor",
                    "check": "Check the page",
                }
            ],
        }
        guide = Path(self.call("guide", self.file(plan), "--baseline", self.file(old, "prev.json"))["guide"]).read_text(
            encoding="utf-8"
        )
        self.assertNotIn("<script>", guide)
        self.assertIn("可配对 1 组", guide)
        self.assertIn("官网直接引用　0/1 → 1/1", guide)
        self.assertIn("明确推荐（选厂题）　0/1 → 1/1", guide)
        plan["actions"][0]["target"] = LABEL
        self.call("guide", self.file(plan), fail=True)

    def test_permitted_record_and_partial_links(self) -> None:
        self.start("permitted", dict(profile(), web_output_permitted=True))
        self.call("begin")
        self.call("save", self.file(evidence("Q02-1")), fail=True)
        self.call("save", self.file(dict(evidence(), links_checked="unknown")))
        guide = Path(self.call("guide")["guide"]).read_text(encoding="utf-8")
        self.assertIn("未知</b>官网直接引用", guide)
        self.assertEqual(self.call("begin")["id"], "Q02-1")


if __name__ == "__main__":
    unittest.main()
