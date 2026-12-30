# Dört GitHub deposunun veri ve kaynak incelemesi

İnceleme tarihi 24 Kasım 2026. İnceleme, sabitlenmiş GitHub kayıtları, erişilebilen örnek dosyalar, veri hazırlama kodu ve üst kaynakların kendi açıklamaları üzerinden yapıldı. Sıkıştırılmış veri paketleri çalıştırılmadı ve arşive veri aktarılmadı. Depoların tamlık ve doğrulama bildirimleri, aşağıda belirtildiği yerlerde geliştiricilerin beyanıdır.

| Depo | İncelenen malzeme | İlim arşivindeki ilk kullanım |
|---|---|---|
| `gaitco/quran-database` | SQL/SQLite paketi, şemalar, âyet sağlama toplamı, kaynak zinciri ve rükû JSON dosyası | Kur’an için sürüme sabitlenmiş karşılaştırma ve şema adayı |
| `AhmedBaset/hadith-json` | Sunnah.com türevi Arapça–İngilizce bölüm JSON’ları ve çıkarma kodu | Künye ve numaralandırma eşleme denemesi |
| `you0ssef/Kahf` | Android ürün belgeleri, ekran görüntüleri ve renkli mushaf arşivinin Git LFS kaydı | Okuma ve tefsire geçiş akışları için tasarım örneği |
| `theilgaz/mahfuz` | Sûre, tefsir ve kelime yaması JSON’ları, veri hazırlama kodu ve web uygulaması | Arapça okuma ve kaynak karşılaştırma düzeni için teknik örnek |

## 1. gaitco/quran-database

**Kaynak zinciri.** Depo, Hafs ‘an Âsım rivayetindeki Medine mushafının Tanzil Osmanî aktarımını, AlQuran Cloud’un `quran-uthmani` dağıtımından 7 Haziran 2018’de alınmış MySQL dökümü üzerinden taşıdığını belgeliyor. Geliştiriciler Ağustos 2026’da Tanzil’in belirli dışa aktarma ayarlarıyla yaptıkları karşılaştırmada, NFC sonrasında 6.236 âyetin 5.927’sinin bayt düzeyinde eşleştiğini bildiriyor. Kalan 309 âyette işaretin Unicode taşıyıcısı veya boşluk kullanımı değişiyor. Yazılı mushafla Tanzil arasındaki ilk kontrol, bu depo üzerinden yeniden yapılmış bir inceleme olarak kaydedilemez. [Kaynak zinciri ve karşılaştırma][gait-prov] · [AlQuran Cloud API][alquran]

**Veri biçimi.** `data/quran.sql.zip` MySQL dökümünü, `quran.db.gz` sıkıştırılmış SQLite kopyasını içeriyor. Python dönüştürücüleri SQLite ve PostgreSQL için zenginleştirilmiş şema üretiyor. Şemada `surahs`, `ayahs`, `editions`, `ayah_edition`, `juzs`, `hizbs` ve `pages` tabloları var. Depo 114 sûre, 6.236 âyet ve 134 metin, meal veya tefsir sürümü bildiriyor. MySQL dökümündeki `ayahs.hizb_id` 1–240 arasındaki rubʿ numarası. Dönüştürülen şemada adı `rub_id`. Medine mushafı sayfa tablosu dökümdeki `ayahs.page` alanından üretiliyor. Tablo, dökümde belirtilen sayfa ve âyet eşlemesini belgeliyor. [Depo mimarisi][gait-arch] · [Ham SQLite şeması][gait-schema] · [MySQL paketi][gait-sql] · [SQLite paketi][gait-db]

**Bütünlük ve haklar.** Manifest, âyetleri sûre ve âyet numarasıyla eşleyerek uç boşlukları ayıklanmış NFC metnin SHA-256 değerlerini hesaplıyor. Bu değerler adı belirli dijital aktarımın bütünlüğünü sınamaya yarıyor. Paket dosyasının ham sağlama toplamı, âyet karşılaştırması ve matbu referans kontrolü farklı kontroller. MIT lisans dosyası yazılım ve belgeleri kapsıyor. Tanzil metin sayfası metni aynen koruma, kaynak gösterme ve lisans bildirimini taşıma koşullarını sayıyor. Her meal ve tefsir için mütercim/müellif, kaynak baskı ve hak bilgisi ayrıca gerekli. [Manifest doğrulama kodu][gait-check] · [MIT lisansı][gait-license] · [Tanzil metin koşulları][tanzil]

