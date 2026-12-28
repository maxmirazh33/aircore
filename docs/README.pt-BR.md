![Controle local de ares-condicionados Broadlink com o app AC Freedom ou AUX Home no Home Assistant](images/banner-pt-BR.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Nederlands](README.nl.md) · [Italiano](README.it.md) · [Polski](README.pl.md) · **Português (Brasil)** · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · [简体中文](README.zh-Hans.md)

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

O AirCore conversa com o ar-condicionado diretamente, pela sua própria rede: o módulo
Wi-Fi Broadlink de fábrica do aparelho responde ao próprio Home Assistant. Sem nuvem do
fabricante, sem conta, sem broker MQTT, sem ponte, nada para regravar ou soldar.

- **Funciona sem internet.** Quando a nuvem do fabricante está fora do ar, lenta ou
  desativada de vez, ou quando a internet cai, o aparelho continua fazendo o que o Home
  Assistant manda.
- **Rápido.** O comando vai direto para o aparelho, sem dar a volta por um servidor no
  exterior, e o estado vem do próprio aparelho.
- **Nada sai de casa.** Suas temperaturas, seus horários e quando você está em casa não
  são enviados a ninguém.
- **O hardware de fábrica continua como está.** Nenhuma placa para comprar, nenhum
  firmware para trocar; o app do fabricante pode continuar funcionando em paralelo.
- **Em 12 idiomas.** A interface no Home Assistant está traduzida para eles, assim como
  este README.

Atende aparelhos AUX e as muitas marcas construídas sobre o hardware da AUX.

<details>
<summary>Captura de tela: um aparelho aquecendo um quarto</summary>

![Um aparelho aquecendo um quarto: leituras reais de uma tarde de inverno, com o compressor partindo, trabalhando na potência máxima e se estabilizando.](images/dashboard-pt-BR.png)

</details>

