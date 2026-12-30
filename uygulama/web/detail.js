import { renderGraph } from "./graph.js";

const tabs = [
  ["overview", "Genel bakış"],
  ["citations", "Dayanaklar"],
  ["relations", "İlişkiler"],
  ["chain", "Halkalar"],
  ["history", "Geçmiş"],
];

const historyLabels = {
  library_import: "İslam Arşivi · Özgün not ve atıf",
  record_create: "Kayıt oluşturuldu",
  record_edit: "Kayıt düzenlendi",
  record_review: "İnceleme kaydedildi",
  citation_create: "Dayanak eklendi",
  relation_create: "İlişki eklendi",
  relation_edit: "İlişki düzenlendi",
  chain_edit: "Halkalar güncellendi",
};

const dateFormat = new Intl.DateTimeFormat("tr-TR", { dateStyle: "medium", timeStyle: "short" });
const historyViews = new WeakMap();

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function action(text, className, handler) {
  const node = element("button", className, text);
  node.type = "button";
  node.addEventListener("click", handler);
  return node;
}

function textBlock(tag, className, text, language) {
  const node = element(tag, className, text);
  node.dir = ["ar", "fa", "ota"].includes(language) ? "rtl" : "auto";
  if (language) node.lang = language;
  return node;
}

function time(value) {
  if (!value) return null;
  const date = new Date(value);
  const node = element("time", "", Number.isNaN(date.getTime()) ? value : dateFormat.format(date));
  node.dateTime = value;
  return node;
}

function recordLink(id, title, ctx) {
  if (id == null) return null;
  const control = action(undefined, "record-link", () => ctx.go(id));
  control.append(textBlock("bdi", "", title || `Kayıt #${id}`));
  return control;
}

function externalLink(value, label = value) {
  if (!value) return null;
  try {
    const url = new URL(value);
    if (!["https:", "http:"].includes(url.protocol) || url.username || url.password) return value;
    const link = textBlock("a", "record-link", label);
    link.href = url.href;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    return link;
  } catch {
    return value;
  }
}

function badge(label, state) {
  const node = element("span", "badge", label);
  if (state) node.dataset.state = state;
  return node;
}

function stateBadge(state, meta) {
  return badge(meta.states[state] || state, state);
}

function section(title, control) {
  const panel = element("section", "panel record-section");
  const heading = element("div", "section-heading");
  heading.append(element("h2", "", title));
  if (control) heading.append(control);
  panel.append(heading);
  return panel;
}

function dataList(rows) {
  const list = element("dl", "data-list");
  for (const [label, value] of rows) {
    if (value == null || value === "") continue;
    const data = element("dd");
    if (typeof value === "object") data.append(value);
    else data.append(textBlock("bdi", "", value));
    list.append(element("dt", "", label), data);
  }
  return list;
}

function appendFacts(parent, rows) {
  const list = dataList(rows);
  if (list.childElementCount) parent.append(list);
}

function empty(text) {
  return element("p", "empty-state", text);
}

function recordFacts(record, parent, ctx) {
  const { meta } = ctx;
  const kind = meta.kinds[record.kind];
  const rows = [
    ["Dil", record.language && (meta.languages[record.language] || record.language)],
    ["Tanımlayıcı", record.identifier],
    [kind?.parent_label || "Üst kayıt", recordLink(record.parent_id, parent?.title, ctx)],
  ];
  for (const field of kind?.fields || []) {
    const value = record.details[field.key];
    rows.push([field.label, field.type === "url" ? externalLink(value) : value]);
  }
  return rows;
}

function reviewFacts(record, meta) {
  return [
    ["Son kayıtlı karar", record.effective_state && record.state !== record.effective_state
      ? stateBadge(record.state, meta) : null],
    ["İnceleyen", record.reviewer],
    ["İnceleme tarihi", time(record.reviewed_at)],
    ["İnceleme notu", record.review_note && textBlock("div", "source-text", record.review_note)],
  ];
}

function namesList(record, meta) {
  const list = element("ul", "record-list");
  for (const name of record.names) {
    const item = element("li", "record-item");
    const details = [meta.name_forms[name.form] || name.form,
      name.language && (meta.languages[name.language] || name.language), name.scheme];
    item.append(textBlock("bdi", "", name.value, name.language),
      textBlock("p", "muted", details.filter(Boolean).join(" · ")));
    list.append(item);
  }
  return list;
}

