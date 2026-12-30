let catalogRequest;

const kinds = {
  letter: 'Harf', diacritic: 'Hareke / şedde / sükûn', orthographic_mark: 'Yazım işareti',
  quran_mark: 'Mushaf işareti', modifier: 'Yazım unsuru', sign: 'Bölüm / secde işareti',
  space: 'Boşluk', other: 'Diğer işaret',
};

function node(tag, className, ...content) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  element.append(...content.filter(item => item !== null && item !== undefined));
  return element;
}

function arabic(tag, className, text) {
  const element = node(tag, className, text);
  element.lang = 'ar';
  element.dir = 'rtl';
  return element;
}

function link(url, label, className = '') {
  const element = node('a', className, label);
  element.href = url;
  if (url.startsWith('https://')) {
    element.target = '_blank';
    element.rel = 'noopener noreferrer';
  }
  return element;
}

function button(label, onClick, className = 'button button-quiet') {
  const element = node('button', className, label);
  element.type = 'button';
  element.addEventListener('click', onClick);
  return element;
}

function number(value) { return value.toLocaleString('tr-TR'); }

function option(value, title, selected = false) {
  const elem = node('option', '', title);
  elem.value = value;
  elem.selected = selected;
  return elem;
}

function verseURL(surah, ayah) { return `#quran/${surah}/${ayah ?? 'opening'}`; }

function scrollSelection(row, list) {
  if (!row || row === list.firstElementChild) return;
  list.scrollTop = row.offsetTop - list.clientHeight * .18;
}

function showSection(section) {
  section.tabIndex = -1;
  section.scrollIntoView({ block: 'start' });
  section.focus({ preventScroll: true });
}

function readerSource(data) {
  const { manifest, audit, comparison } = data;
  const summary = node('summary', 'record-link', 'Kaynak ve dışa aktarım');
  const detail = node('details', 'panel quran-source', summary);
  const auditLine = `${number(audit.xml_txt_matches)} âyet XML ve numaralı TXT arasında eşleşti. ${audit.scope}`;
  const files = [['text', 'Özgün XML'], ['numbered', 'Numaralı TXT'], ['metadata', 'Sûre üstverisi']];
  const exports = [['verse', 'Âyet JSONL'], ['word', 'Kelime JSONL'], ['character', 'Karakter JSONL']];
  const actions = node('div', 'quran-downloads',
    ...files.map(([key, label]) => link(`/api/quran/source/${key}`, label, 'button button-quiet')),
    ...exports.map(([key, label]) => link(`/api/quran/export?level=${key}`, label, 'button button-quiet')));
  detail.append(node('div', 'quran-source-body',
    node('p', '', link(manifest.project_url, manifest.label), ' · ', link(manifest.license_url, 'Kullanım koşulları')),
    node('p', '', auditLine), node('p', 'muted small', manifest.copyright),
    node('p', 'muted small', `Özgün XML SHA-256 · ${manifest.files.text.sha256}`), actions,
    comparison ? node('p', 'muted small', `${number(comparison.matched_addresses)} âyet adresi ikinci dijital aktarımda karşılaştırıldı. `,
      link('/api/quran/comparison', 'Karakter farkları raporu')) : null,
    node('p', 'muted small', 'JSONL dosyalarında sûre başı besmelelerinin âyet alanı boştur. Kelime ve karakter konumları özgün dizenin Unicode sırasına dayanır.'),
    node('p', '', link('/api/quran/study-sources', 'Meal, kelime ve tefsir kaynakları denetim kayıtları'))));
  return detail;
}

function mealPanel(reading) {
  const cards = reading.meals.map(({ source, text }) => node('article', 'quran-study-item',
    node('h3', '', source.title), node('p', 'quran-meal-text', text),
    node('p', 'muted small', source.literature, ' ', link(source.url, 'Tanzil dosyası'), ' · ',
      link(source.rights, 'Kullanım koşulları'))));
  return node('section', 'panel quran-research',
    node('div', 'quran-section-heading', node('h2', '', 'Türkçe mealler'),
      link(reading.kuran_yolu, 'Kur’an Yolu’nda aç', 'button button-quiet')),
    cards.length ? node('div', 'quran-meals', ...cards)
      : node('p', 'muted', 'Bu bilgisayarda meal paketi yok. Âyeti Kur’an Yolu bağlantısından inceleyebilirsin.'),
    ...reading.meal_witnesses.map(item => node('article', 'quran-study-item quran-witness',
      node('h3', '', 'Baskı tanığı · ', item.publication.title),
      node('p', '', Array.isArray(item.publication.authors) ? item.publication.authors.join(', ') : item.publication.authors),
      node('p', 'muted small', item.publication.publisher, ' · ', item.publication.edition, ' · ISBN ', item.publication.isbn),
      node('p', '', link(item.url, item.locator), ' · ', evidenceLink(item)), item.note ? node('p', '', item.note) : null,
      item.comparison ? node('details', '', node('summary', '', 'Dijital meallerle karşılaştırma'),
        ...reading.meals.map(({source}) => {
          const label = {different: 'Baskıyla birebir eşleşmedi.', grouped_in_edition: 'Baskıda ortak meal birimi.'};
          return node('p', 'small', source.title, ' · ', label[item.comparison[source.id]] || 'İnceleme bekliyor.');
        })) : null)));
}

