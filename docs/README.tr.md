![AC Freedom veya AUX Home uygulamasıyla kullanılan Broadlink klimaların Home Assistant'ta yerel kontrolü](images/banner-tr.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Nederlands](README.nl.md) · [Italiano](README.it.md) · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · **Türkçe** · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore klimayla doğrudan, kendi ağınız üzerinden konuşur: cihazın fabrika çıkışlı
Broadlink Wi-Fi modülü doğrudan Home Assistant'a yanıt verir. Üretici bulutu yok, hesap
yok, MQTT broker yok, köprü yok; yazılım yüklenecek ya da lehimlenecek hiçbir şey yok.

- **İnternet olmadan çalışır.** Üreticinin bulutu çöktüğünde, yavaşladığında ya da
  tamamen kapandığında veya internet kesildiğinde cihaz yine Home Assistant'ın dediğini
  yapar.
- **Hızlıdır.** Komut, yurt dışındaki bir sunucuya gidip gelmeden doğrudan cihaza gider;
  durum bilgisi de cihazın kendisinden gelir.
- **Hiçbir şey evden çıkmaz.** Sıcaklıklarınız, programınız ve evde olduğunuz saatler
  kimseye gönderilmez.
- **Fabrika donanımı olduğu gibi kalır.** Satın alınacak kart yok, değiştirilecek
  yazılım yok; üreticinin uygulaması yanında çalışmaya devam edebilir.
- **12 dilde.** Home Assistant'taki arayüz bu dillere çevrildi, bu README de öyle.

AUX cihazlarını ve AUX donanımı üzerine kurulu pek çok markayı kapsar.

<details>
<summary>Ekran görüntüsü: yatak odasını ısıtan bir cihaz</summary>

![Bir yatak odasını ısıtan cihaz: bir kış öğleden sonrasının gerçek ölçümleri; kompresör devreye giriyor, tam güçte çalışıyor ve dengeye oturuyor.](images/dashboard-tr.png)

</details>

- [Cihazım çalışır mı?](#cihazım-çalışır-mı)
- [Ayarların ötesinde neler okunur](#ayarların-ötesinde-neler-okunur)
- [Kurulum](#kurulum)
- [Cihaz ekleme](#cihaz-ekleme)
- [Cihaz eklenemiyorsa](#cihaz-eklenemiyorsa)
- [Seçenekler](#seçenekler)
- [Varlıklar](#varlıklar)
- [Örnekler](#örnekler)
- [Gizlilik ve ağ](#gizlilik-ve-ağ)
- [Kaldırma](#kaldırma)
- [Bilinen sınırlamalar](#bilinen-sınırlamalar)
- [Nasıl çalışır](#nasıl-çalışır)
- [Cihaz bildirme, katkıda bulunma](#cihaz-bildirme-katkıda-bulunma)

## Cihazım çalışır mı?

**Cihaz AC Freedom uygulamasıyla kontrol ediliyorsa büyük olasılıkla çalışır.** Ön
paneldeki isim pek önemli değildir: pek çok marka, aynı elektroniğe ve aynı Wi-Fi
modülüne sahip, AUX tarafından üretilmiş cihazlar satar. Entegrasyon günlük kullanımda ne
uygulamaya ne de onun hesabına ihtiyaç duyar. Entegrasyonun üzerinde geliştirildiği
cihazlar AC Freedom'a ekli kalır ve ikisinde de çalışır.

**AUX Home uygulamasında kurulan cihazlar**, yani markanın kendi bulutu olan diğer
uygulaması da desteklenir; AUX Home'da oturum açma ve Bluetooth ile kurulum gerçek
cihazlarda zaten çalıştı ve bir kullanıcı, 62018 donanım yazılımlı iki cihazı Bluetooth
üzerinden kontrol ediyor. Böyle bir cihazınız varsa, çalışsa da çalışmasa da lütfen bir
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) açarak bildirin: bunu
doğrulanmış hâle getiren, bir kullanıcının bildirimidir.

**Yerel ağ üzerinden çalıştığı bildirilenler:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**AC Freedom veya AUX Home ile satılanlar** (üreticilerin kılavuzlarına ya da
kullanıcıların bildirimlerine göre): ANDE, Argo, TECO, York.

**Aynı elektronik üzerine kurulanlar** — böyle bir cihaz, fabrika Wi-Fi modülüyle ve iki
uygulamadan biriyle geliyorsa uygundur: Abion, AC Electric, Almacom, Arielli, Baxi,
Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux,
Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu,
Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima,
Neoline, One Air, Osaka, Pioneer (2016 öncesi), Quadro, Roda, Rovex, Royal Clima, RVX,
Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard,
Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Cihazda hangi Wi-Fi modülü var

Hepsi Broadlink tarafından üretilir ve entegrasyon onları kendi başına ayırt eder. Ne
marka ne de model, cihazda hangi modülün olduğunu söyler — aynı model farklı modüllerle
satılmıştır. Bunu uygulamada görünen yazılım numarası söyler:

| Modül | Uygulamadaki yazılım | Yönlendiricideki ad |
|---|---|---|
| eski, klasik Broadlink protokolü (`0x4E2A` türü; diğer türler [deneysel olarak](#deneysel-destek)) | 10xxx | — |
| yeni, AUX yazılımı, AC Freedom'da kurulmuş | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| yeni, AUX Home'da kurulmuş | örneğin 71xxx | `AUX_SMT-xx-xx-xx` |

Yeni modüllere yaklaşık 2020'den beri üretilen ANDE, Argo, AUX, Centek, Rcool, Rinnai,
Tornado ve York cihazlarında rastlanmıştır.

### Deneysel destek

Eski bir modül kendi Broadlink türünü bildirir ve AC Freedom, `0x4E2A` türünden daha
fazla klima tanır: multi-split ve VRF sistemleri, 0,5° adımlı cihazlar, otomatik modu
olmayan ya da daha fazla fan hızına sahip cihazlar (`0x62C0`, `0xAF7F`, `0xAF82`,
`0x621F`, `0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4` türleri). AirCore bunları
**deneysel olarak** kabul eder: her cihaz gibi bulunur, eklenir ve aynı şekilde çözülür,
ancak henüz hiçbiri gerçek bir cihazda doğrulanmamıştır. Böyle bir cihazın sayfasında
“Air conditioner (type 0x…, experimental)” yazar. Çalışsa da çalışmasa da lütfen marka
ve modelle bir [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) açarak
bildirin: bir türü desteklenen hâle getiren, bir kullanıcının bildirimidir.

**Isı pompaları, nem alma cihazları ve portatif cihazlar** henüz çözülmüyor. Yine de böyle
bir cihazı adresiyle eklemek işe yarar: form türünün henüz desteklenmediğini söyler ve
Home Assistant günlüğüne, cihazın verdiği yanıtla birlikte `AirCore: device type` ile
başlayan bir uyarı düşer. O satır ve modelle bir
[“Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
issue'su açın; destek sizinle birlikte geliştirilir.

**Intelligent AC uygulamasının klimaları** (TCL, Hyundai ve diğerleri) aynı tür modül
üzerinden başka bir dil konuşur ve onlar da henüz çözülmüyor; böyle bir cihazı adresiyle
eklemek durumunu aynı şekilde günlüğe yazar. Uygulamada bağlanmış bir modül kilitli
olabilir ve durumunu vermeyebilir; bu durumda günlük satırı bunu söyler, issue yine de
işe yarar.

### Neler uygun değil

- Su ısıtan **ısı pompaları**: AC Freedom onları da kontrol eder, ancak farklı türde
  cihazlardır ve henüz çözülmüyor; nasıl yardım edebileceğiniz
  [Deneysel destek](#deneysel-destek) bölümünde.
- **Kentatsu KSGMA26HFAN1 ve Royal Clima RCI-PF40HN**: farklı bir protokol konuşurlar.

Markanız listede yok mu, ya da listedeki bir marka çalışmadı mı? Lütfen marka, model ve
yazılım numarasıyla
[bir issue açın](https://github.com/maxmirazh33/aircore/issues/new/choose): liste bu tür
bildirimlerle güncel tutulur.

## Ayarların ötesinde neler okunur

Mod, sıcaklık ve fanın yanı sıra entegrasyon soğutma devresinin durumunu da bildirir:

- **kompresörün gerçekten çalışıp çalışmadığı** — “cihaz açık mı” değil;
- yüzde olarak **kompresör gücü**;
- **iç ünite eşanjörünün, dış ünite eşanjörünün ve kompresörün sıcaklığı**;
- dış ünitenin termometresinden **dış sıcaklık**;
- **buz çözme** — dış ünite buzunu eritirken ısıtmadaki duraklama;
- **arıza kodu** — bir sorun olduğunda cihazın bildirdiği kod; her şey yolundayken 0.

Böylece kompresörün gerçek devreye girişleri görünür olur. Cihazı yıpratan ve elektrik
tüketimini artıran bu devreye girişlerdir; yalnızca hava sıcaklığına bakarak bunlar
hakkında ancak tahmin yürütebilirsiniz.

Mod, ayar sıcaklığı, fan hızı ve iki salınım da climate varlığına ek olarak sensör
şeklinde sunulur, çünkü Home Assistant climate niteliklerinden yalnızca sıcaklık için
geçmiş grafiği çizer.

<!-- ha-marketplace:exclude-start -->
## Kurulum

**Home Assistant 2026.11 ve sonrası:** Ayarlar → Marketplace'i açın, **AirCore**'u bulun
ve yükleyin.

**Daha eski sürümler:** HACS'ta **AirCore**'u bulun, entegrasyonu yükleyin ve Home
Assistant'ı yeniden başlatın.

Düğme, ikisinden doğru olanı açar:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Elle:** `custom_components/aircore` klasörünü yapılandırmanızdaki `custom_components`
klasörüne kopyalayın ve Home Assistant'ı yeniden başlatın.
<!-- ha-marketplace:exclude-end -->

## Cihaz ekleme

Ayarlar → Cihazlar ve hizmetler → Entegrasyon ekle → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Formlar ve varlık adları Home Assistant'ın dilini izler ve 12 dilde mevcuttur:
İngilizce, Rusça, İspanyolca, Almanca, Fransızca, Felemenkçe, İtalyanca, Lehçe,
Portekizce (Brezilya), Türkçe, Çekçe ve Çince (Basitleştirilmiş).

### Ağınızdaki bir cihaz

Cihazlar ağda otomatik olarak bulunur: listeden kendinizinkini seçin ve ona bir ad
verin. Bir cihaz yanıt vermezse (farklı alt ağ, yayın paketlerini süzen yönlendirici)
adresini elle girin: tek bir adrese yöneltilen sorgu geçer ve MAC cihazın kendisinden
okunur.

<details>
<summary>Ekran görüntüsü: cihaz ekleme</summary>

![Ekleme formu ağda bulunan cihazları listeler; listede olmayan bir cihaz adresiyle eklenir.](images/add-tr.png)

</details>

Bir cihaz eklendikten sonra diğerleri için iletişim kutusuna gerek kalmaz. Entegrasyon
her başladığında ağı tarar ve bulduğu cihazları Cihazlar ve hizmetler sayfasında
**Keşfedilen** altına koyar; orada her birine yalnızca bir ad vermek yeterlidir. Wi-Fi
ağına yeni katılan bir cihaz da orada görünür; yönlendiricinin başka bir adrese taşıdığı
cihaz da öyle — MAC'inden tanınır ve yeni adres kaydedilir.

### Yeni bir modülün erişim kodu

Yeni bir modül bağlantısını bir erişim koduyla şifreler ve bu kodu yalnızca bir kez
verir: 52xxx yazılımı her elektrik verilişinden sonra, daha sonraki yazılımlar yalnızca
modül kurulurken. Entegrasyon kodu cihaz eklenirken alır ve saklar. AC Freedom'da kurulmuş
bir cihaz genellikle hemen eklenir: bir kullanıcının bildirimine göre uygulama cihaza
bulut üzerinden ulaşır ve erişim koduna dokunmaz.

Erişim kodunu vermeyen bir modül onu zaten vermiştir, büyük olasılıkla kendisini kuran
uygulamaya. Form bu durumda iki yol sunar:

- **AUX Home'da oturum aç ve kodu oradan al** — entegrasyon bir kez oturum açar, cihazı
  MAC'inden bulur ve AUX Home bulutunun onun için sakladığı erişim kodunu alır. E-posta
  ve parola yalnızca bu tek istek için kullanılır ve saklanmaz; bundan sonra cihaza
  yerel olarak ulaşılır. Bir AUX Home hesabı aynı anda yalnızca bir cihazda oturum açık
  tutar, bu yüzden telefondaki uygulamanın oturumu kapanır ve yeniden oturum açmanız
  gerekir.
- **Erişim kodunu gir** — AUX Home bulutunun gösterdiği gibi on karakter ya da yirmi
  onaltılık basamak.

52xxx yazılımında cihazın elektriğini bir dakikalığına kesip yeniden eklemek de işe
yarar.

Yukarıdaki yolların hiçbirine yanıt vermeyen bir modüle yine de Bluetooth üzerinden
ulaşılabilir. AUX Home uygulamasına bağlı bir modül orada herkesten bir oturum kabul
eder — oturum anahtarını bir sır değil, donanım yazılımı korur — ve AUX Home'un
listelediği erişim koduyla denetimi açar. Erişim kodu ağ üzerinden oturum açmadığında ve
modül Home Assistant'ın Bluetooth'una görünür durumdayken cihaz Bluetooth üzerinden
eklenir: bundan sonra sorgulamalar arasında açık tutulan bir Bluetooth bağlantısı
üzerinden sorgulanır ve kaydın, Home Assistant başlarken modülün Bluetooth'ta görünür
olmasına ihtiyacı vardır. Kendi Bluetooth'u olmayan bir Home Assistant'ta bunu cihazın
yakınında Bluetooth proxy görevi gören bir ESP32 yapar. 62018 donanım yazılımında, bir
kullanıcının bildirimine göre bu yolla hem durum hem komutlar çalışıyor; sizin
cihazınızda işe yarıyor mu, yaramıyor mu, bir
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose)'a yazın.

### Henüz Wi-Fi'ye bağlı olmayan bir cihaz — Bluetooth ile

Bluetooth'lu yeni bir modül (62xxx yazılımı ve AUX Home modülleri) hiçbir üretici
uygulaması olmadan doğrudan Home Assistant tarafından kurulabilir:

1. Cihazı, üretici uygulamasının cihaz eklerken istediği şekilde, kumandasıyla Wi-Fi
   kurulum moduna alın.
2. Home Assistant onu Bluetooth adaptörü ya da bir Bluetooth proxy'si üzerinden duyar ve
   **Keşfedilen** altında sunar — ya da formun listesinden “Bluetooth: henüz Wi-Fi'da
   değil” işaretli olanı seçin.
3. Bir ad, 2,4 GHz ağı ve parolasını girin.

Modül erişim koduyla yanıt verir, ağa katılır ve entegrasyon onu ağda görünür görünmez
ekler — ya da Home Assistant onu bir yönlendiricinin arkasında duyamıyorsa adresini
sorar. Modül hiçbir üretici hesabına bağlı kalmaz ve daha sonra AUX Home uygulamasına da
eklenebilir. Bazı yazılımlar, uygulama modülü kurduğunda ona yeni bir erişim kodu verir;
AirCore bu durumda kodu modülden ister, uygulama kodu önce aldıysa cihaz **AUX Home'da
oturum aç ve kodu oradan al** ile yeniden eklenir.

Bluetooth üzerinden kurulum, 62018 donanım yazılımlı bir modülde zaten çalıştı: modül
ağı kabul etti ve erişim kodunu verdi. Sizin cihazınızda çalışsa da çalışmasa da lütfen
bir [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) açarak bildirin.

### Yönlendiricinin arkasında

Home Assistant bir cihaza yönlendirici üzerinden (başka bir VLAN veya alt ağ) ulaşıyorsa
modülün portu iki yönde de geçebilmelidir: eski modül için UDP 80, yeni modül için TCP
12416. Yeni modül için MAC adresi de sorulur: bağlantı onunla şifrelenir ve yönlendirici
üzerinden hiçbir şey onu ortaya çıkarmaz. Yönlendiricinin istemci listesi onu gösterir.

Böyle bir cihazın adresi değiştiğinde onu hiçbir şey bulamaz. Entegrasyon sayfasında
cihazın yanındaki üç noktayı açın, **Yeniden Yapılandır**'ı seçin ve yeni adresi girin:
form, orada aynı cihazın yanıt verdiğini kontrol eder.

## Cihaz eklenemiyorsa

| Formun söylediği | Anlamı ve yapılacak şey |
|---|---|
| Cihaz yanıt vermiyor | Sorguya hiçbir şey yanıt vermedi. Cihazla Home Assistant arasında UDP 80 portu (eski modül) veya TCP 12416 portu (yeni modül) geçebilmelidir; başarılı bir ping bunu kanıtlamaz. |
| …henüz desteklenmiyor | Bir Broadlink cihazı yanıt verdi, ancak AirCore türünü henüz çözemiyor. Verdiği yanıt günlükte, `AirCore: device type` ile başlayan bir uyarıda yer alır: lütfen o satır ve modelle bir [“Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) issue'su açın. |
| Modül yerel kontrolü reddediyor: üreticinin uygulamasında kilitli | Cihazın kurulduğu uygulama modülünü kilitlemiş; modül artık başka kimseyi içeri almıyor. Cihazı AC Freedom'a yeniden ekleyin ve ağa bağlanır bağlanmaz, uygulama oda sormadan önce kurulumu durdurun; ya da kilidi BroadLink uygulamasında kaldırın (cihazı açın, sağ üstte …, «Lock device»). |
| …entegrasyonun cihazı okumasına izin vermedi | Yeni bir modül bağlantıyı kabul etti, sonra hiçbir yanıt vermedi. MAC'i elle girdiyseniz kontrol edin; aksi halde lütfen hata ayıklama günlüğüyle bir issue açın. |
| Modül bu erişim kodunu kabul etmedi | Girilen erişim kodu modülün kodu değil: kontrol edip yeniden deneyin. |
| Modül, AUX Home bulutundan gelen erişim kodunu kabul etmedi · Cihaz, Bluetooth üzerinden kendi verdiği erişim kodunu kabul etmedi | Modül bilmesi gereken bir erişim kodunu reddetti: lütfen hata ayıklama günlüğüyle bir issue açın. |
| AUX Home e-postayı veya parolayı reddetti | Bunları kontrol edin: AUX Home uygulamasına giriş yaptığınız bilgilerle aynı olmalıdır. AirCore hesabı tüm bölgesel sunucularda arar; ülke yalnızca ilk hangisine sorulacağını belirler. |
| AUX Home oturum açmayı reddetti: … | Form, sunucunun verdiği nedeni gösterir. Telefon numarası, Google veya Facebook ile oluşturulan bir hesabın önce AUX Home uygulamasında bir parola belirlemesi gerekir; başarısız denemelerden sonra uygulamada bir kez oturum açın, sonra yeniden deneyin. |
| Bu hesapta bu MAC adresine sahip bir klima yok | Cihazın eklendiği hesapla oturum açın (paylaşılan bir cihaz da sayılır). |
| Cihaz ağ bilgilerini aldı ancak erişim kodunu vermedi | Cihaz kurulum modunda değildi. Wi-Fi ayarını kumandayla sıfırlayın ve yeniden deneyin. |

**AC Freedom'a eklenmiş bir cihaz yanıt vermiyor.** Bazı yazılımlarda modül, cihaz
uygulamaya eklendiği anda yerel ağda yanıt vermeyi bırakır. Kullanıcıların bildirdiğine
göre şu yardımcı oluyor: cihazı uygulamada silin, Wi-Fi modülünü sıfırlayın ve
uygulamanın eşleştirmesini yalnızca cihaz Wi-Fi ağına katılana kadar sürdürün, “cihaz
ekle” adımını tamamlamayın.

Bir cihaz eklenirken bağlantının her adımını görmek için hata ayıklama günlüğünü yeniden
başlatmadan açın: Geliştirici araçları → Eylemler'de YAML moduna geçin ve şunu çalıştırın:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Sonra yeniden deneyin ve günlüğe bakın. Eklenmiş bir cihaz için entegrasyon
seçeneklerindeki **Hata ayıklama günlüğü (her adım ve ham çerçeveler)** aynısını yapar ve
onu yeniden kapatır.

Modülün erişim kodu günlüğe asla yazılmaz; MAC ise yazılır, günlüğü paylaşacaksanız onu
gizleyin.

## Seçenekler

Entegrasyondaki “Yapılandır” düğmesi:

| Seçenek | Varsayılan | Neden |
|---|---|---|
| Ayarların sorgulanması, saniye | 30 | mod, ayar sıcaklığı ve fan nadiren değişir |
| Sensörlerin sorgulanması, saniye | 30 | sıcaklık ve kompresör ayrı bir istekle gelir |
| Sensörler, anahtarlar ve güç sınırı | açık | kapalıyken yalnızca climate varlığı kalır |
| Yanıt zaman aşımı, saniye | 5 | cihaz erişim noktasından uzaksa artırın |
| Hata ayıklama günlüğü (her adım ve ham çerçeveler) | kapalı | AirCore'un her adımını ve her sorgunun ham çerçevelerini configuration.yaml ya da yeniden başlatma olmadan hemen günlüğe yazar; kapatıldığında günlük eskisi gibi olur |
| Cihazın reddettiği işlevleri yeniden sun | kapalı | cihaz bir işlevi reddettiğinde görünür, aşağıya bakın |

## Varlıklar

Her klima için bir cihaz:

- **climate** — modlar (soğutma, ısıtma, nem alma, fan, otomatik), 0,5° adımlarla ayar
  sıcaklığı, fan hızları (otomatik, düşük, orta, yüksek, sessiz, turbo), dikey
  panjurlar (salınım, otomatik ve beş sabit konum) ve yatay salınım (açık/kapalı);
- **sensörler** — hava sıcaklığı, iç ünite eşanjör sıcaklığı, kompresör gücü, dış
  sıcaklık, dış ünite eşanjör sıcaklığı, kompresör sıcaklığı ve geçmiş için mod, ayar
  sıcaklığı, fan hızı ve iki salınım;
- **ikili sensörler** — kompresör çalışıyor, buz çözme;
- **tanı sensörü** — arıza kodu;
- **anahtarlar** — ekran, uyku modu, ekonomi modu, iyonizer, kendi kendini temizleme,
  kapandıktan sonra kurutma, kumandadaki termometre (iFeel), yardımcı elektrikli ısıtıcı,
  güç sınırı;
- **az sayıda modelde bulunan işlevlerin anahtarları** — çocuk kilidi, konforlu hava akışı,
  rüzgârsız soğutma, taze hava, kişi algılama, hava kalitesi göstergesi (taze hava
  modüllü bir modelde havanın ne kadar temiz olduğunu gösteren ışık); bunlardan biri
  olmayan cihaz onu reddeder, aşağıya bakın;
- **düğme** — işlevleri denetle;
- **sayı** — güç sınırı seviyesi.

<details>
<summary>Ekran görüntüsü: cihaz sayfası</summary>

![Bir cihazın cihaz sayfası.](images/device-tr.png)

</details>

**Dış ünitenin termometreleri** inverter cihazlarda bulunur. Bunlara sahip olmayan bir
cihaz onların yerine hiçbir şey göndermez ve sensör boş kalır. Cihaz kapatıldıktan
birkaç dakika sonra dış ünite susar ve üç ölçüm de yeniden bildirene kadar olduğu gibi
kalır: birkaç saatte bir ya da cihaz açıldığında. Duruştan bir saat sonra otuz derece
gösteren bir kompresör böyle bir artıktır. Soğukta dış ünite, cihaz kapalıyken de birkaç
saatte bir uyanır ve kompresör sıcaklığı kendiliğinden yükselir; iki oda arasında on
derece fark olabilir, çünkü her sensör kendi ünitesinin son ölçümünü tutar.

**Ekonomi modu** kumandanın ECO düğmesidir. Cihaz onu soğutmada kabul eder; ısıtmada ve
fan modunda anahtarı kendisi tekrar kapatır.

**Yardımcı elektrikli ısıtıcı**, bazı cihazların ısı pompasının yanında taşıdığı ek
ısıtıcıdır. Cihaz onu yalnızca ısıtma modunda açık tutar: başka herhangi bir modda ya da
kapalıyken anahtarı kendisi tekrar kapatır.

**Güç sınırı**, inverter bir cihazın kompresörünün tam gücünün seçilen oranını
aşmasını engeller; 30 ile 100 % arasında. Bir seviye seçmek sınırı açar; sınır
kapatıldığında cihaz seviyeyi unutur. Sınırlanmış bir cihaz sert ayazda ya da sıcakta
ayar sıcaklığına ulaşamayabilir. Her inverter cihazda bu özellik yoktur: denendiği
cihazlardan bir AUX sınırı korur, Zanussi cihazları ise onu bırakıp anahtarı tekrar
kapatır.

**Kendi kontrolü olmayan işlevler** — ekrandaki Fahrenheit derece, cihazın saati ve
geri kalanlar — kumandanın ya da uygulamanın ayarladığı gibi kalır: Home Assistant'tan
gelen bir komut, burada adı olmayan bitleri değiştirmeden geri gönderir.

Cihaz sayfası, modül bildiriyorsa Wi-Fi modülünün yazılım sürümünü de gösterir.

### Cihazda bir işlev eksikse

Cihazlar farklıdır: birinde iyonizer, diğerinde elektrikli ısıtıcı yoktur; invertersiz
bir cihazın dış ünitesinde termometre yoktur. Protokol bir cihazın hangi işlevlere sahip
olduğunu söylemez; bu yüzden her cihaz tüm varlıkları alır ve AirCore bunları kendisi
daraltır:

- **Cihazın durumuna uymayan bir işlev** açılamaz ve Home Assistant nedenini söyler:
  ekonomi modu yalnızca soğutmada ve güç sınırıyla birlikte değil, yardımcı elektrikli
  ısıtıcı yalnızca ısıtmada, uyku modu yalnızca soğutma, nem alma ve ısıtmada, konforlu hava akışı ısıtmada ve otomatik modda değil, rüzgârsız soğutma yalnızca soğutmada, kendi
  kendini temizleme yalnızca cihaz kapalıyken, iyonizer, iFeel, çocuk kilidi ve kişi
  algılama yalnızca cihaz çalışırken, çocuk kilidi açıkken de kilidin kendisi dışında
  hiçbir şey. Hava kalitesi göstergesi yalnızca taze hava açıkken çalışır. Anahtar olduğu
  gibi kalır. Bir otomasyon önce modu değiştirir ya da bunu aynı eylemde yapar.
- **Cihazda olmayan bir işlev** hemen anlaşılır: bir işlev açıldıktan sonra AirCore
  cihazı birkaç saniye içinde iki kez yeniden okur; cihazın bıraktığı işlev kullanılamaz
  hale gelir ve bir bildirim hangisi olduğunu ve hangi cihazda olduğunu söyler. Cihaz
  daha sonra onu kendisi açık bildirirse, örneğin kumandadan ayarlandığında, yeniden
  sunulur; seçeneklerdeki **Cihazın reddettiği işlevleri yeniden sun** bunların hepsini
  unutturur.
- Cihaz sayfasındaki **İşlevleri denetle** bunu bir kerede bulur: geçerli moda uyan her
  işlevi açıp hemen kapatır ve cihazın tuttuğunu hatırlar. Güç ve mod olduğu gibi
  kalır; başka bir modun işlevi o modda yeniden basılarak denetlenir. Kendi kendini
  temizleme dışarıda bırakılır, çünkü iç eşanjörü donduran bir döngü başlatır. Cihaz her
  komutta bip sesi çıkarır. Cihazın açık olarak bildirdiği bir işlev asla eksik
  sayılmaz.
- **Arkasında termometre olmayan bir sensör** boş kalır ya da hiç değişmeyen bir değer
  gösterir. **Buz çözme**, hiç buz çözmeyen bir cihazda kapalı kalır.

<details>
<summary>Ekran görüntüsü: «İşlevleri denetle» sonucu</summary>

![«İşlevleri denetle» bildirimi: cihazda hangi işlevlerin olduğu, hangilerinin olmadığı ve artık gizlendiği, hangilerinin bu modda denetlenmediği.](images/check-tr.png)

</details>

Cihazınızın işine yaramayan bir varlık cihaz sayfasında devre dışı bırakılabilir.
Olduğu gibi bırakılırsa da zararı yoktur.

## Örnekler

Bunların çoğu, bu cihazlardan üç tane bulunan bir evde her gün çalışan otomasyonlardan
alınmış ve özüne indirgenmiştir. Varlık adları yer tutucudur: Home Assistant onları
cihaza verdiğiniz addan oluşturur, bu yüzden tam adlar için varlık listesine bakın.

### Odada biri varken odayı soğutmak

Bir kişi algılama sensörü, bir odanın ne zaman soğutulması gerektiğini bir programdan daha
iyi bilir. Algılama iki dakika sürdüğünde ve oda sıcakken açın, herkes çıktıktan beş
dakika sonra kapatın:

```yaml
automation:
  - alias: Living room air conditioner by presence
    triggers:
      - trigger: state
        entity_id: binary_sensor.<living_room_presence>
        to: "on"
        for: "00:02:00"
        id: came
      - trigger: state
        entity_id: binary_sensor.<living_room_presence>
        to: "off"
        for: "00:05:00"
        id: left
    actions:
      - choose:
          - conditions:
              - condition: trigger
                id: came
              - condition: numeric_state
                entity_id: sensor.<living_room_temperature>
                above: 25
            sequence:
              - action: climate.set_temperature
                target:
                  entity_id: climate.<your_unit>
                data:
                  hvac_mode: cool
                  temperature: 24
          - conditions:
              - condition: trigger
                id: left
            sequence:
              - action: climate.turn_off
                target:
                  entity_id: climate.<your_unit>
```

Hava durumuna göre değil de odanın kendi sıcaklığına göre karar vermek, zaten serin olan
bir odanın daha da soğutulmasını önler.

### Yük altındayken kapatmamak

Yüksek güçte durmak kompresör için düşük güçte durmaktan daha zorludur. Oda boşaldığında
önce gücün düşmesini bekleyin:

```yaml
automation:
  - alias: Gentle switch-off
    triggers:
      - trigger: state
        entity_id: binary_sensor.<presence_sensor>
        to: "off"
        for: "00:10:00"
    actions:
      - if:
          - condition: numeric_state
            entity_id: sensor.<your_unit>_compressor_output
            above: 60
        then:
          - action: climate.set_temperature
            target:
              entity_id: climate.<your_unit>
            data:
              temperature: 26
          - wait_for_trigger:
              - trigger: numeric_state
                entity_id: sensor.<your_unit>_compressor_output
                below: 30
            timeout: "00:05:00"
      - action: climate.turn_off
        target:
          entity_id: climate.<your_unit>
```

### Takvime göre değil, kompresör saatlerine göre kendi kendini temizleme

Kendi kendini temizleme döngüsü iç ünite eşanjörünü dondurup çözer ve tozu yıkar.
Gürültülüdür ve odayı soğutur; gerçek bir çalışmadan sonra çalıştırmaya değer — kışın
yalnızca ısıtan bir cihazın buna her ay ihtiyacı yoktur. Kompresörün gerçekten çalıştığı
saatleri sayın ve döngüyü, cihaz kapalıyken ve oda boşken ılık bir öğleden sonra başlatın:

```yaml
input_number:
  compressor_hours:
    name: Compressor hours since the last self-clean
    min: 0
    max: 10000
    step: 0.01
    unit_of_measurement: h

automation:
  - alias: Count compressor hours
    triggers:
      - trigger: time_pattern
        minutes: /5
    conditions:
      - condition: state
        entity_id: binary_sensor.<your_unit>_compressor
        state: "on"
    actions:
      - action: input_number.set_value
        target:
          entity_id: input_number.compressor_hours
        data:
          value: "{{ states('input_number.compressor_hours') | float(0) + 5 / 60 }}"

  - alias: Self-clean after 100 compressor hours
    triggers:
      - trigger: time_pattern
        minutes: /30
    conditions:
      - condition: numeric_state
        entity_id: input_number.compressor_hours
        above: 100
      - condition: numeric_state
        entity_id: sensor.<your_unit>_outdoor_temperature
        above: 10
      - condition: time
        after: "10:00:00"
        before: "21:00:00"
      - condition: state
        entity_id: climate.<your_unit>
        state: "off"
      - condition: state
        entity_id: binary_sensor.<room_presence>
        state: "off"
    actions:
      - action: switch.turn_on
        target:
          entity_id: switch.<your_unit>_self_clean
      - delay: "01:00:00"
      - action: switch.turn_off
        target:
          entity_id: switch.<your_unit>_self_clean
      - action: input_number.set_value
        target:
          entity_id: input_number.compressor_hours
        data:
          value: 0
```

“Cihaz soğutma modunda” durumuna göre saymak yanlış olurdu: bir termostat cihazı
kompresör dururken saatlerce soğutmada tutar. Kompresör sensörü gerçek durumu gösterir.

### Gece için karanlık ekran ve sessiz fan

Cihazın ekranı karanlık bir yatak odasını aydınlatır ve her fan değişikliği bip sesi
çıkarır. Gece ekranı kapatıp fanı sessize alın, sabah geri döndürün:

```yaml
automation:
  - alias: Bedroom air conditioner for the night
    triggers:
      - trigger: time
        at: "22:30:00"
        id: night
      - trigger: time
        at: "09:00:00"
        id: day
    conditions:
      - condition: not
        conditions:
          - condition: state
            entity_id: climate.<your_unit>
            state: "off"
    actions:
      - choose:
          - conditions:
              - condition: trigger
                id: night
            sequence:
              - action: switch.turn_off
                target:
                  entity_id: switch.<your_unit>_display
              - action: climate.set_fan_mode
                target:
                  entity_id: climate.<your_unit>
                data:
                  fan_mode: mute
        default:
          - action: switch.turn_on
            target:
              entity_id: switch.<your_unit>_display
          - action: climate.set_fan_mode
            target:
              entity_id: climate.<your_unit>
            data:
              fan_mode: auto
```

Varsa kapanan bir perde ya da “uyuyoruz” anahtarı, saatten daha iyi bir tetikleyicidir.

### Donan eşanjör için uyarı

Sıfırın altında kalan bir eşanjör, tıkalı bir filtre ya da az soğutucu akışkan
demektir:

```yaml
automation:
  - alias: Air conditioner is freezing up
    triggers:
      - trigger: numeric_state
        entity_id: sensor.<your_unit>_indoor_coil_temperature
        below: 0
        for: "00:15:00"
    actions:
      - action: notify.persistent_notification
        data:
          title: Air conditioner is freezing up
          message: >-
            {{ trigger.to_state.name }} has stayed below zero for over 15 minutes
            ({{ trigger.to_state.state }} °C). Check the filter and the refrigerant.
```

### Kompresörün günlük devreye girme sayısını saymak

Kompresörü yıpratan çalışma süresi değil, devreye girişlerdir. Cihazda böyle bir sayaç
yoktur, ama kurmak kolaydır:

```yaml
sensor:
  - platform: history_stats
    name: Compressor starts today
    entity_id: binary_sensor.<your_unit>_compressor
    state: "on"
    type: count
    start: "{{ today_at('00:00') }}"
    end: "{{ now() }}"
```

Aynı yardımcı `time` modunda, kompresörün bugün kaç saat çalıştığını gösterir.

## Gizlilik ve ağ

- **Günlük kullanım yereldir.** Sorgular ve komutlar yalnızca Home Assistant ile cihaz
  arasında, yerel ağ veya Bluetooth üzerinden gider. Hiçbir buluta hiçbir şey
  gönderilmez.
- **AUX Home bulutuna bir kez sorulur**, o da yalnızca yeni bir modül erişim kodunu
  vermediğinde oturum açmayı siz seçerseniz. E-posta ve parola bu tek istek için AUX'un
  sunucusuna gider ve saklanmaz.
  AirCore bir AUX ürünü değildir: AUX bulutunu her an değiştirebilir ve bu yol o zaman
  çalışmayı bırakabilir. Yerel kontrol buna bağlı değildir.
- **Bluetooth iki şey için kullanılır**: bir cihazı kurmak ve Bluetooth üzerinden
  eklenmiş bir cihazı kontrol etmek. Kurulum sırasında Wi-Fi ağı ve parolası modüle
  Bluetooth üzerinden gider; Home Assistant ikisini de saklamaz. Modüle ayrıca zaten
  kullanacağı AUX Home bulut adresleri verilir.
- **Saklananlar**: cihazın yapılandırma girdisinde adres, MAC ve yeni bir modül için
  erişim kodu. Tanılama verileri adresi, MAC'i ve erişim kodunu dışarıda bırakır.

Bu modüllerin yerel protokolleri zayıf kilitlerdir: bir cihaza ağ üzerinden ulaşabilen
herkes, bu entegrasyonla ya da onsuz, onu kontrol edebilir. Bkz.
[SECURITY.md](../SECURITY.md).

## Kaldırma

Ayarlar → Cihazlar ve hizmetler → **AirCore** → cihazın yanındaki üç nokta → “Sil”.
Varlıklar ve cihaz girdiyle birlikte kaybolur. Cihazın kendisi hiçbir şey kaybetmez:
entegrasyon onun üzerinde hiçbir ayar saklamaz ve eşleşmeyi kaldırmayı gerektirmez.

Entegrasyonu tamamen kaldırmak için `custom_components/aircore` klasörünü silin (ya da
HACS'ta veya Marketplace'te kaldırın) ve Home Assistant'ı yeniden başlatın.

## Bilinen sınırlamalar

**Zamanlayıcılar** sunulmaz. Ayar çerçevesi kumandanın zamanlayıcısını taşır — saatini,
dakikasını ve onu kuran bir biti —, ancak onu geri göndermek her komutla zamanlayıcıyı
yeniden kurardı, bu yüzden AirCore onu yazdıklarının dışında bırakır.

**iFeel** açılıp kapatılabilir, ancak cihaza kendi sensörünüzün ölçümlerini vermek
mümkün değildir — protokolde dış sıcaklık yazmak için bir komut yoktur. iFeel açıkken
cihaz sıcaklığı kumandasından alır.

**Parçanın ulaşabileceğinin üzerindeki ölçümler** (80 °C üzerinde eşanjör, 70 °C
üzerinde dış hava, 95 °C üzerinde kompresör) atılır: cihaz ara sıra birkaç değerin aynı
anda sıçrayıp bir saniye sonra geri döndüğü bozuk bir paket gönderir. Sınırlar bilerek
geniş tutulmuştur: ısıtma bir eşanjörü ellinin üzerine çıkarır, alttan ise hiçbir şey
kesilmez, çünkü donan bir eşanjör gerçekten sıfırın altına iner.

**Yatay panjurların** yalnızca iki durumu vardır — salınıyor ya da salınmıyor. Kumanda
onları herhangi bir noktada durdurabilse de ara konumlar bildirilmez.

**Yazılım sürümü** yeni modüllerde gösterilmez: onu döndüren bir istekleri yoktur.

Üretici uygulamalarının gösterdiği **enerji tüketimi** bulut istatistiğidir; cihaz bunu
yerel ağ üzerinden bildirmez.

**Kompresör alanları**, markadan markaya değişebilen bir bayt düzeninden okunur. Cihazın
durumuyla çelişen bir ölçüm, makul ama yanlış bir sayı olarak gösterilmek yerine atılır:
cihaz kapalıyken çalışıyor bildirilen bir kompresör durmuş olarak gösterilir, parçanın
ulaşabileceğinin ötesindeki bir termometre ölçümü ise sensörünü boş bırakır.

## Nasıl çalışır

Eski modül, UDP 80 portu üzerinden klasik Broadlink protokolünü konuşur. Yeni modüller
aynı istekleri cihaza TCP 12416 portu üzerinden, modülün erişim kodu ve MAC'i ile
şifrelenmiş oturumlarda taşır ve kurulurken Wi-Fi ağını Bluetooth üzerinden alır.
Çerçeveler, anahtarlar ve kurulum mesajı [docs/PROTOCOL.md](PROTOCOL.md) içinde
açıklanmıştır.

## Cihaz bildirme, katkıda bulunma

Çalışan bir cihaz, çalışmayan bir cihaz, bir fikir —
[issue formları](https://github.com/maxmirazh33/aircore/issues/new/choose) işe yarayacak
bilgileri sorar. Testlerin, çevirilerin ve geri kalanın nasıl kurulacağı
[CONTRIBUTING.md](../CONTRIBUTING.md) içinde anlatılır.

## Lisans

MIT

AirCore bağımsız bir projedir; Broadlink, AUX veya cihazların üreticileri tarafından
yapılmamış, onaylanmamış ve desteklenmemektedir. Adları yalnızca hangi cihaz ve
uygulamalarla çalıştığını belirtmek için kullanılır.
