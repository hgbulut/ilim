# İlim araştırma arşivi

İslâm ilimleri kaynaklarını kataloglamak, metinleri sayfa veya varak düzeyinde dayanaklandırmak ve kişi, eser, konu, terim ve söz ilişkilerini görmek için yerel bir kontrol paneli. İlk açılışta Kur’an okuyucusu Tanzil Uthmani 1.1 metniyle hazırlanır. Araştırma kayıtları kullanıcı çalıştıkça oluşur. İnceleme listesi dış kaynaklara ve değerlendirme dosyalarına bağlantı verir.

## Windows’ta açma

[Sürümler](https://github.com/hgbulut/ilim/releases) bölümünden **Ilim.exe** dosyasını indirip çalıştırın. Windows x64 için hazırlanmış imzasız bir uygulamadır. Tarayıcıda yalnız bu bilgisayara açık bir panel başlatır. Küçültülen İlim penceresinden paneli yeniden açabilir veya sunucuyu kapatabilirsiniz. 8765 üzerinde İlim zaten çalışıyorsa açık panele bağlanır.

Kaynak klasörünün kökündeki EXE, mevcut `yerel-veri/ilim.sqlite3` dosyasını ve yerel ek paketleri kullanır. EXE tek başına çalıştırıldığında kayıt yeri `%LOCALAPPDATA%/Ilim/yerel-veri/ilim.sqlite3` olur. Yerel kayıtları aktarmak için önce yedek alın. İlerleme işaretleri kullanılan tarayıcının profiline bağlıdır.

Herkese açık dağıtımda özel notlar, yerel veritabanı, oturumlar, İslam Arşivi masaüstü paketi ve ek meal koleksiyonları bulunmaz. Aşağıdaki ek koleksiyon açıklamaları bu dosyaları ayrıca edinmiş kurulumlar içindir. Kur’an metni [Tanzil Project](https://tanzil.net/) Uthmani 1.1 sürümüdür. [Dağıtım şartları](https://tanzil.net/docs/Text_License) ve özgün bildirimler dosyalarda korunur.

Kaynak koddan EXE oluşturmak için aşağıdaki kurulumdan sonra aynı sanal ortamda `python -m pip install pyinstaller==6.22.3` ve `python paketle.py` komutlarını çalıştırın. Çıktı `dist/Ilim.exe` olur. `Ilim.exe --self-test` geçici veritabanı kullanır.

## Paneli açma

İlk kurulumda, Python 3.12 veya üstüyle `İlim` klasöründen aşağıdaki komutları çalıştır.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r uygulama\requirements.txt
.venv\Scripts\python.exe -m uygulama
```

Bağımlılıklar zaten kuruluysa `python -m uygulama` yeterlidir. [İlim paneli](http://127.0.0.1:8765) aynı bilgisayardaki tarayıcıdan açılır. Başka bir yerel port için `--port` seçeneğini kullan. `Ctrl+K` arşiv aramasını açar.

## Fıkıh usulü

16 ders Türkçe ve Arapça paralel okunabilir. [İlk dersin Arapça çözümlemesini aç](http://127.0.0.1:8765/#usul/ders/soru/arapca). Dersin üstünden dili seç. İbaredeki bir kelimeye basarak anlamını, kökünü, veznini ve i‘rabını incele. Edatları ve klasik metni açıp kaynakla karşılaştır. “İbarede bul” alıştırmalarındaki ilerleme ders sorularından ayrı tutulur. [Ders düzeni ve ilmî kontrol adımları](arsiv/usul/README.md).

[Türkçe–Arapça ihtisas kâmusu](http://127.0.0.1:8765/#usul), [ilk ders](http://127.0.0.1:8765/#usul/ders/soru) ve [müelliflere göre kapsam](http://127.0.0.1:8765/#usul/kapsam) aynı metinleri kullanır. Kâmusun kendi arama alanı Türkçe ve Arapça terim, müellif ve ilmî çevre adlarını tarar. “Künye ve kontrol” bölümünde baskı bildirimi ile tarama kontrolü ayrı gösterilir. Doğru cevaplanan derslerin ilerlemesi bu tarayıcının yerel deposundadır. “Tekrar çalış” yalnız ilgili dersin tamamlanma işaretini kaldırır.

Bu başlangıç seçkisinin açıklamaları ve alıştırmaları ilmî inceleme bekleyen eğitim taslaklarıdır. Kullanıcının SQLite arşivine otomatik görüş veya eser eklenmez. [Kapsam, veri düzeni ve inceleme sırası](arsiv/usul/README.md).

## Kayıt ve kaynak kontrolü

Bir esere birden fazla neşir veya yazma nüsha bağlanabilir. Künye ve isim varyantları dil, biçim ve varsa çeviriyazı şemasıyla girilir. Konu ağacında üst ve alt konular, ilişki ağında ise türü ve yönü belli bağlantılar görünür. Pasaj, beyan, âyet ve hadis kayıtları özgün metni ayrı bir alanda saklar.

Bir araştırma kaydını kaynakla kontrol edilmiş olarak işaretlemek için önce kullanılan neşir, nüsha veya başvuru kaynağının kimliğini incele. Ardından basılı sayfa, varak ya da sabit numarayla dayanak ekle ve karşılaştırmayı kaydet. Eserin müellifi, muhakkiki, mütercimi, sözün sahibi ve nakledeni farklı ilişki türleridir. Müelliflik iddiası ve nispet ayrı ayrı kayda alınabilir. Kaynak veya metin sürümü değişirse önceki dayanak geçmişte görünür ve ona bağlı inceleme durumu yeniden açılır.

Bir silsilede kişilerin sıraya nasıl yerleştirildiği ve her halkanın dayanağı kaydedilir. Âyet sayım sistemi, kıraat ve metin sürümü ile hadis numaralandırma sistemi, kaynakların kendi künyelerine göre girilir. **Kaynakla kontrol edildi** durumu, belirli bir kayıt ve dayanak için insan incelemesini gösterir. Hadis derecelendirmeleri ayrıca kimin görüşü olduğu ve kaynağıyla kayda alınabilir.

## İslam Arşivi ile kaynaklı araştırma

1. [Kaynaklı araştırma](http://127.0.0.1:8765/#arastirma) ekranını normal tarayıcıda açın. **İslam Arşivi’ne bağlan** ile [resmî MCP hizmetine](https://islamarsivi.com/yapay-zeka/baglan/) geçin. İzin ekranında İlim Araştırma Arşivi için kütüphane okuma yetkisini kontrol edin. Parola yalnızca sağlayıcının sayfasına girilir. İlim’e dönüş için yerel panel açık kalmalıdır.
2. Bağlandıktan sonra arama araçlarını sunucudan gelen liste belirler. Yalnız gönderdiğiniz arama alanları servise gider. Yanıtın ilgili kısmını seçip **İnceleme notu oluştur** ile kaynak künyesini tamamlayın. Sonuç metni en fazla 30 dakika boyunca son 12 arama arasında bellekte tutulur. Geçmişe seçili alıntı, arama alanları, araç, erişim anı ve sonuç metninin SHA-256 özeti eklenir. Arama alanları da yerel arşiv yedeğine girer.
3. **Araştırma sorusu hazırla** yerelde çalışır. Soruyu yeni bir İlim proje sohbetinde kullanabilirsiniz. Bu klasördeki `.codex/config.toml` yalnız bu proje için yerel MCP aracısını tanımlar. İlim ile aynı Windows oturumunu kullanır. Codex'e İlim veritabanını sunmaz. Araçlar bağlantıdan sonra yeni proje sohbetinde yüklenir. Proje taşınırsa yapılandırmadaki Python ve çalışma klasörü yolları güncellenmelidir.
4. **Bağlantıyı kes** erişim belirtecini iptal etmeyi dener ve yerel oturumu kaldırır. [Resmî bağlantılar](https://islamarsivi.com/yapay-zeka/baglantilarim/) sayfasından izni de kontrol edebilirsiniz. Sadece `library:read` istenir. Çevrimdışı erişim izni istenmez. Oturum süresi dolduğunda yeniden bağlanın. Bağlantı bilgileri Windows DPAPI ile kullanıcının yerel uygulama klasöründe tutulur.

**Sayfa oku** ekranında kitap numarasını ve kütüphanenin dijital sıra numarasını girin. Basılı sayfadan başlıyorsanız önce **Basılı sayfayı bul** aracını kullanın. **Baskı ve PDF konumunu getir** düğmesi kitap numarasıyla künyeyi sorgular. Cilt ve basılı sayfa mevcutsa bunları da kütüphaneye gönderir. PDF konumunu ancak aynı kitap, cilt, basılı sayfa ve dijital sayfa için tek bir eşleşme varsa ekler. Not kaydedildiğinde bu ek sorguların bilgileri ve varsa baskı uyarısı kayıt geçmişinde saklanır. PDF sıra numarası tek başına aynı baskıyı kanıtlamaz.

**Alıntıyı doğrula** aracında İlim, sağlayıcının sonucunun yanında karakter dizisini de karşılaştırır. Harekelerin kodlanma sırası değiştiyse Unicode eşdeğerliğini ayrıca belirtir. Özgün alıntı için sayfa metnini açıp ilgili kısmı seçin. İlim seçili sayfada aynen geçmeyen alıntıları kaydetmez. Neşir ve sayfa kontrolü araştırmacıya aittir. Yapay zekâ yorumlarını özgün alıntı alanından ayrı tutun. [Yayıncının veri açıklaması](https://mcp.islamarsivi.com/verileriniz/).

## İslam Arşivi ve okuma masası

[İslam Arşivi paneli](http://127.0.0.1:8765/#kutuphane) kitaplık erişimini ve yerel araştırma notlarını bir araya getirir.

1. **Okuma masası** Windows’ta resmî web kataloğunu solda, yerel İlim defterini sağda açar. Bir kitap açıp **Kitabı nota ekle** düğmesini kullanın. Kitap sayfasında seçili metnin sağ tıklama menüsünde **İlim’e alıntı ekle** görünürse metin de forma gelir. Sayfa başlığından ayrılabilen eser ve müellifi kontrol edin. Katalog bağlantısı sayfa numarasını her zaman içermez.
2. **Tüm kitaplar** resmî masaüstü uygulamasını ayrı bir Sandboxie penceresinde açar. Ek koleksiyonları okuyucuda seçin. Kitaplar ve çevrimdışı indirmeler bu uygulamada yönetilir. Web kataloğunun kapsamı farklıdır. [Yayıncının açıklaması](https://islamarsivi.com/masaustu-kutuphane/) ve [kullanım koşulları](https://islamarsivi.com/telif/).
3. Araştırma Defteri’nden Markdown çıktısını yalıtılmış **Masaüstü** klasörüne kaydedin. İlim’de **Defterden al** ile bu klasördeki dosyayı seçin. Kendi bilgisayarınızdaki UTF-8 dosyayı seçmek veya metni yapıştırmak da mümkündür. Üst sınır 100.000 karakterdir. Birden çok alıntı varsa her seferinde birini seçin. Dosyanın tamamı seçilen pasajın geçmişine kaydedilir. Aynı dosyadaki aynı alıntı ikinci defa eklenmez.
4. **Yeni not** elle giriş içindir. Eser, başlık, alıntı veya kişisel yorum ve geri dönülebilir bir konum gerekir. İlim dalı, konu, baskı, cilt, basılı sayfa, bağlantılar ve varsa âyet adresini ayrı alanlara işleyin. Mevcut neşri yalnız eşleşmeyi kontrol ettiğinizde seçin. Aktarım, müellif veya neşir için kendiliğinden bir otorite kaydı açmaz.
5. **İncelemeye ekle** pasajı ve kaynak dayanağını tek işlemde oluşturur. **Kaydı aç → Geçmiş** içinde ilk aktarım, **Dayanaklar** içinde kaynak ve sürüm bilgileri bulunur. **İncele** mevcut kaynak kontrol kurallarını uygular. Sonradan değiştirilen içeriğin dayanakları yeniden kontrol edilir.

Okuyucunun yalıtılmış dosyaları geçici klasördedir. Kutuyu temizlemeden önce dışa aktarılan notları İlim’e alın ve veritabanını yedekleyin. Bu bilgisayardaki önceden yapılandırılmış `IlimKitap106` kutusu boşaltılırsa, 7-Zip ve aynı 1.0.6 kurulum dosyasıyla okuyucu yeniden hazırlanabilir. Komut mevcut okuyucunun üzerine yazmaz. Okuma masasının derlenmesi .NET 10 SDK, çalışması Windows Desktop Runtime 10 ve Edge WebView2 gerektirir.

```powershell
.\.venv\Scripts\python.exe -m uygulama.library_desktop
dotnet publish uygulama/okuma-masasi/OkumaMasasi.csproj -r win-x64 -c Release --self-contained false -o yerel-veri/okuma-masasi --nologo
```

## Kur’an metni ve araştırma verisi

[Kur’an okuyucusu](http://127.0.0.1:8765/#quran) 114 sûre ve Kûfe sayımına göre 6.236 âyet içerir. Sûre başlarındaki 112 numarasız besmele sürümün XML yapısına uygun biçimde ayrıca gösterilir. Âyet adresiyle, birebir Arapça metinle veya harekesiz arama alanından erişilebilir. Bir kelime seçildiğinde harfleri, harekeleri, işaretleri ve Unicode konumları açılır. **Arşiv kaydı oluştur** seçili âyete metin sürümü sabit bir arşiv kaydı ve kaynak dayanağı bağlar.

Esas paket **Tanzil Uthmani 1.1**, Âsım kıraati ve Hafs rivayeti için kullanılan Osmanî dizidir. XML ve numaralı TXT 6.236 adresin tamamında eşleşti. SQLite’ta karakterlerden kaynak dizenin yeniden kurulması ve kelime konumlarının kaynakla eşleşmesi tüm metinde sınandı. Teknik sayımlar, dosyadaki boşluk ve işaret ayrımına göre yapılan Unicode çözümlemesinden gelir. [Tanzil kaynak fişi](arsiv/kuran/tanzil-uthmani-1.1/manifest.json) · [Tanzil kullanım koşulları](https://tanzil.net/docs/Text_License)

Quran.ws’nin Kral Fehd Kompleksi Hafs v3.0 temelli dijital aktarımıyla 6.236 âyet adresi eşleşti. Bu ikinci kontrolde ham ve NFC dizileri ile Unicode harf sınıfı karşılaştırıldı. Sonuçlar iki dijital aktarımın yazım ve kodlama farklarını incelemek için saklanır. Mushaf görüntüsü üzerinden ilmî karşılaştırma ayrı bir çalışmadır. [Karşılaştırma raporu](arsiv/kuran/tanzil-uthmani-1.1/comparison.json) · [İkinci dijital aktarım](https://github.com/quran-ws/quran-text/blob/main/data/mushaf/hafs.json)

- **Kaynak ve dışa aktarım** bölümünde özgün XML, TXT ve üstveri dosyaları ile âyet, kelime ve karakter JSONL çıktıları bulunur. JSONL’nin ilk satırı kaynak bilgisi ve özgün Tanzil telif bildirimini taşır. Numarasız sûre başı besmelelerinde `ayah` değeri `null` olur.
- Karakter konumu Unicode kod noktası sırasına göre sıfırdan, kelime ve harf sırası birden başlar. Kelime son konumu hariçtir. Sûre başı, bölüm ve secde işaretleri ve boşluklar da kaynak dizideki konumlarını korur.
- Çalışma SQLite dosyasındaki `quran_editions`, `quran_files`, `quran_surahs`, `quran_units`, `quran_words`, `quran_characters` ve `quran_parts` tabloları araştırma sorgusuna açılabilir. `quran_notes` tablosu, âyetten arşiv kaydına geçişi tutar. [Kur’an API tanımı](http://127.0.0.1:8765/api/docs)

### Kâmus, kelime çevirisi ve mealler

[Türkçe–Arapça kâmus](http://127.0.0.1:8765/#kamus), kaynaklı maddeler ile Kur’an’daki kelime, sözlük başı ve kök kullanımlarını arar. Yer ve künye belirterek yeni madde eklenebilir. Kur’an’daki bir sonuca tıklamak okuyucuda aynı kelimeyi seçer.

Üç Türkçe mealin Tanzil sürümleri numaralı âyetlerin tamamında karşılaştırılabilir. **Kur’an Yolu’nda aç** seçili âyeti Diyanet’in resmî portalına bağlar. Her mealin dijital sürümü ve kullanım koşulları ayrı gösterilir. Kelime çevirisi Türkçe pilot veridir. Bir karşılık için âyet adresi, kelime adedi ve yazım eşleşmesi aranır. Bu nedenle iki kaynak 112:3’ü farklı böldüğünde Türkçe eşleme boş bırakılır. Quranic Arabic Corpus’un Arapça kök ve morfoloji bilgisi aynı kelime konumu üzerinden bağlanır.

**IslamArsiviKutuphanesi · Meal kaynaklarını karşılaştır** bölümünde seçili âyetin iki bağımsız meal kaynağı yan yana açılır. EXE’nin özgün dosyaları ve QuranEnc yayıncı sürümleri ayrı seçilebilir. **Kaynak incelemeleri** panelindeki koleksiyon tablosu içerik sınıfını, kopya türünü, karşılaştırmayı ve inceleme durumunu gösterir. İnceleme durumu ilgili kaynak fişinden düzenlenir. [Koleksiyon ve inceleme](http://127.0.0.1:8765/#references/islamarsivi)

### Fâtiha kaynak pilotu

[Fâtiha okuyucusunda](http://127.0.0.1:8765/#quran/1/2/1) bir kelimeyi seçerek QUL’un Türkçe karşılığına, Quranic Arabic Corpus çözümlemesine ve o konum için fişlenmiş klasik sözlük veya gramer bölümüne ulaşabilirsiniz. **Sûrenin kaynak kapsamı** her âyetin kaç kelimesine dayanak bağlandığını gösterir. Aynı kelimeye birden fazla madde bağlandığında o konum bir kez sayılır. Her madde kendi eserinde açılır. Kök, zamir ve edat hakkındaki başvurular kelimenin bütününe verilen Türkçe karşılıktan ayrı tutulur.

Fâtiha’daki dört kelime konumu için Vankulu Lügati ve Mütercim Âsım’ın Kâmûsu’l-Muhît Tercümesi’nden altı Arapça–Osmanlı Türkçesi madde bağlantısı da bulunur. [Yazma Eserler Kurumu neşir fişi](arsiv/kuran/calisma-kaynaklari/fatiha-yek.json)

Fâtiha’nın **Türkçe mealler** bölümünde Halil Altuntaş ve Muzaffer Şahin’in hazırladığı Diyanet İşleri Başkanlığı 12. baskısının (Ankara, 2011) ilgili sayfası açılır. Sayfa numaraları basılı esere ve PDF’ye göre ayrı gösterilir. Baskının 2–4 ve 6–7 için verdiği ortak meal parçaları korunur. **Satır arası tercüme** bölümünde Suat Ünlü’nün TİEM 73 neşrinde yedi âyetin yeri kayıtlıdır. QUL örneğinde mütercim adı belirtilmemiştir. TİEM 73 neşrine verilen atıflar âyet ölçeğindedir. [Baskı fişi](arsiv/kuran/calisma-kaynaklari/fatiha-meal.json) · [Satır arası neşir fişi](arsiv/kuran/calisma-kaynaklari/fatiha-kelime-tanigi.json)

### Âyet ilişkileri ve çalışmalar

Okuyucuda seçili âyetin **Âyet ilişkileri ve çalışmalar** bölümü kaynak künyesi, pasaj konumu ve isteğe bağlı hedef âyet ile çalışma kaydeder. Kullanıcı eklemeleri taslak olarak görünür. İbn Âşûr gönderme adaylarında tefsir grubu, hedef âyet ve veri seti konumu saklanır. İlk çalışma kayıtlarında İbn Kesîr ve İbn Âşûr’un dijital tefsir pasajları kaynak olarak gösterilir.

 [Çalışma kaynağı fişleri](arsiv/kuran/calisma-kaynaklari/manifest.json) · [Aktarım denetimleri](http://127.0.0.1:8765/api/quran/study-sources)

## Yerel veri ve yedek

Çalışma veritabanı `yerel-veri/ilim.sqlite3` dosyasıdır. Çalışma masasındaki **Dışa aktar**, araştırma kayıtlarını ve ilişkilerini geçmişle birlikte UTF-8 JSON olarak indirir. Kur’an veri katmanlarının ayrı JSONL çıktıları okuyucudadır. İslam Arşivi koleksiyonunun tam yedeği için SQLite dosyasına ek olarak `yerel-veri/islamarsivikutuphanesi-1.0.6` ve `arsiv/kaynaklar/islamarsivikutuphanesi-1.0.6` dizinlerini saklayın.

```powershell
python -m uygulama --backup .\ilim-yedek.sqlite3
```

Yedeği panelde açmak için `ILIM_ARCHIVE_DB` değişkenine o dosyanın yolunu verip paneli başlat. Yedeğin korunması gerekiyorsa açmadan önce çalışma kopyasını oluştur. Varsayılan arşive dönmek için değişkeni kaldır. Açılan dosya panelin aktif çalışma veritabanı olarak kullanılır.

```powershell
$env:ILIM_ARCHIVE_DB = (Resolve-Path .\ilim-yedek.sqlite3).Path
python -m uygulama --port 8766
Remove-Item Env:ILIM_ARCHIVE_DB
```

## Araştırma ve doğrulama

- [Araştırma usulü ve kaynak haritası](on-arastirma/README.md)
- [Verilen dış kaynakların incelemeleri](on-arastirma/06-verilen-kaynaklar.md)
- [Kur’an altyapısı uygulama planı](on-arastirma/07-kuran-altyapisi-plani.md)
- [Solid Glass açık tema lisansı](uygulama/web/solid-glass.LICENSE)

Veri bütünlüğü testleri geçici veritabanlarında çalışır.

```powershell
python -B -m unittest discover -s uygulama/tests -v
```