function recordContent(panel, record) {
  if (record.description) panel.append(textBlock("div", "source-text", record.description));
  if (record.body) panel.append(textBlock("div", "source-text", record.body, record.language));
}

function renderOverview(panel, detail, ctx) {
  const { record, parent, children } = detail;
  const facts = section("Kayıt bilgileri");
  appendFacts(facts, [...recordFacts(record, parent, ctx), ...reviewFacts(record, ctx.meta)]);
  if (facts.childElementCount === 1 && !record.description && !record.body) {
    facts.append(empty("Ek kayıt bilgisi girilmedi."));
  }
  if (facts.childElementCount > 1) panel.append(facts);

  if (record.description) {
    const description = section("Açıklama");
    description.append(textBlock("div", "source-text", record.description));
    panel.append(description);
  }
  if (record.body) {
    const body = section("Metin");
    body.append(textBlock("div", "source-text", record.body, record.language));
    panel.append(body);
  }

  if (record.names.length) {
    const names = section("Adlar ve yazım biçimleri");
    names.append(namesList(record, ctx.meta));
    panel.append(names);
  }

  if (children.length) {
    const related = section("Alt kayıtlar");
    const list = element("ul", "record-list");
    for (const child of children) {
      const item = element("li", "record-item");
      const heading = element("div", "record-item-heading");
      heading.append(recordLink(child.id, child.title, ctx), badge(ctx.meta.kinds[child.kind]?.label || child.kind),
        stateBadge(child.effective_state || child.state, ctx.meta));
      item.append(heading);
      list.append(item);
    }
    related.append(list);
    if (detail.children_more) related.append(element("p", "muted", `İlk ${children.length} alt kayıt gösteriliyor.`));
    panel.append(related);
  }
}

function citationBadge(citation, meta) {
  if (!citation.is_current) return badge("Önceki sürüm", "review");
  if (citation.is_checked) return stateBadge("verified", meta);
  return badge("Kontrol bekliyor", "draft");
}

function citationFacts(citation) {
  return [
    ["Cilt", citation.volume],
    ["Basılı sayfa", citation.page],
    ["Varak", citation.folio],
    ["Konum", citation.locator],
    ["PDF sayfası / görüntü", citation.digital_page],
    ["İnceleyen", citation.reviewer],
    ["Adres", externalLink(citation.url)],
    ["Not", citation.note && textBlock("div", "source-text", citation.note)],
  ];
}

function appendCitation(parent, citation, ctx) {
  const heading = element("div", "record-item-heading");
  heading.append(recordLink(citation.source_id, citation.source_title, ctx), citationBadge(citation, ctx.meta));
  parent.append(heading);
  appendFacts(parent, citationFacts(citation));
  if (citation.quotation) {
    parent.append(textBlock("blockquote", "source-text record-quotation", citation.quotation));
  }
}

function renderCitations(panel, detail, ctx) {
  const citations = section("Dayanaklar", action("Dayanak ekle", "button button-primary", () => ctx.cite()));
  if (!detail.citations.length) citations.append(empty("Bu kayda henüz dayanak eklenmedi."));
  else {
    const list = element("ul", "record-list");
    for (const citation of detail.citations) {
      const item = element("li", "record-item");
      appendCitation(item, citation, ctx);
      list.append(item);
    }
    citations.append(list);
  }
  panel.append(citations);
}

function disclosure(label, load, { open = false, onToggle } = {}) {
  const details = element("details");
  const summary = element("summary", "record-link", label);
  const content = element("div", "stack");
  let loaded = false;
  let pending = false;
  details.append(summary, content);
  const refresh = async () => {
    if (loaded || pending) return;
    pending = true;
    const loading = element("p", "muted", "Yükleniyor…");
    loading.setAttribute("role", "status");
    content.replaceChildren(loading);
    try {
      content.replaceChildren(await load());
      loaded = true;
    } catch {
      const retry = action("Tekrar dene", "button button-quiet", refresh);
      content.replaceChildren(empty("Kayıt açılamadı."), retry);
    } finally {
      pending = false;
    }
  };
  details.addEventListener("toggle", () => {
    onToggle?.(details.open);
    if (details.open) void refresh();
  });
  details.open = open;
  return details;
}

