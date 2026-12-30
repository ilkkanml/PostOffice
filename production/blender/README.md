# Altıncı Satır · Blender ve Unreal

## Nesne tasarımı

**Otomasyon hattı** · [Unreal görüntüleri ve Blender kaynakları](otomasyon.html)

| Parça | Düzenlenebilir sahne | Üretim |
|---|---|---|
| Kollar ve yük teması | [Handling](workshop/Handling.blend) | [Teleskopik kollar ve hareket provası](scripts/transfer_kit.py) |
| Isıtıcı, makine ağızları, sepet ve kaset yuvası | [Ports](workshop/Ports.blend) | [Makine bağlantıları](scripts/service_ports.py) |
| Silindirler, hareketli bant ve yükler | [Conveyor](workshop/Conveyor.blend) | [Konveyör](scripts/conveyor_kit.py) |
| Çift hat ve S dönüşü | [Junction](workshop/Junction.blend) | [Ayrım ve birleşim](scripts/junction_kit.py) |
| Şarj tablası ve yaylı kontak | [Charging](workshop/Charging.blend) | [Şarj](scripts/charge_kit.py) |

Üretim betikleri Blender arka plan kipinde çalışır. `--output` uzantısız sahne yolunu, `--data` aynı adlı JSON dosyasını, `--runtime` kampanyanın `Content/Python` dizinini alır. `SourceArt/PostalRobots` içindeki çıktıları Unreal editöründe `BakeServiceKit.py` ile aktar. Model değiştiğinde eski paketin üstüne yazmayı önlemek için içe aktarıcı kaynak özetini denetler.

Yeni bir nesneye başlarken [Blender üretim promptunu](nesne-tasarimi.md) doldur. Ölçüyü, malzeme birleşimlerini ve kamera açılarını modelin ilk taslağında belirle. Aynı nesne farklı yerlerde kullanılıyorsa tek kaynaktan üret ve bütün görünümleri oyunda karşılaştır.

**Pul kaseti** · [Düzenlenebilir Blender modeli](workshop/pul-kaseti.blend) · [Yakın plan](workshop/pul-kaseti.png) · [Üretim betiği](scripts/cassette.py)

Emaye kaplı sac kasetin ölçüleri 20 × 14 × 6 cm. Makine, oyuncu ve satış robotu aynı oyun modelini kullanır. Dolu kasetlerin taşıma bantları robota aittir.

**Zarf ve satış robotları** · [Tasarım promptu ve oyun içi görüntüler](robot-tasarimi.md) · [Düzenlenebilir Blender sahnesi](workshop/posta-robotlari.blend) · [Stüdyo görünümü](workshop/posta-robotlari.png) · [Üretim betiği](scripts/postal_robots.py)

Kampanyada petrol yeşili robot zarfları, oksit kırmızısı robot pul kasetlerini taşır. Aşağıdaki H05 kaydı ilk Studio modeline aittir.

[Oyun içi karşılaştırma](index.html) · [Birleşik istif](Hybrid.blend) · [Pres karşılaştırması](press.html) · [Sıcak presin ilk modeli](Press.blend) · [İlk A ve B istifleri](Stacks.blend) · [Görev panosu](../blender-panosu.html)

## Studio · 14 odalı model incelemesi

[Studio sürümünü aç](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Studio.cmd) · [103 oyun içi görüntüyü incele](workshop.html) · [Kaynak dizini](workshop/) · [Parça ve yüzey listesi](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/SourceArt/Workshop/index.json)

Gişe 2 için **F** ile masaya git. Zarfı sağdaki tepsiye bırak, presi ve solundaki öğütücüyü dene. Gişe 1’de kasanın hareketini görmek için tek pul sat. **L** ile odalara, **T** ile fenere, **B** ile bulunduğun odadaki otomasyon hattına erişebilirsin. Eski karşılaştırma sürümü [Shift.cmd](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Shift.cmd) ile açılır. İki başlatıcı ayrı haritalar kullanır. Önceki harita korunur.

### Model kaynakları

