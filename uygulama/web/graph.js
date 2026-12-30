const kindLabels = {
  person: "Âlim / kişi",
  work: "Eser",
  edition: "Neşir",
  witness: "Yazma nüsha",
  source: "Başvuru kaynağı",
  topic: "Konu",
  term: "Terim",
  passage: "Pasaj",
  statement: "Söz / beyan",
  quran: "Âyet kaydı",
  hadith: "Hadis kaydı",
  chain: "Silsile / isnat",
};

const stateLabels = {
  draft: "Taslak",
  review: "İncelemede",
  verified: "Kaynakla kontrol edildi",
  disputed: "İhtilaflı",
};

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function button(className, action) {
  const control = element("button", className);
  control.type = "button";
  control.addEventListener("click", action);
  return control;
}

function bidi(className, text) {
  const node = element("bdi", className, text);
  node.dir = "auto";
  return node;
}

function arrow(className, character = "→") {
  const node = element("span", className, character);
  node.setAttribute("aria-hidden", "true");
  return node;
}

function relationList(title, direction, neighbors, onSelect) {
  const group = element("section", "archive-graph__group");
  group.dataset.direction = direction;
  const heading = element("h4", "archive-graph__group-heading");
  heading.append(
    element("span", "", title),
    element("span", "archive-graph__number", neighbors.length),
  );
  group.append(heading);
  if (!neighbors.length) {
    group.append(element("p", "archive-graph__missing", "Bu yönde bağlantı yok."));
    return group;
  }

  const list = element("ul", "archive-graph__list");
  list.setAttribute("role", "list");
  for (const neighbor of neighbors) {
    const item = element("li", "archive-graph__item");
    const control = button("archive-graph__record", () => onSelect(neighbor.id));
    const content = element("span", "archive-graph__record-content");
    const kind = kindLabels[neighbor.kind] || neighbor.kind;
    const label = neighbor.label || neighbor.predicate || "Bağlantı";
    const state = stateLabels[neighbor.state];
    const metadata = [label, kind, state].filter(Boolean).join(" · ");
    content.append(
      bidi("archive-graph__record-title", neighbor.title),
      bidi("archive-graph__record-meta", metadata),
    );
    control.append(content, arrow("archive-graph__open", "↗"));
    item.append(control);
    list.append(item);
  }
  group.append(list);
  return group;
}

export function renderGraph(container, detail, onSelect) {
  const graph = element("section", "archive-graph");
  graph.setAttribute("aria-label", "Kayıt ilişkileri");
  const { record, neighbors, truncated } = detail;
  const incoming = neighbors.filter((neighbor) => neighbor.direction === "in");
  const outgoing = neighbors.filter((neighbor) => neighbor.direction === "out");

  if (!incoming.length && !outgoing.length) {
    graph.append(element("p", "archive-graph__empty", "Bu kayıt için henüz gösterilecek bağlantı yok."));
    container.replaceChildren(graph);
    return;
  }

  const focus = element("div", "archive-graph__focus");
  focus.append(
    element("span", "archive-graph__focus-label", "Seçili kayıt"),
    bidi("archive-graph__focus-title", record.title),
  );
  graph.append(focus);
  const groups = element("div", "archive-graph__groups");
  groups.append(
    relationList("Gelen bağlantılar", "in", incoming, onSelect),
    relationList("Giden bağlantılar", "out", outgoing, onSelect),
  );
  graph.append(groups);
  if (truncated) {
    const shown = incoming.length + outgoing.length;
    graph.append(element("p", "archive-graph__limit", `İlk ${shown} bağlantı gösteriliyor.`));
  }
  container.replaceChildren(graph);
}

function blueprintNode(kind, label, onNavigate) {
  const control = button("archive-blueprint__node", () => onNavigate(kind));
  control.append(
    element("span", "archive-blueprint__node-dot"),
    element("span", "archive-blueprint__node-label", label),
  );
  control.firstElementChild.setAttribute("aria-hidden", "true");
  return control;
}

export function renderBlueprint(container, onNavigate) {
  const blueprint = element("section", "archive-blueprint");
  blueprint.setAttribute("aria-label", "Arşiv kayıt türleri");
  const header = element("div", "archive-blueprint__header");
  header.append(
    element("p", "archive-blueprint__caption", "Kayıt haritası"),
    element("p", "archive-blueprint__status", "Şema · Örnek kayıt içermez"),
  );

  const sequence = element("ol", "archive-blueprint__sequence");
  sequence.setAttribute("role", "list");
  const stages = [
    [["person", "Âlim"]],
    [["work", "Eser"]],
    [["edition", "Neşir"], ["witness", "Yazma nüsha"]],
    [["passage", "Pasaj"]],
  ];
  for (const stage of stages) {
    const item = element("li", "archive-blueprint__stage");
    for (const [kind, label] of stage) {
      item.append(blueprintNode(kind, label, onNavigate));
    }
    sequence.append(item);
  }

  const branches = element("div", "archive-blueprint__branches");
  const subjects = element("div", "archive-blueprint__branch archive-blueprint__branch--subjects");
  subjects.append(
    blueprintNode("topic", "Konu", onNavigate),
    blueprintNode("term", "Terim", onNavigate),
  );
  const statements = element("div", "archive-blueprint__branch archive-blueprint__branch--statements");
  statements.append(blueprintNode("statement", "Söz / beyan", onNavigate));
  branches.append(subjects, statements);
  blueprint.append(header, sequence, branches);
  container.replaceChildren(blueprint);
}
