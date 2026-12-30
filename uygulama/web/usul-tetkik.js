export function reviewPanel({data, lesson, el, pair, arabic, link, external, fold}) {
  const {dersler, kaynaklar} = data.dil_tetkiki;
  const note = dersler.find(item => item.id === lesson.id);
  const original = data.pasajlar[note.pasaj];
  const kinds = {varyant:'Okuma varyantı', ihtilaf:'Görüş ayrılığı', baglam:'Bağlam farkı', vecih:'İ‘rab vecihleri'};
  const cite = key => external(kaynaklar[key][1], kaynaklar[key][0]);
  const index = el('div','u-variants');
  dersler.forEach((d,n) => d.kelimeler.forEach((w,i) => {
    if (w.fark) index.append(link('#usul/ders/'+d.id+'/arapca-'+i,
      [String(n+1).padStart(2,'0'), arabic(w.yuzey,''), kinds[w.fark[0]]], 'u-term-link'));
  }));
  const directory = fold('İhtilaflar ve okuma farkları · '+index.children.length+' konum · أوجه القراءة والخلاف',index);
  function detail(i) {
    const row = note.kelimeler[i];
    const section = el('div','u-tetkik');
    const same = row.asil.normalize() === row.yuzey.normalize();
    const part = (label, ar, ...nodes) => el('div','u-check',el('strong','',label,' · ',arabic(ar,'')),el('div','',nodes));
    section.append(part('Hareke','الضبط',arabic(row.asil,'u-reading'),
      pair(same?'Kaynakla aynı':'Harekeler öğretim için tamamlandı',same?'موافق للنص':'أُكمل الضبط للتعليم'),
      external(original.baglanti, note.pasaj+' · Özgün pasaj')));
    if (row.kok) section.append(part('Kök','الجذر',cite(row.kok)),
      part('Vezin','الوزن',pair('Sarf kuralının uygulanması','تطبيق الميزان الصرفي'),cite('sarf')));
    else section.append(part('Kök ve vezin','الجذر والوزن',pair('Uygulanmadı. Gerekçesi sarf notunda.','لم يُوزن، والسبب في الملاحظة الصرفية.')));
    section.append(part('İ‘rab','الإعراب',pair('Bağlama uygulanan kural','تطبيق القاعدة على السياق'),row.nahiv.map(cite)));
    let difference = null;
    if (row.fark) {
      const [kind,tr1,ar1,tr2,ar2,key] = row.fark;
      difference = el('div','u-contrast',el('strong','',kinds[kind],' · ',arabic(row.yuzey,'')),
        pair(tr1,ar1),pair(tr2,ar2),el('div','u-language-links',cite(key),
          row.kok==='أدي'?cite(row.kok):external(original.baglanti, note.pasaj+' · Metin')));
    }
    return el('div','',difference,fold('Kelime tetkiki · مصادر التحليل',section));
  }
  return {detail,directory};
}