| Model | Blender parçası | Üçgen | Yüzey grubu |
|---|---:|---:|---:|
| [G01 · Besleme tepsisi](workshop/tray.blend) | 39 | 3.428 | 5 |
| [G02 · Masaüstü öğütücü](workshop/desktop.blend) | 113 | 10.092 | 6 |
| [G03 · Pul alım kasası](workshop/till.blend) | 115 | 11.652 | 7 |
| [H01 · Ayaklı pul ayırıcı](workshop/sorter.blend) | 76 | 5.400 | 7 |
| [H02 · Kontrol ünitesi](workshop/checker.blend) | 52 | 4.032 | 9 |
| [H03 · Ayaklı öğütücü](workshop/mill.blend) | 74 | 6.056 | 6 |
| [H04 · Konveyör](workshop/belt.blend) | 62 | 3.016 | 4 |
| [H05 · Tekerlekli robot](workshop/robot.blend) | 62 | 4.136 | 6 |
| [H06 · Şarj ve park](workshop/dock.blend) | 50 | 1.112 | 5 |

- **G04–G06** için [gişe modelleri](scripts/counter_kit.py) eski `DeskFeed`, `DeskTool` ve `DeskTillBody` konumlarına oturuyor. Tepsinin ön rayı zarfın inişini, öğütücü kanalı dikey geçişi açık tutuyor. Kasa kolu, çekmece, yazılar ve tutar ayrı. İşlem başına bir zarf ve bir pul, 0,85 saniye ısıtma, iptal, pulun kıvrılıp sağ üste uçması, öğütme ve satış denendi.
- **H07–H09** için [ortak hat](scripts/line_kit.py) 18 kez kullanılıyor. Hat başına 240 × 500 cm ayrıldı. İki robotun yük tablaları yerel 46 cm yükseklikte. 18 aktif ve 18 yedek robot görseli var. Bekleyen robot hareketsiz. Alma, 64 zarflık test yükü, teslim, bantta ilerleme ve şarj görüntülendi. Kesinti sırasında batarya ile seyahat sürüyor. Bant, yük boşaltma ve şarj duruyor.
- **M01–M06** için [14 profil](workshop/building.blend) ve [16 koleksiyonlu yerleşim](workshop/floorplan.blend) hazır. Yerleşim, mimari referans sahnesi olarak 5.028 nesne içeriyor. [Seçim kuralları](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/HouseParts.py) salonda 1.410, koridorlarda 692 ve odalarda 675 parçaya yeni profil uyguluyor. Bağımsız ışıklar, yazılar, animasyonlar ve çarpışma sınırları Unreal’da kaldı. 02–12’deki uzak nesneler kameranın dönüşünde yeniden göründü.
- **O01–O14** için her oda eşiği karşılaştırıldı. 03, 05, 11 ve 14’teki kesintiler ile diğer on odadaki olay denetimleri geçti. 07’de yansıma, odadan çıkıp dönünce de aynı yerde kaldı. 08 sakin kaldı. 06’nın ıslak izleri, 12’nin panosu ve ayaklı öğütücüsü fener açık ve kapalıyken çekildi. 12’de öndeki makineler fener kapalıyken koyu kalıyor. 14’te 48 istifin 32.160 zarfı kayıp olmadan işlendi ve ikinci hat açıldı.
- **K01–K04** için 1.204 salon ve 1.496 oda istifi, toplam 2.000.000 zarf, üç zarf deseni, dört gündelik pul, 405 il pulu ve yedi korumalı hologramın eşleşmeleri denetlendi. 416 kimliğin dizin denetimi Python’da yapıldı. Bütün pullar tek tek ekranda incelenmedi. 13 denetim dosyasında 31 birim testi ile 7 bağımsız betik geçti.
- **D01** için 11 Blender kaynağı tekrar açıldı. [Aktarım](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/WorkshopBake.py) ve [yeniden yükleme](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/StudioRefresh.py) sonucunda 2.777 mimari parça ve 792 yüzey grubunun tamamı kayıtlı paketiyle eşleşti. Son denetimde değişiklik sayısı sıfırdı.
- **D02** için 27 eşleşen kamera çifti ve 49 ek görüntü hazır. Oyun içi çarpışma taramasında 14 odanın tümünde iki yönlü geçiş açık, arka duvar kapalı. Gişelerdeki üç sabit gövde 114 parçadan 18 görünür gruba indi. Hattın 135 sabit parçası 31 görünür gruba, robot başına 21 parça 6 gruba indi. Eski 126 çarpışma kutusu ayrıca tutuluyor. Bunlar model sayılarıdır. Tek pencere FPS ölçümü ve sahibin son görsel kararı açık. Testler sessiz çalıştı.