**Rükû verisi ve pilot.** `data/rukus.json` ayrı bir veri kümesi. Ham örnekte `meta`, `rukus`, `start_ayah` ve `end_ayah` alanları görüldü. Dosya, Quran Foundation API’sinden alınan 558 rükû sınırını bildiriyor. Tanzil’in üst veri yayını 556 sınır kullanıyor. Quran Foundation’ın yayımladığı şartlar, API içeriğinin veri paketi olarak yeniden dağıtımını kısıtlıyor. Pilot için sûre/âyet eşlemesini, ham metin ile Türkçe ve İngilizce mealler arasındaki veri ilişkisini ve rubʿ alanının anlamını şema düzeyinde sınamak uygun. Rükû gösterilecekse kaynak ve taksim usulü her kayda eklenmeli. [Ham rükû JSON’u][gait-ruku] · [Rükû kaynak notu][gait-ruku-notes] · [Quran Foundation geliştirici şartları][qf-terms]

## 2. AhmedBaset/hadith-json

**Kapsam ve kaynak.** README, Sunnah.com’dan alınan 17 koleksiyondan 50.884 Arapça–İngilizce kayıt bildiriyor. Musned-i Ahmed’in 8–30. bölümlerindeki boşluğu ayrıca belirtiyor. TypeScript çıkarıcısı Sunnah.com HTML’sinden Arapça metni, İngilizce râvi metnini ve çeviriyi seçiyor. Köşeli parantezli parçaları kaldırıyor. Bu işlem kaynak sayfada mevcut açıklamaları ya da metin parçalarını atlayabilir. İncelenen JSON’da matbu neşir, tahkik, cilt-sayfa ve bağımsız hadis hükmü alanları bulunmuyor. [README][hadith-readme] · [HTML çıkarıcısı][hadith-scrape] · [Sunnah.com kaynak açıklamaları][sunnah-about]

**Somut örnek ve kimlik.** Buhârî’nin başlangıç bölümündeki JSON yedi kayıt içeriyor. Üst düzeyde `metadata`, `hadiths` ve `chapter`, her rivayette `id`, `idInBook`, `chapterId`, `bookId`, `arabic`, `english.narrator` ve `english.text` alanları görüldü. Bölüm dosyasında sıra numaraları o bölümde baştan başlıyor. Kitap çıktısı birleştirilirken `id` ve `idInBook` yeniden atanıyor. Müslim’in Tahâret bölümünün ilk satırındaki yerel `idInBook: 1`, site referansında **Sahih Muslim 223** olarak yer alıyor. Eşleme için koleksiyon, dosya sürümü, kaynak URL, sitedeki referans, baskı referansı ve rivayet yeri ayrı tutulmalı. [Ham Buhârî bölümü][hadith-bukhari] · [Ham Müslim bölümü][hadith-muslim] · [Sunnah.com Müslim 223][sunnah-muslim] · [Kitap birleştirme kodu][hadith-build]

**Haklar ve pilot.** İncelenen kaynak sürümünün `package.json` dosyasında paket için ISC beyanı var. Depo kökünde ayrı bir lisans metni görülmedi ve Sunnah.com metinlerinin veya İngilizce çevirilerin yeniden dağıtım izni doğrulanmadı. Sunnah.com’un geliştirici sayfası, anahtarla erişilen resmî bir API’de veri kümesinin bir bölümünün açıldığını bildiriyor. İlk işte ham şemadan bir eşleme taslağı çıkarılabilir. Metin kullanılacaksa etiket/commit sabitlenmeli ve en azından örnek bir Buhârî ile Müslim kaydı site referansına ve seçilmiş matbu neşre bağlanmalı. [Paket beyanı][hadith-package] · [Sürüm kayıtları][hadith-releases] · [Sunnah.com geliştirici sayfası][sunnah-dev]

