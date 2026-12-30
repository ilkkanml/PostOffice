# PostOffice · Etkileşim kılavuzu

**Kapsam**  Windows kampanyası · Klavye ve fare · Unreal Engine 5.8.4

Bu kılavuz oyuncunun ne yaptığını, oyunun nasıl yanıt verdiğini ve işlemin hangi noktada geri alınabildiğini anlatır. Kampanyada [C · Sessiz Vardiya](hud.md) kullanılır.

## Yeni ekran için gereksinimler

1. **Sadeleştir.** Aynı eylemi açıklayan metinleri tek yerde topla. Satış riski, iptal yolu ve işlem sonucu gibi farklı anlamları koru.
2. **Ekrana sabitle.** Kalıcı bilgiler kameradan bağımsız dursun. Fareyi hızla çevirmek, duvara yaklaşmak veya karanlık bir odaya girmek tek başına metni kaydırmasın veya gizlemesin.
3. **Arka planı kaldır.** Oyun sırasında yazıların arkasındaki dolu renk bantlarını kaldır. Okunabilirliği aydınlık zarf, karanlık koridor ve ışık kesintisinde ayrı ayrı doğrula. Defterin, gişenin ve sahnedeki tabelaların yüzeyleri bu kapsamın dışında.

**Örnek**  Oyuncu bir istiften diğerine bakarken “Zarfı al” istemi aynı ekran noktasında kalır. Boş duvara döndüğünde bu istem sona erebilir. Bir hedefi tarif eden yön işareti hedefe göre hareket edebilir. Bu iki durum, kalıcı sayacın kaybolmasından farklıdır.

## Mevcut etkileşimler · Hızlı başvuru

| Kod | Oyuncunun amacı | Girdi | Sonuç veya geri dönüş |
|---|---|---|---|
| 01 | Çevreyi incelemek | WASD ve fare | Nişangâh merkezde. Erişim ve bakış açısı hedefi belirler. |
| 02 | Zarf almak ve bırakmak | E veya sol tık | Uygun zarf ele gelir. Tepside yeniden basınca yerleşir. |
| 03 | Presi çalıştırmak | E veya sol tık, ardından yeniden bas | Kamera prese yönelir. Kol iner, ısınma tamamlanınca kalkar. |
| 04 | Pulu sökmek | Sol tuşu basılı tutup sürükle | Bırakınca ilerleme korunur. Kopmadan önce sağ tık zarfı geri koyar. |
| 05 | Satış yapmak | Gişe 1’de E veya sol tık, bırak, tekrar bas | İlk basış teklif, ikincisi satıştır. Onay öncesi sağ tık iptal eder. |
| 06 | Vardiyayı yönetmek | Tab ve sol tık | Sağ tık geri döner. Tab menüyü kapatır. Esc oyun sırasında duraklatır. |
| 07 | Hattı yönetmek | Tab veya makinedeki düğme ve panel | Girişe bakıp yükle, çıkışa bakıp al. |
| 08 | Kanıtları ve çevreyi incelemek | Tab ve F | Tab menüsünden kanıtlara ulaş. F feneri açar ve kapatır. |

## Mevcut davranışlar ve istisnalar

### 01 · Bakış, hedef ve öğretici

- Serbest bakışta merkezin hangi nesneye baktığı önemlidir. Hedefin erişim dışında kalması, ödemenin başlaması ve menü açılması farklı durumlardır. Birinde geçerli olan istemi diğerine taşıma.
- Nişangâh zarf işlemi, satış veya açık menü sırasında gizlenir. Duraklatma menüsünden bilerek gizleme, fareyle bakarken oluşan görünürlük hatasından ayrıdır.
- Kampanya öğreticisinin ilk altı adımı Gişe 2’deki zarftan Gişe 1’deki satışa uzanır. İade veya iptalde eldeki duruma uygun adım geri gelir.
- 7/8 aşamasında ödeme bitince Gişe 1’in çekmecesindeki defteri E veya sol tıkla al. Uzaklaşırsan gişe işareti geri gelir.
- 8/8 aşamasında defterde Fiziksel ekipmanlar → Pul çantası → İncele → Satın al yolunu izle. İlk 1 P ile kapasite 1’den 2’ye çıkar. Tab menüsünden defteri yeniden açabilirsin. İlk başarılı geliştirme alımı öğreticiyi bitirir. Başka bir geliştirme de geçerlidir. Yetersiz bakiye, inceleme ve vazgeçme adımı bitirmez.

### 02–04 · Zarf, pres ve pul

