![Místní ovládání klimatizací Broadlink s aplikací AC Freedom nebo AUX Home v Home Assistant](images/banner-cs.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Nederlands](README.nl.md) · [Italiano](README.it.md) · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · **Čeština** · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore komunikuje s klimatizací přímo, přes vaši vlastní síť: tovární modul Wi-Fi
Broadlink v jednotce odpovídá přímo Home Assistant. Žádný cloud výrobce, žádný účet,
žádný broker MQTT, žádný most, nic k přeprogramování ani k pájení.

- **Funguje bez internetu.** Když cloud výrobce nefunguje, je pomalý nebo nadobro
  skončil, nebo když vypadne internet, jednotka dál dělá, co jí Home Assistant řekne.
- **Rychle.** Příkaz jde rovnou do jednotky, ne oklikou přes server v zahraničí, a stav
  pochází od jednotky samotné.
- **Nic neopouští domov.** Vaše teploty, váš rozvrh a to, kdy jste doma, se nikomu
  neposílají.
- **Tovární hardware zůstává, jak je.** Žádná deska ke koupi, žádný firmware k výměně;
  aplikace výrobce může fungovat souběžně.
- **Ve 12 jazycích.** Do nich je přeloženo rozhraní v Home Assistant i toto README.

Pokrývá jednotky AUX a mnoho značek postavených na hardwaru AUX.

<details>
<summary>Snímek obrazovky: jednotka vytápí ložnici</summary>

![Jednotka vytápí ložnici: skutečné hodnoty z jednoho zimního odpoledne — kompresor se rozbíhá, běží na plný výkon a ustaluje se.](images/dashboard-cs.png)

</details>