- [Meu aparelho vai funcionar?](#meu-aparelho-vai-funcionar)
- [O que ele lê além das configurações](#o-que-ele-lê-além-das-configurações)
- [Instalação](#instalação)
- [Adicionar um aparelho](#adicionar-um-aparelho)
- [Se um aparelho não puder ser adicionado](#se-um-aparelho-não-puder-ser-adicionado)
- [Opções](#opções)
- [Entidades](#entidades)
- [Exemplos](#exemplos)
- [Privacidade e rede](#privacidade-e-rede)
- [Remoção](#remoção)
- [Limitações conhecidas](#limitações-conhecidas)
- [Como funciona](#como-funciona)
- [Informar sobre um aparelho, contribuir](#informar-sobre-um-aparelho-contribuir)

## Meu aparelho vai funcionar?

**Se o aparelho é controlado pelo app AC Freedom, muito provavelmente sim.** O nome no
painel frontal importa pouco: muitas marcas vendem aparelhos fabricados pela AUX, com a
mesma eletrônica e o mesmo módulo Wi-Fi. No uso diário, a integração não precisa nem do
app nem da conta dele. Os aparelhos em que ela foi escrita continuam adicionados ao
AC Freedom e funcionam nos dois.

**Aparelhos configurados no app AUX Home**, o outro app da marca, com nuvem própria,
também são suportados; o login no AUX Home e a configuração por Bluetooth já funcionaram
em aparelhos reais, e um dono controla dois aparelhos com firmware 62018 por Bluetooth.
Se você tem um aparelho assim, funcionando ou não, conte em uma
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose): é o relato de um dono
que confirma.

**Funcionamento pela rede local confirmado:** AUX, Akai, Ballu, Dunham Bush, Rcool,
Rinnai, Tornado, Zanussi.

**Vendidos com AC Freedom ou AUX Home**, segundo os manuais dos fabricantes ou relatos
de donos: ANDE, Argo, TECO, York.

**Construídos sobre a mesma eletrônica** — um aparelho assim serve quando vem com o
módulo Wi-Fi de fábrica e um dos dois apps: Abion, AC Electric, Almacom, Arielli, Baxi,
Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux,
Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu,
Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima,
Neoline, One Air, Osaka, Pioneer (antes de 2016), Quadro, Roda, Rovex, Royal Clima, RVX,
Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard,
Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir.

### Qual módulo Wi-Fi o aparelho tem

Todos são fabricados pela Broadlink, e a integração os distingue sozinha. Nem a marca
nem o modelo dizem qual módulo um aparelho tem — o mesmo modelo já foi vendido com
módulos diferentes. Quem diz é o número do firmware mostrado no app:

| Módulo | Firmware no app | Nome no roteador |
|---|---|---|
| mais antigo, protocolo clássico da Broadlink (tipo `0x4E2A`; outros tipos [de forma experimental](#suporte-experimental)) | 10xxx | — |
| mais novo, firmware da AUX, configurado no AC Freedom | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| mais novo, configurado no AUX Home | por exemplo 71xxx | `AUX_SMT-xx-xx-xx` |

Os módulos mais novos já foram encontrados em aparelhos ANDE, Argo, AUX, Centek, Rcool,
Rinnai, Tornado e York fabricados a partir de 2020, aproximadamente.

### Suporte experimental

Um módulo mais antigo informa seu tipo Broadlink, e o AC Freedom conhece mais
ares-condicionados do que o tipo `0x4E2A`: sistemas multi-split e VRF, aparelhos com
passos de 0,5°, aparelhos sem o modo automático ou com mais velocidades de ventilador
(tipos `0x62C0`, `0xAF7F`, `0xAF82`, `0x621F`, `0x6228`, `0x51C5`, `0x6245`, `0xAC56`,
`0x4EA4`). O AirCore os aceita **de forma experimental**: eles são encontrados e
adicionados como qualquer aparelho e decodificados da mesma maneira, mas nenhum foi
confirmado ainda em um aparelho real. A página de um aparelho assim mostra «Air
conditioner (type 0x…, experimental)». Funcionando ou não, conte em uma
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose) com a marca e o
modelo: é o relato de um dono que torna um tipo suportado.

**Bombas de calor, desumidificadores e aparelhos portáteis** ainda não são decodificados.
Mesmo assim, adicionar um deles pelo endereço ajuda: o formulário diz que o tipo ainda
não é suportado, e o log do Home Assistant recebe um aviso, começando com
`AirCore: device type`, com o que o dispositivo respondeu. Abra uma issue
[“Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml)
com essa linha e o modelo, e o suporte é construído junto com você.

**Ares-condicionados do app Intelligent AC** (TCL, Hyundai e outros) falam outra língua
pelo mesmo tipo de módulo e também ainda não são decodificados; adicionar um deles pelo
endereço grava o estado dele no log da mesma forma. Um módulo vinculado no app pode estar
bloqueado e não entregar seu estado; a linha do log então diz isso, e uma issue ajuda
mesmo assim.

### O que não é compatível

- **Bombas de calor** que aquecem água: o AC Freedom também as controla, mas são outro
  tipo de dispositivo e ainda não são decodificadas; como ajudar está em
  [Suporte experimental](#suporte-experimental).
- **Kentatsu KSGMA26HFAN1 e Royal Clima RCI-PF40HN**: falam um protocolo diferente.

Sua marca não está na lista, ou uma da lista não funcionou?
[Abra uma issue](https://github.com/maxmirazh33/aircore/issues/new/choose) com a marca,
o modelo e o número do firmware: a lista é mantida a partir desses relatos.

## O que ele lê além das configurações

Além de modo, temperatura e ventilador, a integração informa o estado do circuito de
refrigeração:

- **se o compressor está realmente funcionando** — e não «se o aparelho está ligado»;
- **potência do compressor** em porcentagem;
- **temperatura da serpentina interna, da serpentina externa e do compressor**;
- **temperatura externa**, pelo termômetro da unidade externa;
- **degelo** — a pausa no aquecimento enquanto a unidade externa derrete o gelo;
- **código de falha** — o código que o aparelho informa quando algo dá errado, 0 enquanto
  está tudo bem.

Isso deixa visíveis as partidas reais do compressor. São as partidas que desgastam o
aparelho e puxam o consumo de energia, mas só pela temperatura do ar dá apenas para
adivinhar quando elas acontecem.

Modo, temperatura desejada, velocidade do ventilador e as duas oscilações também são
expostos como sensores, além da entidade climate, porque o Home Assistant não desenha
histórico de atributos de climate além da temperatura.

<!-- ha-marketplace:exclude-start -->
## Instalação

**Home Assistant 2026.11 e mais recentes:** abra Configurações → Marketplace, procure
**AirCore** e instale.

**Versões anteriores:** procure **AirCore** no HACS, instale a integração e reinicie o
Home Assistant.

O botão abre o certo dos dois:

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**Manualmente:** copie `custom_components/aircore` para a pasta `custom_components` da
sua configuração e reinicie o Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Adicionar um aparelho

Configurações → Dispositivos e serviços → Adicionar integração → **AirCore**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

Os formulários e os nomes das entidades seguem o idioma do Home Assistant e existem em
12 idiomas: inglês, russo, espanhol, alemão, francês, holandês, italiano, polonês,
português (Brasil), turco, tcheco e chinês (simplificado).

### Um aparelho na sua rede

Os aparelhos são encontrados na rede automaticamente: escolha o seu na lista e dê um
nome a ele. Se um aparelho não responder (sub-rede diferente, roteador filtrando
broadcasts), digite o endereço dele à mão: uma consulta direcionada a um único endereço
passa, e o MAC é lido do próprio dispositivo.

<details>
<summary>Captura de tela: adicionando um aparelho</summary>

![O formulário de adição lista os aparelhos encontrados na rede; um aparelho que não aparece é adicionado pelo endereço.](images/add-pt-BR.png)

</details>

Depois que um aparelho é adicionado, os outros não precisam do diálogo. Toda vez que
inicia, a integração procura na rede e coloca os aparelhos encontrados em
**Descoberto** na página Dispositivos e serviços, onde cada um só precisa de um nome. Um
aparelho que acabou de entrar na rede Wi-Fi também aparece ali, assim como um aparelho
que o roteador mudou para outro endereço — ele é reconhecido pelo MAC e o novo endereço
é salvo.

### O código de acesso de um módulo mais novo

Um módulo mais novo protege a conexão com um código de acesso e entrega esse código só
uma vez: o firmware 52xxx depois de cada vez que é ligado na energia, firmwares
posteriores só enquanto o módulo está sendo configurado. A integração obtém o código
quando o aparelho é adicionado e o guarda. Um aparelho configurado no AC Freedom
normalmente é adicionado na hora: segundo o relato de um dono, o app chega ao aparelho
pela nuvem e não mexe no código de acesso.

Um módulo que não entrega o código de acesso já o entregou antes, muito provavelmente ao
app que o configurou. O formulário então oferece dois caminhos:

- **Entrar no AUX Home e obtê-lo de lá** — a integração entra uma vez, encontra o
  aparelho pelo MAC e obtém o código de acesso que a nuvem AUX Home guarda para ele. O
  e-mail e a senha são usados só nessa consulta e não são armazenados; daí em diante o
  aparelho é acessado localmente. Uma conta AUX Home fica conectada em um dispositivo de
  cada vez, então o app no celular é desconectado e você precisa entrar nele de novo.
- **Inserir o código de acesso** — dez caracteres, como a nuvem AUX Home mostra, ou
  vinte dígitos hexadecimais.

Com o firmware 52xxx, desligar o aparelho da tomada por um minuto e adicioná-lo de novo
também funciona.

Um módulo que não responde a nenhuma das formas acima continua alcançável por Bluetooth.
Um módulo vinculado ao aplicativo AUX Home aceita ali uma sessão de qualquer um — a
chave da sessão é guardada pelo firmware, não por um segredo — e libera o controle para
o código que o AUX Home lista. Quando o código não abre sessão pela rede e o módulo está
à vista do Bluetooth do Home Assistant, o aparelho é adicionado por Bluetooth: daí em
diante ele é consultado por uma conexão Bluetooth mantida entre as consultas, e a
entrada precisa do módulo visível por Bluetooth quando o Home Assistant inicia. Em um
Home Assistant sem Bluetooth próprio, um ESP32 como proxy de Bluetooth perto do aparelho
faz isso. Com o firmware 62018, segundo o relato de um dono, tanto o estado quanto os
comandos funcionam por este caminho; se funciona ou não com o seu aparelho, diga em uma
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Um aparelho que ainda não está no Wi-Fi — por Bluetooth

Um módulo mais novo com Bluetooth (firmware 62xxx e os módulos do AUX Home) pode ser
configurado pelo próprio Home Assistant, sem nenhum app do fabricante:

1. Coloque o aparelho no modo de configuração do Wi-Fi com o controle remoto, do jeito
   que o app do fabricante pede ao adicionar um aparelho.
2. O Home Assistant o detecta pelo adaptador Bluetooth ou por um proxy Bluetooth e o
   oferece em **Descoberto** — ou escolha-o na lista do formulário, marcado como
   “Bluetooth: ainda sem Wi-Fi”.
3. Digite um nome, a rede de 2,4 GHz e a senha dela.

O módulo responde com seu código de acesso, entra na rede, e a integração o adiciona
assim que ele aparece lá — ou pede o endereço dele quando o Home Assistant não o detecta
atrás de um roteador. O módulo fica livre de qualquer conta de fabricante e ainda pode
ser adicionado ao app AUX Home depois. Alguns firmwares dão ao módulo um novo código de
acesso quando o app o configura; o AirCore então pede o código ao módulo e, se o app o
tiver obtido primeiro, o aparelho é adicionado de novo com **Entrar no AUX Home e obtê-lo
de lá**.

A configuração por Bluetooth já funcionou em um módulo com firmware 62018: ele aceitou a
rede e entregou seu código. Se funciona ou não com o seu aparelho, conte em uma
[issue](https://github.com/maxmirazh33/aircore/issues/new/choose).

### Atrás de um roteador

Quando o Home Assistant chega a um aparelho através de um roteador (outra VLAN ou
sub-rede), a porta do módulo tem que passar nos dois sentidos: UDP 80 para o módulo mais
antigo, TCP 12416 para o mais novo. Para um módulo mais novo, o endereço MAC também é
pedido: a conexão é protegida com ele, e através de um roteador nada o revela. A lista
de clientes do roteador mostra o MAC.

Nada encontra um aparelho assim quando o endereço dele muda. Abra os três pontos ao lado
dele na página da integração, escolha **Reconfigurar** e digite o novo endereço: o
formulário verifica se o mesmo aparelho responde ali.

## Se um aparelho não puder ser adicionado

| O que o formulário diz | O que significa e o que fazer |
|---|---|
| O dispositivo não responde | Nada respondeu à consulta. A porta UDP 80 (módulo mais antigo) ou a porta TCP 12416 (o mais novo) tem que passar entre o aparelho e o Home Assistant; um ping bem-sucedido não prova que passa. |
| …ainda não é suportado | Um dispositivo Broadlink respondeu, mas o AirCore ainda não sabe decodificar o tipo dele. O que ele respondeu está no log, em um aviso que começa com `AirCore: device type`: abra uma issue [“Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) com essa linha e o modelo. |
| O módulo recusa o controle local: ele está bloqueado no app do fabricante | O app com que o aparelho foi configurado bloqueou o módulo, que não deixa mais ninguém entrar. Adicione o aparelho de novo no AC Freedom e interrompa a configuração assim que ele entrar na rede, antes de o app pedir um cômodo; ou tire o bloqueio no app BroadLink (abra o aparelho, … no canto superior direito, «Lock device»). |
| …não deixou a integração ler o aparelho | Um módulo mais novo aceitou a conexão e depois não respondeu nada. Se você digitou o MAC, confira; caso contrário, abra uma issue com o log de depuração. |
| O módulo não aceitou este código de acesso | O código digitado não é o do módulo: confira e tente de novo. |
| O módulo não aceitou o código de acesso da nuvem AUX Home · O aparelho não aceitou o código de acesso que ele mesmo entregou por Bluetooth | O módulo recusou um código que ele deveria conhecer: abra uma issue com o log de depuração. |
| O AUX Home recusou o e-mail ou a senha | Confira-os: são os mesmos com que você entra no app AUX Home. O AirCore procura a conta em todos os servidores regionais; o país só decide qual é consultado primeiro. |
| O AUX Home recusou o login: … | O formulário mostra o motivo dado pelo servidor. Uma conta criada com número de telefone, Google ou Facebook precisa primeiro de uma senha definida no app AUX Home; após tentativas sem sucesso, entre uma vez no app e tente novamente. |
| Esta conta não tem nenhum ar-condicionado com este endereço MAC | Entre com a conta à qual o aparelho foi adicionado (um aparelho compartilhado também vale). |
| O aparelho aceitou a rede, mas guardou seu código de acesso | O aparelho não estava no modo de configuração. Redefina o Wi-Fi dele com o controle remoto e tente de novo. |

**Um aparelho adicionado ao AC Freedom fica em silêncio.** Com alguns firmwares, o módulo
para de responder na rede local quando o aparelho é adicionado ao app. Segundo relatos de
donos, isto ajuda: exclua o aparelho no app, redefina o módulo Wi-Fi e faça o
pareamento do app só até o aparelho entrar na rede Wi-Fi, sem concluir a etapa
«adicionar dispositivo».

Para ver cada etapa da conexão enquanto um aparelho está sendo adicionado, ligue o log de
depuração sem reiniciar: em Ferramentas de desenvolvedor → Ações, mude para o modo YAML e
execute:

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

Depois tente de novo e veja o log. Para um aparelho já adicionado, **Log de depuração
(cada etapa e os quadros brutos)** nas opções da integração faz o mesmo e o desliga de
novo.

O código de acesso do módulo nunca é gravado no log; o MAC é — oculte-o se for publicar
o log.

## Opções

O botão “Configurar” da integração:

| Opção | Padrão | Por quê |
|---|---|---|
| Consulta das configurações, segundos | 30 | modo, temperatura desejada e ventilador mudam raramente |
| Consulta dos sensores, segundos | 30 | temperatura e compressor vêm em uma consulta separada |
| Sensores, interruptores e limite de potência | ligado | desligado deixa só a entidade climate |
| Tempo limite de resposta, segundos | 5 | aumente se o aparelho estiver longe do ponto de acesso |
| Log de depuração (cada etapa e os quadros brutos) | desligado | grava na hora no log cada etapa do AirCore e os quadros brutos de cada consulta, sem configuration.yaml nem reinício; desligado, o log volta a ser como antes |
| Oferecer de novo as funções que o aparelho recusou | desligado | aparece quando o aparelho recusou uma função, veja abaixo |

## Entidades

Um dispositivo por ar-condicionado:

- **climate** — modos (resfriar, aquecer, desumidificar, ventilador, automático),
  temperatura desejada em passos de 0,5°, velocidades do ventilador (auto, baixa, média,
  alta, silencioso, turbo), aletas verticais (oscilação, auto e cinco posições fixas) e
  oscilação horizontal (liga/desliga);
- **sensores** — temperatura do ar, temperatura da serpentina interna, potência do
  compressor, temperatura externa, temperatura da serpentina externa, temperatura do
  compressor, além de modo, temperatura desejada, velocidade do ventilador e as duas
  oscilações para o histórico;
- **sensores binários** — compressor funcionando, degelo;
- **sensor de diagnóstico** — código de falha;
- **interruptores** — display, modo noturno, modo econômico, ionizador, autolimpeza,
  secagem após desligar, termômetro do controle remoto (iFeel), aquecimento auxiliar,
  limite de potência;
- **interruptores de funções que poucos modelos têm** — trava infantil, fluxo de ar
  confortável, resfriamento sem vento, ar fresco, detecção de presença, indicador de
  qualidade do ar (a luz de um modelo com módulo de ar fresco que mostra quão limpo está o
  ar); um aparelho sem alguma delas a recusa, veja abaixo;
- **botão** — verificar funções;
- **número** — nível do limite de potência.

<details>
<summary>Captura de tela: a página do dispositivo</summary>

![A página do dispositivo de um aparelho.](images/device-pt-BR.png)

</details>

**Os termômetros da unidade externa** existem em aparelhos inverter. Um aparelho que não
os tem não envia nada no lugar deles, e o sensor fica vazio. Alguns minutos depois que o
aparelho é desligado, a parte externa fica em silêncio, e as três leituras ficam como
estavam até ela informar de novo: uma vez a cada poucas horas, ou quando o aparelho é
ligado. Um compressor que mostra trinta graus uma hora depois de parar é uma sobra
dessas. No frio, a parte externa também acorda a cada poucas horas enquanto o aparelho
está desligado, e a temperatura do compressor sobe sozinha; dois cômodos podem diferir
em dez graus porque cada sensor guarda a última leitura da sua própria unidade.

**Modo econômico** é o botão ECO do controle remoto. O aparelho o aceita no resfriamento;
no aquecimento e na ventilação ele mesmo volta o interruptor para desligado.

**Aquecimento auxiliar** é o aquecedor elétrico que alguns aparelhos têm ao lado da
bomba de calor. O aparelho o mantém ligado só no modo de aquecimento: em qualquer outro
modo, ou desligado, ele mesmo volta o interruptor para desligado.

**Limite de potência** impede que o compressor de um aparelho inverter passe da fração
escolhida da sua potência máxima, de 30 a 100 %. Escolher um nível liga o limite; o
aparelho esquece o nível quando o limite é desligado. Um aparelho limitado pode não
chegar à temperatura desejada em frio ou calor intensos. Nem todo aparelho inverter tem
esse recurso: dos aparelhos em que foi testado, um AUX mantém o limite, e os Zanussi o
descartam e voltam o interruptor para desligado.

**Funções sem controle próprio** — graus Fahrenheit no display, o relógio do aparelho e
o resto — ficam como o controle remoto ou o app as deixaram: um comando do Home Assistant
devolve sem alteração os bits que aqui não têm nome.

A página do dispositivo também mostra a versão do firmware do módulo Wi-Fi, quando o
módulo a informa.

### Quando falta uma função ao aparelho

Os aparelhos são diferentes: um não tem ionizador, outro não tem resistência elétrica,
um aparelho sem inverter não tem termômetros na unidade externa. O protocolo não diz
quais funções um aparelho tem, então cada aparelho recebe todas as entidades, e o
AirCore as restringe sozinho:

- **Uma função que não combina com o estado do aparelho** não pode ser ligada, e o Home
  Assistant diz por quê: o modo econômico só na refrigeração e não junto com o limite de
  potência, o aquecimento auxiliar só no aquecimento, o modo noturno só na refrigeração,
  desumidificação e aquecimento, o fluxo de ar confortável nem no aquecimento nem no
  automático, o resfriamento sem vento só na refrigeração, a autolimpeza só com o aparelho
  desligado, o ionizador, o iFeel, a trava infantil e a detecção de presença só com o
  aparelho funcionando e, com a trava infantil ligada, nada além dela. O indicador de
  qualidade do ar só funciona com o ar fresco ligado. O interruptor fica como está. Uma
  automação troca o modo primeiro, ou faz isso na mesma ação.
- **Uma função que falta ao aparelho** é descoberta na hora: depois que uma função é
  ligada, o AirCore lê o aparelho de novo duas vezes em poucos segundos, e uma função que
  o aparelho descartou fica indisponível, com uma notificação que diz qual e em qual
  aparelho. Se depois o aparelho a informar ligada, pelo controle remoto, por exemplo, ela
  volta a ser oferecida; **Oferecer de novo as funções que o aparelho recusou** nas opções
  esquece tudo isso.
- **Verificar funções**, na página do dispositivo, descobre isso de uma vez: liga e
  desliga em seguida cada função que combina com o modo atual e guarda o que o aparelho
  mantém. A energia e o modo ficam como estão, então uma função de outro modo é
  verificada apertando de novo nesse modo; a autolimpeza fica de fora, pois inicia um
  ciclo que congela a serpentina interna. O aparelho apita a cada comando. Uma função que
  o aparelho informou ligada nunca é tida como ausente.
- **Um sensor sem termômetro por trás** fica vazio ou mostra um valor que nunca muda.
  **Degelo** fica desligado em um aparelho que nunca degela.

<details>
<summary>Captura de tela: o resultado de “Verificar funções”</summary>

![A notificação de “Verificar funções”: quais funções o aparelho tem, quais faltam e agora ficam ocultas, e quais não foram verificadas neste modo.](images/check-pt-BR.png)

</details>

Uma entidade que não serve para o seu aparelho pode ser desativada na página do
dispositivo. Se ficar como está, não faz mal nenhum.

## Exemplos

A maioria vem de automações que rodam todos os dias em uma casa com três aparelhos
desses, reduzidas ao essencial. Os nomes das entidades são marcadores: o Home Assistant
os monta a partir do nome que você deu ao aparelho, então confira os nomes exatos na
lista de entidades.

### Resfriar o cômodo enquanto houver alguém nele

Um sensor de presença sabe melhor do que um horário quando um cômodo precisa ser
resfriado. Ligue quando a presença durar dois minutos e o cômodo estiver quente,
desligue cinco minutos depois que todos tiverem saído:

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

Decidir pela temperatura do próprio cômodo, e não pelo clima lá fora, evita esfriar
ainda mais um cômodo que já está fresco.

### Não desligar sob carga

Parar em potência alta é mais pesado para o compressor do que parar em potência baixa.
Quando o cômodo esvaziar, deixe a potência baixar primeiro:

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

### Autolimpeza por horas de compressor, não pelo calendário

O ciclo de autolimpeza congela a serpentina interna e a descongela, lavando a poeira. Ele
é barulhento e esfria o cômodo, e vale a pena rodá-lo depois de trabalho de verdade — no
inverno, um aparelho que só aquece não precisa dele todo mês. Conte as horas em que o
compressor realmente funcionou e inicie o ciclo em uma tarde quente, com o aparelho
desligado e o cômodo vazio:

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

Contar por «o aparelho está no modo de resfriamento» seria errado: um termostato mantém
o aparelho em resfriamento por horas com o compressor parado. O sensor do compressor
mostra o que realmente acontece.

### Display apagado e ventilador silencioso à noite

O display do aparelho ilumina um quarto escuro, e cada mudança do ventilador apita. À
noite, apague o display e coloque o ventilador no silencioso; de manhã, volte:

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

Uma cortina fechando ou um interruptor de «dormindo» é um gatilho melhor do que o
relógio, se você tiver um.

### Avisar sobre serpentina congelando

Uma serpentina que fica abaixo de zero indica filtro entupido ou falta de gás
refrigerante:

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

### Contar as partidas do compressor por dia

São as partidas, e não o tempo de funcionamento, que desgastam o compressor. O aparelho
não tem esse contador, mas é fácil montar um:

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

O mesmo helper no modo `time` mostra quantas horas o compressor trabalhou hoje.

## Privacidade e rede

- **O uso diário é local.** Consultas e comandos passam só entre o Home Assistant e o
  aparelho, pela rede local ou por Bluetooth. Nada é enviado a nenhuma nuvem.
- **A nuvem AUX Home é consultada uma vez**, e só se você escolher entrar quando um
  módulo mais novo não entrega o código de acesso. O e-mail e a senha vão para o
  servidor da AUX nessa única consulta e não são armazenados.
  O AirCore não é um produto da AUX: a AUX pode mudar sua nuvem a qualquer momento, e
  então este caminho pode deixar de funcionar. O controle local não depende dele.
- **O Bluetooth é usado para duas coisas**: configurar um aparelho e controlar um
  aparelho adicionado por Bluetooth. Durante a configuração, a rede Wi-Fi e a senha dela
  vão para o módulo por Bluetooth; o Home Assistant não guarda nenhuma das duas. O
  módulo também recebe os endereços da nuvem AUX Home que ele usaria de qualquer forma.
- **O que é armazenado**: o endereço, o MAC e, para um módulo mais novo, o código de
  acesso dele, na entrada de configuração do aparelho. Os diagnósticos deixam de fora o
  endereço, o MAC e o código de acesso.

Os protocolos locais desses módulos são trancas fracas: quem consegue chegar a um
aparelho pela rede consegue controlá-lo, com esta integração ou sem ela. Veja
[SECURITY.md](../SECURITY.md).

## Remoção

Configurações → Dispositivos e serviços → **AirCore** → três pontos ao lado do aparelho →
“Excluir”. As entidades e o dispositivo somem junto com a entrada. O aparelho em si não
perde nada: a integração não guarda configurações nele e não exige desvincular nada.

Para remover a integração por completo, apague `custom_components/aircore` (ou remova-a
no HACS ou no Marketplace) e reinicie o Home Assistant.

## Limitações conhecidas

**Timers** não são oferecidos. O quadro de configurações carrega o timer do controle
remoto — horas, minutos e um bit que o arma —, mas enviá-lo de volta o armaria de novo a
cada comando, por isso o AirCore o deixa de fora do que escreve.

**iFeel** pode ser ligado e desligado, mas alimentar o aparelho com as leituras do seu
próprio sensor é impossível — o protocolo não tem comando para gravar uma temperatura
externa. Com o iFeel ligado, o aparelho pega a temperatura do controle remoto.

**Leituras acima do que a peça consegue atingir** (serpentina acima de 80 °C, ar externo
acima de 70 °C, compressor acima de 95 °C) são descartadas: de vez em quando o aparelho
envia um pacote corrompido em que vários valores saltam ao mesmo tempo e voltam um
segundo depois. Os limites são folgados de propósito: o aquecimento leva uma serpentina
a passar dos cinquenta graus, e nada é cortado por baixo, porque uma serpentina
congelando realmente fica abaixo de zero.

**Aletas horizontais** têm só dois estados — oscilando ou não. Posições intermediárias
não são informadas, embora o controle remoto possa pará-las em qualquer ponto.

**A versão do firmware** não é mostrada para os módulos mais novos: eles não têm uma
consulta que a retorne.

**O consumo de energia** que os apps dos fabricantes mostram é estatística da nuvem; o
aparelho não o informa pela rede local.

**Os campos do compressor** são lidos de uma disposição de bytes que pode variar entre
marcas. Uma leitura que contradiz o estado do aparelho é descartada em vez de aparecer
como um número plausível, mas errado: um compressor informado como funcionando com o
aparelho desligado aparece como parado, e uma leitura de termômetro além do que a peça
consegue atingir deixa o sensor vazio.

## Como funciona

O módulo mais antigo fala o protocolo clássico da Broadlink pela porta UDP 80. Os
módulos mais novos levam as mesmas consultas ao aparelho pela porta TCP 12416, em
sessões protegidas com o código de acesso do módulo e o MAC dele, e recebem a rede Wi-Fi
por Bluetooth enquanto estão sendo configurados. Quadros, chaves e a mensagem de
configuração estão descritos em [docs/PROTOCOL.md](PROTOCOL.md).

## Informar sobre um aparelho, contribuir

Um aparelho que funciona, um que não funciona, uma ideia — os
[formulários de issue](https://github.com/maxmirazh33/aircore/issues/new/choose) pedem o
que ajuda. Como montar os testes, as traduções e o resto está em
[CONTRIBUTING.md](../CONTRIBUTING.md).

## Licença

MIT

O AirCore é um projeto independente, não feito, endossado nem suportado pela Broadlink,
pela AUX ou pelos fabricantes dos aparelhos. Os nomes deles são usados apenas para dizer
com quais dispositivos e apps ele funciona.