- Başlangıçta elde bir zarf, çantada bir pul taşınır. Üstteki zarfı almak ile elde taşınabilecek miktar ayrı kurallardır. Çanta doluyken normal bir zarf alınamıyorsa oyuncuya satış veya kontrol yolunu göster.
- Bir basışı iki işlem için kullanma. Tepsiye bıraktıktan sonra tuşu bırak. Prese odaklanmak için E veya sol tık kullan. Kol hazır olduğunda yeni bir basışla indir. Isınma sırasında ilerleme görünür, kol kendiliğinden kalkar.
- Pul bükülerek ayrılır. Sürüklemeyi durdurmak iptal sayılmaz. Kopmadan sağ tık iade eder. Kopma tamamlandığında aynı sağ tık artık işlemi geri alamaz.
- Pulun sağ üstteki sayaca uçuşu korunur. Normal boş zarf masa öğütücüsüne gider. Yedi Harika pulu ve özgün zarfı korumaya alınır. Toplam ayrılan pul sayısı, çantadaki satılabilir adet ve para ayrı değerlerdir.

### 05 · Satış, onay ve kayıp riski

| Durum | Geri bildirim | Geçerli işlem |
|---|---|---|
| Satılacak pul yok | Boş çanta veya kaset teslim yönlendirmesi | Teklif açılmaz. |
| Teklif hazır | Adet, tutar, geçerli primler ve varsa kontrolsüz pul riski | E veya sol tuşu bırakıp yeniden bas veya sağ tıkla vazgeç. Basılı tutmak satış yapmaz. |
| Teklif değişti | Tekrar kontrol etme uyarısı | Yeniden teklif al. |
| Ödeme alındı | Ödenen tutar ve güncel bakiye | İşlem tamamlanır. İptal penceresi kapanır. |

Kontrolsüz satılan özel il pulu o tur kaybedilebilir. Uyarı, pulun nadirliğini önceden ele vermemeli. Siparişe ayrılan pullar normal satışa girmez. Satış robotu kaseti **fiziksel olarak Gişe 1’e ulaştırınca** ödeme otomatik gerçekleşir. Elle satışta ayrıca onay gerekir.

### 06 · Liste, seçim, geri dönüş ve kayıt

- Tab menüsü hareket ve bakışı kilitler. Satırlara ve sayfa düğmelerine tıkla. Klavye kullanmak istersen standart listelerde yukarı ve aşağı oklarla gezip E veya Enter ile seçebilirsin. Bilgi satırları işlem başlatmaz. Sağ tık önceki sayfayı ve seçimi geri getirir. Kökte menüyü kapatır.
- Defter, anahtar, sipariş, albüm, elektrik, kayıt ve duraklatma seçenekleri ilerlemeye göre kullanılabilir. Yetersiz para durumunda eksik tutar gösterilir. Satın alma gerçekleşmez.
- **Menü açıkken vardiya devam eder.** İşletmeyi durdurmak için Duraklat’ı seç. Elde zarf, yarım sökme veya açık teklif kalmışsa önce işlemi bitir ya da iptal et. Kaydetme sonucunu işlem tamamlandıktan sonra bildir.

### 07–08 · Hat, oda ve gece

- Girişe E veya sol tıkla yalnız uygun yükü bırak. Çıkıştan hazır ürünü al. Güç düğmesi hattın durumunu değiştirir. Panel cihazın ayarlarını açar. Çıkış doluysa üretim bekler. Makineyi taşımadan önce girişi durdur, hattı boşalt ve kaseti al.
- Aşırı yükte yükü azaltıp şalteri kaldır. Hikâye kaynaklı şebeke kesintisinde güç kendiliğinden döner. Bu iki durumun yönlendirmesini karıştırma. F ile kullanılan fener ikisinde de yol bulmaya yardım eder.
- Tab menüsünde kanıtları incele. Albüme vardiya menüsünden ulaş. Kilitli kapıya yaklaşmak anahtar satın almaz. Normal kampanyada odalar sırayla açılır. Test için açık kapılar oyuncunun ilerlemesine yazılmamalı.

### 09 · Kurulum ve konveyör

Tab menüsünden makineyi seç ve zemine bak. Tek tıklama konumu sabitler. Açılan panelde döndürme, hassas ayar, önerilen konum ve onay vardır. Sağ tık bir adım geri döner. Bant için çıkışı ve sonra aynı hattaki girişi seç. Ayrılacak bağlantılar ikinci onay bekler. Bir bağlantı iptal edildiğinde stok ve eski güzergâh korunur.

