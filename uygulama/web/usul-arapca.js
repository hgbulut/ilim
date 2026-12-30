// Arabic notes are teaching material. Only the unchanged witness is quoted.
export function arabicStudy(lesson, lessons, selected, {
  el, action, link, arabic, pair, line, muted, fold, external, progress, review, topics, source, writerName
}) {
  const { okuma: reading, cozumleme: notes, dil_calismasi: task } = lesson;
  const words = notes.kelimeler;
  const studyId = id => 'dil.' + id;
  const current = studyId(lesson.id);
  const title = (tr, ar) => [el('span', 'u-tr', tr), arabic(ar, 'u-ar u-caption')];
  const parallel = ({ tr, ar }) => pair(tr, ar, 'u-explain');
  const block = (tr, ar, content) => el('div', 'u-note',
    el('h4', '', pair(tr, ar)), parallel(content));
  const label = (tr, ar) => el('span', 'u-caption-pair', title(tr, ar));

  function phraseButtons(prompt, select) {
    const buttons = words.map(({ yuzey }, index) =>
      action(arabic(yuzey, ''), () => select(index), { className: 'u-token' }));
    const row = el('div', 'u-phrase', buttons);
    row.dir = 'rtl';
    row.setAttribute('role', 'group');
    row.setAttribute('aria-label', prompt);
    return { row, buttons };
  }

  const citations = references => el('div', 'u-language-links', references.map(r => external(r.url, r.baslik)));
  const guide = fold(label('Çözümlemeye ilk adım', 'كيف أحلّل العبارة؟'),
    pair('Konu seç. Buradaki örnekleri dil kuralını çalışmak için hazırladık.',
      'اختر موضوعًا. هذه أمثلة تعليميّة أعددناها للتدرّب على القاعدة.', 'u-tip'),
    topics.map(topic => {
      const entry = fold(label(topic.baslik.tr, topic.baslik.ar),
        pair(topic.ornek.tr, topic.ornek.ar, 'u-guide-example'),
        parallel(topic.aciklama), citations(topic.basvurular));
      entry.name = 'dil-rehberi';
      return entry;
    }));
  guide.classList.add('u-guide');

  function parallels(root) {
    if (!root) return null;
    const links = [];
    lessons.forEach((other, n) => {
      if (other.id === lesson.id) return;
      other.cozumleme.kelimeler.forEach((word, i) => {
        if (word.kok === root) links.push(link('#usul/ders/' + other.id + '/arapca-' + i,
          [String(n + 1).padStart(2, '0'), arabic(word.yuzey, '')], 'u-term-link'));
      });
    });
    return links.length ? el('div', 'u-root-links', label('Diğer derslerde aynı kök', 'الجذر نفسه في دروس أخرى'), links) : null;
  }

  const panel = el('div', 'u-parsing');
  panel.setAttribute('aria-live', 'polite');
  const phrase = phraseButtons('Çözümlemek için bir kelime seç · اختر كلمة للتحليل', showWord);
  function showWord(index) {
    const word = words[index];
    phrase.buttons.forEach((btn, i) => btn.setAttribute('aria-pressed', String(i === index)));
    const cell = (tr, ar, value) => el('div', '', el('dt', '', label(tr, ar)), el('dd', '', arabic(value || '—', '')));
    panel.replaceChildren(
      el('dl', 'u-morph',
        cell('Esas biçim', 'الصيغة', word.esas),
        cell('Kök', 'الجذر', word.kok?.split('').join(' ')),
        cell('Vezin', 'الوزن', word.vezin)),
      el('div', 'u-sense', parallel(word.anlam)),
      block('Sarf', 'الصرف', word.sarf),
      block('İ‘rab', 'الإعراب', word.irab),
      review.detail(index),
      ...[parallels(word.kok)].filter(Boolean));
  }
  showWord(words[selected] ? selected : words.findIndex(w => w.yuzey === task.odak));

  const particles = notes.edatlar.map(({ yer, bicim, gorev }) =>
    el('div', 'u-note', el('div', 'u-particle', arabic(bicim, ''),
      yer === null ? label('Çalışma parçasının dışında', 'خارج المقطع المختار') : arabic(words[yer].yuzey, '')),
    parallel(gorev)));
  const cards = reading.kelimeler.map(w => el('details', 'u-word',
    el('summary', '', arabic(w.ar, '')), el('div', '', w.tr)));
  const sources = fold(label('Dil kaynakları', 'المراجع اللغويّة'),
    pair('Başvurular, dil kuralları ve sözlük kayıtları içindir. İbareye uygulanan çözümleme ve harekeler ilmî tashih bekleyen öğretim taslağıdır.',
      'المراجع للقواعد والشواهد المعجميّة. أمّا تحليل العبارة وضبطها هنا فمسوّدة تعليميّة تنتظر المراجعة العلميّة.', 'u-tip'),
    citations(task.basvurular));

  function practice() {
    const count = muted();
    const feedback = el('div', 'u-feedback');
    feedback.setAttribute('role', 'status');
    const choices = phraseButtons('İbarede bul · اختر الجواب من العبارة', check);
    const again = action(label('Tekrar çöz', 'أعِد المحاولة'), () => {
      progress.set(current, false);
      update();
      choices.buttons[0].focus();
    });
    function check(index) {
      if (words[index].yuzey === task.hedef) progress.set(current, true);
      update(index);
    }
    function update(index) {
      const done = progress.has(current);
      const total = lessons.filter(l => progress.has(studyId(l.id))).length;
      count.replaceChildren(label('Dil alıştırmaları', 'تمارين اللغة'), ' · ' + total + ' / ' + lessons.length);
      again.hidden = !done;
      choices.buttons.forEach((btn, i) => {
        btn.disabled = done;
        delete btn.dataset.result;
        if (done && words[i].yuzey === task.hedef) btn.dataset.result = 'yes';
        else if (i === index) btn.dataset.result = 'no';
      });
      feedback.replaceChildren();
      if (done || index !== undefined) {
        const note = done ? task.gerekce : task.ipucu;
        feedback.dataset.result = done ? 'yes' : 'no';
        feedback.append(pair((done ? 'Doğru. ' : 'İpucu. ') + note.tr,
          (done ? 'أحسنت! ' : 'تلميح. ') + note.ar));
      }
    }
    update();
    return el('section', 'u-find', line(el('h4', '', label('İbarede bul', 'اختر من العبارة')), count),
      parallel(task.soru), choices.row, feedback, again);
  }

  const section = el('section', 'u-drill',
    line(el('h3', '', 'İbare okuma'), arabic('قراءة العبارة', 'u-lab-label')),
    muted(reading.pasaj + ' · ' + writerName + ' · Harekeli çalışma metni · Tashih bekliyor'),
    review.directory, guide,
    pair('Sesli oku. Kök, vezin ve i‘rab için bir kelime seç.',
      'اِقْرَأْ جَهْرًا، ثُمَّ اخْتَرْ كَلِمَةً لِتَعْرِفَ جِذْرَهَا وَوَزْنَهَا وَإِعْرَابَهَا.', 'u-tip'),
    phrase.row, panel,
    fold(label('Edatlar ve işlevleri', 'الحروف ومعانيها'), particles),
    fold(label('Anlamı ve dil notunu aç', 'المعنى والملاحظة اللغويّة'),
      el('div', 'u-words', cards), el('p', 'u-meaning u-tr', reading.anlam),
      pair(reading.not, reading.ar_not, 'u-explain')),
    fold(label('Klasik metin çözümlemesi', 'تحليل النصّ الأصليّ'), source,
      block('Bağlamı oku', 'اقرأ السياق', notes.baglam)),
    sources, practice());
  section.tabIndex = -1;
  return section;
}
