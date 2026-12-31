<!-- PROTOTYPE - NOT FOR PRODUCTION
Question: Can players take and peel five stamps by hand?
Date: 2026-12-28 -->
# PostOffice · Oynanabilir denemeler

## Kampanya · Altıncı Satır

**Taşıma tepsisi ve teleks**

Tepsisiz bir deste taşırsın. [Defterde](../../production/qa/evidence/tray-teleks/TrayBook.png) 4, 24 ve 80 P ödeyerek toplam kapasiteyi sırasıyla iki, üç ve dört desteye yükseltirsin. Her destenin büyüklüğünü Yelpaze tutuşu, tek çekişte aldığın zarf sayısını Parmak tekniği belirler. [40 zarflık dolu tepside](../../production/qa/evidence/mail-tray/TrayFull.png) ilk zarf prese girince [39 zarf masada bekler](../../production/qa/evidence/mail-tray/TrayDesk.png).

Tepsi [bir zarfta](../../production/qa/evidence/mail-tray/TrayOne.png) ve [yirmi zarfta](../../production/qa/evidence/mail-tray/Tray20.png) aynı boydadır. Alt katlar gerçek adede göre yükselir. [Sıcak zarflar](../../production/qa/evidence/mail-tray/TrayWarm.png) ve [boş zarflar](../../production/qa/evidence/mail-tray/TrayEmptyMail.png) aynı tepsiyle taşınır. Üstteki pulun görünümü işlemin aşamasına bağlıdır.

Tepsiyi yeniden üretmek için Blender 4.5’te `PostOffice/SourceArt/MailTray/ShapeTray.py` betiğini boş bir arka plan oturumunda çalıştır. Ardından Unreal Editor’da `-PostBuild` ile `Content/Python/BakeMailTray.py` betiğini çalıştır. Harita değişmez. `MailTrayCheck` tüm kapasite değerlerinde kâğıt kenarlarını ve kamera sınırlarını denetler.

Normal ve acil tekliflerin sayaçları bağımsızdır. İkisi de hazırken son boş yeri acil fiş alır. Yer açıldığında normal fiş gelir. İki yer varsa iki fiş de hemen çıkar.

Denemeyi `-ShiftTest -TrayTest -RenderOffscreen` ile çalıştır. Ardından aynı komuta `-RestoreCampaign` ekle. Ayrı `TrayTest.json` kaydından masadaki sonraki zarfın işlenmesi ve sıradaki normal teklifin gelmesi sınanır.

**Hatlar ve kanıtlar**

- 07, 12, 13 ve 14’te toplama robotu iki hattın istiflerini de değerlendirir. Hangi taraftan toplarsa toplasın kendi ısıtıcısına ve şarj istasyonuna döner. Yeni yerleşimlerde oda istifleri önünde ve salonun ana robot güzergâhında 2 m, yürüyüş ve pano erişiminde 1,4 m, kapılarda 2 × 2 m dönüş alanı ayrılır.
- Elle yüklenen her kontrol cihazının kuyruğu ayrıdır. Bir cihazın özel pul alarmı diğer cihazları bekletmez. Son kaset elde veya bekleme rafındayken kaynak makineyi taşıyamazsın. Otomatik ödemede yalnız kuruş devri değiştiyse açık teklif geçerli kalır.
- Gişe 2’de ilk desteye, Gişe 1’de açık çekmeceye bak. Öğreticinin 11. adımında [tek zarflık istif](../../production/qa/evidence/campaign-decisions/DecisionSingle.png) işaretli başka bir istife yönlendirir.
- Devam eden kesinti Tab açıkken biter. İkinci zili bekle, 06’da iz belirdikten sonra çiz, 11 ve 14’te elektrik geri geldiğinde kanıt dosyasını aç. Finaldeki [posta gözü bakışı](../../production/qa/evidence/campaign-decisions/DecisionSlot.png) kendiliğinden biter. E veya sol tıkla geçebilirsin.

Görüntülü doğrulama için kampanyayı ayrı ayrı `-ShiftTest -DecisionTest -RenderOffscreen`, `-ShiftTest -TutorialPracticeTest -RenderOffscreen` ve `-ShiftTest -FinalCheck -RenderOffscreen` seçenekleriyle çalıştır. Her biri kendi deneme kaydını kullanır. Son deneme, ileri aşamalar için hazırlanmış stok ve seyahat verileriyle 14 geçişi, 24 hikâye adımını ve yeni turu sınar.

**İl tabloları ve özel pul alarmı**

Giriş kapısının yanında 06 Ankara var. Birinci koridorda Ankara dışındaki 01–41, ikinci koridorda 42–81 plakalarını bulabilirsin. Her tablonun beş yuvası var. Tab → Pul albümü → İl dizini, hangi koridora gideceğini ve elinde o ilden kaç baskı olduğunu gösterir.

1. Gişe 2’de veya hattındaki kontrol cihazında il pulu bulununca zil çalar ve o cihazın lambası yanıp söner. Cihaza bakıp **E** ile baskıyı al. Asıl pul normal satış yoluna devam eder. Kazanç satışta gelir. Baskı, pul çantasından ayrı taşınır.
2. İl tablosuna yaklaşıp **E** ile o ile ait baskıları yerleştir. Herhangi bir ilde 5/5 olunca Memurun not defteri → Otomasyon → Otomatik baskı toplama açılır. Deneme fiyatı 540 P.
3. Satın aldıktan sonra bekleyen ve yeni baskılar kendi makinelerinin çekmecesinde birikir. Yeşil göstergeli cihazda **E** ile çekmeceyi tek seferde boşalt. Duvara yerleştirme elle yapılır. Yedi Harika bu sistemin dışında kalır.

Blender kaynağı `PostOffice/SourceArt/ProvinceGallery` içinde. Unreal editöründe `BakeGallery.py` bağımsız `/Game/Night/ProvinceGallery/Exhibit` seviyesini oluşturur. Görsel akış denemesi için kampanyayı `-ShiftTest -EconomyTest -GalleryTest -QuietId=Galeri01 -RenderOffscreen` ile başlat. Sonra aynı seçeneklerle `-QuietId=Galeri02` kullanıp `-RestoreCampaign` ekle. Bu iki deneme yalnız `GalleryTest.json` kaydını kullanır. [Oyun içi görüntüler](../../production/qa/evidence/province-gallery/)

**İstiflerde miktar nasıl okunur?**

Gişe 1'de en çok beş pul yelpaze hâlinde görünür. Daha büyük satışlar dört desteye kadar büyür. Tepside bekleyen teslimatlara eldeki pullar teklif açılınca eklenir. İptalde teslim edilmiş stok tepside kalır. Satış tutarı ve adet için fişi kullan.

Kasetin üstündeki altı göz kapasiteyi gösterir. Yarı dolu kasette üç göz, dolu kasette altı göz görünür. Kontrol edilmemiş pulların deseni temsilidir. Makine başında ve elde aynı kaset kullanılır. Taşıma robotu ve boru kapalı kaset taşır. Girişlere ve çıkış sepetlerine bakarak bekleyen zarfları görebilirsin.

