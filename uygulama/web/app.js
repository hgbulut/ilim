import { renderBlueprint, renderGraph } from './graph.js';
import { openRecordForm, openCitationForm, openRelationForm, openReviewForm, openChainForm } from './forms.js?v=6';
import { renderRecord } from './detail.js?v=9';
import { renderLibrary } from './library.js?v=5';
import { renderQuran, renderQuranLexicon } from './quran.js?v=4';
import { renderUsul } from './usul.js?v=8';

const workspace = document.querySelector('#workspace');
const editor = document.querySelector('#editor-dialog');
const searchDialog = document.querySelector('#search-dialog');
const sidebar = document.querySelector('#sidebar');
const navToggle = document.querySelector('#nav-toggle');
const notification = document.querySelector('#notification');

const iconPaths = {
  research: 'M14 17a7 7 0 1 1 3-3l5 5-3 3z M7 8h6M7 11h4',
  library: 'M3 4h4v16H3z M8 4h4v16H8z M13 5l4-1 4 15-4 1z M3 8h4 M8 16h4 M16 15l4-1',
  home: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  network: 'M12 6 6 11m6-5 6 5M6 15l6 3 6-3M10 3h4v4h-4z M3 11h5v4H3z M16 11h5v4h-5z M10 18h4v4h-4z',
  work: 'M4 4h6a2 2 0 0 1 2 2v14a3 3 0 0 0-3-2H4zm16 0h-6a2 2 0 0 0-2 2v14a3 3 0 0 1 3-2h5z',
  person: 'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21v-2a5 5 0 0 1 5-5h6a5 5 0 0 1 5 5v2',
  source: 'M7 7V3h11l3 3v13h-4 M18 3v4h3 M3 7h11l3 3v11H3z M14 7v4h3 M6 14h7 M6 17h5',
  topic: 'M5 5h4v4H5z M7 9v9h5 M7 13h5 M12 11h6v4h-6z M12 17h6v4h-6z',
  term: 'M3 19 9 5l6 14 M5 15h8 M16 11h5m-2-2v10',
  passage: 'M6 3h9l4 4v14H6z M15 3v5h4 M9 12h7 M9 15h7 M9 18h4',
  quran: 'M12 2c2.6 4 5.5 5.4 6 9.2.3 3.8-2.3 7.2-6 8.8-3.7-1.6-6.3-5-6-8.8C6.5 7.4 9.4 6 12 2z M9 13h6 M12 10v6',
  hadith: 'M4 5h16v11H9l-4 4v-4H4z M8 8h3l-2 5 M14 8h3l-2 5',
  chain: 'm9 14 6-5 M9 17l-2 2a3.5 3.5 0 0 1-5-5l4-4a3.5 3.5 0 0 1 5 0m2 4a3.5 3.5 0 0 0 5 0l4-4a3.5 3.5 0 0 0-5-5l-2 2',
  references: 'M4 5h16v14H4z M4 9h16 M8 13h3 M8 16h8',
  export: 'M12 3v12m-4-4 4 4 4-4 M4 16v5h16v-5',
  plus: 'M12 5v14 M5 12h14', close: 'm6 6 12 12 M18 6 6 18',
  next: 'm9 6 6 6-6 6', external: 'M13 4h7v7 M20 4l-9 9 M17 13v7H4V7h7',
  search: 'M17 10.5a6.5 6.5 0 1 1-13 0 6.5 6.5 0 0 1 13 0Zm-2 4.7 5 5',
  shield: 'M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6z M9 12l2 2 4-4',
  menu: 'M4 6h16 M4 12h16 M4 18h16',
};

