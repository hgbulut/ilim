from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Short = Annotated[str, StringConstraints(max_length=350)]
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=350)]
Notes = Annotated[str, StringConstraints(max_length=8000)]
Text = Annotated[str, StringConstraints(max_length=100_000)]
Positive = Annotated[int, Field(gt=0)]
State = Literal["draft", "review", "verified", "disputed"]

LANGUAGES = {"": "Belirtilmedi", "ar": "Arapça", "tr": "Türkçe", "en": "İngilizce", "ota": "Osmanlı Türkçesi", "fa": "Farsça", "und": "Diğer / belirsiz"}
NAME_FORMS = {"variant": "Alternatif yazım", "original": "Özgün yazım", "kunya": "Künye", "nisba": "Nisbe", "transliteration": "Çeviriyazı", "translation": "Çeviri başlık", "legacy": "Katalogdaki biçim"}
STATES = {"draft": "Taslak", "review": "İncelemede", "verified": "Kaynakla kontrol edildi", "disputed": "İhtilaflı"}
DISCIPLINES = ["Tasnif bekliyor", "Kur’an ilimleri", "Tefsir", "Hadis", "Fıkıh", "Fıkıh usulü", "Akâid ve kelâm",
               "Siyer", "Tarih ve tabakat", "Dil ve edebiyat", "Tasavvuf", "Mantık ve felsefe", "Diğer"]


def specs(*fields):
    return [{"key": key, "label": label, **options} for key, label, options in fields]


KINDS = {
    "person": {"label": "Âlim / kişi", "plural": "Âlimler ve kişiler", "fields": specs(
        ("birth", "Doğum ve takvim", {}), ("death", "Vefat ve takvim", {}), ("place", "Faaliyet yeri", {}),
        ("identity_note", "Kimlik ayrımı", {}))},
    "work": {"label": "Eser", "plural": "Eserler", "fields": specs(
        ("genre", "Eser türü", {}), ("period", "Telif dönemi ve takvim", {}), ("place", "Telif çevresi", {}))},
    "edition": {"label": "Neşir", "plural": "Neşirler", "parent": ["work"], "parent_required": True, "parent_label": "Eser",
        "fields": specs(("publisher", "Yayınevi", {}), ("place", "Yayın yeri", {}), ("year", "Baskı tarihi ve takvim", {}),
            ("printing", "Baskı / neşir bilgisi", {}), ("volume_count", "Cilt sayısı", {"type": "number", "min": 1, "max": 500}),
            ("url", "Katalog veya dijital kopya adresi", {"type": "url"}), ("rights", "Kullanım şartları", {}))},
    "witness": {"label": "Yazma nüsha", "plural": "Yazma nüshalar", "parent": ["work"], "parent_required": True, "parent_label": "Eser",
        "fields": specs(("institution", "Kurum", {"required": True}), ("collection", "Koleksiyon", {}),
            ("shelfmark", "Raf numarası", {"required": True}), ("folios", "Varak aralığı", {}),
            ("copy_date", "İstinsah tarihi ve takvim", {}), ("url", "Katalog veya görüntü adresi", {"type": "url"}),
            ("rights", "Kullanım şartları", {}))},
    "source": {"label": "Başvuru kaynağı", "plural": "Başvuru kaynakları", "fields": specs(
        ("source_type", "Kaynak türü", {"type": "select", "options": ["Akademik makale", "Akademik kitap", "Tez", "Katalog", "Kurum kaynağı", "Dijital veri seti", "Diğer"], "required": True}),
        ("institution", "Kurum / yayın", {}), ("citation", "Tam künye", {}), ("version", "Sürüm / yayın tarihi", {}),
        ("url", "Kayıt adresi", {"type": "url"}), ("access", "Erişim durumu", {"type": "select", "options": ["Katalog", "Özet", "Açık tam metin", "Abonelik", "Yerel kopya", "Belirsiz"]}),
        ("rights", "Kullanım şartları", {}))},
    "topic": {"label": "Konu", "plural": "Konu ağacı", "parent": ["topic"], "parent_label": "Üst konu", "fields": specs(
        ("discipline", "İlim dalı", {}), ("scope", "Kapsam", {}))},
    "term": {"label": "Terim", "plural": "Terimler", "fields": specs(("root", "Kök", {}),
        ("discipline", "Bağlam / ilim dalı", {}), ("sense", "Bu kayıttaki anlam kapsamı", {}))},
    "passage": {"label": "Pasaj", "plural": "Pasajlar", "has_body": True, "fields": specs(
        ("passage_type", "Pasaj türü", {"type": "select", "options": ["Telif metni", "Nakil", "Şerh", "Tercüme", "Diğer"]}),
        ("discipline", "İlim dalı", {"type": "select", "options": DISCIPLINES}),
        ("topic", "Konu / alt başlık", {}), ("book", "Atıftaki eser", {}), ("author", "Atıftaki müellif", {}),
        ("printing", "Baskı / neşir", {}), ("volume", "Cilt", {}), ("page", "Basılı sayfa", {}),
        ("library_page", "Kütüphane sıra numarası", {}), ("pdf_page", "PDF dosya sayfası", {}),
        ("locator", "Bölüm / numara", {}), ("book_url", "Katalog bağlantısı", {"type": "url"}),
        ("page_url", "Matbu sayfa bağlantısı", {"type": "url"}))},
    "statement": {"label": "Söz / beyan", "plural": "Sözler ve beyanlar", "has_body": True, "fields": specs(
        ("statement_type", "Beyan türü", {"type": "select", "options": ["Doğrudan beyan", "Aktarılan söz", "İtiraz", "Yorum", "Hadis derecelendirmesi", "Belirsiz"]}))},
    "quran": {"label": "Âyet kaydı", "plural": "Kur’an kayıtları", "has_body": True, "fields": specs(
        ("surah", "Sûre numarası", {"type": "number", "min": 1, "max": 114, "required": True}),
        ("ayah", "Âyet numarası", {"type": "number", "min": 1, "max": 300, "required": True}),
        ("numbering", "Âyet sayım sistemi", {"required": True}), ("reading", "Kıraat", {}), ("transmission", "Rivayet", {}),
        ("text_version", "Mushaf / metin sürümü", {}))},
    "hadith": {"label": "Hadis kaydı", "plural": "Hadis kayıtları", "parent": ["work"], "parent_required": True,
        "parent_label": "Hadis kaynağı olan eser", "has_body": True, "fields": specs(
            ("book", "Kitap / bölüm", {}), ("chapter", "Bâb", {}), ("number", "Hadis numarası veya cilt/sayfa", {"required": True}),
            ("numbering", "Numaralandırma / neşir sistemi", {"required": True}), ("text_version", "Metin sürümü", {}))},
    "chain": {"label": "Silsile / isnat", "plural": "Silsileler ve isnatlar", "parent": ["hadith", "statement", "work", "passage"],
        "parent_required": True, "parent_label": "İlgili kayıt", "fields": specs(
            ("chain_type", "Silsile türü", {"type": "select", "options": ["Hadis isnadı", "İcâzet", "Tedris", "Tasavvuf", "Diğer"], "required": True}),
            ("direction", "Sıra ve yön açıklaması", {"required": True}))},
}


