"""Regression and integrity checks for bundled question banks and study notes."""

import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
SRC_DATA = ROOT / "src" / "data"
PUBLIC_DATA = ROOT / "public" / "data"


class DataIntegrityTests(unittest.TestCase):
    def test_questions_json_synced_between_src_and_public(self) -> None:
        src_text = (SRC_DATA / "questions.json").read_text(encoding="utf-8")
        pub_text = (PUBLIC_DATA / "questions.json").read_text(encoding="utf-8")
        self.assertEqual(src_text, pub_text, "src/data/questions.json and public/data/questions.json diverged")

    def test_knowledge_notes_json_synced_between_src_and_public(self) -> None:
        src_text = (SRC_DATA / "knowledge_notes.json").read_text(encoding="utf-8")
        pub_text = (PUBLIC_DATA / "knowledge_notes.json").read_text(encoding="utf-8")
        self.assertEqual(
            src_text,
            pub_text,
            "src/data/knowledge_notes.json and public/data/knowledge_notes.json diverged",
        )

    def test_question_bank_counts_and_schema(self) -> None:
        data = json.loads((SRC_DATA / "questions.json").read_text(encoding="utf-8"))
        questions = data["questions"]
        chapters = data["chapters"]
        banks = {b["id"]: b for b in data["banks"]}

        self.assertEqual(len(chapters), 8)
        section_ids = [sec["id"] for ch in chapters for sec in ch["sections"]]
        self.assertEqual(len(section_ids), 22)
        section_id_set = set(section_ids)

        self.assertEqual(len(questions), 1813)
        self.assertEqual(banks["1jikao"]["totalCount"], 609)
        self.assertEqual(banks["103"]["totalCount"], 362)
        self.assertEqual(banks["1000"]["totalCount"], 842)

        type_counts = {"judge": 0, "single": 0, "multiple": 0}
        seen_ids: set[str] = set()

        for q in questions:
            qid = q["id"]
            self.assertNotIn(qid, seen_ids, f"Duplicate question id: {qid}")
            seen_ids.add(qid)

            self.assertIn(q["sectionId"], section_id_set, f"Invalid sectionId on {qid}")
            self.assertTrue(q["stem"].strip(), f"Empty stem on {qid}")

            qtype = q["type"]
            self.assertIn(qtype, type_counts)
            type_counts[qtype] += 1

            opt_keys = {opt["key"] for opt in q["options"]}
            self.assertGreaterEqual(len(opt_keys), 2, f"Too few options on {qid}")
            ans = q["answer"]
            self.assertGreaterEqual(len(ans), 1, f"Empty answer on {qid}")
            self.assertTrue(set(ans).issubset(opt_keys), f"Answer keys {ans} not in options {opt_keys} on {qid}")
            if qtype in ("judge", "single"):
                self.assertEqual(len(ans), 1, f"{qtype} question {qid} must have exactly 1 answer key")

        self.assertEqual(type_counts, {"judge": 57, "single": 1440, "multiple": 316})

    def test_knowledge_notes_cover_all_22_sections(self) -> None:
        q_data = json.loads((SRC_DATA / "questions.json").read_text(encoding="utf-8"))
        n_data = json.loads((SRC_DATA / "knowledge_notes.json").read_text(encoding="utf-8"))

        section_ids = {sec["id"] for ch in q_data["chapters"] for sec in ch["sections"]}
        notes_sections = n_data["sections"]
        self.assertEqual(set(notes_sections.keys()), section_ids)

        for sec_id, sec_note in notes_sections.items():
            self.assertTrue(sec_note.get("title"), f"Missing title in {sec_id}")
            points = sec_note.get("points")
            self.assertTrue(points, f"Missing points in {sec_id}")
            seen_point_ids: set[str] = set()
            for pt in points:
                pid = pt["id"]
                self.assertNotIn(pid, seen_point_ids, f"Duplicate point id {pid}")
                seen_point_ids.add(pid)
                content = pt.get("content", "")
                self.assertEqual(
                    content.count("{{"),
                    content.count("}}"),
                    f"Unbalanced cloze braces in {pid}",
                )

    def test_questions_have_explanations_and_valid_note_point_ids(self) -> None:
        q_data = json.loads((SRC_DATA / "questions.json").read_text(encoding="utf-8"))
        n_data = json.loads((SRC_DATA / "knowledge_notes.json").read_text(encoding="utf-8"))
        valid_ids_by_sec = {
            sec_id: {pt["id"] for pt in sec_note["points"]}
            for sec_id, sec_note in n_data["sections"].items()
        }

        for q in q_data["questions"]:
            qid = q["id"]
            sid = q["sectionId"]
            expl = (q.get("explanation") or "").strip()
            self.assertGreaterEqual(len(expl), 20, f"Missing/too-short explanation on {qid}")
            npids = q.get("notePointIds") or []
            self.assertTrue(1 <= len(npids) <= 2, f"Invalid notePointIds count on {qid}: {npids}")
            for pid in npids:
                self.assertIn(pid, valid_ids_by_sec[sid], f"Invalid notePointId {pid} on {qid} ({sid})")


if __name__ == "__main__":
    unittest.main()