Görsel deneme için kampanyayı ayrı `-ShiftTest -QuantityTest -QuietId=Hacim01 -RenderOffscreen` seçenekleriyle başlat. Deneme yalnızca `QuantityTest.json` profilini kullanır. Görüntüler `Saved/Screenshots` dizinindedir.

**Makineleri kurma ve taşıma**

Defteri aldıktan sonra **Tab → Makine kur veya taşı** ile bulunduğun salonun veya odanın makinelerini aç. Isıtıcı, ayırıcı, ayaklı öğütücü, pul kontrol cihazı, ayaklı tasnif makinesi, kaset dolum makinesi ve şarj istasyonunu seçebilirsin. Tasnif ilk üç kademede çekmecede yapılır. Gişeler, tezgâh donanımı, satış merkezi ve boru alıcıları sabittir.

İlk satın almada **Şimdi yerleştir** veya **Sonra kur** seç. Her hatta bir kopya kurabilirsin. Kurulum ve taşıma ücretsizdir. Çift hatlı odada **Diğer hatta geç** ile hangi hattı kuracağını seç. Kurulmamış makine güç çekmez. Eski kayıtlardaki kurulu makineler yerlerini korur.

1. Zemine bak. Sol tık veya E ile önizlemeyi sabitle.
2. Ekrandaki düğmelerle 15° döndür, önerilen konuma geç veya **İnce ayar** ile 5 cm ya da 1 cm kaydır.
3. **Yerleştir** veya **Taşı** seç. Uyumsuz bağlantılar varsa yalnız listelenenleri ayrı onayla sök. Sağ tık bir adım geri döner. Tab kurulumu iptal eder.

Taşımadan önce hattı durdur, yükü boşalt ve teslimatın bitmesini bekle. **Tab → Bant ve hat yerleşimi → Çıkış ve giriş seç** ile aynı hattın iki ucunu işaretle. Makinedeki soketi seçersen doğrudan giriş seçimine geçersin. Güzergâhı düzenleyebilir, bağlantıyı onaylayabilir veya sağ tıkla geri dönebilirsin. [Kampanyadan örnekler](../../production/qa/evidence/controls/)

**Merkezi satış ve pnömatik hatlar**

1. Gişe 1’in yanındaki büyük makineye bakıp **E** ile defter sayfasını aç. Defterin Makineler ve otomasyon bölümünden de satın alabilirsin. Dört kademenin sırayla bedelleri 30.000, 60.000, 120.000 ve 250.000 P. Salonun bağlantısı dahildir.
2. Satış merkezinin ve salon alıcısının örtüleri ilk satın almada kalkar. Odanın tavan borusunu izleyip örtülü alıcıyı bul. **E** ile ücreti gör ve oda başına bir kez 10.000 P öde. Çift hatlı odalarda iki giriş de açılır.
3. Kaset dolumu ve konveyör aldıktan sonra o hatta kaset dolumunu kur. Alıcıya **E** ile dön ve **Kaset bandını bağla** seçeneğini kullan. İki girişli odalarda bantları ayrı ayrı bağla. Tab ile yerleşim ekranında güzergâhı değiştirebilirsin.
4. Dolu kasetler otomatik mühürlenir. Kısmi kaseti dolum makinesinin çıkışında **E veya sol tık** ile mühürle. Kontrolsüz pullar normal fiyattan satılır. Ödemeyi merkez sayımı tamamlayınca alırsın. Bağlı çıkışları satış robotu atlar.

Her kademe sırasıyla 16, 32, 64 ve 320 pul/sn sayar. Salon panosunda 2, 3, 4 veya 6 güç ayır. Gönderen odada ayrıca 1 boş güç gerekir. Kesintide bekleyen kaset korunur. Bant ayırmadan önce üretimi durdur, hattı boşalt ve boş kasetin dönüşünü bekle.

Python kontrolleri için Content/Python klasöründe Unreal Python ile `-B -m unittest PneumaticCheck FloorPlanCheck PlacementCheck LocalPlantCheck PortCheck StationDeskCheck CampaignCheck SalesCourierCheck CounterTradeCheck` çalıştır. Blender verileri `SourceArt/PostalRobots/Pneumatic.json` ile aynı klasördeki `PneumaticCovers.json` ve `InputKit.json` içindedir. İlk kurulumda eksik modelleri Unreal içindeki `BakeServiceKit.py` üretir.

**Robot aktarımı ve hat görünümü**  
Zarf robotu istifin üstünden aldığı paketi arka tepsisine, ardından ayaklı ısıtıcının silindirlerine bırakır. Bantlardaki oklar akış yönünü gösterir. Birleşimlerde ürünler sırayla geçer. Yüksek hızda görünen zarflar ve pullar üretimden örneklerdir. Gerçek miktarları üretim menüsünden takip edebilirsin. Kaset dolum tablasındaki pirinç kılavuzlar alma yerini gösterir. Satış robotu mühürlü kaseti Gişe 1’e taşır ve boş kabı aynı çıkışa bırakır.

İstasyonda yeşil ışıklar üç saniyelik şarjın ilerlemesini, sarı ışık sırada bekleyen bir robot olduğunu gösterir. Kesinti sırasında sayaç durur. Bu görsel parçalar rota, stok veya satış verisi tutmaz. Kamera değişiminde ve kayıt açılışında hareketli örnekler yeniden oluşturulur.

Windows’ta [Campaign.cmd](PostOffice/Campaign.cmd) ile açılır. Unreal Editor 5.8’in oyun penceresinde çalışan Türkçe bir prototiptir. Studio ve eski denemeler ayrı kalır. İlk turda 01 açık, 02–14 kilitlidir. Kampanyada hızlı seyahat, zaman hızlandırma ve boş gezi tuşları kapalıdır.

Normal yürüyüş saniyede 2,5 metre, hızlı yürüyüş saniyede 4,5 metredir. Seri Adımlar iki hızı da artırır. Birinci şahıs görünümünde karakter ve gölgesi görünmez. Kamera sabit kalır. Taşıdığın zarf, tepsi ve kaset adımlarla hafifçe hareket eder.

**İlk vardiya**  
Gişe 2’ye yürü ve öğreticiyi izle. Bir zarf taşıyabilir, bir pul saklayabilirsin. Sıcak presten sonra pulu sol tuşla tutup sürükle. Gişe 1’de E veya sol tıkla teklif al. Tuşu bırakıp tekrar basarak sat veya sağ tıkla iptal et.