def relation(label, subjects, objects):
    return {"label": label, "subjects": subjects.split(), "objects": objects.split()}


RELATIONS = {
    "authorship": relation("Müellifi", "work", "person"),
    "attribution": relation("Nispet edildiği kişi", "work statement", "person"),
    "editor": relation("Muhakkiki / neşredeni", "edition", "person"),
    "translator": relation("Mütercimi", "edition passage", "person"),
    "commentary": relation("Şerh ettiği eser", "work", "work"),
    "translation": relation("Tercüme ettiği metin", "work passage", "work passage quran hadith"),
    "speaker": relation("Beyanın sahibi", "statement", "person"),
    "narrator": relation("Aktaran kişi", "statement hadith", "person"),
    "teacher": relation("Hocası", "person", "person"),
    "mentions": relation("Bahsettiği kişi", "work passage statement source hadith", "person"),
    "topic": relation("İlgili konu", "person work edition witness source topic term passage statement quran hadith chain", "topic"),
    "term_use": relation("Kullandığı terim", "work passage statement quran hadith", "term"),
    "related_term": relation("İlgili terim", "term", "term"),
    "passage": relation("İlgili pasaj", "work person term topic hadith quran statement source", "passage"),
    "cross_reference": relation("Metinler arası bağlantı", "work passage statement quran hadith", "work passage statement quran hadith"),
    "grading": relation("Derecelendirdiği hadis", "statement", "hadith"),
    "about": relation("İncelediği kayıt", "source", "person work edition witness topic term passage statement quran hadith chain"),
}


SOURCE_KINDS = {"source", "edition", "witness"}


def validate_url(value):
    if not value:
        return ""
    try:
        parts = urlsplit(value)
        if parts.scheme not in {"https", "http"} or not parts.hostname or parts.username or parts.password or any(c.isspace() for c in value):
            raise ValueError
    except ValueError as exc:
        raise ValueError("Geçerli bir http veya https adresi girin.") from exc
    return value


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NameInput(Input):
    value: RequiredText
    language: Short = ""
    form: Short = "variant"
    scheme: Short = ""


class RecordInput(Input):
    kind: Short
    title: RequiredText
    language: Short = ""
    identifier: Short = ""
    parent_id: Positive | None = None
    description: Notes = ""
    body: Text = ""
    details: dict[str, Short | int] = Field(default_factory=dict, max_length=24)
    names: list[NameInput] = Field(default_factory=list, max_length=40)
    revision: Positive | None = None


class ReviewInput(Input):
    state: State
    reviewer: Short = ""
    note: Notes = ""
    revision: Positive


class CitationInput(Input):
    source_id: Positive
    owner_revision: Positive
    source_revision: Positive
    volume: Short = ""
    page: Short = ""
    folio: Short = ""
    locator: Short = ""
    digital_page: Short = ""
    url: Annotated[str, StringConstraints(max_length=1600)] = ""
    quotation: Notes = ""
    reviewer: Short = ""
    note: Notes = ""

    @field_validator("url")
    @classmethod
    def check_url(cls, value):
        return validate_url(value.strip())


class RelationInput(Input):
    predicate: Short
    object_id: Positive
    evidence_id: Positive | None = None
    state: State = "draft"
    reviewer: Short = ""
    note: Notes = ""
    revision: Positive | None = None


class ChainStepInput(Input):
    person_id: Positive
    evidence_id: Positive
    wording: Short = ""
    note: Notes = ""


class ChainInput(Input):
    revision: Positive
    steps: list[ChainStepInput] = Field(max_length=200)
