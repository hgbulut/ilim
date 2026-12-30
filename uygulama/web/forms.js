const sourceKinds = ["edition", "witness", "source"];
const pickerLimit = 30;
export { input, select, valuesOf, dialogForm, recordPicker };
let nextFieldLabel = 0;

function create(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function action(text, className, handler) {
  const button = create("button", className, text);
  button.type = "button";
  button.addEventListener("click", handler);
  return button;
}

function field(parent, label, control, wide = false) {
  const wrapper = create("label", wide ? "form-field form-wide" : "form-field");
  const caption = create("span", "", label);
  caption.id = `archive-form-label-${++nextFieldLabel}`;
  control.setAttribute("aria-labelledby", caption.id);
  wrapper.append(caption, control);
  parent.append(wrapper);
  return control;
}

function input(parent, label, value = "", options = {}) {
  const { type = "text", maxLength = 350, required = false, wide = false } = options;
  const control = create(type === "textarea" ? "textarea" : "input");
  if (type === "textarea") {
    control.rows = options.rows ?? 3;
  } else {
    control.type = type;
  }
  if (type === "number") {
    control.min = options.min;
    control.max = options.max;
    control.step = 1;
  } else {
    control.maxLength = maxLength;
    control.dir = "auto";
  }
  control.required = required;
  control.value = value;
  return field(parent, label, control, wide);
}

function fillOptions(control, entries) {
  control.replaceChildren();
  for (const [value, label] of entries) {
    const option = create("option", "", label);
    option.value = value;
    option.dir = "auto";
    control.append(option);
  }
}

function select(parent, label, entries, value = "", options = {}) {
  const control = create("select");
  control.required = options.required ?? false;
  fillOptions(control, Array.isArray(entries) ? entries : Object.entries(entries));
  control.value = value;
  return field(parent, label, control, options.wide);
}

function section(parent, title) {
  const area = create("fieldset", "form-section form-wide");
  area.append(create("legend", "", title));
  parent.append(area);
  return area;
}

function valuesOf(controls) {
  return Object.fromEntries(Object.entries(controls).map(([name, control]) => [name, control.value]));
}

function dialogForm(dialog, title, onSaved, submitLabel = "Kaydet") {
  const form = create("form", "dialog-inner archive-editor");
  const heading = create("div", "dialog-header");
  const dismiss = action("×", "icon-button", () => dialog.close());
  dismiss.setAttribute("aria-label", "Kapat");
  heading.append(create("h2", "", title), dismiss);
  const body = create("div", "dialog-body form-grid");
  const footer = create("div", "dialog-footer");
  const error = create("p", "form-error");
  error.setAttribute("role", "alert");
  error.tabIndex = -1;
  error.hidden = true;
  const cancel = action("Vazgeç", "button button-quiet", () => dialog.close());
  const save = create("button", "button button-primary", submitLabel);
  save.type = "submit";
  footer.append(error, cancel, save);
  form.append(heading, body, footer);

  return {
    body,
    show(persist) {
      let pending = false;
      const preventCancel = (event) => {
        if (pending) event.preventDefault();
      };
      dialog.addEventListener("cancel", preventCancel);
      dialog.addEventListener("close", () => dialog.removeEventListener("cancel", preventCancel), { once: true });
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (pending) return;
        pending = true;
        error.hidden = true;
        body.inert = true;
        form.setAttribute("aria-busy", "true");
        save.disabled = cancel.disabled = dismiss.disabled = true;
        save.textContent = "Kaydediliyor…";
        let result;
        try {
          result = await persist();
        } catch (failure) {
          error.textContent = failure.message || "Kayıt işlemi tamamlanamadı.";
          error.hidden = false;
        } finally {
          pending = false;
          body.inert = false;
          form.removeAttribute("aria-busy");
          save.disabled = cancel.disabled = dismiss.disabled = false;
          save.textContent = submitLabel;
        }
        if (!error.hidden) {
          error.focus();
          return;
        }
        dialog.close();
        await onSaved(result);
      });
      dialog.replaceChildren(form);
      dialog.setAttribute("aria-label", title);
      if (!dialog.open) dialog.showModal();
      body.querySelector("input:enabled, select:enabled, textarea:enabled")?.focus({ preventScroll: true });
    },
  };
}

