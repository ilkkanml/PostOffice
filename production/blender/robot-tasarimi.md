# Posta robotları

[Blender sahnesi](workshop/posta-robotlari.blend) · [Stüdyo görünümü](workshop/posta-robotlari.png) · [Üretim betiği](scripts/postal_robots.py)

## Blender için tasarım promptu

Eski postanenin atölyesinde aynı ustanın bakımını yaptığı iki küçük taşıma robotu modelle. Oyuncu bunları ayakta, yukarıdan görecek. İlk taslağı 166 cm göz yüksekliğinden, bir ve iki metre mesafeden kontrol et. Loş salonda önden bakıldığında görevlerini göğüs işaretlerinden, arkadan bakıldığında taşıdıkları yükten ayırt edebilelim.

Ortak şasiyi zemine oturan dört adet 17 cm çapında dişli kauçuk tekerle kur. Bacak veya ayak ekleme. Her iki kol omuzdan hareket etsin. Körüklü boynun üzerine yerleştirdiğin başın ön yüzünde pirinç çerçeveli iki koyu cam mercek olsun. Başın arkasında tam dolu tepsiye yer bırak. Önden bakarken iki göz ve her iki tutucu da seçilsin.

- **Zarf robotu** petrol yeşili emaye, zarf kabartması, ince turkuaz mercek halkaları, kâğıdı ezmeyecek yassı çeneler ve arkada kenarlı bir tepsi taşısın. En üstteki zarfın pulu görünsün.
- **Satış robotu** oksit kırmızısı emaye, kaset işareti, kehribar mercek halkaları ve kısa yan tutucular taşısın. Mevcut 20 × 14 × 6 cm pul kasetleri arka rafa otursun. Taşıma bantlarını kasete sabitleme.

Sac kıvrımlarını, vida yuvalarını, omuz millerini ve lastik sırtını gerçek kalınlıkta işle. Aşınmayı tutuculara ve dışarı taşan kenarlara yoğunlaştır. Camın yansıması, pirinç halkaların parlaması ve kauçuğun matlığı aynı ışıkta ayırt edilsin.

## Hareket ve aktarım

[Hareketli kol sahnesi](workshop/Handling.blend) ve [şarj provası](workshop/Charging.blend) ana modelden ayrı düzenlenebilir. Oyundaki yük aktarımında iki teleskopik kolun lastik başlıkları paketin veya kasetin üstüne oturur. Omuz, dirsek, bilek ve yük aynı hareket eğrisini kullanır. Zarf teslimi mevcut 0,85 saniyelik bekleme aralığına, kaset teslimi 0,65 saniyelik alışveriş aralığına bağlanır. Küçük partiler görsel olarak birleştirilebilir.

[Güncel hat görüntülerinde](otomasyon.html) robotlar gerçek kampanya rotalarını izler. Alttaki sabit pozlar ilk tasarım karşılaştırmasıdır.

Blender sahnesinde bir birim bir santimetre. Ön yön +X, yukarı +Z. Gövde, baş, iki kol ve dört tekerin dönüş merkezlerini koru. Oyun, tekerleri alınan mesafe ve dönüşe göre döndürür. Aktarım anında baş ve kollar kısa bir hareket yapar. Yükü kampanya verisi belirler.

`scripts/postal_robots.py` sahneyi, stüdyo görüntüsünü ve `SourceArt/PostalRobots/Robots.json` verisini üretir. Unreal içindeki `BakePostalRobots.py` geometriyi ve ortak malzemeyi oluşturur. Oyundaki hareketler `PostalRobots.py` içindedir.

## Unreal görünümleri

Karşılaştırma için ayrı bir test kaydında pozlar ve yükler ayarlandı. Bu görüntülerdeki dizilişler robotların normal rotasını göstermez.

[Salonda önden](../../.codex/worktrees/peel/production/qa/evidence/postal-robots/LobbyPair.png) · [Kaset rafı ve zarf tepsisi](../../.codex/worktrees/peel/production/qa/evidence/postal-robots/Rear.png) · [Oda 07, dört robot](../../.codex/worktrees/peel/production/qa/evidence/postal-robots/Four.png) · [Oda 07, tek robot](../../.codex/worktrees/peel/production/qa/evidence/postal-robots/Single.png)
