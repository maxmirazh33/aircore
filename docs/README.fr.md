![Contrôle local des climatiseurs Broadlink pilotés par l'application AC Freedom ou AUX Home, dans Home Assistant](images/banner-fr.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · **Français** · [Nederlands](README.nl.md) · [Italiano](README.it.md) · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore parle directement au climatiseur, sur votre propre réseau : le module Wi-Fi
Broadlink d'origine de l'appareil répond lui-même à Home Assistant. Pas de cloud du
fabricant, pas de compte, pas de broker MQTT, pas de passerelle, rien à flasher ni à
souder.

- **Fonctionne sans internet.** Quand le cloud du fabricant est en panne, lent ou fermé
  pour de bon, ou que la connexion internet est coupée, l'appareil fait toujours ce que
  Home Assistant lui demande.
- **Rapide.** Une commande va droit à l'appareil, sans aller-retour par un serveur à
  l'étranger, et l'état vient de l'appareil lui-même.
- **Rien ne sort de la maison.** Vos températures, vos horaires et vos moments de
  présence ne sont envoyés à personne.
- **Le matériel d'origine reste tel quel.** Aucune carte à acheter, aucun firmware à
  remplacer ; l'application du fabricant peut continuer à fonctionner en parallèle.
- **En 12 langues.** L'interface dans Home Assistant y est traduite, tout comme ce
  README.

Sont concernés les appareils AUX et les nombreuses marques construites sur du matériel
AUX.

<details>
<summary>Capture d'écran : un appareil chauffe une chambre</summary>

![Un appareil chauffe une chambre : relevés réels d'un après-midi d'hiver, avec le compresseur qui démarre, tourne à pleine puissance puis se stabilise.](images/dashboard-fr.png)

</details>

- [Mon appareil fonctionnera-t-il ?](#mon-appareil-fonctionnera-t-il-)
- [Ce qu'il lit en plus des réglages](#ce-quil-lit-en-plus-des-réglages)
- [Installation](#installation)
- [Ajouter un appareil](#ajouter-un-appareil)
- [Si un appareil ne peut pas être ajouté](#si-un-appareil-ne-peut-pas-être-ajouté)
- [Options](#options)
- [Entités](#entités)
- [Exemples](#exemples)
- [Confidentialité et réseau](#confidentialité-et-réseau)
- [Suppression](#suppression)
- [Limitations connues](#limitations-connues)
- [Fonctionnement](#fonctionnement)
- [Signaler un appareil, contribuer](#signaler-un-appareil-contribuer)

## Mon appareil fonctionnera-t-il ?

**Si l'appareil se pilote avec l'application AC Freedom, il y a de fortes chances que
oui.** Le nom sur la façade compte peu : de nombreuses marques vendent des appareils
fabriqués par AUX, avec la même électronique et le même module Wi-Fi. Au quotidien,
l'intégration n'a besoin ni de l'application ni de son compte. Les appareils sur
lesquels elle a été écrite restent ajoutés à AC Freedom et fonctionnent des deux côtés.

**Les appareils configurés dans l'application AUX Home**, l'autre application de la
marque, avec son propre cloud, sont également pris en charge ; la connexion à AUX Home
et la configuration par Bluetooth ont déjà fonctionné sur des appareils réels, et un
propriétaire commande deux appareils avec le firmware 62018 par Bluetooth. Si vous avez
un tel appareil, qu'il fonctionne ou non, merci de le signaler dans une
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) : c'est le retour d'un
propriétaire qui le confirme.

**Fonctionnement sur le réseau local confirmé :** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Vendus avec AC Freedom ou AUX Home**, d'après les notices des fabricants ou les retours
de propriétaires : ANDE, Argo, TECO, York.

**Construits sur la même électronique** — un tel appareil convient s'il est livré avec le
module Wi-Fi d'origine et l'une des deux applications : Abion, AC Electric, Almacom,
Arielli, Baxi, Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin,
Energolux, Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON,
Ishimatsu, Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe,
Neoclima, Neoline, One Air, Osaka, Pioneer (avant 2016), Quadro, Roda, Rovex, Royal
Clima, RVX, Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow
Leopard, Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma,
Zephir.

### Quel module Wi-Fi équipe l'appareil

Tous sont fabriqués par Broadlink, et l'intégration les distingue d'elle-même. Ni la
marque ni le modèle n'indiquent quel module équipe un appareil — le même modèle a été
vendu avec des modules différents. Le numéro de firmware affiché dans l'application, lui,
l'indique :

| Module | Firmware dans l'application | Nom dans le routeur |
|---|---|---|
| ancien, protocole Broadlink classique (type `0x4E2A` ; autres types [à titre expérimental](#prise-en-charge-expérimentale)) | 10xxx | — |
| récent, firmware AUX, configuré dans AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| récent, configuré dans AUX Home | par exemple 71xxx | `AUX_SMT-xx-xx-xx` |

Les modules récents ont été rencontrés sur des appareils ANDE, Argo, AUX, Centek, Rcool,
Rinnai, Tornado et York fabriqués depuis 2020 environ.

### Prise en charge expérimentale

Un ancien module indique son type Broadlink, et AC Freedom connaît d'autres climatiseurs
que le type `0x4E2A` : systèmes multi-split et VRF, appareils réglables par pas de 0,5°,
appareils sans mode auto ou avec davantage de vitesses de ventilation (types `0x62C0`,
`0xAF7F`, `0xAF82`, `0x621F`, `0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore
les accepte **à titre expérimental** : ils sont trouvés et ajoutés comme n'importe quel
appareil et décodés de la même façon, mais aucun n'a encore été confirmé sur un appareil
réel. La page d'un tel appareil affiche « Air conditioner (type 0x…, experimental) ».
Qu'il fonctionne ou non, merci de le signaler dans une
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) avec la marque et le
modèle : c'est le retour d'un propriétaire qui fait d'un type un type pris en charge.

**Les pompes à chaleur, les déshumidificateurs et les climatiseurs mobiles** ne sont pas
encore décodés. Les ajouter par leur adresse reste utile : le formulaire indique que leur
type n'est pas encore pris en charge, et le journal de Home Assistant reçoit un
avertissement, commençant par `AirCore: device type`, avec ce que l'appareil a répondu.
Ouvrez une issue
[« Another device »](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
avec cette ligne et le modèle, et la prise en charge se construira avec vous.

**Les climatiseurs de l'application Intelligent AC** (TCL, Hyundai et d'autres) parlent
une autre langue à travers le même type de module et ne sont pas encore décodés non plus ;
en ajouter un par son adresse écrit son état dans le journal de la même façon. Un module
associé dans l'application peut être verrouillé et garder son état pour lui ; la ligne du
journal le dit alors, et une issue aide quand même.

### Ce qui ne convient pas

- **Les pompes à chaleur** qui chauffent l'eau : AC Freedom les pilote aussi, mais ce sont
  des appareils d'un autre genre, pas encore décodés ; comment aider est expliqué dans
  [Prise en charge expérimentale](#prise-en-charge-expérimentale).
- **Kentatsu KSGMA26HFAN1 et Royal Clima RCI-PF40HN** : ils parlent un autre protocole.

Votre marque manque, ou une marque de la liste n'a pas fonctionné ? Merci
d'[ouvrir une issue](https://github.com/maxmirazh33/aircore/issues/new/choose) avec la
marque, le modèle et le numéro de firmware : la liste est tenue à jour grâce à ces
retours.

## Ce qu'il lit en plus des réglages

En plus du mode, de la température et du ventilateur, l'intégration rapporte l'état du
circuit frigorifique :

- **si le compresseur tourne réellement** — et non « l'appareil est-il allumé » ;
- **la puissance du compresseur** en pourcentage ;
- **la température de l'échangeur intérieur, de l'échangeur extérieur et du
  compresseur** ;
- **la température extérieure**, mesurée par le thermomètre de l'unité extérieure ;
- **le dégivrage** — la pause du chauffage pendant que l'unité extérieure fait fondre
  son givre ;
- **code de panne** — le code que l'appareil signale en cas de problème, 0 tant que tout
  va bien.

Les vrais démarrages du compresseur deviennent ainsi visibles. Ce sont eux qui usent
l'appareil et font la consommation d'électricité, alors qu'à partir de la seule
température de l'air on ne peut que les deviner.

Le mode, la consigne, la vitesse du ventilateur et les deux oscillations sont aussi
exposés comme capteurs en plus de l'entité climate, car Home Assistant ne trace pas
d'historique pour les attributs de climate autres que la température.

<!-- ha-marketplace:exclude-start -->
## Installation

**Home Assistant 2026.11 et plus récent :** ouvrez Paramètres → Marketplace, cherchez
**AirCore** et installez-le.

**Versions plus anciennes :** cherchez **AirCore** dans HACS, installez l'intégration,
redémarrez Home Assistant.

Le bouton ouvre celui des deux qui convient :

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Manuellement :** copiez `custom_components/aircore` dans le dossier
`custom_components` de votre configuration et redémarrez Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Ajouter un appareil

Paramètres → Appareils et services → Ajouter une intégration → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Les formulaires et les noms des entités suivent la langue de Home Assistant et existent
en 12 langues : anglais, russe, espagnol, allemand, français, néerlandais, italien,
polonais, portugais (Brésil), turc, tchèque et chinois (simplifié).

### Un appareil sur votre réseau

Les appareils sont trouvés automatiquement sur le réseau : choisissez le vôtre dans la
liste et donnez-lui un nom. Si un appareil reste muet (autre sous-réseau, routeur qui
filtre la diffusion), saisissez son adresse à la main : une requête adressée à une seule
adresse passe, et l'adresse MAC est lue sur l'appareil lui-même.

<details>
<summary>Capture d'écran : ajout d'un appareil</summary>

![Le formulaire d'ajout liste les appareils trouvés sur le réseau ; un appareil absent s'ajoute par son adresse.](images/add-fr.png)

</details>

Une fois un appareil ajouté, les autres n'ont plus besoin de la boîte de dialogue. À
chaque démarrage, l'intégration cherche sur le réseau et place les appareils trouvés
sous **Découvertes** sur la page Appareils et services, où il suffit de donner un nom à
chacun. Un appareil qui vient de rejoindre le réseau Wi-Fi y apparaît aussi, tout comme un
appareil que le routeur a déplacé vers une autre adresse — il est reconnu à son adresse
MAC et la nouvelle adresse est enregistrée.

### Le code d'accès d'un module récent

Un module récent chiffre sa connexion avec un code d'accès et ne remet ce code qu'une
seule fois : le firmware 52xxx après chaque mise sous tension, les firmwares plus récents
seulement pendant la configuration du module. L'intégration le récupère à l'ajout de
l'appareil et le conserve. Un appareil configuré dans AC Freedom s'ajoute généralement
tout de suite : d'après le retour d'un propriétaire, l'application joint l'appareil par
le cloud et ne touche pas au code d'accès.

Un module qui garde son code d'accès l'a déjà remis, très probablement à l'application
qui l'a configuré. Le formulaire propose alors deux façons de continuer :

- **Se connecter à AUX Home et le récupérer là-bas** — l'intégration se connecte une
  fois, trouve l'appareil par son adresse MAC et récupère le code d'accès que le cloud
  AUX Home conserve pour lui. L'e-mail et le mot de passe servent à cette seule requête
  et ne sont pas enregistrés ; ensuite l'appareil est joint en local. Un compte AUX Home
  ne reste connecté que sur un appareil à la fois : l'application du téléphone est donc
  déconnectée et il faudra s'y reconnecter.
- **Saisir le code d'accès** — dix caractères, tels que le cloud AUX Home les affiche, ou
  vingt chiffres hexadécimaux.

Avec le firmware 52xxx, couper l'alimentation de l'appareil pendant une minute puis
l'ajouter à nouveau fonctionne aussi.

Un module qui ne répond à aucune des méthodes ci-dessus reste atteignable en Bluetooth.
Un module lié à l'application AUX Home y accepte une session de n'importe qui — la clé
de la session est gardée par le firmware, pas par un secret — et ouvre la commande au
code d'accès qu'AUX Home liste. Quand le code d'accès n'ouvre aucune session par le
réseau et que le module est à la portée du Bluetooth de Home Assistant, l'appareil est
ajouté en Bluetooth : à partir de là, il est interrogé par une liaison Bluetooth gardée
entre les interrogations, et l'entrée a besoin que le module soit vu en Bluetooth au
démarrage de Home Assistant. Sur un Home Assistant sans Bluetooth propre, un ESP32 en
proxy Bluetooth près de l'appareil le fait. Avec le firmware 62018, l'état et les
commandes fonctionnent par cette voie, d'après le retour d'un propriétaire ; dites dans
une [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) si elle fonctionne
ou non avec votre appareil.

### Un appareil pas encore en Wi-Fi : par Bluetooth

Un module récent avec Bluetooth (firmware 62xxx et les modules d'AUX Home) peut être
configuré par Home Assistant lui-même, sans application du fabricant :

1. Mettez l'appareil en mode de configuration Wi-Fi avec sa télécommande, comme
   l'application du fabricant le demande lors de l'ajout d'un appareil.
2. Home Assistant le détecte par son adaptateur Bluetooth ou un proxy Bluetooth et le
   propose sous **Découvertes** — ou choisissez-le dans la liste du formulaire, où il est
   marqué « Bluetooth : pas encore en Wi-Fi ».
3. Saisissez un nom, le réseau 2,4 GHz et son mot de passe.

Le module répond avec son code d'accès, rejoint le réseau, et l'intégration l'ajoute dès
qu'il y apparaît — ou demande son adresse quand Home Assistant ne le détecte pas derrière
un routeur. Le module reste libre de tout compte de fabricant et peut encore être ajouté à
l'application AUX Home plus tard. Certains firmwares donnent au module un nouveau code
d'accès quand l'application le configure ; AirCore le demande alors au module, et si
l'application l'a pris la première, l'appareil est ajouté à nouveau avec **Se connecter à
AUX Home et le récupérer là-bas**.

La configuration en Bluetooth a déjà fonctionné sur un module au firmware 62018 : il a
accepté le réseau et remis son code d'accès. Qu'elle fonctionne ou non avec votre
appareil, merci de le signaler dans une
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Derrière un routeur

Quand Home Assistant joint un appareil à travers un routeur (autre VLAN ou sous-réseau),
le port de son module doit passer dans les deux sens : UDP 80 pour l'ancien module, TCP
12416 pour le récent. Pour un module récent, l'adresse MAC est demandée aussi : la
connexion est chiffrée avec elle, et à travers un routeur rien ne la révèle. La liste des
clients du routeur l'affiche.

Rien ne retrouve un tel appareil quand son adresse change. Ouvrez les trois points à côté
de lui sur la page de l'intégration, choisissez **Reconfigurer** et saisissez la nouvelle
adresse : le formulaire vérifie que c'est bien le même appareil qui y répond.

## Si un appareil ne peut pas être ajouté

| Ce que dit le formulaire | Ce que cela signifie et que faire |
|---|---|
| L'appareil ne répond pas | Personne n'a répondu à la requête. Le port UDP 80 (ancien module) ou TCP 12416 (récent) doit passer entre l'appareil et Home Assistant ; un ping réussi ne le prouve pas. |
| …n'est pas encore pris en charge | Un appareil Broadlink a répondu, mais AirCore ne sait pas encore décoder son type. Ce qu'il a répondu se trouve dans le journal, dans un avertissement qui commence par `AirCore: device type` : merci d'ouvrir une issue [« Another device »](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) avec cette ligne et le modèle. |
| Le module refuse le contrôle local : il est verrouillé dans l'application du fabricant | L'application qui a configuré l'appareil a verrouillé son module, qui ne laisse plus entrer personne d'autre. Ajoutez de nouveau l'appareil dans AC Freedom et interrompez la configuration dès qu'il a rejoint le réseau, avant que l'application ne demande une pièce ; ou levez le verrou dans l'application BroadLink (ouvrez l'appareil, … en haut à droite, « Lock device »). |
| …n'a pas laissé l'intégration lire l'appareil | Un module récent a accepté la connexion puis n'a plus rien répondu. Si vous avez saisi l'adresse MAC, vérifiez-la ; sinon, merci d'ouvrir une issue avec le journal de débogage. |
| Le module n'a pas accepté ce code d'accès | Le code saisi n'est pas celui du module : vérifiez-le et réessayez. |
| Le module n'a pas accepté le code d'accès du cloud AUX Home · L'appareil n'a pas accepté le code d'accès qu'il a lui-même donné par Bluetooth | Le module a refusé un code qu'il devrait connaître : merci d'ouvrir une issue avec le journal de débogage. |
| AUX Home a refusé l'e-mail ou le mot de passe | Vérifiez-les : ce sont ceux avec lesquels vous vous connectez à l'application AUX Home. AirCore cherche le compte sur tous les serveurs régionaux ; le pays décide seulement lequel est interrogé en premier. |
| AUX Home a refusé la connexion : … | Le formulaire affiche la raison donnée par le serveur. Un compte créé avec un numéro de téléphone, Google ou Facebook doit d'abord recevoir un mot de passe dans l'application AUX Home ; après des tentatives échouées, connectez-vous une fois dans l'application, puis réessayez. |
| Ce compte n'a aucun climatiseur avec cette adresse MAC | Connectez-vous avec le compte auquel l'appareil est ajouté (un appareil partagé compte aussi). |
| L'appareil a accepté le réseau mais a gardé son code d'accès | L'appareil n'était pas en mode configuration. Réinitialisez son Wi-Fi avec la télécommande et réessayez. |

**Un appareil ajouté à AC Freedom reste muet.** Avec certains firmwares, le module cesse
de répondre sur le réseau local dès que l'appareil est ajouté à l'application. Des
propriétaires rapportent que ceci aide : supprimer l'appareil dans l'application,
réinitialiser son module Wi-Fi, puis suivre l'appairage de l'application seulement
jusqu'à ce que l'appareil rejoigne le réseau Wi-Fi, sans terminer l'étape « ajouter un
appareil ».

Pour voir chaque étape de la connexion pendant l'ajout d'un appareil, activez le journal
de débogage sans redémarrer : dans Outils de développement → Actions, passez en mode YAML
et exécutez:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Réessayez ensuite et consultez le journal. Pour un appareil déjà ajouté, **Journal de
débogage (chaque étape et les trames brutes)** dans les options de l'intégration fait de
même et le désactive aussi.

Le code d'accès du module n'est jamais écrit dans le journal ; l'adresse MAC l'est,
masquez-la si vous publiez le journal.

## Options

Le bouton « Configurer » de l'intégration :

| Option | Par défaut | Pourquoi |
|---|---|---|
| Interrogation des réglages, secondes | 30 | le mode, la consigne et le ventilateur changent rarement |
| Interrogation des capteurs, secondes | 30 | la température et le compresseur arrivent dans une requête séparée |
| Capteurs, interrupteurs et limitation de puissance | activé | désactivé, il ne reste que l'entité climate |
| Délai de réponse, secondes | 5 | augmentez-le si l'appareil est loin du point d'accès |
| Journal de débogage (chaque étape et les trames brutes) | désactivé | écrit aussitôt dans le journal chaque étape d'AirCore et les trames brutes de chaque interrogation, sans configuration.yaml ni redémarrage ; désactivé, le journal redevient comme avant |
| Proposer à nouveau les fonctions refusées par l'appareil | désactivé | apparaît dès que l'appareil a refusé une fonction, voir plus bas |

## Entités

Un appareil par climatiseur :

- **climate** — modes (refroidissement, chauffage, déshumidification, ventilation, auto),
  consigne par pas de 0,5°, vitesses du ventilateur (auto, basse, moyenne, haute,
  silencieux, turbo), volets verticaux (oscillation, auto et cinq positions fixes) et
  oscillation horizontale (marche/arrêt) ;
- **capteurs** — température de l'air, température de l'échangeur intérieur, puissance du
  compresseur, température extérieure, température de l'échangeur extérieur, température
  du compresseur, ainsi que le mode, la température de consigne, la vitesse du ventilateur
  et les deux oscillations pour l'historique ;
- **capteurs binaires** — compresseur en marche, dégivrage ;
- **capteur de diagnostic** — code de panne ;
- **interrupteurs** — affichage, mode nuit, mode économie, ioniseur, autonettoyage, séchage
  après arrêt, thermomètre de la télécommande (iFeel), chauffage d'appoint, limitation de
  puissance ;
- **interrupteurs de fonctions que peu de modèles possèdent** — sécurité enfant, flux d'air confort, froid sans courant d'air, air frais, détection de présence, indicateur de
  qualité de l'air (le voyant d'un modèle à module d'air frais qui montre la propreté de
  l'air) ; un appareil qui n'en a pas une la refuse, voir plus bas ;
- **bouton** — vérifier les fonctions ;
- **nombre** — niveau de limitation de puissance.

<details>
<summary>Capture d'écran : la page de l'appareil</summary>

![La page d'un appareil.](images/device-fr.png)

</details>

**Les thermomètres de l'unité extérieure** existent sur les appareils inverter. Un
appareil qui n'en a pas n'envoie rien à leur place, et le capteur reste vide. Quelques
minutes après l'arrêt de l'appareil, sa partie extérieure se tait, et les trois relevés
restent figés jusqu'à ce qu'elle se manifeste de nouveau : une fois toutes les quelques
heures, ou quand l'appareil est rallumé. Un compresseur qui affiche trente degrés une
heure après l'arrêt est un tel reste. Par temps froid, la partie extérieure se réveille
aussi toutes les quelques heures pendant que l'appareil est éteint, et la température du
compresseur monte d'elle-même ; deux pièces peuvent différer de dix degrés, car chaque
capteur garde le dernier relevé de sa propre unité.

**Le mode économie** est le bouton ECO de la télécommande. L'appareil l'accepte en
refroidissement ; en chauffage et en ventilation, il remet lui-même l'interrupteur sur
arrêt.

**Le chauffage d'appoint** est la résistance électrique que certains appareils ont à côté
de la pompe à chaleur. L'appareil ne le garde allumé qu'en mode chauffage : dans tout
autre mode, ou éteint, il remet lui-même l'interrupteur sur arrêt.

**La limitation de puissance** empêche le compresseur d'un appareil inverter de dépasser
la part choisie de sa pleine puissance, de 30 à 100 %. Choisir un niveau active la
limitation ; l'appareil oublie le niveau dès que la limitation est désactivée. Un
appareil limité peut ne pas atteindre la consigne par grand froid ou forte chaleur. Tous
les appareils inverter ne l'ont pas : parmi ceux sur lesquels elle a été essayée, un
appareil AUX garde la limitation, et des appareils Zanussi l'abandonnent et remettent
l'interrupteur sur arrêt.

**Les fonctions sans commande propre** — degrés Fahrenheit à l'écran, l'horloge de
l'appareil et le reste — restent telles que la télécommande ou l'application les a
réglées : une commande depuis Home Assistant renvoie inchangés les bits qui n'ont pas de
nom ici.

La page de l'appareil affiche aussi la version du firmware du module Wi-Fi, quand le
module la communique.

### Quand il manque une fonction à l'appareil

Les appareils diffèrent : l'un n'a pas d'ioniseur, un autre pas de résistance électrique,
un appareil sans inverter n'a pas de thermomètres dans l'unité extérieure. Le protocole
ne dit pas quelles fonctions un appareil possède : chaque appareil reçoit donc toutes les
entités, et AirCore les restreint lui-même :

- **Une fonction qui ne convient pas à l'état de l'appareil** ne peut pas être activée, et
  Home Assistant dit pourquoi : le mode économie seulement en refroidissement et pas
  avec la limite de puissance, le chauffage d'appoint seulement en chauffage, le mode nuit
  seulement en refroidissement, déshumidification et chauffage, le flux d'air confort ni en
  chauffage ni en automatique, le froid sans courant d'air seulement en refroidissement,
  l'autonettoyage seulement appareil éteint, l'ioniseur, iFeel, la sécurité enfant et la
  détection de présence seulement appareil en marche et, sécurité enfant activée, rien
  d'autre qu'elle. L'indicateur de qualité de l'air ne fonctionne qu'avec l'air frais
  activé. L'interrupteur reste tel quel. Une automatisation change d'abord le mode, ou le
  fait dans la même action.
- **Une fonction qui manque à l'appareil** se découvre aussitôt : après l'activation
  d'une fonction, AirCore relit l'appareil deux fois en quelques secondes, et une fonction
  que l'appareil a abandonnée devient indisponible, avec une notification qui dit
  laquelle et sur quel appareil. Si l'appareil la signale plus tard comme activée, réglée
  depuis la télécommande par exemple, elle est de nouveau proposée ; **Proposer à nouveau
  les fonctions refusées par l'appareil** dans les options oublie tout cela.
- **Vérifier les fonctions**, sur la page de l'appareil, le découvre d'un coup : il
  active puis éteint aussitôt chaque fonction qui convient au mode en cours et retient
  ce que l'appareil garde. L'alimentation et le mode restent tels quels : une fonction
  d'un autre mode se vérifie en appuyant à nouveau dans ce mode ; l'autonettoyage est
  laissé de côté, car il lance un cycle qui givre l'échangeur intérieur. L'appareil bipe
  à chaque commande. Une fonction que l'appareil a signalée activée n'est jamais
  considérée comme absente.
- **Un capteur sans thermomètre derrière** reste vide ou affiche une valeur qui ne change
  jamais. **Dégivrage** reste éteint sur un appareil qui ne dégivre jamais.

<details>
<summary>Capture d'écran : le résultat de « Vérifier les fonctions »</summary>

![La notification de « Vérifier les fonctions » : les fonctions que l'appareil possède, celles qui lui manquent et sont désormais masquées, et celles non vérifiées dans ce mode.](images/check-fr.png)

</details>

Une entité dont votre appareil n'a pas l'usage peut être désactivée sur la page de
l'appareil. Laissée telle quelle, elle ne gêne pas.

## Exemples

La plupart viennent d'automatisations qui tournent chaque jour dans un logement équipé de
trois de ces appareils, réduites à l'essentiel. Les noms d'entités sont indicatifs : Home
Assistant les construit à partir du nom donné à l'appareil, vérifiez donc les noms exacts
dans la liste des entités.

### Refroidir la pièce tant que quelqu'un s'y trouve

Un détecteur de présence sait mieux qu'un horaire quand une pièce a besoin de fraîcheur.
Allumez quand la présence dure depuis deux minutes et qu'il fait chaud dans la pièce,
éteignez cinq minutes après le départ de tout le monde :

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

Décider d'après la température de la pièce elle-même, et non d'après la météo, évite de
refroidir encore une pièce déjà fraîche.

### Ne pas éteindre en pleine charge

S'arrêter à forte puissance est plus dur pour le compresseur que s'arrêter à faible
puissance. Quand la pièce se vide, laissez d'abord la puissance redescendre :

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

### Autonettoyage selon les heures de compresseur, pas selon le calendrier

Le cycle d'autonettoyage fait geler l'échangeur intérieur puis le dégèle, ce qui lave la
poussière. Il est bruyant et refroidit la pièce, et il vaut la peine de le lancer après un
vrai travail — en hiver, un appareil qui ne fait que chauffer n'en a pas besoin chaque
mois. Comptez les heures de fonctionnement réel du compresseur et lancez le cycle par un
après-midi doux, quand l'appareil est éteint et la pièce vide :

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

Compter d'après « l'appareil est en mode refroidissement » serait faux : un thermostat
garde un appareil en refroidissement pendant des heures avec le compresseur à l'arrêt. Le
capteur du compresseur montre la réalité.

### Affichage éteint et ventilateur silencieux pour la nuit

L'affichage de l'appareil éclaire une chambre sombre, et chaque changement de vitesse du
ventilateur bipe. La nuit, éteignez l'affichage et passez le ventilateur en silencieux, le
matin revenez en arrière :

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

Un rideau qui se ferme ou un interrupteur « on dort » fait un meilleur déclencheur que
l'horloge, si vous en avez un.

### Prévenir quand l'échangeur gèle

Un échangeur qui reste sous zéro signale un filtre encrassé ou un manque de fluide
frigorigène :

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

### Compter les démarrages du compresseur par jour

Ce sont les démarrages, et non le temps de fonctionnement, qui usent le compresseur.
L'appareil n'a pas un tel compteur, mais il est facile à construire :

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

Le même outil en mode `time` indique combien d'heures le compresseur a tourné
aujourd'hui.

## Confidentialité et réseau

- **L'usage quotidien est local.** Les interrogations et les commandes circulent
  uniquement entre Home Assistant et l'appareil, par le réseau local ou le Bluetooth.
  Rien n'est envoyé à aucun cloud.
- **Le cloud AUX Home est sollicité une seule fois**, et seulement si vous choisissez de
  vous connecter quand un module récent garde son code d'accès. L'e-mail et le mot de
  passe partent vers le serveur d'AUX pour cette seule requête et ne sont pas
  enregistrés.
  AirCore n'est pas un produit AUX : AUX peut modifier son cloud à tout moment, et
  cette voie peut alors cesser de fonctionner. Le contrôle local n'en dépend pas.
- **Le Bluetooth sert à deux choses** : configurer un appareil, et commander un appareil
  ajouté par Bluetooth. Pendant la configuration, le réseau Wi-Fi et son mot de passe
  sont transmis au module par Bluetooth ; Home Assistant ne conserve ni l'un ni l'autre.
  Le module reçoit aussi les adresses du cloud AUX Home qu'il utiliserait de toute
  façon.
- **Ce qui est enregistré** : l'adresse, l'adresse MAC et, pour un module récent, son code
  d'accès, dans l'entrée de configuration de l'appareil. Les diagnostics omettent
  l'adresse, l'adresse MAC et le code d'accès.

Les protocoles locaux de ces modules sont des serrures faibles : quiconque peut joindre un
appareil par le réseau peut le piloter, avec cette intégration ou sans. Voir
[SECURITY.md](../SECURITY.md).

## Suppression

Paramètres → Appareils et services → **AirCore** → trois points à côté de l'appareil →
« Supprimer ». Les entités et l'appareil disparaissent avec l'entrée. L'appareil lui-même
ne perd rien : l'intégration n'y enregistre aucun réglage et ne demande aucune
dissociation.

Pour retirer complètement l'intégration, supprimez `custom_components/aircore` (ou
désinstallez-la dans HACS ou le Marketplace) et redémarrez Home Assistant.

## Limitations connues

**Les minuteries** ne sont pas proposées. La trame des réglages transporte bien la
minuterie de la télécommande — ses heures, ses minutes et un bit qui l'arme — mais la
renvoyer la réarmerait à chaque commande, donc AirCore la laisse hors de ce qu'il écrit.

**iFeel** peut être activé et désactivé, mais fournir à l'appareil les relevés de votre
propre capteur est impossible — le protocole n'a aucune commande pour écrire une
température externe. Avec iFeel activé, l'appareil prend la température de sa
télécommande.

**Les relevés au-delà de ce que le composant peut atteindre** (un échangeur au-dessus de
80 °C, un air extérieur au-dessus de 70 °C, un compresseur au-dessus de 95 °C) sont
écartés : de temps en temps, l'appareil envoie un paquet corrompu où plusieurs valeurs
sautent en même temps et reviennent une seconde plus tard. Les limites sont larges
exprès : le chauffage pousse un échangeur au-delà de cinquante degrés, et rien n'est
coupé vers le bas, car un échangeur qui gèle descend bel et bien sous zéro.

**Les volets horizontaux** n'ont que deux états — oscillation ou non. Les positions
intermédiaires ne sont pas rapportées, même si la télécommande peut les arrêter
n'importe où.

**La version du firmware** n'est pas affichée pour les modules récents : ils n'ont aucune
requête qui la renvoie.

**La consommation d'énergie** affichée par les applications des fabricants est une
statistique du cloud ; l'appareil ne la communique pas sur le réseau local.

**Les champs du compresseur** sont lus selon une disposition d'octets qui peut varier
d'une marque à l'autre. Un relevé qui contredit l'état de l'appareil est écarté plutôt
qu'affiché comme un chiffre plausible mais faux : un compresseur annoncé en marche alors
que l'appareil est éteint est affiché à l'arrêt, et un relevé de thermomètre au-delà de
ce que le composant peut atteindre laisse son capteur vide.

## Fonctionnement

L'ancien module parle le protocole Broadlink classique sur le port UDP 80. Les modules
récents transmettent les mêmes requêtes à l'appareil sur le port TCP 12416, dans des
sessions chiffrées avec le code d'accès du module et son adresse MAC, et reçoivent leur
réseau Wi-Fi par Bluetooth pendant leur configuration. Les trames, les clés et le message
de configuration sont décrits dans [docs/PROTOCOL.md](PROTOCOL.md).

## Signaler un appareil, contribuer

Un appareil qui fonctionne, un qui ne fonctionne pas, une idée — les
[formulaires d'issue](https://github.com/maxmirazh33/aircore/issues/new/choose) demandent
ce qui aide. Comment mettre en place les tests, les traductions et le reste est expliqué
dans [CONTRIBUTING.md](../CONTRIBUTING.md).

## Licence

MIT

AirCore est un projet indépendant, ni créé, ni approuvé, ni pris en charge par Broadlink,
AUX ou les fabricants des appareils. Leurs noms ne servent qu'à indiquer avec quels
appareils et applications il fonctionne.