### Studio haritasını yeniden üretmek

Blender 4.5 ile Unreal Editor 5.8.4 yürütülebilir dosyalarının kabukta erişilebilir olduğu ortamda proje kökünden çalıştırılır. Kaynaklar gövde, hat ve mimari için ayrı düzenlenebilir. Yeniden üretmek aynı adlı üretilmiş çalışma dosyalarının üzerine yazar.

```powershell
$game = (Resolve-Path '.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice').Path
blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python production/blender/scripts/workshop.py -- "$game"
UnrealEditor.exe "$game/PostOffice.uproject" "-ExecutePythonScript=$game/Content/Python/NightBake.py" -PostBuild -PostShift -NightShift -RoomEchoes -LobbyMail -WorkshopKit -RenderOffscreen -d3d12 -unattended -NoSplash -NoLiveCoding -NoP4 -NoAutoReimport
UnrealEditor.exe "$game/PostOffice.uproject" "-ExecutePythonScript=$game/Content/Python/StudioRefresh.py" -PostBuild -RenderOffscreen -d3d12 -unattended -NoSplash -NoLiveCoding -NoP4 -NoAutoReimport
```

[Model üretimi](scripts/workshop.py), [mimari profiller](scripts/house_kit.py) ve [yerleşim](scripts/assembly.py) santimetre ölçeğini kullanır. `-WorkshopKit` ayrı `ArchiveShiftTillNightEchoLobbyStudio` haritasını üretir. Tek gövde kıyası için bu komuta `-OriginalTray`, `-OriginalDesktop` veya `-OriginalTill` eklenebilir. Bu seçenekteki eksik grupları beklemeyen StudioRefresh yalnızca tam pakette çalıştırılır. Gerçek oyun başlatıcısında test bayrağı bulunmaz.

[Oyun içi bakışlar](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/StudioTest.py) için Unreal oyun komutuna `-ShiftTest -StudioViews -StudioNew` eklenir. Karşılaştırma için eski haritada `-StudioNew` çıkarılır. [Ek hareketler](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/StudioDetail.py) için `-ShiftTest -StudioRecord -StudioDetail` kullanılır. Pres, kasa, fener, yansıma ve sabit olay açıları sırasıyla `-PressTest -BodyTest`, `-TillTest`, `-NightTest`, `-EchoTest` ve `-EchoTest -EchoGallery` ile ayrı oturumlarda denenir. Her birinde `-ShiftTest -StudioRecord` kullanılır. Salon testi `-ShiftTest -LobbyTest`, tam geçiş testi `-ShiftTest` ile çalışır.

## Z01–Z08 · Birleşik istif C

A’nın sıkı tabanı ile B’nin düzensiz katları bir araya geldi. Blender 4.5.18 LTS ve Cycles ile hazırlanan [kenar](Hybrid.png), [üst zarf](HybridTop.png) ve [üç doluluk](HybridProgress.png) incelemeleri görsel kaynaklardır. Üst zarf ve pul her durumda ayrı. [Oyun sürümü](../../.codex/worktrees/peel/prototypes/postoffice-concept/README.md) için aynı görünüm daha az üçgenle yeniden modellendi. Stok, zarf alma, pul sökme ve pres hareketleri değişmedi.

| Blender örneği | En × derinlik × yükseklik | 1.204 açı için en dar kenar payı |
|---|---|---:|
| 750 zarf | 24,48 × 12,99 × 118,22 cm | 0,28 mm |
| 375 zarf | 24,22 × 12,98 × 59,81 cm | 0,28 mm |
| Son zarf | 22,00 × 11,20 × 1,53 cm | 8,69 mm |

Giriş salonundaki her dönüş açısı için üç örneğin de yatay sınırları kontrol edildi. Dokuz gerçek konumda başlangıç adetleri, tümü 750, tümü 375 ve tümü bir zarfla 4 × 36 çiftin üçgenleri sınandı. Gövde ve üst zarflar kesişmedi. Bu kontroller Blender geometrisini kapsıyor. Oyun gerçek istif yüksekliğini stok sayısına ve konuma göre belirliyor.