function desktopMeals(detail, api) {
  const panel = node('details', 'panel quran-source',
    node('summary', 'record-link', 'IslamArsiviKutuphanesi · Meal kaynaklarını karşılaştır'));

  function column(catalog, title) {
    const picker = node('select');
    picker.setAttribute('aria-label', title);
    const result = node('div', 'quran-note-list');
    let request = 0;

    async function showMeal() {
      const epoch = ++request;
      result.replaceChildren();
      if (!picker.value) return;
      const [code, copy] = picker.value.split(':');
      const url = '/api/islamarsivi/meal/' + encodeURIComponent(code);
      result.append(node('p', 'muted', 'Meal yükleniyor…'));
      try {
        const { source, text, footnote } = await api(url + '/' + detail.surah + '/' + detail.ayah + '?copy=' + copy);
        if (epoch !== request) return;
        const passage = node('p', 'quran-meal-text', text);
        passage.dir = source.direction === 'rtl' ? 'rtl' : 'ltr';
        passage.lang = source.language;
        const note = footnote ? node('p', 'quran-meal-text', footnote) : null;
        if (note) {
          note.dir = passage.dir;
          note.lang = passage.lang;
        }
        const publisher = copy === 'publisher';
        const key = publisher ? 'yayin-' + code + '-' + source.publisher_sha256.slice(0, 16) : 'paket-' + code;
        const review = catalog.reviews[key];
        const reference = publisher ? link(source.publisher_url, 'QuranEnc ' + source.publisher_version)
          : node('span', '', source.source, ' ', catalog.version);
        result.replaceChildren(node('article', 'quran-study-item', passage,
          footnote ? node('details', '', node('summary', '', 'Dipnot'), note) : null,
          node('p', 'muted small', source.translator ? source.translator + ' · ' : '', reference, ' · ',
            link(publisher ? url : url + '/package', publisher ? 'Yayıncı CSV’si' : 'Özgün paket dosyası'),
            review ? node('span', '', ' · ', link('#record/' + review.id, 'İnceleme fişi')) : null)));
      } catch (error) {
        if (epoch === request) result.replaceChildren(node('p', 'error-message', error.message));
      }
    }
    picker.addEventListener('change', showMeal);
    return { picker, showMeal, element: node('div', '', node('label', 'field', node('span', '', title), picker), result) };
  }

  async function load() {
    if (!panel.open) return;
    panel.removeEventListener('toggle', load);
    try {
      const catalog = await api('/api/islamarsivi');
      const language = node('select');
      language.setAttribute('aria-label', 'Meal dili');
      const meals = catalog.meals.toSorted((a, b) => a.language_name.localeCompare(b.language_name, 'tr')
        || a.title.localeCompare(b.title, 'tr'));
      const languages = [...new Map(meals.map(source => [source.language, source.language_name]))];
      language.append(option('', 'Tüm diller'), ...languages.map(([code, name]) => option(code, name)));
      const columns = [column(catalog, 'Sol meal kaynağı'), column(catalog, 'Sağ meal kaynağı')];
      function updateChoices() {
        const sources = meals.filter(source => !language.value || source.language === language.value);
        for (const {picker, showMeal} of columns) {
          const previous = picker.value;
          picker.replaceChildren(option('', 'Kaynak seçin'), ...sources.flatMap(item => [
            ...(item.package_file ? [option(item.id + ':package', item.title + ' · Paket ' + catalog.version)] : []),
            ...(item.file ? [option(item.id + ':publisher', item.title + ' · QuranEnc ' + item.publisher_version)] : []),
          ]));
          if ([...picker.options].some(item => item.value === previous)) picker.value = previous;
          showMeal();
        }
      }
      language.addEventListener('change', updateChoices);
      updateChoices();
      panel.append(node('div', 'quran-source-body', node('label', 'field', node('span', '', 'Dil'), language),
        node('div', 'quran-meal-comparison', ...columns.map(item => item.element))));
    } catch (error) {
      panel.append(node('p', 'error-message', error.message));
    }
  }
  panel.addEventListener('toggle', load);
  return panel;
}

