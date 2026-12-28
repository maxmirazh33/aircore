![Lokale Steuerung von Broadlink-Klimaanlagen mit der App AC Freedom oder AUX Home in Home Assistant](images/banner-de.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · **Deutsch** · [Français](README.fr.md) · [Nederlands](README.nl.md) · [Italiano](README.it.md) · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore spricht direkt mit der Klimaanlage, über dein eigenes Netzwerk: Das werkseitige
Broadlink-WLAN-Modul des Geräts antwortet Home Assistant selbst. Keine Hersteller-Cloud,
kein Konto, kein MQTT-Broker, keine Bridge, nichts zu flashen oder zu löten.

- **Funktioniert ohne Internet.** Wenn die Cloud des Herstellers ausfällt, langsam ist
  oder für immer abgeschaltet wird, oder das Internet weg ist, macht das Gerät trotzdem,
  was Home Assistant ihm sagt.
- **Schnell.** Ein Befehl geht direkt an das Gerät statt über einen Server im Ausland und
  zurück, und der Zustand kommt vom Gerät selbst.
- **Nichts verlässt das Haus.** Deine Temperaturen, dein Zeitplan und wann du zu Hause
  bist, werden an niemanden geschickt.
- **Die Hardware bleibt, wie sie ist.** Keine Platine zu kaufen, keine Firmware zu
  ersetzen; die App des Herstellers kann parallel weiterlaufen.
- **In 12 Sprachen.** Die Oberfläche in Home Assistant ist in alle übersetzt, diese
  README ebenso.

Unterstützt werden Geräte von AUX und von den vielen Marken, die auf AUX-Hardware
aufbauen.

<details>
<summary>Screenshot: ein Gerät heizt das Schlafzimmer</summary>

![Ein Gerät heizt ein Schlafzimmer: echte Messwerte eines Winternachmittags – der Kompressor startet, läuft mit voller Leistung und pendelt sich ein.](images/dashboard-de.png)

</details>

- [Funktioniert mein Gerät?](#funktioniert-mein-gerät)
- [Was es über die Einstellungen hinaus liest](#was-es-über-die-einstellungen-hinaus-liest)
- [Installation](#installation)
- [Ein Gerät hinzufügen](#ein-gerät-hinzufügen)
- [Wenn sich ein Gerät nicht hinzufügen lässt](#wenn-sich-ein-gerät-nicht-hinzufügen-lässt)
- [Optionen](#optionen)
- [Entitäten](#entitäten)
- [Beispiele](#beispiele)
- [Datenschutz und Netzwerk](#datenschutz-und-netzwerk)
- [Entfernen](#entfernen)
- [Bekannte Einschränkungen](#bekannte-einschränkungen)
- [Wie es funktioniert](#wie-es-funktioniert)
- [Ein Gerät melden, mitwirken](#ein-gerät-melden-mitwirken)

## Funktioniert mein Gerät?

**Wenn das Gerät über die App AC Freedom gesteuert wird, höchstwahrscheinlich ja.** Der
Name auf der Frontblende sagt wenig: Viele Marken verkaufen Geräte aus der Fertigung von
AUX, mit derselben Elektronik und demselben WLAN-Modul. Im Alltag braucht die Integration
weder die App noch deren Konto. Die Geräte, an denen sie entwickelt wurde, bleiben in
AC Freedom eingebunden und funktionieren in beiden.

**Geräte, die in der App AUX Home eingerichtet sind** – der zweiten App der Marke, mit
eigener Cloud –, werden ebenfalls unterstützt; die Anmeldung bei AUX Home und die
Einrichtung über Bluetooth haben an echten Geräten schon funktioniert, und ein Besitzer
steuert zwei Geräte mit Firmware 62018 über Bluetooth. Wenn du ein solches Gerät hast,
sag bitte in einem [Issue](https://github.com/maxmirazh33/aircore/issues/new/choose), ob
es funktioniert oder nicht: Erst durch den Bericht eines Besitzers gilt es als
bestätigt.

**Im lokalen Netzwerk als funktionierend gemeldet:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Werden mit AC Freedom oder AUX Home verkauft**, laut Anleitungen der Hersteller oder
Berichten von Besitzern: ANDE, Argo, TECO, York.

**Auf derselben Elektronik aufgebaut** – ein solches Gerät passt, wenn es mit dem
werkseitigen WLAN-Modul und einer der beiden Apps kommt: Abion, AC Electric, Almacom,
Arielli, Baxi, Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin,
Energolux, Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON,
Ishimatsu, Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe,
Neoclima, Neoline, One Air, Osaka, Pioneer (vor 2016), Quadro, Roda, Rovex, Royal Clima,
RVX, Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard,
Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Welches WLAN-Modul im Gerät steckt

Alle stammen von Broadlink, und die Integration unterscheidet sie selbst. Weder die Marke
noch das Modell verrät, welches Modul ein Gerät hat – dasselbe Modell wurde mit
verschiedenen verkauft. Die Firmware-Nummer in der App verrät es:

| Modul | Firmware in der App | Name im Router |
|---|---|---|
| älter, klassisches Broadlink-Protokoll (Typ `0x4E2A`; andere Typen [experimentell](#experimentelle-unterstützung)) | 10xxx | — |
| neuer, AUX-Firmware, in AC Freedom eingerichtet | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| neuer, in AUX Home eingerichtet | zum Beispiel 71xxx | `AUX_SMT-xx-xx-xx` |

Die neueren Module sind in Geräten von ANDE, Argo, AUX, Centek, Rcool, Rinnai, Tornado und
York aufgetaucht, die seit etwa 2020 gebaut werden.

### Experimentelle Unterstützung

Ein älteres Modul nennt seinen Broadlink-Typ, und AC Freedom kennt mehr Klimaanlagen als
den Typ `0x4E2A`: Multi-Split- und VRF-Systeme, Geräte mit 0,5°-Schritten, Geräte ohne
Automatikmodus oder mit mehr Lüfterstufen (Typen `0x62C0`, `0xAF7F`, `0xAF82`, `0x621F`,
`0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore nimmt sie **experimentell** an:
Sie werden wie jedes Gerät gefunden und hinzugefügt und auf dieselbe Weise dekodiert, aber
noch keiner wurde an einem echten Gerät bestätigt. Auf der Geräteseite eines solchen
Geräts steht „Air conditioner (type 0x…, experimental)“. Ob es funktioniert oder nicht,
sag es bitte in einem [Issue](https://github.com/maxmirazh33/aircore/issues/new/choose)
mit Marke und Modell: Erst durch den Bericht eines Besitzers gilt ein Typ als
unterstützt.

**Wärmepumpen, Luftentfeuchter und mobile Klimageräte** werden noch nicht dekodiert. Ein
solches Gerät über seine Adresse hinzuzufügen hilft trotzdem: Das Formular sagt, dass sein
Typ noch nicht unterstützt wird, und das Protokoll von Home Assistant bekommt eine Warnung,
die mit `AirCore: device type` beginnt, mit dem, was das Gerät geantwortet hat. Eröffne ein
Issue
[„Another device“](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
mit dieser Zeile und dem Modell, und die Unterstützung entsteht gemeinsam mit dir.

**Klimaanlagen der App Intelligent AC** (TCL, Hyundai und andere) sprechen über dieselbe
Art von Modul eine andere Sprache und werden ebenfalls noch nicht dekodiert; wenn du eine
über ihre Adresse hinzufügst, landet ihr Zustand genauso im Protokoll. Ein in der App
gebundenes Modul kann gesperrt sein und seinen Zustand zurückhalten; die Zeile sagt das
dann, und ein Issue hilft trotzdem.

### Was nicht passt

- **Wärmepumpen**, die Wasser heizen: AC Freedom steuert sie auch, aber sie sind eine
  andere Art von Gerät und werden noch nicht dekodiert; wie du helfen kannst, steht unter
  [Experimentelle Unterstützung](#experimentelle-unterstützung).
- **Kentatsu KSGMA26HFAN1 und Royal Clima RCI-PF40HN**: Sie sprechen ein anderes Protokoll.

Fehlt deine Marke, oder hat eine aufgeführte nicht funktioniert? Bitte
[eröffne ein Issue](https://github.com/maxmirazh33/aircore/issues/new/choose) mit Marke,
Modell und Firmware-Nummer: Die Liste wird aus solchen Berichten gepflegt.

## Was es über die Einstellungen hinaus liest

Neben Modus, Temperatur und Lüfter meldet die Integration den Zustand des Kältekreislaufs:

- **ob der Kompressor wirklich läuft** – nicht „ist das Gerät eingeschaltet“;
- **Kompressorleistung** in Prozent;
- **Temperatur des Innenwärmetauschers, des Außenwärmetauschers und des Kompressors**;
- **Außentemperatur**, vom Thermometer des Außengeräts;
- **Abtauen** – die Heizpause, während das Außengerät sein Eis abtaut;
- **Fehlercode** – der Code, den das Gerät bei einer Störung meldet, 0 solange alles in
  Ordnung ist.

So werden echte Kompressorstarts sichtbar. Die Starts sind es, die das Gerät verschleißen
und den Stromverbrauch treiben, doch anhand der Lufttemperatur allein kann man nur über
sie raten.

Modus, Solltemperatur, Lüfterstufe und beide Schwenkfunktionen gibt es zusätzlich zur
Climate-Entität auch als Sensoren, weil Home Assistant für Climate-Attribute außer der
Temperatur keinen Verlauf zeichnet.

<!-- ha-marketplace:exclude-start -->
## Installation

**Home Assistant 2026.11 und neuer:** Öffne Einstellungen → Marketplace, suche
**AirCore** und installiere es.

**Ältere Versionen:** Suche **AirCore** in HACS, installiere die Integration und starte
Home Assistant neu.

Die Schaltfläche öffnet das Passende von beiden:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Manuell:** Kopiere `custom_components/aircore` in den Ordner `custom_components` deiner
Konfiguration und starte Home Assistant neu.
<!-- ha-marketplace:exclude-end -->

## Ein Gerät hinzufügen

Einstellungen → Geräte & Dienste → Integration hinzufügen → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Die Formulare und die Namen der Entitäten folgen der Sprache von Home Assistant und gibt es
in 12 Sprachen: Englisch, Russisch, Spanisch, Deutsch, Französisch, Niederländisch,
Italienisch, Polnisch, Portugiesisch (Brasilien), Türkisch, Tschechisch und
Chinesisch (vereinfacht).

### Ein Gerät in deinem Netzwerk

Geräte werden im Netzwerk automatisch gefunden: Wähle deins aus der Liste und gib ihm einen
Namen. Bleibt ein Gerät stumm (anderes Subnetz, der Router filtert Broadcasts), gib seine
Adresse von Hand ein: Eine Anfrage an eine einzelne Adresse kommt durch, und die MAC wird
vom Gerät selbst gelesen.

<details>
<summary>Screenshot: ein Gerät hinzufügen</summary>

![Das Formular zum Hinzufügen listet die im Netzwerk gefundenen Geräte auf; ein fehlendes Gerät wird über seine Adresse hinzugefügt.](images/add-de.png)

</details>

Ist ein Gerät hinzugefügt, brauchen die übrigen den Dialog nicht. Bei jedem Start sucht die
Integration das Netzwerk ab und zeigt die gefundenen Geräte unter **Entdeckt** auf der
Seite Geräte & Dienste, wo jedes nur noch einen Namen braucht. Ein Gerät, das gerade dem
WLAN beigetreten ist, erscheint dort ebenfalls, genauso wie ein Gerät, dem der Router eine
andere Adresse gegeben hat – es wird an seiner MAC erkannt und die neue Adresse
gespeichert.

### Der Passcode eines neueren Moduls

Ein neueres Modul sichert seine Verbindung mit einem Passcode und gibt diesen Passcode nur
einmal heraus: Firmware 52xxx nach jedem Einschalten, spätere Firmware nur während das
Modul eingerichtet wird. Die Integration nimmt ihn beim Hinzufügen des Geräts entgegen und
bewahrt ihn auf. Ein in AC Freedom eingerichtetes Gerät lässt sich meist sofort hinzufügen:
Laut dem Bericht eines Besitzers erreicht die App das Gerät über die Cloud und lässt den
Passcode in Ruhe.

Ein Modul, das seinen Passcode zurückhält, hat ihn schon herausgegeben, höchstwahrscheinlich
an die App, mit der es eingerichtet wurde. Das Formular bietet dann zwei Wege an:

- **Bei AUX Home anmelden und ihn von dort abrufen** – die Integration meldet sich einmal
  an, findet das Gerät an seiner MAC und holt den Passcode, den die AUX Home Cloud dafür
  aufbewahrt. E-Mail und Passwort werden nur für diese eine Anfrage verwendet und nicht
  gespeichert; danach wird das Gerät lokal erreicht. Ein AUX-Home-Konto bleibt immer nur
  auf einem Gerät angemeldet, deshalb wird die App auf dem Handy abgemeldet und du musst
  dich dort erneut anmelden.
- **Passcode eingeben** – zehn Zeichen, wie die AUX Home Cloud ihn auflistet, oder zwanzig
  Hexadezimalziffern.

Mit Firmware 52xxx geht es auch so: das Gerät für eine Minute vom Strom trennen und erneut
hinzufügen.

Ein Modul, das auf keinen der Wege oben antwortet, ist trotzdem über Bluetooth
erreichbar. Ein an die AUX-Home-App gebundenes Modul nimmt dort von jedem eine Sitzung
an — den Schlüssel der Sitzung hütet die Firmware, kein Geheimnis — und gibt die
Steuerung für den Passcode frei, den AUX Home listet. Wenn der Passcode über das
Netzwerk keine Sitzung öffnet und das Modul für das Bluetooth von Home Assistant
sichtbar ist, wird das Gerät über Bluetooth hinzugefügt: von da an wird es über eine
Bluetooth-Verbindung abgefragt, die zwischen den Abfragen bestehen bleibt, und der
Eintrag braucht das Modul beim Start von Home Assistant sichtbar über Bluetooth. In
einem Home Assistant ohne eigenes Bluetooth übernimmt das ein ESP32 als Bluetooth-Proxy
in der Nähe des Geräts. Mit Firmware 62018 funktionieren auf diesem Weg laut dem Bericht
eines Besitzers sowohl der Zustand als auch die Befehle; ob er bei deinem Gerät geht
oder nicht, schreib bitte in ein
[Issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Ein Gerät, das noch nicht im WLAN ist – über Bluetooth

Ein neueres Modul mit Bluetooth (Firmware 62xxx und die Module von AUX Home) kann Home
Assistant selbst einrichten, ganz ohne App des Herstellers:

1. Versetze das Gerät mit seiner Fernbedienung in den WLAN-Einrichtungsmodus, so wie es die
   App des Herstellers beim Hinzufügen eines Geräts verlangt.
2. Home Assistant empfängt es über seinen Bluetooth-Adapter oder einen Bluetooth-Proxy und
   bietet es unter **Entdeckt** an – oder wähle es in der Liste des Formulars, markiert mit
   „Bluetooth: noch nicht im WLAN“.
3. Gib einen Namen, das 2,4-GHz-Netzwerk und sein Passwort ein.

Das Modul antwortet mit seinem Passcode, tritt dem Netzwerk bei, und die Integration fügt es
hinzu, sobald es dort auftaucht – oder fragt nach seiner Adresse, wenn Home Assistant es
hinter einem Router nicht findet. Das Modul bleibt frei von jedem Herstellerkonto und kann
später trotzdem zur App AUX Home hinzugefügt werden. Manche Firmware gibt dem Modul einen
neuen Passcode, wenn die App es einrichtet; AirCore fragt das Modul dann danach, und wenn
die App ihn zuerst geholt hat, wird das Gerät erneut mit **Bei AUX Home anmelden und ihn
von dort abrufen** hinzugefügt.

Die Einrichtung über Bluetooth hat an einem Modul mit Firmware 62018 schon funktioniert:
es hat das Netzwerk angenommen und seinen Passcode herausgegeben. Ob sie bei deinem
Gerät geht oder nicht, sag es bitte in einem
[Issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Hinter einem Router

Erreicht Home Assistant ein Gerät über einen Router (anderes VLAN oder Subnetz), muss der
Port seines Moduls in beide Richtungen durchgelassen werden: UDP 80 für das ältere Modul,
TCP 12416 für das neuere. Bei einem neueren Modul wird außerdem die MAC-Adresse abgefragt:
Die Verbindung ist damit gesichert, und über einen Router hinweg verrät nichts sie. Die
Client-Liste des Routers zeigt sie an.

Ändert sich die Adresse eines solchen Geräts, findet es niemand. Öffne die drei Punkte
daneben auf der Seite der Integration, wähle **Neu konfigurieren** und gib die neue Adresse
ein: Das Formular prüft, dass dort dasselbe Gerät antwortet.

## Wenn sich ein Gerät nicht hinzufügen lässt

| Was das Formular sagt | Was es bedeutet und was zu tun ist |
|---|---|
| Das Gerät antwortet nicht | Auf die Anfrage hat nichts geantwortet. UDP-Port 80 (älteres Modul) oder TCP-Port 12416 (neueres) muss zwischen dem Gerät und Home Assistant durchgehen; ein erfolgreicher Ping beweist das nicht. |
| …wird noch nicht unterstützt | Ein Broadlink-Gerät hat geantwortet, aber AirCore kann seinen Typ noch nicht dekodieren. Was es geantwortet hat, steht im Protokoll, in einer Warnung, die mit `AirCore: device type` beginnt: Bitte eröffne ein Issue [„Another device“](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) mit dieser Zeile und dem Modell. |
| Das Modul verweigert die lokale Steuerung: Es ist in der App des Herstellers gesperrt | Die App, mit der das Gerät eingerichtet wurde, hat sein Modul gesperrt; danach lässt es niemand anderen herein. Füge das Gerät erneut in AC Freedom hinzu und brich die Einrichtung ab, sobald es mit dem Netzwerk verbunden ist, bevor die App nach einem Raum fragt; oder hebe die Sperre in der BroadLink App auf (Gerät öffnen, … oben rechts, «Lock device»). |
| …hat der Integration nicht erlaubt, das Gerät auszulesen | Ein neueres Modul hat die Verbindung angenommen und dann nichts geantwortet. Wenn du die MAC eingegeben hast, prüfe sie; andernfalls eröffne bitte ein Issue mit dem Debug-Protokoll. |
| Das Modul hat diesen Passcode nicht akzeptiert | Der eingegebene Passcode ist nicht der des Moduls: Prüfe ihn und versuche es erneut. |
| Das Modul hat den Passcode aus der AUX Home Cloud nicht akzeptiert · Das Gerät hat den Passcode, den es über Bluetooth ausgegeben hat, nicht akzeptiert | Das Modul hat einen Passcode abgelehnt, den es kennen müsste: Bitte eröffne ein Issue mit dem Debug-Protokoll. |
| AUX Home hat die E-Mail oder das Passwort abgelehnt | Prüfe sie: Es sind dieselben, mit denen du dich in der AUX Home App anmeldest. AirCore sucht das Konto auf allen regionalen Servern; das Land bestimmt nur, welcher zuerst gefragt wird. |
| AUX Home hat die Anmeldung abgelehnt: … | Das Formular zeigt den Grund, den der Server nennt. Ein Konto, das mit einer Telefonnummer, Google oder Facebook erstellt wurde, braucht zuerst ein Passwort in der AUX Home App; nach fehlgeschlagenen Versuchen melde dich einmal in der App an und versuche es dann erneut. |
| In diesem Konto gibt es keine Klimaanlage mit dieser MAC-Adresse | Melde dich mit dem Konto an, zu dem das Gerät hinzugefügt ist (ein geteiltes Gerät zählt auch). |
| Das Gerät hat das Netzwerk übernommen, aber seinen Passcode behalten | Das Gerät war nicht im Einrichtungsmodus. Setze sein WLAN mit der Fernbedienung zurück und versuche es erneut. |

**Ein in AC Freedom hinzugefügtes Gerät bleibt stumm.** Bei mancher Firmware antwortet das
Modul im lokalen Netzwerk nicht mehr, sobald das Gerät in der App hinzugefügt ist. Besitzer
berichten, dass Folgendes hilft: das Gerät in der App löschen, sein WLAN-Modul zurücksetzen
und die Kopplung der App nur so weit durchlaufen, bis das Gerät dem WLAN beitritt, ohne den
Schritt „Gerät hinzufügen“ abzuschließen.

Um jeden Schritt der Verbindung zu sehen, während ein Gerät hinzugefügt wird, schalte das
Debug-Protokoll ohne Neustart ein: Wechsle unter Entwicklerwerkzeuge → Aktionen in den
YAML-Modus und führe aus:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Versuche es dann erneut und sieh ins Protokoll. Für ein bereits hinzugefügtes Gerät
erledigt das **Debug-Protokoll (jeder Schritt und die Rohdaten)** in den Optionen der
Integration dasselbe und schaltet es dort auch wieder aus.

Der Passcode des Moduls wird nie ins Protokoll geschrieben; die MAC schon, verdecke sie,
wenn du das Protokoll veröffentlichst.

## Optionen

Die Schaltfläche „Konfigurieren“ der Integration:

| Option | Standard | Wozu |
|---|---|---|
| Abfrageintervall der Einstellungen, Sekunden | 30 | Modus, Sollwert und Lüfter ändern sich selten |
| Abfrageintervall der Sensoren, Sekunden | 30 | Temperatur und Kompressor kommen in einer eigenen Anfrage |
| Sensoren, Schalter und Leistungsbegrenzung | an | aus lässt nur die Climate-Entität übrig |
| Antwort-Timeout, Sekunden | 5 | erhöhen, wenn das Gerät weit vom Access Point entfernt steht |
| Debug-Protokoll (jeder Schritt und die Rohdaten) | aus | schreibt jeden Schritt von AirCore und die Rohdaten jeder Abfrage sofort ins Protokoll, ohne configuration.yaml und ohne Neustart; ausgeschaltet ist das Protokoll wie zuvor |
| Abgelehnte Funktionen wieder anbieten | aus | erscheint, sobald das Gerät eine Funktion abgelehnt hat, siehe unten |

## Entitäten

Ein Gerät pro Klimaanlage:

- **climate** – Modi (Kühlen, Heizen, Entfeuchten, Nur Lüfter, Auto), Solltemperatur in
  0,5°-Schritten, Lüfterstufen (Auto, Niedrig, Mittel, Hoch, Leise, Turbo), vertikale
  Lamellen (Schwenken, Auto und fünf feste Positionen) und horizontales Schwenken (an/aus);
- **Sensoren** – Lufttemperatur, Temperatur des Innenwärmetauschers, Kompressorleistung,
  Außentemperatur, Temperatur des Außenwärmetauschers, Kompressortemperatur sowie Modus,
  Solltemperatur, Lüfterstufe und beide Schwenkfunktionen für den Verlauf;
- **Binärsensoren** – Kompressor läuft, Abtauen;
- **Diagnosesensor** – Fehlercode;
- **Schalter** – Display, Schlafmodus, Sparmodus, Ionisator, Selbstreinigung, Trocknen
  nach dem Ausschalten, Thermometer in der Fernbedienung (iFeel), Zusatzheizung,
  Leistungsbegrenzung;
- **Schalter für Funktionen, die nur wenige Modelle haben** – Kindersicherung,
  Komfort-Luftstrom, Kühlen ohne Luftzug, Frischluft, Anwesenheitserkennung,
  Luftqualitätsanzeige (die Leuchte eines Modells mit Frischluftmodul, die zeigt, wie
  sauber die Luft ist); ein Gerät ohne eine davon lehnt sie ab, siehe unten;
- **Taste** – Funktionen prüfen;
- **Zahl** – Stufe der Leistungsbegrenzung.

<details>
<summary>Screenshot: die Geräteseite</summary>

![Die Geräteseite eines Geräts.](images/device-de.png)

</details>

**Die Thermometer des Außengeräts** gibt es bei Inverter-Geräten. Ein Gerät ohne sie
schickt an ihrer Stelle nichts, und der Sensor bleibt leer. Ein paar Minuten nach dem
Ausschalten des Geräts verstummt sein Außenteil, und alle drei Werte bleiben, wie sie waren,
bis es sich wieder meldet: alle paar Stunden oder wenn das Gerät eingeschaltet wird. Ein
Kompressor, der eine Stunde nach dem Stopp dreißig Grad zeigt, ist so ein Überbleibsel. Bei
Kälte wacht das Außenteil außerdem alle paar Stunden auf, während das Gerät aus ist, und
die Kompressortemperatur steigt von selbst; zwei Räume können sich um zehn Grad
unterscheiden, weil jeder Sensor den letzten Wert seines eigenen Geräts hält.

**Sparmodus** ist die ECO-Taste der Fernbedienung. Das Gerät nimmt ihn beim Kühlen an; beim
Heizen und im Ventilatormodus stellt es den Schalter von selbst wieder auf aus.

**Zusatzheizung** ist die elektrische Heizung, die manche Geräte neben der Wärmepumpe haben.
Das Gerät hält sie nur im Heizmodus eingeschaltet: In jedem anderen Modus oder
ausgeschaltet stellt es den Schalter von selbst wieder auf aus.

**Leistungsbegrenzung** hält den Kompressor eines Inverter-Geräts unter dem gewählten Anteil
seiner vollen Leistung, von 30 bis 100 %. Die Wahl einer Stufe schaltet die Begrenzung ein;
das Gerät vergisst die Stufe, sobald die Begrenzung ausgeschaltet wird. Ein begrenztes Gerät
erreicht bei starkem Frost oder großer Hitze den Sollwert womöglich nicht. Nicht jedes
Inverter-Gerät hat sie: Von den Geräten, an denen sie ausprobiert wurde, hält ein AUX-Gerät
die Begrenzung, Zanussi-Geräte verwerfen sie und stellen den Schalter wieder auf aus.

**Funktionen ohne eigene Steuerung** – Grad Fahrenheit auf dem Display, die Uhr des
Geräts und der Rest – bleiben so, wie Fernbedienung oder App sie eingestellt haben: Ein
Befehl aus Home Assistant sendet die Bits, für die es hier keinen Namen gibt, unverändert
zurück.

Die Geräteseite zeigt auch die Firmware-Version des WLAN-Moduls, wenn das Modul eine
meldet.

### Wenn einem Gerät eine Funktion fehlt

Geräte unterscheiden sich: einem fehlt der Ionisator, einem anderen die Elektroheizung,
ein Gerät ohne Inverter hat keine Thermometer im Außengerät. Das Protokoll verrät nicht,
welche Funktionen ein Gerät hat, daher bekommt jedes Gerät alle Entitäten, und AirCore
grenzt sie selbst ein:

- **Eine Funktion, die nicht zum Zustand des Geräts passt,** lässt sich nicht einschalten,
  und Home Assistant sagt, warum: der Sparmodus nur beim Kühlen und nicht zusammen mit der
  Leistungsbegrenzung, die Zusatzheizung nur beim Heizen, der Schlafmodus nur beim Kühlen,
  Entfeuchten und Heizen, Komfort-Luftstrom nicht beim Heizen und nicht im Automatikbetrieb,
  Kühlen ohne Luftzug nur beim Kühlen, die Selbstreinigung nur bei ausgeschaltetem Gerät,
  Ionisator, iFeel, Kindersicherung und Anwesenheitserkennung nur bei laufendem Gerät, bei
  eingeschalteter Kindersicherung nichts außer ihr. Die Luftqualitätsanzeige funktioniert
  nur bei eingeschalteter Frischluft. Der Schalter bleibt, wie er ist. Eine
  Automatisierung schaltet zuerst den Modus um oder tut es in derselben Aktion.
- **Eine Funktion, die dem Gerät fehlt,** zeigt sich sofort: Nach dem Einschalten einer
  Funktion liest AirCore das Gerät binnen Sekunden zweimal zurück, und eine Funktion, die
  das Gerät verworfen hat, wird nicht verfügbar; eine Benachrichtigung nennt sie und das
  Gerät. Meldet das Gerät sie später selbst als an, etwa von der Fernbedienung gesetzt,
  wird sie wieder angeboten; **Abgelehnte Funktionen wieder anbieten** in den Optionen
  vergisst all das.
- **Funktionen prüfen** auf der Geräteseite findet das sofort heraus: Es schaltet jede
  Funktion, die zum aktuellen Modus passt, ein und gleich wieder aus und merkt sich, was
  das Gerät behält. Ein/Aus-Zustand und Modus bleiben, wie sie sind; eine Funktion eines
  anderen Modus prüft man mit einem weiteren Druck in diesem Modus. Die Selbstreinigung
  bleibt außen vor, weil sie einen Zyklus startet, der den Innenwärmetauscher vereist.
  Das Gerät piept bei jedem Befehl. Eine Funktion, die das Gerät einmal als an gemeldet
  hat, gilt nie als fehlend.
- **Ein Sensor ohne Thermometer dahinter** bleibt leer oder zeigt einen Wert, der sich nie
  ändert. **Abtauen** bleibt aus bei einem Gerät, das nie abtaut.

<details>
<summary>Screenshot: das Ergebnis von „Funktionen prüfen“</summary>

![Die Meldung von „Funktionen prüfen“: welche Funktionen das Gerät hat, welche ihm fehlen und nun ausgeblendet sind und welche in diesem Modus nicht geprüft wurden.](images/check-de.png)

</details>

Eine Entität, die dein Gerät nicht braucht, kannst du auf der Geräteseite deaktivieren.
Lässt du sie stehen, schadet sie nicht.

## Beispiele

Die meisten stammen aus Automationen, die jeden Tag in einer Wohnung mit drei solchen
Geräten laufen, auf das Wesentliche gekürzt. Die Entitätsnamen sind Platzhalter: Home
Assistant bildet sie aus dem Namen, den du dem Gerät gegeben hast, schau also in der Liste
der Entitäten nach den genauen.

### Den Raum kühlen, solange jemand darin ist

Ein Präsenzsensor weiß besser als ein Zeitplan, wann ein Raum Kühlung braucht. Einschalten,
wenn die Präsenz zwei Minuten anhält und es im Raum warm ist, ausschalten fünf Minuten,
nachdem alle gegangen sind:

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

Nach der Temperatur des Raums selbst zu entscheiden statt nach dem Wetter verhindert, dass
ein Raum, der schon kühl ist, weiter heruntergekühlt wird.

### Nicht unter Last ausschalten

Ein Stopp bei hoher Leistung belastet den Kompressor stärker als ein Stopp bei niedriger.
Wenn der Raum leer wird, lass die Leistung zuerst sinken:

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

### Selbstreinigung nach Kompressorstunden, nicht nach Kalender

Die Selbstreinigung vereist den Innenwärmetauscher und taut ihn wieder auf, wobei der Staub
abgewaschen wird. Sie ist laut und kühlt den Raum, und sie lohnt sich nach echter Arbeit –
im Winter braucht ein Gerät, das nur heizt, sie nicht monatlich. Zähle die Stunden, die der
Kompressor wirklich gelaufen ist, und starte den Zyklus an einem warmen Nachmittag, wenn das
Gerät aus und der Raum leer ist:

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

Nach „das Gerät ist im Kühlmodus“ zu zählen wäre falsch: Ein Thermostat hält ein Gerät
stundenlang im Kühlmodus, während der Kompressor stillsteht. Der Kompressorsensor zeigt,
was wirklich passiert.

### Dunkles Display und leiser Lüfter für die Nacht

Das Display des Geräts erhellt ein dunkles Schlafzimmer, und jede Änderung der Lüfterstufe
piept. Schalte nachts das Display aus und den Lüfter auf Leise, morgens wieder zurück:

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

Ein sich schließender Vorhang oder ein Schalter „Schlafen“ ist ein besserer Auslöser als
die Uhr, falls du so etwas hast.

### Vor einem vereisenden Wärmetauscher warnen

Ein Wärmetauscher, der unter null bleibt, bedeutet einen verstopften Filter oder zu wenig
Kältemittel:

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

### Kompressorstarts pro Tag zählen

Die Starts, nicht die Laufzeit, verschleißen den Kompressor. Das Gerät hat keinen solchen
Zähler, aber er ist leicht gebaut:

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

Derselbe Helfer im Modus `time` zeigt, wie viele Stunden der Kompressor heute gelaufen ist.

## Datenschutz und Netzwerk

- **Der Alltag ist lokal.** Abfragen und Befehle laufen nur zwischen Home Assistant und
  dem Gerät, über das lokale Netzwerk oder Bluetooth. Nichts wird an irgendeine Cloud
  geschickt.
- **Die AUX Home Cloud wird einmal gefragt**, und nur wenn du dich anmelden willst, weil ein
  neueres Modul seinen Passcode zurückhält. E-Mail und Passwort gehen für diese eine Anfrage
  an den Server von AUX und werden nicht gespeichert.
  AirCore ist kein Produkt von AUX: AUX kann seine Cloud jederzeit ändern, und dieser
  Weg funktioniert dann womöglich nicht mehr. Die lokale Steuerung hängt nicht davon
  ab.
- **Bluetooth wird für zwei Dinge verwendet**: um ein Gerät einzurichten und um ein
  Gerät zu steuern, das über Bluetooth hinzugefügt wurde. Bei der Einrichtung gehen das
  WLAN und sein Passwort per Bluetooth an das Modul; Home Assistant speichert keins von
  beiden. Das Modul bekommt außerdem die Adressen der AUX Home Cloud, die es ohnehin
  verwenden würde.
- **Was gespeichert wird**: die Adresse, die MAC und bei einem neueren Modul sein Passcode,
  im Konfigurationseintrag des Geräts. Die Diagnosedaten lassen Adresse, MAC und Passcode
  weg.

Die lokalen Protokolle dieser Module sind schwache Schlösser: Wer ein Gerät über das
Netzwerk erreicht, kann es steuern, mit dieser Integration oder ohne. Siehe
[SECURITY.md](../SECURITY.md).

## Entfernen

Einstellungen → Geräte & Dienste → **AirCore** → drei Punkte neben dem Gerät → „Löschen“.
Entitäten und Gerät verschwinden zusammen mit dem Eintrag. Das Gerät selbst verliert
nichts: Die Integration speichert keine Einstellungen darauf und verlangt keine Entkopplung.

Um die Integration ganz zu entfernen, lösche `custom_components/aircore` (oder entferne sie
in HACS oder im Marketplace) und starte Home Assistant neu.

## Bekannte Einschränkungen

**Timer** werden nicht angeboten. Der Einstellungsrahmen enthält zwar den Timer der
Fernbedienung – Stunden, Minuten und ein Bit, das ihn aktiviert –, aber ihn
zurückzuschicken würde ihn mit jedem Befehl erneut aktivieren, deshalb lässt AirCore
ihn bei dem, was es schreibt, weg.

**iFeel** lässt sich ein- und ausschalten, aber dem Gerät die Werte deines eigenen Sensors
zu liefern ist unmöglich – das Protokoll hat keinen Befehl, um eine externe Temperatur zu
schreiben. Mit eingeschaltetem iFeel nimmt das Gerät die Temperatur von seiner
Fernbedienung.

**Werte über dem, was das Bauteil erreichen kann** (ein Wärmetauscher über 80 °C,
Außenluft über 70 °C, ein Kompressor über 95 °C), werden verworfen: Gelegentlich schickt
das Gerät ein beschädigtes Paket, in dem mehrere Werte gleichzeitig springen und eine
Sekunde später zurückkehren. Die Grenzen sind absichtlich großzügig: Beim Heizen steigt ein
Wärmetauscher über fünfzig Grad, und nach unten wird nichts abgeschnitten, weil ein
vereisender Wärmetauscher tatsächlich unter null geht.

**Horizontale Lamellen** haben nur zwei Zustände – schwenkend oder nicht. Zwischenstellungen
werden nicht gemeldet, obwohl die Fernbedienung sie überall anhalten kann.

**Die Firmware-Version** wird bei den neueren Modulen nicht angezeigt: Sie haben keine
Anfrage, die sie liefert.

**Der Energieverbrauch**, den die Apps der Hersteller anzeigen, ist eine Statistik der
Cloud; das Gerät meldet ihn nicht über das lokale Netzwerk.

**Kompressorfelder** werden aus einem Byte-Layout gelesen, das sich zwischen Marken
unterscheiden kann. Ein Wert, der dem Zustand des Geräts widerspricht, wird verworfen,
statt als plausible, aber falsche Zahl angezeigt zu werden: Ein Kompressor, der als laufend
gemeldet wird, während das Gerät aus ist, wird als gestoppt angezeigt, und ein
Thermometerwert über dem, was das Bauteil erreichen kann, lässt seinen Sensor leer.

## Wie es funktioniert

Das ältere Modul spricht das klassische Broadlink-Protokoll über UDP-Port 80. Die neueren
Module tragen dieselben Anfragen über TCP-Port 12416 zum Gerät, in Sitzungen, die mit dem
Passcode des Moduls und seiner MAC gesichert sind, und bekommen ihr WLAN während der
Einrichtung über Bluetooth. Rahmen, Schlüssel und die Einrichtungsnachricht sind in
[docs/PROTOCOL.md](PROTOCOL.md) beschrieben.

## Ein Gerät melden, mitwirken

Ein Gerät, das funktioniert, eines, das nicht funktioniert, eine Idee – die
[Issue-Formulare](https://github.com/maxmirazh33/aircore/issues/new/choose) fragen nach
dem, was hilft. Wie man die Tests, die Übersetzungen und den Rest einrichtet, steht in
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Lizenz

MIT

AirCore ist ein unabhängiges Projekt und wird weder von Broadlink, AUX noch den
Herstellern der Geräte erstellt, unterstützt oder empfohlen. Ihre Namen werden nur
genannt, um zu sagen, mit welchen Geräten und Apps es funktioniert.