### 10 · Tasnif

Çekmece veya çıkışta seçim ekranını aç. Motif satırına ya da artı ve eksi düğmelerine tıkla. Adet düğmesi 1, 5, 10 ve 50 arasında geçiş yapar. Tümünü seç, temizle, siparişe ayır ve mühürle eylemleri aynı ekrandadır. Gişede mühürleme yerine teklif istenir.

## Hareket ve ses

| Olay | Mevcut görsel karşılık | Sesin rolü |
|---|---|---|
| Zarfı al, tepsiye koy | Zarf el ile tepsi arasında taşınır. | Kâğıt sesi hareketi destekler. |
| Pres ve pul | Pres odaklanır, kol hareket eder, pul bükülür ve sayaca uçar. | Pres ve yırtılma sesleri ilerlemeyi destekler. |
| Öğütme ve ödeme | Boş zarf işlenir veya kasa tutarı gösterir. | Öğütücü ve kasa sesleri sonucu destekler. |

Ses kapalıyken işlem sonucu anlaşılabilmeli. Aynı metnin her karede yeniden çizilmesi yeni bir ses, ödeme veya animasyon başlatmamalı.

## Yeni ekranı doğrulama planı

| Deneme | Kabul ölçütü |
|---|---|
| Sabit bir durumda hızlı yatay ve dikey dönüş | 30 kare boyunca kalıcı bilgi kaybolmaz. Aynı çözünürlükte sabit öğenin ekran konumundaki sapma en çok 1 pikseldir. |
| İstif → duvar → istif | Geçerli eylem değişir. Yeniden gelen istem aynı konuma döner. |
| Açık zarf, loş koridor, elektrik kesintisi, fener | Dolu bant olmadan metin okunur. Aynı harflerin açık ve koyu sahnelerde yakın çevresine karşı kontrastı ölçülür. Renk tek başına anlam taşımaz. |
| Yarım sürükleme, devam, iade ve tam sökme | İadede pul kazanılmaz. Tam sökmede yalnız bir pul sayılır. Bükülme ve uçuş korunur. |
| Satışta E’yi tut, sağ tıkla vazgeç, yeniden teklif al | İlk iki işlemde para değişmez. Risk görünür. Yalnız yeni onay ödeme doğurur. |
| Tab ile gir, alt sayfadan dön, Esc menüsünden gizle ve Tab ile geri getir | Seçim doğru satıra döner. Bilgiler iki kez çizilmez. |
| Salon ve 14 oda | Son kaydın ayrı bir kopyasında 14 kapı açıkken dolaş. Normal kaydın bakiyesi, kilitleri ve koleksiyonu değişmez. |

Bu liste tekrar kullanılacak test planıdır. Uygulanan kontroller ve örnek kareler [arayüz belgesinde](hud.md) yer alır. Proje genelinde erişilebilirlik seviyesi belirlenmedi.

## Açık kararlar ve kapsam

Sabit göstergeler ve işlem istemleri UMG ekran katmanında çizilir. Öğretici hedef işareti gösterdiği nesneyi izleyebilir. Defter ve sahnedeki fiziksel göstergeler kendi görünümlerini korur.

Kampanyada listeler, açma-kapama işlemleri, teklif onayı, ilerleme ve kısa bildirimler var. Kaydırıcı, açılır seçim, serbest metin girişi, sekmeler, bağımsız hücre seçimi ve oyun kumandası için ortak davranış tanımlanmadı.

## İlgili kaynaklar

- [Oyun özeti](../game-brief.md) ve [kampanya kontrolleri](../../prototypes/postoffice-concept/README.md)
- [Oyuncu girdileri ve pul uçuşu](../../prototypes/postoffice-concept/PostOffice/Content/Python/ShiftPlay.py), [pres](../../prototypes/postoffice-concept/PostOffice/Content/Python/ShiftPress.py), [ilk satış](../../prototypes/postoffice-concept/PostOffice/Content/Python/ShiftGuide.py), [defter ve ilk geliştirme](../../prototypes/postoffice-concept/PostOffice/Content/Python/FollowGuide.py)
- [Satış durumları](../../prototypes/postoffice-concept/PostOffice/Content/Python/ShiftSales.py), [menü ve kısayollar](../../prototypes/postoffice-concept/PostOffice/Content/Python/Campaign.py), [defter ve bildirimler](../../prototypes/postoffice-concept/PostOffice/Content/Python/CampaignHUD.py)

