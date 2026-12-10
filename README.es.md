<img src="custom_components/aircore/brand/logo.png" alt="AirCore" width="420">

[English](README.md) · [Русский](README.ru.md) · **Español**

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

# AirCore

**Aires acondicionados Broadlink con la app AC Freedom en Home Assistant**

Control directo de los aires acondicionados que se manejan con la app **AC Freedom**: AUX
y las muchas marcas construidas sobre su hardware. Llevan un módulo WiFi Broadlink
integrado, y Home Assistant se comunica con él por la red local: sin nube, sin broker
MQTT, sin puentes intermedios.

## ¿Funcionará mi equipo?

**Si el equipo se controla con la app AC Freedom, lo más probable es que sí.** El nombre
del panel frontal importa poco: muchas marcas venden equipos fabricados por AUX, con la
misma electrónica y el mismo módulo WiFi. La integración no necesita ni la app ni su
cuenta. Los equipos con los que se desarrolló la integración siguen añadidos a AC Freedom y
funcionan en ambos; con algunos firmwares, según se reporta, un equipo añadido a la app deja de
responder en la red local; consulta [Si no se puede añadir un equipo](#si-no-se-puede-añadir-un-equipo).

**Reportados como funcionales en la red local:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Vendidos con AC Freedom**, según los manuales de los fabricantes o reportes de
propietarios: ANDE, Argo, TECO, York.

**Construidos sobre la misma electrónica**: un equipo así sirve si viene con el módulo
WiFi de fábrica y AC Freedom: Arielli, Baxi, Baymak, Centek, Costway, Dimstal, Electrolux,
Elgin, Energolux, Family Line, Fujico, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu,
Kenwood, Loriot, Mirage, Osaka, Quadro, Roda, Rovex, Royal Clima, RVX, Samurai,
Scarlett, Sevra, Shivaki, Smart Air, Snow Leopard, Subtropic, Tesla, Toyotomi, Vertex,
Vortex, VOX, Xigma, Zephir, Biryusa.

**En estos equipos se encuentran dos tipos de módulo WiFi.** Ambos son fabricados por
Broadlink, y la integración los distingue por sí sola:

- **el más antiguo** habla el protocolo clásico de Broadlink (tipo de dispositivo
  `0x4E2A`). AC Freedom muestra su firmware como 10xxx;
- **el más nuevo** ejecuta el firmware propio de AUX sobre un chip Realtek RTL8710B o
  RTL8720C. AC Freedom muestra su firmware como 52xxx o 62xxx, y el router lista el
  equipo como `AC_SMT-xx-xx-xx`. Los propietarios lo han encontrado en equipos ANDE,
  Argo, AUX, Centek, Rcool, Rinnai y Tornado fabricados desde aproximadamente 2020. El
  soporte para este módulo es [experimental](#módulos-aux-más-nuevos-experimental).

Ni la marca ni el modelo indican qué módulo tiene un equipo: el mismo modelo se ha
vendido con ambos. El número de firmware en AC Freedom sí lo indica.

**Qué no es compatible:**

- **Equipos configurados en AUX Home**, la otra app de la marca, con una nube propia: la
  compatibilidad es experimental y todavía no está confirmada. El equipo se añade con la
  contraseña que guarda la nube de AUX Home (ver más abajo).
- **Bombas de calor** que calientan agua: AC Freedom también las controla, pero son un
  tipo de dispositivo distinto.
- **Kentatsu KSGMA26HFAN1 y Royal Clima RCI-PF40HN**: hablan un protocolo diferente.

¿Falta tu marca, o alguna de las listadas falló? Por favor
[abre un issue](https://github.com/maxmirazh33/aircore/issues) con la marca y el
modelo: la lista se mantiene a partir de esos reportes.

## Qué lee además de los ajustes

Junto con el modo, la temperatura y el ventilador, la integración reporta el estado del
circuito de refrigeración:

- **si el compresor realmente está funcionando**, no «si el equipo está encendido»;
- **potencia del compresor** en porcentaje;
- **temperatura del serpentín interior, del serpentín exterior y del compresor**;
- **temperatura exterior**, tomada del termómetro de la unidad exterior;
- **descongelación**: la pausa en la calefacción mientras la unidad exterior derrite su
  hielo.

Esto hace visibles los arranques reales del compresor. Los arranques son lo que desgasta
el equipo e impulsa el consumo de electricidad, y sin embargo solo con la temperatura del
aire únicamente se pueden adivinar.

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

## Configuración

Configuración → Dispositivos y servicios → Añadir integración → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Los equipos se descubren automáticamente en la red: elige el tuyo de la lista y ponle un
nombre. Si un equipo permanece en silencio (otra subred, router que filtra broadcasts),
introduce su dirección a mano: la sonda dirigida a una sola dirección sí pasa, y la MAC
se lee del propio dispositivo.

Una vez añadido un equipo, los demás no necesitan el diálogo. Cada vez que se inicia, la
integración busca en la red y coloca los equipos que encuentra en **Descubierto** en la
página de Dispositivos y servicios, donde cada uno solo necesita un nombre. Un equipo que
acaba de unirse a la red WiFi también aparece ahí.

### Módulos AUX más nuevos (experimental)

Los equipos de los últimos años (AUX y las marcas construidas sobre su hardware) llevan
un módulo Broadlink más nuevo con el firmware propio de AUX. Ya no habla el protocolo
clásico de Broadlink: firmware 52xxx o 62xxx en la app del fabricante, un nombre de red
como `AC_SMT-xx-xx-xx`, y ninguna respuesta en el puerto UDP 80. Un módulo así mantiene un
servidor TCP local en el puerto 12416, y la integración se comunica con el equipo a
través de él, igualmente sin la nube. El equipo se encuentra en la red o se añade por su
dirección de la misma manera; no hay que elegir nada.

El módulo entrega la contraseña con la que se cifra su conexión una sola vez: el firmware
52xxx, después de cada encendido; los firmwares posteriores, solo cuando se configura el
módulo. La integración la toma cuando se añade el equipo y la conserva. Un equipo
configurado en AC Freedom se añade de inmediato: según el reporte de un propietario, la
app llega al equipo a través de la nube y no toca la contraseña.

Un módulo que no entrega su contraseña ya la dio, lo más probable a la app con la que se
configuró. El formulario ofrece entonces dos caminos: escribir la contraseña o iniciar
sesión una vez en AUX Home para que la integración tome la contraseña que esa nube
guarda para el equipo. El correo y la contraseña se usan solo para esa solicitud y no se
guardan; a partir de ahí el equipo se controla por la red local. Iniciar sesión cierra la
sesión de la cuenta en la app del celular. Con el firmware 52xxx también sirve
desconectar el equipo de la corriente durante un minuto y añadirlo de nuevo.

Home Assistant puede configurar por sí mismo, por Bluetooth y sin ninguna app del
fabricante, un equipo que todavía no está en el WiFi (experimental, para módulos con
Bluetooth: firmware 62xxx y los módulos de la app AUX Home). Pon el equipo en modo de
configuración con su control remoto, como lo pide la app al añadir un equipo: Home
Assistant lo detecta con su adaptador Bluetooth o un proxy Bluetooth y lo ofrece en
**Descubierto** o en la lista del formulario. Introduce la red de 2,4 GHz: el módulo
responde con su contraseña, se une a la red y se añade. Más adelante también se puede
añadir a la app AUX Home.

Cuando Home Assistant llega a un equipo así a través de un router (otra VLAN o subred),
el puerto TCP 12416 debe estar abierto, y se solicita la dirección MAC del equipo: la
conexión se cifra con ella, y a través de un router nada la revela.

Este camino se elaboró a partir del firmware del módulo y hasta ahora se ha confirmado en
un solo equipo real (AUX, firmware 52020). Si el tuyo no se añade o se comporta de forma
extraña, por favor abre un issue con el registro de depuración (ver más abajo): ahí se
escribe cada paso de la conexión.

### Si no se puede añadir un equipo

- **«El dispositivo no responde»**: nada respondió a la sonda.
  El equipo y Home Assistant pueden estar en redes distintas, pero el puerto UDP 80 debe
  pasar entre ellos en ambas direcciones; un ping exitoso no demuestra que lo haga.
- **El equipo está añadido a AC Freedom y permanece en silencio.** Con algunos firmwares
  el módulo deja de responder en la red local una vez que el equipo se añade a la app.
  Los propietarios reportan que esto ayuda: elimina el equipo en la app, restablece su
  módulo WiFi y recorre el emparejamiento de la app solo hasta que el equipo se una a la
  red WiFi, sin terminar el paso «añadir dispositivo». Entonces el equipo se controla
  únicamente desde Home Assistant.
- **«…no es un módulo de aire acondicionado compatible»**: respondió un dispositivo Broadlink, pero no es un aire acondicionado de
  tipo `0x4E2A`. Por favor abre un issue con el tipo que se muestra.
- **«…no dejó que la integración leyera el equipo»**: un módulo AUX más nuevo aceptó la conexión y luego no respondió nada. Por
  favor abre un issue con el registro de depuración.

Un equipo al que el router le asignó una nueva dirección se encuentra de nuevo por sí
solo: se reconoce por la MAC, y la nueva dirección se guarda cuando Home Assistant se
inicia o cuando el equipo pide una dirección al router. Añadir el equipo de nuevo con su
nueva dirección hace lo mismo al instante.

Para ver qué respondió y con qué tipo, activa el registro de depuración e inténtalo de
nuevo:

```yaml
logger:
  logs:
    custom_components.aircore: debug
```

### Opciones

El botón «Configurar» de la integración:

| opción | valor predeterminado | para qué sirve |
|---|---|---|
| Consulta de ajustes, segundos | 30 | el modo, la temperatura objetivo y el ventilador cambian poco |
| Consulta de sensores, segundos | 30 | la temperatura y el compresor llegan en una solicitud aparte |
| Sensores del compresor y de los serpentines | activado | desactívalo si solo necesitas climate |
| Tiempo de espera de respuesta, segundos | 5 | auméntalo si el equipo está lejos del punto de acceso |
| Modo de depuración | desactivado | escribe los paquetes sin procesar en el registro |

## Entidades

Un dispositivo por cada aire acondicionado:

- **climate**: modos (frío, calor, seco, ventilador, automático), temperatura objetivo en
  pasos de 0,5°, velocidades del ventilador (automática, baja, media, alta, silencioso,
  turbo), aletas verticales (7 posiciones) y oscilación horizontal (encendida/apagada);
- **sensores**: temperatura del aire, temperatura del serpentín interior, potencia del
  compresor, temperatura exterior, temperatura del serpentín exterior, temperatura del
  compresor;
- **sensores binarios**: compresor en marcha, descongelación;
- **interruptores**: pantalla, modo nocturno, modo económico, ionizador, autolimpieza,
  secado tras apagar, termómetro del control remoto (iFeel), calefacción auxiliar, límite de
  potencia;
- **número**: nivel del límite de potencia.

**Los termómetros de la unidad exterior** existen en los equipos inverter. Un equipo que
no los tiene no envía nada en su lugar, y el sensor queda vacío. Unos minutos después de
apagar el equipo, su parte exterior se queda en silencio, y las tres lecturas se quedan
como estaban hasta que vuelva a reportar: una vez cada pocas horas, o cuando se enciende
el equipo. Un compresor que muestra treinta grados una hora después de detenerse es uno
de esos restos.

**Modo económico** es el botón ECO del control remoto. El equipo lo acepta en
enfriamiento; en calefacción y en modo ventilador apaga el interruptor por sí mismo.

**Calefacción auxiliar** es el calentador eléctrico que algunos equipos llevan junto a la
bomba de calor. El equipo lo mantiene encendido solo en modo calefacción: en cualquier
otro modo, o apagado, apaga el interruptor por sí mismo.

**Límite de potencia** evita que el compresor de un equipo inverter supere la proporción
elegida de su potencia total, de 30 a 100 %. Al elegir un nivel se activa el límite; el
equipo olvida el nivel cuando se desactiva el límite. Un equipo limitado puede no alcanzar
la temperatura objetivo con frío o calor extremos. No todos los equipos inverter lo
tienen: de los equipos en los que se probó, uno AUX conserva el límite, y los Zanussi lo
descartan y apagan el interruptor.

**Las funciones sin control propio** (bloqueo infantil, viento confortable, grados
Fahrenheit en la pantalla) se quedan como las dejó el control remoto o la app: un comando
de Home Assistant devuelve sin cambios los bits para los que no tiene nombre.

La página del dispositivo también muestra la versión de firmware del módulo WiFi, cuando
el módulo la reporta.

### Cuando a un equipo le falta una función

Los equipos difieren: uno no tiene ionizador, otro no tiene calentador eléctrico, un
equipo on-off no tiene termómetros en su parte exterior. El protocolo no indica qué
funciones tiene un equipo, así que cada equipo recibe el conjunto completo de entidades, y
una función ausente se manifiesta así:

- **Un interruptor** acepta el comando y vuelve a apagado en pocos segundos, a más tardar
  con la siguiente consulta de ajustes: el equipo descarta lo que no puede hacer, y la
  integración muestra lo que el equipo reporta. Entonces **Nivel del límite de potencia**
  muestra «desconocido». No se genera ningún error, porque el equipo sí respondió, y nada
  más cambia en él.
- **Una función que no corresponde al modo actual** se ve igual: modo económico en
  calefacción, calefacción auxiliar fuera de calefacción, modo nocturno en modo ventilador o
  seco. Pruébala en su propio modo antes de decidir que el equipo no la tiene.
- **Un sensor sin termómetro detrás** queda vacío o muestra un valor que nunca cambia.
  **Descongelación** permanece apagada en un equipo que nunca descongela.

Una entidad que tu equipo no necesita puede desactivarse en la página del dispositivo.
Si se deja como está, no hace daño.

## Ejemplos

Los nombres de entidades que siguen son marcadores de posición: Home Assistant los
construye a partir del nombre que le diste al equipo. Revisa la lista de entidades para
ver los nombres exactos.

### Contar los arranques del compresor por día

El desgaste y la electricidad no dependen de que el aire acondicionado esté funcionando,
sino de los arranques frecuentes del compresor. El equipo no tiene un contador así, pero
es fácil armarlo:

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

El mismo helper en modo `time` muestra cuántas horas trabajó realmente el compresor:
un indicador directo del consumo.

### Avisar de un serpentín que se congela

Un serpentín que se mantiene por debajo de cero suele significar un filtro obstruido o
poco refrigerante:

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
          message: >-
            Coil below zero for over 15 minutes.
            Check the filter and refrigerant level.
```

### Modo nocturno silencioso

El equipo emite un pitido en cada cambio de velocidad del ventilador, así que de noche
conviene reducirlos al mínimo:

```yaml
automation:
  - alias: Air conditioner for the night
    triggers:
      - trigger: time
        at: "23:00:00"
    actions:
      - action: climate.set_fan_mode
        target:
          entity_id: climate.<your_unit>
        data:
          fan_mode: mute
      - action: switch.turn_off
        target:
          entity_id: switch.<your_unit>_display
```

## Eliminación

Configuración → Dispositivos y servicios → **AirCore** → tres puntos junto al equipo →
«Eliminar». Las entidades y el dispositivo desaparecen junto con la entrada. El equipo en
sí no pierde nada: la integración no guarda ajustes en él y no requiere desemparejar.

Para eliminar la integración por completo, borra `custom_components/aircore` (o quítala
en HACS) y reinicia Home Assistant.

## Limitaciones conocidas

**Los temporizadores** no son expuestos por el equipo: la estructura del protocolo tiene
los campos, pero ningún bloque de datos lleva jamás un valor de temporizador. Lo más
probable es que la app implemente los temporizadores en la nube y no en el aparato.

**iFeel** se puede activar y desactivar, pero es imposible darle al equipo las lecturas
de tu propio sensor: el protocolo no tiene un comando para escribir una temperatura
externa. Con iFeel activado, el equipo toma la temperatura de su control remoto.

**Las lecturas fuera de los límites físicamente posibles** (serpentín fuera de −40…80 °C)
se descartan: de vez en cuando el equipo envía un paquete corrupto en el que varios
valores saltan a la vez y regresan un segundo después. Los límites son amplios a
propósito: un serpentín que se congela baja de cero, la calefacción lo lleva por encima
de cincuenta, y un equipo inactivo simplemente refleja la habitación.

**Las aletas horizontales** tienen solo dos estados: oscilando o no. Las posiciones
intermedias no se reportan, aunque el control remoto puede detenerlas en cualquier punto.

**La versión de firmware** no se muestra en los módulos AUX más nuevos: no tienen una
solicitud que la devuelva.

**Los campos del compresor** se leen de una disposición de bytes que puede diferir entre
marcas. Cuando una lectura contradice el estado del equipo, se descarta y el sensor queda
vacío en lugar de mostrar un número verosímil pero erróneo.

## Protocolo

La comunicación se realiza por el puerto UDP 80; la carga útil se cifra con AES-128-CBC
usando una clave emitida durante la autenticación. Estructura de la solicitud:

```
bb 00 06 80 00 00 | CODE | 00 | SELECTOR | 01 | data
```

| código / selector | operación |
|---|---|
| `0x02` / `0x11` | leer ajustes |
| `0x02` / `0x21` | leer sensor |
| `0x0f` / `0x01` | escribir ajustes, 13 bytes de datos |

El selector se parece más a una dirección de registro que a «qué leer»: algunos de ellos
(`0x08`–`0x0e`) mueven las aletas en lugar de devolver datos.

Las respuestas comienzan con `bb 00 07` si tienen éxito y con `bb 00 01` si hay rechazo.
El equipo atiende una solicitud a la vez y rechaza las concurrentes, por lo que la
integración reintenta.

El intercambio de claves parte de una clave que es la misma para todos los dispositivos
Broadlink, por lo que el cifrado no autentica a nadie: quien pueda alcanzar el equipo por
la red puede controlarlo, con esta integración o sin ella. Mantén los equipos en una red
de confianza.

Los módulos AUX más nuevos transportan las mismas solicitudes por el puerto TCP 12416.
Un mensaje es `a5 a5`, su longitud, un tipo y un número de serie, la carga útil y un
CRC-16. Una sesión se abre con una clave formada por la contraseña del módulo y su MAC:
el cliente envía una clave de sesión cifrada con ella, y las tramas para el equipo viajan
entonces cifradas con la clave de sesión (AES-128-CBC). El módulo entrega su contraseña
al primero que la pide después de encenderse o configurarse, así que se aplica la misma advertencia:
esto tampoco es mucho candado.

## Licencia

MIT
