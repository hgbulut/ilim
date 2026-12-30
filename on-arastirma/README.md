# İslâm ilimleri arşivi ön araştırması

24 Kasım 2026

Güncel uygulama önceliği [Kur’an altyapısı](07-kuran-altyapisi-plani.md). Aşağıdaki okuma seçenekleri ilk ön araştırmanın kayıtlarıdır.

İlk karar, bütün arşivin hangi konu, kaynak ve doğrulama düzeniyle büyüyeceği. Önerim **iman ve amel ilişkisine dair küçük bir akâid ve kelâm pilotu** ile başlamak. Bu konu bir âyetin, klasik metinlerin, bir şerhin ve farklı dil karşılıklarının aynı panelde nasıl bağlanacağını sınamaya elverişli. Pilotun başarısı, bulgu sayısından önce her kaydın gösterilebilir bir dayanağa dönüşmesiyle ölçülür.

## Araştırma dosyaları

| Dosya | İçerik |
| --- | --- |
| [Araştırma usulü](01-arastirma-usulu.md) | Türkçe ve Arapça usul eserleri, bir eserin izlenebilir biçimde okunması ve iddia doğrulama düzeni. |
| [Kaynak haritası](02-kaynak-haritasi.md) | Türkiye ve İslâm dünyasındaki kurumlar, uluslararası yazma koleksiyonları, dijital metinler ve modern akademik tarama yolları. |
| [Eserler ve âlimler](03-eserler-ve-alimler.md) | Akâid ve kelâm başta olmak üzere farklı ilim dallarından kaynaklı klasik eser adayları, neşir ve nispet örnekleri. |
| [Üç dilli kamus](04-uc-dilli-kamus.md) | Arapça, Türkçe ve İngilizce başvuru kaynakları, anlam ve tanıklık modeli, doğrulanabilir bir âyet örneği. |
| [Klasör ve panel](05-klasor-ve-panel.md) | Veri modeli, klasör yapısı, ekranlar, teknoloji seçenekleri ve kabul ölçütleri. |
| [Verilen kaynaklar ve tasarım incelemesi](06-verilen-kaynaklar.md) | Veri depoları, başvuru kaynakları, Kur’an arayüzleri ve Solid Glass temasının kaynak kaydı. |
| [Kur’an altyapısı uygulama planı](07-kuran-altyapisi-plani.md) | Güncel öncelik. Esas metin seçimi, âyet kimliği, aktarım denetimi ve ilk Kur’an ekranı. |
| [İslam Arşivi Kütüphanesi](08-islam-arsivi-kutuphanesi.md) | Windows paketi, klasik eser kataloğu, neşir örneği ve aktarım olanakları. |
| [Fıkıh mesele dosyası](09-fikih-mesele-dosyasi.md) | Abdestte niyet örneği üzerinden metin, nakil, hâşiye ve araştırmacı değerlendirmesini ayıran taslak ve boş fiş. |
| [Fıkıh usulü araştırma planı](10-fikih-usulu-plani.md) | Yedi aşamalı çalışma düzeni, [Türkçe ve Arapça kaynak rehberi](10a-usul-okumalari.md), [niyet denemesi ve inceleme fişi](10b-niyet-ve-inceleme-fisi.md), [Arapça pasaj kayıtları](10c-arapca-pasajlar.json). |

## Başlangıç seçenekleri

| Seçenek | İlk çalışma | Sınanan iş |
| --- | --- | --- |
| **A · Akâid ve kelâm pilotu** | Hucurât 49/14, Tahâviyye ve seçilecek ikinci bir klasik akâid veya kelâm metni. Bir Tahâviyye şerhi ve onun yazma görüntüsüyle katalog bağı. Türkçe ve İngilizce karşılıkları yalnız kullanıldıkları bağlamda kaydetme. | Arşiv, ilmî okuma ve kamus aynı küçük çalışma üzerinde denenir. |
| **B · Önce ana kaynak kataloğu** | Kur’an ve tefsir, hadis, fıkıh, kelâm, tasavvuf, dil ve tarih için farklı dönem ve bölgelerden ilk çalışma baskılarının seçilmesi. Her kolun tarama ve edinim durumunu görünür kılma. | Kapsam, boşluklar ve eser kimlikleri erken görülür. Derin pasaj okumaları sonraki adımda başlar. |
| **C · Önce kamus** | `إيمان`, `تصديق`, `إقرار` ve `عمل` maddelerinde lugat, âyet, ıstılah ve tercüme tanıklıklarının kaynaklı girişi. | Üç dilde anlam, tanıklık, çeviriyazı ve arama kuralları öncelik kazanır. |

## Önerilen ilk uygulama

**A ile yerel Python ve SQLite paneli.** Tarayıcıda açılan tek panel, ilk kayıtta eser, neşir, yazma, pasaj ve kamus ilişkisini gösterebilir. Rust ve Tauri seçeneği, Windows kurulum paketi erken bir ihtiyaç olduğunda ayrıca değerlendirilebilir. İlk uygulama için [panel seçenekleri ve kabul ölçütleri](05-klasor-ve-panel.md) kullanılabilir.

Pilot sonunda bir okuma notundan tam kaynak konumu açılabilmeli, bir terimin farklı bağlamları ve karşılıkları kaynaklarıyla görülebilmeli, bir nispet ihtilafı delilleriyle saklanabilmeli. Katalog ve not ilişkileri dışa aktarılıp ayrı klasöre geri yüklenebilmeli. Hacim ve bölge kapsamı, bu düzen örnek kayıtlarla çalıştıktan sonra büyütülebilir.

Bu ön araştırma, kaynak ve neşir adaylarını gösterir. Klasik metinlerin pasaj incelemesi, çalışma baskısı seçimi ve panel kurulumu başlangıç yolu seçildikten sonraki iş kalemleridir.