- [Bude moje jednotka fungovat?](#bude-moje-jednotka-fungovat)
- [Co čte nad rámec nastavení](#co-čte-nad-rámec-nastavení)
- [Instalace](#instalace)
- [Přidání jednotky](#přidání-jednotky)
- [Když jednotku nelze přidat](#když-jednotku-nelze-přidat)
- [Možnosti](#možnosti)
- [Entity](#entity)
- [Příklady](#příklady)
- [Soukromí a síť](#soukromí-a-síť)
- [Odebrání](#odebrání)
- [Známá omezení](#známá-omezení)
- [Jak to funguje](#jak-to-funguje)
- [Nahlášení jednotky, přispívání](#nahlášení-jednotky-přispívání)

## Bude moje jednotka fungovat?

**Pokud se jednotka ovládá aplikací AC Freedom, nejspíš ano.** Název na předním panelu
znamená málo: mnoho značek prodává jednotky vyrobené AUX se stejnou elektronikou a stejným
modulem Wi-Fi. Integrace při běžném používání nepotřebuje ani aplikaci, ani její účet.
Jednotky, na kterých vznikla, zůstávají přidané v AC Freedom a fungují v obojím.

**Jednotky nastavené v aplikaci AUX Home**, druhé aplikaci značky s vlastním cloudem,
jsou také podporovány; přihlášení do AUX Home i nastavení přes Bluetooth už na
skutečných jednotkách fungovaly a jeden majitel ovládá přes Bluetooth dvě jednotky s
firmwarem 62018. Pokud takovou jednotku máte, ať funguje, nebo ne, napište to prosím do
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose): potvrzeným se to
stává díky hlášení majitele.

**Ověřeno, že fungují přes místní síť:** AUX, Akai, Ballu, Dunham Bush, Rcool, Rinnai,
Tornado, Zanussi.

**Prodávají se s AC Freedom nebo AUX Home**, podle návodů výrobců nebo hlášení majitelů:
ANDE, Argo, TECO, York.

**Postavené na stejné elektronice** — taková jednotka vyhovuje, pokud má tovární modul
Wi-Fi a jednu z obou aplikací: Abion, AC Electric, Almacom, Arielli, Baxi, Baymak,
Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux, Erisson,
Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu, Kenwood,
Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima, Neoline,
One Air, Osaka, Pioneer (před rokem 2016), Quadro, Roda, Rovex, Royal Clima, RVX, Sakata,
Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard, Soling,
Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Jaký modul Wi-Fi jednotka má

Všechny vyrábí Broadlink a integrace je sama rozliší. Ani značka, ani model neprozradí,
jaký modul jednotka má — stejný model se prodával s různými. Prozradí to číslo firmwaru
zobrazené v aplikaci:

| Modul | Firmware v aplikaci | Název v routeru |
|---|---|---|
| starší, klasický protokol Broadlink (typ `0x4E2A`; jiné typy [experimentálně](#experimentální-podpora)) | 10xxx | — |
| novější, firmware AUX, nastavený v AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| novější, nastavený v AUX Home | například 71xxx | `AUX_SMT-xx-xx-xx` |

Novější moduly se objevily v jednotkách ANDE, Argo, AUX, Centek, Rcool, Rinnai, Tornado
a York vyrobených zhruba od roku 2020.

### Experimentální podpora

Starší modul hlásí svůj typ Broadlink a AC Freedom zná víc klimatizací než typ `0x4E2A`:
systémy multi-split a VRF, jednotky s krokem 0,5°, jednotky bez automatického režimu
nebo s více rychlostmi ventilátoru (typy `0x62C0`, `0xAF7F`, `0xAF82`, `0x621F`,
`0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore je přijímá
**experimentálně**: najdou se a přidají jako každá jednotka a dekódují se stejně, ale
žádný z nich zatím nebyl potvrzen na skutečné jednotce. Na stránce zařízení takové
jednotky stojí „Air conditioner (type 0x…, experimental)“. Ať funguje, nebo ne, napište
to prosím do [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) se
značkou a modelem: podporovaným se typ stává díky hlášení majitele.

**Tepelná čerpadla, odvlhčovače a mobilní klimatizace** se zatím nedekódují. Přidat
takové zařízení podle adresy přesto pomůže: formulář řekne, že jeho typ zatím není
podporován, a do protokolu Home Assistant se zapíše jedno varování začínající
`AirCore: device type` s tím, co zařízení odpovědělo. Založte issue
[„Another device“](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
s tímto řádkem a modelem a podporu postavíme společně s vámi.

**Klimatizace aplikace Intelligent AC** (TCL, Hyundai a další) mluví přes stejný druh
modulu jiným jazykem a také se zatím nedekódují; když takovou jednotku přidáte podle
adresy, její stav se stejně zapíše do protokolu. Modul spárovaný v aplikaci může být
zamčený a stav neprozradit; řádek v protokolu to pak řekne a issue přesto pomůže.

### Co nevyhovuje

- **Tepelná čerpadla** ohřívající vodu: AC Freedom ovládá i je, ale jde o jiný druh
  zařízení a zatím se nedekódují; jak pomoci, popisuje
  [Experimentální podpora](#experimentální-podpora).
- **Kentatsu KSGMA26HFAN1 a Royal Clima RCI-PF40HN**: mluví jiným protokolem.

Chybí vaše značka nebo některá z uvedených nefungovala?
[Založte prosím issue](https://github.com/maxmirazh33/aircore/issues/new/choose) se
značkou, modelem a číslem firmwaru: seznam se vede podle takových hlášení.

## Co čte nad rámec nastavení

Kromě režimu, teploty a ventilátoru integrace hlásí stav chladicího okruhu:

- **zda kompresor skutečně běží** — ne „zda je jednotka zapnutá“;
- **výkon kompresoru** v procentech;
- **teplota vnitřního výměníku, venkovního výměníku a kompresoru**;
- **teplota venku**, z teploměru venkovní jednotky;
- **odmrazování** — přestávka v topení, zatímco venkovní jednotka rozpouští led;
- **kód poruchy** — kód, který jednotka hlásí při poruše, 0, dokud je vše v pořádku.

Díky tomu jsou vidět skutečné starty kompresoru. Právě starty jednotku opotřebovávají a
zvyšují spotřebu elektřiny, a přitom z teploty vzduchu se o nich dá jen hádat.

Režim, cílová teplota, rychlost ventilátoru a obě kmitání jsou navíc k entitě climate
dostupné i jako senzory, protože Home Assistant u atributů climate kromě teploty
nekreslí historii.

<!-- ha-marketplace:exclude-start -->
## Instalace

**Home Assistant 2026.11 a novější:** otevřete Nastavení → Marketplace, najděte
**AirCore** a nainstalujte ho.

**Starší verze:** najděte **AirCore** v HACS, nainstalujte integraci a restartujte Home
Assistant.

Tlačítko otevře to správné z obou míst:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Ručně:** zkopírujte `custom_components/aircore` do složky `custom_components` své
konfigurace a restartujte Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Přidání jednotky

Nastavení → Zařízení a služby → Přidat integraci → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Formuláře a názvy entit se řídí jazykem Home Assistant a existují ve 12 jazycích:
angličtině, ruštině, španělštině, němčině, francouzštině, nizozemštině, italštině,
polštině, portugalštině (Brazílie), turečtině, češtině a čínštině
(zjednodušené).

### Jednotka ve vaší síti

Jednotky se v síti najdou automaticky: vyberte tu svou ze seznamu a pojmenujte ji. Pokud
jednotka mlčí (jiná podsíť, router filtruje broadcasty), zadejte její adresu ručně:
dotaz mířený na jedinou adresu projde a MAC se přečte přímo ze zařízení.

<details>
<summary>Snímek obrazovky: přidání jednotky</summary>

![Formulář pro přidání ukazuje jednotky nalezené v síti; jednotku, která v seznamu chybí, přidáte podle adresy.](images/add-cs.png)

</details>

Jakmile je přidaná jedna jednotka, ostatní už dialog nepotřebují. Integrace při každém
spuštění prohledá síť a nalezené jednotky zobrazí v části **Zjištěno** na stránce
Zařízení a služby, kde stačí každou pojmenovat. Objeví se tam i jednotka, která se
právě připojila k síti Wi-Fi, a také jednotka, které router přidělil jinou adresu —
pozná se podle MAC a nová adresa se uloží.

### Přístupový kód novějšího modulu

Novější modul odvozuje klíč spojení z přístupového kódu a ten kód vydá jen jednou:
firmware 52xxx po každém zapnutí napájení, pozdější firmware jen během nastavení modulu.
Integrace si ho vezme při přidání jednotky a uchová ho. Jednotku nastavenou v AC Freedom
obvykle lze přidat hned: podle hlášení majitele aplikace s jednotkou komunikuje přes
cloud a přístupový kód nechává být.

Modul, který přístupový kód nevydá, ho už někomu vydal, nejspíš aplikaci, která ho
nastavovala. Formulář pak nabídne dvě cesty:

- **Přihlásit se do AUX Home a získat ho odtud** — integrace se jednou přihlásí, najde
  jednotku podle MAC a vezme přístupový kód, který pro ni cloud AUX Home uchovává. E-mail
  a heslo se použijí jen pro tento jeden požadavek a neukládají se; dál se jednotka
  ovládá místně. Účet AUX Home může být přihlášený vždy jen na jednom zařízení, takže
  aplikace v telefonu se odhlásí a je třeba se v ní přihlásit znovu.
- **Zadat přístupový kód** — deset znaků, jak ho uvádí cloud AUX Home, nebo dvacet
  šestnáctkových číslic.

S firmwarem 52xxx funguje i odpojit jednotku na minutu od napájení a přidat ji znovu.

Modul, který neodpovídá ani jedním ze způsobů výše, je stále dosažitelný přes Bluetooth.
Modul svázaný s aplikací AUX Home tam přijme relaci od kohokoli — klíč relace stráží
firmware, nikoli tajemství — a odemkne ovládání pro přístupový kód, který AUX Home
vyjmenovává. Když přístupový kód neotevře po síti žádnou relaci a modul je vidět
Bluetoothem Home Assistant, jednotka se přidává přes Bluetooth: od té doby se dotazuje
přes spojení Bluetooth, které mezi dotazy zůstává otevřené, a záznam potřebuje modul
viditelný přes Bluetooth při startu Home Assistant. V Home Assistant bez vlastního
Bluetooth to zařídí ESP32 v roli Bluetooth proxy poblíž jednotky. S firmwarem 62018
touto cestou podle hlášení majitele funguje stav i příkazy; jestli funguje u vaší
jednotky, nebo ne, napište do
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Jednotka, která ještě není na Wi-Fi — přes Bluetooth

Novější modul s Bluetooth (firmware 62xxx a moduly AUX Home) dokáže nastavit sám Home
Assistant, bez jakékoli aplikace výrobce:

1. Přepněte jednotku dálkovým ovladačem do režimu nastavení Wi-Fi, tak jak o to žádá
   aplikace výrobce při přidávání jednotky.
2. Home Assistant ji zachytí přes svůj adaptér Bluetooth nebo Bluetooth proxy a nabídne
   ji v části **Zjištěno** — nebo ji vyberte v seznamu formuláře, kde je označená
   „Bluetooth: zatím není ve Wi-Fi“.
3. Zadejte název, síť 2,4 GHz a její heslo.

Modul odpoví svým přístupovým kódem, připojí se k síti a integrace ho přidá, jakmile se
v ní objeví — nebo se zeptá na jeho adresu, když ho Home Assistant za routerem nezachytí.
Modul zůstává bez jakéhokoli účtu výrobce a později ho lze přidat i do aplikace AUX Home.
Některý firmware dá modulu nový přístupový kód, když ho nastavuje aplikace; AirCore si
ho pak od modulu vyžádá, a pokud si ho aplikace vzala dřív, jednotka se přidá znovu přes
**Přihlásit se do AUX Home a získat ho odtud**.

Nastavení přes Bluetooth už fungovalo na modulu s firmwarem 62018: přijal síť a vydal
svůj přístupový kód. Jestli funguje u vaší jednotky, nebo ne, napište do
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Za routerem

Když Home Assistant dosáhne na jednotku přes router (jiná VLAN nebo podsíť), musí port
jejího modulu procházet oběma směry: UDP 80 pro starší modul, TCP 12416 pro novější. U
novějšího modulu se ptá i na MAC adresu: klíč spojení se z ní odvozuje a přes router ji
nic neprozradí. Najdete ji v seznamu klientů routeru.

Když se adresa takové jednotky změní, nic ji nenajde. Otevřete tři tečky vedle ní na
stránce integrace, zvolte **Překonfigurovat** a zadejte novou adresu: formulář ověří,
že na ní odpovídá stejná jednotka.

## Když jednotku nelze přidat

| Co říká formulář | Co to znamená a co dělat |
|---|---|
| Zařízení neodpovídá | Na dotaz nic neodpovědělo. Mezi jednotkou a Home Assistant musí procházet port UDP 80 (starší modul) nebo TCP 12416 (novější); úspěšný ping to nedokazuje. |
| …zatím není podporován | Odpovědělo zařízení Broadlink, ale AirCore jeho typ zatím neumí dekódovat. Co odpovědělo, je v protokolu, ve varování začínajícím `AirCore: device type`: založte prosím issue [„Another device“](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) s tímto řádkem a modelem. |
| Modul odmítá místní ovládání: je zamčený v aplikaci výrobce | Aplikace, ve které byla jednotka nastavena, zamkla její modul a ten pak nikoho jiného nepustí. Znovu přidejte jednotku do AC Freedom a nastavení přerušte, jakmile se připojí k síti, dřív než se aplikace zeptá na místnost; nebo zrušte zámek v aplikaci BroadLink (otevřete jednotku, … vpravo nahoře, «Lock device»). |
| …nedovolil integraci jednotku přečíst | Novější modul přijal spojení a pak už nic neodpověděl. Pokud jste MAC zadali ručně, zkontrolujte ji; jinak prosím založte issue s ladicím protokolem. |
| Modul tento přístupový kód nepřijal | Zadaný přístupový kód nepatří modulu: zkontrolujte ho a zkuste to znovu. |
| Modul nepřijal přístupový kód z cloudu AUX Home · Jednotka nepřijala přístupový kód, který sama poskytla přes Bluetooth | Modul odmítl přístupový kód, který by měl znát: založte prosím issue s ladicím protokolem. |
| AUX Home odmítl e-mail nebo heslo | Zkontrolujte je: jsou to tytéž údaje, kterými se přihlašujete do aplikace AUX Home. AirCore hledá účet na všech regionálních serverech; země jen určuje, na který se obrátí jako první. |
| AUX Home odmítl přihlášení: … | Formulář ukáže důvod, který uvedl server. Účet vytvořený telefonním číslem, přes Google nebo Facebook nejprve potřebuje heslo nastavené v aplikaci AUX Home; po neúspěšných pokusech se jednou přihlaste v aplikaci a zkuste to znovu. |
| Tento účet nemá žádnou klimatizaci s touto MAC adresou | Přihlaste se účtem, do kterého je jednotka přidána (sdílená jednotka se počítá). |
| Jednotka síť převzala, ale přístupový kód si nechala | Jednotka nebyla v režimu nastavení. Resetujte její Wi-Fi dálkovým ovladačem a zkuste to znovu. |

**Jednotka přidaná do AC Freedom mlčí.** S některým firmwarem modul přestane v místní
síti odpovídat, jakmile je jednotka přidána do aplikace. Majitelé hlásí, že pomáhá toto:
smažte jednotku v aplikaci, resetujte její modul Wi-Fi a projděte párování v aplikaci jen
do chvíle, kdy se jednotka připojí k síti Wi-Fi, bez dokončení kroku „přidat zařízení“.

Chcete-li vidět každý krok připojení při přidávání jednotky, zapněte ladicí protokol bez
restartu: v Nástrojích pro vývojáře → Akce přepněte do režimu YAML a spusťte:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Pak to zkuste znovu a podívejte se do protokolu. U již přidané jednotky totéž dělá
**Ladicí protokol (každý krok a surové rámce)** v možnostech integrace, kde se také
vypíná.

Přístupový kód modulu se do protokolu nikdy nezapisuje; MAC ano — zamaskujte ji, pokud
protokol zveřejňujete.

## Možnosti

Tlačítko „Konfigurovat“ u integrace:

| Možnost | Výchozí | Proč |
|---|---|---|
| Interval dotazování nastavení, sekundy | 30 | režim, cílová teplota a ventilátor se mění zřídka |
| Interval dotazování senzorů, sekundy | 30 | teplota a kompresor přicházejí v samostatném požadavku |
| Senzory, spínače a omezení výkonu | zapnuto | vypnutí ponechá jen entitu climate |
| Časový limit odpovědi, sekundy | 5 | zvyšte ho, pokud je jednotka daleko od přístupového bodu |
| Ladicí protokol (každý krok a surové rámce) | vypnuto | hned zapisuje do protokolu každý krok AirCore a surové rámce každého dotazu, bez configuration.yaml a bez restartu; po vypnutí je protokol jako dřív |
| Znovu nabízet funkce, které jednotka odmítla | vypnuto | objeví se, jakmile jednotka odmítla funkci, viz níže |

## Entity

Jedno zařízení na klimatizaci:

- **climate** — režimy (chlazení, topení, odvlhčování, pouze ventilátor, auto), cílová
  teplota s krokem 0,5°, rychlosti ventilátoru (auto, nízká, střední, vysoká, tichá,
  turbo), svislé lamely (kmitání, auto a pět pevných poloh) a vodorovné kmitání
  (zap./vyp.);
- **senzory** — teplota vzduchu, teplota vnitřního výměníku, výkon kompresoru, venkovní
  teplota, teplota venkovního výměníku, teplota kompresoru a pro historii také režim,
  cílová teplota, rychlost ventilátoru a obě kmitání;
- **binární senzory** — chod kompresoru, odmrazování;
- **diagnostický senzor** — kód poruchy;
- **spínače** — displej, noční režim, úsporný režim, ionizátor, samočištění, dosušení po
  vypnutí, teploměr v ovladači (iFeel), přídavné topení, omezení výkonu;
- **spínače funkcí, které má jen málo modelů** — dětský zámek, komfortní proudění,
  chlazení bez průvanu, čerstvý vzduch, detekce přítomnosti, ukazatel kvality vzduchu
  (kontrolka modelu s modulem čerstvého vzduchu, která ukazuje, jak čistý je vzduch);
  jednotka bez některé z nich ji odmítne, viz níže;
- **tlačítko** — zkontrolovat funkce;
- **číslo** — úroveň omezení výkonu.

<details>
<summary>Snímek obrazovky: stránka zařízení</summary>

![Stránka zařízení jednotky.](images/device-cs.png)

</details>

**Teploměry venkovní jednotky** mají invertorové jednotky. Jednotka, která je nemá, na
jejich místě nic neposílá a senzor zůstává prázdný. Několik minut po vypnutí jednotky se
její venkovní část odmlčí a všechny tři hodnoty zůstanou, jak byly, dokud se znovu
neozve: jednou za několik hodin, nebo když se jednotka zapne. Kompresor, který hodinu po
zastavení ukazuje třicet stupňů, je právě takový zbytek. V mrazu se venkovní část navíc
každých několik hodin probouzí, i když je jednotka vypnutá, a teplota kompresoru sama
stoupá; dvě místnosti se mohou lišit o deset stupňů, protože každý senzor drží poslední
hodnotu své jednotky.

**Úsporný režim** je tlačítko ECO na dálkovém ovladači. Jednotka ho přijme při chlazení;
při topení a v režimu pouze ventilátor spínač sama zase vypne.

**Přídavné topení** je elektrický ohřívač, který mají některé jednotky vedle tepelného
čerpadla. Jednotka ho drží zapnutý jen v režimu topení: v jakémkoli jiném režimu nebo ve
vypnutém stavu spínač sama zase vypne.

**Omezení výkonu** nedovolí kompresoru invertorové jednotky překročit zvolený podíl jeho
plného výkonu, od 30 do 100 %. Volba úrovně omezení zapne; po vypnutí omezení jednotka
úroveň zapomene. Omezená jednotka nemusí v silném mrazu nebo horku dosáhnout cílové
teploty. Ne každá invertorová jednotka ho má: z jednotek, na kterých se zkoušelo,
jednotka AUX omezení drží a jednotky Zanussi ho zahodí a spínač zase vypnou.

**Funkce bez vlastního ovládání** — stupně Fahrenheita na displeji, hodiny jednotky a
ostatní — zůstávají tak, jak je nastavil ovladač nebo aplikace: příkaz z Home Assistant
posílá bity, které zde nemají jméno, zpět beze změny.

Stránka zařízení ukazuje i verzi firmwaru modulu Wi-Fi, pokud ji modul hlásí.

### Když jednotce chybí funkce

Jednotky se liší: jedna nemá ionizátor, jiná elektrické topení, jednotka bez invertoru
nemá teploměry ve venkovní jednotce. Protokol neříká, jaké funkce jednotka má, proto
každá dostane všechny entity a AirCore je sám zužuje:

- **Funkci, která neodpovídá stavu jednotky,** nelze zapnout a Home Assistant řekne proč:
  úsporný režim jen při chlazení a ne spolu s omezením výkonu, přídavné topení jen při
  topení, noční režim jen při chlazení, odvlhčování a topení, komfortní proudění ne při
  topení a ne v automatickém režimu, chlazení bez průvanu jen při chlazení, samočištění
  jen u vypnuté jednotky, ionizátor, iFeel, dětský zámek a detekce přítomnosti jen u
  běžící a se zapnutým dětským zámkem nic kromě něj. Ukazatel kvality vzduchu funguje jen
  se zapnutým čerstvým vzduchem. Spínač zůstane, jak je. Automatizace nejprve přepne
  režim, nebo to udělá ve stejné akci.
- **Funkce, kterou jednotka nemá,** se pozná hned: po zapnutí funkce AirCore jednotku
  během několika sekund dvakrát přečte a funkce, kterou jednotka zahodila, se stane
  nedostupnou; oznámení řekne, která a na které jednotce. Pokud ji jednotka později sama
  nahlásí jako zapnutou, třeba z dálkového ovladače, je znovu nabízena; **Znovu nabízet
  funkce, které jednotka odmítla** v možnostech to vše zapomene.
- **Zkontrolovat funkce** na stránce zařízení to zjistí najednou: zapne a hned vypne
  každou funkci, která odpovídá aktuálnímu režimu, a zapamatuje si, co jednotka podrží.
  Zapnutí/vypnutí a režim zůstanou, jak jsou, takže funkci jiného režimu zkontrolujete
  dalším stiskem v tom režimu; samočištění se vynechává, protože spouští cyklus, který
  zamrazí vnitřní výměník. Jednotka při každém příkazu pípne. Funkce, kterou jednotka
  nahlásila jako zapnutou, se nikdy nepovažuje za chybějící.
- **Senzor bez teploměru** zůstává prázdný nebo ukazuje hodnotu, která se nikdy nemění.
  **Odmrazování** zůstává vypnuté u jednotky, která nikdy neodmrazuje.

<details>
<summary>Snímek obrazovky: výsledek „Zkontrolovat funkce“</summary>

![Oznámení „Zkontrolovat funkce“: které funkce jednotka má, které jí chybí a jsou nyní skryté a které se v tomto režimu nekontrolovaly.](images/check-cs.png)

</details>

Entitu, kterou vaše jednotka nevyužije, můžete na stránce zařízení zakázat. Když ji
necháte, nic nezkazí.

## Příklady

Většina pochází z automatizací, které každý den běží v domácnosti se třemi takovými
jednotkami, zkrácených na to podstatné. Názvy entit jsou zástupné: Home Assistant je
tvoří z názvu, který jste jednotce dali, takže přesné názvy najdete v seznamu entit.

### Chladit místnost, dokud v ní někdo je

Senzor přítomnosti ví lépe než rozvrh, kdy místnost potřebuje chladit. Zapněte, když
přítomnost trvá dvě minuty a v místnosti je teplo, vypněte pět minut poté, co všichni
odešli:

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

Rozhodování podle teploty samotné místnosti, ne podle počasí, zabrání dalšímu ochlazování
místnosti, ve které už je chladno.

### Nevypínat pod zátěží

Zastavení při vysokém výkonu je pro kompresor náročnější než zastavení při nízkém. Když
se místnost vyprázdní, nechte výkon nejdřív klesnout:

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

### Samočištění podle hodin kompresoru, ne podle kalendáře

Cyklus samočištění zamrazí vnitřní výměník a pak ho rozmrazí, čímž smyje prach. Je
hlučný a ochlazuje místnost a vyplatí se ho spouštět po skutečné práci — jednotka, která
v zimě jen topí, ho nepotřebuje každý měsíc. Počítejte hodiny, kdy kompresor skutečně
běžel, a cyklus spusťte za teplého odpoledne, když je jednotka vypnutá a v místnosti
nikdo není:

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

Počítat podle „jednotka je v režimu chlazení“ by bylo špatně: termostat drží jednotku v
chlazení celé hodiny se stojícím kompresorem. Senzor kompresoru ukazuje skutečnost.

### Tmavý displej a tichý ventilátor na noc

Displej jednotky svítí do tmavé ložnice a každá změna ventilátoru pípne. Na noc displej
vypněte a ventilátor přepněte na tichý, ráno zpět:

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

Zatahující se závěs nebo spínač „spíme“ je lepší spouštěč než hodiny, pokud ho máte.

### Upozornit na zamrzající výměník

Výměník, který zůstává pod nulou, znamená ucpaný filtr nebo málo chladiva:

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

### Počítat starty kompresoru za den

Kompresor opotřebovávají starty, ne doba chodu. Jednotka takové počítadlo nemá, ale dá
se snadno sestavit:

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

Stejný pomocník v režimu `time` ukáže, kolik hodin kompresor dnes běžel.

## Soukromí a síť

- **Běžný provoz je místní.** Dotazování a příkazy jdou jen mezi Home Assistant a
  jednotkou, přes místní síť nebo Bluetooth. Nic se neposílá do žádného cloudu.
- **Na cloud AUX Home se integrace obrátí jednou**, a jen pokud se sami rozhodnete
  přihlásit, když novější modul přístupový kód nevydá. E-mail a heslo jdou na server AUX
  kvůli tomuto jednomu požadavku a neukládají se. AirCore není produkt AUX: AUX může svůj
  cloud kdykoli změnit a tento způsob pak může přestat fungovat. Místní ovládání na něm
  nezávisí.
- **Bluetooth se používá ke dvěma věcem**: k nastavení jednotky a k ovládání jednotky,
  která byla přes Bluetooth přidána. Při nastavování jdou síť Wi-Fi a její heslo do
  modulu přes Bluetooth; Home Assistant neuchovává ani jedno. Modul dostane také adresy
  cloudu AUX Home, které by stejně používal.
- **Co se ukládá**: adresa, MAC a u novějšího modulu jeho přístupový kód, v konfigurační
  položce jednotky. Diagnostika vynechává adresu, MAC i přístupový kód.

Místní protokoly těchto modulů jsou slabé zámky: kdo na jednotku dosáhne přes síť, může
ji ovládat, s touto integrací i bez ní. Viz [SECURITY.md](../SECURITY.md).

## Odebrání

Nastavení → Zařízení a služby → **AirCore** → tři tečky vedle jednotky → „Odstranit“.
Entity a zařízení zmizí spolu s položkou. Jednotka sama nic neztratí: integrace na ní
neukládá žádná nastavení a nevyžaduje žádné odpárování.

Chcete-li integraci odebrat úplně, smažte `custom_components/aircore` (nebo ji odeberte v
HACS či Marketplace) a restartujte Home Assistant.

## Známá omezení

**Časovače** nejsou k dispozici. Rámec nastavení sice nese časovač dálkového ovladače —
jeho hodiny a minuty a bit, který ho aktivuje —, ale jeho posílání zpět by ho s každým
příkazem znovu aktivovalo, a proto ho AirCore do toho, co zapisuje, nezahrnuje.

**iFeel** lze zapnout a vypnout, ale předávat jednotce hodnoty vlastního senzoru nejde —
protokol nemá příkaz pro zápis vnější teploty. Se zapnutým iFeel bere jednotka teplotu z
dálkového ovladače.

**Hodnoty nad rámec toho, čeho daná část může dosáhnout** (výměník nad 80 °C, venkovní
vzduch nad 70 °C, kompresor nad 95 °C) se zahazují: občas jednotka pošle poškozený
paket, ve kterém několik hodnot naráz vyskočí a o sekundu později se vrátí. Meze jsou
schválně štědré: topení dostane výměník přes padesát stupňů a zdola se nic neořezává,
protože zamrzající výměník opravdu klesá pod nulu.

**Vodorovné lamely** mají jen dva stavy — kmitají, nebo ne. Mezipolohy se nehlásí, přestože
je dálkový ovladač dokáže zastavit kdekoli.

**Verze firmwaru** se u novějších modulů nezobrazuje: nemají požadavek, který by ji
vracel.

**Spotřeba energie**, kterou ukazují aplikace výrobců, je statistika z cloudu; jednotka ji
přes místní síť nehlásí.

**Pole kompresoru** se čtou z rozložení bajtů, které se mezi značkami může lišit. Hodnota,
která odporuje stavu jednotky, se zahodí, místo aby se ukázala jako věrohodné, ale chybné
číslo: kompresor hlášený jako běžící, když je jednotka vypnutá, se ukáže jako zastavený,
a hodnota teploměru nad rámec toho, čeho daná část může dosáhnout, nechá svůj senzor
prázdný.

## Jak to funguje

Starší modul mluví klasickým protokolem Broadlink přes port UDP 80. Novější moduly nesou
stejné požadavky do jednotky přes port TCP 12416, v relacích s klíčem odvozeným z
přístupového kódu modulu a jeho MAC, a svou síť Wi-Fi dostávají během nastavení přes
Bluetooth. Rámce, klíče a zpráva nastavení jsou popsány v
[docs/PROTOCOL.md](PROTOCOL.md).

## Nahlášení jednotky, přispívání

Jednotka, která funguje, jednotka, která nefunguje, nápad —
[formuláře issue](https://github.com/maxmirazh33/aircore/issues/new/choose) se ptají na
to, co pomůže. Jak připravit testy, překlady a všechno ostatní, najdete v
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Licence

MIT

AirCore je nezávislý projekt, který nevytváří, neschvaluje ani nepodporuje Broadlink, AUX
ani výrobci jednotek. Jejich názvy slouží jen k tomu, aby bylo jasné, s jakými zařízeními
a aplikacemi funguje.