## 3. you0ssef/Kahf

**Depoda görülenler.** Arapça ve İngilizce README, âyetle eşzamanlı ses, tefsir ve kelime araması, *Hısnü’l-müslim* esaslı zikir ekranı ve namaz vakti sunan Android uygulamasını tarif ediyor. İlk commit ile incelenen son commit arasındaki dosya farkı, README’ler, simge/ekran görüntüleri ve `r/mushaf/colored-mushaf.zip` dosyasını gösteriyor. Dosyaya erişimde elde edilen Git LFS işaretçisi, 183.279.301 bayt bildiren bir arşive işaret ediyor. Arşivin içeriği, mushaf baskısı, metin kaynağı ve sayfa düzeni bu incelemede doğrulanamadı. Tefsir ve zikir için kaynak zinciri ve işlenebilir veri şeması README’de açıklanmıyor. [Arapça ürün açıklaması][kahf-readme] · [İngilizce açıklama][kahf-en] · [Commit karşılaştırması][kahf-compare] · [Renkli mushaf dosyası][kahf-mushaf]

**Kullanım sınırı.** README uygulamayı ücretsiz kullanım için sunduğunu ve hakların saklı olduğunu bildiriyor. Okuma ekranında âyetten tefsire geçme, odak modu ve mevcut konuma dönme akışı arayüz tasarımı için incelenebilir. ZIP’in kaynak baskısı ve kullanım hakkı belli olana kadar teknik kayıtta yalnızca katalog ve inceleme adayı olarak tutulmalı. [Kahf lisans beyanı][kahf-license] · [Uygulama sürümleri][kahf-releases]

## 4. theilgaz/mahfuz

**Uygulama ve veri kaynakları.** Proje React 19 ve TanStack Start ile web/PWA, Expo ile mobil istemci, Drizzle üzerinden LibSQL/Turso ve Dexie üzerinden tarayıcı yerel depolaması örneği sunuyor. README, âyet metninde Tanzil’i, kelime hizalama ve çeviri verilerinde Quran.com’u, Türkçe meal ve kök aramasında Açık Kuran’ı, iki Türkçe meal için ayrı bir e-kitap dönüştürme projesini kaynak gösteriyor. Açık Kuran API deposunda CC BY-NC-SA 4.0 beyanı var. Bu koşullar ve metinlerin kendi hak sahipliği, Mahfuz kodundan bağımsız kaydedilmeli. [Mahfuz README ve kaynaklar][mahfuz-readme] · [Açık Kuran API açıklaması][acik]

**Somut örnek.** Ham Fâtiha dosyalarında `verses` dizisi ve `v` (âyet no), `t` (metin), `p` (sayfa), `j` (cüz), `h`, `rk` (rükû), `m` (menzil) alanları var. Betik `h` değerini Tanzil’in rubʿ sınırlarından alıyor. Veritabanına aktarımda bu değer `hizb_number` adına yazılıyor. Arşivde alan adı rubʿ anlamını korumalı. Aynı şekilde, `simple` dosyasındaki Fâtiha metni örneğinde harekeler bulunuyor. Biçim adını, harekesiz arama türevinin kanıtı olarak kullanmayın. Tefsir örneğinde `sûre:âyet` anahtarı, `textHtml`, `textPlain` ve şemada isteğe bağlı `groupKey` kullanılıyor. Diyanet tefsiri için veri hazırlama betiği, Kur’an Yolu sayfasından alınan HTML’yi kaynağıyla ilişkilendirmeye imkân veriyor. [Ham Osmanî örnek][mahfuz-uthmani] · [Ham sade yazı örneği][mahfuz-simple] · [Tanzil dönüştürücüsü][mahfuz-convert] · [LibSQL aktarımı][mahfuz-import] · [Ham tefsir örneği][mahfuz-tafsir] · [Tefsir kaynağı betiği][mahfuz-tafsir-fetch]

