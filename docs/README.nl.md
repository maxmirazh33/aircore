![Lokale bediening van Broadlink-airco's met de app AC Freedom of AUX Home in Home Assistant](images/banner-nl.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · **Nederlands** · [Italiano](README.it.md) · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore praat rechtstreeks met de airco, via je eigen netwerk: de originele
Broadlink-wifimodule van het apparaat antwoordt Home Assistant zelf. Geen cloud van de
fabrikant, geen account, geen MQTT-broker, geen bridge, niets te flashen of te solderen.

- **Werkt zonder internet.** Als de cloud van de fabrikant plat ligt, traag is of voorgoed
  verdwijnt, of als het internet weg is, doet het apparaat nog steeds wat Home Assistant
  zegt.
- **Snel.** Een opdracht gaat direct naar het apparaat, niet heen en terug via een server
  in het buitenland, en de status komt van het apparaat zelf.
- **Niets verlaat het huis.** Je temperaturen, je schema en wanneer je thuis bent, worden
  naar niemand gestuurd.
- **De originele hardware blijft zoals hij is.** Geen printplaat te kopen, geen firmware te
  vervangen; de app van de fabrikant kan gewoon naast AirCore blijven werken.
- **In 12 talen.** De interface in Home Assistant is erin vertaald, en deze README ook.

Het ondersteunt apparaten van AUX en de vele merken die op AUX-hardware zijn gebouwd.

<details>
<summary>Schermafbeelding: een apparaat verwarmt een slaapkamer</summary>

![Een apparaat verwarmt een slaapkamer: echte metingen van één winterse middag, met de compressor die start, op vol vermogen draait en tot rust komt.](images/dashboard-nl.png)

</details>

- [Werkt mijn apparaat?](#werkt-mijn-apparaat)
- [Wat het naast de instellingen uitleest](#wat-het-naast-de-instellingen-uitleest)
- [Installatie](#installatie)
- [Een apparaat toevoegen](#een-apparaat-toevoegen)
- [Als een apparaat niet kan worden toegevoegd](#als-een-apparaat-niet-kan-worden-toegevoegd)
- [Opties](#opties)
- [Entiteiten](#entiteiten)
- [Voorbeelden](#voorbeelden)
- [Privacy en netwerk](#privacy-en-netwerk)
- [Verwijderen](#verwijderen)
- [Bekende beperkingen](#bekende-beperkingen)
- [Hoe het werkt](#hoe-het-werkt)
- [Een apparaat melden, bijdragen](#een-apparaat-melden-bijdragen)

## Werkt mijn apparaat?

**Als het apparaat via de app AC Freedom wordt bediend, dan waarschijnlijk wel.** De naam
op het voorpaneel zegt weinig: veel merken verkopen apparaten die AUX maakt, met dezelfde
elektronica en dezelfde wifimodule. De integratie heeft in het dagelijks gebruik de app en
het account ervan niet nodig. De apparaten waarop hij is geschreven, blijven toegevoegd aan
AC Freedom en werken in beide.

**Apparaten die in de app AUX Home zijn ingesteld**, de andere app van het merk, met een
eigen cloud, worden ook ondersteund; inloggen bij AUX Home en het instellen via
Bluetooth hebben al op echte apparaten gewerkt, en een eigenaar bedient twee apparaten
met firmware 62018 via Bluetooth. Heb je zo'n apparaat, laat dan in een
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) weten of het werkt of
niet: pas door de melding van een eigenaar geldt het als bevestigd.

**Gemeld als werkend via het lokale netwerk:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Verkocht met AC Freedom of AUX Home**, volgens de handleidingen van de fabrikanten of
meldingen van eigenaren: ANDE, Argo, TECO, York.

**Gebouwd op dezelfde elektronica** – zo'n apparaat past als het met de originele
wifimodule en een van de twee apps komt: Abion, AC Electric, Almacom, Arielli, Baxi,
Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux,
Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu,
Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima,
Neoline, One Air, Osaka, Pioneer (vóór 2016), Quadro, Roda, Rovex, Royal Clima, RVX,
Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard,
Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Welke wifimodule het apparaat heeft

Ze zijn allemaal gemaakt door Broadlink, en de integratie onderscheidt ze zelf. Merk noch
model verraadt welke module een apparaat heeft – hetzelfde model is met verschillende
verkocht. Het firmwarenummer in de app verraadt het wel:

| Module | Firmware in de app | Naam in de router |
|---|---|---|
| ouder, klassiek Broadlink-protocol (type `0x4E2A`; andere types [experimenteel](#experimentele-ondersteuning)) | 10xxx | — |
| nieuwer, AUX-firmware, ingesteld in AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| nieuwer, ingesteld in AUX Home | bijvoorbeeld 71xxx | `AUX_SMT-xx-xx-xx` |

De nieuwere modules zijn aangetroffen in apparaten van ANDE, Argo, AUX, Centek, Rcool,
Rinnai, Tornado en York die sinds ongeveer 2020 zijn gemaakt.

### Experimentele ondersteuning

Een oudere module meldt zijn Broadlink-type, en AC Freedom kent meer airco's dan type
`0x4E2A`: multisplit- en VRF-systemen, apparaten met stappen van 0,5°, apparaten zonder
automatische modus of met meer ventilatorsnelheden (types `0x62C0`, `0xAF7F`, `0xAF82`,
`0x621F`, `0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore accepteert ze
**experimenteel**: ze worden gevonden en toegevoegd zoals elk apparaat en op dezelfde
manier gedecodeerd, maar geen enkele is al op een echt apparaat bevestigd. Op de
apparaatpagina van zo'n apparaat staat ‘Air conditioner (type 0x…, experimental)’. Of het
werkt of niet, laat het weten in een
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) met het merk en het
model: pas door de melding van een eigenaar geldt een type als ondersteund.

**Warmtepompen, luchtontvochtigers en mobiele airco's** worden nog niet gedecodeerd. Zo'n
apparaat via zijn adres toevoegen helpt toch: het formulier zegt dat het type nog niet
wordt ondersteund, en het logboek van Home Assistant krijgt één waarschuwing, beginnend met
`AirCore: device type`, met wat het apparaat antwoordde. Open een issue
[‘Another device’](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
met die regel en het model, en de ondersteuning wordt samen met jou gebouwd.

**Airco's van de app Intelligent AC** (TCL, Hyundai en andere) spreken een andere taal via
hetzelfde soort module en worden ook nog niet gedecodeerd; als je er een via zijn adres
toevoegt, wordt de status op dezelfde manier in het logboek geschreven. Een module die in
de app gekoppeld is, kan vergrendeld zijn en zijn status achterhouden; de regel zegt dat
dan, en een issue helpt toch.

### Wat niet geschikt is

- **Warmtepompen** die water verwarmen: AC Freedom bedient ze ook, maar het is een ander
  soort apparaat en ze worden nog niet gedecodeerd; hoe je kunt helpen staat bij
  [Experimentele ondersteuning](#experimentele-ondersteuning).
- **Kentatsu KSGMA26HFAN1 en Royal Clima RCI-PF40HN**: die spreken een ander protocol.

Ontbreekt je merk, of werkte een genoemd merk niet? Open dan een
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) met het merk, het model
en het firmwarenummer: de lijst wordt bijgehouden op basis van zulke meldingen.

## Wat het naast de instellingen uitleest

Naast modus, temperatuur en ventilator meldt de integratie de toestand van het
koelcircuit:

- **of de compressor echt draait** – niet ‘staat het apparaat aan’;
- **compressorvermogen** in procenten;
- **temperatuur van de binnenwarmtewisselaar, van de buitenwarmtewisselaar en van de
  compressor**;
- **buitentemperatuur**, van de thermometer van de buitenunit;
- **ontdooien** – de pauze in het verwarmen terwijl de buitenunit zijn ijs laat smelten;
- **storingscode** – de code die het apparaat meldt als er iets mis is, 0 zolang alles in
  orde is.

Zo worden echte compressorstarts zichtbaar. Juist de starts verslijten het apparaat en
drijven het stroomverbruik op, terwijl je er op basis van alleen de luchttemperatuur
slechts naar kunt raden.

Modus, ingestelde temperatuur, ventilatorsnelheid en beide zwenkfuncties zijn ook als
sensoren naast de climate-entiteit beschikbaar, omdat Home Assistant voor
climate-attributen behalve de temperatuur geen geschiedenis tekent.

<!-- ha-marketplace:exclude-start -->
## Installatie

**Home Assistant 2026.11 en nieuwer:** open Instellingen → Marketplace, zoek **AirCore**
en installeer het.

**Oudere versies:** zoek **AirCore** in HACS, installeer de integratie en herstart Home
Assistant.

De knop opent de juiste van de twee:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Handmatig:** kopieer `custom_components/aircore` naar de map `custom_components` van je
configuratie en herstart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Een apparaat toevoegen

Instellingen → Apparaten en diensten → Integratie toevoegen → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

De formulieren en de namen van de entiteiten volgen de taal van Home Assistant en bestaan
in 12 talen: Engels, Russisch, Spaans, Duits, Frans, Nederlands, Italiaans, Pools,
Portugees (Brazilië), Turks, Tsjechisch en Chinees (vereenvoudigd).

### Een apparaat in je netwerk

Apparaten worden automatisch op het netwerk gevonden: kies het jouwe uit de lijst en geef
het een naam. Blijft een apparaat stil (ander subnet, router die broadcasts filtert), voer
dan het adres handmatig in: een verzoek dat op één adres is gericht komt erdoor, en het
MAC-adres wordt van het apparaat zelf gelezen.

<details>
<summary>Schermafbeelding: een apparaat toevoegen</summary>

![Het formulier voor toevoegen toont de apparaten die op het netwerk zijn gevonden; een apparaat dat ontbreekt, voeg je toe via zijn adres.](images/add-nl.png)

</details>

Is er eenmaal één apparaat toegevoegd, dan hebben de andere het dialoogvenster niet nodig.
Bij elke start doorzoekt de integratie het netwerk en zet de gevonden apparaten onder
**Ontdekt** op de pagina Apparaten en diensten, waar elk alleen nog een naam nodig heeft.
Een apparaat dat net met het wifinetwerk is verbonden, verschijnt daar ook, net als een
apparaat dat van de router een ander adres heeft gekregen – het wordt herkend aan zijn MAC
en het nieuwe adres wordt opgeslagen.

### De toegangscode van een nieuwere module

Een nieuwere module beveiligt zijn verbinding met een toegangscode en geeft die toegangscode
maar één keer af: firmware 52xxx na elke keer dat de stroom aangaat, latere firmware alleen
terwijl de module wordt ingesteld. De integratie neemt hem aan wanneer het apparaat wordt
toegevoegd en bewaart hem. Een apparaat dat in AC Freedom is ingesteld, kan meestal meteen
worden toegevoegd: volgens de melding van een eigenaar bereikt de app het apparaat via de
cloud en laat hij de toegangscode met rust.

Een module die zijn toegangscode achterhoudt, heeft hem al afgegeven, waarschijnlijk aan de
app waarmee hij is ingesteld. Het formulier biedt dan twee mogelijkheden:

- **Inloggen bij AUX Home en hem daar ophalen** – de integratie logt één keer in, vindt het
  apparaat aan zijn MAC en haalt de toegangscode op die de AUX Home-cloud ervoor bewaart.
  Het e-mailadres en het wachtwoord worden alleen voor dat ene verzoek gebruikt en niet
  opgeslagen; daarna wordt het apparaat lokaal bereikt. Een AUX Home-account blijft op één
  apparaat tegelijk ingelogd, dus de app op je telefoon wordt uitgelogd en je moet daar
  opnieuw inloggen.
- **Toegangscode invoeren** – tien tekens, zoals de AUX Home-cloud hem vermeldt, of twintig
  hexadecimale cijfers.

Met firmware 52xxx werkt het ook om de stroom van het apparaat een minuut te onderbreken en
het opnieuw toe te voegen.

Een module die op geen enkele manier hierboven antwoordt, is nog steeds via Bluetooth te
bereiken. Een module die aan de AUX Home-app gebonden is, aanvaardt daar een sessie van
wie dan ook — de sleutel van de sessie wordt door de firmware bewaakt, niet door een
geheim — en geeft de bediening vrij voor de toegangscode die AUX Home vermeldt. Wanneer
de code over het netwerk geen sessie opent en de module in zicht is van de Bluetooth van
Home Assistant, wordt het apparaat via Bluetooth toegevoegd: vanaf dan wordt het
uitgelezen over een Bluetooth-verbinding die tussen twee uitleesbeurten open blijft, en
heeft de invoer nodig dat de module via Bluetooth zichtbaar is wanneer Home Assistant
start. In een Home Assistant zonder eigen Bluetooth doet een ESP32 als Bluetooth-proxy
bij het apparaat dat. Met firmware 62018 werken langs deze weg volgens de melding van
een eigenaar zowel de status als de opdrachten; of het bij jouw apparaat werkt of niet,
zeg het in een [issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Een apparaat dat nog niet op wifi zit: via Bluetooth

Een nieuwere module met Bluetooth (firmware 62xxx en de modules van AUX Home) kan door Home
Assistant zelf worden ingesteld, zonder app van de fabrikant:

1. Zet het apparaat met de afstandsbediening in de wifi-instelmodus, zoals de app van de
   fabrikant vraagt bij het toevoegen van een apparaat.
2. Home Assistant ontvangt het via zijn Bluetooth-adapter of een Bluetooth-proxy en biedt
   het aan onder **Ontdekt** – of kies het in de lijst van het formulier, gemarkeerd met
   ‘Bluetooth: nog niet op wifi’.
3. Voer een naam, het 2,4 GHz-netwerk en het wachtwoord ervan in.

De module antwoordt met zijn toegangscode, verbindt met het netwerk, en de integratie voegt
hem toe zodra hij daar verschijnt – of vraagt om zijn adres als Home Assistant hem achter
een router niet vindt. De module blijft vrij van elk account van de fabrikant en kan later
alsnog aan de app AUX Home worden toegevoegd. Sommige firmware geeft de module een nieuwe
toegangscode wanneer de app hem instelt; AirCore vraagt de module er dan om, en als de app
hem als eerste heeft opgehaald, wordt het apparaat opnieuw toegevoegd met **Inloggen bij
AUX Home en hem daar ophalen**.

De instelling via Bluetooth heeft al gewerkt op een module met firmware 62018: die nam
het netwerk aan en gaf zijn toegangscode af. Of het bij jouw apparaat werkt of niet, zeg
het in een [issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Achter een router

Als Home Assistant een apparaat via een router bereikt (een ander VLAN of subnet), moet de
poort van de module in beide richtingen worden doorgelaten: UDP 80 voor de oudere module,
TCP 12416 voor de nieuwere. Voor een nieuwere module wordt ook het MAC-adres gevraagd: de
verbinding wordt ermee beveiligd, en over een router heen verraadt niets het. De
clientlijst van de router laat het zien.

Niets vindt zo'n apparaat terug als zijn adres verandert. Open de drie puntjes ernaast op
de pagina van de integratie, kies **Herconfigureren** en voer het nieuwe adres in: het
formulier controleert of daar hetzelfde apparaat antwoordt.

## Als een apparaat niet kan worden toegevoegd

| Wat het formulier zegt | Wat het betekent en wat je doet |
|---|---|
| Apparaat reageert niet | Niets antwoordde op het verzoek. UDP-poort 80 (oudere module) of TCP-poort 12416 (nieuwere) moet tussen het apparaat en Home Assistant worden doorgelaten; een geslaagde ping bewijst dat niet. |
| …wordt nog niet ondersteund | Er antwoordde een Broadlink-apparaat, maar AirCore kan het type nog niet decoderen. Wat het antwoordde staat in het logboek, in een waarschuwing die begint met `AirCore: device type`: open een issue [‘Another device’](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) met die regel en het model. |
| De module weigert lokale bediening: hij is vergrendeld in de app van de fabrikant | De app waarmee het apparaat is ingesteld heeft de module vergrendeld, die daarna niemand anders meer binnenlaat. Voeg het apparaat opnieuw toe in AC Freedom en stop de installatie zodra het met het netwerk is verbonden, voordat de app om een ruimte vraagt; of hef de vergrendeling op in de BroadLink-app (open het apparaat, … rechtsboven, «Lock device»). |
| …liet de integratie het apparaat niet uitlezen | Een nieuwere module nam de verbinding aan en antwoordde daarna niets. Als je het MAC-adres hebt ingevoerd, controleer het; open anders een issue met het debuglogboek. |
| De module heeft deze toegangscode niet geaccepteerd | De ingevoerde toegangscode is niet die van de module: controleer hem en probeer het opnieuw. |
| De module heeft de toegangscode uit de AUX Home-cloud niet geaccepteerd · Het apparaat heeft de toegangscode die het zelf via Bluetooth afgaf niet geaccepteerd | De module weigerde een toegangscode die hij zou moeten kennen: open een issue met het debuglogboek. |
| AUX Home heeft het e-mailadres of het wachtwoord geweigerd | Controleer ze: het zijn dezelfde waarmee je inlogt in de AUX Home-app. AirCore zoekt het account op alle regionale servers; het land bepaalt alleen welke als eerste wordt gevraagd. |
| AUX Home heeft het aanmelden geweigerd: … | Het formulier toont de reden die de server gaf. Een account dat met een telefoonnummer, Google of Facebook is aangemaakt, heeft eerst een wachtwoord nodig dat in de AUX Home-app is ingesteld; meld je na mislukte pogingen één keer aan in de app en probeer het daarna opnieuw. |
| Dit account heeft geen airco met dit MAC-adres | Log in met het account waaraan het apparaat is toegevoegd (een gedeeld apparaat telt ook). |
| Het apparaat heeft het netwerk overgenomen, maar zijn toegangscode niet afgegeven | Het apparaat stond niet in de instelmodus. Reset de wifi met de afstandsbediening en probeer het opnieuw. |

**Een apparaat dat aan AC Freedom is toegevoegd, blijft stil.** Bij sommige firmware
antwoordt de module niet meer op het lokale netwerk zodra het apparaat aan de app is
toegevoegd. Eigenaren melden dat dit helpt: verwijder het apparaat in de app, reset de
wifimodule en doorloop het koppelen in de app alleen tot het apparaat met het wifinetwerk
verbonden is, zonder de stap ‘apparaat toevoegen’ af te ronden.

Om elke stap van de verbinding te zien terwijl een apparaat wordt toegevoegd, zet je het
foutopsporingslogboek aan zonder herstart: ga in Ontwikkelhulpmiddelen → Acties naar de
YAML-modus en voer uit:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Probeer het daarna opnieuw en bekijk het logboek. Voor een apparaat dat al is toegevoegd
doet **Foutopsporingslogboek (elke stap en de ruwe frames)** in de opties van de
integratie hetzelfde en zet het daar ook weer uit.

De toegangscode van de module wordt nooit in het logboek geschreven; het MAC-adres wel,
maskeer het als je het logboek deelt.

## Opties

De knop ‘Configureren’ van de integratie:

| Optie | Standaard | Waarom |
|---|---|---|
| Interval voor uitlezen instellingen, seconden | 30 | modus, doel en ventilator veranderen zelden |
| Interval voor uitlezen sensoren, seconden | 30 | temperatuur en compressor komen in een apart verzoek |
| Sensoren, schakelaars en vermogensbegrenzing | aan | uit laat alleen de climate-entiteit over |
| Time-out voor antwoord, seconden | 5 | verhoog dit als het apparaat ver van het access point staat |
| Foutopsporingslogboek (elke stap en de ruwe frames) | uit | schrijft elke stap van AirCore en de ruwe frames van elke uitlezing meteen naar het logboek, zonder configuration.yaml of herstart; uitgeschakeld is het logboek weer zoals voorheen |
| Geweigerde functies opnieuw aanbieden | uit | verschijnt zodra het apparaat een functie heeft geweigerd, zie hieronder |

## Entiteiten

Eén apparaat per airco:

- **climate** – modi (koelen, verwarmen, drogen, alleen ventilator, auto), doeltemperatuur
  in stappen van 0,5°, ventilatorsnelheden (auto, laag, gemiddeld, hoog, stil, turbo),
  verticale lamellen (zwenken, auto en vijf vaste standen) en horizontaal zwenken
  (aan/uit);
- **sensoren** – luchttemperatuur, temperatuur binnenwarmtewisselaar, compressorvermogen,
  buitentemperatuur, temperatuur buitenwarmtewisselaar, compressortemperatuur, en modus,
  doeltemperatuur, ventilatorsnelheid en beide zwenkfuncties voor de geschiedenis;
- **binaire sensoren** – compressor draait, ontdooien;
- **diagnosesensor** – storingscode;
- **schakelaars** – display, slaapmodus, spaarstand, ionisator, zelfreiniging, drogen na
  uitschakelen, thermometer in afstandsbediening (iFeel), bijverwarming,
  vermogensbegrenzing;
- **schakelaars voor functies die weinig modellen hebben** – kinderslot, comfortabele
  luchtstroom, koelen zonder tocht, verse lucht, aanwezigheidsdetectie,
  luchtkwaliteitsindicator (het lampje van een model met een verseluchtmodule dat laat
  zien hoe schoon de lucht is); een apparaat zonder een ervan weigert die, zie hieronder;
- **knop** – functies controleren;
- **getal** – niveau vermogensbegrenzing.

<details>
<summary>Schermafbeelding: de apparaatpagina</summary>

![De apparaatpagina van een apparaat.](images/device-nl.png)

</details>

**De thermometers van de buitenunit** komen voor bij inverterapparaten. Een apparaat dat
ze niet heeft, stuurt er niets voor in de plaats, en de sensor blijft leeg. Een paar
minuten nadat het apparaat is uitgeschakeld wordt de buitenunit stil, en alle drie de
waarden blijven zoals ze waren tot hij weer iets meldt: eens in de paar uur, of wanneer
het apparaat wordt ingeschakeld. Een compressor die een uur na het stoppen dertig graden
aangeeft, is zo'n overblijfsel. Bij kou wordt de buitenunit bovendien om de paar uur
wakker terwijl het apparaat uit staat, en de compressortemperatuur stijgt vanzelf; twee
kamers kunnen tien graden verschillen omdat elke sensor de laatste waarde van zijn eigen
apparaat vasthoudt.

**Spaarstand** is de ECO-knop van de afstandsbediening. Het apparaat accepteert hem bij
koelen; bij verwarmen en in de ventilatormodus zet het de schakelaar vanzelf weer uit.

**Bijverwarming** is het elektrische verwarmingselement dat sommige apparaten naast de
warmtepomp hebben. Het apparaat houdt het alleen in de verwarmingsmodus aan: in elke andere
modus, of uitgeschakeld, zet het de schakelaar vanzelf weer uit.

**Vermogensbegrenzing** houdt de compressor van een inverterapparaat onder het gekozen deel
van zijn volle vermogen, van 30 tot 100 %. Een niveau kiezen schakelt de begrenzing in; het
apparaat vergeet het niveau zodra de begrenzing wordt uitgeschakeld. Een begrensd apparaat
haalt bij strenge vorst of hitte mogelijk de ingestelde temperatuur niet. Niet elk
inverterapparaat heeft het: van de apparaten waarop het is geprobeerd, houdt een AUX-apparaat
de begrenzing vast, en apparaten van Zanussi laten hem vallen en zetten de schakelaar weer
uit.

**Functies zonder eigen bediening** – graden Fahrenheit op het display, de klok van het
apparaat en de rest – blijven zoals de afstandsbediening of de app ze instelde: een
opdracht uit Home Assistant stuurt de bits die hier geen naam hebben ongewijzigd terug.

De apparaatpagina toont ook de firmwareversie van de wifimodule, als de module die meldt.

### Als een apparaat een functie mist

Apparaten verschillen: het ene heeft geen ionisator, het andere geen elektrisch
verwarmingselement, een apparaat zonder inverter heeft geen thermometers in de
buitenunit. Het protocol vertelt niet welke functies een apparaat heeft, dus elk
apparaat krijgt alle entiteiten en AirCore beperkt ze zelf:

- **Een functie die niet bij de toestand van het apparaat past** kan niet aan, en Home
  Assistant zegt waarom: de spaarstand alleen bij koelen en niet samen met de
  vermogensbegrenzing, de bijverwarming alleen bij verwarmen, de slaapmodus alleen bij
  koelen, ontvochtigen en verwarmen, comfortabele luchtstroom niet bij verwarmen en niet
  in de automodus, koelen zonder tocht alleen bij koelen, zelfreiniging alleen als het
  apparaat uit staat, de ionisator, iFeel, het kinderslot en aanwezigheidsdetectie alleen
  als het draait en, met het kinderslot aan, niets dan het slot zelf. De
  luchtkwaliteitsindicator werkt alleen als verse lucht aan staat. De schakelaar blijft
  zoals hij is. Een automatisering schakelt eerst de modus om, of doet dat in dezelfde
  actie.
- **Een functie die het apparaat mist** komt meteen aan het licht: nadat een functie is
  aangezet, leest AirCore het apparaat binnen enkele seconden twee keer terug, en een
  functie die het apparaat heeft laten vallen wordt niet beschikbaar, met een melding die
  zegt welke en op welk apparaat. Meldt het apparaat haar later zelf als aan, bijvoorbeeld
  ingesteld met de afstandsbediening, dan wordt ze weer aangeboden; **Geweigerde functies
  opnieuw aanbieden** in de opties vergeet dit allemaal.
- **Functies controleren** op de apparaatpagina zoekt dit in één keer uit: het zet elke
  functie die bij de huidige modus past aan en meteen weer uit en onthoudt wat het
  apparaat vasthoudt. Aan/uit en modus blijven zoals ze zijn, dus een functie van een
  andere modus controleer je door in die modus nog eens te drukken; zelfreiniging blijft
  buiten beschouwing, omdat die een cyclus start die de binnenwarmtewisselaar laat
  bevriezen. Het apparaat piept bij elke opdracht. Een functie die het apparaat als aan
  heeft gemeld, geldt nooit als ontbrekend.
- **Een sensor zonder thermometer erachter** blijft leeg of toont een waarde die nooit
  verandert. **Ontdooien** blijft uit bij een apparaat dat nooit ontdooit.

<details>
<summary>Schermafbeelding: het resultaat van ‘Functies controleren’</summary>

![De melding van ‘Functies controleren’: welke functies het apparaat heeft, welke ontbreken en nu verborgen zijn, en welke in deze modus niet zijn gecontroleerd.](images/check-nl.png)

</details>

Een entiteit waar je apparaat niets aan heeft, kun je op de apparaatpagina uitschakelen.
Laat je hem staan, dan kan dat geen kwaad.

## Voorbeelden

De meeste komen uit automatiseringen die elke dag draaien in een huis met drie van zulke
apparaten, ingekort tot de kern. De entiteitsnamen zijn voorbeelden: Home Assistant maakt
ze op basis van de naam die je het apparaat gaf, dus zoek de precieze namen op in de lijst
met entiteiten.

### De kamer koelen zolang er iemand is

Een aanwezigheidssensor weet beter dan een schema wanneer een kamer koeling nodig heeft.
Inschakelen als de aanwezigheid twee minuten aanhoudt en het warm is in de kamer,
uitschakelen vijf minuten nadat iedereen is vertrokken:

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

Beslissen op basis van de temperatuur van de kamer zelf, niet van het weer, voorkomt dat
een kamer die al koel is nog verder wordt afgekoeld.

### Niet uitschakelen onder belasting

Stoppen bij een hoog vermogen is zwaarder voor de compressor dan stoppen bij een laag
vermogen. Als de kamer leeg raakt, laat het vermogen dan eerst dalen:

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

### Zelfreiniging op compressoruren, niet op de kalender

De zelfreinigingscyclus laat de binnenwarmtewisselaar bevriezen en weer ontdooien, waarbij
het stof wordt weggespoeld. Hij is luid en koelt de kamer af, en het loont om hem na echt
werk te draaien – in de winter heeft een apparaat dat alleen verwarmt hem niet elke maand
nodig. Tel de uren dat de compressor echt heeft gedraaid en start de cyclus op een warme
middag, als het apparaat uit staat en de kamer leeg is:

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

Tellen op ‘het apparaat staat in de koelmodus’ zou fout zijn: een thermostaat houdt een
apparaat urenlang in de koelmodus terwijl de compressor stilstaat. De compressorsensor laat
zien wat er echt gebeurt.

### Een donker display en een stille ventilator voor de nacht

Het display van het apparaat verlicht een donkere slaapkamer, en elke wijziging van de
ventilator piept. Zet 's nachts het display uit en de ventilator op stil, en 's ochtends
weer terug:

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

Een gordijn dat dichtgaat of een schakelaar ‘slapen’ is een betere trigger dan de klok, als
je die hebt.

### Waarschuwen voor een bevriezende warmtewisselaar

Een warmtewisselaar die onder nul blijft, wijst op een verstopt filter of te weinig
koelmiddel:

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

### Compressorstarts per dag tellen

Starts, niet de draaitijd, verslijten de compressor. Het apparaat heeft zo'n teller niet,
maar hij is makkelijk samen te stellen:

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

Dezelfde helper in de modus `time` laat zien hoeveel uur de compressor vandaag heeft
gedraaid.

## Privacy en netwerk

- **Het dagelijks gebruik is lokaal.** Uitlezen en opdrachten gaan alleen tussen Home
  Assistant en het apparaat, via het lokale netwerk of Bluetooth. Er wordt niets naar
  een cloud gestuurd.
- **De AUX Home-cloud wordt één keer geraadpleegd**, en alleen als je ervoor kiest om in te
  loggen wanneer een nieuwere module zijn toegangscode achterhoudt. Het e-mailadres en het
  wachtwoord gaan voor dat ene verzoek naar de server van AUX en worden niet opgeslagen.
  AirCore is geen product van AUX: AUX kan zijn cloud op elk moment wijzigen, en deze
  weg kan dan ophouden te werken. De lokale bediening hangt er niet van af.
- **Bluetooth wordt voor twee dingen gebruikt**: om een apparaat in te stellen en om een
  apparaat te bedienen dat via Bluetooth is toegevoegd. Bij het instellen gaan het
  wifinetwerk en het wachtwoord ervan via Bluetooth naar de module; Home Assistant
  bewaart geen van beide. De module krijgt ook de adressen van de AUX Home-cloud die hij
  toch al zou gebruiken.
- **Wat wordt opgeslagen**: het adres, het MAC-adres en, voor een nieuwere module, de
  toegangscode, in de configuratie-invoer van het apparaat. De diagnose laat het adres, het
  MAC-adres en de toegangscode weg.

De lokale protocollen van deze modules zijn zwakke sloten: wie een apparaat via het netwerk
kan bereiken, kan het bedienen, met of zonder deze integratie. Zie
[SECURITY.md](../SECURITY.md).

## Verwijderen

Instellingen → Apparaten en diensten → **AirCore** → drie puntjes naast het apparaat →
‘Verwijderen’. Entiteiten en het apparaat verdwijnen samen met de invoer. Het apparaat zelf
verliest niets: de integratie slaat er geen instellingen op en vereist geen ontkoppeling.

Om de integratie helemaal te verwijderen, verwijder je `custom_components/aircore` (of
verwijder je hem in HACS of de Marketplace) en herstart je Home Assistant.

## Bekende beperkingen

**Timers** worden niet aangeboden. Het instellingenframe bevat wel de timer van de
afstandsbediening – de uren, de minuten en een bit dat hem activeert –, maar hem terugsturen
zou hem bij elke opdracht opnieuw activeren, dus AirCore laat hem weg uit wat het schrijft.

**iFeel** kan aan- en uitgezet worden, maar het apparaat de waarden van je eigen sensor
geven is onmogelijk – het protocol heeft geen opdracht om een externe temperatuur te
schrijven. Met iFeel aan neemt het apparaat de temperatuur van zijn afstandsbediening.

**Waarden boven wat het onderdeel kan bereiken** (een warmtewisselaar boven 80 °C,
buitenlucht boven 70 °C, een compressor boven 95 °C) worden genegeerd: af en toe stuurt het
apparaat een beschadigd pakket waarin meerdere waarden tegelijk verspringen en een seconde
later terugkeren. De grenzen zijn met opzet ruim: bij verwarmen komt een warmtewisselaar
boven de vijftig, en aan de onderkant wordt niets afgekapt, omdat een bevriezende
warmtewisselaar echt onder nul gaat.

**Horizontale lamellen** hebben maar twee toestanden – zwenken of niet. Tussenstanden worden
niet gemeld, ook al kan de afstandsbediening ze overal stoppen.

**De firmwareversie** wordt niet getoond voor de nieuwere modules: ze hebben geen verzoek
dat hem teruggeeft.

**Het energieverbruik** dat de apps van de fabrikant tonen, is een statistiek van de cloud;
het apparaat meldt het niet via het lokale netwerk.

**Compressorvelden** worden gelezen uit een byte-indeling die per merk kan verschillen. Een
waarde die in strijd is met de toestand van het apparaat wordt genegeerd in plaats van als
aannemelijk maar fout getal getoond: een compressor die als draaiend wordt gemeld terwijl
het apparaat uit staat, wordt als gestopt getoond, en een thermometerwaarde boven wat het
onderdeel kan bereiken laat de sensor leeg.

## Hoe het werkt

De oudere module spreekt het klassieke Broadlink-protocol via UDP-poort 80. De nieuwere
modules brengen dezelfde verzoeken naar het apparaat via TCP-poort 12416, in sessies die
beveiligd zijn met de toegangscode van de module en zijn MAC, en krijgen hun wifinetwerk via
Bluetooth terwijl ze worden ingesteld. Frames, sleutels en het instelbericht staan
beschreven in [docs/PROTOCOL.md](PROTOCOL.md).

## Een apparaat melden, bijdragen

Een apparaat dat werkt, een dat niet werkt, een idee – de
[issueformulieren](https://github.com/maxmirazh33/aircore/issues/new/choose) vragen naar
wat helpt. Hoe je de tests, de vertalingen en de rest opzet, staat in
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Licentie

MIT

AirCore is een onafhankelijk project, niet gemaakt, goedgekeurd of ondersteund door
Broadlink, AUX of de fabrikanten van de apparaten. Hun namen worden alleen gebruikt om te
zeggen met welke apparaten en apps het werkt.