function relationPath(relation, ctx) {
  const path = element("div", "record-relation-path");
  const arrow = element("span", "muted", "→");
  arrow.setAttribute("aria-hidden", "true");
  path.append(recordLink(relation.subject_id, relation.subject_title, ctx), arrow,
    recordLink(relation.object_id, relation.object_title, ctx));
  return path;
}

function appendRelationEvidence(item, relation, citations, ctx) {
  if (!relation.evidence_id) return;
  const citation = citations.get(relation.evidence_id);
  const label = `Dayanak #${relation.evidence_id}`;
  item.append(disclosure(label, async () => {
    const evidence = citation || (await ctx.api(`/api/records/${relation.subject_id}`)).citations
      .find(({ id }) => id === relation.evidence_id);
    if (!evidence) return empty("Dayanak kaydı bulunamadı.");
    const body = element("div", "stack");
    appendCitation(body, evidence, ctx);
    return body;
  }));
}

function renderRelations(panel, detail, ctx) {
  const { record, relations } = detail;
  const canRelate = Object.values(ctx.meta.relations).some(({ subjects }) => subjects.includes(record.kind));
  const add = canRelate ? action("İlişki ekle", "button button-primary", () => ctx.relate()) : null;
  const sectionNode = section("İlişkiler", add);
  if (!relations.length) sectionNode.append(empty("Bu kayıt için ilişki bulunamadı."));
  else {
    const citations = new Map(detail.citations.map((citation) => [citation.id, citation]));
    const list = element("ul", "record-list");
    for (const relation of relations) {
      const outgoing = relation.subject_id === record.id;
      const item = element("li", "record-item");
      const heading = element("div", "record-item-heading");
      heading.append(element("strong", "", ctx.meta.relations[relation.predicate]?.label || relation.predicate),
        badge(outgoing ? "Giden" : "Gelen"), stateBadge(relation.effective_state || relation.state, ctx.meta));
      if (outgoing) heading.append(action("Düzenle", "button button-quiet", () => ctx.relate(relation)));
      item.append(heading, relationPath(relation, ctx));
      appendFacts(item, [["İnceleyen", relation.reviewer], ["Not", relation.note]]);
      appendRelationEvidence(item, relation, citations, ctx);
      list.append(item);
    }
    sectionNode.append(list);
    if (detail.relations_more) sectionNode.append(element("p", "muted", `İlk ${relations.length} ilişki gösteriliyor.`));
  }
  panel.append(sectionNode);

  const graph = section("Bağlantı ağı");
  const host = element("div");
  const load = async () => {
    const loading = element("p", "muted", "Bağlantılar yükleniyor…");
    loading.setAttribute("role", "status");
    host.replaceChildren(loading);
    try {
      const result = await ctx.api(`/api/records/${record.id}/graph`);
      renderGraph(host, result, ctx.go);
    } catch {
      host.replaceChildren(empty("Bağlantı ağı yüklenemedi."), action("Tekrar dene", "button button-quiet", load));
    }
  };
  graph.append(host);
  panel.append(graph);
  void load();
}

function chainList(steps, citations, ctx) {
  const list = element("ol", "record-list");
  for (const step of steps) {
    const item = element("li", "record-item");
    const heading = element("div", "record-item-heading");
    heading.append(element("span", "muted", `${step.position}.`), recordLink(step.person_id, step.title, ctx),
      step.is_checked ? stateBadge("verified", ctx.meta) : badge("Kontrol bekliyor", "draft"));
    item.append(heading);
    const citation = citations.get(step.evidence_id);
    appendFacts(item, [
      ["İfade", step.wording], ["Not", step.note],
      ["Dayanak", citation ? null : `#${step.evidence_id}`],
    ]);
    if (citation) {
      const details = element("details");
      const body = element("div", "stack");
      details.append(element("summary", "record-link", `Dayanak #${step.evidence_id} ayrıntısı`), body);
      appendCitation(body, citation, ctx);
      item.append(details);
    }
    list.append(item);
  }
  return list;
}

function renderChain(panel, detail, ctx) {
  const chain = section("Halkalar", action("Halkaları düzenle", "button button-primary", () => ctx.chain()));
  if (detail.record.details.direction) chain.append(textBlock("p", "muted", detail.record.details.direction));
  if (detail.steps.length) {
    const citations = new Map(detail.citations.map((citation) => [citation.id, citation]));
    chain.append(chainList(detail.steps, citations, ctx));
  } else chain.append(empty("Bu silsileye henüz halka eklenmedi."));
  panel.append(chain);
}

