# Kur’an altyapısı uygulama planı

24 Kasım 2026

İlk çalışma sürümü Tanzil Uthmani 1.1 ile kuruldu. Uygulamadaki kaynak paketi, denetim ve veri erişimi [Kur’an okuyucusu çalışma notunda](../README.md#kuran-metni-ve-araştırma-verisi) açıklanıyor.

İlk hedef, **kaynağı ve sürümü belirli bir Arapça Kur’an metnini**, her âyetin konumu ve doğrulama geçmişiyle İlim paneline bağlamak. Bunun için önerilen başlangıç kapsamı, **Âsım kıraati, Hafs rivayeti, Kûfe âyet sayımı ve seçilecek tek bir Osmanî metin sürümü**. Kûfe sayımı seçilirse 6.236 âyet, sûre bazındaki dağılımla birlikte teknik kontrol ölçütlerinden biri olur. Başka sayım gelenekleri için âyet sınırları ve adresler ayrıca tanımlanabilir. [TDV İslâm Ansiklopedisi, Âyet](https://islamansiklopedisi.org.tr/ayet) · [Azîze bint Hüseyin el-Yûsuf, rivayet mushafları üzerine Arapça araştırma](https://jqrs.qurancomplex.gov.sa/wp-content/uploads/jqrs-docs/28/04-%D9%85%D8%B5%D8%A7%D8%AD%D9%81-%D8%A7%D9%84%D8%B1%D9%88%D8%A7%D9%8A%D8%A7%D8%AA-%D9%81%D9%8A-%D9%85%D8%AC%D9%85%D8%B9-%D8%A7%D9%84%D9%85%D9%84%D9%83-%D9%81%D9%87%D8%AF-%D9%84%D8%B7%D8%A8%D8%A7%D8%B9%D8%A9-%D8%A7%D9%84%D9%85%D8%B5%D8%AD%D9%81-%D8%A7%D9%84%D8%B4%D8%B1%D9%8A%D9%81.pdf)

Bu ilk sürüm, metni okuma, âyete gitme, arama, kaynak künyesini açma ve âyeti arşivde dayanak gösterme işlerini kapsar. Meal, tefsir, kelime çözümlemesi ve konu bağlantıları aynı âyet adresine kendi kaynakları üzerinden sonradan bağlanır.

## Esas metin ve karşılaştırma kaynağı

| Aday | İlk kullanım ve karar için gereken bilgi |
| --- | --- |
| Elindeki Kur’an dosyaları | Dosya biçimi, sağlayıcı, varsa neşir ve sürüm, metnin hangi katmanları içerdiği ve kullanım koşulları tespit edilir. Eser künyesi ve menşei belgelenirse esas metin adayı olarak karşılaştırılır. |
| Kral Fehd Mushaf Basım Kompleksi | Medine Mushafı için yayıncı ve görüntü karşılaştırması adayı. Resmî sayfa Hafs ve Verş içerikli dijital yayıncılık aracını, sürümünü ve paket özetini gösteriyor. Bu özet yazılım paketine ait. Ayrı makine okunabilir metin paketinin güncel adresi, içeriği ve koşulları tespit edilince ayrıca kaydedilir. [Kompleksin dijital yayıncılık sayfası](https://qurancomplex.gov.sa/mushaf-computer-publishing) · [Kompleksin ana sayfası](https://qurancomplex.gov.sa/) |
| Tanzil Uthmani | Sürüm 1.1 açık indirme ve değişiklik günlüğüyle belgeleniyor. Başlangıç için alınabilir dijital metin adayı. Seçilen biçim ve indirme ayarları sabitlenir. Tanzil, metin için kaynak adı, bağlantı, telif bildirimi ve değiştirilmeden kullanım koşullarını yayımlıyor. [İndirme](https://tanzil.net/download/) · [Sürüm değişiklikleri](https://tanzil.net/docs/version_1.1_updates) · [Kullanım koşulları](https://tanzil.net/docs/Text_License) |
| Diyanet | Türkiye’deki kurumsal metin ve kaynak gösterimi için karşılaştırma adayı. Açık kaynak uygulaması, Mushafları İnceleme ve Kıraat Kurulu tarafından onaylanmış metinleri esas almayı hedeflediğini bildiriyor. Arşive alınabilecek belirli bir veri dosyasının hangi metni içerdiği ve kullanım koşulları dosya düzeyinde tespit edilir. [Diyanet Kur’an Portalı](https://kuran.diyanet.gov.tr/) · [Diyanet’in uygulama deposu](https://github.com/diyanet-bid/Kuran) |
| Daha önce incelenen GitHub depoları ve Kur’an arayüzleri | Veri biçimi, kök araması, sayfalama ve bağlantı arayüzü için teknik örnekler. Aynı Tanzil dosyasından türeyen iki depo, kaynağı ortak iki aktarım olarak değerlendirilir. [Depo incelemeleri](06a-veri-depolari.md) · [Arayüz incelemeleri](06c-kuran-arayuzleri.md) |

**Önerilen seçim sırası.** Önce elindeki dosyaların künyesini aç. Belgelenmiş ve kullanıma uygun doğrudan yayıncı metni bulunursa onu değerlendir. Dosyaların kaynağı belirsizse Tanzil Uthmani 1.1’i aday olarak al, karşılaştırma için de künyesi belirli bir mushaf seç. İki kaydın ortak bir dijital kökene dayanıp dayanmadığını karşılaştırma fişine yaz. Son seçim, somut dosya ve mushaf künyesi görüldüğünde yapılır.

İlk kaynak fişinde yayımlayan kurum, özgün paket adı, sürüm ve yayın tarihi, elde etme adresi ve tarihi, biçim ve seçenekler, SHA-256 özeti, metin türü, kıraat, rivayet, âyet sayımı, varsa kaynak mushaf baskısı ve nesneye özgü kullanım şartları bulunur. Bilinmeyen alanlar boş kalır. Dosya özeti, sonradan aynı dosyanın yeniden alınıp alınmadığını kontrol etmeye yarar. Metin karşılaştırmasının kapsamı ayrı kaydedilir.

## Âyet kimliği ve veri modeli

Mevcut Kur’an bölümü sûre, âyet, sayım sistemi, kıraat, rivayet ve metin sürümü alanlarıyla tekil kayıt açabiliyor. Bir tam metin sürümü için kaynak dosyası, sûre dağılımı, her âyetin belirli sürümdeki metni ve toplu inceleme sonuçları ayrıca modellenir. Araştırma notları mevcut arşivde kalır ve incelenen Kur’an kaydına bağlanır.

| Birim | Saklanacak bilgi |
| --- | --- |
| Mushaf baskısı | Yayıncı, baskı veya katalog kimliği, tarih, kıraat, rivayet, sayım ve görüntü kaynağı. Sayfa ve satır bilgisi ancak o baskının düzeniyle birlikte anlam kazanır. |
| Dijital metin sürümü | Kaynak dosyası ve fişi, varsa ilişkili mushaf baskısı, özgün biçim, okuma yöntemi, kapsam, doğrulama ve etkinleştirme kaydı. Aynı baskının farklı dijital sürümleri kendi kimliğini taşır. |
| Sûre ve âyet adresi | Sayım sistemi, sûre kimliği ve âyet numarası. İlk sürümde `kufi/2/255` gibi bir adres yeterli. Başka bir sayım eklenirse bir âyetin başka bir sistemde birden çok birime karşılık gelebileceği de kaydedilebilir. |
| Âyet metni | Âyet adresi, metin sürümü, kaynak dosyasındaki satır veya kayıt konumu ve kaynaktaki dize. Alıntıda kullanılan sürüm sabitlenir. Etkin sürüm değiştiğinde eski atıf açılabilmeli. |
| Bölüm ve görünüm bilgileri | Cüz, hizb, rubʿ, rükû, secde işareti, sayfa ve satır kendi türü ve kaynağıyla tutulur. Özellikle hizb ile rubʿ ayrımı korunur. Bir sayfa düzeni bir metin sürümünden ayrı seçilebilir. [Tanzil üstveri belgesi](https://tanzil.net/docs/Quran_Metadata) · [QUL mushaf düzeni](https://qul.tarteel.ai/docs/mushaf-layout) |
| Araştırma bağı | Âyet veya aralık, ilgili eser ve pasaj, bağın türü, neşir ve konum, inceleyen kişi. Bir tefsirin kapsadığı âyet grubu ile o pasajda gönderme yapılan âyet farklı kayıtlardır. |

Asıl dosya ve âyet dizeleri ayrı korunur. Kabul edilmiş metin sürümü salt okunur. Mevcut tekil âyet kayıtları ve okuma notları, seçilen sürüme atıf verebilir. Harekeleri veya bazı yazım farklarını kapsayan arama için yeniden üretilebilir bir dizin kullanılır. Bir arama sonucu, eşleştiği âyetin kaynak metnini gösterir. Font, vakf işaretleri, rakamlar ve Arapça ile Latin harfli metin yan yana geldiğinde okuma yönü görsel olarak kontrol edilir. [Unicode Arapça işaret gösterimi](https://www.unicode.org/reports/tr53/) · [W3C Arapça dizgi gereksinimleri](https://www.w3.org/TR/alreq/)

## Uygulama sırası

| Aşama | İş | Tamamlanma ölçütü |
| --- | --- | --- |
| 1 · Kaynak seçimi | Elindeki dosyaları fişle. Esas metin adayını, karşılaştırma mushafını ve sayıma ilişkin kaynağı belirle. | Belirli dosya, sürüm, rivayet, sayım, kullanım koşulları ve karşılaştırma kaynağı tek fişte görülebilir. |
| 2 · Deneme aktarımı | Python ile seçilen biçimi okuyup geçici SQLite veritabanında dene. Kaynak kaydı ve âyet adresi eşleşmesini raporla. | Aynı dosya yeniden çalıştırıldığında sonuç değişmez. Sırası bozuk, tekrarlı, eksik veya okunamayan kayıtlar konumuyla raporlanır. Deneme çalışma arşivine kayıt yazmaz. |
| 3 · Tam metin denetimi | Sûre ve âyet dağılımını, sıra ve benzersizliği denetle. Karşılaştırılabilir metni âyet âyet karşılaştır, farkları mushaf ve kaynak fişi üzerinden incele. | Kontrol raporu kapsanan ve karşılaştırılamayan âyetleri sayar. Açık metin veya adres farkı varsa konumu görünür. Teknik kontrol ve metin incelemesi ayrı olarak kaydedilir. |
| 4 · İlk Kur’an ekranı | Sûre listesi, âyete gitme, Arapça metin, birebir ve geniş arama, kaynak kartı, alıntı bağlantısı ve bağlı kayıtlar. | Bir âyeti arayıp açmak, eser notuna dayanak göstermek ve o nottan aynı metin sürümüne dönmek mümkün. Dar ekranda Arapça metin okunabiliyor. |
| 5 · Çalışma sürümü | Kontrol edilen paketi tek işlemle etkinleştir. Kaynak dosyası, denetim raporu ve önceki sürümler erişilebilir kalsın. | Yarım kalan aktarım çalışmadaki sürümü etkilemez. Veri tabanı, kaynak dosyaları ve fişleriyle birlikte ayrı konuma geri yüklenir. Önceki sürümden verilen bir atıf açılabilir. |

Bu iş için mevcut Python, FastAPI ve SQLite altyapısını kullanmak yeterli bir başlangıç. Ekran seçili sûreyi ve açılan kaydın doğrudan bağlantılarını getirir. Veri geldikten sonra açılış, ilk arama ve bağlantı sorgusu ölçülür. Rust kararı, ölçümle görülen belirli bir darboğaza bağlanır.

## Metin denetiminde ilk kabul örnekleri

- **Sûre ve âyet sayısı.** Seçilen sayıma göre sûrelerin dağılımı, sırası ve her sûrede beklenen âyet dizisi ayrı karşılaştırılır. Aynı toplamı veren iki dağılımın hata saklayabileceği göz önünde tutulur. [Tanzil sûre üstverisi](https://tanzil.net/docs/Quran_Metadata) · [TDV İslâm Ansiklopedisi, Âyet](https://islamansiklopedisi.org.tr/ayet)
- **Besmele ve âyet sınırları.** Fâtiha 1/1, Bakara’nın başlangıcı, Tevbe’nin başlangıcı ve Neml 27/30 ayrı kabul örnekleridir. Tanzil’in besmeleli dosya biçiminde sûre başı besmelesi sonraki sûrelerin ilk âyetinin satırında yer alabilir. Arayüz satırı düzenlerken besmeleyi ikinci kez göstermemeli veya âyet içinde geçen ibareyi kaldırmamalı. Kaynak dosyasındaki ifade aynen saklanır. [Tanzil besmele belgesi](https://tanzil.net/docs/a_note_on_bismillah)
- **Karakter ve görünüm.** Ham dizelerin ve Unicode kod noktalarının farklılıkları kaydedilir. Boşluk, hareke, vakf işareti ve harf farkı kendi türünde incelenir. Görüntüleyiciye ait bir font sorunu, metin dosyası üzerinde düzeltme doğurmaz. Kopyalanan alıntı seçili sürüme geri bağlanır. [Tanzil sürüm farkları](https://tanzil.net/docs/version_1.1_updates) · [Unicode normalizasyonu](https://www.unicode.org/reports/tr15/)
- **İnceleme kapsamı.** Panelde dosya kimliği, teknik kontroller, karşılaştırılan kapsam ve insan incelemesi ayrı görünür. Karşılaştırılmayan alanlar ve çözülemeyen farklar raporda görünür kalır. Kaynak değişikliği yeni bir sürüm oluşturur.

## Metin temeli hazır olduktan sonra

1. Bir Türkçe meali belirli yazar, baskı, sürüm ve kullanım bilgisiyle bağla. İngilizce meal aynı modelle eklenebilir. Başlık, dipnot ve tercüme metni kendi alanlarına girer.
2. Kelime biçimleri, kök, gövde ve dilbilgisi için kaynaklı çözümleme katmanı aç. Quranic Arabic Corpus veya QUL paketleri, kendi sürümü ve kullanılan metinle eşleşmesi kontrol edildikten sonra değerlendirilebilir. Kamus madde ve anlamları bu çözümlemeye kaynak göstererek bağlanır. [Quranic Arabic Corpus veri sayfası](https://corpus.quran.com/download/) · [QUL kaynak kılavuzları](https://qul.tarteel.ai/docs/resource-guides-index)
3. Tefsirde âyetler arası açık göndermeleri önce bir neşirden, konumu belirli küçük bir örnek üzerinden kaydet. Ağda kaynak pasaj, hedef âyet ve bağlantının yönü görülsün. Müfessirin açık atfı, kelime benzerliği ve modern araştırmacının yorumu kaynağıyla tanımlanır. [İbn Âşûr arayüzü ve arşiv önerileri](06c-kuran-arayuzleri.md)

## İlk karar

Önerim **tek Arapça metin sürümüyle başlamak ve ilk olarak kaynak fişini tamamlamak**. Elindeki Kur’an dosyaları geldiğinde önce envanterleri çıkarılır. Bir dosyanın tam metin, meal, kelime çözümlemesi veya bölümleme verisi olup olmadığı belirlenir. Bu envanter ve mushaf karşılaştırma adayı üzerinden esas metin seçilebilir.
