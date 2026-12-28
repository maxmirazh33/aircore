![Lokalne sterowanie klimatyzatorami Broadlink z aplikacją AC Freedom lub AUX Home w Home Assistant](images/banner-pl.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Nederlands](README.nl.md) · [Italiano](README.it.md) · **Polski** · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore rozmawia z klimatyzatorem bezpośrednio, przez twoją własną sieć: fabryczny moduł
Wi-Fi Broadlink w urządzeniu odpowiada samemu Home Assistant. Bez chmury producenta, bez
konta, bez brokera MQTT, bez mostka, bez wgrywania oprogramowania i lutowania.

- **Działa bez internetu.** Gdy chmura producenta nie działa, zwalnia albo znika na
  dobre, albo gdy nie ma internetu, urządzenie nadal robi to, co każe mu Home Assistant.
- **Szybko.** Polecenie trafia prosto do urządzenia, a nie okrężną drogą przez serwer za
  granicą, a stan pochodzi od samego urządzenia.
- **Nic nie wychodzi z domu.** Twoje temperatury, twój harmonogram i to, kiedy jesteś w
  domu, nie trafiają do nikogo.
- **Fabryczny sprzęt zostaje taki, jaki jest.** Nie trzeba kupować płytki ani wymieniać
  oprogramowania; aplikacja producenta może działać równolegle.
- **W 12 językach.** Interfejs w Home Assistant jest na nie przetłumaczony, podobnie jak
  to README.

Obsługuje urządzenia AUX i wiele marek zbudowanych na sprzęcie AUX.

<details>
<summary>Zrzut ekranu: urządzenie ogrzewa sypialnię</summary>

![Urządzenie ogrzewa sypialnię: prawdziwe odczyty z jednego zimowego popołudnia — sprężarka startuje, pracuje na pełnej wydajności i się stabilizuje.](images/dashboard-pl.png)

</details>