function recordPicker(api, parent, options) {
  const { kinds, label, excludeId, initial, initialId, required = false, lazy = false, onPick } = options;
  const root = create("div", "form-record-picker form-wide");
  const query = input(root, `${label} ara`, "", { type: "search", maxLength: 250 });
  const choices = select(root, label, [], "", { required });
  const status = create("p", "field-note form-picker-status");
  status.setAttribute("role", "status");
  root.append(status);
  parent.append(root);

  let selected = initial ?? null;
  let found = [];
  let shown = new Map();
  let ticket = 0;
  let timer;
  let userPicked = false;

  function paint() {
    shown = new Map(found.map((item) => [String(item.id), item]));
    if (selected) shown.set(String(selected.id), selected);
    const entries = Array.from(shown, ([id, item]) => [
      id, [item.title, item.identifier, `#${id}`].filter(Boolean).join(" · "),
    ]);
    fillOptions(choices, [["", required ? "Kayıt seçin" : "Seçim yok"], ...entries]);
    choices.value = selected ? String(selected.id) : "";
  }

  async function search(request) {
    const params = new URLSearchParams({ kinds: kinds.join(","), q: query.value.trim(), limit: pickerLimit });
    try {
      const result = await api(`/api/records?${params}`);
      if (request !== ticket) return;
      found = result.items.filter((item) => item.id !== excludeId);
      paint();
      const current = selected ? " Seçili kayıt korunuyor." : "";
      if (result.has_more) {
        status.textContent = `${found.length} sonuç gösteriliyor. Daha fazla sonuç için aramayı daraltın.${current}`;
      } else {
        status.textContent = found.length
          ? `${found.length} uygun kayıt.${current}`
          : `Bu aramada uygun kayıt yok.${current || " Gerekirse ilgili kayıt türüne önce bir kayıt ekleyin."}`;
      }
    } catch (failure) {
      if (request === ticket) status.textContent = `Arama açılamadı. ${failure.message}`;
    }
  }

  function requestSearch(wait = 0) {
    clearTimeout(timer);
    const request = ++ticket;
    status.textContent = "Kayıtlar aranıyor…";
    timer = setTimeout(() => search(request), wait);
  }

  paint();
  choices.addEventListener("change", () => {
    userPicked = true;
    selected = shown.get(choices.value) ?? null;
    onPick?.(selected);
  });
  query.addEventListener("input", () => requestSearch(180));
  query.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.isComposing) {
      event.preventDefault();
      requestSearch();
    }
  });
  if (lazy) {
    const loadIfNeeded = () => {
      if (!ticket) requestSearch();
    };
    query.addEventListener("focus", loadIfNeeded);
    choices.addEventListener("focus", loadIfNeeded);
    status.textContent = "Aramayı açarak mevcut kayıtları görebilirsiniz.";
  } else {
    requestSearch();
  }
  if (initialId) {
    api(`/api/records/${initialId}`).then(({ record }) => {
      if (userPicked || !kinds.includes(record.kind) || record.id === excludeId) return;
      selected = record;
      paint();
      onPick?.(selected);
    }).catch((failure) => {
      status.textContent = `Önceki seçim açılamadı. ${failure.message}`;
    });
  }
  return { selected: () => selected };
}

function addNameField(parent, meta, value, onRemove) {
  const row = create("div", "form-repeat-row form-name-row");
  const controls = {
    value: input(row, "Ad / başlık", value.value, { required: true }),
    language: select(row, "Dil", meta.languages, value.language),
    form: select(row, "Biçim", meta.name_forms, value.form ?? "variant"),
    scheme: input(row, "Çeviriyazı şeması", value.scheme),
  };
  row.append(action("Kaldır", "button button-quiet", () => {
    row.remove();
    onRemove(controls);
  }));
  parent.append(row);
  return controls;
}

