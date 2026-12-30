const site = 'https://islamarsivi.com/yapay-zeka/';
const toolNames = {
  eser_ara:['Eser ara','Türkçe veya Arapça eser adıyla kütüphanede arama yapın.'],
  muellif_ara:['Müellif ara','Müellifin adını veya bilinen bir yazımını girin.'],
  eser_bilgisi:['Eser ve baskı bilgileri','Bir neşrin künyesini, ciltlerini ve diğer baskılarını inceleyin.'],
  metin_ara:['Eserlerde metin ara','İbareyi bir kitapta veya seçtiğiniz kapsamda arayın.'],
  sayfa_oku:['Sayfa oku','Kütüphanedeki dijital sıra numarasını girin. Basılı numara için önce “Basılı sayfayı bul” aracını kullanın.'],
  basili_sayfa_bul:['Basılı sayfayı bul','Cilt ve basılı sayfadan dijital sayfa ile varsa PDF dosyasındaki konumu bulun.'],
  alinti_dogrula:['Alıntıyı doğrula','İbareyi aynen girin. İlim, dönen ibareyi karakter sırası açısından da karşılaştırır.'],
  atif_olustur:['İSNAD 2 atfı oluştur','Kitap veya PDF sayfasına ait atfı hazırlayın.'],
  metin_karsilastir:['İki metni karşılaştır','İki metindeki ibareleri karşılaştırın.'],
  kunye_dogrula:['Künye kontrolü','Verdiğiniz künyeyi katalogda kayıtlı baskı ile karşılaştırın.'],
  pdf_bilgi:['PDF ciltleri ve sayfa eşlemesi','PDF ciltlerini ve kayıtlı eşleme bilgilerini inceleyin.'],
  pdf_sayfa_gorsel:['PDF sayfasını görüntüle','Cilt ve PDF dosya sayfasını seçin.'],
  pdf_bolge_gorsel:['PDF’de bir alanı büyüt','İncelemek istediğiniz bölgenin konumunu ve boyutlarını girin.'],
  sayfa_gorseliyle_oku:['Metin ve sayfa görüntüsü','Dijital metinle taramayı birlikte inceleyin.'],
  toplu:['Birden fazla sorgu','Yayıncının desteklediği birden fazla aramayı birlikte çalıştırın.'],
};
const fieldNames = {
  sorgu:'Aranacak ifade', limit:'Sonuç sayısı', atla:'Atlanacak kayıt', kitap_id:'Kitap numarası',
  sayfa:'Dijital sayfa', basili_sayfa:'Basılı sayfa', cilt:'Cilt', cevre:'Çevre sayfalar', ibare:'İbare',
  metin:'Alıntı metni', imlec:'Devam işareti', kapsam:'Kapsam', kip:'Arama kipi', bicim:'Biçim',
  pdf_cilt:'PDF cildi', pdf_sayfa:'PDF dosya sayfası', genislik:'Genişlik', iddia:'Künye bilgisi', cagrilar:'Sorgular'
};
const tasks = [
  ['Tefsir', 'Sûre ve âyet', 'Fâtiha 1:7', 'Tefsirleri ayrı ayrı bul. Âyet metnini, müfessirin sözünü ve aktardığı rivayetleri ayır.'],
  ['Hadis', 'Hadis veya ibare', 'İlk kelimeler', 'Kitap, bâb, hadis numarası ve metin farklarını göster. Sıhhat değerlendirmesini sahibine nispet et.'],
  ['Kâmus', 'Kelime veya kök', 'Ör. هدى', 'Klasik lügatlerde ara. Kökü, madde başlığını, Arapça ibareyi ve Türkçe karşılığı ayrı göster.'],
  ['Fıkıh', 'Mesele', 'Araştırılacak mesele', 'Mezheplerin kendi kaynaklarında ara. Görüşün hangi esere ve müellife ait olduğunu göster. Fetva üretme.'],
  ['Müellif ve eser', 'İsim veya eser', 'Müellif ya da eser adı', 'Eserin müellife nispetini, isim varyantlarını ve varsa farklı nispetleri karşılaştır.'],
  ['Baskı ve PDF', 'Eser ve neşir', 'Eser, muhakkik veya yayınevi', 'Neşirleri muhakkik, yer, yıl ve yayıneviyle ayır. Matbu sayfa ile PDF sıra numarasını ayrı göster.'],
  ['Alıntı', 'Araştırılacak söz', 'İbareyi aynen yazın', 'Birebir eşleşmeleri benzer ibarelerden ayır. Bağlamı ve nakil zincirini göster.'],
  ['Akademik çalışmalar', 'Konu', 'Makale veya tez konusu', 'Makale ve tezlerin künyelerini, ilgili sayfalarını ve atıfta bulundukları birincil kaynakları listele.'],
];

