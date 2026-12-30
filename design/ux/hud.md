# Sessiz Vardiya · C

Windows kampanyasında amaç, oyuncunun gözünü iş yaptığı nesne üzerinde tutmak. Kamera dönüşünde sabit öğeler ekran koordinatlarında kalır. Hedef ve öğretici yön işareti dünyadaki nesneye bağlıdır.

| Durum | Görünen bilgi | Kaynak ve öncelik |
|---|---|---|
| Serbest dolaşım | Merkez nokta, sağ üstte pul simgesi ve çanta doluluğu | Çantadaki adet ve kapasite. Duraklatma menüsünden gizlenir. Tab ile geri gelir. |
| Uygun hedef | Nişangâhın altında tek eylem | Hedef değişirse istem değişebilir. Öğretici adımı aynı istemin önüne geçer. |
| Oda girişi | Sol üstte oda numarası ve kalan zarf sayısı | Oda değişiminden itibaren 2,5 saniye. Öğretici öncelikli. |
| Zarf ve pres | Nişangâh gizlenir. Eylem alt ortada, öğreticide adım sol üsttedir. | Pres ilerlemesi ve pul hareketi korunur. Uçuşun hedefi sağ üstteki pul simgesidir. |
| Satış | Bakiye sağ üstte. Fiyat, risk, onay ve iptal aşağıda birlikte görünür. | Geçerli teklif öncelikli. E veya sol tuş bırakılıp tekrar basılır. Sağ tık satıştan önce iptal eder. |
| Ödeme sonrası | 7/8 adımında Gişe 1’in açık çekmecesinden defteri al. 8/8 adımında defterin altında sıradaki eylem görünür. | Altın çizgi önerilen satır veya düğmeyi gösterir. Seçim ve fare konumu oyuncuda kalır. İlk satın alma gerçekleşince sonuç kısa süre görünür. |
| Menü ve duraklatma | Defter ve ilgili sayfa, varsa işlem sonucu | Oyun göstergeleri kapanır. Yalnız Duraklat işletmeyi durdurur. |
| Kesinti, kanıt, bildirim | Olayla ilgili açıklama | Aktif olay ve işlem durumuna bağlıdır. Renk tek başına anlam taşımaz. |

## Görsel sınırlar

Serbest dolaşımda iki sürekli grup, hedefte bir ek istem. Dolu arka plan yok. 1440 × 810 referansında sayaç sağdan 44, üstten 62 birim içeride. İstem merkezden 65 birim aşağıda. Ölçek pencerenin kısa kalan eksenine göre hesaplanır. Açık yazı, koyu kontur ve gölge birlikte kullanılır. Yeni ses veya giriş eylemi eklenmez.

[QuietHUD.py](../../prototypes/postoffice-concept/PostOffice/Content/Python/QuietHUD.py) yalnızca görüntüler. UMG katmanı fare girdisini yakalamaz. [Etkileşim kılavuzu](interaction-patterns.md) geçişleri ve iptal davranışını açıklar.

## Doğrulama

- 1280 × 720 ve 1440 × 810 çözünürlükte yatay ve dikey kamera hareketinde her noktada 40 açı ölçüldü. Nişangâh, simge ve sayacın bağlantı noktaları 1 piksel sınırının içinde kaldı. 1440 × 810 ölçümünde 30 salon ve 30 oda karesinde çizilen öğeler de kontrol edildi.
- [İstif](../../production/qa/evidence/quiet-hud/QuietBStack.png), [hızlı dönüş](../../production/qa/evidence/quiet-hud/QuietBTurning.png), [14. odaya giriş](../../production/qa/evidence/quiet-hud/QuietBEntry.png), [pres](../../production/qa/evidence/quiet-hud/QuietBHeat.png), [pul sökme](../../production/qa/evidence/quiet-hud/QuietBPeel.png) ve [satış](../../production/qa/evidence/quiet-hud/QuietBSale.png) kareleri incelendi.
- Ayrı test sürecinde `-ShiftTest -RenderOffscreen -QuietCheck -QuietId=Deneme` kamera, arayüz gizleme, Tab, satış iptali ve ödeme denetimlerini çalıştırır. Görüntü dizisi için ayrıca `-RotateOnly -PixelSeries` kullanılır. Normal kayıt kullanılmaz.
- Fiziksel fare hareketi yerine oyun kamerası otomatik çevrildi. Genel erişilebilirlik standardı belirlenmedi. Klavye ve fare dışındaki girişler ve tüm en boy oranları değerlendirilmedi.