function namesEditor(parent, meta, initial) {
  const area = section(parent, "Ad ve başlık biçimleri");
  const rows = create("div", "form-repeat-list");
  const names = [];
  const add = action("Ad biçimi ekle", "button button-quiet", () => {
    addRow({});
    names.at(-1).value.focus();
  });
  function addRow(value) {
    const controls = addNameField(rows, meta, value, (removed) => {
      names.splice(names.indexOf(removed), 1);
      add.disabled = false;
      add.focus();
    });
    names.push(controls);
    add.disabled = names.length >= 40;
  }
  area.append(rows, add);
  initial.forEach(addRow);
  return () => names.map(valuesOf);
}

function detailsEditor(parent, schema, initial) {
  const controls = new Map();
  for (const spec of schema.fields) {
    const value = initial[spec.key] ?? "";
    const control = spec.type === "select"
      ? select(parent, spec.label, [["", "Seçin"], ...spec.options.map((item) => [item, item])], value, spec)
      : input(parent, spec.label, value, spec);
    controls.set(spec.key, control);
  }
  return () => Object.fromEntries(
    Array.from(controls).filter(([, control]) => control.value !== "")
      .map(([key, control]) => [key, control.type === "number" ? control.valueAsNumber : control.value]),
  );
}

export async function openRecordForm(dialog, api, meta, { record, kind, parentId, onSaved }) {
  const view = dialogForm(dialog, record ? "Kaydı düzenle" : "Kayıt ekle", onSaved);
  const kindEntries = Object.entries(meta.kinds).map(([value, schema]) => [value, schema.label]);
  const kindControl = select(view.body, "Kayıt türü", kindEntries, record?.kind ?? kind ?? kindEntries[0][0]);
  kindControl.disabled = Boolean(record);
  const title = input(view.body, "Başlık", record?.title, { required: true, wide: true });
  const language = select(view.body, "Dil", meta.languages, record?.language);
  const identifier = input(view.body, "Tanımlayıcı", record?.identifier);
  const typeArea = create("div", "form-grid form-wide");
  view.body.append(typeArea);
  const description = input(view.body, "Açıklama", record?.description, {
    type: "textarea", maxLength: 8000, wide: true,
  });
  const getNames = namesEditor(view.body, meta, record?.names ?? []);
  let typeFields;
  function paintKind() {
    typeArea.replaceChildren();
    const schema = meta.kinds[kindControl.value];
    const parent = schema.parent ? recordPicker(api, typeArea, {
      kinds: schema.parent, label: schema.parent_label, excludeId: record?.id,
      initialId: record?.parent_id ?? parentId, required: schema.parent_required,
      initial: record?.parent_id ? { id: record.parent_id, title: "Mevcut üst kayıt" } : undefined,
    }) : null;
    const getDetails = detailsEditor(typeArea, schema, record?.details ?? {});
    const body = schema.has_body ? input(typeArea, "Özgün metin", record?.body, {
      type: "textarea", maxLength: 100000, rows: 6, wide: true,
    }) : null;
    typeFields = { parent, getDetails, body };
  }
  kindControl.addEventListener("change", paintKind);
  paintKind();
  view.show(() => api(record ? `/api/records/${record.id}` : "/api/records", {
    method: record ? "PUT" : "POST",
    body: {
      kind: kindControl.value, title: title.value, language: language.value,
      identifier: identifier.value, description: description.value,
      parent_id: typeFields.parent?.selected()?.id ?? null,
      details: typeFields.getDetails(), body: typeFields.body?.value ?? "", names: getNames(),
      revision: record?.revision ?? null,
    },
  }));
}