function question({element:el, action, link, notify}) {
  const group = el('select');
  tasks.forEach(([name], i) => group.append(new Option(name, i)));
  const subject = el('input');
  subject.dir = 'auto';
  subject.maxLength = 2000;
  const label = el('span');
  const output = el('textarea','research-question');
  output.rows = 5;
  output.readOnly = true;
  output.setAttribute('aria-label','Hazırlanan soru');
  const copy = action('Soruyu kopyala', async () => {
    try {
      await navigator.clipboard.writeText(output.value);
      notify('Soru kopyalandı. Bağlı uygulamanıza yapıştırabilirsiniz.');
    } catch {
      output.select();
      notify('Kopyalamak için Ctrl+C kullanın.');
    }
  }, {graphic:'source',kind:'default'});
  function update() {
    const [, caption, hint, task] = tasks[group.selectedIndex];
    subject.placeholder = hint;
    label.textContent = caption;
    copy.disabled = !subject.value.trim();
    output.value = 'İslam Arşivi MCP araçlarını kullan. Araştırma konum “' + (subject.value.trim() || caption) + '”. ' +
      task + ' Her bulgu için eser, müellif, baskı, cilt, sayfa ve açılabilir kaynak bağlantısını ver. ' +
      'Arapça alıntıyı aynen koru. Yorum ve çeviriyi ayrı yaz. Bulamadığın bilgileri belirt, tahmin etme.';
  }
  group.onchange = subject.oninput = update;
  update();
  return el('section','panel',el('h2','','Araştırma sorusu hazırla'),
    el('p','','Soruyu kopyalayıp İslam Arşivi’ne bağlı Codex veya başka bir yapay zekâ uygulamasında kullanın.'),
    el('div','research-pair',el('label','',el('span','','Araştırma türü'),group),el('label','',label,subject)),
    output,el('div','research-row',copy,link(site+'ornekler/','Resmî örnekler','record-link','external')));
}

function argumentField(el, name, schema, required) {
  const spec = schema.anyOf?.find(v => v.type && v.type !== 'null') || schema;
  const type = Array.isArray(spec.type) ? spec.type.find(v => v !== 'null') : spec.type;
  const options = spec.enum || (type === 'boolean' ? [true,false] : null);
  const nested = type === 'object' || type === 'array' || Boolean(spec.$ref);
  const field = el(options ? 'select' : nested ? 'textarea' : 'input');
  if (options) {
    field.append(new Option('Seçin',''));
    options.forEach(option => field.append(new Option(String(option), JSON.stringify(option))));
  } else if (['number','integer'].includes(type)) {
    field.type = 'number';
    field.step = type === 'integer' ? '1' : 'any';
    if (spec.minimum != null) field.min = spec.minimum;
    if (spec.maximum != null) field.max = spec.maximum;
  } else {
    field.maxLength = Math.min(spec.maxLength || 8000, 8000);
    field.dir = 'auto';
    if (nested) field.placeholder = type === 'array' ? 'JSON [ … ]' : 'JSON { … }';
  }
  field.required = required;
  const caption = (fieldNames[name] || schema.title || name) + (required ? ' *' : '');
  const node = el('label','',el('span','',caption),field,schema.description ? el('small','',schema.description) : null);
  return {node, field, name, read() {
    if (!field.value.trim()) return [];
    if (nested || options) {
      try { return [[name, JSON.parse(field.value)]]; }
      catch { throw new Error(caption + ' için geçerli JSON girin.'); }
    }
    return [[name, field.type === 'number' ? field.valueAsNumber : field.value]];
  }};
}

