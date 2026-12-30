# PostOffice için gerçekçi nesne tasarımı

[Pul kaseti · Blender kaynağı](workshop/pul-kaseti.blend) · [Stüdyo görünümü](workshop/pul-kaseti.png) · [Makinede](../../.codex/worktrees/peel/production/qa/evidence/cassette/Machine.png) · [Elde](../../.codex/worktrees/peel/production/qa/evidence/cassette/Carry.png)

İlk paragrafta nesnenin nasıl üretildiğini, kim tarafından nerede kullanıldığını ve hangi mesafeden görüleceğini tarif et. “Çok gerçekçi, sinematik, 8K” gibi sıfatlar bu kararları vermez. Modelde en çok emeği oyuncuya en yakın yüzeye, hareket eden parçalara ve elin değdiği yerlere ayır.

## Blender için tekrar kullanılabilir prompt

Köşeli parantezleri doldur. Uygulanmayan satırları çıkar. Bilinmeyen ölçüleri ilk denemede varsayım olarak işaretle.

```text
[Nesne] için [dönem, mekân ve kullanım geçmişi] ile uyumlu, düzenlenebilir
bir Blender modeli üret. Oyuncu nesneyi [eylem] için kullanıyor. [A] ve [B]
durumlarında [aynı kalacak ayırt edici parçalar] korunsun. Yalnızca [izin
verilen hareket veya durum farkı] değişsin.

Dış ölçüler [genişlik × derinlik × yükseklik, birim]. Ön yüz [yön], yukarı
[eksen], pivot [konum]. [Temas yüzeyi] üzerinde [oturuş] biçiminde dursun.
[Hareketli parçalar] için [eksen, hareket aralığı, pay] bırak.

Önce ana hacimleri kur. [Kamera mesafesi, bakış açısı ve görüş alanı] ile
[gereken oyun görünümlerini] karşılaştır. [Ayırt edici dış hat] küçükken
de tanınsın. [Ekranda açık kalacak alanlar] kapanmasın.

Gövdeyi [malzeme ve imalat yöntemi] ile üretilebilecek biçimde kur.
[İki parça] arasındaki bağlantıyı [birleşim yöntemi] ile göster.
Kalınlığı, kenar yarıçapını ve montaj boşluğunu parça ölçeğine göre ayarla.
Dış hattı veya temas gölgesini değiştiren ayrıntıları geometriyle oluştur.

[Yüzeyler] ışığı [matlık, yansıma ve doku ölçeği] bakımından farklı karşılasın.
[Temas bölgesi] üzerinde [kullanım nedeni] ile oluşan [iz] bulunsun.
[Korunaklı bölge] daha az yıpransın. [Yazı] doğru yönde ve eksiksiz okunsun.
[Hikâyeye veya işlevine uymayan ayrıntıları] ekleme.

UV dikişlerini az görülen kenarlara taşı. Desenlerin gerçek boyutunu,
gerilmeyi ve yazı yönünü denetle. Doku nesneyle hareket etsin. Renk,
pürüzlülük, metalik ve normal verilerinin Unreal karşılığını belirle.
[Aktarım yöntemi ve bütçe] ile teslim et.

Düzenlenebilir .blend kaynağını, oyun varlığını ve [kamera A/B] görüntülerini
hazırla. Unreal'da gerçek oyun ışığında ve hedef çözünürlükte [ölçülebilir
kabul koşullarını] kontrol et. Görmediğin sonucu açıkça belirt.
```

## İsteğe bağlı fotoğraf taslağı

İmalat ve yüzey ayrıntılarını karşılaştırmak için kullanılabilir. Taslak görseli oyundaki modelin kanıtı olarak sunma.

```text
[Mekân ve dönem] içinde kullanılan [nesne] için belgesel ürün fotoğrafı.
Blender önizlemesindeki oranları ve parça yerlerini koru. [Bakış yönü] açısından
[birleşim], [malzeme] ve [kullanım izi] açıkça görülsün. Ölçek için [tanıdık
nesne] yanında dursun. [Gerçek ışık kaynağı] yüzeye yandan vursun. Doğal
pozlama, nesnenin tamamında netlik. Ek logo, uydurma yazı ve dekoratif donanım ekleme.
```

## Uygulanan örnek · Pul kaseti