7. Ödemeyi alınca Gişe 1’in çekmecesinden **E** veya sol tıkla defteri al.
8. Fiziksel ekipmanlar bölümünde [Pul çantası](../../production/qa/evidence/first-upgrade/TutorialPracticeBag.png) için İncele ve Satın al düğmelerini kullan. İlk 1 P ile iki pul taşıyabilirsin. İki pulu biriktirip birlikte sat.
9. **Tab** ile vardiyayı aç ve Memurun not defterine dön. Kişisel becerilerden [Yelpaze tutuşu](../../production/qa/evidence/first-upgrade/TutorialPracticeHand.png) için 2 P öde. Salon istifinden bir zarf al. **E**’yi bırakıp tekrar basarak [ikinci zarfı](../../production/qa/evidence/first-upgrade/TutorialPracticeOneInHand.png) al. İkisini birlikte Gişe 2’ye taşı ve sırayla işle.
10. Satışlardan 3 P biriktirince aynı bölümden [Parmak tekniği](../../production/qa/evidence/first-upgrade/TutorialPracticeGrab.png) al. Artık elinde iki boş yer varsa tek çekişte iki zarf alırsın.
11. Çantayı, elini ve tepsiyi boşalt. Masadaki başlangıç destesi tek tek alınır. [Salon istifinden](../../production/qa/evidence/first-upgrade/TutorialPracticeLobby.png) tek seferde iki zarf alıp Gişe 2’deki tepsiye bırak. İlkini ısıt ve pulunu ayır. Tepsiye bakıp **E** ile [ikinci zarfı](../../production/qa/evidence/first-upgrade/TutorialPracticeParked.png) al ve aynı işlemi tekrarla. Gişe 1’de iki pulu birlikte sat. Ödemeyi onayladığında [öğretici biter](../../production/qa/evidence/first-upgrade/TutorialPracticeDone.png).

[Kampanya öğreticisi](PostOffice/Content/Python/FollowGuide.py) aldığın geliştirmeleri atlar. Başka bir şey satın almak serbesttir. Sağ tıkla teklifi iptal edersen iki pul da çantanda kalır. İkinci zarf tepsideyken veya satış öncesinde kayıt alıp kaldığın yerden devam edebilirsin.

[Unreal denemesi](PostOffice/Content/Python/TutorialPracticeTest.py) için kampanya komutuna `-ShiftTest -TutorialPracticeTest -RenderOffscreen` eklenir. Kayıttan dönüşü sınamak için ilk çalıştırmada `-ParkPair`, ikincisinde onun yerine `-RestoreCampaign` kullanılır. Deneme kendi TutorialPracticeTest.json dosyasına yazar.

Defterde her beceri, ekipman ve makinenin sıradaki kademesini ilk odada satın alabilirsin. Bakiyen yazan ücrete yetiyorsa işlem gerçekleşir. Oyun anahtar için para ayırmaz. Satın aldığın makineyi çalıştırmak için uygun bağlantıları ve oda gücünü kontrol et.

**Oda anahtarları**

Tab menüsündeki anahtar sayfası önceki odanın tablodaki ve kayıp pullarını ayrı gösterir. 01–03 için 25, 04–13 için 30 il pulu sonuçlanınca ücretsiz anahtarı alabilirsin. Asılan baskı veya kontrolsüz satışla kalıcı kayıp bir kez sayılır. Örneğin 24 asılı baskı ve 1 kayıp ilk kapıyı açar. Son baskı çekmecede veya elindeyse onu da tabloya yerleştir. Yedi Harika ve salon pulları sayılmaz. Eski açık kapılar açık kalır.

Peron kepengi için hikâye adımlarına ek olarak 14’ten alınan en az bir zarfın pulunu ayır. Zarfın elde, robotta, tepside veya henüz ayrılmadan bir makinede beklemesi yetmez.

İçindekiler sayfasındaki sekiz aşama sıradaki yatırımı önerir. Örneğin ilk otomatik hat için 66 P, ilk satış robotu için 38 P gerekir. İlk dolu kaseti Gişe 1’e kendin götürebilirsin. İleride birden fazla hattı hızlandırmadan önce önceki odaların panolarını kontrol et. Düşük güçlü bir hattı geçici olarak durdurabilirsin.

Kişisel becerilerin ikinci sayfasındaki Satış Ustalığı 15, 360 ve 900 P karşılığında normal pul satışlarına sırasıyla %5, %10 ve %15 prim verir. Gişe, satış robotu ve merkez aynı hesabı kullanır. Ustalık primi kombo yüzdesine eklenir. Sipariş çarpanları aynı kalır. Anahtarlar ücretsizdir.

[Ekonomi rotası](PostOffice/Content/Python/EconomyPlan.json) aşamalara göre örnek satış adedini ve alım sırasını içerir. Kampanyanın sabit süre hedefi yoktur. [Bütçe hesabı](PostOffice/Content/Python/EconomyPlan.py) tutarları doğrudan fiyat tablolarından okur. [Hızlandırılmış deneme](PostOffice/Content/Python/CampaignEconomy.py) üretim, şarj, taşıma ve ödeme işlemlerini çalıştırır. El işi, yerleştirme, keşif ve final sürelerini tahmin eder. Content/Python klasöründe motorun Python yorumlayıcısıyla `python -B CampaignEconomy.py normal three four` komutu iki, üç ve dört hatlı rotaları karşılaştırır.

| Kontrol | İşlev |
|---|---|
| WASD ve fare | Yürü ve bak |
| Sol veya sağ Shift basılıyken WASD | Hızlı yürü |
| E veya sol tık | Zarf al, tepsiye bırak, presle çalış |
| Sağ tık | Pul kopmadan zarfı iade et, teklifi iptal et veya menüde geri dön |
| Tab | Vardiyayı aç veya kapat. Defter, anahtar, makine, hat, sevkiyat, teleks, kanıt, albüm ve kayıt burada. |
| Sol tık | Menüde seçenekleri ve sayfa düğmelerini kullan. |
| Sağ tık | Geri dön. |
| F | El fenerini aç veya kapat. |
| Esc | Oyun sırasında duraklat, açık menüde geri dön. Arayüzü duraklatma menüsünden gizleyip Tab ile geri getirebilirsin. |

**İş akışı**  
İlk beş masa zarfını işle. Müze dosyasını Tab menüsündeki Kanıtlar bölümünden takip et. Kontrolsüz satılan il pulunu o tur geri alamazsın. Kontrol cihazını satın alınca Gişe 2’de veya odadaki cihazın başında E ile çantayı incele. Tasnifi edindiğinde çekmeceye bakıp ilk pulu E ile ayır. İlk fiş Gişe 1’deki telekse gelir. Normal siparişlerin süresi yoktur. Acil siparişin sayacı yalnız duraklatma, zorunlu kesintiler ve oyun dışında durur.

| Makine başında | Kullanım |
|---|---|
| Giriş ve çıkış | E veya sol tıkla uygun malzemeyi yükle veya hazır ürünü al. Ayırıcının pul ve boş zarf çıkışları ayrıdır. |
| Kontrol | Girişe pul koy. Hat kontrolünü atlamak için cihaz panelinden riski onayla. |
| Tasnif | İlk pulu ayır. Çekmecedeki motif ve adetleri fareyle seç. Tümünü seçebilir, temizleyebilir, siparişe ayırabilir veya mühürleyebilirsin. |
| Kaset | Kontrol ve tasnif panelinden beklet veya geri al. Dolum girişine pul veya paket koy. Çıkıştan mühürle ve al. Boru bağlıysa mühürlü kaset otomatik gönderilir. |
| Gişe 1 | Kaseti bırak, teklifi aç veya gerektiğinde kontrollü pulları seç. Kontrolsüz teslimatı satıştan önce geri alabilirsin. |

