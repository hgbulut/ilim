# Kur’an arayüzleri ve kaynaklı bağlantıların gösterimi

İnceleme tarihi 24 Kasım 2026. Bu not, kamuya açık proje açıklamalarını ve şemaları inceler. Uygulamalardan arşive veri alınmadı.

## ʿUlūm al-Data yazısı

Shaham’ın 21 Ocak 2026 tarihli yazısı, İbn Âşûr’un *et-Taḥrîr ve’t-tenvîr*’inde bir âyet veya âyet grubunun açıklanırken hangi başka âyetlere gönderme yapıldığını görselleştiren bir çalışma tanıtıyor. Yazı yaklaşık 20 bin bağlantıdan söz ediyor. Örnekte Fâtiha 1/1’in tefsirinden Bakara 2/128’e doğru bir gönderme gösteriliyor. Bu yön, seçilen âyetin tefsirinden hedef âyete gidişi ifade ediyor. Proje örneğindeki İngilizce açıklama ve “Bayani” etiketi, özgün metinden alıntı olarak kullanılmamalı. [Proje yazısı](https://ulumaldata.substack.com/p/ibn-ashurs-quran-bil-quran-visualized) · [Veri kartı](https://huggingface.co/datasets/ShahamFarooq/quran-bil-quran-connections)

Veri kartına göre akış, QUL’daki Arapça tefsir dosyasında işaretlenmiş âyet göndermelerini ayrıştırır ve aynı kaynak biriminin aynı hedefe yaptığı göndermeleri bir bağlantıda toplar. Her geçiş için işaretlenen metin, kaynak içindeki başlangıç ve bitiş konumu ve öncesinden/sonrasından yaklaşık 500 karakter bağlam saklanır. QUL, tek bir tefsir pasajının birden çok âyeti kapsayabildiğini ve komşu âyetlerin aynı metni gösterebildiğini açıkça belirtiyor. Bu nedenle ilk âyet anahtarı, pasajdaki bir gönderiyi tek başına yalnız o âyete atfetmek için yeterli değildir. [Veri kartı, Method ve Dataset Structure](https://huggingface.co/datasets/ShahamFarooq/quran-bil-quran-connections) · [QUL tefsir kaydı ve değişiklik günlüğü](https://qul.tarteel.ai/resources/tafsir/25)

| Alan | Projede işlevi ve arşivde karşılığı |
| --- | --- |
| `item_key`, `verse_keys` | Tefsir biriminin ilk âyet anahtarı ve kapsadığı âyetler. Arşivde birimin kendisi ve âyet kapsamı birlikte tutulmalı. |
| `ayah_tag`, `occurrences` | Hedef âyet ile göndermenin tefsir metnindeki geçişleri. Her geçişin delil konumu ayrı tutulmalı. |
| `explanation`, `category`, `category_reasoning` | Modelin İngilizce açıklaması, sınıflaması ve gerekçesi. Veri sahibi bunların doğruluğunun sınanmadığını ve sınıflama hataları olabildiğini bildiriyor. |
| `parse_error` | Model cevabının JSON olarak ayrıştırılmasıyla ilgili teknik durum. Metin, nispet ve yorum denetimi ayrıca insan incelemesi gerektirir. |

Veri kartında beyânî, lugavî, siyakî, nazmî, üslûbî, tahsis, takyit, tafsil, nesih, muhkemle açıklama ve tevfîk (uzlaştırma) kategorileri listeleniyor. Bunlar proje sınıflarıdır. Tefsirde açık âyet göndermesi bulunması ile müfessirin bu göndermeye hangi işlevi verdiği iki farklı araştırma sorusudur. Bir ilişki türü yayımlanacaksa, insan incelemesi ve kaynak konumu o tür için de kaydedilmeli. [Veri kartı, Limitations ve Reference Categories](https://huggingface.co/datasets/ShahamFarooq/quran-bil-quran-connections)

`ce0df3c` sürümünün ham JSONL dosyasından ilk 12 tam satır örneklendi. Âyet grubu, hedef âyet, kaynak tefsir ve tefsirdeki geçiş konumları ayrı alanlarda. İleride `verse_keys`, `ayah_tag` ve `occurrences` kullanılarak neşirde kontrol edilecek pasajlar bulunabilir. Bu paket İlim’in Kur’an okuyucusunda araştırma kaynağı olarak bağlantılı. Âyet metinleri Tanzil sürümünden geliyor. [Sürümlü JSONL](https://huggingface.co/datasets/ShahamFarooq/quran-bil-quran-connections/blob/ce0df3c/ar-tafseer-tahrir-al-tanwir-qbq.jsonl)

Yazarın 11 Temmuz 2026 tarihli *Exegetical Edges* çalışması ayrıca çok sayıda tefsirden derlediği göndermelerle istatistiksel benzerlik tahmini yapıyor. Bu sonraki çalışma ve tahminleri, tek tefsiri konu alan Ocak demosunun veri kapsamından ayrı değerlendirilmelidir. [Yazarın sonraki çalışması](https://ulumaldata.substack.com/p/exegetical-edges)

## Netlify demosu ve yükleme maliyeti

İlk HTML 8.315 bayt ve bir yükleme durumu gösteriyor. HTML'deki yedi JavaScript dosyasının okunan gövde boyutları toplamı 659.528 bayt. Uygulama betiğinde istemci tarafında SVG ile çizilen sûre yayları, âyet çubukları ve yönlü bağlantılar bulunuyor. Seçili âyetin ayrıntısı, gelen ve giden bağlantı sayıları ile kategori filtresi de betikte görüldü. [Netlify demosu](https://ashurqbq.netlify.app/) · [Uygulama betiği](https://ashurqbq.netlify.app/_next/static/chunks/252a31a14508aa61.js)

| Doğrudan veri isteği | Gözlem |
| --- | --- |
| [Grafik JSON’u](https://ashurqbq.netlify.app/verse_graph.json) | HTTP 200. Yanıt başlığında **23.929.764 bayt**. Gövde okuması örnekleme için sınırlandığı için toplam bağlantı sayısı bu istekle teyit edilmedi. |
| [Osmanî metin JSON’u](https://ashurqbq.netlify.app/ar_scripts/uthmani.json) | HTTP 200. **1.782.508 bayt**, `sûre:âyet` anahtarıyla 6.236 girdi. Örnek alanlar `id`, `verse_key`, `surah`, `ayah` ve `text`. |

Bu sayılar HTTP ile sunulan ayrı kaynakların büyüklüğünü gösteriyor. Tarayıcıdaki sıkıştırılmış toplam aktarım, ilk etkileşim süresi ve çizim gecikmesi ölçülmedi. Yazar ilk yüklemede beklemeyi ve masaüstü kullanımını belirtiyor. Yerel panelde bu maliyete karşı tüm grafiği yüklemek yerine seçili kaydın doğrudan komşularını getiren sınırlı sorgu ve sayfalı katalog kullanılıyor. Tam veri geldikten sonra soğuk açılış ve çok bağlantılı bir kayıt ayrıca ölçülebilir. [Yazarın demo notu](https://ulumaldata.substack.com/p/ibn-ashurs-quran-bil-quran-visualized)

## Gürkan Zergeroğlu’nun Kur’an Veritabanı

Uygulamanın HTML'i HTTP 200 döndü ve 92.809 bayt okundu. Mushaf ve harfle arama görünümleri ile harf → kök → gövde → ana kelime → çekimli kelime → âyet geçişi sayfanın kendi betiğinde görüldü. Aynı ve benzer ifade aramaları ile kelime düzeyinde ses vurgusu da kodda mevcut. Giriş sayfası çevirinin hazırlık aşamasında olduğunu bildiriyor. Canlı arayüzde kullanıcı onayı verilmeden, HTML ve ayrı HTTP yanıtları üzerinden inceleme yapıldı. [Uygulama](https://zerger.com/Kuran/app.html) · [Proje giriş sayfası](https://zerger.com/Kuran/index.html)

| İncelenen çağrılar | Uygulamaya etkisi |
| --- | --- |
| [Sûreler](https://zerger.com/Kuran/api/sureler) ve [örnek âyet](https://zerger.com/Kuran/api/ayet/1/1) | Sûre dizisi 114 kayıt döndürdü. Örnek âyet yanıtında metin, dört kelime kaydı ve tevil ayrı alanlarda. Kelime kayıtlarında kök, biçim ve okunuş bilgileri de görüldü. |
| [Çeviri](https://zerger.com/Kuran/api/ceviri/1/1), [kelime karşılığı](https://zerger.com/Kuran/api/kelime-ceviri/1/1) ve [ses aralığı](https://zerger.com/Kuran/api/ses-segment/1/1) | Her biri ayrı çağrı ve HTTP 200. Panelde özgün metin, dil karşılığı, biçimbilim açıklaması ve ses kaynağının ayrı kayda bağlanması için örnek. |
| [Çevrimdışı çalışma betiği](https://zerger.com/Kuran/sw.js) | Uygulama kabuğunun çevrimdışı önbelleği var. API ve ses yanıtları bu önbelleğin dışında. |

Giriş sayfası CC BY-NC 4.0 beyanını, tilavet için Suûd eş-Şureym’i ve zaman damgaları için Quran.com ile `cpfair/quran-align` kaynaklarını gösteriyor. Kopyalama kararı bileşen bazında kendi kullanım şartlarıyla değerlendirilir. [Proje giriş sayfası](https://zerger.com/Kuran/index.html)

## Yerel panelde uygulanabilir tasarım

**Bir âyetten üç inceleme yoluna geçiş.** Âyet ekranı metni ve kaynak kimliğini hemen gösterir. Kullanıcı aynı yerden kök ve kelime biçimlerini, hangi tefsirin nerede gönderme yaptığını veya seçili kamus maddesini açabilir. Dilbilgisel ortak kök, müfessirin metnindeki gönderme ve araştırmacının kaynaklı notu kendi başlıklarıyla görünür. Her kayıt için kaynağa geri dönüş yolu bulunur.

**Tekil gönderme ile kapsama bilgisi.** Tefsir göndermesi, tefsir pasajından hedef âyete yönelir. Pasajın kapsadığı âyetler ayrı tutulur. Aynı çifte ait birden çok geçiş tek satırda sayılabilir, her geçiş açıldığında özgün Arapça bağlam ve baskı/cilt/sayfa veya doğrulanmış dijital konum gösterilir. Mümkünse kaynak sürümü, konumun hangi metne ait olduğu ve onaylayan kişi kartta görünür. Varsayılan görünüm insan denetiminden geçmiş kayıtları listeler. İstatistikte toplam ve filtre kapsamı ayrıca yazılır.

**Aşamalı yükleme.** İlk görünüm seçili âyeti, ilgili kayıt sayılarını ve ilk sonuçları getirir. Gelen ve giden sonuçlar kaynak, sûre ve doğrulama durumuna göre sorgulanır. Grafik açıldığında seçilen âyetin bir adım çevresindeki bağlantılar çizilir. Sûre düzeyi genel bakış için önceden hesaplanan adetler yeterli olabilir. Uzun tefsir alıntıları ve sayfa görselleri kullanıcı istediğinde açılır. Liste, grafikle aynı filtreleri kullanır ve dar ekranda veya klavyeyle çalışır. Bir bağlantının rengi değişse de yön ve tür metinle gösterilir.

**Ölçüm üzerinden teknoloji kararı.** Yerel pilotta Python ve SQLite ile pasaj, hedef âyet ve kelime biçimi indeksleri denenebilir. Okunabilir ilk ekranın açılış süresi, âyet seçiminden ilk sonuçlara kadar geçen süre, grafik çizim süresi, açılan dosya boyutu ve çok bağlantılı bir âyetin filtreleme süresi ayrı ayrı ölçülür. Soğuk ve sıcak açılış aynı makinede ayrı kaydedilir. Küçük pilotun ardından geniş arşiv yükü ayrı sınanır. Rust/WASM veya farklı çizim yöntemi kararı, bu ölçümlerde ortaya çıkan darboğaza bağlanabilir.

**Önerilen pilot.** Tek bir tefsir neşrinden bir sûre ve bu sûredeki 10–20 sayfa konumlu gönderme, ayrıca bir kökün birkaç kelime biçimi. Aynı âyet çiftinde iki geçiş, çok âyetli bir tefsir pasajı, hedefi aynı sûre dışında olan bir gönderme ve harekesiz arama örneği pilotta yer alır. Sonuç listesi ve grafik bağlantı sayısı filtre altında aynı olmalı. Kullanıcı bir bağlantıdan kaynak metne, oradan âyete ve kamus maddesine geri dönebilmeli.