export async function openCitationForm(dialog, api, detail, onSaved) {
  const { record } = detail;
  const view = dialogForm(dialog, "Dayanak ekle", onSaved);
  const sourceStatus = create("p", "field-note form-wide");
  const source = recordPicker(api, view.body, {
    kinds: sourceKinds, label: "Dayanak kaynağı", excludeId: record.id, required: true,
    onPick: (item) => {
      sourceStatus.textContent = item?.state === "verified"
        ? "Kaynak kaydı kontrol edilmiş."
        : "Dayanağı kontrol edilmiş olarak kaydetmek için kaynak kaydının incelemesini tamamlayın.";
    },
  });
  view.body.append(sourceStatus);
  view.body.append(create("p", "field-note form-wide", "Basılı sayfa, varak veya bağımsız konum bilgilerinden en az birini yazın."));
  const controls = {
    volume: input(view.body, "Cilt"),
    page: input(view.body, "Basılı sayfa"),
    folio: input(view.body, "Varak"),
    locator: input(view.body, "Bağımsız konum"),
    digital_page: input(view.body, "Dijital sayfa"),
    url: input(view.body, "Konum bağlantısı", "", { type: "url", maxLength: 1600 }),
    quotation: input(view.body, "Özgün alıntı", "", { type: "textarea", maxLength: 8000, wide: true }),
  };
  const checked = create("input");
  checked.type = "checkbox";
  const checkLabel = create("label", "form-check form-wide");
  checkLabel.append(checked, create("span", "", "Dayanağı kaynakla karşılaştırdım"));
  view.body.append(checkLabel);
  const reviewer = input(view.body, "İnceleyen", "", { wide: true });
  const note = input(view.body, "Kontrol gerekçesi / not", "", { type: "textarea", maxLength: 8000, wide: true });
  function paintReview() {
    reviewer.closest("label").hidden = !checked.checked;
    reviewer.required = note.required = checked.checked;
  }
  paintReview();
  checked.addEventListener("change", paintReview);
  view.show(() => {
    const item = source.selected();
    if (!item) throw new Error("Dayanak kaynağını seçin.");
    const location = valuesOf(controls);
    if (![location.page, location.folio, location.locator].some((value) => value.trim())) {
      throw new Error("Basılı sayfa, varak veya bağımsız konum bilgilerinden birini yazın.");
    }
    if (checked.checked && item.state !== "verified") {
      throw new Error("Dayanağı kontrol edilmiş olarak kaydetmek için önce kaynak kaydını inceleyin.");
    }
    return api(`/api/records/${record.id}/citations`, {
      method: "POST",
      body: {
        ...location, source_id: item.id, source_revision: item.content_revision,
        owner_revision: record.content_revision, reviewer: checked.checked ? reviewer.value : "", note: note.value,
      },
    });
  });
}

function citationLabel(citation) {
  const location = [
    citation.volume && `c. ${citation.volume}`,
    citation.page && `s. ${citation.page}`,
    citation.folio && `vr. ${citation.folio}`,
    citation.locator,
  ].filter(Boolean).join(", ");
  return [citation.source_title, location, citation.is_checked ? "Kontrol edildi" : "İnceleme bekliyor", `#${citation.id}`]
    .filter(Boolean).join(" · ");
}

function evidencePicker(parent, citations, chosenId, required = false) {
  const current = new Map(citations.filter((item) => item.is_current).map((item) => [String(item.id), item]));
  const entries = [["", required ? "Dayanak seçin" : "Dayanak seçilmedi"]];
  if (chosenId && !current.has(String(chosenId))) {
    entries.push([String(chosenId), "Önceki dayanak güncel değil"]);
  }
  entries.push(...Array.from(current, ([id, item]) => [id, citationLabel(item)]));
  const control = select(parent, "Bu kaydın dayanağı", entries, chosenId ?? "", { required, wide: true });
  if (!current.size) {
    parent.append(create("p", "field-note form-wide", "Güncel dayanak bulunamadı. Kayıt ekranından önce bir dayanak ekleyebilirsiniz."));
  }
  return () => {
    const evidence = current.get(control.value);
    if (!evidence && (required || control.value)) throw new Error("Bu kayda ait güncel bir dayanak seçin.");
    return evidence;
  };
}

