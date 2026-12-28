![Controllo locale dei condizionatori Broadlink con l'app AC Freedom o AUX Home in Home Assistant](images/banner-it.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Nederlands](README.nl.md) · **Italiano** · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore parla direttamente con il condizionatore, sulla tua rete: il modulo Wi-Fi
Broadlink di fabbrica dell'unità risponde a Home Assistant in prima persona. Niente cloud
del produttore, niente account, niente broker MQTT, niente bridge, niente da flashare o
saldare.

- **Funziona senza internet.** Quando il cloud del produttore è giù, lento o chiuso per
  sempre, o manca internet, l'unità continua a fare quello che le dice Home Assistant.
- **Veloce.** Un comando va dritto all'unità, senza passare per un server all'estero, e lo
  stato arriva dall'unità stessa.
- **Niente esce di casa.** Le tue temperature, i tuoi orari e quando sei in casa non
  vengono inviati a nessuno.
- **L'hardware di fabbrica resta com'è.** Nessuna scheda da comprare, nessun firmware da
  sostituire; l'app del produttore può continuare a funzionare in parallelo.
- **In 12 lingue.** L'interfaccia in Home Assistant è tradotta in tutte, e anche questo
  README.

Copre le unità AUX e le molte marche costruite su hardware AUX.

<details>
<summary>Screenshot: un'unità riscalda una camera da letto</summary>

![Un'unità che riscalda una camera da letto: letture reali di un pomeriggio d'inverno, con il compressore che si avvia, lavora alla massima potenza e si stabilizza.](images/dashboard-it.png)

</details>

- [La mia unità funzionerà?](#la-mia-unità-funzionerà)
- [Cosa legge oltre alle impostazioni](#cosa-legge-oltre-alle-impostazioni)
- [Installazione](#installazione)
- [Aggiungere un'unità](#aggiungere-ununità)
- [Se un'unità non si riesce ad aggiungere](#se-ununità-non-si-riesce-ad-aggiungere)
- [Opzioni](#opzioni)
- [Entità](#entità)
- [Esempi](#esempi)
- [Privacy e rete](#privacy-e-rete)
- [Rimozione](#rimozione)
- [Limitazioni note](#limitazioni-note)
- [Come funziona](#come-funziona)
- [Segnalare un'unità, contribuire](#segnalare-ununità-contribuire)

## La mia unità funzionerà?

**Se l'unità si controlla con l'app AC Freedom, molto probabilmente sì.** Il nome sul
pannello frontale conta poco: molte marche vendono unità prodotte da AUX, con la stessa
elettronica e lo stesso modulo Wi-Fi. Nell'uso quotidiano l'integrazione non ha bisogno né
dell'app né del suo account. Le unità su cui è stata scritta restano aggiunte ad AC
Freedom e funzionano con entrambe.

**Anche le unità configurate nell'app AUX Home**, l'altra app della marca con un cloud
tutto suo, sono supportate; l'accesso ad AUX Home e la configurazione tramite Bluetooth
hanno già funzionato su unità reali, e un proprietario controlla due unità con firmware
62018 via Bluetooth. Se hai un'unità del genere, che funzioni o no, faccelo sapere in
una [issue](https://github.com/maxmirazh33/aircore/issues/new/choose): è la segnalazione
di un proprietario a confermarlo.

**Funzionamento sulla rete locale confermato:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Vendute con AC Freedom o AUX Home**, secondo i manuali dei produttori o le segnalazioni
dei proprietari: ANDE, Argo, TECO, York.

**Costruite sulla stessa elettronica** — un'unità del genere va bene se ha il modulo
Wi-Fi di fabbrica e una delle due app: Abion, AC Electric, Almacom, Arielli, Baxi, Baymak,
Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux, Erisson,
Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu, Kenwood,
Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima, Neoline,
One Air, Osaka, Pioneer (prima del 2016), Quadro, Roda, Rovex, Royal Clima, RVX, Sakata,
Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard, Soling,
Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Quale modulo Wi-Fi ha l'unità

Sono tutti prodotti da Broadlink, e l'integrazione li distingue da sola. Né la marca né il
modello dicono quale modulo ha un'unità — lo stesso modello è stato venduto con moduli
diversi. Lo dice invece il numero del firmware mostrato nell'app:

| Modulo | Firmware nell'app | Nome nel router |
|---|---|---|
| più vecchio, protocollo Broadlink classico (tipo `0x4E2A`; altri tipi [in via sperimentale](#supporto-sperimentale)) | 10xxx | — |
| più recente, firmware AUX, configurato in AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| più recente, configurato in AUX Home | per esempio 71xxx | `AUX_SMT-xx-xx-xx` |

I moduli più recenti sono stati trovati in unità ANDE, Argo, AUX, Centek, Rcool, Rinnai,
Tornado e York prodotte all'incirca dal 2020.

### Supporto sperimentale

Un modulo più vecchio comunica il suo tipo Broadlink, e AC Freedom conosce più
condizionatori del tipo `0x4E2A`: sistemi multi-split e VRF, unità con passi di 0,5°,
unità senza la modalità automatica o con più velocità della ventola (tipi `0x62C0`,
`0xAF7F`, `0xAF82`, `0x621F`, `0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore
li accetta **in via sperimentale**: vengono trovati e aggiunti come qualsiasi unità e
decodificati allo stesso modo, ma nessuno è ancora stato confermato su un'unità reale. La
pagina del dispositivo di un'unità del genere riporta «Air conditioner (type 0x…,
experimental)». Che funzioni o no, faccelo sapere in una
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) con la marca e il
modello: è la segnalazione di un proprietario a rendere supportato un tipo.

**Pompe di calore, deumidificatori e condizionatori portatili** non sono ancora
decodificati. Aggiungerne uno tramite il suo indirizzo serve comunque: la schermata indica
che il suo tipo non è ancora supportato, e nel registro di Home Assistant compare un
avviso, che inizia con `AirCore: device type`, con quello che il dispositivo ha risposto.
Apri una issue
[«Another device»](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
con quella riga e il modello, e il supporto verrà costruito insieme a te.

**I condizionatori dell'app Intelligent AC** (TCL, Hyundai e altri) parlano un'altra
lingua attraverso lo stesso tipo di modulo e non sono ancora decodificati neppure loro;
aggiungerne uno tramite il suo indirizzo scrive il suo stato nel registro allo stesso
modo. Un modulo associato nell'app può essere bloccato e tenersi il suo stato; in quel
caso la riga lo dice, e una issue aiuta comunque.

### Cosa non è compatibile

- **Le pompe di calore** che scaldano l'acqua: AC Freedom controlla anche quelle, ma sono
  un altro tipo di dispositivo e non sono ancora decodificate; come aiutare è spiegato in
  [Supporto sperimentale](#supporto-sperimentale).
- **Kentatsu KSGMA26HFAN1 e Royal Clima RCI-PF40HN**: parlano un protocollo diverso.

La tua marca manca, o una di quelle elencate non ha funzionato?
[Apri una issue](https://github.com/maxmirazh33/aircore/issues/new/choose) con la marca,
il modello e il numero del firmware: l'elenco si basa su segnalazioni come questa.

## Cosa legge oltre alle impostazioni

Oltre a modalità, temperatura e ventola, l'integrazione riporta lo stato del circuito
frigorifero:

- **se il compressore sta davvero funzionando** — non «se l'unità è accesa»;
- **la potenza del compressore** in percentuale;
- **la temperatura dello scambiatore interno, dello scambiatore esterno e del
  compressore**;
- **la temperatura esterna**, dal termometro dell'unità esterna;
- **lo sbrinamento** — la pausa nel riscaldamento mentre l'unità esterna scioglie il suo
  ghiaccio;
- **codice di guasto** — il codice che l'unità segnala quando qualcosa non va, 0 finché è
  tutto a posto.

Così si vedono gli avvii reali del compressore. Sono gli avvii a usurare l'unità e a far
salire il consumo di elettricità, eppure dalla sola temperatura dell'aria si possono solo
intuire.

Modalità, temperatura impostata, velocità della ventola ed entrambe le oscillazioni sono
esposte anche come sensori oltre all'entità climate, perché Home Assistant non disegna lo
storico degli attributi di climate a parte la temperatura.

<!-- ha-marketplace:exclude-start -->
## Installazione

**Home Assistant 2026.11 e successivi:** apri Impostazioni → Marketplace, cerca
**AirCore** e installalo.

**Versioni precedenti:** cerca **AirCore** in HACS, installa l'integrazione, riavvia Home
Assistant.

Il pulsante apre quello giusto dei due:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**A mano:** copia `custom_components/aircore` nella cartella `custom_components` della
tua configurazione e riavvia Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Aggiungere un'unità

Impostazioni → Dispositivi e servizi → Aggiungi integrazione → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Le schermate e i nomi delle entità seguono la lingua di Home Assistant ed esistono in 12
lingue: inglese, russo, spagnolo, tedesco, francese, olandese, italiano, polacco,
portoghese (Brasile), turco, ceco e cinese (semplificato).

### Un'unità nella tua rete

Le unità vengono trovate in rete automaticamente: scegli la tua dall'elenco e dalle un
nome. Se un'unità resta muta (sottorete diversa, router che filtra i broadcast), inserisci
il suo indirizzo a mano: una richiesta diretta a un solo indirizzo passa, e il MAC viene
letto dal dispositivo stesso.

<details>
<summary>Screenshot: aggiunta di un'unità</summary>

![Il modulo di aggiunta elenca le unità trovate in rete; un'unità assente si aggiunge tramite il suo indirizzo.](images/add-it.png)

</details>

Una volta aggiunta un'unità, le altre non hanno bisogno della finestra di dialogo. A ogni
avvio l'integrazione cerca in rete e mette le unità trovate sotto **Rilevato** nella
pagina Dispositivi e servizi, dove a ciascuna basta un nome. Lì compare anche un'unità
appena entrata nella rete Wi-Fi, e così pure un'unità che il router ha spostato a un altro
indirizzo — viene riconosciuta dal suo MAC e il nuovo indirizzo viene salvato.

### Il codice di accesso di un modulo più recente

Un modulo più recente cifra la connessione con un codice di accesso e lo consegna una sola
volta: il firmware 52xxx dopo ogni accensione, i firmware successivi solo mentre il modulo
viene configurato. L'integrazione lo prende quando l'unità viene aggiunta e lo conserva.
Un'unità configurata in AC Freedom di solito si aggiunge subito: secondo la segnalazione di
un proprietario, l'app raggiunge l'unità tramite il cloud e lascia stare il codice di
accesso.

Un modulo che si tiene il codice di accesso lo ha già consegnato, molto probabilmente
all'app che lo ha configurato. La schermata propone allora due strade:

- **Accedi ad AUX Home e recuperalo da lì** — l'integrazione accede una volta, trova
  l'unità dal suo MAC e prende il codice di accesso che il cloud AUX Home conserva per lei.
  L'email e la password servono solo per quella richiesta e non vengono salvate; da lì in
  poi l'unità viene raggiunta in locale. Un account AUX Home resta connesso su un solo
  dispositivo alla volta, quindi l'app sul telefono viene disconnessa e bisogna accedere di
  nuovo.
- **Inserisci il codice di accesso** — dieci caratteri, come li mostra il cloud AUX Home,
  o venti cifre esadecimali.

Con il firmware 52xxx funziona anche togliere la corrente all'unità per un minuto e
aggiungerla di nuovo.

Un modulo che non risponde a nessuno dei modi sopra resta raggiungibile via Bluetooth.
Un modulo vincolato all'app AUX Home accetta lì una sessione da chiunque — la chiave di
sessione è custodita dal firmware, non da un segreto — e sblocca il controllo al codice
che AUX Home elenca. Quando il codice non apre nessuna sessione in rete e il modulo è a
portata del Bluetooth di Home Assistant, l'unità viene aggiunta via Bluetooth: da quel
momento viene interrogata tramite un collegamento Bluetooth mantenuto tra
un'interrogazione e l'altra, e la voce ha bisogno che il modulo sia visto via Bluetooth
all'avvio di Home Assistant. In un Home Assistant senza Bluetooth proprio lo fa un ESP32
in veste di proxy Bluetooth vicino all'unità. Con il firmware 62018, secondo la
segnalazione di un proprietario, per questa via funzionano sia lo stato sia i comandi;
se funziona o no con la tua unità, scrivilo in una
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Un'unità non ancora sul Wi-Fi: tramite Bluetooth

Un modulo più recente con Bluetooth (firmware 62xxx e i moduli di AUX Home) può essere
configurato da Home Assistant stesso, senza alcuna app del produttore:

1. Metti l'unità in modalità di configurazione Wi-Fi con il telecomando, come chiede l'app
   del produttore quando si aggiunge un'unità.
2. Home Assistant la rileva tramite il suo adattatore Bluetooth o un proxy Bluetooth e la
   propone sotto **Rilevato** — oppure sceglila nell'elenco della schermata, dove è indicata
   come «Bluetooth: non ancora sul Wi-Fi».
3. Inserisci un nome, la rete a 2,4 GHz e la sua password.

Il modulo risponde con il suo codice di accesso, entra nella rete, e l'integrazione lo
aggiunge appena compare — oppure chiede il suo indirizzo quando Home Assistant non lo rileva
dietro un router. Il modulo resta libero da qualsiasi account del produttore e può essere
aggiunto all'app AUX Home anche in seguito. Alcuni firmware danno al modulo un nuovo codice
di accesso quando l'app lo configura; AirCore lo chiede allora al modulo, e se l'app lo ha
preso per prima, l'unità si aggiunge di nuovo con **Accedi ad AUX Home e recuperalo da
lì**.

La configurazione via Bluetooth ha già funzionato su un modulo con firmware 62018: ha
accettato la rete e consegnato il suo codice. Se funziona o no con la tua unità, faccelo
sapere in una [issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Dietro un router

Quando Home Assistant raggiunge un'unità attraverso un router (un'altra VLAN o sottorete),
la porta del suo modulo deve passare in entrambe le direzioni: UDP 80 per il modulo più
vecchio, TCP 12416 per quello più recente. Per un modulo più recente viene chiesto anche
l'indirizzo MAC: la connessione è cifrata con esso, e attraverso un router niente lo
rivela. Lo mostra l'elenco dei client del router.

Nessuno trova un'unità del genere quando il suo indirizzo cambia. Apri i tre puntini
accanto a lei nella pagina dell'integrazione, scegli **Riconfigura** e inserisci il nuovo
indirizzo: la schermata controlla che lì risponda la stessa unità.

## Se un'unità non si riesce ad aggiungere

| Cosa dice la schermata | Cosa significa e cosa fare |
|---|---|
| Il dispositivo non risponde | Nessuno ha risposto alla richiesta. La porta UDP 80 (modulo più vecchio) o TCP 12416 (quello più recente) deve passare tra l'unità e Home Assistant; un ping riuscito non lo dimostra. |
| …non è ancora supportato | Ha risposto un dispositivo Broadlink, ma AirCore non sa ancora decodificarne il tipo. Quello che ha risposto è nel registro, in un avviso che inizia con `AirCore: device type`: apri una issue [«Another device»](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) con quella riga e il modello. |
| Il modulo rifiuta il controllo locale: è bloccato nell'app del produttore | L'app con cui l'unità è stata configurata ha bloccato il suo modulo, che non lascia entrare nessun altro. Aggiungi di nuovo l'unità in AC Freedom e interrompi la configurazione appena si è collegata alla rete, prima che l'app chieda una stanza; oppure togli il blocco nell'app BroadLink (apri l'unità, … in alto a destra, «Lock device»). |
| …non ha permesso all'integrazione di leggere l'unità | Un modulo più recente ha accettato la connessione e poi non ha risposto più nulla. Se hai inserito il MAC a mano, controllalo; altrimenti apri una issue con il log di debug. |
| Il modulo non ha accettato questo codice di accesso | Il codice inserito non è quello del modulo: controllalo e riprova. |
| Il modulo non ha accettato il codice di accesso del cloud AUX Home · L'unità non ha accettato il codice di accesso che lei stessa ha fornito tramite Bluetooth | Il modulo ha rifiutato un codice che dovrebbe conoscere: apri una issue con il log di debug. |
| AUX Home ha rifiutato l'email o la password | Controllali: sono gli stessi con cui accedi all'app AUX Home. AirCore cerca l'account su tutti i server regionali; il paese decide solo quale interrogare per primo. |
| AUX Home ha rifiutato l'accesso: … | La schermata mostra il motivo indicato dal server. Un account creato con un numero di telefono, Google o Facebook deve prima avere una password impostata nell'app AUX Home; dopo tentativi falliti, accedi una volta nell'app e poi riprova. |
| Questo account non ha nessun condizionatore con questo indirizzo MAC | Accedi con l'account a cui è aggiunta l'unità (vale anche un'unità condivisa). |
| L'unità ha accettato la rete ma ha tenuto per sé il codice di accesso | L'unità non era in modalità di configurazione. Reimposta il suo Wi-Fi con il telecomando e riprova. |

**Un'unità aggiunta ad AC Freedom resta muta.** Con alcuni firmware il modulo smette di
rispondere sulla rete locale appena l'unità viene aggiunta all'app. Alcuni proprietari
riferiscono che aiuta questo: eliminare l'unità nell'app, reimpostare il suo modulo Wi-Fi
e seguire l'abbinamento dell'app solo finché l'unità entra nella rete Wi-Fi, senza
completare il passaggio «aggiungi dispositivo».

Per vedere ogni passaggio della connessione mentre si aggiunge un'unità, attiva il
registro di debug senza riavviare: in Strumenti per sviluppatori → Azioni passa alla
modalità YAML ed esegui:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Poi riprova e guarda il registro. Per un'unità già aggiunta, **Registro di debug (ogni
passaggio e i frame grezzi)** nelle opzioni dell'integrazione fa lo stesso e lo disattiva
di nuovo.

Il codice di accesso del modulo non viene mai scritto nel registro; il MAC sì, mascheralo
se pubblichi il log.

## Opzioni

Il pulsante «Configura» dell'integrazione:

| Opzione | Predefinito | Perché |
|---|---|---|
| Lettura delle impostazioni, secondi | 30 | modalità, temperatura impostata e ventola cambiano di rado |
| Lettura dei sensori, secondi | 30 | temperatura e compressore arrivano in una richiesta separata |
| Sensori, interruttori e limite di potenza | attivo | disattivato lascia solo l'entità climate |
| Timeout di risposta, secondi | 5 | aumentalo se l'unità è lontana dall'access point |
| Registro di debug (ogni passaggio e i frame grezzi) | disattivo | scrive subito nel registro ogni passaggio di AirCore e i frame grezzi di ogni interrogazione, senza configuration.yaml né riavvio; disattivato, il registro torna com'era |
| Offrire di nuovo le funzioni rifiutate dall'unità | disattivato | compare quando l'unità ha rifiutato una funzione, vedi sotto |

## Entità

Un dispositivo per condizionatore:

- **climate** — modalità (raffreddamento, riscaldamento, deumidificazione, ventilazione,
  auto), temperatura impostata a passi di 0,5°, velocità della ventola (auto, bassa,
  media, alta, silenzioso, turbo), alette verticali (oscillazione, auto e cinque posizioni
  fisse) e oscillazione orizzontale (on/off);
- **sensori** — temperatura dell'aria, temperatura dello scambiatore interno, potenza del
  compressore, temperatura esterna, temperatura dello scambiatore esterno, temperatura
  del compressore, e inoltre modalità, temperatura impostata, velocità della ventola ed
  entrambe le oscillazioni per lo storico;
- **sensori binari** — compressore in funzione, sbrinamento;
- **sensore diagnostico** — codice di guasto;
- **interruttori** — display, modalità notte, modalità risparmio, ionizzatore,
  autopulizia, asciugatura dopo lo spegnimento, termometro del telecomando (iFeel),
  riscaldamento ausiliario, limite di potenza;
- **interruttori di funzioni che hanno pochi modelli** — blocco bambini, flusso d'aria comfort,
  raffrescamento senza correnti d'aria, aria fresca, rilevamento presenza, indicatore
  qualità dell'aria (la spia di un modello con modulo di aria fresca che mostra quanto è
  pulita l'aria); un'unità che non ne ha una la rifiuta, vedi sotto;
- **pulsante** — verifica funzioni;
- **numero** — livello del limite di potenza.

<details>
<summary>Screenshot: la pagina del dispositivo</summary>

![La pagina del dispositivo di un'unità.](images/device-it.png)

</details>

**I termometri dell'unità esterna** ci sono nelle unità inverter. Un'unità che non li ha
non invia nulla al loro posto, e il sensore resta vuoto. Pochi minuti dopo lo spegnimento
dell'unità la sua parte esterna tace, e tutte e tre le letture restano com'erano finché
non si fa sentire di nuovo: una volta ogni qualche ora, o quando l'unità viene accesa. Un
compressore che segna trenta gradi un'ora dopo l'arresto è proprio un residuo del genere.
Col freddo la parte esterna si sveglia anche ogni qualche ora mentre l'unità è spenta, e
la temperatura del compressore sale da sola; due stanze possono differire di dieci gradi,
perché ogni sensore tiene l'ultima lettura della propria unità.

**La modalità risparmio** è il tasto ECO del telecomando. L'unità la accetta in
raffreddamento; in riscaldamento e in ventilazione riporta da sola l'interruttore su
spento.

**Il riscaldamento ausiliario** è la resistenza elettrica che alcune unità hanno accanto
alla pompa di calore. L'unità lo tiene acceso solo in modalità riscaldamento: in qualsiasi
altra modalità, o da spenta, riporta da sola l'interruttore su spento.

**Il limite di potenza** impedisce al compressore di un'unità inverter di superare la
quota scelta della sua potenza massima, dal 30 al 100 %. Scegliere un livello attiva il
limite; l'unità dimentica il livello appena il limite viene disattivato. Un'unità limitata
può non raggiungere la temperatura impostata con un gelo o un caldo forti. Non tutte le
unità inverter ce l'hanno: tra quelle su cui è stato provato, un'unità AUX mantiene il
limite, mentre quelle Zanussi lo lasciano cadere e riportano l'interruttore su spento.

**Le funzioni senza un comando proprio** — gradi Fahrenheit sul display, l'orologio
dell'unità e il resto — restano come le hanno impostate il telecomando o l'app: un
comando da Home Assistant rimanda invariati i bit che qui non hanno un nome.

La pagina del dispositivo mostra anche la versione del firmware del modulo Wi-Fi, quando
il modulo la comunica.

### Quando all'unità manca una funzione

Le unità sono diverse: a una manca lo ionizzatore, a un'altra la resistenza elettrica,
un'unità senza inverter non ha termometri nell'unità esterna. Il protocollo non dice
quali funzioni abbia un'unità, quindi ogni unità riceve tutte le entità e AirCore le
restringe da sé:

- **Una funzione che non si addice allo stato dell'unità** non si può accendere, e Home
  Assistant dice perché: la modalità risparmio solo in raffrescamento e non insieme al
  limite di potenza, il riscaldamento ausiliario solo in riscaldamento, la modalità notte
  solo in raffrescamento, deumidificazione e riscaldamento, il flusso d'aria comfort né in
  riscaldamento né in automatico, il raffrescamento senza correnti d'aria solo in
  raffrescamento, l'autopulizia solo a unità spenta, lo ionizzatore, iFeel, il blocco
  bambini e il rilevamento presenza solo a unità accesa e, con il blocco bambini attivo,
  nient'altro che il blocco. L'indicatore qualità dell'aria funziona solo con l'aria
  fresca attiva. L'interruttore resta com'è. Un'automazione cambia prima la modalità, o lo
  fa nella stessa azione.
- **Una funzione che manca all'unità** si scopre subito: dopo l'accensione di una
  funzione, AirCore rilegge l'unità due volte in pochi secondi, e una funzione che l'unità
  ha scartato diventa non disponibile, con una notifica che dice quale e su quale unità.
  Se in seguito l'unità la segnala attiva, impostata dal telecomando per esempio, viene di
  nuovo offerta; **Offrire di nuovo le funzioni rifiutate dall'unità** nelle opzioni
  dimentica tutto questo.
- **Verifica funzioni**, nella pagina del dispositivo, lo scopre subito: accende e
  spegne subito ogni funzione adatta alla modalità attuale e ricorda ciò che l'unità
  mantiene. Accensione e modalità restano come sono, quindi una funzione di un'altra
  modalità si verifica premendo di nuovo in quella modalità; l'autopulizia è esclusa,
  perché avvia un ciclo che congela lo scambiatore interno. L'unità emette un bip a ogni
  comando. Una funzione che l'unità ha segnalato attiva non viene mai considerata
  assente.
- **Un sensore senza termometro dietro** resta vuoto o mostra un valore che non cambia
  mai. **Sbrinamento** resta spento su un'unità che non sbrina mai.

<details>
<summary>Screenshot: il risultato di «Verifica funzioni»</summary>

![La notifica di «Verifica funzioni»: quali funzioni ha l'unità, quali le mancano e ora sono nascoste, e quali non sono state verificate in questa modalità.](images/check-it.png)

</details>

Un'entità che alla tua unità non serve si può disattivare nella pagina del dispositivo.
Lasciata com'è, non fa danni.

## Esempi

La maggior parte viene da automazioni che girano ogni giorno in una casa con tre di queste
unità, ridotte all'essenziale. I nomi delle entità sono segnaposto: Home Assistant li
costruisce dal nome che hai dato all'unità, quindi controlla quelli esatti nell'elenco
delle entità.

### Raffreddare la stanza finché c'è qualcuno

Un sensore di presenza sa meglio di un orario quando una stanza ha bisogno di fresco.
Accendi quando la presenza dura da due minuti e nella stanza fa caldo, spegni cinque
minuti dopo che tutti se ne sono andati:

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

Decidere in base alla temperatura della stanza stessa, e non al meteo, evita di
raffreddare ancora una stanza che è già fresca.

### Non spegnere sotto carico

Fermarsi ad alta potenza è più pesante per il compressore che fermarsi a bassa potenza.
Quando la stanza si svuota, lascia prima scendere la potenza:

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

### Autopulizia in base alle ore del compressore, non al calendario

Il ciclo di autopulizia fa congelare lo scambiatore interno e poi lo scongela, lavando via
la polvere. È rumoroso e raffredda la stanza, e conviene lanciarlo dopo un lavoro vero —
in inverno un'unità che riscalda soltanto non ne ha bisogno ogni mese. Conta le ore in cui
il compressore ha davvero lavorato e avvia il ciclo in un pomeriggio mite, quando l'unità
è spenta e la stanza è vuota:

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

Contare in base a «l'unità è in raffreddamento» sarebbe sbagliato: un termostato tiene
un'unità in raffreddamento per ore con il compressore fermo. Il sensore del compressore
mostra come stanno davvero le cose.

### Display spento e ventola silenziosa per la notte

Il display dell'unità illumina una camera da letto buia, e ogni cambio della ventola
emette un bip. Di notte spegni il display e metti la ventola su silenzioso, al mattino
torna indietro:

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

Una tenda che si chiude o un interruttore «si dorme» è un trigger migliore dell'orologio,
se ne hai uno.

### Avvisare se lo scambiatore gela

Uno scambiatore che resta sotto zero indica un filtro intasato o poco refrigerante:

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

### Contare gli avvii del compressore al giorno

Sono gli avvii, non le ore di funzionamento, a usurare il compressore. L'unità non ha un
contatore del genere, ma è facile costruirlo:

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

Lo stesso helper in modalità `time` mostra quante ore ha lavorato oggi il compressore.

## Privacy e rete

- **L'uso quotidiano è locale.** Letture e comandi passano solo tra Home Assistant e
  l'unità, sulla rete locale o via Bluetooth. Niente viene inviato a nessun cloud.
- **Il cloud AUX Home viene interpellato una volta**, e solo se scegli di accedere quando
  un modulo più recente si tiene il codice di accesso. L'email e la password vanno al
  server di AUX per quella sola richiesta e non vengono salvate.
  AirCore non è un prodotto AUX: AUX può cambiare il suo cloud in qualsiasi momento, e
  questa via può allora smettere di funzionare. Il controllo locale non ne dipende.
- **Il Bluetooth si usa per due cose**: configurare un'unità e controllare un'unità
  aggiunta via Bluetooth. Durante la configurazione la rete Wi-Fi e la sua password
  vanno al modulo via Bluetooth; Home Assistant non conserva né l'una né l'altra. Al
  modulo vengono dati anche gli indirizzi del cloud AUX Home che userebbe comunque.
- **Cosa viene salvato**: l'indirizzo, il MAC e, per un modulo più recente, il suo codice
  di accesso, nella voce di configurazione dell'unità. La diagnostica esclude l'indirizzo,
  il MAC e il codice di accesso.

I protocolli locali di questi moduli sono serrature deboli: chiunque possa raggiungere
un'unità in rete può controllarla, con questa integrazione o senza. Vedi
[SECURITY.md](../SECURITY.md).

## Rimozione

Impostazioni → Dispositivi e servizi → **AirCore** → tre puntini accanto all'unità →
«Elimina». Le entità e il dispositivo spariscono insieme alla voce. L'unità stessa non
perde nulla: l'integrazione non vi salva alcuna impostazione e non richiede alcun
disaccoppiamento.

Per rimuovere del tutto l'integrazione, elimina `custom_components/aircore` (o rimuovila
in HACS o nel Marketplace) e riavvia Home Assistant.

## Limitazioni note

**I timer** non sono disponibili. Il frame delle impostazioni contiene sì il timer del
telecomando — ore, minuti e un bit che lo arma — ma rimandarlo lo riarmerebbe a ogni
comando, quindi AirCore lo esclude da ciò che scrive.

**iFeel** si può attivare e disattivare, ma fornire all'unità le letture di un tuo sensore
è impossibile — il protocollo non ha un comando per scrivere una temperatura esterna. Con
iFeel attivo, l'unità prende la temperatura dal suo telecomando.

**Le letture oltre quanto il componente può raggiungere** (uno scambiatore sopra 80 °C,
l'aria esterna sopra 70 °C, un compressore sopra 95 °C) vengono scartate: ogni tanto
l'unità invia un pacchetto corrotto in cui diversi valori saltano insieme e tornano un
secondo dopo. I limiti sono larghi di proposito: il riscaldamento porta uno scambiatore
oltre i cinquanta gradi, e verso il basso non si taglia nulla, perché uno scambiatore che
gela va davvero sotto zero.

**Le alette orizzontali** hanno solo due stati — in oscillazione o no. Le posizioni
intermedie non vengono riportate, anche se il telecomando può fermarle in qualsiasi punto.

**La versione del firmware** non viene mostrata per i moduli più recenti: non hanno una
richiesta che la restituisca.

**Il consumo di energia** che mostrano le app dei produttori è una statistica del cloud;
l'unità non lo comunica sulla rete locale.

**I campi del compressore** vengono letti da una disposizione dei byte che può variare tra
le marche. Una lettura che contraddice lo stato dell'unità viene scartata invece di essere
mostrata come un numero plausibile ma sbagliato: un compressore dato in funzione mentre
l'unità è spenta viene mostrato fermo, e una lettura di un termometro oltre quanto il
componente può raggiungere lascia vuoto il suo sensore.

## Come funziona

Il modulo più vecchio parla il protocollo Broadlink classico sulla porta UDP 80. I moduli
più recenti portano le stesse richieste all'unità sulla porta TCP 12416, in sessioni
cifrate con il codice di accesso del modulo e il suo MAC, e ricevono la rete Wi-Fi via
Bluetooth mentre vengono configurati. Frame, chiavi e messaggio di configurazione sono
descritti in [docs/PROTOCOL.md](PROTOCOL.md).

## Segnalare un'unità, contribuire

Un'unità che funziona, una che non funziona, un'idea — i
[moduli delle issue](https://github.com/maxmirazh33/aircore/issues/new/choose) chiedono
ciò che serve. Come preparare i test, le traduzioni e il resto è spiegato in
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Licenza

MIT

AirCore è un progetto indipendente, non realizzato, approvato o supportato da Broadlink,
AUX o dai produttori delle unità. I loro nomi servono solo a dire con quali dispositivi e
app funziona.