function imlaiPanel({text, source}) {
  return node('details', 'panel quran-source',
    node('summary', 'record-link', 'İmlâî Arapça · ' + source.title),
    node('div', 'quran-source-body',
      arabic('p', 'quran-script quran-imlai', text),
      node('p', 'muted small', '© 2007–2026 ', link(source.publisher_url, source.publisher), ' · ',
        source.source, ' 1.0.6 · ', link(source.rights_url, 'Kullanım koşulları'), ' · ',
        link('/api/islamarsivi/quran-simple', 'Özgün XML'))));
}

function evidenceLink(item) {
  return link('/api/quran/study-sources/' + encodeURIComponent(item.bundle) + '/evidence', 'Kaynak fişi', 'small');
}

function dictionaryArticle(item) {
  const source = item.publication;
  return node('article', 'quran-study-item',
    node('h3', '', 'Madde veya bölüm · ', arabic('bdi', 'quran-script', item.headword)),
    node('p', '', source.author, ' · ', source.title),
    node('p', '', link(item.url, item.locator), ' · ', evidenceLink(item)),
    item.note ? node('p', 'small', item.note) : null,
    node('p', 'muted small', source.edition),
    item.locations ? node('div', 'quran-downloads', ...item.locations.map(key =>
      link('#quran/' + key.replaceAll(':', '/'), key))) : null);
}

function formField(form, name, label, options = {}) {
  const control = options.choices ? node('select', '',
    ...options.choices.map(([key, value]) => option(key, value))) :
    node(options.multiline ? 'textarea' : 'input');
  control.name = name;
  control.required = Boolean(options.required);
  if (options.multiline) control.rows = 4;
  if (!options.choices) control.maxLength = options.max || 350;
  if (name === 'url') control.type = 'url';
  if (options.rtl) {
    control.dir = 'rtl';
    control.lang = 'ar';
  }
  form.append(node('label', '', label, control));
  return control;
}

function sourcedForm(title, configure, path, api, onSave) {
  const details = node('details', 'quran-edit', node('summary', 'record-link', title));
  const form = node('form', 'quran-form');
  configure(form);
  formField(form, 'source', 'Eser / kaynak künyesi', { required: true });
  formField(form, 'locator', 'Cilt, sayfa, madde veya pasaj', { required: true });
  formField(form, 'url', 'Kaynak bağlantısı', { max: 1500 });
  const feedback = node('p', 'muted small');
  feedback.setAttribute('role', 'status');
  const save = node('button', 'button button-primary', 'Kaydet');
  save.type = 'submit';
  form.append(node('div', 'quran-form-actions', save, feedback));
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const payload = Object.fromEntries(new FormData(form));
    save.disabled = true;
    try {
      await api(path, { method: 'POST', body: payload });
      form.reset();
      details.open = false;
      await onSave(payload);
    } catch (error) {
      feedback.textContent = error.message;
    } finally {
      save.disabled = false;
    }
  });
  details.append(form);
  return details;
}

const RELATION_LABELS = { reference: 'Kaynak göndermesi', wording: 'Lafız karşılaştırması', topic: 'Konu bağlantısı' };
const ASHUR_TAFSIR = 'https://qul.tarteel.ai/resources/tafsir/25?ayah=';
const ASHUR_DATA = 'https://huggingface.co/datasets/ShahamFarooq/quran-bil-quran-connections/tree/ce0df3cae8f4777849e89fea7b7ee3fdaa1b25e9';

function verseAddressLink(key) {
  return link('#quran/' + key.replace(':', '/'), key);
}