export async function openRelationForm(dialog, api, meta, detail, { relation, onSaved }) {
  if (relation && relation.subject_id !== detail.record.id) {
    const subject = await api(`/api/records/${relation.subject_id}`);
    return openRelationForm(dialog, api, meta, subject, { relation, onSaved });
  }
  const { record, citations } = detail;
  const view = dialogForm(dialog, relation ? "İlişkiyi düzenle" : "İlişki ekle", onSaved);
  const label = create("p", "field-note form-wide", "İlişkinin çıkış kaydı");
  const subjectTitle = create("bdi", "", record.title);
  view.body.append(label, subjectTitle);
  subjectTitle.className = "form-wide form-subject";
  const entries = Object.entries(meta.relations)
    .filter(([, schema]) => schema.subjects.includes(record.kind))
    .map(([key, schema]) => [key, schema.label]);
  const predicate = select(view.body, "İlişki türü", [["", "Tür seçin"], ...entries], relation?.predicate ?? "", {
    required: true, wide: true,
  });
  const pickerArea = create("div", "form-wide");
  view.body.append(pickerArea);
  let target;
  function paintTarget() {
    pickerArea.replaceChildren();
    const schema = meta.relations[predicate.value];
    target = schema ? recordPicker(api, pickerArea, {
      kinds: schema.objects, label: "İlişkinin hedef kaydı", excludeId: record.id, required: true,
      initial: relation && schema.objects.includes(relation.object_kind) ? {
        id: relation.object_id, title: relation.object_title, kind: relation.object_kind,
        content_revision: relation.object_revision,
      } : undefined,
    }) : null;
    if (!target) pickerArea.append(create("p", "field-note", "Hedefleri görmek için ilişki türünü seçin."));
  }
  predicate.addEventListener("change", paintTarget);
  paintTarget();
  const getEvidence = evidencePicker(view.body, citations, relation?.evidence_id);
  const state = select(view.body, "Durum", meta.states, relation?.state ?? "draft");
  const reviewer = input(view.body, "İnceleyen", relation?.reviewer);
  const note = input(view.body, "İnceleme gerekçesi / not", relation?.note, {
    type: "textarea", maxLength: 8000, wide: true,
  });
  view.body.append(create("p", "field-note form-wide", "Kontrol edilmiş ilişki için güncel, kontrol edilmiş dayanak ve inceleme gerekçesi gerekir."));
  function paintReview() {
    reviewer.required = state.value === "verified";
    note.required = state.value === "verified" || state.value === "disputed";
  }
  state.addEventListener("change", paintReview);
  paintReview();
  view.show(() => {
    const item = target?.selected();
    if (!item || item.id === record.id) throw new Error("İlişki için ayrı bir hedef kayıt seçin.");
    const evidence = getEvidence();
    if (state.value === "verified" && !evidence?.is_checked) {
      throw new Error("İlişkiyi kontrol edilmiş olarak kaydetmek için güncel, kontrol edilmiş dayanak seçin.");
    }
    const path = `/api/records/${record.id}/relations`;
    return api(relation ? `${path}/${relation.id}` : path, {
      method: relation ? "PUT" : "POST",
      body: {
        predicate: predicate.value, object_id: item.id, evidence_id: evidence?.id ?? null,
        state: state.value, reviewer: reviewer.value, note: note.value, revision: relation?.revision ?? null,
      },
    });
  });
}

export async function openReviewForm(dialog, api, meta, detail, onSaved) {
  const { record } = detail;
  const view = dialogForm(dialog, "Kayıt incelemesi", onSaved);
  if (record.effective_state && record.effective_state !== record.state) {
    view.body.append(create("p", "field-note form-wide", `Geçerli arşiv durumu · ${meta.states[record.effective_state]}`));
  }
  const state = select(view.body, "Durum", meta.states, record.state);
  const reviewer = input(view.body, "İnceleyen", record.reviewer);
  const note = input(view.body, "Değerlendirme gerekçesi", record.review_note, {
    type: "textarea", maxLength: 8000, wide: true,
  });
  function paintReview() {
    const needsReview = state.value === "verified" || state.value === "disputed";
    reviewer.required = note.required = needsReview;
  }
  state.addEventListener("change", paintReview);
  paintReview();
  view.show(() => api(`/api/records/${record.id}/review`, {
    method: "POST",
    body: { ...valuesOf({ state, reviewer, note }), revision: record.revision },
  }));
}