const pages = {
  usul: { title: 'Fıkıh usulü', icon: 'work' },
  arastirma: { title: 'Kaynaklı araştırma', icon: 'research' },
  kutuphane: { title: 'İslam Arşivi', icon: 'library' },
  home: { title: 'Çalışma masası', icon: 'home' },
  network: { title: 'İlişki ağı', icon: 'network' },
  work: { title: 'Eserler', icon: 'work', kinds: ['work'], description: 'Özgün başlıklar, müellif nispetleri ve esere bağlı neşirler.' },
  person: { title: 'Âlimler ve kişiler', icon: 'person', kinds: ['person'], description: 'Künye, nisbe, ad varyantları ve metinlerle belgelenen kişi ilişkileri.' },
  sources: { title: 'Kaynaklar ve neşirler', icon: 'source', kinds: ['source', 'edition', 'witness'], description: 'Akademik çalışmalar, basılı neşirler ve yazma nüsha künyeleri.' },
  topic: { title: 'Konu ağacı', icon: 'topic', kinds: ['topic'], description: 'İlim dallarını ve alt konuları aç, ilgili eser ve pasajları bağla.' },
  term: { title: 'Terimler', icon: 'term', kinds: ['term'], description: 'Terim biçimleri, anlam bağlamları ve metindeki kullanımlar.' },
  passages: { title: 'Pasajlar ve sözler', icon: 'passage', kinds: ['passage', 'statement'], description: 'Özgün ibareyi, bağlamını ve alındığı konumu birlikte izle.' },
  quran: { title: 'Kur’an', icon: 'quran' },
  kamus: { title: 'Türkçe–Arapça kâmus', icon: 'term' },
  'quran-records': { title: 'Âyet araştırma kayıtları', icon: 'quran', kinds: ['quran'], description: 'Âyetlere bağlı arşiv kayıtları, dayanaklar ve araştırma ilişkileri.' },
  hadith: { title: 'Hadis kayıtları', icon: 'hadith', kinds: ['hadith'], description: 'Kaynak eser, bâb, neşir numarası, metin ve isnat bağlantıları.' },
  chain: { title: 'Silsileler ve isnatlar', icon: 'chain', kinds: ['chain'], description: 'Metindeki sıra, her halkanın kişi kimliği ve dayanağı.' },
  references: { title: 'Kaynak incelemeleri', icon: 'references' },
};

const menu = [
  ['Çalışma alanı', ['home', 'kutuphane', 'arastirma', 'usul', 'network']],
  ['Katalog', ['work', 'person', 'sources', 'topic', 'term']],
  ['Metinler', ['passages', 'quran', 'kamus', 'hadith', 'chain']],
];

const redirect = Object.assign({}, ...Object.entries(pages).flatMap(([page, config]) =>
  (config.kinds || []).map(kind => ({ [kind]: page }))));
const iconsByKind = { edition: 'source', witness: 'source', source: 'source', statement: 'hadith' };
let meta;
let activeTab = 'overview';
let activeRecord = null;
let renderEpoch = 0;
let referenceCards;
let notificationTimer;

function element(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children.flat(Infinity).filter(child => child !== null && child !== undefined));
  return node;
}

function icon(name) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.55');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  const path = document.createElementNS(ns, 'path');
  path.setAttribute('d', iconPaths[name] || iconPaths.passage);
  svg.append(path);
  return svg;
}

function action(label, onClick, { graphic, kind = 'quiet', className = '' } = {}) {
  const button = element('button', `button button-${kind} ${className}`.trim(), graphic ? icon(graphic) : null, label);
  button.type = 'button';
  button.addEventListener('click', () => Promise.resolve().then(onClick).catch(showError));
  return button;
}

function link(href, label, className = '', graphic) {
  const anchor = element('a', className, graphic ? icon(graphic) : null, label);
  anchor.href = href;
  if (href.startsWith('https://') || href.startsWith('http://')) {
    anchor.target = '_blank';
    anchor.rel = 'noopener noreferrer';
  }
  return anchor;
}

function recordLink(item, className = 'record-link') {
  const text = element('bdi', '', item.title);
  if (item.language) text.lang = item.language;
  return link(`#record/${item.id}`, text, className, iconsByKind[item.kind] || item.kind);
}

function statusBadge(state) {
  const badge = element('span', 'badge', meta.states[state] || state);
  badge.dataset.state = state;
  return badge;
}