function studyPanel(detail, path, api) {
  const notes = node('div', 'quran-note-list');
  const candidates = node('div', 'quran-candidate-list');
  const status = node('p', 'muted small');
  status.setAttribute('role', 'status');
  const originKey = detail.surah + ':' + detail.ayah;
  const editor = sourcedForm('Çalışma veya ilişki ekle', form => {
    formField(form, 'title', 'Başlık', { required: true });
    formField(form, 'note', 'Çalışma notu', { required: true, multiline: true, max: 8000 });
    formField(form, 'target', 'Hedef âyet (sûre:âyet)', { max: 12 });
    formField(form, 'relation_kind', 'İlişki türü',
      { choices: [['', 'Âyet çalışması'], ...Object.entries(RELATION_LABELS)] });
  }, path, api, async () => {
    await load(0);
    status.textContent = 'Çalışma taslak olarak kaydedildi.';
  });

  function noteRow(row) {
    const from = row.surah + ':' + row.ayah;
    const to = row.target_surah + ':' + row.target_ayah;
    const relationship = row.relation_kind ? node('p', 'muted small', RELATION_LABELS[row.relation_kind], ' · ',
      verseAddressLink(from), ' → ', verseAddressLink(to)) : null;
    return node('article', 'quran-study-item',
      node('h3', '', row.title),
      node('span', 'badge', row.state === 'source_checked' ? 'Dijital kaynakta görüldü' : 'Taslak'),
      relationship, node('p', 'quran-study-note', row.note),
      node('p', 'muted small', row.url ? link(row.url, row.source) : row.source, ' · ', row.locator));
  }

  function candidateRow(row) {
    const from = row.origin[0];
    const to = row.target_surah + ':' + row.target_ayah;
    const outgoing = row.origin.includes(originKey);
    const sourceURL = ASHUR_TAFSIR + encodeURIComponent(from);
    const stage = outgoing && originKey !== to ? button('Çalışmaya al', () => {
      const fields = editor.querySelector('form').elements;
      fields.title.value = 'İbn Âşûr göndermesi · ' + to;
      fields.source.value = 'Muhammed Tâhir İbn Âşûr · et-Taḥrîr ve’t-tenvîr';
      fields.locator.value = 'Tefsir grubu ' + row.origin.join(', ') + ' · Veri seti satırı ' + row.dataset_line;
      fields.target.value = to;
      fields.relation_kind.value = 'reference';
      fields.url.value = sourceURL;
      editor.open = true;
      editor.scrollIntoView({ block: 'nearest' });
      fields.note.focus({ preventScroll: true });
    }) : null;
    return node('li', 'quran-candidate',
      node('div', '', verseAddressLink(from), row.origin.length > 1 ? ' (grup · ' + row.origin.length + ' âyet)' : '',
        ' → ', verseAddressLink(to)),
      node('div', 'muted small', link(sourceURL, 'Tefsir pasajı'), ' · Satır ' + row.dataset_line + ' · ' +
        row.occurrences.length + ' gönderme konumu'), stage);
  }

  const candidateList = node('ul', 'record-list');
  const more = button('Daha fazla aday', () => load(nextOffset));
  more.hidden = true;
  let nextOffset = 0;
  async function load(offset) {
    more.disabled = true;
    try {
      const result = await api(path + '?offset=' + offset);
      if (!offset) {
        notes.replaceChildren(...result.notes.map(noteRow), ...result.passages.map(item =>
          node('article', 'quran-study-item',
            node('h3', '', link('#record/' + item.id, item.title)),
            item.language === 'ar' ? arabic('p', 'quran-script quran-study-note', item.body) :
              node('p', 'quran-study-note', item.body))));
        if (!notes.childElementCount) notes.append(node('p', 'muted small', 'Bu âyete bağlı çalışma kaydı yok.'));
        candidateList.replaceChildren();
      }
      if (!offset && !result.candidates.length) candidateList.append(node('li', 'muted small', 'Gönderme adayı yok.'));
      else candidateList.append(...result.candidates.map(candidateRow));
      nextOffset = offset + result.candidates.length;
      more.hidden = !result.has_more;
    } catch (error) {
      status.textContent = error.message;
    } finally {
      more.disabled = false;
    }
  }
  const disclosure = node('details', 'quran-candidate-details',
    node('summary', 'record-link', 'İbn Âşûr gönderme adayları'),
    node('p', 'muted small', 'Âyet gruplarından çıkarılan adaylar. Her göndermenin tefsir pasajı ayrıca incelenebilir. ',
      link(ASHUR_DATA, 'Sürümlü veri seti')), candidateList, more);
  candidates.append(disclosure);
  const panel = node('section', 'panel quran-research',
    node('h2', '', 'Âyet ilişkileri ve çalışmalar'), status, notes, editor, candidates);
  void load(0);
  return panel;
}