### Unreal 5.8.4 sonuçları

- [Giriş](../../.codex/worktrees/peel/production/qa/evidence/hybrid/HybridHall.png) ve [14 odadaki](../../.codex/worktrees/peel/production/qa/evidence/hybrid/HybridFourteen.png) 2.700 gövdenin tamamı yeni seti kullanıyor. Dolu, yarım, 390, 122, 12 ve son zarf durumları girişte 477, ilk arşiv hattında 9 numaralı istifte denendi. Alma, iade, çarpışma ve üst zarf ile pul eşleşmesi geçti. Toplam iki milyon zarf ile 412 özel pulun konumları değişmedi.
- Pres, pulun bükülerek sökülmesi, yarıda bırakma, yeniden tutma, sağ üst sayaca uçuş, otomatik öğütme ve satış denendi. 14. odada robot ön sırayı kayıpsız boşalttı. İkinci hat kuruldu.
- [PaperHybrid.py](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/PaperHybrid.py) uzak görünümde köşe konumları birbirine en yakın komşu demetleri birleştirir. 16 gövde ve dört köşe Unreal içinde üretildi. Birleşik sette uzun gövdeler yakında 2.132–2.328, uzakta 672 üçgen içerir.

| 2.700 başlangıç gövdesi | Önceki | Birleşik | Fark |
|---|---:|---:|---:|
| Tümü yakın model | 6.893.400 | 6.021.956 | −%12,6 |
| Tümü uzak model | 2.081.184 | 1.813.584 | −%12,9 |

Toplamlar yalnız istif gövdelerini içerir. Kamera görünürlüğü, üst zarflar, pullar ve gölgeler hesaba katılmadı.

## Z08 · Tek pencere performansı

1440 × 810, DirectX 12, ekran ölçeği %100. Dikey eşitleme, dinamik çözünürlük ve FPS sınırı kapalı. İki sürümde de salon görünürlük optimizasyonu açık ve girişte 5.047 uzak parça gizli. Oturumlar önceki → C → C → önceki sırasıyla çalıştı. Girişte tek tek ölçülen FPS değerleri 70,47 → 71,31 → 71,88 → 71,78.

| Bakış | Önceki FPS | C FPS | Fark | En yavaş %1 FPS | P99 ms | En uzun kare ms | 33 ms üzeri |
|---|---:|---:|---:|---:|---:|---:|---:|
| Giriş | 71,1 | 71,6 | +%0,7 | 55,0 / 59,6 | 17,1 / 16,0 | 21,7 / 19,1 | 0 / 0 |
| Salon yakın plan | 128,9 | 129,2 | +%0,2 | 101,1 / 101,5 | 9,5 / 9,5 | 11,1 / 11,1 | 0 / 0 |
| 01 · Arşiv | 131,3 | 132,5 | +%0,9 | 105,3 / 110,9 | 8,9 / 8,8 | 16,6 / 9,7 | 0 / 0 |
| 14. oda | 117,2 | 117,2 | %0,0 | 97,4 / 95,9 | 10,0 / 10,1 | 11,1 / 11,3 | 0 / 0 |
| Gidiş | 79,9 | 80,5 | +%0,7 | — | 16,5 / 15,6 | 19,1 / 16,7 | 0 / 0 |
| Dönüş | 97,7 | 97,4 | −%0,3 | — | 13,5 / 13,4 | 14,7 / 13,9 | 0 / 0 |

İkili değerlerde önceki sürüm solda, C sağda. Her sabit kamera için koşu başına 3 saniye ısınma ve 8 saniye ölçüm yapıldı. FPS toplam kare sayısının toplam süreye bölünmesiyle hesaplandı. En yavaş %1 ve P99 iki koşudaki değerlerin ortalaması. En uzun kare iki koşudaki en büyük değer. 33 ms üzeri sayıları sabit görüşte motorun kare kayıtlarından, yürüyüşte zaman damgalarından toplandı. 50 ms üzerindeki kare sayıları 0 / 0. Yürüyüşte her yönde 434 kare kaydedildi. Bu rotada en yavaş %1 kaydı yok.