function renderSnapshot(event, ctx) {
  const { snapshot, action: kind } = event;
  const view = element("div", "stack record-snapshot");
  if (snapshot.kind) {
    const heading = element("div", "record-item-heading");
    heading.append(textBlock("strong", "", snapshot.title, snapshot.language),
      stateBadge(snapshot.effective_state || snapshot.state, ctx.meta));
    view.append(heading);
    appendFacts(view, [
      ["Sürüm", snapshot.revision], ["İçerik sürümü", snapshot.content_revision],
      ...recordFacts(snapshot, null, ctx), ...reviewFacts(snapshot, ctx.meta),
    ]);
    recordContent(view, snapshot);
    if (snapshot.names.length) view.append(namesList(snapshot, ctx.meta));
  } else if (kind === "library_import") {
    appendFacts(view, [
      ["Kaynak", snapshot.origin],
      ["Aktarım", {web:"Okuma masası", defter:"Araştırma Defteri", manual:"Elle giriş", mcp:"İslam Arşivi MCP"}[snapshot.channel]],
      ["Arama aracı", snapshot.research?.tool], ["Erişim anı", snapshot.research?.retrieved_at],
      ["Kitap numarası", snapshot.research?.book_id], ["İbare karşılaştırması", snapshot.research?.comparison],
      ["PDF ve metin ilişkisi", snapshot.research?.pdf_relation],
      ["Sayfa eşleme dayanağı", snapshot.research?.basis],
      ["Ek künye sorguları", snapshot.research?.references?.map(ref =>
        [ref.tool, JSON.stringify(ref.arguments), ref.retrieved_at, ref.result_sha256].join(' · ')).join('\n')],
      ["Kütüphane sıra numarası", snapshot.library_page], ["PDF dosya sayfası", snapshot.pdf_page],
      ["Arama alanları", snapshot.research && JSON.stringify(snapshot.research.arguments)],
      ["Sonucun SHA-256 özeti", snapshot.research?.result_sha256],
      ["Katalog başlığı", snapshot.catalog_title], ["Eser", snapshot.book], ["Müellif", snapshot.author],
      ["Baskı", snapshot.printing], ["Cilt", snapshot.volume], ["Sayfa", snapshot.page],
      ["Atıf", snapshot.attribution], ["Dosya", snapshot.filename], ["SHA-256", snapshot.sha256],
      ["Katalog bağlantısı", snapshot.book_url], ["Matbu sayfa", snapshot.page_url],
      ["İlim dalı", snapshot.discipline], ["Konu", snapshot.topic], ["İlgili âyet", snapshot.verse],
      ["Araştırma notu", snapshot.comment],
    ]);
    if (snapshot.markdown || snapshot.quotation) {
      view.append(textBlock("pre", "source-text record-technical", snapshot.markdown || snapshot.quotation));
    }
  } else if (kind === "citation_create") {
    appendCitation(view, snapshot, ctx);
    appendFacts(view, [["Kayıt içerik sürümü", snapshot.owner_revision], ["Kaynak içerik sürümü", snapshot.source_revision]]);
  } else if (kind === "relation_create" || kind === "relation_edit") {
    view.append(relationPath(snapshot, ctx));
    appendFacts(view, [
      ["İlişki", ctx.meta.relations[snapshot.predicate]?.label || snapshot.predicate],
      ["Durum", stateBadge(snapshot.state, ctx.meta)], ["Sürüm", snapshot.revision],
      ["Hedef içerik sürümü", snapshot.object_revision], ["İnceleyen", snapshot.reviewer],
      ["Dayanak", snapshot.evidence_id && `#${snapshot.evidence_id}`], ["Not", snapshot.note],
    ]);
  } else if (kind === "chain_edit") {
    view.append(snapshot.steps.length ? chainList(snapshot.steps, new Map(), ctx) : empty("Bu sürümde halka yok."));
  } else {
    view.append(textBlock("pre", "source-text record-technical", JSON.stringify(snapshot, null, 2)));
  }
  return view;
}