**Otomasyon**  
Ayaklı ısıtıcı ile ayırıcı ayrı satılır. İkisi de beş kademede saniyede 1, 2, 4, 8 ve 16 zarf işler. Isıtıcının girişine zarf ver. Fiziksel güç düğmesiyle veya Tab menüsündeki hat panosundan hattı çalıştır. Bağlı bant yoksa sıcak zarflar ısıtıcının, boş zarflar ayırıcının çıkışında yere düşer. E ile alıp sıcak zarfı ayırıcıya, boş zarfı masaüstü veya ayaklı öğütücüye yine E ile bırak. Sağ tıkla aldığın çıkışa iade edebilirsin. Taşıma tepsisi eldeki miktarı artırır.

Yerde her çıkışa 12 zarf sığar. Defterdeki çıkış sepetleri her iki çıkışı ayrı ayrı 48 zarfa çıkarır. Dolu çıkış, yer açılana kadar bekler. Sonradan bant takarsan önceden düşen zarfları elle al. Bant yerleşimini önizleyip uygula. Bir hattı taşımadan önce girişi kes, hattı boşalt ve kasetleri teslim al. Robotu bırakacağın boş zemine geç. Hattı durdurup Tab menüsündeki hat panosundan robotu yerleştir. Şarj istasyonu, robot ve ısıtıcı gerekir. Robot en yakın erişilebilir istifi seçer ve ısıtıcıya taşır.

Çıkış dolunca üretim bekler. Kısmi kaseti mühürleyebilir ve yakınındayken alabilirsin. Satış robotu yalnızca Gişe 1’e vardığında ödeme alır. Siparişe ayrılan pullar normal satışa girmez. Aşırı yükte makineleri durdur, yükü azalt ve şalteri kaldır. Şebeke kesintisinde elektrik kendiliğinden geri gelir.

**Kayıt ve test**  
Oyun sonraki açılışta yerel `PostOffice/Saved/PostOffice/Vardiya.json` kaydından devam eder. Ayrı deneme profilleri kendi kayıtlarını kullanır. **Esc** ile duraklatıp son kayıt saatine bakabilir, **Kaydet** veya **Kaydet ve çık** seçebilirsin. Kayıt için devam eden işlemi tamamla veya iptal et. Beklemen gerekirse sebebi menüde görünür. Kayıt başarısız olursa oyun kapanmaz. Dosya erişimini ve boş alanı kontrol edip yeniden dene. Tab menüsünde de Kaydet bulunur. Yalnızca duraklatma ekranı işletmeyi durdurur.

[Unreal kayıt denemesi](PostOffice/Content/Python/SaveMenuTest.py) için kampanya komutuna `-ShiftTest -SaveMenuTest -RenderOffscreen` ekle. İlk çalışma geçici yazma hatasını sınar ve kayıt başarılı olduğunda menüden çıkar. Aynı komuta `-RestoreCampaign` ekleyerek bakiye, kapı ve koleksiyon sayılarının yüklendiğini doğrula. Deneme yalnızca `SaveMenuTest.json` profiline yazar.

[Oyun içi örnekler](../../production/qa/evidence/campaign/) otomatik denemelerden alınmıştır. Test kaydı `Automation.json` ayrıdır. İleri aşamaları doğrulamak için test parası, örnek pul setleri ve konum geçişleri kullanılır. [Geliştirmeler ve fiyatlar](PostOffice/Content/Python/CampaignData.json), [siparişler](PostOffice/Content/Python/CounterTrade.json) ve [yerleşim](PostOffice/Content/Python/FloorPlan.json) veriden okunur. 

### Kampanyada Lumen yüzey önbelleği

[SurfaceBudget.py](PostOffice/Content/Python/SurfaceBudget.py) açılışta iki koridordaki 12 duvar çıtasını, 8 zemin şeridini ve 4 tavan borusunu model, malzeme, konum ve kesite göre seçer. Yaklaşık 60–64 m uzunluğundaki bu parçalar görünür kalır, ancak dolaylı ışık hesabına katılmaz. Duvarlar, zemin, ışıklar, istifler ve etkileşimli nesneler bu seçimin dışındadır. Harita değiştiğinde günlükteki `SURFACE budget` sayısını ve seçilen parçaları tekrar kontrol et.

UE 5.8.4 ve DX12 ile 1440 × 810 çözünürlükte, 4096 × 4096 atlasla yapılan karşılaştırmada 14 numaralı kapıda kilitli fiziksel alan kullanımı %97,5’ten %61,0’a düştü. Motorun düşürdüğü çözünürlük kademelerinin toplamı 126’dan sıfıra indi. Yalnızca tanı için kullanılan 6144 × 6144 atlasla aynı konumda 24 parçanın katkısı 7.340.032 tekseldi (16,765 → 9,765 → 16,765 Mi teksel). Bu değer bir bellek boyutu veya FPS kazancı değildir.

[SurfaceProbe.py](PostOffice/Content/Python/SurfaceProbe.py) yalnız test modunda çalışır. Kampanya haritasını tek süreçte `-ShiftTest -RenderOffscreen -d3d12 -SurfaceAudit=Ad` ile aç. Her denemeye ayrı ad ver. Ölçümlerde `t.MaxFPS 0`, `r.VSync 0`, `t.IdleWhenNotForeground 0`, `r.ScreenPercentage 100` ve `r.DynamicRes.OperationMode 0` kullanıldı.

| Ek seçenekler | Kontrol |
|---|---|
| `-Gallery -Measure` | 11 sabit kamera, ekran uyarıları ve üç noktada 8 saniyelik kare süreleri. Önceki sürümü karşılaştırmak için ayrıca `-SurfaceBaseline` ver. |
| `-SurfaceBaseline -StudyStructure` | 14 numaralı kapıda grupları tek tek çıkarıp geri ekle. Atlas yalnız bu tanı sırasında genişler. |
| `-SurveyRoute` | İki koridor boyunca 28 konum ve 14 oda girişi. Bu 42 örnekte en yüksek kilitli alan kullanımı %74,23 oldu. Çözünürlük düşüşü görülmedi. |
| `-RepeatHall` | Aynı salonda eski (A) ve yeni (B) ayarlarla ABBA ve BAAB sırasıyla beşer saniyelik ölçümler. Ardından en yoğun konumun iki görüntüsünü al. |

## Studio · Blender modelleriyle 14 oda

[**Studio sürümünü başlat**](PostOffice/Studio.cmd) · [103 görüntüyle karşılaştır](../../../../../production/blender/workshop.html) · [Kaynaklar ve testler](../../../../../production/blender/README.md)

Gişeler, otomasyon hattı, robotlar ve mimari parçaları yeni deneme haritasında incele. F ile Gişe 2’ye geç. L ile arşiv odalarına git. 02’de B ile hattı başlat, 12’de T ile feneri dene. Ana denemenin kontrolleri ve iki milyon zarflık yerleşim korunuyor. Aşağıdaki Shift.cmd önceki sürümü açar.

### Studio’da ilk satış öğreticisi

Studio her yeni turda sıradaki işlemi gösterir. Başlangıçta elinde bir zarf, çantanda bir pul taşıyabilirsin.