export function renderQuranLexicon(workspace, api, query = '') {
  const input = node('input');
  input.type = 'search';
  input.maxLength = 120;
  input.required = true;
  input.placeholder = 'iman, حمد, رحمة';
  input.value = query;
  input.setAttribute('aria-label', 'Türkçe karşılık, Arapça madde veya kök');
  const search = node('button', 'button button-primary', 'Kâmusta ara');
  search.type = 'submit';
  const bar = node('form', 'quran-search', input, search);
  const entries = node('div', 'quran-meals');
  const occurrences = node('ul', 'record-list quran-occurrences');
  const results = node('section', 'panel quran-research', node('h2', '', 'Kâmus maddeleri'), entries,
    node('h2', '', 'Kur’an’da kullanımları'), occurrences);
  results.hidden = true;
  const status = node('p', 'muted small');
  status.setAttribute('role', 'status');
  let lastQuery = '';
  let epoch = 0;
  let nextOffset = 0;
  const more = button('Daha fazla kullanım', () => run(lastQuery, nextOffset));
  more.hidden = true;
  results.append(more);
  async function run(value, offset = 0) {
    const request = ++epoch;
    search.disabled = more.disabled = true;
    status.textContent = '';
    try {
      const data = await api('/api/quran/lexicon?q=' + encodeURIComponent(value) + '&offset=' + offset);
      if (request !== epoch) return;
      if (!offset) {
        entries.replaceChildren(...data.entries.map(entry => node('article', 'quran-study-item',
          node('h3', '', arabic('bdi', 'quran-script', entry.word), ' · ', entry.turkish),
          entry.root ? node('p', 'muted small', 'Kök ', arabic('bdi', 'quran-script', entry.root)) : null,
          entry.note ? node('p', '', entry.note) : null,
          node('p', 'muted small', entry.url ? link(entry.url, entry.source) : entry.source, ' · ', entry.locator))),
          ...data.articles.map(dictionaryArticle));
        if (!entries.childElementCount) entries.append(node('p', 'muted small', 'Bu arama için kâmus maddesi bulunamadı.'));
        occurrences.replaceChildren();
      }
      occurrences.append(...data.occurrences.map(row => node('li', 'quran-occurrence',
        link(verseURL(row.surah, row.ayah) + '/' + row.position, row.surah + ':' + row.ayah + ':' + row.position),
        arabic('bdi', 'quran-script', row.text), row.gloss ? node('span', '', row.gloss) : null)));
      if (!offset && !data.occurrences.length) occurrences.append(node('li', 'muted small', 'Bağlı kelime kullanımı bulunamadı.'));
      lastQuery = value;
      nextOffset = offset + data.occurrences.length;
      more.hidden = !data.has_more;
      results.hidden = false;
    } catch (error) {
      if (request === epoch) status.textContent = error.message;
    } finally {
      if (request === epoch) search.disabled = more.disabled = false;
    }
  }
  bar.addEventListener('submit', event => {
    event.preventDefault();
    const value = input.value.trim();
    if (value) void run(value);
  });
  const editor = sourcedForm('Kaynaklı madde ekle', form => {
    formField(form, 'word', 'Arapça madde başı', { required: true, rtl: true });
    formField(form, 'turkish', 'Türkçe karşılık', { required: true });
    formField(form, 'root', 'Arapça kök', { max: 30, rtl: true });
    formField(form, 'note', 'Anlam ve kullanım bağlamı', { multiline: true, max: 3000 });
  }, '/api/quran/lexicon', api, async data => {
    input.value = data.word;
    await run(data.word);
    status.textContent = 'Kâmus maddesi kaydedildi.';
  });
  workspace.replaceChildren(node('header', 'page-heading',
    node('div', '', node('h1', '', 'Türkçe–Arapça kâmus'),
      node('p', '', 'Maddeleri, kökleri ve Kur’an’daki kelime konumlarını ara.')),
    node('div', 'page-actions', link('#quran', 'Kur’an okuyucusu', 'button button-quiet'))),
  node('div', 'stack', node('section', 'panel quran-research', bar, status, editor), results,
    node('section', 'panel quran-research',
      node('h2', '', 'Sözlük ve kök kaynakları'),
      node('p', '', link('https://corpus.quran.com/download/', 'Quranic Arabic Corpus 0.4'), ' · © 2011 Kais Dukes · GNU GPL'),
      node('p', '', link('https://islamansiklopedisi.org.tr/el-mufredat--ragib', 'Râgıb el-İsfahânî · el-Müfredât')),
      node('p', '', link('https://kamus.yek.gov.tr/', 'Mütercim Âsım Efendi · el-Okyânûsü’l-basît')),
      node('p', '', link('https://qul.tarteel.ai/resources/translation/99', 'QUL · Türkçe kelime pilotu')))));
  if (query) void run(query);
}

