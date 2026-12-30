# Klasör ve araştırma paneli taslağı

Panelin ilk işi, okunan pasajı ve ona dayanan notu aynı ekranda göstermek. Aynı eser kaydı, farklı baskıları ve yazma nüshaları taşıyabilmeli. Aynı kelâm terimi de birden fazla bağlamı, tanımı ve dil karşılığını gösterebilmeli. Aşağıdaki düzen bu iş akışı için bir uygulama önerisidir.

## Klasör düzeni

```text
İlim/
  on-arastirma/        Karar öncesi dosyalar
  arsiv/
    kaynaklar/         Muhafaza edilen kaynak dosyaları
    turevler/          OCR, transkripsiyon ve arama metni
    disari-aktarim/    Taşınabilir katalog ve araştırma kayıtları
  uygulama/           Panel kodu ve şema geçişleri
  yerel-veri/         Çalışma veritabanı ve yeniden üretilebilir arama dizini
```

Karar sonrasında `arsiv/kaynaklar/` içindeki bir dosya kalıcı kimliği, kaynak adresi, edinim tarihi, kullanım koşulları ve SHA-256 özetiyle kaydedilir. Dosya aynı biçimde başka bir adreste bulunursa iki erişim yolu aynı dosya kaydına bağlanabilir. Baskısı, sayfa düzeni veya içeriği farklı taramalar ayrı kayıt alır. OCR ve elle düzeltilmiş transkripsiyon sürüm alır ve dayandığı dosyaya geri bağlanır. Dosya yolları arşiv köküne göre tutulur. Yedeklerden en az biri çalışma dizini dışında tutulur ve geri yükleme ayrı bir geçici dizinde denenir. SQLite çalışırken veritabanı tutarlı bir kopya üzerinden arşivlenir. [SQLite Backup API](https://www.sqlite.org/backup.html)

## Arşiv modeli

| Kayıt | İçerik ve ilişki |
| --- | --- |
| Kişi ve kurum | Arapça ve Türkçe ad, künye, nisbe, alternatif yazımlar, tarih takvimi ve kesinlik, kaynaklı kimlik ilişkileri. Müellif, muhakkik ve mütercim rolleri ilgili eser veya neşir üzerinde belirtilir. |
| Eser | Kalıcı kimlik, özgün ve alternatif başlıklar, dil, tür ve konu. Müellif nispeti, dayanağıyla birlikte bir veya birden fazla kayıt alabilir. Şerh, hâşiye, ihtisar, reddiye ve çeviri bağları da dayanakla kaydedilir. |
| Neşir veya tercüme | Muhakkik ya da mütercim, yayınevi, basım yeri ve tarihi, baskı, cilt ve varsa tanımlayıcı. Bir eserin her baskısı ayrı kaydedilir. |
| Yazma nüsha | Kurum, koleksiyon, raf numarası, varak aralığı, mecmua içindeki sıra ve biliniyorsa istinsah bilgileri. Farklı katalog nispetleri, ilgili katalogla birlikte görünür. |
| Dijital dosya | Neşre veya nüshaya bağlı dosya. Kaynağı, erişim ve kullanım durumu, dosya özeti, dosyanın sürümü ve varsa IIIF bağlantısı tutulur. |
| Pasaj | Baskı ve cilt/sayfa veya koleksiyon/raf numarası ve `12b` gibi varak konumu. PDF sayfa sırası ayrıca tutulur. Uygunsa bab, hadis numarası, sure/ayet, satır ya da IIIF Canvas adresi de eklenir. |
| Araştırma notu | Pasaj bağlantıları, not türü, yazar, inceleyen kişi, durum ve düzeltme geçmişi. Bir iddia birden fazla kayda dayandırılabilir. |
| Kamus maddesi | Madde başı, anlam kayıtları, tanıklıklar ve kaynaklı Türkçe/İngilizce karşılıklar. Pasaj taşınsa veya yeni baskı eklense bile madde kimliği sabit kalır. |
| Okuma dosyası | Araştırma sorusu, okuma kolu, eser ve pasaj listesi, tarama günlüğü, ilerleme ve açık meseleler. |

Eser, neşir ve nüsha ayrımında Library of Congress'in BIBFRAME katmanları referans alınabilir. Buradaki yazma, dosya ve pasaj ayrımları arşivin kendi iş akışına göre eklenmiştir. IIIF sunan koleksiyonlarda Canvas kimliği, bir sayfanın ya da varak yüzünün dijital konumuna bağlantı sağlar. [BIBFRAME Manual, s. 6](https://www.loc.gov/aba/pcc/bibframe/BIBFRAME-Manual-Final-2019-07-12.pdf) · [IIIF Presentation API, §5.3](https://iiif.io/api/presentation/3.0/#53-canvas)

## Panelin çalışma ekranları

| Ekran | Yapılacak iş |
| --- | --- |
| Çalışma masası | Her okuma kolundaki aday, erişim, okuma ve doğrulama durumunu ve bekleyen kararları görmek. Sayılan birimin eser, neşir, pasaj veya madde olduğunu açıkça göstermek. |
| Katalog | Eser, kişi ve yayın aramak. Dönem, dil, konu, okul ve coğrafyadan süzmek. Eserin baskılarını, nüshalarını, şerhlerini ve ilgili çalışmaları açmak. |
| Okuma | Kaynak görüntüsü ile transkripsiyonu yan yana açmak. Sayfa veya varak seçip kaynaklı okuma notu ve kamus tanıklığı oluşturmak. |
| Kamus | Arapça madde başı, Türkçe veya İngilizce karşılıkla aramak. Anlamın disiplinini, bağlamını, kaynağını ve editör kararını görmek. |
| İnceleme kuyruğu | Baskı kimliği belirsiz kayıtları, şüpheli OCR satırlarını, nispet ihtilaflarını ve terim karşılığı tekliflerini incelemek. Bir kayıt güncellendiğinde eski sürümüne ulaşmak. |
| Tarama ve dışa aktarım | Hangi sorguyla, nerede ve ne zaman tarama yapıldığını görmek. Katalog ve araştırma bağlarını UTF-8 JSON ile, tablo özetlerini CSV ile dışa almak. Bibliyografik alanlar uygun olduğunda CSL JSON, kamus alanları olgunlaşınca TEI Lex-0 denemek. |

Katalog durumu, dosyaya erişim ve ilmî inceleme farklı alanlardır. Bir kaynak için **künyesi görüldü**, **dosyası edinildi** ve **pasajı baskıyla doğrulandı** ayrı olaylardır. Öğretim ve dolaşım verileriyle belgelenmiş bir ilişki, panelde dayanağına tıklanarak açılır. Bir ekranın tamamlanma ölçütü, listedeki kayıttan referans verilen sayfaya gidip kaynak bağını kaybetmeden geri dönebilmektir.

## Uygulama seçenekleri

| Seçenek | Sağladığı imkân | Getirdiği iş |
| --- | --- | --- |
| A · Python ve SQLite ile yerel tarayıcı paneli | Bir bilgisayarda tek katalog ve okuma paneli. Django modeli, şema geçişleri ve iç yönetim ekranı katalog girişine temel olabilir. Okuma ve kamus ekranları ayrı görünümlerle tasarlanır. | Yerel başlatma, yedekleme ve kullanım kılavuzu gerekir. Arama ve Arapça gösterim örnek veriyle sınanır. [Django admin belgesi](https://docs.djangoproject.com/en/stable/ref/contrib/admin/) |
| B · Zotero ile katalog provası | Künyeleri, taramaları ve okuma eklerini mevcut araçla hızlıca deneme imkânı. Kimlikleri ve alan eşlemelerini sınamak için kısa bir prova olabilir. | Kamus, pasaj ilişkileri ve editör kuyruğu için ayrı çalışma gerekir. Panel hedefi için geçici bir aşamadır. [Zotero ek dosyaları](https://www.zotero.org/support/attaching_files) · [Zotero dışa aktarımı](https://www.zotero.org/support/kb/exporting) |
| C · Python araştırma araçları ve Tauri ile Windows uygulaması | Tek masaüstü penceresi ve Windows kurulum paketi. Rust, Tauri'nin uygulama katmanında ve ihtiyaç doğarsa ölçülmüş bir iş yükünde kullanılabilir. | Paketleme, WebView ve Python çalışma sürecinin kurulumu ile işletimi ilk aşamada tasarlanır. [Tauri mimarisi](https://v2.tauri.app/concept/architecture/) · [Haricî çalıştırılabilir bileşenler](https://v2.tauri.app/develop/sidecar/) |

Tek bilgisayarda araştırma ile başlanacaksa önerim **A**. Kullanıcı paneli seçilen aynı veri modeli üzerinde adım adım şekillenebilir. Tek bir Windows kurulum paketi baştan gerekirse **C** bu ihtiyacı karşılar. İlk turda asıl belirsizlik kayıt modeliyse **B** ile kısa bir bibliyografya provası yapılabilir, ardından veriler eşleme tablosuyla aktarılabilir. Birden fazla kişi aynı anda kayıt değiştirecekse ortak çalışma altyapısı ayrı karar gerektirir.

SQLite FTS5 ilk arama prototipi için adaydır. Yerel, bellek içi SQLite 3.49.1 denemesinde varsayılan `unicode61` ile `إِيمَان` kaydı `إيمان` sorgusuyla, `Işık` kaydı da `ışık` sorgusuyla bulunamadı. Birebir sorgular sonuç verdi. FTS5'in `unicode61` ayarındaki hareke kaldırma seçeneği Latin yazısına ilişkindir. Pilot için dile göre türetilen arama alanı ve kabul örnekleri tanımlanır. Özgün metin tüm arama dönüşümlerinden ayrı saklanır. [SQLite FTS5 §4.3.1](https://www.sqlite.org/fts5.html#unicode61_tokenizer)

## İlk panelin kabul ölçütleri

1. Aynı eserin iki baskısını ve bir yazma nüshayı ayrı kayıtlara bağlamak, bir okuma notundan tam baskı ve konuma erişmek.
2. Aynı pasajın görüntüsünü, ham OCR'ını ve kontrol edilmiş metnini ayrıştırmak. Baskı sayfasını PDF sayfa sırasıyla karıştırmadan görüntülemek.
3. Bir Arapça terimin iki bağlamına ve bunlara bağlı Türkçe ve İngilizce karşılık kayıtlarına üç dilde aramayla ulaşmak. Arama sonucunun eşleşen yazım biçimini göstermek.
4. Eser, kişi ve kaynak bağlantısını kapsayan bir dışa aktarımı ve ayrı klasöre yedekten geri yüklemeyi örnek kayıtlarla doğrulamak. Doğrulama ve düzeltme geçmişini geri gelen kayıtlarda görmek.