1. **F** ile [Gişe 2’ye geç](../../production/qa/evidence/tutorial/GuideStart.png). **E** ile en üstteki zarfı al. Salondan bir zarf aldıysan masaya yürüyebilirsin.
2. **E** ile zarfı presin sağındaki [yeşil tepsiye bırak](../../production/qa/evidence/tutorial/GuidePlace.png).
3. **E** ile sıcak prese geç. Zarf kendiliğinden yerleşir.
4. **E** ile [kolu indir](../../production/qa/evidence/tutorial/GuideLever.png). Zarf ısınınca kol kalkar.
5. Sol tuşu basılı tutup fareyi sürükleyerek [pulu sök](../../production/qa/evidence/tutorial/GuideResume.png). Yarıda bırakırsan devam edebilirsin. Pul çantaya, boş zarf öğütücüye gider.
6. [Gişe 1’deki Pul Alım kasasına](../../production/qa/evidence/tutorial/GuideWalk.png) yaklaş ve kasaya bak. **E** ile [teklifi gör](../../production/qa/evidence/tutorial/GuideQuote.png). Tuşu bırakıp tekrar **E** ile onayla veya sağ tıkla vazgeç.

İlk ödeme alındığında kart üç saniye sonra kapanır. Sağ tıkla zarfı iade etmek veya satışı iptal etmek öğreticiyi bitirmez. **H** arayüzü, **G** çalışma düzenini gizlediğinde kartlar da gizlenir.

**Doğrulama.** Studio komut satırına `-ShiftTest -GuideTest` eklemek ilk satışı otomatik sınar. [Durum testleri](PostOffice/Content/Python/ShiftGuideCheck.py) ve [oyun içi test](PostOffice/Content/Python/ShiftGuideTest.py) ayrı çalışır. [Kart metinleri](PostOffice/SourceArt/Tutorial/GuideCards.json) değişirse önce `RenderGuide.ps1`, ardından Unreal Editor içinde `BakeGuide.py` çalıştırılır.

## Gece vardiyası · 14 odalı oynanabilir yerleşim

[**Yeni denemeyi başlat**](PostOffice/Shift.cmd)

**Gişe 2 · Sıcak pres.** Gece vardiyasında Blender gövdesi otomatik yüklenir. F ile masaya git. Bir zarfı sağdaki tepsiye bırak, E ile prese geç. Zarf yerleşince E veya sol tıkla kolu indir. Isıtma bitince pulu eskisi gibi kıvırarak sök. [Önceki ve yeni presi 12 aşamada karşılaştır](../../../../../production/blender/press.html) · [Oyun içi görüntü](../../production/qa/evidence/press-body/CurrentPressLever.png)

**Gişe salonu ve 14 oda · Deneme sürüyor**

**Birleşik zarf istifleri** — [Girişte](../../production/qa/evidence/hybrid/HybridHall.png) A’nın sıkı tabanı ve B’nin yukarı doğru açılan demetleri birleşiyor. [Yakından](../../production/qa/evidence/hybrid/HybridLetters.png) taşan ince zarflar ve dört farklı köşe kıvrımı görülebilir. Salon ile 14 odadaki 2.700 istif, yüksekliklerine göre 16 ortak gövde modeli kullanır. Üst zarfın ve pulun baskısı ayrı kalır.

**İki milyon zarf.** Giriş salonunda on grup hâlinde 1.204 istif, arşiv odalarında 1.496 istif bulunur. Salondaki bir milyon zarfı ve odalardaki bir milyon zarfı sağ üstteki sayaç birlikte gösterir. Gişe 2'deki beş tanıtım zarfı ayrı tutulur.

Pencerelerin önüne, sütunların arasına veya gişelerin yanındaki istiflere yaklaş. Üstteki zarfa bakınca salonun kalan sayısını görebilirsin. E veya sol tıkla alıp Gişe 2'ye taşı. Sağ tık aynı zarfı geri koyar. Ön sırayı bitirince arkası açılır. Salon istiflerinde üç zarf deseni ve dört gündelik pul karışık gelir. İl pulları ve Yedi Harika arşiv odalarındadır.

**07'yi dene.** J ve L ile oda değiştir. 07'de iki hattın arasından arka duvara kadar yürü. Girişten bakınca sağdaki iki pencerenin birleştiği köşeye yaklaş. Camın tam karşısında bir an dur. Önce hafifçe yana kay, sonra bir adım geri çekil. Yansıma camda kalır. Odadan çıkıp geri döndüğünde aynı yerde olmalıdır. Bu etki buzlu camın üzerinde konumunu ve bakışını izleyen bir silüet kullanır.

Tuşlara bakmadan yürürken de eski postanenin bize cevap verdiğini fark edebiliyor muyuz? **T** ile feneri açıp kapat. Bu denemede pil bitmez. Pres ve satış yakın planlarında ışık kısılır, sonrasında önceki durumuna döner. F tuşu Gişe 2 kısayoludur.

Olayları görmek için ekipman görünürken odada yürü. Doğrudan odaya atlamak tek başına olayı başlatmaz. Kesintiler her açılışta birer kez oynar. Erken çıkarsan odanın elektriği geri gelir. Konveyör ile şarj bekler, bataryalı robot yoluna devam edip yüklüyse teslim noktasında bekler.

| Oda | Deneme rotası |
|---|---|
| 03 | Girişten sağ geçide ilerle. Telli bölmenin sağ ucuna geldiğinde camın arkasına bak. |
| 05 | B ile hattı başlat. Hat sayacı ilerleyince B ile durdur. Alternatif olarak bu odadan bir zarf alıp Gişe 2'de işle ve geri dön. Sol duvarın ortasındaki sıva izine yaklaş ve bak. |
| 11 | Sağ duvarı takip et. Odanın orta bölümünde süpürgeliğin üzerindeki bakır tele dön. |
| 14 | Öndeki istiflerin yanından geçip ahşap kepengin birkaç adım önünde sürgüye bak. Peron henüz açılmaz. |

**Diğer odalarda denenecekler**

| Oda | Deneme rotası |
|---|---|
| 01 | İçeri girip birkaç saniye bekle. Yağmurun arasından ahşabın sesini dinle. |
| 02 | Sağ duvarın ortasındaki posta gözüne bak. Sırtını çevir. Hışırtıdan sonra dönüp açık kalan göze bak. |
| 04 | Eşikten geçince sağ beton ayağa bak. Koyu paltolu memur arkasına çekilir. |
| 06 | Girişten sütuna doğru birkaç adım yürü ve dur. Tek ıslak adımın ardından feneri yere tut. |
| 08 | Bu odada dinlen. Hafif bina uğultusu var. |
| 09 | Ceviz bölmeyi geç, arka duvardaki metal kapağa bak. |
| 10 | Kemerin altındaki pirinç posta ağzına yaklaş. Kapağın açılıp kapanmasını izle. |
| 12 | Arka duvardaki planı yakından incele. Ortam sesi hafifler. |
| 13 | İki ray izine bakarak arka duvara doğru yürü. Tekerlek sesi duvarın dibinde kesilir. |

Bu sürümde pano kapasitesi, aşırı yük şalteri, perona geçiş ve final bulunmuyor.

Hava postası, resmî yazışma ve su izli mektup hem Gişe 2’de hem de 14 odadaki istiflerde karışık gelir. Her açılışta yeni bir sıra üretilir. Gişedeki ilk üç çekişte üç deseni de görebilirsin. Sağ tıkla geri bıraktığında, bu sırada robot çalışsa bile aynı zarf en üste döner. Ön yüzdeki örnek adresler pulun türünü veya değerini belirtmez.