async function api(path, { method = 'GET', body } = {}) {
  const response = await fetch(path, { method, ...(body === undefined ? {} : {
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  }) });
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const detail = payload?.detail;
    const first = Array.isArray(detail) ? detail[0] : null;
    const field = first?.loc?.slice(1).join(' › ');
    const error = new Error(typeof detail === 'string' ? detail : field ? `Alanı kontrol edin (${field}).` : `Arşive erişilemedi (${response.status}).`);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

function searchParams({ kinds = [], q = '', limit = 40, offset = 0 } = {}) {
  return new URLSearchParams({ kinds: kinds.join(','), q, limit, offset }).toString();
}

function notify(text) {
  notification.textContent = text;
  notification.hidden = false;
  clearTimeout(notificationTimer);
  notificationTimer = setTimeout(() => { notification.hidden = true; }, 4300);
}

function showError(error) {
  notify(error.message || 'İşlem tamamlanamadı.');
}

function heading(title, description, ...actions) {
  return element('header', 'page-heading', element('div', '', element('h1', '', title), description ? element('p', '', description) : null),
    actions.length ? element('div', 'page-actions', ...actions) : null);
}

function sectionTitle(title, subtitle, side) {
  return element('div', 'section-heading', element('div', '', element('h2', '', title), subtitle ? element('p', '', subtitle) : null), side);
}

function empty(title, description, graphic = 'source', button = null) {
  return element('div', 'empty-state', icon(graphic), element('strong', '', title), element('p', '', description), button);
}

function navigateKind(kind) {
  const page = redirect[kind] || 'home';
  location.hash = pages[page].kinds?.length > 1 ? `#${page}/${kind}` : `#${page}`;
}

function navToRecord(id) {
  if (location.hash === `#record/${id}`) return draw();
  location.hash = `#record/${id}`;
}

function setNavOpen(open) {
  sidebar.dataset.open = String(open);
  navToggle.setAttribute('aria-expanded', String(open));
  navToggle.setAttribute('aria-label', open ? 'Gezintiyi kapat' : 'Gezintiyi aç');
  navToggle.replaceChildren(icon(open ? 'close' : 'menu'));
}

function navigation(current) {
  function item(id) {
    const { title, icon: graphic } = pages[id];
    const anchor = link(`#${id}`, title, 'nav-item', graphic);
    if (id === current || (current === 'quran-records' && id === 'quran')) anchor.setAttribute('aria-current', 'page');
    return anchor;
  }
  document.querySelector('#navigation').replaceChildren(...menu.map(([label, ids]) =>
    element('div', 'nav-group', element('span', 'nav-label', label), ...ids.map(item))));
  document.querySelector('#sidebar-footer').replaceChildren(item('references'),
    element('div', 'footer-state', element('span', 'status-dot'), 'Yerel arşiv · SQLite'));
}

function breadcrumbs(page, title) {
  const trail = page && title ? [link(`#${page}`, pages[page].title), icon('next')] : [];
  document.querySelector('#breadcrumbs').replaceChildren(link('#home', 'Arşiv'), icon('next'), ...trail,
    element('strong', '', title || pages[page || 'home'].title));
  document.title = `${title || pages[page || 'home'].title} · İlim`;
}

function dialogTitle(dialog, title, description) {
  const close = element('button', 'icon-button', icon('close'));
  close.type = 'button';
  close.setAttribute('aria-label', 'Kapat');
  close.addEventListener('click', () => dialog.close());
  return element('div', 'dialog-header', element('div', '', element('h2', '', title), description ? element('p', '', description) : null), close);
}

function newRecord(kinds = Object.keys(meta.kinds), parentId = null) {
  const onSaved = (record) => {
    activeTab = 'overview';
    navToRecord(record.id);
    notify('Kayıt taslak olarak oluşturuldu.');
  };
  function open(kind) {
    if (editor.open) editor.close();
    return openRecordForm(editor, api, meta, { kind, parentId, onSaved });
  }
  if (kinds.length === 1) return open(kinds[0]);
  const options = element('div', 'select-kind-grid');
  for (const kind of kinds) {
    options.append(action(meta.kinds[kind].label, () => open(kind), { graphic: iconsByKind[kind] || kind, className: 'kind-option' }));
  }
  editor.replaceChildren(element('div', 'dialog-inner', dialogTitle(editor, 'Yeni kayıt', 'Oluşturacağın kaydın türünü seç.'), element('div', 'dialog-body', options)));
  editor.showModal();
}

function drawHome(data) {
  const head = heading('Çalışma masası', 'Eserleri, müellifleri ve kaynak dayanaklarını tek arşivde izle.',
    link('/api/export', 'Dışa aktar', 'button', 'export'), action('Yeni kayıt', () => newRecord(), { kind: 'primary', graphic: 'plus' }));
  const metrics = [
    ['work', 'Eserler', data.counts.work, 'work'], ['person', 'Âlimler ve kişiler', data.counts.person, 'person'],
    ['sources', 'Kaynaklar ve neşirler', data.counts.source + data.counts.edition + data.counts.witness, 'source'],
    ['network', 'Kayıt ilişkileri', data.relation_count, 'network'],
  ];
  const metricStrip = element('div', 'metric-strip', ...metrics.map(([page, label, count, graphic]) =>
    link(`#${page}`, [element('span', 'metric-label', icon(graphic), label), element('b', '', count.toLocaleString('tr-TR'))], 'metric')));
  const blueprint = element('div', 'dashboard-blueprint');
  renderBlueprint(blueprint, navigateKind);

  const graphPanel = element('section', 'panel dashboard-graph', sectionTitle('Arşiv bağlantıları',
    'Kayıt türleri ve aralarındaki dayanak ilişkisi.', link('#network', 'Ağı aç', 'link-button', 'next')), blueprint);
  const recent = element('section', 'panel', sectionTitle('Son kayıtlar', null));
  recent.append(data.recent.length ? recordTable(data.recent) : empty('Arşiv henüz boş',
    'İlk eser, kişi veya kaynak kaydını eklediğinde burada görünecek.', 'work'));
  const workflow = element('ol', 'workflow', ...[
    ['source', 'Künyeyi aç', 'Neşir, yazma nüsha veya akademik çalışmayı kaynak olarak kaydet.'],
    ['network', 'Dayanağı bağla', 'Eser, kişi veya sözü sayfa, varak ya da sabit numaraya bağla.'],
    ['shield', 'İncelemeyi kaydet', 'Metni ve konumu kaynakta kontrol et. Kararı gerekçesiyle sakla.'],
  ].map(([graphic, title, body]) => element('li', '', element('span', 'workflow-icon', icon(graphic)),
    element('div', '', element('strong', '', title), element('p', '', body)))));
  const workflowPanel = element('section', 'panel', sectionTitle('Kayıt akışı'), workflow);
  const sourcePanel = element('section', 'panel reference-entry', element('h2', '', 'Kaynak incelemeleri'),
    element('p', '', 'Dış veri depoları, başvuru kaynakları ve Kur’an arayüzlerinin erişim ve kullanım notları.'),
    link('#references', 'İnceleme listesini aç', 'link-button', 'next'));
  workspace.replaceChildren(head, metricStrip, element('div', 'dashboard-grid',
    element('div', 'stack', graphPanel, recent), element('aside', 'stack reading-rail', workflowPanel, sourcePanel)));
}

function recordTable(items) {
  const head = element('tr', '', element('th', '', 'Kayıt'), element('th', 'table-kind', 'Tür'), element('th', '', 'İnceleme'));
  const rows = items.map(item => element('tr', '', element('td', '', recordLink(item, 'table-title'),
    element('span', 'table-subtitle', item.identifier || `#${item.id}`)),
  element('td', 'table-kind', meta.kinds[item.kind].label), element('td', '', statusBadge(item.effective_state))));
  return element('table', 'records-table', element('thead', '', head), element('tbody', '', ...rows));
}

function topicTree(items) {
  const ids = new Set(items.map(item => item.id));
  const grouped = new Map();
  for (const item of items) {
    const parent = ids.has(item.parent_id) ? item.parent_id : null;
    if (!grouped.has(parent)) grouped.set(parent, []);
    grouped.get(parent).push(item);
  }
  function branch(parent) {
    return element('ul', 'topic-tree', ...(grouped.get(parent) || []).map(item => {
      const childList = grouped.has(item.id) ? branch(item.id) : null;
      const add = element('button', 'icon-button button-quiet', icon('plus'));
      add.type = 'button';
      add.setAttribute('aria-label', `${item.title} altına konu ekle`);
      add.addEventListener('click', () => newRecord(['topic'], item.id).catch(showError));
      return element('li', '', element('div', 'topic-row', recordLink(item), statusBadge(item.effective_state), add), childList);
    }));
  }
  return branch(null);
}

function searchInput(placeholder) {
  const input = element('input');
  input.type = 'search';
  input.maxLength = 250;
  input.placeholder = placeholder;
  input.setAttribute('aria-label', placeholder);
  return { input, slot: element('div', 'list-search', icon('search'), input) };
}

function catalogTabs(page, kind) {
  const kinds = pages[page].kinds;
  if (kinds.length < 2) return null;
  return element('nav', 'record-tabs', ...['', ...kinds].map(key => {
    const anchor = link(`#${page}${key ? `/${key}` : ''}`, key ? meta.kinds[key].plural : 'Tümü', 'tab');
    if (key === kind) anchor.setAttribute('aria-current', 'page');
    return anchor;
  }));
}

function drawCatalog(page, kind, epoch) {
  const config = pages[page];
  const kinds = config.kinds.includes(kind) ? [kind] : config.kinds;
  const isTopic = page === 'topic';
  const label = isTopic ? 'Yeni konu' : kinds.length === 1 ? `Yeni ${meta.kinds[kinds[0]].label.toLocaleLowerCase('tr-TR')}` : 'Yeni kayıt';
  const add = () => newRecord(kinds);
  const { input, slot } = searchInput(isTopic ? 'Konu ağacında ara' : 'Ad, başlık veya tanımlayıcıyla ara');
  const results = element('div');
  const live = element('span', 'muted small');
  live.setAttribute('aria-live', 'polite');
  const panel = element('section', `panel ${isTopic ? '' : 'catalog-panel'}`, element('div', 'catalog-tools', slot, live), results);
  const later = element('div', 'load-more');
  panel.append(later);
  const tabs = catalogTabs(page, kind);
  const actions = page === 'quran-records' ? [link('#quran', 'Kur’an okuyucusu', 'button', 'quran')] : [];
  workspace.replaceChildren(heading(config.title, config.description, ...actions, action(label, add, { kind: 'primary', graphic: 'plus' })), ...tabs ? [tabs] : [], panel);
  let items = [];
  let generation = 0;
  let timer;

  async function refresh(append = false) {
    const current = ++generation;
    const query = input.value.trim();
    if (!append) results.replaceChildren(element('p', 'loading-message', 'Kayıtlar yükleniyor…'));
    try {
      const data = await api(`/api/records?${searchParams({ kinds, q: query, limit: isTopic ? 100 : 40, offset: append ? items.length : 0 })}`);
      if (current !== generation || epoch !== renderEpoch) return;
      items = append ? [...items, ...data.items] : data.items;
      const blank = query ? empty('Eşleşen kayıt bulunamadı', 'Adı, alternatif yazımı veya tanımlayıcıyı yeniden dene.', 'search') :
        empty('Henüz kayıt yok', 'Bu bölümdeki kayıtlar sen ekledikçe görünecek.', config.icon, action(label, add, { graphic: 'plus' }));
      results.replaceChildren(items.length ? (isTopic && !query ? topicTree(items) : recordTable(items)) : blank);
      live.textContent = `${items.length.toLocaleString('tr-TR')} kayıt${data.has_more ? ' gösteriliyor' : ''}`;
      later.replaceChildren(data.has_more ? action('Daha fazla kayıt', () => refresh(true)) : '');
      later.hidden = !data.has_more;
    } catch (error) {
      if (current === generation && epoch === renderEpoch) results.replaceChildren(element('p', 'error-message', error.message));
    }
  }
  input.addEventListener('input', () => { clearTimeout(timer); generation += 1; timer = setTimeout(refresh, 170); });
  return refresh();
}

function attachSearch(input, result, { initial = false, onSelect } = {}) {
  let timer;
  let generation = 0;
  async function refresh() {
    const query = input.value.trim();
    const current = ++generation;
    if (!query && !initial) {
      result.replaceChildren(element('p', 'empty-inline', 'Eser, kişi, konu, terim veya metin adı yaz.'));
      return;
    }
    try {
      const { items } = await api(`/api/records?${searchParams({ q: query, limit: 14 })}`);
      if (current !== generation) return;
      const rows = items.map(item => {
        const anchor = link(`#record/${item.id}`, [element('bdi', '', item.title), element('span', 'badge', meta.kinds[item.kind].label)], 'search-result');
        anchor.addEventListener('click', event => {
          event.preventDefault();
          Promise.resolve(onSelect(item)).catch(showError);
        });
        return anchor;
      });
      result.replaceChildren(...(rows.length ? rows : [element('p', 'empty-inline', query ? 'Eşleşen kayıt bulunamadı.' : 'Arşivde henüz kayıt yok.')]));
    } catch (error) {
      if (current === generation) result.replaceChildren(element('p', 'error-message', error.message));
    }
  }
  input.addEventListener('input', () => { generation += 1; clearTimeout(timer); timer = setTimeout(refresh, 170); });
  return refresh();
}

function openSearch() {
  if (searchDialog.open || editor.open || !meta) return;
  const { input, slot } = searchInput('Arşivde ara');
  const results = element('div', 'search-result-list');
  results.setAttribute('aria-live', 'polite');
  searchDialog.replaceChildren(element('div', 'dialog-inner', dialogTitle(searchDialog, 'Arşivde ara'), element('div', 'dialog-body', slot, results)));
  searchDialog.showModal();
  input.focus();
  attachSearch(input, results, { onSelect: item => { searchDialog.close(); navToRecord(item.id); } });
}

function drawNetwork(id, epoch) {
  const { input, slot } = searchInput('Ağın merkezine bir kayıt seç');
  const results = element('div', 'search-result-list');
  const content = element('div', 'stack');
  const query = element('section', 'panel', sectionTitle('Kayıt seçimi', 'Bir eseri, kişiyi, konuyu veya başka bir kaydı ara.'), slot, results);
  workspace.replaceChildren(heading('İlişki ağı', 'Seçili kaydın doğrudan bağlantılarını ve dayanaklarını incele.'), element('div', 'dashboard-grid', content, query));
  attachSearch(input, results, { initial: true, onSelect: item => { location.hash = `#network/${item.id}`; } });
  if (!id) {
    const blueprint = element('div');
    renderBlueprint(blueprint, navigateKind);
    content.append(element('section', 'panel', sectionTitle('Kayıt türleri'), blueprint));
    return;
  }
  content.append(element('p', 'loading-message', 'Bağlantılar açılıyor…'));
  return api(`/api/records/${id}/graph`).then(graph => {
    if (epoch !== renderEpoch) return;
    const surface = element('div');
    renderGraph(surface, graph, next => { location.hash = `#network/${next}`; });
    content.replaceChildren(element('section', 'panel', sectionTitle(graph.record.title, null,
      link(`#record/${id}`, 'Kaydı aç', 'link-button', 'next')), surface));
  });
}

function collectionTable(data) {
  const statuses = {
    matched: 'Metin ve dipnot eşleşti', different: 'Metin veya dipnot farkı var',
    invalid: 'Yayıncı dosyası doğrulanamadı', uncompared: 'Karşılaştırma bekliyor',
    rights_pending: 'Kullanım koşulları incelemede', permission_pending: 'Toplu aktarım izni bekliyor',
  };
  const stages = { draft: 'İnceleme bekliyor', review: 'İncelemede', verified: 'Kaynakla kontrol edildi', disputed: 'İhtilaflı' };
  const entries = [];
  for (const item of data.meals) {
    const url = '/api/islamarsivi/meal/' + item.id;
    if (item.package_file) entries.push({ item, kind: 'Yerel paket', version: data.version, key: 'paket-' + item.id,
      files: [link(url + '/package', 'Özgün JSON.gz')] });
    if (item.file) entries.push({ item, kind: 'Yayıncı kopyası', version: item.publisher_version,
      key: 'yayin-' + item.id + '-' + item.publisher_sha256.slice(0, 16),
      files: [link(url, 'Yayıncı CSV’si')] });
  }
  entries.push({ item: data.simple, kind: 'Yerel paket', version: 'Tanzil 1.1', key: 'paket-tanzil-simple',
    files: [link('/api/islamarsivi/quran-simple', 'Özgün XML')] });
  for (const item of data.other) {
    const url = '/api/islamarsivi/veri/' + item.id;
    entries.push({ item, kind: 'Yerel paket', version: data.version, key: 'paket-' + item.id,
      files: [link(url, item.variable ? 'Özgün dosya' : 'ZIP'),
        ...(item.variable ? [' · ', link(url + '?format=json', 'JSON veri')] : [])] });
  }
  for (const item of data.remote) {
    entries.push({ item, kind: 'Uzak koleksiyon', version: '—', key: 'paket-' + item.id,
      files: [link(item.url, 'Yayıncı kapsamı')] });
  }

  function filter(label, choices) {
    const select = element('select', '', ...choices.map(([value, text]) => {
      const option = element('option', '', text);
      option.value = value;
      return option;
    }));
    return [select, element('label', 'field', element('span', '', label), select)];
  }
  const [category, categoryField] = filter('İçerik sınıfı', [['', 'Tüm sınıflar'],
    ...[...new Set(entries.map(row => row.item.category))].map(value => [value, value])]);
  const [kind, kindField] = filter('Kopya türü', [['', 'Tüm kopyalar'],
    ...['Yerel paket', 'Yayıncı kopyası', 'Uzak koleksiyon'].map(value => [value, value])]);
  const [stage, stageField] = filter('İnceleme durumu', [['', 'Tüm durumlar'], ...Object.entries(stages)]);
  const rows = element('tbody');
  const count = element('p', 'muted small');
  count.setAttribute('role', 'status');
  function renderRows() {
    const selection = entries.filter(row => (!category.value || row.item.category === category.value)
      && (!kind.value || row.kind === kind.value) && (!stage.value || data.reviews[row.key]?.state === stage.value));
    count.textContent = selection.length + ' inceleme kaydı gösteriliyor.';
    rows.replaceChildren(...selection.map(({item, kind, version, key, files}) => {
      const review = data.reviews[key];
      const notes = item.exact_texts !== undefined
        ? 'Metin ' + item.exact_texts + '/' + item.ayat + ' · Dipnot ' + item.exact_footnotes + '/' + item.ayat
        : item.description || (item.count ? item.count.toLocaleString('tr-TR') + ' birim' : '');
      return element('tr', '',
        element('td', '', review ? link('#record/' + review.id, item.title, 'collection-record') : item.title,
          element('div', 'muted small', kind)),
        element('td', '', item.category, item.language_name ? ' · ' + item.language_name : ''),
        element('td', '', version),
        element('td', '', statuses[item.status] || '—', notes ? element('div', 'muted small', notes) : null),
        element('td', '', review ? stages[review.state] : '—'),
        element('td', '', ...files));
    }));
  }
  for (const select of [category, kind, stage]) select.addEventListener('change', renderRows);
  renderRows();
  return element('div', 'quran-source-body',
    element('p', '', data.source, ' ', data.version, ' · ', data.meals.filter(item => item.package_file).length,
      ' özgün paket meali · ', data.meals.filter(item => item.file).length, ' yayıncı sürümü'),
    element('p', '', link(data.rights_url, 'İslam Arşivi koşulları'), ' · ',
      link(data.quranenc_url, 'QuranEnc yayın dizini ve koşulları'), ' · ',
      link(data.simple.rights_url, 'Tanzil koşulları'), ' · ', link('/api/islamarsivi', 'JSON envanteri'), ' · ',
      link('/api/islamarsivi/notes/fatiha-1-7', 'Özgün Fâtiha notu')),
    element('div', 'collection-filters', categoryField, kindField, stageField),
    count, element('div', 'table-wrap', element('table', 'records-table collection-table',
      element('thead', '', element('tr', '', ...['İçerik', 'Sınıf ve dil', 'Sürüm', 'Karşılaştırma ve erişim', 'İnceleme', 'Dosya']
        .map(label => element('th', '', label)))), rows)));
}

async function drawReferences(epoch, section) {
  referenceCards ||= api('/static/reference-sources.json').catch(error => { referenceCards = null; throw error; });
  const items = await referenceCards;
  if (epoch !== renderEpoch) return;
  const reports = {
    'Veri depoları': 'veri-depolari', 'Başvuru kaynakları': 'basvuru-kaynaklari', 'Kur’an arayüzleri': 'kuran-arayuzleri',
    'Masaüstü kütüphaneler': 'islam-arsivi-kutuphanesi',
  };
  const panels = [...new Set(items.map(item => item.group))].map(group => {
    const rows = items.filter(item => item.group === group).map(item => element('article', 'reference-row',
      element('div', '', element('h3', '', link(item.url, item.title)), element('span', 'badge', item.role)),
      element('div', '', element('p', '', item.observation), element('p', 'muted', item.limit))));
    const report = reports[group] ? link(`/api/reference-notes/${reports[group]}`, 'Ayrıntılı inceleme', 'link-button', 'next') : null;
    if (report) report.target = '_blank';
    return element('section', 'panel', sectionTitle(group, null, report), element('div', 'reference-list', ...rows));
  });
  const packagePanel = element('details', 'panel quran-source');
  packagePanel.append(element('summary', 'record-link', 'IslamArsiviKutuphanesi · Koleksiyon ve inceleme'));
  packagePanel.addEventListener('toggle', async function loadPackage() {
    if (!packagePanel.open) return;
    packagePanel.removeEventListener('toggle', loadPackage);
    try {
      packagePanel.append(collectionTable(await api('/api/islamarsivi')));
    } catch (error) {
      packagePanel.append(element('p', 'error-message', error.message));
    }
  });
  panels.unshift(packagePanel);
  workspace.replaceChildren(heading('Kaynak incelemeleri', 'Dış bağlantılar ve değerlendirme notları. Arşiv kataloğuna kabul ayrı bir işlemdir.'), element('div', 'stack', ...panels));
  if (section === 'islamarsivi') packagePanel.open = true;
}

function showRecord(detail) {
  const record = detail.record;
  function onSaved(message, tab = activeTab) {
    return () => { activeTab = tab; draw(); notify(message); };
  }
  renderRecord(workspace, detail, {
    meta, api, go: navToRecord, tab: activeTab,
    setTab(tab) { activeTab = tab; showRecord(detail); },
    edit: () => openRecordForm(editor, api, meta, { record, kind: record.kind, onSaved: onSaved('Kayıt güncellendi.') }).catch(showError),
    review: () => openReviewForm(editor, api, meta, detail, onSaved('İnceleme kaydedildi.')).catch(showError),
    cite: () => openCitationForm(editor, api, detail, onSaved('Dayanak eklendi.', 'citations')).catch(showError),
    relate: relation => openRelationForm(editor, api, meta, detail, { relation, onSaved: onSaved('İlişki kaydedildi.', 'relations') }).catch(showError),
    chain: () => openChainForm(editor, api, detail, onSaved('Silsile halkaları kaydedildi.', 'chain')).catch(showError),
  });
}

async function draw() {
  const epoch = ++renderEpoch;
  const [rawPage, parameter = '', selection = '', word = ''] = location.hash.slice(1).split('/');
  const page = rawPage === 'record' || Object.hasOwn(pages, rawPage) ? rawPage : 'home';
  const id = /^[1-9]\d{0,14}$/.test(parameter) ? Number(parameter) : null;
  setNavOpen(false);
  if (page !== 'record') {
    activeRecord = null;
    navigation(page);
    breadcrumbs(page);
  }
  workspace.replaceChildren(element('p', 'loading-message', 'Arşiv açılıyor…'));
  try {
    if (page === 'record') {
      if (!id) throw new Error('Kayıt adresi geçersiz.');
      if (id !== activeRecord) activeTab = 'overview';
      const detail = await api(`/api/records/${id}`);
      if (epoch !== renderEpoch) return;
      activeRecord = id;
      const ownerPage = redirect[detail.record.kind];
      navigation(ownerPage);
      breadcrumbs(ownerPage, detail.record.title);
      showRecord(detail);
    } else if (page === 'home') {
      const data = await api('/api/overview');
      if (epoch === renderEpoch) drawHome(data);
    } else if (page === 'kutuphane' || page === 'arastirma') {
      await renderLibrary(workspace, { api, element, action, heading, link, icon, notify, statusBadge, meta,
        editor, showError, research: page === 'arastirma', parameter, current: () => epoch === renderEpoch });
    } else if (page === 'quran') {
      const ayah = selection === 'opening' ? selection : (Number(selection) || 1);
      await renderQuran(workspace, api, { surah: id || 1, ayah, position: Number(word),
        current: () => epoch === renderEpoch, go: navToRecord });
    } else if (page === 'usul') {
      const data = await api('/api/usul');
      // Older sessions can still hold the edition that predates the guide.
      if (parameter === 'ders' && !data.dil_rehberi) {
        const [guide, changes] = await Promise.all([api('/static/dil-rehberi.json'), api('/static/dil-duzeltmeleri.json')]);
        data.dil_rehberi = guide;
        for (const change of changes) {
          const lesson = data.dersler.find(l => l.id === change.ders && l.okuma.pasaj === change.pasaj);
          const note = change.alan === 'gerekce' ? lesson?.dil_calismasi.gerekce
            : lesson?.cozumleme.kelimeler.find(w => w.yuzey === change.kelime)?.sarf;
          if (note && note.tr === change.once) note.tr = change.sonra;
        }
      }
      if (epoch === renderEpoch) renderUsul(workspace, data, { element, action, link, icon, parameter, selection, school: word });
    } else if (page === 'kamus') renderQuranLexicon(workspace, api, decodeURIComponent(parameter));
    else if (page === 'network') await drawNetwork(id, epoch);
    else if (page === 'references') await drawReferences(epoch, parameter);
    else await drawCatalog(page, parameter, epoch);
  } catch (error) {
    if (epoch === renderEpoch) workspace.replaceChildren(heading('Arşiv kaydı açılamadı', error.message,
      link('#home', 'Çalışma masası', 'button')));
  }
}

document.querySelector('.search-icon').append(icon('search'));
document.querySelector('#global-search').addEventListener('click', openSearch);
document.querySelector('.skip-link').addEventListener('click', event => { event.preventDefault(); workspace.focus(); });
navToggle.addEventListener('click', () => setNavOpen(sidebar.dataset.open !== 'true'));
document.addEventListener('keydown', event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    openSearch();
  }
  if (event.key === 'Escape' && sidebar.dataset.open === 'true') setNavOpen(false);
});
window.addEventListener('hashchange', () => { if (meta) draw(); });

try {
  meta = await api('/api/meta');
  await draw();
} catch (error) {
  workspace.replaceChildren(heading('Arşive bağlanılamadı', error.message));
}
