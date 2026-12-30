import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import ValidationError

from uygulama.archive import Archive, ArchiveError
from uygulama.model import (
    KINDS,
    ChainInput,
    ChainStepInput,
    CitationInput,
    NameInput,
    RecordInput,
    RelationInput,
    ReviewInput,
)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.archive = Archive(self.directory / "archive.sqlite")
        self.archive.initialize()

    def create(self, kind, title, **fields):
        return self.archive.save_record(RecordInput(kind=kind, title=title, **fields))

    def revise(self, record, **changes):
        fields = {
            key: record[key]
            for key in ("kind", "title", "language", "identifier", "description",
                        "body", "details", "parent_id", "names", "revision")
        }
        fields.update(changes)
        return self.archive.save_record(RecordInput(**fields), record["id"])

    def review(self, record, state="verified", **changes):
        fields = {
            "revision": record["revision"],
            "state": state,
            "reviewer": "Deneme inceleyeni",
            "note": "Deneme kaynağındaki konumla karşılaştırıldı.",
        }
        fields.update(changes)
        return self.archive.review_record(record["id"], ReviewInput(**fields))

    def source(self, title="Deneme kataloğu", verified=True):
        source = self.create("source", title, details={
            "source_type": "Katalog",
            "citation": "Deneme kataloğu, örnek baskı.",
        })
        return self.review(source) if verified else source

    def cite(self, owner, source, locator="Madde 1", **changes):
        fields = {
            "source_id": source["id"],
            "owner_revision": owner["content_revision"],
            "source_revision": source["content_revision"],
            "locator": locator,
            "reviewer": "Deneme inceleyeni",
            "note": "Gösterilen konum kontrol edildi.",
        }
        fields.update(changes)
        return self.archive.add_citation(owner["id"], CitationInput(**fields))

    def test_new_archive_is_empty_and_reopening_preserves_records(self):
        self.assertEqual(self.archive.overview(), {
            "counts": dict.fromkeys(KINDS, 0),
            "recent": [],
            "relation_count": 0,
            "citation_count": 0,
        })
        self.assertEqual(self.archive.list_records([], "", 10, 0), {"items": [], "has_more": False})
        self.assertEqual(self.archive.export()["history"], [])

        topic = self.create("topic", "Deneme konusu")
        reopened = Archive(self.archive.path)
        reopened.initialize()
        self.assertEqual(reopened.overview()["counts"]["topic"], 1)
        self.assertEqual(reopened.detail(topic["id"])["record"], topic)

    def test_topic_tree_rejects_self_parent_and_ancestor_cycle(self):
        root = self.create("topic", "Ana konu")
        child = self.create("topic", "Alt konu", parent_id=root["id"])
        leaf = self.create("topic", "İkinci alt konu", parent_id=child["id"])

        for parent in (root, leaf):
            with self.subTest(parent=parent["title"]), self.assertRaises(ArchiveError) as rejected:
                self.revise(root, parent_id=parent["id"])
            self.assertEqual(rejected.exception.status, 422)

        self.assertEqual(self.archive.detail(root["id"])["record"], root)
        self.assertEqual(self.archive.detail(root["id"])["children"][0]["id"], child["id"])
        self.assertEqual(self.archive.detail(leaf["id"])["parent"]["id"], child["id"])

    def test_turkish_and_arabic_search_preserve_original_text(self):
        arabic_title = "التَّــوْحِيدُ"
        arabic_body = "العَــدْلُ"
        passage = self.create(
            "passage", arabic_title, language="ar", body=arabic_body,
            names=[NameInput(value="İlmî Işık", language="tr")],
        )
        self.create("passage", "İlgisiz kayıt", language="tr", body="Başka metin")

        for query in ("ilmi ışık", "İLMÎ IŞIK", "التوحيد", "العدل"):
            with self.subTest(query=query):
                result = self.archive.list_records(["passage"], query, 10, 0)
                self.assertEqual([row["id"] for row in result["items"]], [passage["id"]])
                self.assertEqual(result["items"][0]["title"], arabic_title)

        actual = self.archive.detail(passage["id"])["record"]
        self.assertEqual(actual["body"], arabic_body)
        self.assertEqual(actual["names"][0]["value"], "İlmî Işık")

    def test_edition_and_hadith_require_a_work_parent(self):
        work = self.create("work", "Deneme hadis derlemesi")
        person = self.create("person", "Deneme kişi kaydı")
        hadith_details = {"number": "1", "numbering": "Deneme baskı numarası"}

        for kind, details in (("edition", {}), ("hadith", hadith_details)):
            for parent_id in (None, person["id"]):
                with self.subTest(kind=kind, parent_id=parent_id), self.assertRaises(ArchiveError) as rejected:
                    self.create(kind, "Geçersiz üst kayıt", parent_id=parent_id, details=details)
                self.assertEqual(rejected.exception.status, 422)

        edition = self.create("edition", "Deneme neşri", parent_id=work["id"])
        hadith = self.create("hadith", "Deneme hadis kaydı", parent_id=work["id"], details=hadith_details)
        self.assertEqual(self.archive.detail(edition["id"])["parent"]["id"], work["id"])
        self.assertEqual(hadith["details"], hadith_details)

    def test_hadith_and_ayah_require_numbering_fields_and_unique_explicit_ids(self):
        work = self.create("work", "Deneme hadis eseri")
        examples = (
            ("quran", {"surah": 1, "ayah": 1, "numbering": "Kûfe"}, {}),
            ("hadith", {"number": "2a", "numbering": "Deneme baskı"}, {"parent_id": work["id"]}),
        )
        for kind, details, fields in examples:
            for missing in details:
                incomplete = {key: value for key, value in details.items() if key != missing}
                with self.subTest(kind=kind, missing=missing), self.assertRaises(ArchiveError) as rejected:
                    self.create(kind, "Eksik kimlik", details=incomplete, **fields)
                self.assertEqual(rejected.exception.status, 422)

            first = self.create(kind, "Deneme kaydı", identifier="ornek:1", details=details, **fields)
            self.assertEqual(first["details"], details)
            with self.subTest(kind=kind, duplicate=True), self.assertRaises(ArchiveError) as rejected:
                self.create(kind, "Mükerrer kimlik", identifier="ornek:1", details=details, **fields)
            self.assertEqual(rejected.exception.status, 409)
            with self.subTest(kind=kind, structure=True), self.assertRaises(ArchiveError) as rejected:
                self.create(kind, "Farklı etiket, aynı metin", details=details, **fields)
            self.assertEqual(rejected.exception.status, 409)
            other_version = self.create(kind, "Başka neşir", details={**details, "text_version": "Başka baskı"}, **fields)
            self.assertNotEqual(first["id"], other_version["id"])

        with self.assertRaises(ArchiveError) as rejected:
            self.create("quran", "Geçersiz sûre", details={"surah": 115, "ayah": 1, "numbering": "Kûfe"})
        self.assertEqual(rejected.exception.status, 422)

    def test_verification_requires_a_checked_source_locator_and_reviewer(self):
        work = self.create("work", "Deneme eseri")
        draft_source = self.source(verified=False)

        with self.assertRaisesRegex(ArchiveError, "dayanak"):
            self.review(work)
        with self.assertRaisesRegex(ArchiveError, "kaynak kaydının"):
            self.cite(work, draft_source)

        source = self.review(draft_source)
        with self.assertRaisesRegex(ArchiveError, "konum"):
            self.cite(work, source, locator="")
        unchecked = self.cite(work, source, reviewer="")
        self.assertFalse(unchecked["is_checked"])
        with self.assertRaisesRegex(ArchiveError, "dayanak"):
            self.review(work)

        checked = self.cite(work, source)
        self.assertTrue(checked["is_checked"])
        with self.assertRaisesRegex(ArchiveError, "İnceleyen"):
            self.review(work, reviewer="   ")
        self.assertEqual(self.review(work)["effective_state"], "verified")

    def test_authorship_and_objection_keep_their_own_evidence(self):
        work = self.create("work", "Deneme metni")
        author = self.create("person", "Örnek müellif")
        alternative = self.create("person", "Alternatif nispet")
        source = self.source()
        positive = self.cite(work, source, locator="Madde 1")
        objection = self.cite(work, source, locator="Madde 2")

        with self.assertRaisesRegex(ArchiveError, "dayanak"):
            self.archive.save_relation(work["id"], RelationInput(
                predicate="authorship", object_id=author["id"], state="verified",
                reviewer="Deneme inceleyeni", note="Künye karşılaştırıldı.",
            ))
        verified = self.archive.save_relation(work["id"], RelationInput(
            predicate="authorship", object_id=author["id"], state="verified",
            evidence_id=positive["id"], reviewer="Deneme inceleyeni", note="Künye karşılaştırıldı.",
        ))
        disputed = self.archive.save_relation(work["id"], RelationInput(
            predicate="attribution", object_id=alternative["id"], state="disputed",
            evidence_id=objection["id"], reviewer="Deneme inceleyeni", note="İkinci künye farklı.",
        ))

        relations = {relation["id"]: relation for relation in self.archive.detail(work["id"])["relations"]}
        self.assertEqual(relations[verified["id"]]["effective_state"], "verified")
        self.assertEqual(relations[verified["id"]]["evidence_id"], positive["id"])
        self.assertEqual(relations[disputed["id"]]["effective_state"], "disputed")
        self.assertEqual(relations[disputed["id"]]["evidence_id"], objection["id"])

    def test_source_edit_makes_old_citations_and_verification_stale(self):
        work = self.create("work", "Deneme eseri")
        author = self.create("person", "Deneme müellifi")
        source = self.source()
        citation = self.cite(work, source)
        self.review(work)
        self.archive.save_relation(work["id"], RelationInput(
            predicate="authorship", object_id=author["id"], evidence_id=citation["id"],
            reviewer="Deneme inceleyeni", note="İlk künye kontrol edildi.", state="verified",
        ))

        updated_source = self.revise(source, details={
            **source["details"],
            "citation": "Deneme kataloğu, düzeltilmiş baskı.",
        })
        detail = self.archive.detail(work["id"])
        self.assertEqual(detail["record"]["state"], "verified")
        self.assertEqual(detail["record"]["effective_state"], "review")
        self.assertEqual(detail["relations"][0]["effective_state"], "review")
        self.assertFalse(detail["citations"][0]["is_current"])
        self.assertFalse(detail["citations"][0]["is_checked"])
        self.assertEqual(updated_source["state"], "draft")
        with self.assertRaises(ArchiveError) as rejected:
            self.cite(work, source, locator="Madde 3")
        self.assertEqual(rejected.exception.status, 409)

    def test_chain_preserves_order_and_requires_checked_evidence_at_each_step(self):
        work = self.create("work", "Deneme isnat kaynağı")
        chain = self.create("chain", "Deneme isnadı", parent_id=work["id"], details={
            "chain_type": "Hadis isnadı",
            "direction": "Kaynakta görüldüğü sıra.",
        })
        first = self.create("person", "Z harfiyle başlayan ilk kişi")
        second = self.create("person", "A harfiyle başlayan ikinci kişi")
        source = self.source()
        first_evidence = self.cite(chain, source, locator="Satır 1")
        second_unchecked = self.cite(chain, source, locator="Satır 2", reviewer="")
        foreign_evidence = self.cite(work, source)

        with self.assertRaises(ValidationError):
            ChainInput.model_validate({"revision": chain["revision"], "steps": [{"person_id": first["id"]}]})
        with self.assertRaisesRegex(ArchiveError, "bu kayda ait"):
            self.archive.save_chain(chain["id"], ChainInput(
                revision=chain["revision"],
                steps=[ChainStepInput(person_id=first["id"], evidence_id=foreign_evidence["id"])],
            ))
        self.assertEqual(self.archive.detail(chain["id"])["steps"], [])

        first_step = ChainStepInput(person_id=first["id"], evidence_id=first_evidence["id"])
        only_first = self.archive.save_chain(chain["id"], ChainInput(revision=chain["revision"], steps=[first_step]))
        with self.assertRaisesRegex(ArchiveError, "en az iki halka"):
            self.review(self.archive.detail(chain["id"])["record"])

        unchecked_step = ChainStepInput(person_id=second["id"], evidence_id=second_unchecked["id"])
        incomplete = self.archive.save_chain(chain["id"], ChainInput(
            revision=only_first["revision"], steps=[first_step, unchecked_step],
        ))
        self.assertEqual([bool(step["is_checked"]) for step in incomplete["steps"]], [True, False])
        with self.assertRaisesRegex(ArchiveError, "her halka"):
            self.review(self.archive.detail(chain["id"])["record"])

        second_evidence = self.cite(chain, source, locator="Satır 2")
        final = self.archive.save_chain(chain["id"], ChainInput(revision=incomplete["revision"], steps=[
            first_step, ChainStepInput(person_id=second["id"], evidence_id=second_evidence["id"]),
        ]))
        self.assertEqual(
            [(step["position"], step["person_id"], step["evidence_id"]) for step in final["steps"]],
            [(1, first["id"], first_evidence["id"]), (2, second["id"], second_evidence["id"])],
        )
        self.assertEqual(self.review(self.archive.detail(chain["id"])["record"])["effective_state"], "verified")

    def test_stale_write_preserves_newer_record_and_history(self):
        original = self.create("topic", "İlk başlık")
        second_editor = self.archive.detail(original["id"])["record"]
        updated = self.revise(original, title="Kaydedilen başlık")

        with self.assertRaises(ArchiveError) as conflict:
            self.revise(second_editor, title="Eski sürümle gelen başlık")
        self.assertEqual(conflict.exception.status, 409)
        detail = self.archive.detail(original["id"])
        self.assertEqual(detail["record"], updated)
        self.assertEqual(detail["record"]["revision"], original["revision"] + 1)
        self.assertEqual([event["action"] for event in detail["history"]], ["record_edit", "record_create"])

    def test_json_export_and_sqlite_backup_preserve_unicode_and_search(self):
        body = "النَّصُّ الأَصْلِيُّ"
        passage = self.create("passage", "Özgün metin", language="ar", body=body, details={
            "passage_type": "Telif metni",
        })
        citation = self.cite(passage, self.source(), locator="Varak 1b")
        snapshot = json.loads(json.dumps(self.archive.export(), ensure_ascii=False))
        self.assertEqual((snapshot["format"], snapshot["version"]), ("ilim-archive", 1))
        self.assertEqual(snapshot["records"][0]["body"], body)
        self.assertEqual(snapshot["records"][0]["details"], {"passage_type": "Telif metni"})
        self.assertEqual(snapshot["citations"][0]["id"], citation["id"])
        self.assertEqual(snapshot["history"][0]["snapshot"]["body"], body)

        destination = self.directory / "copies" / "archive.sqlite"
        self.archive.backup(destination)
        restored = Archive(destination)
        restored.initialize()
        self.assertEqual(restored.detail(passage["id"]), self.archive.detail(passage["id"]))
        self.assertEqual(restored.list_records([], "النص", 10, 0)["items"][0]["id"], passage["id"])
        with self.assertRaises(ArchiveError) as rejected:
            self.archive.backup(destination)
        self.assertEqual(rejected.exception.status, 409)
        self.assertEqual(restored.detail(passage["id"])["record"]["body"], body)


if __name__ == "__main__":
    unittest.main()