Gişedeki beş zarfta dört gündelik pulun hepsini görebilirsin. 14 odadaki istiflere ayrıca 81 ilin beşer baskısı ve Antik Dünya’nın Yedi Harikası dağıtılır. Her baskının istifteki, eldeki ve sayaca uçan görüntüsü aynıdır. Pulu sürükleyerek kıvırabilir, yarıda bırakıp yeniden tutabilirsin. Yalnızca Yedi Harika’nın gravürlerinde hologram vardır. Bu yedi pul elle veya robotla işlendiğinde zarflarıyla birlikte o tur için saklanır. İl pulları kontrol bekler.

Hedef, dolu istiflerin, bantların, robotların ve oyuncunun aynı odalara sığıp sığmadığını görmek. Tüm kapılar açık. Bu sürüm Unreal Editor 5.8.4 ve Python eklentisiyle çalışan yerel bir prototip. Çıkınca ilerleme sıfırlanır.

| Tuş | İşlev |
|---|---|
| WASD ve fare | Yürü, etrafa bak |
| T | El fenerini aç veya kapat |
| F | Gişe 2'ye git |
| Sol tık veya E | Üstteki zarfı al. Masaya gelince tekrar basarak tepsiye koy. |
| E | Tepside zarf varken prese odaklan. Zarf otomatik olarak yerleşir. |
| Sol tık veya E | Kolu indir ve tuşu bırak. Isıtma bitip kol kalkınca zarf ekrana gelir. |
| Sol tık veya E basılıyken fareyi sürükle | Pulu kıvırarak sök. Yarıda bırakırsan kaldığın yerden devam edebilirsin. |
| Sağ tık | Pul kopmadan önce işlemi iptal et ve aynı zarfı istife geri koy |
| J / L | Önceki veya sonraki odaya geç. Salondan J ile 14, L ile 01 açılır. |
| B | Bulunduğun odanın hatlarını başlat veya duraklat. Diğer odalardaki işler sürer. |
| Tab | Çalışan hatların deneme hızını 1×, 10× ve 100× arasında değiştir |
| P | Bekleme cebindeki yedek robotları göster veya gizle |
| V | 14'te işe başlamadan önce, giriş istiflerini veya iki hatlı tam yerleşimi gör |
| G | Ekipmanı ve zarfları gizleyerek boş gezintiye geç, yeniden basarak dön |
| H | Ekran göstergelerini aç veya kapat |
| R | Ana salona dön |
| Alt + F4 | Pencereyi kapat |

**İlk tur.** F ile Gişe 2'ye gel. Sağdaki desteden aldığın zarfı yanındaki tepsiye bırak. E ile presi kullan, zarf yerleşince kolu indir. Bu denemede ısıtma 0,85 saniye sürer. Zarfı gördüğünde pulu elle sök. Pul sağ üstteki sayaca uçar ve çantaya girer. Boş zarf soldaki öğütücüye kendiliğinden gider. Yedi Harika zarfları korunur. Kamera eski konumuna döner.

**Gişe 1'de satış.** Elde bir zarf, çantada bir pul taşınır. Gişe 2'ye bakarken solundaki PUL ALIM kasasına yürü. E ile teklifi gör. E'yi bırakıp yeniden basarak sat veya sağ tıkla vazgeç. Bu denemede bir pul bir para eder. Kontrolsüz satışta il pulu o tur için kaybedilir. Yedi Harika çantadan ve satıştan ayrı tutulur.

L ile 01'e git. B ile hattı başlat. Arşivde elle aldığın zarfı da Gişe 2'ye yürüyerek taşı. Elde zarf varken hızlı geçiş kapanır. Robotların ayırıcı ve konveyör hattı bağımsız çalışır. Çantadaki pul ve para bu oturum için saklanır.

**Yerleşim.** 01–07 ve 08–13 iki koridoru oluşturur. 14. oda, geri dönüşte salonun pencereli tarafındadır. Arşiv odalarında 18 hat var. Her hatta bir çalışan robot ve yer ihtiyacını gösteren bir yedek bulunur. Yedek aynı anda iş yapmaz. Her çalışan robot kendi hattının erişilebilir en yakın istifini seçer. Farklı hatlar arasında ortak sıra ve trafik yönetimi henüz yok.

**14. oda.** Girişte 48 istif, sol hattın yerini kaplar. Sağ robot bunlardaki 32.160 zarfı toplayıp teslim eder. Şarjını tamamladığında ve oyuncu kurulum alanından çıktığında sol hat görünür. Test menzili, dolambaçlı ilk rota için 26 m, olağan rotalar için 18 m. V ile seçilen ikinci yerleşim aynı sayıda zarfı duvarlara dağıtır. Bu görünümde iki hat da baştan kullanılabilir.

**Sınırlar.** Çalışma hızları ve robot menzilleri test değerleridir. Bant üzerindeki hareketli zarf işlem akışını temsil eder. Ekrandaki pul sayacı elle sökülenleri, hat sayacı işlenen posta sayısını gösterir. Çanta ve satış dışında ekonomi, anahtar satın alma, koleksiyon, peron ve final bu yerleşim testinde oynanmaz.

**Yeniden üretim.** Unreal'ın Python komut dosyası modunda `BakeRoom.py` dosyasını `-PostBuild -PostSoundOnly` ile çalıştır. Ardından `ShiftAssets.py`, `EnvelopeAssets.py`, `StampAssets.py` dosyalarını sırayla `-PostBuild -PostShift` ile, son olarak `NightBake.py` dosyasını `-PostBuild -PostShift -NightShift -RoomEchoes -LobbyMail` ile çalıştır. Mevcut gece malzemeleri, ana projedeki `design/concepts/zarf` klasörünün üç PNG dosyası ve masa denemesindeki pul mürekkepleri gerekir. Harita `/Game/Night/ArchiveShiftTillNightEchoLobby`. Önceki haritalar korunur.

**Kâğıt modelleri** — Birleşik sürümün kaynağı [PaperHybrid.py](PostOffice/Content/Python/PaperHybrid.py). Temiz bir projede `PaperWorkshop.py` dosyasını Unreal Editor Python ile `-PostBuild -BuildHybrid` kullanarak çalıştır. Geometry Script modelleri `/Game/Night/LooseMailC/Archive` altına kaydeder. Var olan modeller tekrar oluşturulmaz. Haritayı yeniden üretmek gerekmez. `Shift.cmd` birleşik istifleri açar. Aynı komuta `-LegacyStacks` eklemek eski `/Game/Night/LooseMail` setini seçer. Bu seti üretmek için yalnız `-PostBuild` kullanılır.

**Salon görünürlüğü.** `-HallVisibility` açıkken 02–12 arasındaki odaların eşikten en az 192 cm içeride kalan sabit istif ve ekipmanları koridor boyunca 30 metreden uzaktayken çizimden çıkarılır. Oda merkezine 24 metre kala kare başına 64 parçaya kadar geri yüklenir. 18 metrede ve hızlı geçişte hedefteki parçalar aynı karede açılır. Salon, koridorlar, ışıklar, hareketli robotlar, 01, 13 ve 14 bu işlemin dışındadır. Çarpışma ve oyun durumu ayrı yönetilir.

