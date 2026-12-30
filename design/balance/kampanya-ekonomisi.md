# Altıncı Satır · Kampanya ekonomisi

> Bu tablo, ücretli anahtarların kullanıldığı önceki ekonomi modelini karşılaştırma için korur. Güncel alışveriş ve anahtar kuralları [oyun özetinde](../game-brief.md#kampanya-fiyatları-ve-elektrik) yer alır. Aşağıdaki süreler yeni koleksiyon sistemini ölçmez.

[Oyun özeti ve bütün geliştirme fiyatları](../game-brief.md#kampanya-fiyatları-ve-elektrik) · [Fiyat verisi](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/CampaignData.json) · [Süre modeli](../../.codex/worktrees/peel/prototypes/postoffice-concept/PostOffice/Content/Python/CampaignEconomy.py)

## Hedef ve sonuç

Hedef, ilk vardiyada öğretici dahil 3–5 saatte ana finale ulaşmaktır. Bu hedef için ölçüt, salon dahil 2–4 etkin üretim hattı kullanan bir oyuncudur. Albümü bitirmek, 7/7 toplamak, tüm postayı işlemek ve yeni tura başlamak isteğe bağlıdır. Sonuçlar çevrimdışı simülasyon tahminidir. İnsan oyuncuların tam tur süreleri henüz ölçülmedi.

| Etkin hat sınırı | Önceki fiyatlarla | Yeni fiyatlarla | Yeni fiyatlar ve normal siparişler | Yeni rotada satılan pul¹ |
|---|---:|---:|---:|---:|
| 2 | 2 sa 11 dk | 4 sa 49 dk | 4 sa 40 dk | 224.627 |
| 3 | 1 sa 41 dk | 3 sa 25 dk | 3 sa 20 dk | 231.637 |
| 4 | 1 sa 35 dk | 3 sa 06 dk | 3 sa 04 dk | 232.420 |

¹ Son anahtar alınana kadar, siparişsiz rotada. Geçiş anında bazı kasetler hâlâ yoldadır. Normal sipariş karşılaştırmasında 2, 3 ve 4 hat sırasıyla 18, 11 ve 9 fiş tamamladı. Hattın tasnif yapabildiği andan itibaren gişede her normal fişin hemen kabul edildiği iyimser varsayım kullanıldı. Acil siparişler, manuel stok biriktirme ve oyuncunun teklif reddetmesi bu karşılaştırmanın dışında kaldı.

## Fiyat kararının gerekçesi

Ekonomi tasarımcısı başlangıçta 125.810, sistem tasarımcısı 177.150 toplam anahtar bedeli önerdi. İlk hesaplar tek satış robotunun taşıdığı miktara farklı varsayımlar getirdi. Oyunun rota koduyla yapılan ilk karşılaştırmada üç hatta hızlı yatırım yapan oyuncu bu tutarlarla sırasıyla yaklaşık 129 ve 150 dakikada finale ulaşabildi. O karşılaştırma ilk satış robotunun tamamını elle kazanma varsayımını kullandı. Yukarıdaki karşılaştırma ise her iki sürümde ilk kaseti elden satarak aynı stratejiyi izler.

Test uzmanı kayıt uyumu için stokun sabit kalmasını ve her anahtara normal gelirle erişimin sınanmasını önerdi. Koordinatör değerlendirmesiyle toplam 268.762 para seçildi. Ek maliyet çoğunlukla son odalara taşındı. 02 anahtarı ve ilk çantanın fiyatı korundu. 08 ile 09 arasındaki gelir ihtiyacının bir kısmı, yükseltmelerin daha hızlı gelir sağladığı son odalara kaydırıldı.

## Kapı takvimi

Sütunlar vardiya başlangıcından itibaren anahtarın alınabildiği yaklaşık dakikayı gösterir. 01 ücretsizdir. Oyuncu istediği sırayla yatırım yapabilir. Bu değerler zorunlu bekleme süreleri oluşturmaz.

| Oda | Önce | Yeni | Birikimli bedel | 2 hat · dk | 3 hat · dk | 4 hat · dk |
|---|---:|---:|---:|---:|---:|---:|
| 02 | 12 | 12 | 12 | 6 | 6 | 6 |
| 03 | 50 | 180 | 192 | 23 | 23 | 23 |
| 04 | 135 | 720 | 912 | 28 | 29 | 29 |
| 05 | 320 | 1.800 | 2.712 | 38 | 39 | 42 |
| 06 | 700 | 3.250 | 5.962 | 48 | 45 | 49 |
| 07 | 1.300 | 6.000 | 11.962 | 69 | 61 | 68 |
| 08 | 2.000 | 8.300 | 20.262 | 81 | 69 | 75 |
| 09 | 3.000 | 10.000 | 30.262 | 127 | 90 | 91 |
| 10 | 4.400 | 18.500 | 48.762 | 146 | 106 | 101 |
| 11 | 6.100 | 33.000 | 81.762 | 180 | 127 | 120 |
| 12 | 7.800 | 46.500 | 128.262 | 202 | 141 | 132 |
| 13 | 10.500 | 61.500 | 189.762 | 238 | 163 | 146 |
| 14 | 14.000 | 79.000 | 268.762 | 271 | 187 | 168 |

## İlk vardiyada para akışı

1. Gişe 1 ilk satışta 1 para verir. İlk çanta artışı 1, elde ikinci zarf 2, çantada üçüncü pul 3, çift çekiş 3, ilk sökme iyileştirmesi 3 paradır. Bu beş adım ve ilk anahtar toplam 24 para tutar.
2. Ayırıcı 15, öğütücü 7, kontrol 5, bant 6, toplama robotu 13, şarj 6 ve kaset 8 para tutar. Salon hattı 60 paradır. Bu örnekte toplu satış kesirleriyle birlikte 81 elle işlenmiş zarf, ilk yatırımlar ve 02 için gereken 84 parayı karşılar.
3. İlk 64’lük dolu kaseti elle götür. Kontrolsüz bile olsa baz fiyat 64 paradır. Satış robotu 38 paradır. Toplam kurulum 112’den 98’e iner. Salon hattı yaklaşık 19. dakikada, otomatik satış yaklaşık 21. dakikada hazırdır.
4. Oda panoları yalnız kendi odalarını besler. Başlangıç kapasitesi 12, sonraki sınırlar 20, 32 ve 64’tür. Bir üst kapasitenin ek fiyatı 720, 1.950 ve 4.050 paradır. İki tam hat için 64 gerekir. Önce panoyu yükseltmek sigorta atmasını önler.
5. Bütün geliştirmeleri ve bir panoyu tamamlamak 34.950, salon dahil 15 panonun hepsini tamamlamak diğer geliştirmelerle birlikte 129.030 para tutar. Anahtarlarla en yüksek toplam 397.792 paradır. Her anahtar bir önceki odanın stokundan 31 özel zarf düşüldüğünde kalan sıradan gelirle karşılanabilir. Ödeme garantisi yalnız eldeki para ve açık oda stoku üzerinden kontrol edilir.

## Neden iki milyon zarf korunuyor?

Ortalama bir normal final için mevcut stokun yaklaşık %11–12’si yeter. Bir milyon salon zarfı tek başına bütün masrafları karşılayabilir. Bu yüzden salonda kalıp para biriktirmek mümkündür. Arşivde üretimin getirisi ek hat kapasitesi ve il koleksiyonudur. İstifleri azaltmak kayıtla eşleşen fiziksel düzeni ve daha önce kabul edilen oda doluluğunu etkiler. Hızlanmayı kontrol etmek için geç anahtarların bedeli artırıldı. Birim fiyat, kombo, sipariş çarpanı, zarf stoku ve araç hızları korundu.

## Sınırlar ve takip edilecek noktalar

- **Tek hatta kalmak** ve yükseltmeleri geç almak yavaş denemede yaklaşık 6 sa 59 dk sürdü. İkinci hat açmak en etkili süre kazancıdır. İki hatla yükseltmeleri birer oda erken yapan deneme 4 sa 11 dk sürdü.
- **Erken yatırım** yapan hızlı üç hat denemesi 2 sa 51 dk sürdü. Zorunlu süre kapısı yoktur. Çok sayıda makine her zaman daha fazla gelir getirmez. Tüm erişilebilir hatları açma denemesi 4 sa 34 dk sürdü. Tek satış robotu uzak odalara da boş kaset götürür.
- **08–09 geçişi** iki hatta yaklaşık 45 dakika sürebilir. Bu aralıkta yeni pano, iki robot ve 8 zarf/sn kademesi devreye girer. Oyuncunun tükenen hattı ne zaman taşıdığı ve siparişleri kullanıp kullanmadığı ilk insan testinde izlenmelidir. Bunlar kesintisiz bekleme süreleri değildir. İki hat rotasında otomasyon sırasında iki ödeme arasındaki en uzun süre yaklaşık 101 saniyedir.
- **Bitirme süresi garanti edilmez.** Tek tek oda hedefleri, oyuncunun yürüme ve okuma hızı, acil sipariş kullanımı ve gerçek zamanlı tam tur için gözlem verisi yoktur.

## Tekrar ölçmek için

Unreal’ın Python yorumlayıcısıyla `PostOffice/Content/Python` dizininde çalıştırılır. Bu betik oyuncu kaydını açmaz. Ana senaryoda başlangıç tohumu 5702 ve adım 0,5 saniyedir. İkinci bir tohum ve 0,08 saniye ile kontrol edildiğinde 2/3/4 hat için yaklaşık 290/203/186 dakika elde edildi.

```text
python -B CampaignEconomy.py normal three four
python -B CampaignEconomy.py normal three four --orders
python -B CampaignEconomy.py normal three four --step .08 --seed 8023
python -B CampaignEconomy.py solo fast industry many
python -B -m unittest CampaignCheck
```

Model gerçek stok ve yerleşimden başlar. Üretim, rota, şarj, kasa, kombo ve fiziksel teslimat için CampaignFactory, CampaignRobots, FloorPlan, StampStock, CounterTrade ve SalesCourier kodunu çağırır. ShiftPress işlem sürelerinin üstüne zarf başına 3,3 saniye, satılan parti başına 1,43 saniyelik kasa ile ilk beş zarf için 6, sonraki partiler için 10 saniye yürüyüş ve giriş payı ekler. Başlangıç yönelim payı 50 saniyedir. İlk beş masa zarfı tek tek, sonra ikişerli işlenir. İlk kasetin taşınması 30 saniye sürer.

Standart rotalar her yeni hat için 60 saniye, 03–13 arasında oda başına 90 saniye ayırır. Bu sırada açık hatlar çalışmaya devam eder. Yeni üretim kademeleri için 04, 06, 08 ve 10 açıldıktan sonra para biriktirilir. Hatlar salon ve en küçük numaralı odalardan kurulur. Bitmiş hatlar kapı geçişlerinde değiştirilir. 14’ten sonra kanıtlar, peron ve final için 18 dakika varsayılır. Hızlı ve yavaş uç denemelerinde elle yapılan işlemlerin değişken kısmı ile gezi ve final sürelerine sırasıyla 0,83 ve 1,17 katsayısı uygulanır. Simülasyon kesintisiz ve doğru pano yatırımı olan rotayı izler. Yanlış yerleşim, elektrik arızası, duraklama ve tekrar denemeler ayrıca modellenmez.