- [Czy moje urządzenie zadziała?](#czy-moje-urządzenie-zadziała)
- [Co odczytuje poza ustawieniami](#co-odczytuje-poza-ustawieniami)
- [Instalacja](#instalacja)
- [Dodawanie urządzenia](#dodawanie-urządzenia)
- [Gdy urządzenia nie da się dodać](#gdy-urządzenia-nie-da-się-dodać)
- [Opcje](#opcje)
- [Encje](#encje)
- [Przykłady](#przykłady)
- [Prywatność i sieć](#prywatność-i-sieć)
- [Usuwanie](#usuwanie)
- [Znane ograniczenia](#znane-ograniczenia)
- [Jak to działa](#jak-to-działa)
- [Zgłaszanie urządzenia, współtworzenie](#zgłaszanie-urządzenia-współtworzenie)

## Czy moje urządzenie zadziała?

**Jeśli urządzeniem steruje się przez aplikację AC Freedom, najpewniej tak.** Nazwa na
panelu przednim niewiele znaczy: wiele marek sprzedaje urządzenia produkcji AUX, z tą samą
elektroniką i tym samym modułem Wi-Fi. Integracja nie potrzebuje w codziennym użyciu ani
aplikacji, ani jej konta. Urządzenia, na których powstała, nadal są dodane do AC Freedom
i działają w obu miejscach.

**Urządzenia skonfigurowane w aplikacji AUX Home**, drugiej aplikacji marki, z własną
chmurą, również są obsługiwane; logowanie do AUX Home i konfiguracja przez Bluetooth
zadziałały już na prawdziwych urządzeniach, a jeden właściciel steruje przez Bluetooth
dwoma urządzeniami z firmware 62018. Jeśli masz takie urządzenie, niezależnie od tego,
czy działa, czy nie, napisz o tym w
[zgłoszeniu](https://github.com/maxmirazh33/aircore/issues/new/choose): to zgłoszenie
właściciela je potwierdza.

**Potwierdzone działanie przez sieć lokalną:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Sprzedawane z AC Freedom lub AUX Home** — według instrukcji producentów lub zgłoszeń
właścicieli: ANDE, Argo, TECO, York.

**Zbudowane na tej samej elektronice** — takie urządzenie pasuje, jeśli ma fabryczny moduł
Wi-Fi i działa z jedną z dwóch aplikacji: Abion, AC Electric, Almacom, Arielli, Baxi,
Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux,
Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu,
Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima,
Neoline, One Air, Osaka, Pioneer (przed 2016), Quadro, Roda, Rovex, Royal Clima, RVX,
Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard,
Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Jaki moduł Wi-Fi ma urządzenie

Wszystkie robi Broadlink, a integracja sama je rozróżnia. Ani marka, ani model nie mówią,
jaki moduł ma urządzenie — ten sam model sprzedawano z różnymi. Mówi to numer
oprogramowania widoczny w aplikacji:

| Moduł | Oprogramowanie w aplikacji | Nazwa w routerze |
|---|---|---|
| starszy, klasyczny protokół Broadlink (typ `0x4E2A`; inne typy [eksperymentalnie](#obsługa-eksperymentalna)) | 10xxx | — |
| nowszy, oprogramowanie AUX, skonfigurowany w AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| nowszy, skonfigurowany w AUX Home | na przykład 71xxx | `AUX_SMT-xx-xx-xx` |

Nowsze moduły spotykano w urządzeniach ANDE, Argo, AUX, Centek, Rcool, Rinnai, Tornado i
York produkowanych mniej więcej od 2020 roku.

### Obsługa eksperymentalna

Starszy moduł podaje swój typ Broadlink, a AC Freedom zna więcej klimatyzatorów niż typ
`0x4E2A`: systemy multi-split i VRF, urządzenia z krokiem 0,5°, urządzenia bez trybu
automatycznego lub z większą liczbą prędkości wentylatora (typy `0x62C0`, `0xAF7F`,
`0xAF82`, `0x621F`, `0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore przyjmuje
je **eksperymentalnie**: są wykrywane i dodawane jak każde urządzenie i dekodowane w ten
sam sposób, ale żadnego jeszcze nie potwierdzono na prawdziwym urządzeniu. Na stronie
takiego urządzenia widnieje „Air conditioner (type 0x…, experimental)”. Niezależnie od
tego, czy działa, czy nie, napisz o tym w
[zgłoszeniu](https://github.com/maxmirazh33/aircore/issues/new/choose) z marką i
modelem: to zgłoszenie właściciela sprawia, że typ staje się obsługiwany.

**Pompy ciepła, osuszacze i klimatyzatory przenośne** nie są jeszcze dekodowane. Dodanie
takiego urządzenia po adresie i tak pomaga: formularz powie, że jego typ nie jest jeszcze
obsługiwany, a w logu Home Assistant pojawi się jedno ostrzeżenie zaczynające się od
`AirCore: device type`, z tym, co odpowiedziało urządzenie. Otwórz zgłoszenie
[„Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
z tym wierszem i modelem, a obsługę zbudujemy razem z tobą.

**Klimatyzatory aplikacji Intelligent AC** (TCL, Hyundai i inne) mówią innym językiem
przez ten sam rodzaj modułu i też nie są jeszcze dekodowane; dodanie takiego urządzenia po
adresie tak samo zapisuje jego stan w logu. Moduł powiązany w aplikacji może być
zablokowany i nie oddawać stanu; wiersz w logu powie wtedy o tym, a zgłoszenie i tak
pomoże.

### Co nie pasuje

- **Pompy ciepła** do podgrzewania wody: AC Freedom steruje i nimi, ale to inny rodzaj
  urządzeń i nie są jeszcze dekodowane; jak pomóc, opisano w sekcji
  [Obsługa eksperymentalna](#obsługa-eksperymentalna).
- **Kentatsu KSGMA26HFAN1 i Royal Clima RCI-PF40HN**: mówią innym protokołem.

Brakuje twojej marki albo któraś z wymienionych nie zadziałała?
[Otwórz zgłoszenie](https://github.com/maxmirazh33/aircore/issues/new/choose) z marką,
modelem i numerem oprogramowania: lista powstaje z takich zgłoszeń.

## Co odczytuje poza ustawieniami

Oprócz trybu, temperatury i wentylatora integracja podaje stan obiegu chłodniczego:

- **czy sprężarka naprawdę pracuje** — a nie „czy urządzenie jest włączone”;
- **wydajność sprężarki** w procentach;
- **temperatura wymiennika wewnętrznego, wymiennika zewnętrznego i sprężarki**;
- **temperatura na zewnątrz**, z termometru jednostki zewnętrznej;
- **odszranianie** — przerwa w grzaniu, gdy jednostka zewnętrzna roztapia lód;
- **kod usterki** — kod, który urządzenie zgłasza przy awarii, 0 dopóki wszystko jest w
  porządku.

Dzięki temu widać prawdziwe uruchomienia sprężarki. To one zużywają urządzenie i napędzają
zużycie prądu, a z samej temperatury powietrza można się ich tylko domyślać.

Tryb, temperatura zadana, prędkość wentylatora i oba wahania są też udostępnione jako
czujniki obok encji climate, bo Home Assistant nie rysuje historii atrybutów climate poza
temperaturą.

<!-- ha-marketplace:exclude-start -->
## Instalacja

**Home Assistant 2026.11 i nowsze:** otwórz Ustawienia → Marketplace, znajdź **AirCore**
i zainstaluj.

**Starsze wersje:** znajdź **AirCore** w HACS, zainstaluj integrację, uruchom ponownie
Home Assistant.

Przycisk otworzy właściwe z tych dwóch miejsc:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Ręcznie:** skopiuj `custom_components/aircore` do folderu `custom_components` swojej
konfiguracji i uruchom ponownie Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Dodawanie urządzenia

Ustawienia → Urządzenia oraz usługi → Dodaj integrację → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Formularze i nazwy encji podążają za językiem Home Assistant i istnieją w 12 językach:
angielskim, rosyjskim, hiszpańskim, niemieckim, francuskim, niderlandzkim, włoskim,
polskim, portugalskim (Brazylia), tureckim, czeskim i chińskim
(uproszczonym).

### Urządzenie w twojej sieci

Urządzenia są wykrywane w sieci automatycznie: wybierz swoje z listy i nadaj mu nazwę.
Jeśli urządzenie milczy (inna podsieć, router filtruje rozgłoszenia), wpisz jego adres
ręcznie: zapytanie skierowane na jeden adres przechodzi, a MAC jest odczytywany z samego
urządzenia.

<details>
<summary>Zrzut ekranu: dodawanie urządzenia</summary>

![Formularz dodawania pokazuje urządzenia znalezione w sieci; urządzenie, którego brak na liście, dodaje się po adresie.](images/add-pl.png)

</details>

Gdy jedno urządzenie jest już dodane, pozostałe nie potrzebują okna dialogowego. Przy
każdym starcie integracja przeszukuje sieć i umieszcza znalezione urządzenia w sekcji
**Wykryte** na stronie Urządzenia oraz usługi, gdzie każdemu wystarczy nadać nazwę.
Pojawia się tam też urządzenie, które właśnie dołączyło do sieci Wi-Fi, oraz urządzenie,
któremu router nadał inny adres — jest rozpoznawane po MAC, a nowy adres zostaje
zapisany.

### Kod dostępu nowszego modułu

Nowszy moduł opiera klucz połączenia na kodzie dostępu i wydaje ten kod tylko raz:
oprogramowanie 52xxx po każdym włączeniu zasilania, późniejsze tylko podczas konfiguracji
modułu. Integracja odbiera go przy dodawaniu urządzenia i przechowuje. Urządzenie
skonfigurowane w AC Freedom zwykle daje się dodać od razu: według zgłoszenia właściciela
aplikacja łączy się z urządzeniem przez chmurę i nie zabiera kodu dostępu.

Moduł, który nie oddaje kodu dostępu, już go komuś wydał — najpewniej aplikacji, w której
go skonfigurowano. Formularz proponuje wtedy dwie drogi:

- **Zaloguj się do AUX Home i pobierz go stamtąd** — integracja loguje się raz, znajduje
  urządzenie po MAC i pobiera kod dostępu, który chmura AUX Home dla niego przechowuje.
  E-mail i hasło służą tylko do tego jednego zapytania i nie są zapisywane; potem
  urządzenie jest obsługiwane lokalnie. Konto AUX Home może być zalogowane naraz tylko na
  jednym urządzeniu, więc aplikacja w telefonie zostanie wylogowana i trzeba będzie
  zalogować się w niej ponownie.
- **Wprowadź kod dostępu** — dziesięć znaków, tak jak podaje go chmura AUX Home, albo
  dwadzieścia cyfr szesnastkowych.

Przy oprogramowaniu 52xxx działa też odłączenie urządzenia od zasilania na minutę i
ponowne dodanie.

Moduł, który nie odpowiada na żaden z powyższych sposobów, jest jednak osiągalny przez
Bluetooth. Moduł związany z aplikacją AUX Home przyjmuje tam sesję od każdego — klucz
sesji chroni firmware, a nie sekret — i odblokowuje sterowanie dla kodu dostępu, który
AUX Home wylicza. Gdy kod nie otwiera sesji po sieci, a moduł jest w zasięgu Bluetooth
Home Assistant, urządzenie jest dodawane przez Bluetooth: od tej pory jest odpytywane
przez połączenie Bluetooth utrzymywane między odpytaniami, a wpis potrzebuje modułu
widocznego przez Bluetooth przy starcie Home Assistant. W Home Assistant bez własnego
Bluetooth robi to ESP32 w roli proxy Bluetooth w pobliżu urządzenia. Z firmware 62018,
według zgłoszenia właściciela, tą drogą działają zarówno stan, jak i polecenia; czy
działa z twoim urządzeniem, czy nie, napisz w
[zgłoszeniu](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Urządzenie, które nie jest jeszcze w Wi-Fi — przez Bluetooth

Nowszy moduł z Bluetooth (oprogramowanie 62xxx i moduły AUX Home) może skonfigurować sam
Home Assistant, bez żadnej aplikacji producenta:

1. Przełącz urządzenie pilotem w tryb konfiguracji Wi-Fi, tak jak prosi o to aplikacja
   producenta przy dodawaniu urządzenia.
2. Home Assistant wykryje je przez swój adapter Bluetooth lub proxy Bluetooth i pokaże w
   sekcji **Wykryte** — albo wybierz je na liście w formularzu, oznaczone „Bluetooth:
   jeszcze nie w Wi-Fi”.
3. Wpisz nazwę, sieć 2,4 GHz i jej hasło.

Moduł odpowie swoim kodem dostępu, dołączy do sieci, a integracja doda go, gdy tylko się
w niej pojawi — albo zapyta o jego adres, jeśli Home Assistant nie widzi go za routerem.
Moduł pozostaje wolny od jakiegokolwiek konta producenta i nadal można go później dodać do
aplikacji AUX Home. Niektóre oprogramowanie nadaje modułowi nowy kod dostępu, gdy
konfiguruje go aplikacja; AirCore prosi wtedy moduł o ten kod, a jeśli aplikacja zabrała
go pierwsza, urządzenie dodaje się ponownie przez **Zaloguj się do AUX Home i pobierz go
stamtąd**.

Konfiguracja przez Bluetooth zadziałała już na module z firmware 62018: przyjął sieć i
wydał swój kod dostępu. Czy działa z twoim urządzeniem, czy nie, napisz o tym w
[zgłoszeniu](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Za routerem

Gdy Home Assistant łączy się z urządzeniem przez router (inny VLAN lub podsieć), port jego
modułu musi przechodzić w obie strony: UDP 80 dla starszego modułu, TCP 12416 dla
nowszego. Dla nowszego modułu potrzebny jest też adres MAC: klucz połączenia jest na nim
oparty, a przez router nic go nie ujawnia. Pokazuje go lista klientów routera.

Gdy adres takiego urządzenia się zmieni, nic go nie znajdzie. Otwórz trzy kropki obok
niego na stronie integracji, wybierz **Skonfiguruj ponownie** i wpisz nowy adres: formularz
sprawdzi, czy odpowiada pod nim to samo urządzenie.

## Gdy urządzenia nie da się dodać

| Co mówi formularz | Co to znaczy i co zrobić |
|---|---|
| Urządzenie nie odpowiada | Nic nie odpowiedziało na zapytanie. Między urządzeniem a Home Assistant musi przechodzić port UDP 80 (starszy moduł) lub TCP 12416 (nowszy); udany ping tego nie dowodzi. |
| …nie jest jeszcze obsługiwany | Odpowiedziało urządzenie Broadlink, ale AirCore nie umie jeszcze dekodować jego typu. To, co odpowiedziało, jest w logu, w ostrzeżeniu zaczynającym się od `AirCore: device type`: otwórz zgłoszenie [„Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) z tym wierszem i modelem. |
| Moduł odmawia sterowania lokalnego: jest zablokowany w aplikacji producenta | Aplikacja, w której skonfigurowano urządzenie, zablokowała jego moduł i odtąd nie wpuszcza on nikogo innego. Dodaj urządzenie ponownie w AC Freedom i przerwij konfigurację, gdy tylko połączy się z siecią, zanim aplikacja zapyta o pokój; albo zdejmij blokadę w aplikacji BroadLink (otwórz urządzenie, … w prawym górnym rogu, «Lock device»). |
| …nie pozwolił integracji odczytać urządzenia | Nowszy moduł przyjął połączenie, a potem nic nie odpowiedział. Jeśli MAC został wpisany ręcznie, sprawdź go; w przeciwnym razie otwórz zgłoszenie z logiem debugowania. |
| Moduł nie przyjął tego kodu dostępu | Wpisany kod dostępu nie należy do modułu: sprawdź go i spróbuj ponownie. |
| Moduł nie przyjął kodu dostępu z chmury AUX Home · Urządzenie nie przyjęło kodu dostępu, który samo przekazało przez Bluetooth | Moduł odrzucił kod dostępu, który powinien znać: otwórz zgłoszenie z logiem debugowania. |
| AUX Home odrzucił adres e-mail lub hasło | Sprawdź je: to te same, którymi logujesz się w aplikacji AUX Home. AirCore szuka konta na wszystkich serwerach regionalnych; kraj decyduje tylko o tym, który zostanie zapytany jako pierwszy. |
| AUX Home odrzucił logowanie: … | Formularz pokazuje powód podany przez serwer. Konto utworzone za pomocą numeru telefonu, Google lub Facebooka najpierw potrzebuje hasła ustawionego w aplikacji AUX Home; po nieudanych próbach zaloguj się raz w aplikacji i spróbuj ponownie. |
| To konto nie ma klimatyzatora z tym adresem MAC | Zaloguj się na konto, do którego dodano urządzenie (urządzenie udostępnione też się liczy). |
| Urządzenie przyjęło sieć, ale zachowało kod dostępu | Urządzenie nie było w trybie konfiguracji. Zresetuj jego Wi-Fi pilotem i spróbuj ponownie. |

**Urządzenie dodane do AC Freedom milczy.** Przy niektórych wersjach oprogramowania moduł
przestaje odpowiadać w sieci lokalnej, gdy tylko urządzenie zostanie dodane do aplikacji.
Według właścicieli pomaga to: usuń urządzenie w aplikacji, zresetuj jego moduł Wi-Fi i
przejdź parowanie w aplikacji tylko do momentu, gdy urządzenie dołączy do sieci Wi-Fi,
bez kończenia kroku „dodaj urządzenie”.

Aby zobaczyć każdy krok połączenia podczas dodawania urządzenia, włącz dziennik
debugowania bez restartu: w Narzędziach deweloperskich → Akcje przełącz się w tryb YAML i
wykonaj:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Potem spróbuj ponownie i zajrzyj do dziennika. Dla urządzenia, które jest już dodane, to
samo robi **Dziennik debugowania (każdy krok i surowe ramki)** w opcjach integracji, gdzie
też się go wyłącza.

Kod dostępu modułu nigdy nie trafia do logu; MAC trafia — zamaskuj go, jeśli publikujesz
log.

## Opcje

Przycisk „Konfiguruj” przy integracji:

| Opcja | Domyślnie | Po co |
|---|---|---|
| Interwał odpytywania ustawień, sekundy | 30 | tryb, temperatura zadana i wentylator zmieniają się rzadko |
| Interwał odpytywania czujników, sekundy | 30 | temperatura i sprężarka przychodzą osobnym zapytaniem |
| Czujniki, przełączniki i ograniczenie mocy | włączone | wyłączenie zostawia tylko encję climate |
| Limit czasu odpowiedzi, sekundy | 5 | zwiększ, jeśli urządzenie stoi daleko od punktu dostępu |
| Dziennik debugowania (każdy krok i surowe ramki) | wyłączone | od razu zapisuje w dzienniku każdy krok AirCore i surowe ramki każdego odpytania, bez configuration.yaml i restartu; po wyłączeniu dziennik jest taki jak wcześniej |
| Ponownie oferować funkcje odrzucone przez urządzenie | wyłączone | pojawia się, gdy urządzenie odrzuciło funkcję, patrz niżej |

## Encje

Jedno urządzenie na klimatyzator:

- **climate** — tryby (chłodzenie, grzanie, osuszanie, tylko wentylator, auto), temperatura
  zadana z krokiem 0,5°, prędkości wentylatora (auto, niska, średnia, wysoka, cicha,
  turbo), żaluzje pionowe (wahanie, auto i pięć stałych pozycji) i wahanie poziome
  (wł./wył.);
- **czujniki** — temperatura powietrza, temperatura wymiennika wewnętrznego, wydajność
  sprężarki, temperatura zewnętrzna, temperatura wymiennika zewnętrznego, temperatura
  sprężarki oraz tryb, temperatura zadana, prędkość wentylatora i oba wahania dla
  historii;
- **czujniki binarne** — praca sprężarki, odszranianie;
- **czujnik diagnostyczny** — kod usterki;
- **przełączniki** — wyświetlacz, tryb nocny, tryb ekonomiczny, jonizator,
  samoczyszczenie, osuszanie po wyłączeniu, termometr w pilocie (iFeel), dogrzewanie,
  ograniczenie mocy;
- **przełączniki funkcji, które ma niewiele modeli** — blokada rodzicielska, komfortowy
  przepływ powietrza, chłodzenie bez nawiewu, świeże powietrze, wykrywanie obecności,
  wskaźnik jakości powietrza (lampka modelu z modułem świeżego powietrza, która pokazuje,
  jak czyste jest powietrze); urządzenie bez którejś z nich ją odrzuca, patrz niżej;
- **przycisk** — sprawdź funkcje;
- **liczba** — poziom ograniczenia mocy.

<details>
<summary>Zrzut ekranu: strona urządzenia</summary>

![Strona urządzenia.](images/device-pl.png)

</details>

**Termometry jednostki zewnętrznej** mają urządzenia inwerterowe. Urządzenie, które ich
nie ma, nic w ich miejsce nie wysyła, a czujnik pozostaje pusty. Kilka minut po
wyłączeniu urządzenia jego część zewnętrzna milknie, a wszystkie trzy odczyty zostają bez
zmian, dopóki znów się nie odezwie: raz na kilka godzin albo po włączeniu urządzenia.
Sprężarka, która godzinę po zatrzymaniu pokazuje trzydzieści stopni, to właśnie taka
pozostałość. Na mrozie część zewnętrzna budzi się też co kilka godzin, gdy urządzenie
jest wyłączone, a temperatura sprężarki rośnie sama; dwa pokoje mogą różnić się o dziesięć
stopni, bo każdy czujnik trzyma ostatni odczyt swojej jednostki.

**Tryb ekonomiczny** to przycisk ECO na pilocie. Urządzenie przyjmuje go w chłodzeniu; w
grzaniu i w trybie „tylko wentylator” samo wyłącza przełącznik z powrotem.

**Dogrzewanie** to grzałka elektryczna, którą niektóre urządzenia mają obok pompy ciepła.
Urządzenie trzyma ją włączoną tylko w trybie grzania: w każdym innym trybie albo po
wyłączeniu samo wyłącza przełącznik z powrotem.

**Ograniczenie mocy** nie pozwala sprężarce urządzenia inwerterowego przekroczyć wybranej
części pełnej wydajności, od 30 do 100 %. Wybór poziomu włącza ograniczenie; po wyłączeniu
ograniczenia urządzenie zapomina poziom. Ograniczone urządzenie może nie osiągnąć
temperatury zadanej przy silnym mrozie lub upale. Nie każde urządzenie inwerterowe je ma:
spośród urządzeń, na których je wypróbowano, urządzenie AUX utrzymuje ograniczenie, a
urządzenia Zanussi je porzucają i wyłączają przełącznik z powrotem.

**Funkcje bez własnego przełącznika** — stopnie Fahrenheita na wyświetlaczu, zegar
urządzenia i reszta — pozostają takie, jak ustawił je pilot lub aplikacja: polecenie z
Home Assistant odsyła bez zmian bity, które nie mają tu nazwy.

Strona urządzenia pokazuje też wersję oprogramowania modułu Wi-Fi, jeśli moduł ją podaje.

### Gdy urządzeniu brakuje funkcji

Urządzenia się różnią: jedno nie ma jonizatora, inne grzałki elektrycznej, urządzenie
bez inwertera nie ma termometrów w jednostce zewnętrznej. Protokół nie mówi, jakie
funkcje ma urządzenie, więc każde dostaje wszystkie encje, a AirCore sam je zawęża:

- **Funkcji, która nie pasuje do stanu urządzenia,** nie da się włączyć, a Home Assistant
  mówi dlaczego: tryb ekonomiczny tylko w chłodzeniu i nie razem z ograniczeniem mocy,
  dogrzewanie tylko w grzaniu, tryb nocny tylko w chłodzeniu, osuszaniu i grzaniu,
  komfortowy przepływ powietrza ani w grzaniu, ani w trybie automatycznym, chłodzenie bez
  nawiewu tylko w chłodzeniu, samoczyszczenie tylko przy wyłączonym urządzeniu, jonizator,
  iFeel, blokada rodzicielska i wykrywanie obecności tylko przy pracującym, a przy
  włączonej blokadzie nic poza nią. Wskaźnik jakości powietrza działa tylko przy włączonym
  świeżym powietrzu. Przełącznik zostaje, jak był. Automatyzacja najpierw zmienia tryb
  albo robi to w tej samej akcji.
- **Funkcję, której urządzenie nie ma,** AirCore wykrywa od razu: po włączeniu funkcji
  dwa razy w ciągu kilku sekund odczytuje urządzenie, a funkcja, którą urządzenie
  porzuciło, staje się niedostępna, z powiadomieniem, która i na którym urządzeniu. Jeśli
  urządzenie później samo zgłosi ją jako włączoną, na przykład z pilota, znów jest
  oferowana; **Ponownie oferować funkcje odrzucone przez urządzenie** w opcjach zapomina to
  wszystko.
- **Sprawdź funkcje** na stronie urządzenia ustala to od razu: włącza i zaraz wyłącza
  każdą funkcję pasującą do bieżącego trybu i zapamiętuje, co urządzenie zachowało. Stan
  włączenia i tryb pozostają bez zmian, więc funkcję innego trybu sprawdza się, naciskając
  ponownie w tym trybie; samoczyszczenie jest pomijane, bo uruchamia cykl, który zamraża
  wymiennik wewnętrzny. Urządzenie piszczy przy każdym poleceniu. Funkcja, którą
  urządzenie zgłosiło jako włączoną, nigdy nie jest uznawana za brakującą.
- **Czujnik bez termometru** pozostaje pusty lub pokazuje wartość, która nigdy się nie
  zmienia. **Odszranianie** pozostaje wyłączone w urządzeniu, które nigdy się nie
  odszrania.

<details>
<summary>Zrzut ekranu: wynik „Sprawdź funkcje”</summary>

![Powiadomienie „Sprawdź funkcje”: jakie funkcje urządzenie ma, których nie ma i są teraz ukryte, a których nie sprawdzono w tym trybie.](images/check-pl.png)

</details>

Encję, która twojemu urządzeniu do niczego się nie przyda, możesz wyłączyć na stronie
urządzenia. Pozostawiona nie szkodzi.

## Przykłady

Większość z nich pochodzi z automatyzacji, które codziennie działają w domu z trzema
takimi urządzeniami, okrojonych do sedna. Nazwy encji są przykładowe: Home Assistant
tworzy je z nazwy nadanej urządzeniu, więc dokładne nazwy sprawdź na liście encji.

### Chłodzenie pokoju, gdy ktoś w nim jest

Czujnik obecności lepiej niż harmonogram wie, kiedy pokój trzeba chłodzić. Włączaj, gdy
obecność trwa od dwóch minut, a w pokoju jest ciepło, wyłączaj pięć minut po tym, jak
wszyscy wyszli:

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

Decyzja według temperatury samego pokoju, a nie pogody, nie pozwala dalej wychładzać
pokoju, w którym już jest chłodno.

### Nie wyłączaj pod obciążeniem

Zatrzymanie przy wysokiej wydajności jest dla sprężarki cięższe niż przy niskiej. Gdy
pokój pustoszeje, najpierw pozwól wydajności spaść:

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

### Samoczyszczenie według godzin pracy sprężarki, a nie kalendarza

Cykl samoczyszczenia zamraża wymiennik wewnętrzny i go rozmraża, zmywając kurz. Jest
głośny i wychładza pokój, a warto go uruchamiać po prawdziwej pracy — zimą urządzenie,
które tylko grzeje, nie potrzebuje go co miesiąc. Licz godziny, w których sprężarka
naprawdę pracowała, i uruchamiaj cykl w ciepłe popołudnie, gdy urządzenie jest wyłączone,
a pokój pusty:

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

Liczenie według „urządzenie jest w trybie chłodzenia” byłoby błędne: termostat trzyma
urządzenie w chłodzeniu godzinami przy stojącej sprężarce. Czujnik sprężarki pokazuje,
jak jest naprawdę.

### Ciemny wyświetlacz i cichy wentylator na noc

Wyświetlacz urządzenia rozświetla ciemną sypialnię, a każda zmiana wentylatora piszczy.
Na noc wyłączaj wyświetlacz i przełączaj wentylator na cichy, rano z powrotem:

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

Zasuwająca się zasłona albo przełącznik „śpimy” to lepszy wyzwalacz niż zegar, jeśli
takie masz.

### Ostrzeżenie o zamarzającym wymienniku

Wymiennik, który utrzymuje się poniżej zera, oznacza zatkany filtr albo za mało czynnika
chłodniczego:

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

### Liczenie uruchomień sprężarki na dobę

Sprężarkę zużywają uruchomienia, a nie czas pracy. Urządzenie nie ma takiego licznika,
ale łatwo go złożyć:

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

Ten sam pomocnik w trybie `time` pokazuje, ile godzin sprężarka pracowała dzisiaj.

## Prywatność i sieć

- **Codzienne użycie jest lokalne.** Odpytywanie i polecenia idą tylko między Home
  Assistant a urządzeniem, przez sieć lokalną lub Bluetooth. Nic nie jest wysyłane do
  żadnej chmury.
- **Chmura AUX Home jest odpytywana tylko raz** i tylko wtedy, gdy sam zdecydujesz się
  zalogować, bo nowszy moduł nie oddaje kodu dostępu. E-mail i hasło trafiają na serwer
  AUX na potrzeby tego jednego zapytania i nie są zapisywane. AirCore nie jest produktem
  AUX: AUX może w każdej chwili zmienić swoją chmurę i ten sposób może wtedy przestać
  działać. Sterowanie lokalne od niego nie zależy.
- **Bluetooth służy do dwóch rzeczy**: do konfiguracji urządzenia i do sterowania
  urządzeniem dodanym przez Bluetooth. Podczas konfiguracji sieć Wi-Fi i jej hasło
  trafiają do modułu przez Bluetooth; Home Assistant nie przechowuje żadnego z nich.
  Moduł dostaje też adresy chmury AUX Home, których i tak by używał.
- **Co jest przechowywane**: adres, MAC i — dla nowszego modułu — jego kod dostępu, we
  wpisie konfiguracji urządzenia. Diagnostyka pomija adres, MAC i kod dostępu.

Lokalne protokoły tych modułów to słabe zamki: kto może dotrzeć do urządzenia przez sieć,
może nim sterować, z tą integracją lub bez niej. Zobacz [SECURITY.md](../SECURITY.md).

## Usuwanie

Ustawienia → Urządzenia oraz usługi → **AirCore** → trzy kropki obok urządzenia → „Usuń”.
Encje i urządzenie znikają razem z wpisem. Samo urządzenie niczego nie traci: integracja
nie zapisuje w nim żadnych ustawień i nie wymaga rozparowania.

Aby całkowicie usunąć integrację, usuń `custom_components/aircore` (albo usuń ją w HACS
lub Marketplace) i uruchom ponownie Home Assistant.

## Znane ograniczenia

**Timery** nie są dostępne. Ramka ustawień zawiera timer pilota — jego godziny i minuty
oraz bit, który go włącza — ale odsyłanie go z powrotem włączałoby go ponownie przy
każdym poleceniu, więc AirCore pomija go w tym, co zapisuje.

**iFeel** można włączać i wyłączać, ale podawanie urządzeniu odczytów własnego czujnika
jest niemożliwe — protokół nie ma polecenia zapisu temperatury zewnętrznej. Przy
włączonym iFeel urządzenie bierze temperaturę z pilota.

**Odczyty powyżej tego, co dana część może osiągnąć** (wymiennik powyżej 80 °C, powietrze
na zewnątrz powyżej 70 °C, sprężarka powyżej 95 °C) są odrzucane: czasem urządzenie
wysyła uszkodzony pakiet, w którym kilka wartości skacze naraz i wraca sekundę później.
Granice są celowo szerokie: grzanie rozgrzewa wymiennik ponad pięćdziesiąt stopni, a od
dołu nic nie jest obcinane, bo zamarzający wymiennik naprawdę schodzi poniżej zera.

**Żaluzje poziome** mają tylko dwa stany — wahanie lub brak wahania. Pozycje pośrednie
nie są podawane, choć pilot może je zatrzymać w dowolnym miejscu.

**Wersja oprogramowania** nie jest pokazywana dla nowszych modułów: nie mają zapytania,
które by ją zwracało.

**Zużycie energii** pokazywane przez aplikacje producentów to statystyki chmury; urządzenie
nie podaje go przez sieć lokalną.

**Pola sprężarki** są odczytywane z układu bajtów, który może się różnić między markami.
Odczyt sprzeczny ze stanem urządzenia jest odrzucany, zamiast być pokazanym jako
wiarygodna, ale błędna liczba: sprężarka zgłaszana jako pracująca przy wyłączonym
urządzeniu jest pokazywana jako zatrzymana, a odczyt termometru powyżej tego, co dana
część może osiągnąć, zostawia jego czujnik pusty.

## Jak to działa

Starszy moduł mówi klasycznym protokołem Broadlink przez port UDP 80. Nowsze moduły
przenoszą te same zapytania do urządzenia przez port TCP 12416, w sesjach, których klucz
opiera się na kodzie dostępu modułu i jego MAC, a swoją sieć Wi-Fi dostają przez
Bluetooth podczas konfiguracji. Ramki, klucze i komunikat konfiguracji opisano w
[docs/PROTOCOL.md](PROTOCOL.md).

## Zgłaszanie urządzenia, współtworzenie

Urządzenie, które działa, takie, które nie działa, pomysł —
[formularze zgłoszeń](https://github.com/maxmirazh33/aircore/issues/new/choose) pytają o
to, co pomaga. Jak przygotować testy, tłumaczenia i całą resztę, opisano w
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Licencja

MIT

AirCore to niezależny projekt, nietworzony, niepopierany i niewspierany przez Broadlink,
AUX ani producentów urządzeń. Ich nazwy służą tylko do wskazania, z jakimi urządzeniami i
aplikacjami działa.