| Bakış | GPU süresi ms | Çizim çağrısı / kare | Çizilen geometrik öğeler / kare (milyon) |
|---|---:|---:|---:|
| Giriş | 9,58 / 9,52 | 5711 / 5718 | 2,14 / 1,96 |
| Salon yakın plan | 7,38 / 7,35 | 879 / 875 | 0,63 / 0,57 |
| 01 · Arşiv | 7,28 / 7,23 | 232 / 231 | 0,30 / 0,28 |
| 14. oda | 8,04 / 8,06 | 1024 / 1023 | 1,19 / 1,09 |

Motor sayaçları tüm sahneyi kapsar. İki tekrar küçük farkların kalıcı olduğunu göstermeye yetmez. [Dört koşunun 24 ölçümü](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Saved/Profiling/StackFPS-Combined.csv) yerel performans klasöründedir.

## P01–P05 · Sıcak pres

[Açık](Press.png) ve [kapalı](Press-closed.png) görseller aynı kameradan alındı. Sıcak presin sabit kısmı `P01_BODY` koleksiyonunda. Kapak, kol, ibre ve ışık ayrı `P01_REF_*` koleksiyonlarında. Bunlar ölçü ve hareket kontrolü için. Stüdyo parçaları ve referanslar aktarım dışında kalır.

| Ölçü | Blender'da doğrulanan değer |
|---|---|
| Sabit gövde | 50,30 × 39,20 × 7,74 cm · 81 parça · 18.972 üçgen |
| Tabla üstü | 4,56 cm · Oyundaki 4,41 cm merkez ve 0,30 cm kalınlıkla aynı |
| Menteşe merkezi | Yerel (0, 12,8, 4,94) cm |
| Toplam yükseklik | Kapalı 15,14 cm · 30,5° açık 30,46 cm · 61° açık 39,36 cm |

Kaydedilen sahne yeniden açılarak üç konumda da denetlendi. Gövdeye ait başlıca malzemeler emaye, koyu çelik, pirinç ve bakalit. Yüzeyler bu inceleme için prosedürel üretildi.

### Gişe 2 · Oyun modeli

[Önceki ve yeni presi 12 aşamada karşılaştır](press.html) · [Gövde](PressBody.blend) · [Aktarım verisi](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/SourceArt/Press/PressBody.json) · [Oyun içi görüntü](../../.codex/worktrees/peel/production/qa/evidence/press-body/CurrentPressLever.png)

- **P02 · Yüzeyler.** [Dışa aktarıcı](scripts/press_export.py), 81 sabit parçayı beş malzemede birleştirir. Çıktı 18.972 üçgen ve 243 UV adası içerir. Unreal’daki mevcut petrol yeşili emaye, demir, pirinç, siyah ve açık renk yüzeyler, gece aydınlatması altında kullanılır. Tam hassasiyetli UV0 ve santimetre ölçeği doğrulandı.
- **P03 · Hareket.** Menteşe, kol, ibre ve çalışma ışığı mevcut zamanlamayı kullanır. Isıtma ayarı 0,85 saniye. Kabarık pul eski baskı plakasına 1,75 mm giriyordu. [Yeni plakada](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/PressBody.py) 2,2 mm derinliğinde yuva var. Kapalıyken pulun üstünde 0,45 mm, zarfın altında 0,40 mm boşluk kalır. [Geometri testi](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/PressBodyCheck.py) kapak hareketini 611 konumda, pulun 31 parçası ve zarfla birlikte denetler. Tepsiden tablaya geçişin tamamını ayrıca sınar.
- **P04 · Aktarım.** [Unreal aktarım betiği](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/BakePressBody.py) beş sabit modeli ve 68 üçgenli baskı plakasını `/Game/Night/PressBody` altına kaydeder. Sabit parçalar çarpışma üretmez. [Gece vardiyası](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/ShiftPlay.py) nesneleri açılışta bağlar. Harita dosyası ve eski gövde karşılaştırma için korunur. Tekrar çalıştırıldığında aynı kaynaklar doğrulanır. Farklı kaynakla karşılaşırsa mevcut paketi koruyup durur.
- **P05 · Görünüm.** Yuvarlatılmış köşeler, pirinç çerçeve, gösterge çizgileri ve bağlantı elemanları çalışma açısından görülür. Besleme karesinde zarfın kenarında hafif iz görülüyor. İki kayıt ayrı koşulardan geldiği için hareketli kareler aynı ana denk gelmeyebilir. Görsel karar proje sahibinde.
- **Oynanış.** [Pres senaryosu](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/PressTest.py) iki sürümde de alma, tepsi, otomatik besleme, kol, ibre, ışık, tek pul, otomatik öğütme, kamera iadesi, ısıtmada iptal ve G ile gizleme ve gösterme kontrollerini geçti. Pulun kıvrılması ve sağ üst sayaca uçuşu görüntülerde karşılaştırıldı. Salon ve 14 oda testleri de geçti. Testler sessiz çalıştırıldı.
- **Performans.** Görünür sabit gövde parçası sayısı 40’tan 5’e indi. Önceki 35 nesne gizli ve etkileşim dışında kalır. Hareketli parçalar ayrı. Yeni bir FPS ölçümü yapılmadı. Yukarıdaki FPS sonuçları istiflere aittir.

