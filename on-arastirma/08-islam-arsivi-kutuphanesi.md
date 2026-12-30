# İslam Arşivi Kütüphanesi 1.0.6

İlk inceleme 30 Kasım 2026, ayrıntılı denetim 1 Aralık 2026. Masaüstündeki `IslamArsiviKutuphanesi-1.0.6-x64.exe` dosyası, gömülü veriler ve yayıncının belgeleri önce arşiv olarak incelendi. Ardından ayrı bir Sandboxie Plus alanında çalıştırılarak tek notun Markdown çıktısı denendi.

## Dosya ve sürüm

| Alan | Gözlem |
| --- | --- |
| Boyut | 180.603.407 bayt |
| SHA-256 | `a4efeb38d842ee0e9e2e438d22d9880d90fa6b19a046022fdbd39ec7df504640` |
| SHA-512 (Base64) | `s31wKHwSYZWFIazfAcLVGgRfyfNbyoDiZKFpS2WVLdltisoJDWdjEa3qkEfkXCeN6sQ4RSw5dBT+ngusm2osDw==` |
| Kimlik | Windows üstverisi ve Electron paket bildirimi İslam Arşivi Kütüphanesi 1.0.6 gösteriyor. Dış paket NSIS. |
| İmza | Windows Authenticode sonucu `NotSigned`. Yayıncı kurulum rehberinde Windows paketinin imzasız olduğunu belirtiyor. |
| Yayıncı sürümü | Pakette belirtilen resmî güncelleme adresindeki `latest.yml` dosyasında 1.0.6 sürümü, aynı EXE adı, 180.603.407 bayt ve aynı SHA-512 değeri doğrulandı. İlk incelemedeki indirme uç noktası erişim hatası bu yolla aşıldı. |
| Arşiv denetimi | 7-Zip hem dış yükleyicide hem iç 7z paketi üzerinde bütünlük hatası bildirmedi. Bu denetim ve yayıncı özeti eşleşmesi, dosyanın kökeni ile paket bütünlüğünü kapsar. |

