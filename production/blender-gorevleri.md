# PostOffice · Blender görev dağılımı

[Filtrelenebilir panoyu aç](blender-panosu.html) · [Ekip tanımları](../.agents/docs/agent-roster.md#blender-team) · [Prototipin oynanış notları](../.codex/worktrees/peel/prototypes/postoffice-concept/README.md)

**57 iş · 6 sorumlu rol · 14 oda**
Kapsam, Unreal 5.8.4 ile çalışan `ArchiveShiftTillNightEchoLobby` haritasına ve `Shift.cmd` başlatıcısına dayanır. Bu belge ana iş listesidir. Pano aynı dağılımı gösterir. [Zarf istiflerini panoda aç](blender-panosu.html#Z01).

Gişe, otomasyon ve mimari modelleri 14 odalı Studio sürümüne aktarıldı. 27 kamera açısının eski ve yeni görüntüleri ile 49 işlem ve olay karesi hazır. 18 hat ve iki milyon zarf doğrulandı. Son görsel karar proje sahibinde. Yeni sürümün tek pencereli FPS ölçümü bekliyor. [Studio denemesini başlat](../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Studio.cmd) · [103 görüntüyü incele](blender/workshop.html) [Modelleri karşılaştır](blender/index.html) · [Ölçüler ve testler](blender/README.md)

Model kaynakları ve motor aktarımı tamamlandı. Gişeler G01–06, otomasyon H01–09, mimari M01–06 ve oda incelemeleri O01–14 kapsamındadır. D01 yeniden aktarım denetimi geçti. D02 için görüntüler ve test bulguları hazır.

## Sorumluluklar

| Sorumlu | Teslim alanı | İşler | Adet |
|---|---|---|---:|
| [Ekip lideri](../.codex/agents/blender-lead.toml) · `blender-lead` | Kapsam, ortak referanslar ve teslim incelemesi | T01 · P05 · Z08 · D02 | 4 |
| [Modelleme](../.codex/agents/blender-modeler.toml) · `blender-modeler` | Gövde, ölçüler, topoloji ve hareket açıklıkları | P01 · Z01 · Z05 · G01 · G02 · G03 · H01 · H02 · H03 · H05 · M02 · O03 | 12 |
| [Malzeme](../.codex/agents/blender-material-artist.toml) · `blender-material-artist` | UV, yüzeyler, baskı sadakati ve ışık altında görünüm | P02 · Z02 · G04 · H07 · M05 · O01 · O06 · O07 · O08 · O12 · K02 | 11 |
| [Animasyon](../.codex/agents/blender-animator.toml) · `blender-animator` | Mevcut hareketlerle uyum, eksen ve temas kontrolleri | P03 · Z07 · G05 · H08 · O02 · O04 · O09 · O10 · O14 · K03 | 10 |
| [Prosedürel üretim](../.codex/agents/blender-procedural-artist.toml) · `blender-procedural-artist` | Tekrarlanan parçalar ve parametrik yerleşim | T03 · Z04 · H04 · H06 · M01 · M03 · M04 · O05 · O11 · O13 · K01 | 11 |
| [Teknik aktarım](../.codex/agents/blender-pipeline-engineer.toml) · `blender-pipeline-engineer` | Ölçek, dışa aktarma, doğrulama ve motor ekibine teslim | T02 · P04 · Z03 · Z06 · G06 · H09 · M06 · K04 · D01 | 9 |

**İlk devir** — T01’i lider, T02’yi teknik aktarım uzmanı, T03’ü prosedürel üretim uzmanı alır. P01 teslim edilince P02 ve P03 ayrı kopyalarda ilerler. P04 pres deneme paketini, P05 karşılaştırmayı teslim eder. İstiflerde Z03 örnek kontrolünü, Z08 tam set incelemesini üstlenir.

## Kapsam sınırları

- Bir konuyu yeniden ele aldığımızda eski onay yalnızca karşılaştırma içindir. Gerekirse o konudaki görevleri, ölçüleri ve kabul koşullarını güncel amaca göre yeniden belirle. Yeni karar öncekini değiştirir. İlgisiz kararlar ve özellikle istenen sınırlar geçerliliğini sürdürür.
- Blender’da sahne veya oda sınırlarını aşan tek bir model oluşturma. 02–12’deki uzak ve sabit parçaların kademeli görünürlüğünü koru. 01, 13, 14, koridorlar, ışıklar ve hareketli robotlar bu işlemin dışında kalır.
- Serbest makine yerleşimi, satış robotu, yeni makineler, ekonomi ve oda kilitleri, oynanabilir koleksiyon albümü, ortak robot trafiği, güç kapasitesi, aşırı yük, peron ve final bu dağıtımın dışında. Kontrol ünitesinde yalnızca mevcut gövde ele alınır.

**Okuma kılavuzu** — Her satırın tek sahibi vardır. Ön koşul sütunu o işten önce gereken teslimleri gösterir. Hazır, ön koşulu olmayan bir atamadır. İş adındaki bağlantı mevcut referans görselini açar. Kaynaklar [prototipin Python klasöründedir](../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/).

## T · Hazırlık

Mevcut sürümü sabitle ve üretim girdilerini hazırla. İlk üç iş paralel ilerleyebilir.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **T01** | [Mevcut sürüm ve görüş açıları](../.codex/worktrees/peel/production/qa/evidence/paper/PaperHall.png)<br>**Ekip lideri** | Hazır | Çalışan sürümün parçalarını kaynak adı, konum, sorumlu ve karşılaştırma açısıyla eşleştir. | Gişe 2 çalışma açısı ile salon, koridor ve arşivdeki sekiz test açısı tanımlıdır. Eski deneme sahneleri ayrı tutulur. | `ShiftBuild.py`<br>`ShiftStackProfile.py` |
| **T02** | Ölçü ve aktarım kuralları<br>**Teknik aktarım** | Hazır | Blender sürümü ve erişimini doğrula. Birim, eksen, merkez, malzeme yuvası ve dosya adı eşlemesini çıkar. | Kaynak, dışa aktarım ve motor testi ayrı tutulur. Mevcut bir ölçü iki ortamda aynı çıkar. Eksik araç veya erişim açıkça bildirilir. | `NightBake.py`<br>`ShiftPressArt.py` |
| **T03** | Ortak parça envanteri<br>**Prosedürel üretim** | Hazır | Konveyör rulolarını, gişe parçalarını, kapı, pencere, armatür ve boruları tekrar sıklığına göre grupla. | Görünürlüğü, ışığı ya da hareketi bağımsız yönetilen parçalar ayrı işaretlenir. Envanter için sahne değişmez. | `ShiftEquipment.py`<br>`NightArcade.py`<br>`ShiftInteriors.py`<br>`ShiftHallLights.py` |

## P · Sıcak pres

[Oyundaki presi karşılaştır](blender/press.html) · [Oyun gövdesi](blender/PressBody.blend) · [Aktarım ve testler](blender/README.md)<br>İlk Blender modeli ve referansları aşağıda. [Açık pres](blender/Press.png) · [Kapalı pres](blender/Press-closed.png) · [Blender kaynağı](blender/Press.blend)

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **P01** | [Sıcak presin sabit gövdesi](../.codex/worktrees/peel/production/qa/evidence/press/PressDesk.png)<br>**Modelleme** | T01 T02 | Mevcut gövde ölçülerinde tek bir düzenlenebilir model hazırla. Hareketli kapağı, kolu, göstergeyi ve zarfı referans al. | Pres tablası aynı yükseklikte kalır. Menteşe ve zarf yoluna taşma olmaz. Sabit gövde tek başına değiştirilebilir. | `ShiftPressArt.py` |
| **P02** | [Presin boyası ve metal yüzeyleri](../.codex/worktrees/peel/production/qa/evidence/press-body/CurrentPressHeating.png)<br>**Malzeme** | P01 | Gövdenin UV yerleşimini ve boyalı metal, pirinç, demir yüzeylerini hazırla. | Mevcut ışıkta tutamak, besleme aralığı ve gösterge seçilir. Kapak, ibre ve çalışma ışığı bağımsız kalır. | `ShiftPressArt.py`<br>`NightMaterials.py` |
| **P03** | [Kapak ve zarf açıklığı](../.codex/worktrees/peel/production/qa/evidence/press-body/CurrentPressLever.png)<br>**Animasyon** | P01 | Sabit gövdenin salt okunur kopyasında mevcut kapağın kapalı, ara ve 61° açık konumlarını karşılaştır. | Tepsiden geliş, 0,85 saniyelik ısıtma, geri kalkış ve yakın plana geçiş sırasında çakışma olmaz. Mevcut zamanlama korunur. | `ShiftPressArt.py`<br>`ShiftPress.py`<br>`PressTest.py` |
| **P04** | Oyuna aktarılan pres gövdesi<br>**Teknik aktarım** | P02 P03 | Beş sabit parçayı Blender’dan aktar. Baskı plakasındaki pul yuvasını Unreal’da doğrula. Kapak hareketini koru. | Deneme sahnesine tekrar aktarılabilir. Yüzey, yön, ölçek, etkileşim ve çarpışma denetimi kayıtlıdır. | `BakePressBody.py`<br>`PressBody.py`<br>`PressBodyCheck.py` |
| **P05** | [12 aşamalı karşılaştırma](../.codex/worktrees/peel/production/qa/evidence/press-body/CurrentPressFeed.png)<br>**Ekip lideri** | P04 K01 K02 K03 K04 | Mevcut ve aday presi aynı kamera ve ışıkta yan yana sun. Sanat, oynanış ve performans bulgularını ayrı yaz. | Zarfın gelişinden işlem sonuna kadar farklar izlenebilir. Sonraki görsel çalışmaların yönü için kullanıcı değerlendirmesi kayda alınır. | `PressTest.py`<br>`ShiftPlay.py`<br>`ShiftPressCheck.py` |

## Z · Zarf istifleri

İstif tasarımını yeniden ele al. Dış hat, yükseklik, dağınıklık, malzeme, köşe biçimleri, hareket ve üretim yöntemi açık tasarım konularıdır. Önceki örnekleri karşılaştırma için kullan.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **Z01** | [Zarf istifi · Yeni biçim seçenekleri](../.codex/worktrees/peel/production/qa/evidence/paper/PaperDetail.png)<br>**Modelleme** | T02 K01 | Loş salonda farklı dış hat, yükseklik, demet düzeni ve dağınıklık seçenekleri tasarla. Karşılaştırma için LobbyP477’deki 750 zarflık örneği kullan. [İlk örnekler](blender/Stacks.png) · [Birleşik model](blender/Hybrid.blend) · [Üç doluluk](blender/HybridProgress.png) | Uzaktan zarf istifi olarak tanınır. Yakından alınabilir zarf seçilir. Her seçeneğin gerçekçilik ve kullanım açısından güçlü ve zayıf yönleri gösterilir. | `PaperLayers.py`<br>`ShiftLobbyPlan.py`<br>`ShiftStrata.py` |
| **Z02** | [Kâğıt dokusu ve katmanlar](../.codex/worktrees/peel/production/qa/evidence/paper/PaperLetters.png)<br>**Malzeme** | Z01 K02 | Kâğıt rengi, kenar kalınlığı, katman yoğunluğu ve ışık tepkisini farklı yüzeylerle dene. Malzeme ve doku yöntemini adayın ihtiyacına göre seç. | Eğik ışıkta kâğıt katları seçilir. Yakından ve uzaktan tekrar, parıltı ve titreşim kontrol edilir. Üst baskı ve pul okunur. | `PaperWorkshop.py`<br>`ShiftStrata.py`<br>`EnvelopeMix.py`<br>`StampPrint.py` |
| **Z03** | [İstif seçeneklerinin sahne karşılaştırması](../.codex/worktrees/peel/production/qa/evidence/paper/PaperClose.png)<br>**Teknik aktarım** | Z02 | Unreal uzmanıyla adayları aynı ışık ve kamerada dolu, yarı dolu ve son zarflı durumda karşılaştır. Farklı ölçülerin erişim ve geçişlere etkisini raporla. | Gerçekçilik, atmosfer, okunabilirlik, üst zarfa erişim ve çizim yükü değerlendirilir. Seçilen tasarımın gerekçesi kaydedilir. Açık seçimler kullanıcıya sunulur. | `PaperWorkshop.py`<br>`ShiftPaperTest.py`<br>`ShiftRoute.py` |
| **Z04** | [İstif çeşitleri ve yükseklik geçişleri](../.codex/worktrees/peel/production/qa/evidence/paper/PaperArchive.png)<br>**Prosedürel üretim** | Z03 T03 | Seçilen tasarım için stokla değişen bir üretim düzeni kur. Model sayısını, yükseklik gruplarını ve uzak ayrıntı yöntemini görsel çeşitlilik ve maliyet üzerinden belirle. | Yakın istiflerde göze çarpan tekrar, açık dikiş veya ani biçim sıçraması görülmez. Aynı girdilerle sonuç yeniden üretilebilir. | `PaperLayers.py`<br>`PaperWorkshop.py`<br>`ShiftStrata.py` |
| **Z05** | [Üst zarf ve köşe tasarımı](../.codex/worktrees/peel/production/qa/evidence/paper/PaperLetters.png)<br>**Modelleme** | Z03 | Köşe kıvrımını, sarkmayı ve alttan taşan zarfları yeniden tasarla. Biçim ve çeşit sayısını seçilen görsel dile göre belirle. | Üst zarfın sınırı ile pul rahatça seçilir. Kâğıt gövdeye gömülmez, pul havada kalmaz. Gölgeler loş ışıkta inandırıcıdır. | `PaperLayers.py`<br>`PaperWorkshop.py`<br>`ShiftStrata.py` |
| **Z06** | [Aktarım, stok ve görünürlük](../.codex/worktrees/peel/production/qa/evidence/paper/PaperFourteen.png)<br>**Teknik aktarım** | Z04 Z05 | Seçilen model ve malzemeleri kaynaklarıyla eşleştir. Yeni yükseklik geçişlerini, son zarfı, boşalmayı ve iadeyi her iki yönde sına. | Boş istifte görünür parça veya engel kalmaz. Stok tutarlıdır. Uzak oda parçaları yaklaşıldığında zamanında görünür ve geçişler açıktır. | `ShiftStrata.py`<br>`ShiftRoute.py`<br>`ShiftLobby.py`<br>`ShiftHallLights.py`<br>`ShiftPaperTest.py` |
| **Z07** | [Zarf alındığında istifin hareketi](../.codex/worktrees/peel/production/qa/evidence/paper/LobbyStacks.png)<br>**Animasyon** | Z06 K03 | Elle alma, iade ve robotla boşaltma sırasında istifin nasıl alçalıp yerleşeceğini dene. Kâğıdın ağırlığını ve kayma hissini farklı hareketlerle değerlendir. | Her işlemde doğru zarf seçilir ve stok değişimi anlaşılır. Yeni üst zarf ve pul boşluk, çakışma veya titreme olmadan yerleşir. | `ShiftRoute.py`<br>`ShiftCourier.py`<br>`ShiftLobbyTest.py`<br>`StampPeel.py` |
| **Z08** | [İstiflerin görsel ve performans değerlendirmesi](../.codex/worktrees/peel/production/qa/evidence/paper/PaperHall.png)<br>**Ekip lideri** | Z07 | Adayı loş ortamda gerçekçilik, üst zarfın seçilebilirliği ve hareket kalitesiyle değerlendir. QA ile stokları, performans analistiyle tek pencerede A–B–B–A ölçümünü incele. | Aynı yük altında görsel kazanımlar, ortalama FPS, en yavaş %1 ve takılmalar birlikte raporlanır. Sonuç ve açık seçimler proje sahibine sunulur. | `ShiftStackProfile.py`<br>`ShiftPaperTest.py`<br>`ShiftHallLights.py` |

## G · Gişeler

Oyuncunun eline ve kameraya en yakın parçaları, pres denemesinin ardından ayrı ayrı ele al.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **G01** | [Gişe 2 besleme tepsisi](../.codex/worktrees/peel/production/qa/evidence/press/PressTray.png)<br>**Modelleme** | P05 | Ahşap tepsi, pirinç ray ve çıkış yüzeyini mevcut ölçülerde modelle. | Zarf tepside ve pres tablasına geçişte gömülmez. El ve kamera açısından giriş ağzı açıktır. | `ShiftPressArt.py`<br>`ShiftPress.py` |
| **G02** | [Gişe 2 masaüstü öğütücü](../.codex/worktrees/peel/production/qa/evidence/press/PressShred.png)<br>**Modelleme** | P05 | Masaüstündeki gövde, üst besleme yarığı ve silindirleri mevcut sınırlarıyla hazırla. | 40 × 30 × 32 cm dış ölçü ve üst giriş korunur. Boş zarfın otomatik geçişi kesilmez. | `ShiftDesk.py`<br>`ShiftPlay.py` |
| **G03** | [Gişe 1 mekanik pul alım kasası](../.codex/worktrees/peel/production/qa/evidence/till/TillDesk.png)<br>**Modelleme** | P05 | Kasa gövdesini hazırla. Hareketli parçaları ve gösterge alanlarını mevcut parça ayrımıyla bırak. | Boş, dolu, teklif ve ödeme konumları çerçeve içinde kalır. Yazılar kapanmaz. | `ShiftTillArt.py`<br>`ShiftTill.py` |
| **G04** | [Gişe ekipmanının yüzeyleri](../.codex/worktrees/peel/production/qa/evidence/till/TillOffer.png)<br>**Malzeme** | G01 G02 G03 | Tepsi, öğütücü ve kasa için tekrarlanabilir ahşap, metal ve kaplama yüzeyleri oluştur. | Gişe 1 ile 2 loş ışıkta ayırt edilir. Kasa tutarı ve işlem göstergeleri okunur. | `NightMaterials.py`<br>`ShiftTillArt.py` |
| **G05** | [Gişelerde hareket ve temas](../.codex/worktrees/peel/production/qa/evidence/till/TillPaid.png)<br>**Animasyon** | G01 G02 G03 | Referans kopyalarında tepsi, otomatik öğütme ve satış kasası hareketlerini karşılaştır. | Zarfı iade, işlemi iptal ve satışı tamamlama yollarında kesişme olmaz. Kapasite bir zarf ve bir pul kalır. | `PressTest.py`<br>`ShiftSaleTest.py`<br>`ShiftLobbyTest.py` |
| **G06** | Gişe teslim paketi<br>**Teknik aktarım** | G04 G05 | Her parçayı ayrı değiştirilebilir dosya olarak teslim et. Mevcut hareketli nesne adlarıyla eşleştir. | Unreal ekibi tepsi, öğütücü ve kasayı ayrı ayrı sınayabilir ve tek başına eski hâline döndürebilir. | `ShiftBuild.py`<br>`ShiftPlay.py`<br>`ShiftTest.py` |

## H · Otomasyon hattı

Önce tek bir hat üzerinde çalış. Mevcut 18 hattı ve yerleşim farklarını tek tek denetle.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **H01** | Ayaklı pul ayırıcı<br>**Modelleme** | P05 | Var olan besleme ağzı, tepsi, ana gövde ve bant çıkışını modelle. | Robotun teslim konumu ve bant hizası korunur. 02 ve 12 eşiklerinden makinenin yönü anlaşılır. | `ShiftEquipment.py`<br>`ShiftRoute.py` |
| **H02** | Kontrol ünitesi<br>**Modelleme** | P05 | Mevcut optik okuyucu ve kontrol tablasını ayrı bir görsel parça olarak hazırla. | Okuyucu ayırıcıdan seçilir. Kontrol veya satış kuralı eklenmez. | `ShiftEquipment.py` |
| **H03** | Ayaklı öğütücü<br>**Modelleme** | P05 | Hat sonundaki dik gövdeyi ve bant girişini hazırla. | Bant ile ağız birleşimi açık kalır. Masaüstü öğütücüyle karışmaz, geçiş alanına taşmaz. | `ShiftEquipment.py`<br>`ShiftRoute.py` |
| **H04** | Konveyör ve rulolar<br>**Prosedürel üretim** | T03 H01 H03 | Mevcut uzunlukta tekrarlanabilir rulo ve yan ray parçaları üret. | Ayırıcı ve öğütücü ile iki uç hizalanır. Bant üzerindeki hareketli zarf ayrı kalır. | `ShiftEquipment.py`<br>`ShiftRoute.py` |
| **H05** | Tekerlekli yardımcı robot<br>**Modelleme** | P05 | Ortak şasi, tekerlekler ve taşıma tepsisini mevcut robot ölçülerinde hazırla. | Aktif ve yedek robot aynı temel modeli kullanabilir. Yük yüzeyi zeminden 46 cm yükseklikte kalır. | `ShiftEquipment.py`<br>`ShiftBuild.py` |
| **H06** | Şarj noktası ve bekleme cebi<br>**Prosedürel üretim** | T03 H05 | Zemine gömülü şarj alanını ve yedek robotun durduğu bölümü hat yerleşimine göre ayır. | 240 × 500 cm hat alanı, robot dönüş boşluğu ve iki farklı park konumu korunur. | `ShiftEquipment.py`<br>`ShiftBuild.py`<br>`ShiftLayout.py` |
| **H07** | Hat ve robot yüzeyleri<br>**Malzeme** | H02 H04 H06 | Makine gövdeleri, rulo, hazne ve şarj yüzeylerini ortak bir malzeme setinde düzenle. | Karanlıkta giriş ve çıkış yönleri okunur. Hareketli ve ışıklı parçalar malzemeye gömülmez. | `ShiftEquipment.py`<br>`NightMaterials.py` |
| **H08** | Robot ve hat hareket kontrolü<br>**Animasyon** | H04 H06 | Mevcut alma, taşıma, teslim, bant ve şarj konumlarında temas alanlarını karşılaştır. | Robot en yakın erişilebilir istife gider. Kesintide bant ve şarj bekler. Yedek robot çalışmaz. Yeni hareket eklenmez. | `ShiftCourier.py`<br>`ShiftRoute.py`<br>`ShiftNightTest.py` |
| **H09** | 18 hat için teknik teslim<br>**Teknik aktarım** | H07 H08 | Bir hattın ölçülerini doğrula, ardından her hattın yerleşim ve görünürlük eşlemesini kontrol et. | 18 aktif ve 18 yedek konumu örtüşmez. 14’te ön 48 istif ile ikinci hattın ayrı durumları korunur. | `ShiftBuild.py`<br>`ShiftCross.py`<br>`ShiftHallLights.py`<br>`ShiftTest.py` |

## M · Salon ve koridorlar

Ortak yapı parçalarını üret. Oda sınırları, üstü örtülü geçitler ve ışık grupları ayrı kalsın.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **M01** | [Ana salonun yapı parçaları](../.codex/worktrees/peel/production/qa/evidence/paper/PaperHall.png)<br>**Prosedürel üretim** | T03 P05 | Mevcut sütun, kemer, pencere ve süpürgelikleri yeniden kullanılabilir birimlere ayır. | Salonun ölçüleri, gişelere görüş ve istiflerin arasındaki iki geçiş yolu korunur. | `NightArcade.py`<br>`ShiftLobbyPlan.py` |
| **M02** | [Gişelerin ahşap doğramaları](../.codex/worktrees/peel/production/qa/evidence/lobby/LobbyCounters.png)<br>**Modelleme** | P05 | Ahşap bölmeler, pencere çerçeveleri ve tezgâhları mevcut gişe ölçülerine göre hazırla. | Etkileşim mesafesi, cihaz yerleri ve Gişe 1 ile 2 arasındaki görüş değişmez. | `NightCounter.py`<br>`NightArcade.py` |
| **M03** | İki koridorun ortak parçaları<br>**Prosedürel üretim** | T03 P05 | Kapı kasaları, camlar, armatürler ve boruları iki koridorda kullanılacak parçalara ayır. | 01–07 ve 08–13 bağlantıları açık kalır. 14’ün salona doğrudan bağlantısı değişmez. | `NightPortal.py`<br>`ShiftBuild.py`<br>`ShiftLayout.py` |
| **M04** | Arşiv odalarının mimari parçaları<br>**Prosedürel üretim** | M03 | 14 odanın kabuk, oyuk, pencere ve taşıyıcılarını ölçü farklarıyla listele. Düzenlenebilir mimari parçaları ayrı kaynakta hazırla. | Her odanın genişliği, derinliği, tavanı ve kapı eşiği mevcut yerleşime uyar. Odalar birbirinden bağımsızdır. | `ShiftLayout.py`<br>`ShiftInteriors.py` |
| **M05** | [Ortak mimari yüzeyler](../.codex/worktrees/peel/production/qa/evidence/lobby/LobbyArrival.png)<br>**Malzeme** | M01 M02 M04 | Ahşap, buzlu cam, taş, sıva ve metal için ortak yüzeyler hazırla. | Sıcak gişe ahşabı, soğuk pencere ışığı ve koridor derinliği mevcut ışıklarla karşılaştırılır. | `NightMaterials.py`<br>`NightArcade.py`<br>`ShiftInteriors.py` |
| **M06** | Salon ve koridor aktarım sınırları<br>**Teknik aktarım** | M05 | Parçaları oda, görünürlük, hareket ve ışık devresi sınırlarına göre teslim et. Unreal uzmanıyla ayrı test sahnesinde aktarımı doğrula. | Oda sınırlarını aşan birleşim yoktur. 02–12’nin uzaktaki sabit parçaları geri gelir. 01, 13, 14 ve koridorlar görünür kalır. | `ShiftHallLights.py`<br>`ShiftNightLights.py`<br>`NightBake.py` |

## O · 14 oda

Her odayı eşikten ve olayın izlendiği konumdan kontrol et. Olay olmayan yerlerde ikinci açı normal kullanım konumudur.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **O01** | [01 · Pencere ve duvar lambası](../.codex/worktrees/peel/production/qa/evidence/paper/PaperArchive.png)<br>**Malzeme** | M06 | Pencere, pirinç aplik ve ahşap yüzeyi mevcut yağmur ve lamba ışığı altında karşılaştır. | İstifin ince kenarları seçilir. Sesli olaya yeni hareket veya siluet eklenmez. | `ShiftInteriors.py`<br>`ShiftEcho.py` |
| **O02** | [02 · Posta gözleri](../.codex/worktrees/peel/production/qa/evidence/echo/ArchiveCubbies.png)<br>**Animasyon** | M06 | Posta gözü kapağının açık ve kapalı konumlarını yeni çerçeveyle kontrol et. | Oyuncu arkasını dönüp geri baktığında açık göz görünür. Hareket duvara gömülmez. | `ShiftInteriors.py`<br>`ShiftEchoArt.py` |
| **O03** | [03 · Telli bölme ve siluet](../.codex/worktrees/peel/production/qa/evidence/night/NightRoom03.png)<br>**Modelleme** | M06 | Bölmenin çerçevesini ve tel aralıklarını mevcut siluetle birlikte değerlendir. | Sağ uçtan bakıldığında kesinti sırasında cam arkasındaki figür okunur. Işık grubu korunur. | `ShiftInteriors.py`<br>`ShiftHauntArt.py` |
| **O04** | [04 · Beton ayak ve memur](../.codex/worktrees/peel/production/qa/evidence/echo/ArchiveCoat.png)<br>**Animasyon** | M06 | Koyu paltolu memurun geri çekilişini beton ayağın görünür sınırıyla karşılaştır. | Siluet doğru açıdan görülür. Mevcut hareket sonunda ayağın arkasında kalır. | `ShiftInteriors.py`<br>`ShiftEchoArt.py` |
| **O05** | [05 · Sıva izi ve parçacıklar](../.codex/worktrees/peel/production/qa/evidence/night/NightRoom05.png)<br>**Prosedürel üretim** | M06 | Duvardaki sıva izini ve dökülen mevcut parçaların başlangıç konumlarını eşleştir. | İşlem ön koşulu ve kesinti sırası korunur. Parçalar başlangıçta gizlidir. | `ShiftHauntArt.py`<br>`ShiftNight.py` |
| **O06** | [06 · Islak iz ve zemin](../.codex/worktrees/peel/production/qa/evidence/echo/ArchiveHeel.png)<br>**Malzeme** | M06 | Mevcut ayak izini zemin ve sütun dibinde fener açık ve kapalıyken karşılaştır. | İz işaretli konumda kalır. Fener altında seçilir ve zeminle titreşmez. | `ShiftInteriors.py`<br>`ShiftEchoArt.py` |
| **O07** | [07 · Buzlu cam ve yansıma](../.codex/worktrees/peel/production/qa/evidence/echo/EchoRemains.png)<br>**Malzeme** | M06 | Köşe camının yüzeyini hareketli ve sabit siluetle birlikte karşılaştır. | Oyuncu uzaklaşınca yansıma yerinde kalır. Çıkıp dönünce konumu değişmez. | `ShiftLookingGlass.py`<br>`ShiftEcho.py` |
| **O08** | 08 · Alçak tavan ve dinlenme alanı<br>**Malzeme** | M06 | Mevcut alçak tavan, pencere ve duvarların görünümünü denetle. | Odanın sakin kimliği ve geçiş açıklığı korunur. Yeni korku olayı eklenmez. | `ShiftInteriors.py`<br>`ShiftEcho.py` |
| **O09** | [09 · Ceviz bölme ve metal kapak](../.codex/worktrees/peel/production/qa/evidence/echo/ArchiveConduit.png)<br>**Animasyon** | M06 | Arka kapak ve rayların hareket boşluğunu ceviz bölme sonrasındaki açıdan kontrol et. | Kapak iki konumda da görünür. Hareket sırasında geometri kesişmez. | `ShiftInteriors.py`<br>`ShiftEchoArt.py` |
| **O10** | [10 · Kemer ve pirinç posta ağzı](../.codex/worktrees/peel/production/qa/evidence/echo/ArchiveHatch.png)<br>**Animasyon** | M06 | Mevcut kanat ve menteşe hareketini kemer altından izle. | Kanat açılıp kapanırken çerçeveye takılmaz. Hareket ekseni korunur. | `ShiftInteriors.py`<br>`ShiftEchoArt.py` |
| **O11** | [11 · Bakır tel ve klipsler](../.codex/worktrees/peel/production/qa/evidence/night/NightRoom11.png)<br>**Prosedürel üretim** | M06 | Süpürgelikteki klips dizilimini mevcut tel hareketine göre kontrol et. | İki uç bağlı kalır. Kesinti boyunca ilerleyen hareket görünür, oda devresi bağımsızdır. | `ShiftHauntArt.py`<br>`ShiftNightLights.py` |
| **O12** | [12 · Arşiv planı ve pano](../.codex/worktrees/peel/production/qa/evidence/echo/ArchivePlan.png)<br>**Malzeme** | M06 | Planın yüzeyini ve çerçevesini eşikten ve yakın plandan incele. | Planın önü kapanmaz. Yaklaşıldığında mevcut atmosfer ve ses davranışı korunur. | `ShiftInteriors.py`<br>`ShiftEchoArt.py` |
| **O13** | [13 · Ray izleri ve arka duvar](../.codex/worktrees/peel/production/qa/evidence/echo/ArchiveTracks.png)<br>**Prosedürel üretim** | M06 | İki ray izini mevcut zemine ve duvar bitişine göre hazırla. | İzler sesin kesildiği duvarda biter. Geçişte yeni çarpışma çıkmaz. | `ShiftInteriors.py`<br>`ShiftEchoArt.py` |
| **O14** | [14 · Kepenk, sürgü ve iki yerleşim](../.codex/worktrees/peel/production/qa/evidence/night/NightRoom14.png)<br>**Animasyon** | M06 H09 | Ön istifli ve çift hatlı görünümde kapalı kepengi, sürgü hareketini ve görüşü denetle. | Ön 48 istifin 32.160 zarfı korunur. İkinci hat mevcut koşullarla gelir. Sürgü seçilir, peron açılmaz. | `ShiftInteriors.py`<br>`ShiftHauntArt.py`<br>`ShiftCross.py` |

## K · Karşılaştırma ve işlev kontrolleri

K01–K04 önceki sürümü belgeler. Bir konu yeniden açıldığında o konudaki gözlemler yeni tasarımı değerlendirmeye yardımcı olur. Kapsam dışındaki işlevleri ayrıca kontrol et.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **K01** | [İstifler · Mevcut durum kaydı](../.codex/worktrees/peel/production/qa/evidence/paper/PaperDetail.png)<br>**Prosedürel üretim** | T01 | Bugünkü 16 gövde, dört kıvrık köşe, düz üst zarf ve yükseklik geçişlerini karşılaştırma için kaydet. Adayların biçim ve hareket farklarını ayrıca göster. | Ölçüm sahnesi salonda 1.204, odalarda 1.496 istif ve toplam iki milyon zarf içerir. Gişe 2’deki beş tanıtım zarfı ayrı sayılır. | `ShiftLobbyPlan.py`<br>`ShiftStrata.py`<br>`ShiftPaperTest.py` |
| **K02** | [Zarf baskıları ve pul kimliği](../.codex/worktrees/peel/production/qa/evidence/stamps/06-glint.png)<br>**Malzeme** | T01 | Üç zarf desenini, dört gündelik pulu, 405 il pulunu ve yedi korumalı gravürü kaynak listesiyle eşleştir. | İstif, el ve uçuş aynı baskıyı kullanır. Yalnızca Antik Yedi Harika hologramlıdır. Orijinal baskı dosyaları korunur. | `EnvelopeMix.py`<br>`StampPrint.py`<br>`StampStock.py`<br>`StampTest.py` |
| **K03** | [Bükerek sökme ve sağ üst sayaç](../.codex/worktrees/peel/production/qa/evidence/peel-counter/02-target.png)<br>**Animasyon** | T01 | Mevcut kıvrılma, yarıda bırakma, yeniden tutma, iade ve uçuş anlarını karşılaştırma dizisine al. | Uçuş sağ üst sayaçta biter. Boş zarf otomatik öğütülür. Yedi Harika kendi zarflarıyla korunur. | `StampPeel.py`<br>`ShiftPlay.py`<br>`ShiftTest.py` |
| **K04** | [Fener ve kesinti bağlantıları](../.codex/worktrees/peel/production/qa/evidence/night/NightBeam.png)<br>**Teknik aktarım** | T01 | Fener, oda lambaları ve ipucu ışıklarının mevcut bağlantılarını kaydet. Aktarım öncesi ve sonrası ayrı kontrol et. | 03, 05, 11 ve 14’te kesintiler sırasıyla 2 / 4,5 / 7 / 8,5 saniyedir. Erken çıkışta elektrik döner. Yakın plan sonrası fener eski durumuna döner. | `ShiftNight.py`<br>`ShiftNightLights.py`<br>`ShiftNightTest.py` |

## D · Teslim

Blender kaynaklarını ve dışa aktarılan dosyaları ayrı teslim et. Son kararı proje sahibi verir.

| Kod | İş ve sorumlu | Ön koşul | Teslim | Kabul kontrolü | Kaynak |
|---|---|---|---|---|---|
| **D01** | Tekrar üretilebilir teslim<br>**Teknik aktarım** | Z08 G06 H09 M06 O01–O14 | Her paketin kaynak dosyasını, dışa aktarımını, malzeme ve parça eşlemesini Unreal uzmanına ilet. | Tekrar aktarım ve haritayı yeniden üretme denemesi ayrı sahnede doğrulanır. Eksik bağımlılıklar ve denenmeyen kısımlar açıkça belirtilir. | `NightBake.py`<br>`ShiftBuild.py`<br>`ShiftHallLights.py` |
| **D02** | [Karşılaştırma ve son karar](../.codex/worktrees/peel/production/qa/evidence/paper/PaperFourteen.png)<br>**Ekip lideri** | D01 K01 K02 K03 K04 | Karşılaştırma ve işlev kontrollerini aday sürümde tekrarlat. Paket bazında görsel, oynanış, teknik aktarım ve performans farklarını birleştir. | Her oda iki yönde geçilebilir. Sonuçlar, açık riskler ve kullanıcı kararı ayrı gösterilir. Onaylanmayan değişiklik ana oyuna alınmaz. | `ShiftTest.py`<br>`ShiftPaperTest.py`<br>`ShiftStackProfile.py` |

## Teslim değerlendirmesi

- **Sanat yönetmeni** — Aynı Unreal ışığı, kamera ve çözünürlükle eski ve aday görünümü karşılaştırır. Yakın planı ve normal kullanım mesafesini inceler. 14 odada eşik ve olay açısını ayrı kaydeder.
- **Teknik sanatçı ve Unreal uzmanı** — Blender kaynağını ve dışa aktarımı ayrı tutar. Ölçek, eksenler, hareketli parçalar, doku yolları ve çarpışmayı kontrol eder. Unreal uzmanı ayrı sahnede tekrar aktarır ve harita üretimini sınar. Onaylanmış sürümün üzerine yazılmaz.
- **Oynanış uzmanı ve QA** — Etkilenen işlemi başarı, iptal ve iade yollarında sınar. Hat ve oda teslimlerinde 14 odanın iki yönde geçişini, 14’ün iki düzenini, boş gezintiyi ve hızlı geçişi kontrol eder.
- **Performans analisti** — Güncel optimize sürüm A, aday B olacak şekilde tek pencerede 1440 × 810 ve aynı ayarlarla A–B–B–A ölçer. Giriş, istif yakını, 01 ve 14 ile gidiş ve dönüşü karşılaştırır. Ortalama FPS, en yavaş %1, GPU süresi, çizim çağrıları ve 33 ms üzerindeki kareleri bildirir.
- **Blender lideri** — Her teslimde görselleri, kaynak sürümünü, kontrolleri, açık riskleri ve denenmeyen kısımları toplar. Paylaşılan dosyayı aynı anda yalnızca bir kişi düzenler. Bir sorun varsa ilgili işin sahibine geri yollar.
- **Proje sahibi** — Yeniden ele alınan konuda sunulan seçenekleri değerlendirir. Güncel talimatı esas alınır. Açık kalan seçimler ve konunun dışına taşan değişiklikler kendisine sunulur.

Z08 ölçümünde giriş ortalaması önceki sürümde 71,13 FPS, birleşik C’de 71,60 FPS. En yavaş %1 ortalaması sırasıyla 55,05 ve 59,62 FPS. İki sürümde de girişte 5.047 uzak parça gizlendi. Koşu başına bir oyun penceresi kullanıldı.

## Mevcut kanıtlar

- [Oyun başlatıcısı](../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Shift.cmd) ve [referans görüntüleri](../.codex/worktrees/peel/production/qa/evidence/).
- Önceki test kayıtları [salon](../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Saved/Logs/HallLobbySmoke.log) ve [14 odalı sürüm](../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Saved/Logs/HallFullSmoke.log) için ayrı tutulur.
- [Önceki salon optimizasyonu](../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Saved/Profiling/StackFPS-Solo.csv) · [Birleşik istiflerin FPS karşılaştırması](blender/index.html#fps)

Kaynak bağlantıları bu çalışma alanındaki `peel` kopyasına gider. `Saved` içindeki önceki test kayıtları yereldir. Bir kayıt eksikse ilgili sonuç yeniden ölçülene kadar doğrulanmamış sayılır.