### Presi yeniden üretmek

Proje kökünden Blender 4.5 ve tam Unreal 5.8 editörü ile çalıştır. İkinci komut editörün StaticMeshEditorSubsystem bileşenini kullanır.

```powershell
$game = (Resolve-Path '.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice').Path
blender -b --factory-startup --disable-autoexec production/blender/Press.blend --python-exit-code 7 --python production/blender/scripts/press_export.py -- "$game/SourceArt/Press/PressBody.json"
UnrealEditor.exe "$game/PostOffice.uproject" "-ExecutePythonScript=$game/Content/Python/BakePressBody.py" -PostBuild -d3d12 -RenderOffscreen -unattended -NoSplash -NoP4 -NoLiveCoding -NoAnalytics -NoAutoReimport
```

[Shift.cmd](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Shift.cmd) yeni presi kullanır. Karşılaştırmada bu başlatıcının Unreal komutuna `-ShiftTest -PressTest -BodyTest` eklenir. Eski gövde için ayrıca `-LegacyPress` kullanılır. Ekran görüntüleri `Saved/Screenshots` altında `CurrentPress` ve `BeforePress` önekleriyle oluşur.

## İlk A ve B çalışmaları · 750 zarflık istifler

[Tam boy](Stacks.png) ve [üst zarf](Corners.png) görsellerinde solda A, sağda B var. İki örnekte de **Su izi** baskısı ile aynı gündelik pul kullanıldı. Baskılar sahnenin içine paketlendi. İstif gövdesi, alınacak zarf ve pul ayrı nesneler. Pul üst zarfa bağlı. İki modelde de her gövde tek malzeme ve 71.904 üçgen içeriyor. Bu ayrıntı seviyesi yakın inceleme için hazırlandı.

| Aday | Üst zarf dâhil en × derinlik × yükseklik | Görsel değerlendirme |
|---|---|---|
| A | 27,54 × 13,59 × 114,44 cm | Sıkı demetler, az eğim. Uzaktan fazla düzgün görünebiliyor. |
| B | 30,91 × 19,23 × 124,14 cm | Katlar yana açılıyor. Daha belirgin dış hat için daha çok boşluk gerekiyor. |

### Komşu istif testi

Girişte `LobbyP476` merkezli 3 × 3 bölgede 708–972 zarflık dokuz konum kullanıldı. `ShiftLobbyPlan.py` kaynaklı 25 × 14 cm aralık ve `ShiftLobby.py` kaynaklı başlangıç dönüşleriyle 36 çift kontrol edildi. Tablodaki sayılar, en az bir yüzey kesişmesi görülen çiftleri gösterir. Üst zarf sütunu komşu gövdeye veya komşu üst zarfa değen üst zarf ve pulları kapsar. Sütunlarda aynı çift bulunabilir.

| Yerleşim | Gövdeler | Üst zarflar |
|---|---:|---:|
| Tümü A | 0 | 0 |
| Yalnız 477 B | 4 | 2 |
| Dış sıra 467, 477, 487 B | 7 | 1 |
| Tümü B | 12 | 1 |