export async function openChainForm(dialog, api, detail, onSaved) {
  const { record, citations, steps } = detail;
  const view = dialogForm(dialog, "Silsile halkalarını düzenle", onSaved);
  view.body.append(create("p", "field-note form-wide",
    "Halkaları kayıttaki yön açıklamasına göre sıralayın. İnceleme için en az iki halka ve her halkaya ait kontrol edilmiş dayanak gerekir."));
  const list = create("div", "form-repeat-list form-wide");
  const rows = [];
  const add = action("Halka ekle", "button button-quiet", () => {
    addStep({});
    updatePositions();
    rows.at(-1).root.querySelector("input").focus();
  });
  const empty = create("p", "field-note", "Henüz halka eklenmemiş.");
  list.append(empty);
  const addGroup = create("div", "form-wide");
  addGroup.append(add);
  view.body.append(list, addGroup);

  function updatePositions() {
    empty.hidden = rows.length > 0;
    add.disabled = rows.length >= 200;
    for (const [index, row] of rows.entries()) {
      row.legend.textContent = `Halka ${index + 1}`;
      row.up.disabled = index === 0;
      row.down.disabled = index === rows.length - 1;
    }
  }
  function move(row, shift) {
    const index = rows.indexOf(row);
    const next = rows[index + shift];
    if (!next) return;
    [rows[index], rows[index + shift]] = [next, row];
    list.insertBefore(shift < 0 ? row.root : next.root, shift < 0 ? next.root : row.root);
    updatePositions();
    const sameDirection = shift < 0 ? row.up : row.down;
    const otherDirection = shift < 0 ? row.down : row.up;
    (sameDirection.disabled ? otherDirection : sameDirection).focus();
  }
  function addStep(step) {
    const root = create("fieldset", "form-section form-chain-step");
    const legend = create("legend");
    const fields = create("div", "form-grid");
    const person = recordPicker(api, fields, {
      kinds: ["person"], label: "Âlim / kişi", required: true, lazy: true,
      initial: step.person_id ? {
        id: step.person_id, title: step.title, kind: "person", content_revision: step.person_revision,
      } : undefined,
    });
    const getEvidence = evidencePicker(fields, citations, step.evidence_id, true);
    const wording = input(fields, "Kaynakta geçen ifade", step.wording, { wide: true });
    const note = input(fields, "Not", step.note, { type: "textarea", maxLength: 8000, wide: true });
    const actions = create("div", "form-row-actions");
    const row = { root, legend, person, getEvidence, wording, note };
    row.up = action("Yukarı", "button button-quiet", () => move(row, -1));
    row.down = action("Aşağı", "button button-quiet", () => move(row, 1));
    actions.append(row.up, row.down, action("Kaldır", "button button-quiet", () => {
      rows.splice(rows.indexOf(row), 1);
      root.remove();
      updatePositions();
      add.focus();
    }));
    root.append(legend, fields, actions);
    rows.push(row);
    list.append(root);
  }
  steps.forEach(addStep);
  updatePositions();
  view.show(() => api(`/api/records/${record.id}/chain`, {
    method: "PUT",
    body: {
      revision: record.revision,
      steps: rows.map((row) => {
        const person = row.person.selected();
        if (!person) throw new Error("Her halka için bir âlim veya kişi seçin.");
        return {
          person_id: person.id, evidence_id: row.getEvidence().id,
          wording: row.wording.value, note: row.note.value,
        };
      }),
    },
  }));
}