**Görünüm testi** — `-ShiftTest -PaperTest -HybridTest` altı açıdan görüntü alır ve 2.700 gövdenin birleşik sete ait olduğunu kontrol eder. Salon ile 01’de tam, yarım, 390, 122, 12 ve son zarfta alma, sağ tıkla iade, baskı ve çarpışma kontrolleri geçti. `-ShiftTest -LobbyTest` ve genel `-ShiftTest` koşuları satış, otomatik öğütme, robotla boşaltma ve geçişleri de doğruladı. Önceki sürümü karşılaştırırken `-HybridTest` kullanma.

**İstif FPS testi.** İki milyon zarflı haritada eski gövde için `-LayeredPaper` parametresini kaldır, yeni modelde tekrar ekle. Her çalıştırmada farklı bir `-StackRun` adı ve günlük dosyası kullan. Eski, yeni, yeni, eski sırasıyla karşılaştır. Normal başlatıcının 1440 × 810 pencere ayarını koruyarak aşağıdaki test parametrelerini ekle.

```text
-ShiftTest -StackPerf -StackRun=Deneme1A -RenderOffscreen -ForceRes -d3d12 -NoVSync -NoSound -ExecCmds="r.VSync 0,t.MaxFPS 0,t.IdleWhenNotForeground 0,r.DynamicRes.OperationMode 0,r.ScreenPercentage 100"
```

Giriş, salon yakın planı, 01 ve 14'te kamera sabittir. Her açıda üç saniye ısınma ve 0,3 saniye profil kaydı hazırlığından sonra sekiz saniye ölçüm yapılır. `STACK_CONFIG` ve `STACK_SAMPLE` satırları ayarları ve sonuçları, `Saved/Profiling/CSV/Stacks_*.csv` dosyaları Unreal'ın kare sürelerini içerir. Ortalama FPS, ölçülen kare sayısının geçen saniyeye bölümüdür. `low` en yavaş yüzde birlik gruptaki ortalama kare süresinden hesaplanır. Oyun pencerelerini veya ekran kartını kullanan diğer uygulamaları açık bıraktıysan bunu karşılaştırmada belirt.

**Salon performans testi.** Tek oyun penceresi için yukarıdaki testten `-RenderOffscreen` parametresini çıkar, `-HallProfile` ekle. Dört koşuda da `-LayeredPaper` açık kalsın. Yalnızca `-HallVisibility` seçeneğini sırasıyla kapalı, açık, açık, kapalı kullan. Her pencerenin kapanmasını bekle. Dört sabit açıya ek olarak `STACK_WALK` satırları salon ile 01 arasındaki gidiş ve dönüşü ayrı kaydeder. Sekiz sabit açının görüntüsünü ayrı bir koşuda karşılaştırmak için `-HallGallery` ekle.

**Giriş testi.** `ShiftLobbyCheck.py` her istifin ilk ve son zarfına erişimi denetler. `-ShiftTest -LobbyTest` geçişleri, iade, pres, sökme, satış, boş gezi ve stokları Unreal içinde sınar.

**Oda testleri.** `ShiftEchoCheck.py` camı, eşikleri ve oyuncu hareketlerini motor dışında sınar. Yeni haritada `-ShiftTest -EchoTest` diğer on odayı denetler. Buna `-EchoGlass` eklemek yalnızca camı test eder. `-EchoGallery` sabit test açılarıyla yedi odanın fotoğrafını çeker.

**Kesinti testleri.** `ShiftNightCheck.py` süreleri, görüşü ve yüklü robotu motor dışında sınar. Yeni haritada `-ShiftTest -NightTest` dört kesinti ile feneri, ayrıca `-BeamCheck` yalnız feneri dener. Bu otomatik oturumlar kendiliğinden kapanır.

**Kasa testi.** `-ShiftTest -TillTest` ile dolu çanta, Gişe 1'e geçiş, teklif, vazgeçme, tek ödeme ve sonraki zarf sınanır. `ShiftTillCheck.py` ile işlem mantığı motor dışında sınanır.

**Pres testi.** `-ShiftTest -PressTest` ile tepsi, kol, ısıtma, elle sökme, çanta, öğütme ve kamera dönüşünü tek akışta dene. Görüntüler `Saved/Screenshots/Press*.png` altında tutulur. `ShiftPressCheck.py` aynı tuşa basılı kalmayı ve korumalı zarfın yolunu motor dışında da sınar.

**Pul baskısı.** Yedi baskı levhası `PostOffice/SourceArt/Stamps` içindedir. Çizimler değişirse Playwright ve Chrome bulunan bir ortamda `node PostOffice/SourceArt/PrintStamps.cjs <pul-albümü-klasörü>` komutuna ana projedeki `design/concepts/pullar` yolunu ver. Ardından `StampAssets.py` çalıştırırken `-ReimportPrints -VerifyPrints` ekle. Albümdeki sıra dört günlük pul, plaka sırasıyla 405 il baskısı ve son olarak yedi hologramdır.

**Deneme.** Otomatik yürüyüş ve etkileşim için `-ShiftTest` kullan. Yedi Harika’yı ayrı oturumda kontrollü olarak görmek için `-ShiftTest -StampTest -UseFixedTimeStep -FPS=30` ekle. Bu test ilgili zarfların üzerindekileri atlar, görüntüleri `Saved/Screenshots` içine kaydeder ve kapanır. `-StampCapture` eklenirse yalnız Keops’un kesintisiz sökülüşünü kaydeder. Saf Python kontrolleri `ShiftCourierCheck.py`, `EnvelopeMixCheck.py`, `StampStockCheck.py` ve `StampPeelCheck.py` içindedir.

## Gece postanesi · Ana salon ve arşiv koridorları

[**Birleşik postaneyi aç**](PostOffice/Archive.cmd)

Bu denemede Gişe 2'nin bulunduğu kemerli salondan alçak tavanlı arşiv koridoruna geçişi değerlendiriyoruz. Sağdaki **01–07** kapısından gir. Son pencerenin önünde sola dönüp öteki koridora geç. **08–14** boyunca yürüdüğünde salonun pencere tarafına dönersin. Rotayı tersine de gezebilirsin.

**WASD** ile yürü, fareyle bak, **R** ile ana salonun girişine dön. **Alt + F4** pencereyi kapatır. Salon ve koridorlar tek haritada. Geçiş için sayı tuşlarına gerek yok. On dört arşiv kapısı şimdilik kapalı. Odaların içi, anahtarlar, zarflar ve makineler bu mimari denemenin dışında.

Harita `/Game/Night/ArchiveHall` adını taşır. Başlatıcı `-NightWalk -ArchiveWalk` ile çalışır. Editörde yeniden üretmek için `NightBake.py` betiğine `-PostBuild -ArchiveWalk` parametreleri verilir. Oynarken `-NightTest` eklenirse giriş, eşikler ve dönüşler görüntülenir. Oyuncu kapsülünün her levhanın önüne gidip iki yönde dolaşabilmesi ve kapalı duvarları aşamaması sınanır. İlk testte iki yönde de kesintisiz yürünebildi. Mekânın oyuncuya ne kadar kolay yön gösterdiği hâlâ değerlendiriliyor.