function searchBox(api) {
  const input = node('input', '');
  input.type = 'search';
  input.required = true;
  input.maxLength = 250;
  input.placeholder = '2:255 veya Arapça metin';
  input.setAttribute('aria-label', 'Âyet adresi veya Arapça metin');
  const mode = node('select', '', option('broad', 'Harekesiz arama'), option('exact', 'Birebir arama'));
  mode.setAttribute('aria-label', 'Arama biçimi');
  const submit = node('button', 'button button-primary', 'Ara');
  submit.type = 'submit';
  const results = node('div', 'quran-search-results');
  results.hidden = true;
  results.setAttribute('aria-live', 'polite');
  const form = node('form', 'quran-search', input, mode, submit);
  let request = 0;

  async function run(query, searchMode, offset = 0) {
    const epoch = ++request;
    submit.disabled = true;
    results.hidden = false;
    if (!offset) results.replaceChildren(node('p', 'muted', 'Aranıyor…'));
    try {
      const params = new URLSearchParams({ q: query, mode: searchMode, offset, limit: 20 });
      const data = await api(`/api/quran/search?${params}`);
      if (epoch !== request) return;
      const rows = data.items.map(item => node('li', '', link(verseURL(item.surah, item.ayah), `${item.surah}:${item.ayah}`, 'record-link'),
        arabic('span', 'quran-search-ar', item.text)));
      const list = offset ? results.querySelector('ul') : node('ul', 'record-list');
      if (!offset) results.replaceChildren(list);
      results.querySelector('.quran-more')?.remove();
      if (!rows.length && !offset) results.replaceChildren(node('p', 'muted', 'Eşleşen âyet bulunamadı.'));
      else list.append(...rows);
      if (data.has_more) results.append(button('Daha fazla sonuç', () => run(query, searchMode, offset + 20), 'button button-quiet quran-more'));
    } catch (error) {
      if (epoch === request) results.replaceChildren(node('p', 'error-message', error.message));
    } finally {
      if (epoch === request) submit.disabled = false;
    }
  }
  form.addEventListener('submit', event => {
    event.preventDefault();
    const query = input.value.trim();
    if (query) run(query, mode.value);
  });
  return node('div', 'panel quran-search-panel', form, results);
}

function chapterNavigation(data, chapter) {
  const select = node('select', '', ...data.surahs.map(surah => option(surah.number,
    `${surah.number} · ${surah.transliteration} · ${surah.arabic_name}`, chapter.number === surah.number)));
  select.setAttribute('aria-label', 'Sûre seç');
  select.addEventListener('change', () => { location.hash = verseURL(select.value, 1); });
  const jump = node('input');
  jump.type = 'number';
  jump.min = 1;
  jump.max = chapter.ayah_count;
  jump.placeholder = `1–${chapter.ayah_count}`;
  jump.required = true;
  jump.setAttribute('aria-label', 'Âyet numarası');
  const go = node('button', 'button button-quiet', 'Git');
  go.type = 'submit';
  const form = node('form', 'quran-jump', jump, go);
  form.addEventListener('submit', event => {
    event.preventDefault();
    location.hash = verseURL(chapter.number, jump.value);
  });
  return node('div', 'quran-navigation', select, form);
}

function chapterList(chapter, selected) {
  const list = node('div', 'quran-verses');
  list.setAttribute('aria-label', 'Sûre metni');
  let selectedRow;
  for (const verse of [chapter.opening, ...chapter.ayat].filter(Boolean)) {
    const active = verse.ayah === selected.ayah;
    const opening = verse.ayah === null;
    const title = opening ? 'Sûre başı besmelesi' : `${chapter.surah.number}:${verse.ayah}`;
    const nav = link(verseURL(chapter.surah.number, verse.ayah), title, 'quran-verse-number');
    if (active) nav.setAttribute('aria-current', 'true');
    const row = node('article', `quran-verse${opening ? ' quran-opening' : ''}`, nav, arabic('p', 'quran-script', verse.text));
    if (active) {
      row.classList.add('quran-selected');
      selectedRow = row;
    }
    list.append(row);
  }
  requestAnimationFrame(() => scrollSelection(selectedRow, list));
  return list;
}

function coveragePanel(chapter) {
  const rows = chapter.coverage;
  if (!rows.some(row => row.linked || row.has_meal_witness)) return null;
  const sum = key => rows.reduce((total, row) => total + row[key], 0);
  return node('details', 'panel quran-source',
    node('summary', 'record-link', 'Sûrenin kaynak kapsamı'),
    node('p', '', sum('words') + ' kelimenin ' + sum('glossed') + ' konumunda Türkçe karşılık, ' +
    sum('linked') + ' konumunda sözlük veya gramer kaynağı var. ' + rows.length + ' âyetin ' +
      sum('has_meal_witness') + ' tanesi için meal baskısı kayıtlı.'),
    node('table', 'records-table', node('thead', '', node('tr', '',
      ...['Âyet', 'Türkçe karşılık', 'Sözlük / gramer', 'Meal baskısı'].map(label => node('th', '', label)))),
    node('tbody', '', ...rows.map(row => node('tr', '',
      node('td', '', link(verseURL(chapter.surah.number, row.ayah), chapter.surah.number + ':' + row.ayah)),
      node('td', '', row.glossed + '/' + row.words), node('td', '', row.linked + '/' + row.words),
      node('td', '', row.has_meal_witness ? 'Kayıtlı' : 'Açık'))))));
}