Bu test yalnızca başlangıç anındaki üçgenlerin kesişimini ölçer. Sonuçlar tüm salonu, stok azalmasını ya da oyuncunun hedef seçimini kapsamaz. A’nın tabanı ve B’nin daha serbest üst kısmı, C için ayrı ayrı değerlendirildi.

## T01–T03 ve K01 · Karşılaştırma kaynakları

Kaynak harita `ArchiveShiftTillNightEchoLobby`. [Gişe 2](../../.codex/worktrees/peel/production/qa/evidence/press/PressDesk.png) çalışma açısı P01 için, [salon](../../.codex/worktrees/peel/production/qa/evidence/paper/PaperHall.png) ve [yakın istif](../../.codex/worktrees/peel/production/qa/evidence/paper/PaperDetail.png) Z01 için referans. [Prototip kaynaklarında](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/) `ShiftStackProfile.py` dört ölçüm bakışı (Hall, Close, Archive, Fourteen) ve dört ek görsel kontrol (Gate, Aisle, Door02, Room12) tanımlar.

- **Ölçek ve eksenler** — Bir sahne birimi 1 cm, yukarı +Z. Operatör presin −Y tarafında. Pres merkezi `ShiftPressArt.py` içindeki (477, 246, 106,3) konumuna karşılık gelir. İstiflerin tabanı yerel sıfırdadır. Görselde karşılaştırma için X yönünde −21 ve +21 cm ötelenmiştir. Komşuluk testinde bu ötelemeler yoktur. Gişe 2’de yeni gövdenin ölçeği üç eksende de 1 olarak doğrulandı.
- **İstifler** — Girişte 1.204, arşivde 1.496 konum var. Toplam 2 milyon zarf. Gişe 2'deki beş tanıtım zarfı ayrı. Eski karşılaştırma setinde 16 gövde, dört köşe ve düz üst zarf bulunuyor. Örnek 477, (−132,5, −87) konumunda, 750 zarflık `SM_Tall2` gövdesi ve `SM_Corner3` köşesiyle yaklaşık 129,56 cm. Eski yükseklik geçişleri bu biçim denemesine uygulanmadı.
- **Makine ve konveyörler** — `ShiftEquipment.py` ve `ShiftBuild.py` içinde 18 hat, 54 kabin, 18 bant, 36 uç rulosu ve 18 şarj noktası. 36 robot gövdesinin yarısı park testi için. Hareketli ve sabit parçalar ayrı ele alınmalı.
- **Postane** — `NightArcade.py` içinde 18 taş ayak, 17 kemer, 5 kemerli pencere ve 3 sarkıt. `NightCounter.py` üç gişe modülünü tekrarlar. `ShiftInteriors.py` oda başına iki servis borusu üretir. Koridorlarda 14 oda girişi, iki ana geçit ve 29 tavan armatürü bulunuyor. Oda görünürlüğü, kapı numaraları ve ayrı yönetilen ışıklar kendi gruplarında tutulmalı.

## Kaynakları yeniden üretmek

Hazır Blender dosyaları doğrudan açılabilir. Betikleri çalıştırmak için projenin kendi zarf PNG dosyaları ve `peel` çalışma kopyasındaki pul atlası gerekir. Aşağıdaki komutlar proje kökünde, Blender yürütülebilir dosyası erişilebilirken çalışır. İlk iki komut bu klasördeki yedi PNG ve üç Blender dosyasını yeniden yazar. Yalnız geçici görsel almak için komutun sonuna `--draft` eklenebilir.

```powershell
blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python production/blender/scripts/build.py -- press stacks
blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python production/blender/scripts/hybrid.py
blender -b --factory-startup --disable-autoexec production/blender/Hybrid.blend --python-exit-code 7 --python production/blender/scripts/verify.py
blender -b --factory-startup --disable-autoexec production/blender/Press.blend --python-exit-code 7 --python production/blender/scripts/verify.py
blender -b --factory-startup --disable-autoexec production/blender/Stacks.blend --python-exit-code 7 --python production/blender/scripts/verify.py
blender -b --factory-startup --disable-autoexec --python-exit-code 7 --python production/blender/scripts/neighbours.py
```
