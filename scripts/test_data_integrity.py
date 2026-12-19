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

        self.assertEqual(len(questions), 1826)
        self.assertEqual(banks["1jikao"]["totalCount"], 609)
        self.assertEqual(banks["103"]["totalCount"], 362)
        self.assertEqual(banks["1000"]["totalCount"], 855)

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

        self.assertEqual(type_counts, {"judge": 57, "single": 1453, "multiple": 316})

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

    def test_curated_bank_integrity_and_telemetry_catalog(self) -> None:
        data = json.loads((SRC_DATA / "questions.json").read_text(encoding="utf-8"))
        canon_by_id = {q["id"]: q for q in data["questions"]}
        section_ids = {sec["id"] for ch in data["chapters"] for sec in ch["sections"]}

        notes_data = json.loads((SRC_DATA / "knowledge_notes.json").read_text(encoding="utf-8"))
        valid_ids_by_sec = {
            sec_id: {pt["id"] for pt in sec_note["points"]}
            for sec_id, sec_note in notes_data["sections"].items()
        }

        curated = json.loads((SRC_DATA / "curated_bank.json").read_text(encoding="utf-8"))
        selected_ids = curated["selectedIds"]
        synthesized = curated["synthesizedQuestions"]

        self.assertEqual(len(selected_ids), len(set(selected_ids)), "Duplicate IDs in curated selectedIds")
        for qid in selected_ids:
            self.assertIn(qid, canon_by_id, f"Curated selectedId {qid} missing from questions.json")

        syn_ids: set[str] = set()
        for q in synthesized:
            qid = q["id"]
            self.assertNotIn(qid, syn_ids, f"Duplicate synthesized ID {qid}")
            self.assertNotIn(qid, canon_by_id, f"Synthesized ID {qid} collides with canonical questions.json")
            syn_ids.add(qid)
            self.assertEqual(q.get("bankId"), "curated")
            sid = q.get("sectionId")
            self.assertIn(sid, section_ids, f"Invalid sectionId {sid} on {qid}")
            for pid in q.get("notePointIds", []):
                self.assertIn(pid, valid_ids_by_sec[sid], f"Invalid notePointId {pid} on {qid}")
            opt_keys = [o["key"] for o in q.get("options", [])]
            self.assertGreaterEqual(len(opt_keys), 2)
            ans = q.get("answer", [])
            self.assertTrue(ans and set(ans).issubset(set(opt_keys)), f"Invalid answer on {qid}")
            self.assertGreaterEqual(len(str(q.get("explanation", "")).strip()), 20)

        combined = [canon_by_id[qid] for qid in selected_ids] + synthesized
        singles = sum(1 for q in combined if q["type"] == "single")
        multiples = sum(1 for q in combined if q["type"] == "multiple")
        self.assertGreaterEqual(singles, 50, "Curated bank must have >= 50 single questions for mock exam")
        self.assertGreaterEqual(multiples, 10, "Curated bank must have >= 10 multiple questions for mock exam")

        catalog = json.loads((PUBLIC_DATA / "curated_telemetry_catalog.json").read_text(encoding="utf-8"))
        cat_by_id = {entry["id"]: entry for entry in catalog.get("questions", [])}
        self.assertEqual(set(cat_by_id.keys()), syn_ids, "curated_telemetry_catalog.json out of sync")
        self.assertGreaterEqual(len(synthesized), 50, "Curated bank should keep >= 50 synthesized coverage items")
        for q in synthesized:
            entry = cat_by_id[q["id"]]
            self.assertEqual(entry["type"], q["type"])
            self.assertEqual(entry["answer"], q["answer"])
            self.assertEqual(entry["optionKeys"], [o["key"] for o in q["options"]])

        # Guard against leaking internal rubric labels or restricted wording into public curated files
        curated_raw = (SRC_DATA / "curated_bank.json").read_text(encoding="utf-8")
        cat_raw = (PUBLIC_DATA / "curated_telemetry_catalog.json").read_text(encoding="utf-8")
        forbidden = ("全面版", "押题版", "速成版", "私密", "隐藏", "冲刺资料", "精讲考点")
        for marker in forbidden:
            self.assertNotIn(marker, curated_raw, f"Forbidden marker {marker!r} in curated_bank.json")
            self.assertNotIn(marker, cat_raw, f"Forbidden marker {marker!r} in curated_telemetry_catalog.json")


if __name__ == "__main__":
    unittest.main()
