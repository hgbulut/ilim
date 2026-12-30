import { reviewPanel } from './usul-tetkik.js';
import { arabicStudy } from './usul-arapca.js?v=3';

const courseUrl = id => '#usul/ders/' + id;
const termUrl = id => '#usul/kavram/' + id;
const number = i => String(i + 1).padStart(2, '0');
const normalize = text => text.toLocaleLowerCase('tr-TR').normalize('NFKD')
  .replace(/[\p{M}ـ]/gu, '').replaceAll('ı', 'i').replace(/['’‘-]/g, ' ').trim();
const memory = new Set();
let searchText = '';
let lessonLanguage = 'both';

function progressStore(version) {
  const key = 'ilim.usul.v' + version + '.';
  let local = true;
  function has(id) {
    try { return localStorage.getItem(key + id) === '1' || memory.has(id); }
    catch { local = false; return memory.has(id); }
  }
  function set(id, done) {
    if (done) memory.add(id);
    else memory.delete(id);
    try {
      if (done) localStorage.setItem(key + id, '1');
      else localStorage.removeItem(key + id);
    } catch { local = false; }
  }
  return { has, set, note: () => local ? 'İlerleme bu tarayıcıda saklanır.' : 'İlerleme yalnızca bu oturumda saklanabilir.' };
}

export function renderUsul(workspace, data, { element: el, link, action, icon, parameter, selection, school }) {
  const { kavramlar: terms, dersler: lessons, muellifler: authors, pasajlar: extracts, eserler: books } = data;
  const learning = parameter === 'ders';
  const coverage = parameter === 'kapsam';
  const progress = progressStore(data.surum);
  const termById = id => terms.find(t => t.id === id);
  const firstUnfinished = () => lessons.find(l => !progress.has(l.id)) || lessons[0];
  const term = termById(selection) || terms[0];
  const lesson = learning ? lessons.find(l => l.id === selection) || firstUnfinished()
    : lessons.find(l => l.kavramlar[0] === term.id) || lessons.find(l => l.kavramlar.includes(term.id));
  const writer = id => authors.find(a => a.kitaplar.includes(extracts[id].kitap_id));
  const arabic = (text, cls, tag = 'bdi') => Object.assign(el(tag, cls, text), { dir: 'rtl', lang: 'ar' });
  const muted = (...content) => el('div', 'u-meta', content);
  const line = (...children) => el('div', 'u-line', children);
  const external = (href, text) => link(href, text, 'u-out', 'external');
  const crosslinks = ids => el('div', 'u-related', ids.map(id => link(termUrl(id),
    [termById(id).tr, arabic(termById(id).ar, '')], 'u-term-link')));
  const fold = (title, ...nodes) => el('details', 'u-fold', el('summary', '', title), nodes);
  const navLink = (url, children, current, cls) => {
    const node = link(url, children, cls);
    if (current) node.setAttribute('aria-current', 'page');
    return node;
  };
  const progressLabel = el('span');
  const rail = el('aside', 'panel u-rail');
  const article = el('article', 'panel u-reader');
  const doneCount = () => lessons.filter(l => progress.has(l.id)).length;

  function witness(id, excerpt) {
    const p = extracts[id], book = books[p.kitap_id], author = writer(id);
    const source = p.kaynak || data.kaynak;
    const shamela = source === 'el-Mektebetü’ş-Şâmile';
    const details = el('dl', 'u-source-list');
    for (const [field, value] of [
      ['Müellif', book.muellif], ['Arapça adı', arabic(book.muellif_ozgun, 'u-bio')],
      ['Eser', book.eser], [shamela && p.kitap_id === 10432 ? 'Karşılaştırılan neşrin muhakkiki' : 'Tahkik', book.muhakkik],
      ['Yayınevi', book.yayinevi], ['Baskı', book.baski], ['Yıl', book.yil],
      ['Cilt', p.cilt], ['Basılı sayfa bildirimi', p.basili_sayfa_bildirimi],
      ['Dijital sıra', p.dijital_sira], ['Ters sorgu', p.ters_sorgu?.sayfa ?? 'Yapılmadı'],
      ['Tarama kontrolü', p.tarama_kontrolu?.gözlem ?? 'Bu pasaj için kaydedilmedi'],
      ['Baskı eşleşmesi', shamela ? 'Şâmile katalog künyesi karşılaştırıldı. Basılı nüsha kontrolü bekliyor.' : book.pdf_metin_iliskisi],
      ['Erişim', source + ' · ' + p.okuma_erisim_utc.slice(0, 10) + ' UTC'],
    ]) details.append(el('dt', '', field), el('dd', '', value ?? 'Katalogda belirtilmedi'));
    const quotation = Array.isArray(excerpt) && excerpt.join('') === p.ibare
      ? [excerpt[0], el('mark', '', excerpt[1]), excerpt[2]] : p.ibare;
    return el('section', 'u-witness',
      line(el('strong', 'u-ref', id + ' · Özgün ibare'), muted(author.ad + ' · ' + p.konu)),
      arabic(quotation, 'u-quote', 'blockquote'),
      muted(source + ' · ' + book.eser + ' · c. ' + p.cilt + ' · bildirilen s. ' + p.basili_sayfa_bildirimi + ' · dijital ' + p.dijital_sira),
      p.konum_celiskisi ? el('div', 'u-warning', 'Konum uyuşmazlığı. Ters sorgu ' + p.ters_sorgu.sayfa +
        '. sıraya, okunan metin ' + p.dijital_sira + '. sıraya işaret ediyor. Matbu atıf incelemede.') : null,
      el('div', 'u-reference-actions', external(p.baglanti, 'Kaynak sayfası'),
        fold('Künye ve kontrol', arabic(book.eser_ozgun, 'u-book', 'p'), details,
          line(external(shamela ? 'https://shamela.ws/book/' + p.kitap_id : book.katalog, 'Eser kaydı'),
            external(author.biyografi, 'TDV · ' + author.ad)))));
  }

  function indexOfTerms() {
    const list = el('nav', 'u-list');
    list.setAttribute('aria-label', 'Kavram dizini');
    const input = Object.assign(el('input'), { type: 'search', placeholder: 'Kavram, âlim, mezhep…', dir: 'auto', value: searchText });
    input.setAttribute('aria-label', 'Kâmusta Türkçe veya Arapça ara');
    const count = muted();
    count.setAttribute('role', 'status');
    const rows = terms.map(t => {
      const keys = [t.id, t.tr, t.ar, ...t.adlar];
      for (const u of t.kullanimlar) {
        const a = writer(u.pasajlar[0]);
        keys.push(a.ad, a.mezhep, ...a.adlar, books[extracts[u.pasajlar[0]].kitap_id].muellif_ozgun);
      }
      const node = navLink(termUrl(t.id), [el('span', '', t.tr), arabic(t.ar, '')], t.id === term.id, 'u-index');
      list.append(node);
      return { node, haystack: normalize(keys.join(' ')) };
    });
    const clear = action('Aramayı temizle', () => { input.value = ''; filter(); input.focus(); });
    const matchesQuery = (row, text) => normalize(text).split(/\s+/).every(w => row.haystack.includes(w));
    function filter() {
      searchText = input.value;
      for (const row of rows) row.node.hidden = !matchesQuery(row, searchText);
      const matches = rows.filter(r => !r.node.hidden).length;
      count.textContent = matches ? matches + ' kavram' : 'Dizinde eşleşme yok.';
      clear.hidden = !searchText;
    }
    input.addEventListener('input', filter);
    input.addEventListener('keydown', event => {
      if (event.key === 'Enter') rows.find(r => !r.node.hidden)?.node.click();
    });
    if (searchText && !matchesQuery(rows.find(r => r.node.hasAttribute('aria-current')), searchText)) input.value = '';
    filter();
    rail.append(el('label', 'u-search', icon('search'), input), line(count, clear), list);
  }

  function showTerm() {
    indexOfTerms();
    const { okuma, kullanimlar: uses } = term;
    const schools = [...new Set(uses.map(u => writer(u.pasajlar[0]).mezhep))];
    const select = el('select', 'u-select', new Option('Tüm mezhepler', ''), schools.map(m => new Option(m, m)));
    select.setAttribute('aria-label', 'Müellifleri mezhebe göre süz');
    const readings = el('div', 'u-readings');
    function compare() {
      readings.replaceChildren();
      for (const usage of uses) {
        const author = writer(usage.pasajlar[0]);
        if (select.value && author.mezhep !== select.value) continue;
        readings.append(el('section', 'u-usage',
          line(el('h4', '', author.ad), el('span', 'u-school', author.mezhep), muted(usage.tur)),
          el('p', '', el('strong', '', usage.baslik + '. '), usage.aciklama),
          usage.pasajlar.map(witness)));
      }
    }
    select.value = schools.find(s => normalize(s) === school) || '';
    select.addEventListener('change', () => {
      const suffix = select.value ? '/' + normalize(select.value) : '';
      history.replaceState(null, '', termUrl(term.id) + suffix);
      compare();
    });
    compare();
    article.append(
      line(el('span', 'u-kicker', 'Madde ' + number(terms.indexOf(term)) + ' / ' + terms.length),
        link(courseUrl(lesson.id), 'İlgili ders · ' + number(lessons.indexOf(lesson)), 'u-out', 'work')),
      el('div', 'u-title', el('h2', '', term.tr), arabic(term.ar, '')),
      el('p', 'u-lead', term.tanim),
      el('div', 'u-gloss', muted('Arapça öğrenme cümlesi'), arabic(term.arapca, '', 'p')),
      el('div', 'u-example', el('strong', '', 'Örnek'), el('p', '', term.ornek)),
      el('div', 'u-compare', el('h3', '', 'Müelliflerde kullanımı'), select),
      muted('Mezhep adı müellifin ilmî çevresini gösterir. Açıklamalar, alıntıların geçtiği sayfalara dair okuma notlarıdır.'),
      readings,
      el('section', 'u-notes', el('h3', '', 'Karşılaştırma notu'), el('p', '', term.ayrim),
        external(okuma.adres, 'TDV · ' + okuma.bolum + ' · ' + okuma.yazar)),
      el('h3', '', 'İlgili kavramlar'), crosslinks(term.ilgili),
      link(courseUrl(lesson.id), 'Derse git · ' + lesson.baslik, 'button button-primary', 'work'));
  }

  function lessonIndex() {
    const done = doneCount();
    progressLabel.textContent = done + ' / ' + lessons.length;
    const bar = Object.assign(el('progress'), { max: lessons.length, value: done });
    bar.setAttribute('aria-label', 'Tamamlanan dersler');
    const list = el('nav', 'u-list');
    list.setAttribute('aria-label', 'Ders sırası');
    const jump = el('select', 'u-select u-jump');
    jump.setAttribute('aria-label', 'Ders seç · اختر درسًا');
    jump.addEventListener('change', () => { location.hash = courseUrl(jump.value); });
    lessons.forEach((l, i) => {
      if (lessons[i - 1]?.duzey !== l.duzey) {
        list.append(el('div', 'u-kicker', l.duzey));
        jump.append(Object.assign(el('optgroup'), { label: l.duzey }));
      }
      const complete = progress.has(l.id);
      jump.lastElementChild.append(new Option((complete ? '✓ ' : '') + number(i) + ' · ' + l.baslik, l.id));
      const row = navLink(courseUrl(l.id), [el('span', 'u-num', complete ? '✓' : number(i)), l.baslik], lesson.id === l.id, 'u-lesson-link');
      row.setAttribute('aria-label', number(i) + ' ' + l.baslik + (complete ? ' · tamamlandı' : ''));
      list.append(row);
    });
    jump.value = lesson.id;
    rail.classList.add('u-lesson-rail');
    rail.replaceChildren(jump, el('strong', '', done + ' / ' + lessons.length + ' ders tamamlandı'), bar, muted(progress.note()), list);
  }

  function pair(tr, ar, cls = '') {
    return el('span', 'u-pair ' + cls, el('span', 'u-tr', tr), arabic(ar, 'u-ar', 'span'));
  }

  function languageControls() {
    const choices = [['both', 'İki dil'], ['tr', 'Türkçe'], ['ar', 'العربية']];
    const group = el('div', 'u-languages');
    group.setAttribute('role', 'group');
    group.setAttribute('aria-label', 'Ders dili · لغة الدرس');
    const apply = lang => {
      lessonLanguage = article.dataset.lang = lang;
      for (const button of group.children) button.setAttribute('aria-pressed', String(button.value === lang));
    };
    for (const [value, label] of choices) {
      const button = action(value === 'ar' ? arabic(label, '') : label, () => apply(value));
      button.value = value;
      group.append(button);
    }
    apply(lessonLanguage);
    return group;
  }

  const arabicTarget = /^arapca(?:-([0-9]+))?$/.exec(school);
  function showLesson() {
    lessonIndex();
    const i = lessons.indexOf(lesson);
    const tr = lesson, ar = lesson.ar;
    article.classList.add('u-course');
    const review = reviewPanel({data,lesson,el,pair,arabic,link,external,fold});
    const reading = arabicStudy(lesson, lessons, Number(arabicTarget?.[1]), {
      topics: data.dil_rehberi, review,
      el, action, link, arabic, pair, line, muted, fold, external, progress,
      source: witness(tr.okuma.pasaj, tr.cozumleme.kaynak_kesiti), writerName: writer(tr.okuma.pasaj).ad
    });
    const shortcut = action(['Arapça çözümleme', arabic('تحليل العبارة', '')], () => {
      reading.focus({ preventScroll: true });
      reading.scrollIntoView({ block: 'start' });
    }, { graphic: 'term', className: 'u-reading-jump' });
    const related = crosslinks(tr.kavramlar);
    related.append(shortcut);
    const quiz = el('section', 'u-quiz');
    const result = el('div', 'u-feedback');
    result.setAttribute('role', 'status');
    const next = lessons[i + 1];
    const links = el('div', 'u-next');
    const complete = el('div', 'u-complete');
    function updateCompletion() {
      lessonIndex();
      const resume = next || firstUnfinished();
      const allDone = doneCount() === lessons.length;
      const forward = next || !allDone && resume.id !== lesson.id;
      links.replaceChildren();
      if (i) links.append(link(courseUrl(lessons[i - 1].id), 'Önceki ders', 'button'));
      links.append(forward ? link(courseUrl(resume.id), next ? 'Sonraki ders' : 'Eksik derse dön', 'button button-primary', 'next')
        : link('#usul', 'Kâmusa dön', 'button button-primary', 'term'));
      complete.replaceChildren();
      if (progress.has(lesson.id)) {
        complete.append(el('span', '', allDone ? '✓ Tüm dersleri tamamladın.' : '✓ Ders tamamlandı'),
          action('Tekrar çalış', () => {
            progress.set(lesson.id, false);
            result.replaceChildren();
            options.forEach(b => b.removeAttribute('data-result'));
            updateCompletion();
            options[0].focus();
          }));
      }
    }
    const options = lesson.secenekler.map((choice, j) => {
      const button = action([el('span', 'u-letter', 'ABC'[j]), pair(choice.metin, ar.secenekler[j].metin)], () => {
        options.forEach(b => b.removeAttribute('data-result'));
        result.dataset.result = button.dataset.result = choice.dogru ? 'yes' : 'no';
        result.replaceChildren(pair((choice.dogru ? 'Doğru. ' : 'Tekrar düşün. ') + choice.gerekce,
          (choice.dogru ? 'أحسنت! ' : 'حاول مرّة أخرى. ') + ar.secenekler[j].gerekce));
        if (choice.dogru) {
          progress.set(lesson.id, true);
          updateCompletion();
        }
      }, { className: 'u-option' });
      return button;
    });
    updateCompletion();
    quiz.append(line(el('div', 'u-kicker', 'Kendini sına'), arabic('اختبر فهمك', 'u-lab-label')),
      el('h3', '', pair(tr.soru, ar.soru)), ...options, result, complete);
    article.append(line(el('div', 'u-kicker', 'Ders ' + number(i) + ' · ' + lesson.duzey),
        languageControls()),
      el('h2', 'u-lesson-title', pair(tr.baslik, ar.baslik)), el('p', 'u-goal', pair(tr.amac, ar.amac)),
      related,
      el('div', 'u-body', tr.anlatim.map((paragraph, j) => el('p', '', pair(paragraph, ar.anlatim[j])))),
      reading,
      fold('Kaynak metinleri incele · النصوص الأصلية · ' + tr.pasajlar.length, tr.pasajlar.map(witness)),
      el('div', 'u-example', el('strong', '', 'Okuma görevi · مهمّة القراءة'), el('p', '', pair(tr.gorev, ar.gorev))),
      quiz, links);
  }

  function scopeTable() {
    const schools = [...new Set(authors.map(a => a.mezhep))].sort((a, b) => a.localeCompare(b, 'tr'));
    const header = el('tr', '', ['Kavram', ...schools].map(s => Object.assign(el('th', '', s), { scope: 'col' })));
    const body = el('tbody');
    for (const t of terms) {
      const cells = schools.map(s => {
        const writers = t.kullanimlar.map(u => writer(u.pasajlar[0])).filter(a => a.mezhep === s);
        const names = [...new Set(writers.map(a => a.ad))];
        if (!names.length) return el('td', 'u-missing', '—');
        const jump = link(termUrl(t.id) + '/' + normalize(s), names.map(n => el('span', '', n)));
        jump.setAttribute('aria-label', [t.tr, s, ...names].join(' · '));
        return el('td', '', jump);
      });
      body.append(el('tr', '', Object.assign(el('th', '', link(termUrl(t.id), t.tr)), { scope: 'row' }), cells));
    }
    const region = el('div', 'u-scroll', el('table', '', el('thead', '', header), body));
    region.tabIndex = 0;
    region.setAttribute('role', 'region');
    region.setAttribute('aria-label', 'Kavram ve müellif dizini');
    return el('section', 'panel u-scope', el('h2', '', 'Hangi metinler incelendi?'),
      el('p', '', 'İsme tıklayarak o ilmî çevrenin metinlerini açabilirsin. Çizgi, henüz örnek eklenmediğini gösterir. ' +
        'Bir müellifin aktardığı görüş ile kendi tercihini ayırmak için kaydın türüne bak.'),
      region, muted('Bu seçkide İmâmî, Zeydî ve İbâzî kaynaklardan henüz örnek yok. ' +
        'Bir terimin bütün kullanımlarının tarandığı veya bir görüşün bütün mezhebi temsil ettiği varsayılmamalı.'));
  }

  if (learning) showLesson();
  else if (!coverage) showTerm();
  const head = el('div', 'page-heading', el('div', '', el('h1', '', 'Fıkıh usulü'),
    el('p', '', 'Türkçe–Arapça ihtisas kâmusu · ' + terms.length + ' kavram · ' +
      authors.length + ' müellif · ' + Object.keys(extracts).length + ' pasaj')),
    !learning ? link(courseUrl(firstUnfinished().id), doneCount() === 0 ? 'İlk derse başla' :
      doneCount() < lessons.length ? 'Derslere devam et' : 'Dersleri tekrar et', 'button button-primary', 'work') : null);
  const tabs = el('nav', 'u-tabs',
    navLink(termUrl(learning ? lesson.kavramlar[0] : term.id), [icon('term'), 'Kâmus'], !learning && !coverage, ''),
    navLink(courseUrl(learning ? lesson.id : firstUnfinished().id), [icon('work'), 'Dersler', progressLabel], learning, ''),
    navLink('#usul/kapsam', [icon('references'), 'Kapsam'], coverage, ''));
  tabs.setAttribute('aria-label', 'Fıkıh usulü bölümleri');
  progressLabel.textContent = doneCount() + ' / ' + lessons.length;
  const info = fold('Yapay zekâ destekli taslak · ' + data.durum, el('p', '', data.uyari),
    el('p', '', 'Kapsam başlangıç seçkisidir. A ve B ibareleri İslam Arşivi, C ibareleri Şâmile dijital metinleriyle karşılaştırıldı. ' +
      'İbare okuma çalışmalarında harekeler öğretim için düzenlendi. ' +
      'Basılı sayfa bilgisi kaynak bildirimidir. Her ibarenin künye ve kontrol bölümünden durumunu inceleyebilirsin. ' +
      'Dersler okuma alıştırmasıdır, kişisel fetva içermez.'));
  const shell = el('div', 'usul', head, el('div', 'u-tools', tabs, info),
    coverage ? scopeTable() : el('div', learning ? 'u-layout u-study' : 'u-layout', rail, article));
  workspace.replaceChildren(shell);
  window.scrollTo(0, 0);
  const active = rail.querySelector('[aria-current]');
  const list = rail.querySelector('.u-list');
  if (active && list) list.scrollTop = Math.max(0, active.getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight / 2);
  if (learning && arabicTarget) {
    const target = article.querySelector('.u-drill');
    target.scrollIntoView({ block: 'start' });
    const initial = window.scrollY;
    document.fonts.ready.then(() => {
      if (target.isConnected && window.scrollY === initial) target.scrollIntoView({ block: 'start' });
    });
  }
}