function renderHistory(panel, detail, ctx, view) {
  const history = section("Kayıt geçmişi");
  if (!detail.history.length) history.append(empty("Geçmiş kaydı bulunamadı."));
  else {
    const list = element("ul", "record-list");
    for (const entry of detail.history) {
      const item = element("li", "record-item");
      const heading = element("div", "record-item-heading");
      heading.append(element("strong", "", historyLabels[entry.action] || entry.action), time(entry.created_at));
      const snapshot = disclosure("O andaki kaydı göster", async () => {
        const result = view.snapshots.get(entry.id) || await ctx.api(`/api/records/${detail.record.id}/history/${entry.id}`);
        view.snapshots.set(entry.id, result);
        return renderSnapshot(result, ctx);
      }, {
        open: view.open.has(entry.id),
        onToggle: (open) => open ? view.open.add(entry.id) : view.open.delete(entry.id),
      });
      item.append(heading, snapshot);
      list.append(item);
    }
    history.append(list);
    if (detail.history.length === 50) history.append(element("p", "muted", "En çok 50 geçmiş kaydı gösterilir."));
  }
  panel.append(history);
}

export function renderRecord(container, detail, ctx) {
  const { record } = detail;
  const header = element("header", "page-heading");
  const title = element("div");
  const metadata = element("div", "record-metadata");
  metadata.append(badge(ctx.meta.kinds[record.kind]?.label || record.kind),
    stateBadge(record.effective_state || record.state, ctx.meta));
  title.append(textBlock("h1", "", record.title, record.language), metadata);
  const actions = element("div", "page-actions");
  if (record.kind === "passage" && detail.citations.some(c =>
    ["IslamArsiviKutuphanesi","İslam Arşivi · MCP"].includes(c.source_title))) {
    const library = element("a", "button button-quiet", "İslam Arşivi");
    library.href = "#kutuphane";
    actions.append(library);
  }
  if (record.quran_origin) {
    const origin = element("a", "button button-quiet", "Kur’an okuyucusunda aç");
    origin.href = `#quran/${record.quran_origin.surah}/${record.quran_origin.ayah}`;
    actions.append(origin);
  } else actions.append(action("Düzenle", "button button-quiet", () => ctx.edit()));
  actions.append(action("İnceleme kaydet", "button button-primary", () => ctx.review()));
  header.append(title, actions);

  const visibleTabs = tabs.filter(([key]) => key !== "chain" || record.kind === "chain");
  const activeTab = visibleTabs.some(([key]) => key === ctx.tab) ? ctx.tab : "overview";
  const tabList = element("div", "record-tabs");
  tabList.setAttribute("role", "tablist");
  tabList.setAttribute("aria-label", "Kayıt bölümleri");

  const panels = [];
  for (const [key, label] of visibleTabs) {
    const tabId = `record-${record.id}-tab-${key}`;
    const selected = key === activeTab;
    const tab = action(label, "button button-quiet", async () => {
      if (selected) return;
      await ctx.setTab(key);
      container.querySelector(`#${tabId}[aria-selected='true']`)?.focus({ preventScroll: true });
    });
    tab.id = tabId;
    tab.tabIndex = selected ? 0 : -1;
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-selected", String(selected));

    const panel = element("div", "stack");
    panel.id = `record-${record.id}-panel-${key}`;
    panel.hidden = !selected;
    panel.tabIndex = 0;
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", tabId);
    tab.setAttribute("aria-controls", panel.id);
    tabList.append(tab);
    panels.push(panel);
  }

  tabList.addEventListener("keydown", (event) => {
    const controls = Array.from(tabList.children);
    const index = controls.indexOf(event.target);
    const last = controls.length - 1;
    const next = {
      ArrowLeft: index === 0 ? last : index - 1,
      ArrowRight: index === last ? 0 : index + 1,
      Home: 0,
      End: last,
    }[event.key];
    if (index < 0 || next === undefined) return;
    event.preventDefault();
    controls[next].focus();
  });
  container.replaceChildren(header, tabList, ...panels);

  const panel = panels[visibleTabs.findIndex(([key]) => key === activeTab)];
  const currentView = historyViews.get(container);
  const view = currentView?.recordId === record.id ? currentView : {
    recordId: record.id, open: new Set(), snapshots: new Map(),
  };
  historyViews.set(container, view);
  const render = {
    overview: renderOverview,
    citations: renderCitations,
    relations: renderRelations,
    chain: renderChain,
    history: renderHistory,
  }[activeTab];
  render(panel, detail, ctx, view);
}
