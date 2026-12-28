![Control local de aires acondicionados Broadlink con la app AC Freedom o AUX Home en Home Assistant](images/banner-es.png)

[English](../README.md) · [Русский](README.ru.md) · **Español** · [Deutsch](README.de.md) · [Français](README.fr.md) · [Nederlands](README.nl.md) · [Italiano](README.it.md) · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore se comunica con el aire acondicionado directamente, por tu propia red: el módulo
WiFi Broadlink de fábrica del equipo le responde a Home Assistant. Sin la nube del
fabricante, sin cuenta, sin broker MQTT, sin puentes, sin nada que flashear ni soldar.

- **Funciona sin internet.** Cuando la nube del fabricante está caída, lenta o desaparece
  para siempre, o se corta el internet, el equipo sigue obedeciendo a Home Assistant.
- **Rápido.** Un comando va directo al equipo, no da la vuelta por un servidor en el
  extranjero, y el estado viene del propio equipo.
- **Nada sale de tu casa.** Tus temperaturas, tus horarios y cuándo estás en casa no se
  envían a nadie.
- **El hardware de fábrica queda como está.** No hay placa que comprar ni firmware que
  reemplazar; la app del fabricante puede seguir funcionando al mismo tiempo.
- **En 12 idiomas.** La interfaz en Home Assistant está traducida a ellos, y también
  este README.

Sirve para equipos AUX y las muchas marcas construidas sobre hardware de AUX.

<details>
<summary>Captura de pantalla: un equipo calentando un dormitorio</summary>

![Un equipo calentando un dormitorio: lecturas reales de una tarde de invierno, con el compresor arrancando, funcionando a plena potencia y estabilizándose.](images/dashboard-es.png)

</details>