```text
Postanenin pul tasnif hattında kullanılan, tek elle taşınabilen kapalı bir
pul kaseti modelle. Makinede, elde ve satış robotunda aynı statik model,
malzeme ve fiziksel ölçüler kullanılsın. Mevcut doluluk işaretleri robotun
taşıma düzeneğine ait olsun.

Blender'da santimetreyle çalış. Y boyunca 20 cm genişlik, X boyunca 14 cm
derinlik, Z boyunca 6 cm yükseklik. Pivot gövdenin merkezinde, yukarı +Z,
mandallı ön yüz −X. Taban makinenin çıkış yüzeyine ve robot tablasına otursun.
Kapağa yukarıdan bakıldığında ve elde taşınırken etiket, tasnif bandı
ve ön mandal seçilsin. Nişangâhı ve etkileşim yazısını açık bırak.

Petrol yeşili emaye kaplı preslenmiş sac gövdeye geniş, yumuşak köşe
dönüşleri ver. Kapağın kıvrılmış dudağı gövdeyi sarsın. Aralarında ince ve
sürekli bir birleşim gölgesi bırak. Ortadaki tek pirinç mandalın teli kapak
diline otursun. Arkadaki iki kısa menteşenin milleri aynı eksende olsun.

Kapakta ince metal çerçevede krem bir kart, çizgisel bir zarf simgesi ve
yalnızca “PUL” yazısı olsun. Bordo tasnif şeridi kapakta bitsin. Şerit
gövdeye uzanırsa kaset, oyuncu mühürlemeden mühürlenmiş görünebilir.
Hikâyeye ait mühür numarası ekleme.

Emaye hafif saten, pirinç daha parlak, kart mat ve lifli görünsün.
Mandal çevresinde dar sürtünme izleri, sık tutulan köşelerde ve tabanın
sürtündüğü yerlerde kesintili aşınma olsun. Pası ve çizikleri tüm kenarlara
eşit yayma. Kartın yazısını aynalama.

Kaynak parçaları düzenlenebilir bırak. Oyuna merkez pivotlu tek model ve
bir malzeme olarak aktar. Tezgâhın soğuk ışığı ile sıcak gişe ışığında
ölçüyü, kart yönünü ve mandalı karşılaştır. Beyaz vurgu yalnızca alınabilir
kasetin dış silüetini izlesin. Oyun kontrollerini ve kayıt biçimini koru.
```

## Yakın çekim incelemesi

| Kontrol | Kabul ölçütü |
|---|---|
| Ölçek ve temas | Ölçü sahneyle uyuşur. Taban havada kalmaz, yüzeye gömülmez. |
| İmalat | Bağlantılar karşı parçaya ulaşır. Birleşimlerde ışık sızıntısı ve yüzey titreşimi görülmez. |
| Yüzey | Yazı doğru yöndedir. Silinen boya temasla açıklanabilir. Taşıma sırasında izler kaymaz. |
| Kullanım | İki durumda da nesne tanınır. Boyutu değişmez. Etkileşim bölgesi açık kalır. |
| Aktarım | Aynı nesneye ait bütün görünümler aynı oyun varlığını ve ölçeği kullanır. Gerçek ışıkta yüzey farkları korunur. |

## Kaseti yeniden üretme

Blender 4.5 LTS ile [kaynak betiği](scripts/cassette.py) boş bir arka plan oturumunda çalıştır.
`--output` uzantısız hedefi, `--data` Blender'dan Unreal'a gidecek geometriyi belirler.
`--preview` kısa önizleme üretir. Son sürüm için bu bayrağı kaldır. Yeni denemede ayrı bir hedef seç.

```text
blender --background --factory-startup --python-exit-code 1 --python production/blender/scripts/cassette.py -- --output production/blender/workshop/pul-kaseti --data .codex-tmp/tmp/Cassette.json
```

Oyun projesindeki `SourceArt/Cassette/Cassette.json` girdisini doğruladıktan sonra
`Content/Python/BakeCassette.py` betiğini tam Unreal editöründe `-PostBuild` ve
`-ExecutePythonScript` ile çalıştır. UV0 içinde her yüzeyin ayrı alanı bulunur.
Tamsayı yatay koordinat malzemeyi, kesirli koordinatlar yerel yüzey konumunu taşır.
Yeni geometri eski paketle çakışırsa ayrı bir sürüm adı kullan. Bağlantılar
`Content/Python/PostalCassette.py` içinde tek noktadan yönetilir.