[Sürüm sayfası](https://islamarsivi.com/masaustu-kutuphane/) · [Kurulum rehberi](https://islamarsivi.com/masaustu-kutuphane/Islam-Arsivi-Kutuphanesi-Kurulum-Rehberi.pdf) · [Yayıncının güncelleme bildirimi](https://islamarsivi.com/indir/masaustu/kutuphane/latest.yml)

## Arşiv çalışmasındaki karşılığı

| Kullanım | Bulgular |
| --- | --- |
| Eser ve neşir tarama | Yayıncı 20.933 ana katalog kaydı bildiriyor. Sayı farklı baskıları ayrı sayıyor. Şâmile tasnifi, müellif ve dönem filtreleri, kök ve tam ibare araması var. |
| Künye doğrulama | İbn Kesîr’in tefsiri için çevrimiçi örnek, Sâmî b. Muhammed es-Selâme tahkikini, Dâru Taybe yayınevini, ikinci baskıyı, 1420/1999 tarihini ve sekiz cildi gösteriyor. Pasajın aynı baskının görüntüsünde doğrulanması ayrı inceleme konusu. |
| Araştırma notu | Paket içindeki kılavuz, atıflı notların Word, PDF ve Markdown çıktısını, ayrı bir Defter yedeğini ve BibTeX/CSL-JSON kaynak içe aktarımını belgeliyor. Bu çıktılar alıntı ve künye aktarımında değerlendirilebilir. Kitap kataloğunun toplu veri dışa aktarımı belgelenmiş bir seçenek olarak görülmedi. |
| Kur’an ve sözlük | Paketteki imlâî metin Tanzil Simple 1.1. XML 114 sûre ve 6.236 âyet içeriyor. İlim’deki Osmanî Tanzil metniyle yayın kökeni ortak. Uygulama, Medine görünümü için Kral Fehd Kompleksi Hafs v18 bildiriyor. Kılavuz Türkçe kelime meali ve Arapça–Türkçe sözlük işlevlerini gösteriyor. İncelenen künye ekranı ve kılavuzda kelime mealinin mütercimi, dayandığı baskı ve veri kullanım izni teyit edilemedi. |
| Çevrimdışı kitaplar | Listelenen pakette tam klasik eser kütüphanesi bulunamadı. Yayıncı çevrimdışı okumayı, seçilen kitapların uygulamanın İndirme Merkezi’nden alınmasıyla tarif ediyor. |

[Masaüstü özellikleri](https://islamarsivi.com/masaustu-kutuphane/) · [İbn Kesîr, neşir kaydı](https://islamarsivi.com/kutuphane/kitap/kitap-8473/) · [Yayın yöntemi](https://islamarsivi.com/yontem/)

İlim için en doğrudan kullanım, aranan ibareyi ve neşri bulmak, ardından neşir görüntüsünü açarak cilt ve sayfa konumunu doğrulamaktır. Eser türü ve müellif ilişkilerinde katalog ilk başvuru noktası olabilir. Yayıncının kullanım koşulları kaynaklı alıntıya izin veriyor, tam eser çoğaltma ve otomatik toplu veri çekme için yazılı izin istiyor. [İslam Arşivi kullanım koşulları](https://islamarsivi.com/telif/)

## Gömülü meal dosyalarının denetimi

Uygulama arşivinde 55 dile ait 73 sıkıştırılmış meal dosyası var. Her dosya boyut ve SHA-256 bakımından paket içindeki listeyle eşleşti. Her biri 6.236 âyet adresinde dolu metin taşıyor. Dipnotların âyet adresleri geçerli, dipnot taşıyan âyet sayıları paket içi listeyle aynı. Bu işlem dosya ve adres tutarlılığını ölçer.

İngilizce örneklerde Hilâlî–Han, Noor International Center ve Rowwad ayrı veri paketleri olarak bulunuyor. Üç kaynak da QuranEnc’in yayın dizininde var. Oradaki güncel dosyalarla masaüstü metninin sürüm eşitliği kurulmadı. İlim için İngilizce meal değerlendirildiğinde yayıncının sürüm ve kullanım şartlarıyla birlikte sunduğu dosya doğrudan başvuru noktasıdır. Gömülü çok dilli meal kümesinde Türkçe dosya bulunmadı. Bu küme, uygulamanın gösterdiği Türkçe kelime mealinin künyesini sağlamıyor. [QuranEnc yayın dizini](https://quranenc.com/en/home/index)

## Örnek eser ve pasaj kontrolü

**İbn Kesîr ve Fâtiha 1:7.** İslam Arşivi’nin kitap kartındaki Sâmî b. Muhammed es-Selâme tahkiki, Dâru Taybe ve 1420/1999 ikinci baskı bilgileri Vakfiyye’nin sunduğu birinci cilt künye görüntüsüyle eşleşti. C. 1, basılı s. 140 ve PDF s. 140’ta müfessirin Nisâ 4:69–70’i açıkça zikrettiği paragraf görüldü. İlim’deki âyet çalışmasının dijital dayanağı Kral Suûd Üniversitesi de aynı göndermeyi gösteriyor. Karşılaştırma bu pasaj ve baskı künyesiyle sınırlı. [İslam Arşivi kitap kartı](https://islamarsivi.com/kutuphane/kitap/kitap-8473/) · [Matbu künye](https://archive.org/download/FP43005/tqa1p.pdf#page=2) · [Pasajın sayfa görüntüsü](https://archive.org/download/FP43005/tqa1.pdf#page=140) · [Kral Suûd Üniversitesi aktarımı](https://quran.ksu.edu.sa/tafseer/katheer/sura1-aya7.html)

**Buhârî ve niyet hadisi.** İslam Arşivi’nin web kaydındaki 1 numara, Sunnah.com ve Diyanet’in Bed’ü’l-vahy 1 atfıyla örtüşüyor. Arapça isnadın başındaki râviler ve niyet ifadesi Sunnah.com aktarımında da görüldü. Bu kontrol hadis adresini kapsıyor. İncelenen İslam Arşivi web kaydında Türkçe çevirinin mütercimi ve cilt-sayfa künyesi saptanamadı. [İslam Arşivi Buhârî kaydı](https://islamarsivi.com/hadis/kaynak/sahih-i-buhari/) · [Sunnah.com kaydı](https://sunnah.com/bukhari:1) · [Diyanet atfı](https://www.diyanet.gov.tr/icerik/10217)

## Baskı görüntüsü, okuma ve not taşıma

Gömülü kılavuz, transkripsiyonun yanında taramayı açmayı, cilt seçmeyi, sayfayı atıf olarak Defter’e bağlamayı ve gerektiğinde dijital metin ile PDF sayfasını elle hizalamayı açıklıyor. Örneklerinde izin ve eşleme durumu baskıya göre değişiyor. *el-Akîdetü’l-Vâsıtıyye*’nin İbn Mâni‘ neşrinde PDF kaydetme ve çevrimdışı okuma gösteriliyor. Aynı eserin Eşref Abdülmaksûd neşri örneğinde tarama çevrimiçi okunabiliyor ve metinle baskı eşliği teyit edilmemiş. Gelibolulu Âlî’nin *Eyyühe’l-Veled Tercümesi* örneğinde çevrimdışı kopya uygulama içinde okunabiliyor. Bunlar paket kılavuzunda belgelenen örnekler. Sunucudaki güncel erişim ve indirme davranışları denenmedi. [Yayıncının kılavuz bağlantısı](https://islamarsivi.com/masaustu-kutuphane/Islam-Arsivi-Kutuphanesi-1.0.6-Kullanim-Kilavuzu.pdf)

### Markdown dışa aktarım denemesi

Uygulama, Sandboxie Plus’ın veri koruma ve güçlendirilmiş süreç yalıtımı açık olan ayrı bir alanında çalıştırıldı. Yazma denemesi yalnız alanın sanal klasöründe göründü ve ana sistemdeki okuma denemesi dosyası alandan açılamadı. Electron açılışında gereken uygulamaya özgü uyumluluk ayarı sadece bu deneme alanına uygulandı. Çevrimiçi katalogdan İbn Kesîr’in es-Selâme tahkikli metni açıldı. Fâtiha 1:7 tefsirindeki kısa ibare Araştırma Defteri’ne kaynağıyla eklendi ve Markdown olarak dışa aktarıldı.

| Çıktı bölümü | Gözlenen bilgi |
| --- | --- |
| Alıntının altındaki atıf | İbn Kesîr, eser adı, Sâmî b. Muhammed es-Selâme tahkiki, Dâru Taybe, Riyad, 2. baskı, 1420/1999, c. 1, s. 140. Matbu künye ve sayfayla uyumlu. |
| Kaynakça | Müellif, eser, muhakkik, yayınevi ve yıl var. Baskı numarası, cilt ve sayfa bu girdide yer almıyor. Basım yeri alanı `b.y.` olarak çıkıyor. Riyad bilgisi yayınevi metninin içinde yer alıyor. |
| Kaynağa dönüş | Uygulama içindeki atıf bağlantılı olarak göründü. Markdown dosyasında URL yer almıyor. |

İlim’e bir Markdown notu aktarılırken baskı ve pasaj konumu alıntının satır içi atfından alınabilir. Dosya özgün çıktıyla bayt düzeyinde eşleşiyor. [Özgün Markdown çıktısı](ibn-kesir-fatiha-1-7-sandboxie.md) · [Matbu künye](https://archive.org/download/FP43005/tqa1p.pdf#page=2) · [C. 1, s. 140](https://archive.org/download/FP43005/tqa1.pdf#page=140)

## İlim’e aktarım

Özgün Markdown alıntısı pasaj gövdesine aynen alındı ve Fâtiha 1:7’ye bağlandı. Dâru Taybe 2. baskısı neşir kaydında yer alıyor. Cilt 1, basılı sayfa 140, PDF sayfası 140 ve görüntü adresi pasajın dayanağında ayrı alanlar. `IslamArsiviKutuphanesi` kaydı dijital aktarım kaynağını gösteriyor. [Fâtiha 1:7 okuyucusu](http://127.0.0.1:8765/#quran/1/7)

EXE’deki 55 dile ait 73 meal dosyası özgün sıkıştırılmış baytlarıyla yerel araştırma arşivine alındı. QuranEnc’in aynı kodlu 73 yayıncı sürümü bildirimleri korunarak ayrı saklandı. Her çift 6.236 âyet adresinde metin ve dipnot bakımından karşılaştırıldı. 46 çift bütünüyle eşleşti. 27 çiftte bulunan farkların kapsamı envantere yazıldı. Âyet okuyucusunda iki kaynak seçilerek sürümleri ve dipnotlarıyla birlikte görülebilir. [Paket envanteri](http://127.0.0.1:8765/api/islamarsivi) · [QuranEnc yayın dizini ve kullanım koşulları](https://quranenc.com/en/home/index)

Tanzil Simple 1.1, üç mushaf gösterimi, kelime işaretleri ve 2.160 maddelik Elmalılı çalışma sözlüğü kaynak dosyalarıyla kaydedildi. Kullanım kılavuzu, sürüm notları, kılavuz görselleri ve hat görünümünün dizgi öğeleri belge ve dizgi sınıflarında kayıtlı. Her dosya veya dosya koleksiyonu için inceleme fişi bulunuyor. Paket ve yayıncı sürümleri ayrı inceleme durumlarına sahip. [Koleksiyon ve inceleme paneli](http://127.0.0.1:8765/#references) · [Tanzil kullanım koşulları](https://tanzil.net/docs/Text_License)

Yayıncı masaüstü kataloğunda 27.411 kayıt bildiriyor. Bunun 20.933’ü ana katalogda, 6.478’i Şîa kaynaklarında ve sayım farklı baskıları ayrı içeriyor. Katalog, eser, nüsha, tefsir, hadis, kelime meali, sözlük ve ansiklopedi başvuruları için kapsam fişleri açıldı. Bunlar çevrimiçi koleksiyonun kapsamını ve aktarım durumunu gösteriyor. İndirme Merkezi seçilen metinlerin masaüstü uygulaması içinde çevrimdışı okunmasını sağlıyor. İlim’e toplu aktarım için yazılı izin ve kullanılabilir yayıncı veri çıktısı bekleniyor. [Masaüstü katalog kapsamı](https://islamarsivi.com/masaustu-kutuphane/) · [İslam Arşivi koşulları](https://islamarsivi.com/telif/)