**Kamus için kritik ayrım.** `generate-wbw-tr-patch.ts` betiği, Quran.com’un İngilizce kelime karşılıklarından MyMemory aracılığıyla Türkçe yama üretmeyi tarif ediyor. Aynı konumdaki yama JSON’u incelendi. `build-wbw-oc.ts` ise Ömer Çelik mealini kelime konumlarına Claude API ile hizalıyor. İnceleme sırasında Fâtiha için bu ikinci betiğin belirtilen çıktı yolunda erişilebilir bir dosya görülmedi. Arşiv kamusunda bu iki yöntemden çıkan karşılıklar insan onaylı sözlük veya müellifin kelime açıklaması statüsüne alınmamalı. Aday yöntem, seçilmiş âyet ve kelime konumunun yanında baskı ve pasajı belirli insan kaynaklı izahları göstermektir. [Türkçe yama betiği][mahfuz-wbw] · [Yama dosyası][mahfuz-wbw-data] · [Claude hizalama betiği][mahfuz-oc]

**Pilot kararı.** README MIT beyanında bulunuyor. İncelenen kökte bağımsız `LICENSE` veya `LICENSE.md` dosyası doğrulanamadı. Kod yeniden kullanılacaksa kapsamı ve taşınacak bildirim metni, meal/tefsir/ses/font ve API verilerinin haklarıyla birlikte dosya bazında belirlenmeli. Uygulamanın iki metin biçimini, meali ve tefsiri yan yana gösteren okuma mantığı değerlendirilebilir. Sağlanan doğrulama betiği daha çok satır sayısı ve temel bütünlük koşullarını kontrol ediyor. Söz dizimi, kaynak baskı ve karakter düzeyinde karşılaştırma arşivin kendi kontroline ihtiyaç duyuyor. [Lisans beyanı][mahfuz-license] · [Doğrulama betiği][mahfuz-verify] · [Tanzil metin koşulları][tanzil]

## Ortak kabul kaydı

Her aday için kaynak adresi, Git commit/etiket, dosya yolu ve sağlama toplamı, üst kaynağın sürümü, içerik türü, dil, yayımcı/çevirmen, rivayet veya baskı, pasaj konumu, yeniden kullanım koşulu ve insan kontrolünün durumu tutulmalı. İlk karşılaştırmada Kur’an için Fâtiha, sûre başı besmelesi ve sayfa sınırı örnekleri, hadis için Buhârî’nin başlangıç bölümü ve Müslim 223 kullanılabilir. Gaitco ve Mahfuz’un Arapça âyet dosyaları Tanzil’in iki teknik dağıtımı olarak kaydedilebilir. Mushaf ve basım karşılaştırması için adı ve rivayeti belirli bir basım referansı gerekiyor. [Medine Mushafı basım dosyaları][mushaf-print]