## Gece postanesi · Üç boş mekân

[**Gece yürüyüşünü aç**](PostOffice/Walk.cmd)

Gece vardiyasında hangi mimari merak uyandırıyor, hangi köşede adımını yavaşlatıyorsun? Oyun içi değerlendirme sürüyor. Üç seçenek aynı göz yüksekliğinde gezilebilir. Zarflar, makineler, görevler ve arayüz bu haritada yer almıyor.

| Tuş | İşlev |
|---|---|
| 1 | Taş kemerli ana salon |
| 2 | Devlet dairesinin dar koridorları |
| 3 | Cam çatılı demiryolu postanesi |
| WASD ve fare | Yürü ve etrafa bak |
| R | Bulunduğun mekânın girişine dön |
| Alt + F4 | Pencereyi kapat |

Her girişte gişe sırasını takip et. Birinci salonda sütunların arkasından, ikincide sağa açılan koridordan, üçüncüde asma katın altından dön. Kapılar kapalı, demiryolu postanesinde üst kat yalnızca görsel. Her tuş doğrudan ilgili mekânın girişine götürür.

Bu çalışma Unreal Editor 5.8.4 ile açılır. Yürüyüş haritası `/Game/Night/NightHalls`, başlangıç parametresi `-NightWalk`. `-NightTest` eklenirse altı kamera açısı kaydedilir, oyuncu kapsülü üç güzergâhta ve dış duvarlarda sınanır, ardından deneme penceresi kapanır. Kayıtlar `Saved/Screenshots/Night*.png` ve oyun günlüğündeki `NIGHT loop` satırlarındadır. Harita editörün Python araçlarıyla önce `NightMaterials.py`, sonra `NightBake.py` çalıştırılarak üretildi. Normal oynayışta bu adımlar gerekmez.

## Masadan otomatik hatta

[**Oyunu aç**](PostOffice/Play.cmd) · [Unreal projesi](PostOffice/PostOffice.uproject)

Windows'ta **PostOffice/Play.cmd** dosyasını çalıştır. İlk açılışta Unreal gölgelendiricileri derleyebilir. Başlatıcı varsayılan olarak Epic Games'in UE 5.8 klasörünü kullanır. Farklı bir konum için `UE_58_ROOT` değişkeni motorun kök klasörünü göstermeli.

## İlk tur

1. Fareyle bak, WASD ile yürü. Masanın ortasındaki lastiksiz desteyi hedefle. Nişangâh büyüdüğünde **sol tık** veya **E** ile en üstteki zarfı al.
2. İlk tıklamayı bırak. Zarf yakına gelince **sol tuşu basılı tutarak** fareyi kendine doğru çek. Pulun üst ucundaki nokta tutuş yerini gösterir. Sürüklemeyi ekranın herhangi bir yerinde başlatabilirsin.
3. Yarıda bırakırsan tekrar sürükleyerek devam et. Pul hâlâ zarfın üzerindeyken **sağ tık** zarfı desteye geri koyar.
4. Pul ayrılınca tuşu bırak. Pul çantana gider, boş zarf elinde kalır. Masanın sağındaki küçük öğütücüye bak. Ok yeşile döndüğünde **sol tık** veya **E** ile zarfı ver. Öğütme sürerken sıradaki zarfı alabilirsin.
5. Beşinci pul ayrılınca masada zil belirir. Son boş zarfı da öğütücüye ver ve masadaki fişe bak. Masada **R** tüm denemeyi başa alır. **Alt+F4** oyun penceresini kapatır.

## Robotu dene

1. Elin boşken **B** ile aynı odadaki hattı yukarıdan gör. Beş zarfı bitirmeden de geçebilirsin.
2. **Ok tuşlarıyla** robotu istediğin başlangıç konumuna getir ve **E** ile bırak. İstif atamana gerek yok.
3. Robot en yakın istiften başlayıp haznesini doldurur. Ayırıcıya teslim ettikten sonra bulunduğu yerden en yakın dolu istifi seçer. Son yük eksik de olsa teslim edilir. Pil azaldığında robot şarj istasyonuna uğrayıp kendiliğinden çalışmaya döner.
4. Konveyörde boş zarfları ayaklı öğütücüye, pulları kontrol makinesine kadar takip et. **B** masaya dönerken robot çalışmaya devam eder. Yukarıdan bakarken **R** yalnızca hattı yeniler.

## Deneme sorusu

Elle yaptığın hangi hareketi önce makineye devretmek istiyorsun? Robotu farklı bir yere bıraktığında hangi istife gideceğini tahmin edebiliyor musun?

**Kapsam** — Masadaki beş zarf ve hattaki yedi zarf iki ayrı örnek gruptur. Kenarları şeritli bağlı desteler dekordur. Tek robot engelsiz bir alanda çalışır. Üç zarflık hazne, şarj süresi ve üstten görünüm deneme içindir. Kontrol makinesi ulaşan pulları sayar. Satış, özel pul tespiti, albüm, satın alma, oda ilerlemesi ve kayıt henüz yoktur.

## Teknik sınırlar

Unreal Editor 5.8.4, Windows ve birinci şahıs Blueprint şablonu kullanıldı. Şablon yürümeyi ve bakışı yönetir. `Content/Python/init_unreal.py` editörün oyun penceresinde `Peel.py` dosyasını yükler. Etkileşimler editör Python eklentisine bağlıdır. Paketlenmiş bir oyun çalıştırılabilir dosyası yoktur. Başlatıcı `/Game/Postal/SortingRoomTrial` haritasını `-PostTrial` ile açar. Önceki `/Game/Postal/SortingRoom` haritası bu parametre olmadan kullanılabilir. Oynamak için yeniden üretim gerekmez.

- `Content/Python/Hand.py` deste durumunu, iptali ve soyma ilerlemesini tutar.
- `ShredderModel.py` makinenin gövdesini oluşturur. `Shredder.py` hedef kontrolünü, boş zarfı ve kâğıt şeritlerinin hareketini yönetir.
- `Content/Python/PostalCheck.py` bu durum geçişlerini Unreal ile gelen Python üzerinden test eder.
- `Trial.py` iki görünümü, `Route.py` robotun hareketlerini, `LineMotion.py` zarf ve pul akışını yönetir. `TrialCheck.py` ve `RouteCheck.py` masa ile robot davranışlarını sınar.
- Yeni sahne için `BakeRoom.py` komutuna `-PostBuild -PostTrial` verilir. `TrialArt.py`, `CartArt.py` ve `LineArt.py` hattı oluşturur.
- `BakeRoom.py`, `PostalRoom.py` ve `PaperSounds.py` ilk sahneyi ve sesleri Unreal'ın araçlarıyla oluşturur. Bunlar yalnızca yeniden üretim içindir.
- Motorla çalıştırma komutuna `-PostalTest` eklendiğinde otomatik tur başlar. Ekran görüntüleri `Saved/Screenshots` altında oluşur. Oyun penceresi turdan sonra kapanır.

Bu ayrı bir konsept denemesidir. Üretime geçilirse mekanikler yeniden uygulanır.