function characterTable(characters) {
  const headings = ['Konum', 'Harf sırası', 'Karakter', 'Unicode', 'Tür'];
  return node('table', 'records-table quran-characters',
    node('thead', '', node('tr', '', ...headings.map(title => node('th', '', title)))),
    node('tbody', '', ...characters.map(row => {
      const char = String.fromCodePoint(row.codepoint);
      const mark = /\p{Mark}/u.test(char);
      const glyph = row.kind === 'space' ? node('span', 'muted', 'Boşluk') : arabic('span', 'quran-script', `${mark ? '◌' : ''}${char}`);
      const code = node('code', '', `U+${row.codepoint.toString(16).toUpperCase().padStart(4, '0')}`);
      return node('tr', '', node('td', '', row.offset + 1), node('td', '', row.letter_position ?? '—'),
        node('td', '', glyph), node('td', '', code), node('td', '', kinds[row.kind] || row.kind));
    })));
}

function inspector(detail, reading, position, api, go) {
  const heading = detail.ayah ? `Âyet ${detail.surah}:${detail.ayah}` : 'Sûre başı besmelesi';
  const section = node('section', 'panel quran-inspector', node('h2', '', heading),
    node('p', 'quran-unit-counts', `${number(detail.word_count)} kelime · ${number(detail.letter_count)} harf · ${number(detail.mark_count)} hareke ve işaret`));
  section.tabIndex = -1;

  const actions = node('div', 'quran-inspector-actions');
  const feedback = node('p', 'muted small');
  feedback.setAttribute('role', 'status');
  actions.append(button('Metni kopyala', async () => {
    try { await navigator.clipboard.writeText(detail.text); feedback.textContent = 'Kaynak metni kopyalandı.'; }
    catch { feedback.textContent = 'Panoya erişilemedi. Metni okuyucudan seçip kopyalayabilirsin.'; }
  }));
  if (detail.ayah) {
    if (detail.record_id) actions.append(link(`#record/${detail.record_id}`, 'Arşiv kaydı', 'button button-quiet'));
    else {
      const attach = button('Arşiv kaydı oluştur', async () => {
        attach.disabled = true;
        try {
          const { id } = await api(`/api/quran/surahs/${detail.surah}/ayat/${detail.ayah}/archive-record`, { method: 'POST' });
          go(id);
        } catch (error) { feedback.textContent = error.message; attach.disabled = false; }
      });
      actions.append(attach);
    }
  }
  section.append(actions, feedback, node('h3', '', 'Kelime ve karakter incelemesi'));
  const words = node('div', 'quran-words');
  words.dir = 'rtl';
  const table = node('div', 'quran-character-scroll');
  table.setAttribute('aria-label', 'Karakter tablosu');
  const wordHeading = node('p', 'muted small');
  const wordDetails = node('div', 'quran-word-details');
  wordDetails.setAttribute('aria-live', 'polite');
  const controls = [];
  const glosses = new Map();
  for (const row of reading?.glosses || []) {
    if (!glosses.has(row.position)) glosses.set(row.position, []);
    glosses.get(row.position).push(row);
  }
  function choose(position, clicked) {
    for (const control of controls) control.setAttribute('aria-pressed', String(control === clicked));
    const rows = position ? detail.characters.filter(row => row.word_position === position) : detail.characters;
    wordHeading.textContent = position ? `${position}. kelime` : 'Tüm karakterler ve boşluklar';
    table.replaceChildren(characterTable(rows));
    if (!reading || !position) {
      wordDetails.replaceChildren();
      return;
    }
    const translations = glosses.get(position) || [];
    const morphology = reading.morphology.filter(row => row.position === position);
    const lexical = morphology.filter(row => row.lemma || row.root);
    wordDetails.replaceChildren(
      ...(translations.length ? translations.map(gloss => node('div', '', node('p', '', node('strong', '', gloss.text), ' · ',
        link(gloss.url, gloss.source_title, 'small')), node('p', 'muted small', gloss.source_note))) :
        [node('p', 'muted small', 'Bu kelime için Türkçe karşılık eklenmemiş.')]),
      ...lexical.map(row => node('div', 'quran-lexical-line',
        row.lemma ? node('span', '', 'Sözlük başı ', arabic('bdi', 'quran-script', row.lemma)) : null,
        row.root ? node('span', '', 'Kök ', link('#kamus/' + encodeURIComponent(row.root),
          arabic('bdi', 'quran-script', row.root))) : null)),
      morphology.length ? node('details', 'quran-morphology', node('summary', '', 'Kelime parçaları · ' + reading.morphology_source.title),
        node('p', 'muted small', '© 2011 Kais Dukes · GNU GPL · ',
          link('https://corpus.quran.com/wordbyword.jsp?chapter=' + detail.surah + '&verse=' + detail.ayah, 'Kaynak âyet')),
        node('ul', '', ...morphology.map(row => node('li', '',
          arabic('bdi', 'quran-script', row.source_form), ' ', node('code', '', row.features))))) : null,
      ...reading.dictionary_articles.filter(item => item.position === position).map(dictionaryArticle));
  }
  for (const word of detail.words) {
    const gloss = glosses.get(word.position)?.[0];
    const label = node('span', 'quran-interlinear', arabic('bdi', 'quran-script', word.text),
      gloss ? node('bdi', 'quran-interlinear-gloss', gloss.text) : null);
    const control = button(label, () => choose(word.position, control), 'quran-word');
    control.setAttribute('aria-label', word.position + '. kelime ' + word.text + (gloss ? ' · ' + gloss.text : ''));
    controls.push(control);
    words.append(control);
  }
  const all = button('Tüm karakterler', () => choose(null, all));
  controls.push(all);
  section.append(words, wordDetails, all, wordHeading, table);
  for (const item of reading?.gloss_witnesses || []) {
    section.append(node('article', 'quran-study-item quran-witness',
      node('h3', '', 'Satır arası tercüme · ', item.publication.title),
      node('p', 'small', item.publication.authors),
      node('p', 'muted small', item.publication.edition), node('p', '', link(item.url, item.locator), ' · ', evidenceLink(item)),
      item.note ? node('p', 'small', item.note) : null));
  }
  const selectedPosition = detail.words.some(word => word.position === position) ? position : 1;
  if (detail.words.length) choose(selectedPosition, controls[selectedPosition - 1]);
  else choose(null, all);
  return section;
}

