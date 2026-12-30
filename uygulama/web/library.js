import { dialogForm, input, select, valuesOf, recordPicker, openReviewForm, openRecordForm } from './forms.js?v=6';
import { renderResearch } from './research.js?v=3';

const library = 'https://islamarsivi.com/kutuphane/';
const post = (api, path, body) => api('/api/library/' + path, {method: 'POST', body});
const choices = list => list.map(item => [item, item]);
const compact = (...values) => values.filter(Boolean).join(' · ');

export async function renderLibrary(workspace, ctx) {
  const {api, element: el, action, heading, link, icon, notify, statusBadge, meta, editor, showError, current} = ctx;
  const config = await api('/api/library');
  if (!current()) return;
  const webview = window.chrome?.webview;
  if (webview) document.body.classList.add('reading-desk');
  const root = el('div', 'library');
  const launch = (view, label, graphic) => {
    const button = action(label, async () => {
      button.disabled = true;
      try {
        const result = await post(api, 'open/' + view, {});
        notify(result.running ? 'Okuma masası zaten açık.' :
          view === 'reader' ? 'Yalıtılmış okuyucuya açılış isteği gönderildi.' : 'Okuma masası açılıyor.');
      } finally { button.disabled = false; }
    }, {kind: view === 'reader' ? 'primary' : 'default', graphic});
    return button;
  };
  const access = config.desktop ? launch('reader', 'Tüm kitaplar', 'library') :
    link('https://islamarsivi.com/masaustu-kutuphane/', 'Masaüstü kütüphanesi', 'button button-primary', 'external');
  const head = heading(webview ? 'Araştırma defteri' : 'İslam Arşivi', null,
    config.desk && !webview ? launch('desk', 'Okuma masası', 'work') : null, access);
  const shortcuts = el('nav', 'library-links',
    link('#arastirma', 'Kaynaklı araştırma', 'record-link', 'research'),
    link(library + '?tab=kitaplar', 'Web kataloğu', 'record-link', 'work'),
    link(library + '?tab=muellifler', 'Müellifler', 'record-link', 'person'),
    link(library + 'ara/', 'Tam metin ara', 'record-link', 'search'),
    link('#references/islamarsivi', 'Paket envanteri', 'record-link', 'references'));
  shortcuts.setAttribute('aria-label', 'Kitaplık bağlantıları');
  const hint = config.desktop ? 'Tüm kitaplar, yalıtılmış masaüstü okuyucusunda açılır. Şîa kaynakları okuyucuda ayrıca seçilir.' :
    'Bu bilgisayarda yalıtılmış okuyucu bulunamadı. Web kataloğu masaüstü koleksiyonunun bir bölümünü içerir.';
  const info = el('details', 'library-help', el('summary', '', 'Erişim ve aktarım'),
    el('p', '', 'Okuma masasında kitap ve notlar yan yana açılır. Seçtiğiniz metni sağ tıklayıp “İlim’e alıntı ekle” ile aktarabilirsiniz.'),
    el('p', '', hint), el('p', '', 'Defter’de notu Markdown olarak yalıtılmış masaüstüne kaydedin. Ardından “Defterden al” ile seçin. Geçici alandaki notları İlim’e aktarmadan kutuyu temizlemeyin.'),
    link('https://islamarsivi.com/masaustu-kutuphane/', 'Resmî okuyucu ve kapsam', 'record-link', 'external'));
  const count = el('p', 'muted');
  const create = action('Yeni not', () => editNote(), {graphic: 'plus', kind: 'primary'});
  const load = action('Defterden al', () => importNote(), {graphic: 'source', kind: 'default'});
  const title = el('div', 'library-title', el('div', '', el('h2', '', webview ? 'Notlarım' : 'Araştırma notları'), count),
    el('div', 'page-actions', load, create));
  const filters = el('div', 'library-filters');
  const search = el('input');
  search.type = 'search';
  search.maxLength = 250;
  search.placeholder = 'Eser, müellif, konu veya metin ara';
  search.setAttribute('aria-label', 'Araştırma notlarında ara');
  filters.append(el('label', 'list-search', icon('search'), search));
  const state = select(filters, 'Durum', [['','Tüm durumlar'], ['pending', 'İnceleme bekleyenler'], ...Object.entries(meta.states)]);
  const discipline = select(filters, 'İlim dalı', [['','Tüm ilim dalları'], ...choices(config.disciplines)]);
  const list = el('div', 'library-list');
  const preview = el('article', 'library-preview');
  const contents = el('div', 'library-contents', list, preview);
  const panel = el('section', 'panel library-panel', title, filters, contents);
  if (ctx.research) {
    root.append(heading('Kaynaklı araştırma', null, link('#kutuphane','Araştırma notları','button','passage')));
  } else if (webview) root.append(head, el('div','library-links',link('#arastirma','Kaynaklı araştırma','record-link','research')), info, panel);
  else root.append(head, el('div', 'library-access', shortcuts, info), panel);
  workspace.replaceChildren(root);
  let offset = 0, active = null, ticket = 0, searchTimer;
  const limit = 15;
  const text = (tag, value, className) => {
    const node = el(tag, className, value);
    node.dir = 'auto';
    return node;
  };
  function inspect(item) {
    active = item.id;
    for (const node of list.querySelectorAll('[data-id]')) {
      node.setAttribute('aria-pressed', String(Number(node.dataset.id) === item.id));
    }
    const facts = el('dl', 'library-facts');
    const fact = (name, value) => {
      if (value) facts.append(el('dt', '', name), el('dd', '', value));
    };
    fact('Eser', item.book && text('bdi', item.book));
    fact('Müellif', item.author && text('bdi', item.author));
    fact('Baskı', item.printing && text('bdi', item.printing));
    fact('Konum', compact(item.volume && 'Cilt ' + item.volume, item.page && 's. ' + item.page, item.locator));
    fact('Dijital konum',compact(item.library_page && 'Kütüphane s. ' + item.library_page, item.pdf_page && 'PDF s. ' + item.pdf_page));
    fact('Konu', item.topic);
    if (item.verses.length) fact('Âyet', el('div', 'page-actions', ...item.verses.map(v => link('#record/' + v.id, v.title))));
    fact('Kaynak', link('#record/' + item.origin_id, item.origin_title));
    const links = el('div', 'library-links',
      item.book_url ? link(item.book_url, 'Kitabı aç', 'record-link', 'external') : null,
      item.page_url ? link(item.page_url, 'Matbu sayfa', 'record-link', 'external') : null,
      item.edition_id ? link('#record/' + item.edition_id, 'Neşir', 'record-link', 'source') : null);
    const absent = [['author','müellif'], ['printing','baskı'], ['volume','cilt'], ['page','sayfa']]
      .filter(([key]) => !item[key]).map(([, name]) => name);
    const check = action('İncele', async () => {
      const detail = await api('/api/records/' + item.id);
      await openReviewForm(editor, api, meta, detail, () => refresh());
    }, {kind:'default', graphic:'shield'});
    const change = action('Düzenle', async () => {
      const {record} = await api('/api/records/' + item.id);
      await openRecordForm(editor, api, meta, {record, kind:'passage', onSaved: () => refresh()});
    });
    preview.replaceChildren(...[
      el('div', 'library-meta', el('strong', '', item.discipline), statusBadge(item.state)),
      text('h3', item.title),
      item.quotation ? text('blockquote', item.quotation) : null,
      facts, links,
      absent.length ? el('p', 'library-warning', 'Eksik künye alanları · ' + absent.join(', ')) : null,
      item.current ? null : el('p', 'library-warning', 'Kayıt veya kaynak değişti. Dayanakları yeniden inceleyin.'),
      item.comment ? el('details', 'library-comment', el('summary', '', 'Not ve aktarım bilgisi'), text('p', item.comment)) : null,
      el('div', 'page-actions library-actions', link('#record/' + item.id, 'Kaydı aç', 'button button-primary', 'passage'), check, change)
    ].filter(Boolean));
  }
  async function refresh(reset = false) {
    if (reset) offset = 0;
    const request = ++ticket;
    const params = new URLSearchParams({q:search.value, state:state.value, discipline:discipline.value, offset, limit});
    const result = await api('/api/library/notes?' + params);
    if (!current() || request !== ticket) return;
    count.textContent = result.total + ' not · ' + result.pending + ' inceleme bekliyor';
    if (!result.items.length && offset) return refresh(true);
    list.replaceChildren();
    preview.hidden = !result.items.length;
    if (preview.hidden) {
      list.append(el('p', 'muted', result.total ? 'Bu ölçütlerle eşleşen not yok.' : 'İlk notu elle yazabilir veya Defter’den alabilirsiniz.'));
      if (result.total) list.append(action('Filtreleri temizle', () => clearFilters()));
      return;
    }
    for (const item of result.items) {
      const row = el('button', 'library-entry', text('strong', item.title),
        text('span', compact(item.author, item.page && 's. ' + item.page) || item.book),
        el('span', 'library-meta', item.discipline, statusBadge(item.state)));
      row.dataset.id = item.id;
      row.type = 'button';
      row.addEventListener('click', () => { inspect(item); if (contents.clientWidth < 710) preview.scrollIntoView({block:'nearest'}); });
      list.append(row);
    }
    if (result.matches > limit) {
      const page = step => { offset += step; return refresh(); };
      list.append(el('div', 'page-actions', offset ? action('Önceki', () => page(-limit)) : null,
        (offset + 1) + '–' + (offset + result.items.length) + ' / ' + result.matches,
        offset + limit < result.matches ? action('Sonraki', () => page(limit)) : null));
    }
    inspect(result.items.find(x => x.id === active) || result.items[0]);
  }
  function clearFilters() {
    search.value = state.value = discipline.value = '';
    return refresh(true);
  }
  for (const field of [state, discipline]) field.onchange = () => refresh(true).catch(showError);
  search.oninput = () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => refresh(true).catch(showError), 180);
  };

  function importNote() {
    const form = dialogForm(editor, 'Defterden al', doc => editNote(doc), 'Önizle');
    const {body} = form;
    body.append(el('p', 'field-note form-wide', 'İslam Arşivi’nde Markdown olarak dışa aktardığınız notu seçin veya yapıştırın. Kaydetmeden önce alıntı ve künyeyi göreceksiniz.'));
    const files = el('div', 'form-wide library-inbox');
    const browse = async () => {
      const exported = await api('/api/library/inbox');
      if (!body.isConnected) return;
      files.replaceChildren(el('strong', '', 'Yalıtılmış masaüstü'), action('Yenile', browse));
      if (!exported.length) files.append(el('p', 'field-note', 'Bu alanda henüz Markdown çıktısı yok.'));
      for (const doc of exported) files.append(action(doc.name, async () => {
        const {markdown, name} = await api('/api/library/inbox/' + doc.key);
        fill(markdown, name);
      }, {graphic:'passage'}));
    };
    if (config.desktop) body.append(files);
    const file = input(body, 'Bilgisayardan seç', '', {type:'file', wide:true});
    file.accept = '.md,.markdown,.txt';
    const raw = input(body, 'Markdown metni', '', {wide:true, type:'textarea', rows:7, maxLength:100000, required:true});
    let original, filename;
    function fill(value, name) {
      if (value.length > 100000) throw new Error('Not 100.000 karakteri aşıyor.');
      raw.setCustomValidity('');
      raw.value = value;
      original = value;
      filename = name;
    }
    raw.oninput = () => { original = filename = undefined; file.value = ''; };
    file.onchange = async () => {
      const selected = file.files[0];
      if (!selected) return;
      try {
        if (selected.size > 400000) throw new Error('Dosya çok büyük.');
        fill(new TextDecoder('utf-8', {fatal:true,ignoreBOM:true}).decode(await selected.arrayBuffer()), selected.name);
      } catch (error) {
        raw.value = '';
        raw.oninput();
        raw.setCustomValidity('100.000 karakteri aşmayan bir UTF-8 metin seçin.');
        raw.reportValidity();
      }
    };
    raw.addEventListener('input', () => raw.setCustomValidity(''));
    form.show(async () => {
      const markdown = original ?? raw.value;
      const quotes = await post(api, 'preview', {markdown});
      return {quotes, markdown, filename};
    });
    if (config.desktop) browse().catch(showError);
  }

  let activeControls;
  function fillBook(controls, doc) {
    const match = doc.title?.match(/^(.+) — (.+) \| İslam Arşivi$/u);
    if (match && !controls.book.value && !controls.author.value) {
      controls.book.value = match[1];
      controls.author.value = match[2];
    }
    controls.book_url.value = doc.url;
    controls.book_url.dataset.catalogTitle = doc.title;
    if (doc.selection) controls.quotation.value = doc.selection;
  }
  function editNote(doc = {}) {
    const {quotes, markdown, filename, url} = doc;
    const form = dialogForm(editor, quotes ? 'Alıntı ve künye kontrolü' : 'Yeni araştırma notu', async result => {
      active = result.id;
      if (!ctx.research) await clearFilters();
      else {
        const saved = root.querySelector('.research-saved');
        saved.replaceChildren(link('#record/' + result.id,'Kaydı aç · #' + result.id,'record-link','passage'));
      }
      notify(result.duplicate ? 'Bu not daha önce kaydedildi. Kayıt #' + result.id : 'Not inceleme kuyruğuna eklendi.');
    }, 'İncelemeye ekle');
    const {body} = form;
    const controls = {};
    const add = (key, label, options = {}) => controls[key] = input(body, label, '', options);
    const wide = {wide:true};
    if (!doc.result_id) body.append(el('p', 'field-note form-wide', 'Kaynak · IslamArsiviKutuphanesi. Bilinmeyen künye alanlarını boş bırakın.'));
    let index;
    if (quotes?.length > 1) index = select(body, 'Bu dosyadan alınacak alıntı',
      quotes.map((x,i) => [String(i), (i+1) + ' · ' + x.quotation.slice(0,55)]), '0', wide);
    add('title', 'Not başlığı *', {...wide, required:true});
    add('quotation', 'Özgün alıntı', {...wide, type:'textarea', maxLength:8000, rows:3});
    const attribution = el('p', 'field-note form-wide');
    if (quotes) body.append(attribution);
    add('book', 'Eser *', {required:true});
    add('author', 'Müellif');
    add('printing', 'Baskı / neşir', wide);
    add('volume', 'Cilt');
    add('page', 'Basılı sayfa');
    if (doc.result_id) {
      add('library_page','Kütüphane sıra numarası');
      add('pdf_page','PDF dosya sayfası');
    }
    add('locator', 'Bölüm / numara');
    add('verse', 'İlgili âyet').placeholder = 'Ör. 1:7';
    add('book_url', 'İslam Arşivi bağlantısı', {type:'url'}).value = url || '';
    activeControls = controls;
    if (url) {
      fillBook(controls, doc);
      body.prepend(el('p','field-note form-wide','Katalog başlığını ve seçtiğiniz metni aslıyla karşılaştırın.', el('br'), text('bdi',doc.title)));
    }
    add('page_url', 'Matbu sayfa bağlantısı', {type:'url'});
    controls.discipline = select(body, 'İlim dalı', choices(config.disciplines), config.disciplines[0]);
    add('topic', 'Konu / alt başlık');
    controls.language = select(body, 'Alıntının dili', meta.languages);
    add('comment', 'Araştırma notum', {...wide,type:'textarea',maxLength:8000});
    if (doc.result_id) {
      controls.quotation.value = doc.excerpt || '';
      controls.book_url.value = doc.book_url || '';
      for (const [name,value] of Object.entries(doc.source || {})) {
        if (controls[name] && value) {
          controls[name].value = value;
          if (['page','volume','library_page','pdf_page','book_url'].includes(name)) controls[name].readOnly = true;
        }
      }
      body.prepend(el('p','field-note form-wide','İslam Arşivi MCP · ' + doc.tool +
        '. Arama alanları ve erişim anı geçmişe eklenir. Metni ve konumu asıl neşirden kontrol edin.' +
        (doc.pdfRelation ? ' PDF · ' + doc.pdfRelation : '')));
    }
    const edition = recordPicker(api, body, {label:'Arşivdeki neşir (isteğe bağlı)', kinds:['edition'], lazy:true});
    if (quotes) {
      const original = text('pre', markdown);
      body.append(el('details', 'form-wide library-document', el('summary', '', 'Özgün Markdown dosyası'), original));
      controls.quotation.readOnly = true;
      const fillQuote = () => {
        const q = quotes[Number(index?.value || 0)];
        for (const key of ['title','quotation','author','book','printing','volume','page']) controls[key].value = q[key] ?? '';
        attribution.textContent = q.attribution || 'Atıf satırı bulunamadı. Künyeyi kontrol edin.';
      };
      if (index) index.onchange = fillQuote;
      fillQuote();
    }
    form.show(async () => {
      const catalog_title = controls.book_url.dataset.catalogTitle;
      const channel = markdown ? 'defter' : catalog_title ? 'web' : 'manual';
      const note = {...valuesOf(controls), markdown, filename, channel, catalog_title,
        index:Number(index?.value || 0), edition_id:edition.selected()?.id || null};
      const result = doc.result_id ? await api('/api/research/capture', {method:'POST', body:{result_id:doc.result_id, entry:doc.entry, note}})
        : await post(api, 'notes', note);
      if (result.duplicate && markdown && controls.comment.value.trim()) {
        throw new Error('Alıntı zaten kayıtlı (#' + result.id + '). Yorumunuzu kopyalayıp mevcut kayda ekleyin.');
      }
      return result;
    });
  }
  if (webview) {
    const receive = event => {
      const doc = event.data;
      if (!current() || doc?.type !== 'book' || !doc.url?.startsWith(library + 'kitap/')) return;
      if (!editor.open) editNote(doc);
      else if (activeControls?.book_url.isConnected && !activeControls.quotation.readOnly &&
          (!activeControls.book_url.value || activeControls.book_url.value === doc.url) &&
          (!doc.selection || !activeControls.quotation.value)) fillBook(activeControls, doc);
      else window.alert('Açık notu kaydedin veya kapatın. Mevcut alıntıyı ve bağlantıyı koruduk.');
    };
    webview.addEventListener('message', receive);
    window.addEventListener('hashchange', () => webview.removeEventListener('message', receive), {once:true});
  }
  if (ctx.research) await renderResearch(root, ctx, editNote);
  else await refresh();
}