export async function renderResearch(root, ctx, editNote) {
  const {api, element:el, action, link, icon, current, parameter} = ctx;
  const post = (path, body = {}) => api('/api/research/' + path, {method:'POST', body});
  const area = el('div','research');
  const connection = el('section','panel research-access');
  const consoleArea = el('section','panel research-tools');
  const alert = el('p','research-alert');
  alert.setAttribute('role','status');
  consoleArea.hidden = true;
  const saved = el('div','research-saved');
  area.append(connection, alert, consoleArea, saved, question(ctx));
  root.append(area);
  const outcomes = {expired:'Bağlantı isteğinin süresi doldu. Yeniden bağlanın.', cancelled:'İzin verilmedi. Bağlantı kapalı.',
    failed:'İzin tamamlanamadı. Yeniden bağlanın.', connected:'Bağlantı kuruldu.'};
  if (Object.hasOwn(outcomes,parameter)) {
    alert.textContent = outcomes[parameter];
    history.replaceState(null,'','#arastirma');
  }
  const connect = action('İslam Arşivi’ne bağlan',async () => {
    if (window.chrome?.webview) {
      alert.textContent = 'Yetkilendirme için tarayıcıda ' + location.origin + '/#arastirma adresini açın.';
      return;
    }
    connect.disabled = true;
    alert.textContent = 'Resmî izin sayfası açılıyor…';
    try {
      const {url} = await post('connect');
      const address = new URL(url);
      if (address.origin !== 'https://mcp.islamarsivi.com' || address.pathname !== '/oauth/authorize') {
        throw new Error('Beklenmeyen yetkilendirme adresi.');
      }
      location.assign(url);
    } catch (error) {
      connect.disabled = false;
      alert.textContent = error.message;
    }
  }, {graphic:'chain',kind:'primary'});
  const disconnect = action('Bağlantıyı kes',async () => {
    const {revoked} = await post('disconnect');
    alert.textContent = revoked ? 'Bağlantı kesildi.' : 'Yerel oturum silindi. Resmî izinleri Bağlantılarım’dan kontrol edin.';
    saved.replaceChildren();
    await init();
  });
  async function init() {
    consoleArea.hidden = true;
    consoleArea.replaceChildren();
    const status = await api('/api/research/status');
    if (!current()) return;
    connect.disabled = false;
    const state = el('span','research-state',status.connected ? 'Bağlı' : 'Bağlı değil');
    if (status.connected && status.expires_at) {
      const until = new Date(status.expires_at * 1000);
      state.textContent += ' · Yerel oturum ' + until.toLocaleTimeString('tr-TR',{hour:'2-digit',minute:'2-digit'}) + ' itibarıyla sona erer';
    }
    state.dataset.active = String(status.connected);
    connection.replaceChildren(el('div','research-row',
      el('div','research-brand',icon('library'),el('h2','','İslam Arşivi'),state),
      status.connected ? disconnect : connect),
      el('p','',status.connected ? 'Kütüphaneye yalnızca gönderdiğiniz arama alanları iletilir. Sonuçları kaydetmeden önce kitabı açıp kontrol edin.' :
      'Kütüphanede doğrudan arama yapmak için hesabınızla okuma izni verin. İlim’deki notlarınız paylaşılmaz.'),
      el('div','library-links',link(site+'baglan/','Kurulum rehberi','record-link','external'),
        link(site+'baglantilarim/','Bağlantılarım','record-link','external'),
        link('https://mcp.islamarsivi.com/verileriniz/','Veri kullanımı','record-link','shield')),
      el('details','research-details',el('summary','','Yapay zekâ bağlantısı'),
        el('p','','Bu projenin Codex bağlantısı İlim ile aynı Windows oturumunu kullanır. Bağlandıktan sonra yeni proje sohbetinde araçları kullanabilirsiniz. Diğer uygulamalar için MCP adresi'),
        el('code','',status.resource),el('p','','OAuth · library:read')));
    if (!status.connected) return;
    consoleArea.hidden = false;
    consoleArea.append(el('p','','Kütüphanenin arama araçları alınıyor…'));
    try {
      const tools = await post('tools');
      if (current()) showTools(tools);
    } catch (error) {
      if (error.status === 401) return init();
      consoleArea.replaceChildren(el('p','',error.message),action('Yeniden dene',init));
    }
  }

  function showTools(tools) {
    if (!tools.length) {
      consoleArea.replaceChildren(el('p','','Sunucu şu an kullanılabilir okuma aracı bildirmedi.'),action('Yenile',init));
      return;
    }
    const tool = el('select');
    tools.forEach((item,i) => tool.append(new Option(toolNames[item.name]?.[0] || item.label,i)));
    const fields = el('div','research-fields');
    const description = el('p','muted');
    const results = el('div','research-results');
    const submit = el('button','button button-primary',icon('search'),'Kütüphanede ara');
    const form = el('form','',el('label','',el('span','','Kütüphane aracı'),tool),description,fields,submit);
    let inputs;
    tool.onchange = () => {
      const item = tools[tool.selectedIndex];
      const schema = item.schema;
      description.textContent = toolNames[item.name]?.[1] || item.description || item.name;
      inputs = Object.entries(schema.properties || {}).map(([name,spec]) =>
        argumentField(el,name,spec,schema.required?.includes(name) || false));
      fields.replaceChildren(...inputs.map(v => v.node));
      results.replaceChildren();
    };
    tool.onchange();
    form.onsubmit = async event => {
      event.preventDefault();
      if (submit.disabled) return;
      submit.disabled = tool.disabled = true;
      results.replaceChildren(el('p','','Kütüphanede aranıyor…'));
      try {
        const name = tools[tool.selectedIndex].name;
        const args = Object.fromEntries(inputs.flatMap(f => f.read()));
        const result = await post('query',{name,arguments:args});
        results.replaceChildren();
        for (const src of result.images || []) {
          const image = el('img','research-scan');
          image.alt = 'İslam Arşivi sayfa görüntüsü';
          image.src = src;
          results.append(image);
        }
        if (result.entries?.length) {
          const openTool = (name, params) => {
            const i = tools.findIndex(item=>item.name===name);
            if (i < 0) return;
            tool.selectedIndex = i;
            tool.onchange();
            for (const input of inputs) if (params[input.name] != null) input.field.value = params[input.name];
            submit.focus();
            form.scrollIntoView({block:'center'});
          };
          for (const [index,item] of result.entries.entries()) {
            const src = item.source;
            const card = el('section','research-entry');
            const line = (...values) => values.filter(Boolean).join(' · ');
            const title = el('h3','',src.book || src.author || (item.book_id ? 'Kitap ' + item.book_id : 'Kaynak'));
            title.dir = 'auto';
            card.append(title);
            const info = el('div','research-entry-info');
            function showSource() {
              const byline = line(src.book && src.author, src.printing, item.book_id && 'Kitap no. ' + item.book_id);
              const location = line(src.volume && 'Cilt ' + src.volume,src.page && 'Basılı s. ' + src.page,
                src.library_page && 'Dijital s. ' + src.library_page,src.pdf_page && 'PDF s. ' + src.pdf_page);
              info.replaceChildren();
              if (byline) info.append(el('p','',byline));
              if (location) info.append(el('strong','research-location',location));
              if (item.references && !src.pdf_page) info.append(el('small','','Bu sayfa için tek bir PDF konumu belirlenemedi.'));
              if (item.pdf_relation) info.append(el('p','research-caution','PDF · ' + item.pdf_relation));
            }
            showSource();
            card.append(info);
            if (item.original) card.append(el('bdi','',item.original));
            if (item.verdict) card.append(el('p','','Kütüphane sonucu · ' + item.verdict));
            const comparison = {
              birebir:'İlim kontrolü · Karakterler birebir aynı.',
              unicode:'İlim kontrolü · Unicode normalleştirmesiyle eşdeğer. Karakter dizilimi farklı, özgün metni kontrol edin.',
              farklı:'İlim kontrolü · Dönen ibare ile girdiğiniz metin farklı.'
            }[item.comparison];
            if (comparison) card.append(el('p','research-caution',comparison));
            if (item.snippet) card.append(el('small','','Arama kesiti. Alıntıdan önce sayfa metnini kontrol edin.'));
            const raw = el('textarea','research-output');
            raw.value = item.text;
            raw.readOnly = true;
            raw.dir = 'auto';
            raw.setAttribute('aria-label','Kaynak metni');
            if (raw.value) {
              raw.rows = raw.value.length < 250 ? 2 : 8;
              card.append(raw);
            }
            const actions = el('div','page-actions');
            if (src.book_url) actions.append(link(src.book_url,'Kaynağı aç','record-link','external'));
            if (item.book_id && name !== 'eser_bilgisi') actions.append(action('Künye',()=>openTool('eser_bilgisi',{kitap_id:item.book_id})));
            if (item.book_id && name !== 'sayfa_oku') actions.append(action('Sayfa oku',()=>openTool('sayfa_oku',{kitap_id:item.book_id,sayfa:src.library_page})));
            const take = action('İnceleme notu oluştur',()=>{
              const excerpt = raw.value.slice(raw.selectionStart,raw.selectionEnd);
              if (excerpt.length > 8000) throw new Error('En çok 8.000 karakterlik bir alıntı seçin.');
              editNote({result_id:result.result_id, entry:index, source:src, pdfRelation:item.pdf_relation,
                tool:toolNames[name]?.[0] || name, excerpt});
            },{graphic:'passage',kind:'default'});
            if (name === 'sayfa_oku' && item.book_id && src.library_page) {
              const lookup = action('Baskı ve PDF konumunu getir',async ()=>{
                lookup.disabled = take.disabled = true;
                lookup.textContent = 'Künye ve sayfa denetleniyor…';
                try {
                  const extra = await post('bibliography',{result_id:result.result_id,entry:index});
                  Object.assign(src,extra.source);
                  item.pdf_relation = extra.pdf_relation;
                  item.references = extra.references;
                  showSource();
                  lookup.remove();
                } finally {
                  lookup.disabled = take.disabled = false;
                  lookup.textContent = 'Baskı ve PDF konumunu getir';
                }
              });
              actions.append(lookup);
            }
            if (src.book || src.book_url) actions.append(take);
            if (raw.value) card.append(el('small','','Alıntı için metni seçip inceleme notu oluşturun.'));
            card.append(actions);
            results.append(card);
          }
          results.append(el('details','research-details',el('summary','','Özgün sunucu yanıtı'),el('pre','',result.text)));
          return;
        }
        if (!result.text) { results.append(el('p','','Kütüphane metin döndürmedi.')); return; }
        const raw = el('textarea','research-output');
        raw.readOnly = true;
        raw.value = result.text;
        raw.dir = 'auto';
        raw.setAttribute('aria-label','Kütüphane sonucu');
        const urls = [...new Set(result.text.match(/https:\/\/islamarsivi\.com\/[^\s<>"\])]+/gu) || [])];
        const take = action('İnceleme notu oluştur',() => {
          const excerpt = raw.value.slice(raw.selectionStart,raw.selectionEnd);
          if (excerpt.length > 8000) throw new Error('En çok 8.000 karakterlik bir alıntı seçin.');
          editNote({result_id:result.result_id, tool:name, excerpt,
            book_url:urls.length === 1 && urls[0].length <= 350 ? urls[0] : ''});
        }, {graphic:'passage',kind:'default'});
        results.append(el('h3','','Kütüphane sonucu'),el('p','','Alıntı için ilgili metni seçin. Seçim yapmazsanız alıntı alanı boş açılır.'),
          raw,el('div','library-links',urls.slice(0,15).map((url,i)=>link(url,'Kaynak '+(i+1),'record-link','external'))),take);
      } catch (error) {
        if (error.status === 401) await init();
        results.replaceChildren(el('p','',error.message));
      } finally { submit.disabled = tool.disabled = false; }
    };
    consoleArea.replaceChildren(el('h2','','Kütüphanede ara'),form,results);
  }
  await init();
}