export async function renderQuran(workspace, api, { surah, ayah, position, current, go }) {
  catalogRequest ||= api('/api/quran').catch(error => { catalogRequest = null; throw error; });
  const [data, chapter] = await Promise.all([catalogRequest, api(`/api/quran/surahs/${surah}`)]);
  const requested = ayah === 'opening' ? chapter.opening : chapter.ayat.find(verse => verse.ayah === ayah);
  const selected = requested || chapter.ayat[0];
  const unitPath = selected.ayah ? `ayat/${selected.ayah}` : 'opening';
  const readingPath = '/api/quran/surahs/' + surah + '/' + unitPath;
  const [detail, reading] = await Promise.all([
    api(readingPath), selected.ayah ? api(readingPath + '/reading') : null,
  ]);
  if (!current()) return;
  const { audit, manifest } = data;
  const summary = `${number(audit.counts.surahs)} sûre · ${number(audit.counts.ayahs)} âyet · ${manifest.reading} kıraati, ${manifest.transmission} rivayeti · ${manifest.numbering} sayımı`;
  const meals = reading ? mealPanel(reading) : null;
  const studies = reading ? studyPanel(detail, readingPath + '/studies', api) : null;
  const title = node('header', 'page-heading', node('div', '', node('h1', '', 'Kur’an'),
    node('p', '', summary, ' · ', link(manifest.project_url, manifest.label))),
    node('div', 'page-actions', link('#kamus', 'Türkçe–Arapça kâmus', 'button button-quiet'),
      meals ? button('Meallere git', () => showSection(meals)) : null,
      studies ? button('Âyet çalışmalarına git', () => showSection(studies)) : null,
      link('#quran-records', 'Arşiv fişleri', 'button button-quiet')));
  const inspection = inspector(detail, reading, position, api, go);
  const inspect = button('İncelemeye geç', () => showSection(inspection), 'button button-quiet quran-inspect-jump');
  const chapterPanel = node('section', 'panel quran-chapter', chapterNavigation(data, chapter.surah),
    node('div', 'quran-chapter-heading', node('h2', '', chapter.surah.transliteration), inspect, arabic('span', 'quran-script', chapter.surah.arabic_name)),
    requested ? null : node('p', 'muted small', 'İstenen konum bulunamadı. Sûrenin ilk âyeti gösteriliyor.'), chapterList(chapter, selected));
  workspace.replaceChildren(title, node('div', 'stack', searchBox(api),
    coveragePanel(chapter), node('div', 'quran-layout', chapterPanel, inspection),
    reading?.imlai ? imlaiPanel(reading.imlai) : null, meals,
    reading?.imlai ? desktopMeals(detail, api) : null, studies, readerSource(data)));
  if (position && requested) requestAnimationFrame(() => { if (current()) showSection(inspection); });
}