[gait-prov]: https://github.com/gaitco/quran-database/blob/4e0cb3414fa3993666a1bf910de45a585ab314d2/docs/provenance.md
[gait-arch]: https://github.com/gaitco/quran-database/blob/4e0cb3414fa3993666a1bf910de45a585ab314d2/docs/architecture.md
[gait-schema]: https://raw.githubusercontent.com/gaitco/quran-database/4e0cb3414fa3993666a1bf910de45a585ab314d2/schema/sqlite/schema.sql
[gait-sql]: https://github.com/gaitco/quran-database/blob/4e0cb3414fa3993666a1bf910de45a585ab314d2/data/quran.sql.zip
[gait-db]: https://github.com/gaitco/quran-database/blob/4e0cb3414fa3993666a1bf910de45a585ab314d2/quran.db.gz
[gait-check]: https://github.com/gaitco/quran-database/blob/4e0cb3414fa3993666a1bf910de45a585ab314d2/scripts/checksum_text.py
[gait-license]: https://github.com/gaitco/quran-database/blob/4e0cb3414fa3993666a1bf910de45a585ab314d2/LICENSE
[gait-ruku]: https://raw.githubusercontent.com/gaitco/quran-database/4e0cb3414fa3993666a1bf910de45a585ab314d2/data/rukus.json
[gait-ruku-notes]: https://github.com/gaitco/quran-database/blob/4e0cb3414fa3993666a1bf910de45a585ab314d2/data/README.md
[alquran]: https://alquran.cloud/api
[tanzil]: https://tanzil.net/docs/text_license
[mushaf-print]: https://qurancomplex.gov.sa/mushaf-printing
[qf-terms]: https://api-docs.quran.foundation/legal/developer-terms/
[hadith-readme]: https://github.com/AhmedBaset/hadith-json/blob/70b83d6d21995bb32f8d7271cd75501be5a922a7/README.md
[hadith-scrape]: https://github.com/AhmedBaset/hadith-json/blob/70b83d6d21995bb32f8d7271cd75501be5a922a7/src/helpers/scrapeData.ts
[hadith-bukhari]: https://raw.githubusercontent.com/AhmedBaset/hadith-json/70b83d6d21995bb32f8d7271cd75501be5a922a7/db/by_chapter/the_9_books/bukhari/1.json
[hadith-muslim]: https://raw.githubusercontent.com/AhmedBaset/hadith-json/v1.2.0/db/by_chapter/the_9_books/muslim/2.json
[hadith-build]: https://github.com/AhmedBaset/hadith-json/blob/70b83d6d21995bb32f8d7271cd75501be5a922a7/src/index.ts
[hadith-package]: https://github.com/AhmedBaset/hadith-json/blob/70b83d6d21995bb32f8d7271cd75501be5a922a7/package.json
[hadith-releases]: https://github.com/AhmedBaset/hadith-json/releases
[sunnah-about]: https://sunnah.com/about
[sunnah-dev]: https://sunnah.com/developers
[sunnah-muslim]: https://sunnah.com/muslim:223
[kahf-readme]: https://github.com/you0ssef/Kahf/blob/b66d29688d64336a68849ed6ca78ea2ba860b9bc/README.md
[kahf-en]: https://github.com/you0ssef/Kahf/blob/b66d29688d64336a68849ed6ca78ea2ba860b9bc/README-en.md
[kahf-compare]: https://github.com/you0ssef/Kahf/compare/70eb1278c785b2d1d43b88d443e05d0c8066e430...b66d29688d64336a68849ed6ca78ea2ba860b9bc
[kahf-mushaf]: https://github.com/you0ssef/Kahf/blob/b66d29688d64336a68849ed6ca78ea2ba860b9bc/r/mushaf/colored-mushaf.zip
[kahf-license]: https://github.com/you0ssef/Kahf/blob/b66d29688d64336a68849ed6ca78ea2ba860b9bc/README-en.md#license
[kahf-releases]: https://github.com/you0ssef/Kahf/releases
[mahfuz-readme]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/README.md
[mahfuz-uthmani]: https://raw.githubusercontent.com/theilgaz/mahfuz/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/public/quran/uthmani/1.json
[mahfuz-simple]: https://raw.githubusercontent.com/theilgaz/mahfuz/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/public/quran/simple/1.json
[mahfuz-convert]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/scripts/convert-tanzil.ts
[mahfuz-import]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/scripts/import-quran-text.ts
[mahfuz-tafsir]: https://raw.githubusercontent.com/theilgaz/mahfuz/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/public/tafsir/diyanet/1.json
[mahfuz-tafsir-fetch]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/scripts/fetch-tafsir-diyanet.ts
[mahfuz-wbw]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/scripts/generate-wbw-tr-patch.ts
[mahfuz-wbw-data]: https://raw.githubusercontent.com/theilgaz/mahfuz/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/public/wbw-tr-patch.json
[mahfuz-oc]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/scripts/build-wbw-oc.ts
[mahfuz-license]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/README.md#license
[mahfuz-verify]: https://github.com/theilgaz/mahfuz/blob/993e6887b2364fc8fd6d67336bcb697464c76ebd/apps/web/scripts/verify-data.ts
[acik]: https://github.com/acik-kuran/acikkuran-api#license