- [¿Funcionará mi equipo?](#funcionará-mi-equipo)
- [Qué lee además de los ajustes](#qué-lee-además-de-los-ajustes)
- [Instalación](#instalación)
- [Añadir un equipo](#añadir-un-equipo)
- [Si no se puede añadir un equipo](#si-no-se-puede-añadir-un-equipo)
- [Opciones](#opciones)
- [Entidades](#entidades)
- [Ejemplos](#ejemplos)
- [Privacidad y red](#privacidad-y-red)
- [Eliminación](#eliminación)
- [Limitaciones conocidas](#limitaciones-conocidas)
- [Cómo funciona](#cómo-funciona)
- [Informar sobre un equipo, contribuir](#informar-sobre-un-equipo-contribuir)

## ¿Funcionará mi equipo?

**Si el equipo se controla con la app AC Freedom, lo más probable es que sí.** El nombre
del panel frontal importa poco: muchas marcas venden equipos fabricados por AUX, con la
misma electrónica y el mismo módulo WiFi. En el uso diario la integración no necesita ni
la app ni su cuenta. Los equipos con los que se desarrolló siguen añadidos a AC Freedom y
funcionan en ambos.

**Los equipos configurados en la app AUX Home**, la otra app de la marca, con una nube
propia, también son compatibles; el inicio de sesión en AUX Home y la configuración por
Bluetooth ya funcionaron en equipos reales, y un propietario controla dos equipos con
firmware 62018 por Bluetooth. Si tienes uno de estos equipos, funcione o no, cuéntalo en
un [issue](https://github.com/maxmirazh33/aircore/issues/new/choose): el informe de un
propietario es lo que lo confirma.

**Confirmados como funcionales en la red local:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Vendidos con AC Freedom o AUX Home**, según los manuales de los fabricantes o informes
de propietarios: ANDE, Argo, TECO, York.

**Construidos sobre la misma electrónica**: un equipo así sirve si viene con el módulo
WiFi de fábrica y una de las dos apps: Abion, AC Electric, Almacom, Arielli, Baxi,
Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux,
Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu,
Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima,
Neoline, One Air, Osaka, Pioneer (antes de 2016), Quadro, Roda, Rovex, Royal Clima, RVX,
Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard,
Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Qué módulo WiFi tiene el equipo

Todos son fabricados por Broadlink, y la integración los distingue por sí sola. Ni la
marca ni el modelo indican qué módulo tiene un equipo: el mismo modelo se ha vendido con
módulos distintos. El número de firmware que muestra la app sí lo indica:

| Módulo | Firmware en la app | Nombre en el router |
|---|---|---|
| más antiguo, protocolo clásico de Broadlink (tipo `0x4E2A`; otros tipos [de forma experimental](#compatibilidad-experimental)) | 10xxx | — |
| más nuevo, firmware de AUX, configurado en AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| más nuevo, configurado en AUX Home | por ejemplo 71xxx | `AUX_SMT-xx-xx-xx` |

Los módulos más nuevos se han encontrado en equipos ANDE, Argo, AUX, Centek, Rcool,
Rinnai, Tornado y York fabricados desde aproximadamente 2020.

### Compatibilidad experimental

Un módulo más antiguo informa su tipo de Broadlink, y AC Freedom conoce más aires
acondicionados que el tipo `0x4E2A`: sistemas multi-split y VRF, equipos con pasos de
0,5°, equipos sin modo automático o con más velocidades de ventilador (tipos `0x62C0`,
`0xAF7F`, `0xAF82`, `0x621F`, `0x6228`, `0x51C5`, `0x6245`, `0xAC56`, `0x4EA4`). AirCore
los acepta **de forma experimental**: se encuentran y se añaden como cualquier equipo y
se decodifican de la misma manera, pero ninguno se ha confirmado todavía en un equipo
real. La página del dispositivo dice «Air conditioner (type 0x…, experimental)». Funcione
o no, cuéntalo en un [issue](https://github.com/maxmirazh33/aircore/issues/new/choose)
con la marca y el modelo: el informe de un propietario es lo que convierte un tipo en
compatible.

**Las bombas de calor, los deshumidificadores y los equipos portátiles** todavía no se
decodifican. Aun así, añadir uno por su dirección ayuda: el formulario dice que su tipo
todavía no es compatible, y el registro de Home Assistant recibe una advertencia que
empieza con `AirCore: device type`, con lo que respondió el dispositivo. Abre un issue
[«Another device»](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
con esa línea y el modelo, y construimos la compatibilidad contigo.

**Los aires acondicionados de la app Intelligent AC** (TCL, Hyundai y otros) hablan otro
lenguaje a través del mismo tipo de módulo y tampoco se decodifican todavía; si añades uno
por su dirección, su estado queda en el registro de la misma manera. Un módulo vinculado en
la app puede estar bloqueado y no entregar su estado; la línea del registro lo dice, y un
issue ayuda de todos modos.

### Qué no es compatible

- **Bombas de calor** que calientan agua: AC Freedom también las controla, pero son un
  tipo de dispositivo distinto y todavía no se decodifican; cómo ayudar está en
  [Compatibilidad experimental](#compatibilidad-experimental).
- **Kentatsu KSGMA26HFAN1 y Royal Clima RCI-PF40HN**: hablan un protocolo diferente.

¿Falta tu marca, o alguna de las listadas falló? Por favor,
[abre un issue](https://github.com/maxmirazh33/aircore/issues/new/choose) con la marca, el
modelo y el número de firmware: la lista se mantiene a partir de esos informes.

## Qué lee además de los ajustes

Junto con el modo, la temperatura y el ventilador, la integración informa del estado del
circuito de refrigeración:

- **si el compresor realmente está funcionando**, no «si el equipo está encendido»;
- **potencia del compresor** en porcentaje;
- **temperatura del serpentín interior, del serpentín exterior y del compresor**;
- **temperatura exterior**, tomada del termómetro de la unidad exterior;
- **desescarche**: la pausa en la calefacción mientras la unidad exterior derrite su
  hielo;
- **código de avería**: el código que el equipo informa cuando algo falla, 0 mientras todo
  va bien.

Esto hace visibles los arranques reales del compresor. Los arranques son lo que desgasta
el equipo e impulsa el consumo de electricidad, y sin embargo, con solo la temperatura del
aire, apenas se pueden adivinar.

El modo, la temperatura objetivo, la velocidad del ventilador y ambas oscilaciones también
se exponen como sensores adicionales a la entidad climate, porque Home Assistant no dibuja
historial para los atributos de climate más allá de la temperatura.

<!-- ha-marketplace:exclude-start -->
## Instalación

**Home Assistant 2026.11 y posteriores:** abre Configuración → Marketplace, busca
**AirCore** e instálalo.

**Versiones anteriores:** busca **AirCore** en HACS, instala la integración y reinicia
Home Assistant.

El botón abre la opción correcta de las dos:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Manualmente:** copia `custom_components/aircore` en la carpeta `custom_components` de
tu configuración y reinicia Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Añadir un equipo

Configuración → Dispositivos y servicios → Añadir integración → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Los formularios y los nombres de las entidades siguen el idioma de Home Assistant y están
en 12 idiomas: inglés, ruso, español, alemán, francés, neerlandés, italiano, polaco,
portugués (Brasil), turco, checo y chino (simplificado).

### Un equipo en tu red

Los equipos se descubren automáticamente en la red: elige el tuyo de la lista y ponle un
nombre. Si un equipo permanece en silencio (otra subred, router que filtra broadcasts),
introduce su dirección a mano: la sonda dirigida a una sola dirección sí pasa, y la MAC se
lee del propio dispositivo.

<details>
<summary>Captura de pantalla: añadir un equipo</summary>

![El formulario para añadir un equipo muestra los equipos encontrados en la red; uno que no aparece se añade por su dirección.](images/add-es.png)

</details>

Una vez añadido un equipo, los demás no necesitan el diálogo. Cada vez que se inicia, la
integración busca en la red y coloca los equipos que encuentra en **Descubierto** en la
página de Dispositivos y servicios, donde cada uno solo necesita un nombre. Un equipo que
acaba de unirse a la red WiFi también aparece ahí, y lo mismo ocurre con un equipo al que
el router le cambió la dirección: se reconoce por su MAC y se guarda la nueva dirección.

### El código de acceso de un módulo más nuevo

Un módulo más nuevo cifra su conexión con un código de acceso y lo entrega una sola vez:
el firmware 52xxx, después de cada encendido; los firmwares posteriores, solo mientras se
configura el módulo. La integración lo toma cuando se añade el equipo y lo conserva. Un
equipo configurado en AC Freedom normalmente se añade de inmediato: según el informe de un
propietario, la app llega al equipo a través de la nube y no toca el código de acceso.

Un módulo que no entrega su código de acceso ya lo dio, lo más probable, a la app con la
que se configuró. El formulario ofrece entonces dos caminos:

- **Iniciar sesión en AUX Home y obtenerlo de ahí**: la integración inicia sesión una vez,
  encuentra el equipo por su MAC y obtiene el código de acceso que la nube de AUX Home
  guarda para él. El correo y la contraseña se usan solo para esa solicitud y no se
  guardan; a partir de ahí el equipo se controla por la red local. Una cuenta de AUX Home
  solo puede tener la sesión iniciada en un lugar a la vez, así que en la app del teléfono
  se cierra la sesión y hay que iniciarla de nuevo.
- **Introducir el código de acceso**: diez caracteres, como los muestra la nube de AUX
  Home, o veinte dígitos hexadecimales.

Con el firmware 52xxx también sirve desconectar el equipo de la corriente durante un
minuto y añadirlo de nuevo.

Un módulo que no responde a ninguna de las formas de arriba sigue siendo alcanzable por
Bluetooth. Un módulo enlazado a la app AUX Home acepta allí una sesión de cualquiera —
la clave de la sesión la guarda el firmware, no un secreto — y desbloquea el control
para el código que AUX Home enumera. Cuando el código no abre sesión por la red y el
módulo está a la vista del Bluetooth de Home Assistant, el equipo se añade por
Bluetooth: a partir de entonces se consulta por una conexión Bluetooth que se mantiene
entre consultas, y la entrada necesita que el módulo sea visible por Bluetooth cuando
Home Assistant arranca. En un Home Assistant sin Bluetooth propio, lo hace un ESP32 como
proxy de Bluetooth cerca del equipo. Con el firmware 62018, según el informe de un
propietario, por este camino funcionan tanto el estado como las órdenes; si funciona o
no con tu equipo, dilo en un
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Un equipo que todavía no está en el WiFi: por Bluetooth

Un módulo más nuevo con Bluetooth (firmware 62xxx y los módulos de AUX Home) puede ser
configurado por el propio Home Assistant, sin ninguna app del fabricante:

1. Pon el equipo en modo de configuración del WiFi con su control remoto, como lo pide la
   app del fabricante al añadir un equipo.
2. Home Assistant lo detecta con su adaptador Bluetooth o con un proxy Bluetooth y lo
   ofrece en **Descubierto**, o elígelo en la lista del formulario, marcado como
   «Bluetooth: todavía sin WiFi».
3. Introduce un nombre, la red de 2,4 GHz y su contraseña.

El módulo responde con su código de acceso, se une a la red, y la integración lo añade en
cuanto aparece en ella, o pide su dirección cuando Home Assistant no lo detecta detrás de
un router. El módulo queda libre de cualquier cuenta del fabricante y más adelante todavía
se puede añadir a la app AUX Home. Algunos firmwares le dan al módulo un código de acceso
nuevo cuando la app lo configura; AirCore se lo pide entonces al módulo y, si la app lo
tomó primero, el equipo se vuelve a añadir con **Iniciar sesión en AUX Home y obtenerlo de
ahí**.

La configuración por Bluetooth ya funcionó en un módulo con firmware 62018: aceptó la
red y entregó su código. Si funciona o no con tu equipo, dilo en un
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Detrás de un router

Cuando Home Assistant llega a un equipo a través de un router (otra VLAN o subred), el
puerto de su módulo debe pasar en ambas direcciones: UDP 80 para el módulo más antiguo,
TCP 12416 para el más nuevo. Para un módulo más nuevo también se solicita la dirección MAC:
la conexión se cifra con ella, y a través de un router nada la revela. La lista de
clientes del router la muestra.

Si la dirección de un equipo así cambia, nada lo encuentra. Abre los tres puntos junto a él
en la página de la integración, elige **Reconfigurar** e introduce la nueva dirección: el
formulario comprueba que responde el mismo equipo.

## Si no se puede añadir un equipo

| Lo que dice el formulario | Qué significa y qué hacer |
|---|---|
| El dispositivo no responde | Nada respondió a la sonda. El puerto UDP 80 (módulo más antiguo) o el puerto TCP 12416 (el más nuevo) debe pasar entre el equipo y Home Assistant; un ping exitoso no demuestra que lo haga. |
| …todavía no es compatible | Respondió un dispositivo Broadlink, pero AirCore todavía no sabe decodificar su tipo. Lo que respondió está en el registro, en una advertencia que empieza con `AirCore: device type`: por favor abre un issue [«Another device»](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) con esa línea y el modelo. |
| El módulo rechaza el control local: está bloqueado en la app del fabricante | La app con la que se configuró el equipo bloqueó su módulo, que ya no deja entrar a nadie más. Vuelve a añadir el equipo en AC Freedom y detén la configuración en cuanto se conecte a la red, antes de que la app pida una habitación; o quita el bloqueo en la app BroadLink (abre el equipo, … arriba a la derecha, «Lock device»). |
| …no dejó que la integración leyera el equipo | Un módulo más nuevo aceptó la conexión y luego no respondió nada. Si escribiste la MAC, revísala; si no, por favor abre un issue con el registro de depuración. |
| El módulo no aceptó este código de acceso | El código de acceso escrito no es el del módulo: revísalo e inténtalo de nuevo. |
| El módulo no aceptó el código de acceso de la nube de AUX Home · El equipo no aceptó el código de acceso que él mismo entregó por Bluetooth | El módulo rechazó un código de acceso que debería conocer: por favor, abre un issue con el registro de depuración. |
| AUX Home rechazó el correo o la contraseña | Compruébalos: son los mismos con los que inicias sesión en la app AUX Home. AirCore busca la cuenta en todos los servidores regionales; el país solo decide a cuál se pregunta primero. |
| AUX Home rechazó el inicio de sesión: … | El formulario muestra el motivo que dio el servidor. Una cuenta creada con un número de teléfono, Google o Facebook necesita primero una contraseña establecida en la app AUX Home; tras intentos fallidos, inicia sesión una vez en la app y vuelve a intentarlo. |
| Esta cuenta no tiene ningún aire acondicionado con esta dirección MAC | Inicia sesión con la cuenta a la que está añadido el equipo (un equipo compartido cuenta). |
| El equipo aceptó la red pero no entregó su código de acceso | El equipo no estaba en modo de configuración. Restablece su WiFi con el control remoto e inténtalo de nuevo. |

**Un equipo añadido a AC Freedom permanece en silencio.** Con algunos firmwares el módulo
deja de responder en la red local una vez que el equipo se añade a la app. Los
propietarios informan de que esto ayuda: elimina el equipo en la app, restablece su módulo
WiFi y recorre el emparejamiento de la app solo hasta que el equipo se una a la red WiFi,
sin terminar el paso «añadir dispositivo».

Para ver cada paso de la conexión mientras se añade un equipo, activa el registro de
depuración sin reiniciar: en Herramientas para desarrolladores → Acciones cambia al modo
YAML y ejecuta:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Después vuelve a intentarlo y mira el registro. Para un equipo ya añadido, **Registro de
depuración (cada paso y las tramas en bruto)** en las opciones de la integración hace lo
mismo y lo vuelve a desactivar.

El código de acceso del módulo nunca se escribe en el registro; la MAC sí, ocúltala si
publicas el registro.

## Opciones

El botón «Configurar» de la integración:

| Opción | Valor predeterminado | Para qué sirve |
|---|---|---|
| Consulta de ajustes, segundos | 30 | el modo, la temperatura objetivo y el ventilador cambian poco |
| Consulta de sensores, segundos | 30 | la temperatura y el compresor llegan en una solicitud aparte |
| Sensores, interruptores y límite de potencia | activado | si lo desactivas, solo queda la entidad climate |
| Tiempo de espera de respuesta, segundos | 5 | auméntalo si el equipo está lejos del punto de acceso |
| Registro de depuración (cada paso y las tramas en bruto) | desactivado | escribe en el registro al instante cada paso de AirCore y las tramas en bruto de cada sondeo, sin configuration.yaml ni reinicio; al desactivarlo, el registro vuelve a ser como antes |
| Volver a ofrecer las funciones que el equipo rechazó | desactivado | aparece cuando el equipo ha rechazado una función, ver abajo |

## Entidades

Un dispositivo por cada aire acondicionado:

- **climate**: modos (frío, calor, seco, ventilador, automático), temperatura objetivo en
  pasos de 0,5°, velocidades del ventilador (automática, baja, media, alta, silenciosa,
  turbo), aletas verticales (oscilación, automática y cinco posiciones fijas) y oscilación
  horizontal (encendida/apagada);
- **sensores**: temperatura del aire, temperatura del serpentín interior, potencia del
  compresor, temperatura exterior, temperatura del serpentín exterior, temperatura del
  compresor, y modo, temperatura objetivo, velocidad del ventilador y ambas oscilaciones
  para el historial;
- **sensores binarios**: compresor en marcha, desescarche;
- **sensor de diagnóstico**: código de avería;
- **interruptores**: pantalla, modo nocturno, modo económico, ionizador, autolimpieza,
  secado tras apagar, termómetro del control remoto (iFeel), calefacción auxiliar, límite
  de potencia;
- **interruptores de funciones que tienen pocos modelos**: bloqueo infantil, flujo de aire
  confortable, refrigeración sin corrientes de aire, aire fresco, detección de presencia,
  indicador de calidad del aire (la luz de un modelo con módulo de aire fresco que muestra
  lo limpio que está el aire); un equipo sin alguna de ellas la rechaza, ver abajo;
- **botón**: comprobar funciones;
- **número**: nivel del límite de potencia.

<details>
<summary>Captura de pantalla: la página del dispositivo</summary>

![La página del dispositivo de un equipo.](images/device-es.png)

</details>

**Los termómetros de la unidad exterior** existen en los equipos inverter. Un equipo que
no los tiene no envía nada en su lugar, y el sensor queda vacío. Unos minutos después de
apagar el equipo, su parte exterior se queda en silencio, y las tres lecturas se quedan
como estaban hasta que vuelva a informar: una vez cada pocas horas, o cuando se enciende
el equipo. Un compresor que muestra treinta grados una hora después de detenerse es uno
de esos restos. Con frío, la parte exterior además se despierta cada pocas horas mientras
el equipo está apagado, y la temperatura del compresor sube sola; dos habitaciones pueden
diferir en diez grados, porque cada sensor conserva la última lectura de su propio equipo.

**Modo económico** es el botón ECO del control remoto. El equipo lo acepta en
refrigeración; en calefacción y en modo ventilador apaga el interruptor por sí mismo.

**Calefacción auxiliar** es el calentador eléctrico que algunos equipos llevan junto a la
bomba de calor. El equipo lo mantiene encendido solo en modo calefacción: en cualquier
otro modo, o apagado, apaga el interruptor por sí mismo.

**Límite de potencia** evita que el compresor de un equipo inverter supere la proporción
elegida de su potencia total, de 30 a 100 %. Al elegir un nivel se activa el límite; el
equipo olvida el nivel cuando se desactiva el límite. Un equipo limitado puede no alcanzar
la temperatura objetivo con frío o calor extremos. No todos los equipos inverter lo
tienen: de los equipos en los que se probó, uno AUX conserva el límite, y los Zanussi lo
descartan y apagan el interruptor.

**Las funciones sin control propio** —grados Fahrenheit en la pantalla, el reloj del
equipo y el resto— se quedan como las dejaron el control remoto o la app: un comando desde
Home Assistant devuelve sin cambios los bits que aquí no tienen nombre.

La página del dispositivo también muestra la versión de firmware del módulo WiFi, cuando
el módulo la informa.

### Cuando a un equipo le falta una función

Los equipos son distintos: a uno le falta el ionizador, a otro la resistencia eléctrica,
un equipo sin inverter no tiene termómetros en la unidad exterior. El protocolo no dice
qué funciones tiene un equipo, así que cada equipo recibe todas las entidades y AirCore
las acota por sí mismo:

- **Una función que no encaja con el estado del equipo** no se puede activar, y Home
  Assistant dice por qué: el modo económico solo al refrigerar y no junto con el límite de
  potencia, la calefacción auxiliar solo al calentar, el modo nocturno solo al refrigerar,
  deshumidificar y calentar, el flujo de aire confortable ni al calentar ni en automático,
  la refrigeración sin corrientes de aire solo al refrigerar, la autolimpieza solo con el
  equipo apagado, el ionizador, iFeel, el bloqueo infantil y la detección de presencia
  solo con el equipo en marcha y, con el bloqueo infantil activado, nada salvo el propio
  bloqueo. El indicador de calidad del aire solo funciona con el aire fresco activado. El
  interruptor se queda como está. Una automatización cambia primero el modo, o lo hace en
  la misma acción.
- **Una función que le falta al equipo** se descubre enseguida: tras activar una función,
  AirCore vuelve a leer el equipo dos veces en pocos segundos, y una función que el equipo
  ha descartado deja de estar disponible, con una notificación que dice cuál y en qué
  equipo. Si más tarde el equipo la informa activada, puesta desde el control remoto, por
  ejemplo, vuelve a ofrecerse; **Volver a ofrecer las funciones que el equipo rechazó** en
  las opciones lo olvida todo.
- **Comprobar funciones**, en la página del dispositivo, lo averigua de una vez:
  activa y apaga enseguida cada función que encaja con el modo actual y guarda lo que el
  equipo conserva. El encendido y el modo no cambian, así que una función de otro modo
  se comprueba pulsando de nuevo en ese modo; la autolimpieza queda fuera, porque inicia
  un ciclo que congela el serpentín interior. El equipo pita con cada comando. Una función
  que el equipo ha informado activada nunca se toma por ausente.
- **Un sensor sin termómetro detrás** queda vacío o muestra un valor que nunca cambia.
  **Desescarche** sigue apagado en un equipo que nunca desescarcha.

<details>
<summary>Captura de pantalla: el resultado de «Comprobar funciones»</summary>

![La notificación de «Comprobar funciones»: qué funciones tiene el equipo, cuáles le faltan y quedan ocultas, y cuáles no se comprobaron en este modo.](images/check-es.png)

</details>

Una entidad que tu equipo no necesita puede desactivarse en la página del dispositivo.
Si se deja como está, no hace daño.

## Ejemplos

La mayoría son automatizaciones que funcionan todos los días en una casa con tres equipos
así, reducidas a lo esencial. Los nombres de las entidades son de ejemplo: Home Assistant
los forma a partir del nombre que le diste al equipo, así que revisa la lista de entidades
para ver los exactos.

### Enfriar la habitación mientras hay alguien

Un sensor de presencia sabe mejor que un horario cuándo una habitación necesita frío.
Enciende cuando la presencia se mantiene dos minutos y la habitación está caliente, y
apaga cinco minutos después de que todos se fueron:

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

Decidir según la temperatura de la propia habitación, y no según el clima, evita enfriar
aún más una habitación que ya está fresca.

### No apagar con el compresor bajo carga

Detenerse con una potencia alta es más duro para el compresor que hacerlo con una baja.
Cuando la habitación se queda vacía, deja primero que la potencia baje:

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

### Autolimpieza por horas de compresor, no por calendario

La autolimpieza congela el serpentín interior y lo descongela, lavando el polvo. El ciclo
es ruidoso y enfría la habitación, y vale la pena hacerlo después de trabajo real: en
invierno, un equipo que solo calienta no lo necesita cada mes. Cuenta las horas que el
compresor realmente funcionó e inicia el ciclo en una tarde cálida, con el equipo apagado
y la habitación vacía:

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

Contar por «el equipo está en refrigeración» sería un error: un termostato mantiene un
equipo en refrigeración durante horas con el compresor parado. El sensor del compresor
muestra lo que realmente pasa.

### Pantalla apagada y ventilador silencioso por la noche

La pantalla del equipo ilumina un dormitorio a oscuras, y cada cambio del ventilador
pita. Por la noche apaga la pantalla y pon el ventilador en velocidad silenciosa; por la
mañana, vuelve atrás:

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

Si tienes una cortina que se cierra o un interruptor de «dormimos», son mejor disparador
que el reloj.

### Avisar de un serpentín que se congela

Un serpentín que se mantiene bajo cero indica un filtro tapado o poco refrigerante:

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

### Contar los arranques del compresor por día

Lo que desgasta el compresor son los arranques, no el tiempo de funcionamiento. El equipo
no tiene ese contador, pero es fácil de armar:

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

El mismo ayudante en modo `time` muestra cuántas horas funcionó hoy el compresor.

## Privacidad y red

- **El uso diario es local.** Las consultas y los comandos van solo entre Home Assistant
  y el equipo, por la red local o por Bluetooth. No se envía nada a ninguna nube.
- **La nube de AUX Home se consulta una sola vez**, y solo si decides iniciar sesión
  cuando un módulo más nuevo no entrega su código de acceso. El correo y la contraseña van
  al servidor de AUX para esa única solicitud y no se guardan. AirCore no es un producto
  de AUX: AUX puede cambiar su nube en cualquier momento, y entonces esta vía puede dejar
  de funcionar. El control local no depende de ella.
- **Bluetooth se usa para dos cosas**: configurar un equipo y controlar un equipo que se
  añadió por Bluetooth. Durante la configuración, la red WiFi y su contraseña llegan al
  módulo por Bluetooth; Home Assistant no guarda ninguna de las dos. Al módulo también
  se le dan las direcciones de la nube de AUX Home que usaría de todos modos.
- **Qué se guarda**: la dirección, la MAC y, en un módulo más nuevo, su código de acceso,
  en la entrada de configuración del equipo. Los diagnósticos omiten la dirección, la MAC
  y el código de acceso.

Los protocolos locales de estos módulos son candados débiles: quien pueda alcanzar un
equipo por la red puede controlarlo, con esta integración o sin ella. Consulta
[SECURITY.md](../SECURITY.md).

## Eliminación

Configuración → Dispositivos y servicios → **AirCore** → tres puntos junto al equipo →
«Eliminar». Las entidades y el dispositivo desaparecen junto con la entrada. El equipo en
sí no pierde nada: la integración no guarda ajustes en él y no requiere desemparejar.

Para eliminar la integración por completo, borra `custom_components/aircore` (o quítala
en HACS o en el Marketplace) y reinicia Home Assistant.

## Limitaciones conocidas

**Los temporizadores** no se ofrecen. La trama de ajustes sí lleva el temporizador del
control remoto (sus horas y minutos y un bit que lo activa), pero devolverlo lo activaría
de nuevo con cada comando, así que AirCore lo deja fuera de lo que escribe.

**iFeel** se puede activar y desactivar, pero es imposible darle al equipo las lecturas
de tu propio sensor: el protocolo no tiene un comando para escribir una temperatura
externa. Con iFeel activado, el equipo toma la temperatura de su control remoto.

**Las lecturas fuera de lo posible** (un serpentín por encima de 80 °C, el aire exterior
por encima de 70 °C, un compresor por encima de 95 °C) se descartan: de vez en cuando el
equipo envía un paquete corrupto en el que varios valores saltan a la vez y regresan un
segundo después. Los límites son amplios a propósito: la calefacción lleva un serpentín
por encima de cincuenta, y por abajo no se corta nada, porque un serpentín que se congela
sí baja de cero.

**Las aletas horizontales** tienen solo dos estados: oscilando o no. Las posiciones
intermedias no se informan, aunque el control remoto puede detenerlas en cualquier punto.

**La versión de firmware** no se muestra en los módulos más nuevos: no tienen una
solicitud que la devuelva.

**El consumo de energía** que muestran las apps del fabricante son estadísticas de la
nube; el equipo no lo informa por la red local.

**Los campos del compresor** se leen de una disposición de bytes que puede diferir entre
marcas. Una lectura que contradice el estado del equipo se descarta en lugar de mostrarse
como un número verosímil pero erróneo: un compresor que figura en marcha con el
equipo apagado se muestra detenido, y un termómetro con una lectura imposible deja vacío
su sensor.

## Cómo funciona

El módulo más antiguo habla el protocolo clásico de Broadlink por el puerto UDP 80. Los
módulos más nuevos llevan las mismas solicitudes al equipo por el puerto TCP 12416, en
sesiones cifradas con el código de acceso del módulo y su MAC, y reciben su red WiFi por
Bluetooth mientras se configuran. Las tramas, las claves y el mensaje de configuración se
describen en [docs/PROTOCOL.md](PROTOCOL.md).

## Informar sobre un equipo, contribuir

Un equipo que funciona, uno que no, una idea: los
[formularios de issues](https://github.com/maxmirazh33/aircore/issues/new/choose) piden lo
que ayuda. Cómo preparar las pruebas, las traducciones y lo demás está en
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Licencia

MIT

AirCore es un proyecto independiente, no creado, respaldado ni soportado por Broadlink,
AUX ni los fabricantes de los equipos. Sus nombres se usan solo para indicar con qué
dispositivos y apps funciona.
