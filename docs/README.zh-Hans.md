![在 Home Assistant 中本地控制使用 AC Freedom 或 AUX Home 应用的 Broadlink 空调](images/banner-zh-Hans.png)

[English](../README.md) · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Nederlands](README.nl.md) · [Italiano](README.it.md) · [Polski](README.pl.md) · [Português (Brasil)](README.pt-BR.md) · [Türkçe](README.tr.md) · [Čeština](README.cs.md) · **简体中文**

[![Checks](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml/badge.svg)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Marketplace and HACS](https://img.shields.io/badge/Marketplace%20%C2%B7%20HACS-default-41BDF5.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)
[![Release](https://img.shields.io/github/v/release/maxmirazh33/aircore?display_name=tag&sort=semver)](https://github.com/maxmirazh33/aircore/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://maxmirazh33.github.io/aircore/coverage.json)](https://github.com/maxmirazh33/aircore/actions/workflows/validate.yml)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5.svg)](https://www.home-assistant.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](../LICENSE)

# AirCore

AirCore 通过您自己的网络直接与空调通信：设备出厂自带的 Broadlink Wi-Fi 模块直接应答 Home Assistant。无需厂商云端，无需账户，无需 MQTT broker，无需网桥，无需刷机或焊接。

- **无需互联网也能工作。** 当厂商云端宕机、变慢或彻底关闭，或者断网时，设备仍然执行 Home Assistant 的指令。
- **快速。** 指令直接发往设备，不必绕道国外的服务器，状态也直接来自设备本身。
- **数据不出家门。** 您的温度、日程以及您何时在家，都不会发送给任何人。
- **出厂硬件保持原样。** 无需购买电路板，无需更换固件；厂商应用可以同时继续使用。
- **12 种语言。** Home Assistant 中的界面和本 README 都已翻译成这些语言。

支持 AUX 设备以及众多基于 AUX 硬件的品牌。

<details>
<summary>截图：空调为卧室供暖</summary>

![一台设备在为卧室供暖：某个冬日下午的真实读数，压缩机启动、满负荷运行，然后趋于平稳。](images/dashboard-zh-Hans.png)

</details>

- [我的空调能用吗？](#我的空调能用吗)
- [设置之外还能读取什么](#设置之外还能读取什么)
- [安装](#安装)
- [添加设备](#添加设备)
- [无法添加设备时](#无法添加设备时)
- [选项](#选项)
- [实体](#实体)
- [示例](#示例)
- [隐私与网络](#隐私与网络)
- [移除](#移除)
- [已知限制](#已知限制)
- [工作原理](#工作原理)
- [报告设备、参与贡献](#报告设备参与贡献)

## 我的空调能用吗？

**如果设备通过 AC Freedom 应用控制，那么很可能可以**。前面板上的品牌名关系不大：许多品牌销售的设备由 AUX 制造，采用相同的电子元件和相同的 Wi-Fi 模块。日常使用中，集成既不需要该应用，也不需要其账户。编写本集成时所用的设备仍然添加在 AC Freedom 中，两边都能正常使用。

**在 AUX Home 应用中设置的设备**（该品牌的另一个应用，有自己的云端）同样受支持；登录 AUX Home 和通过蓝牙设置已在真实设备上成功，并且有一位用户正通过蓝牙控制两台固件为 62018 的设备。如果您有这样的设备，无论能否正常工作，都请在 [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) 中告知：正是用户的报告让它得到确认。

**已确认可通过本地网络工作：** AUX, Akai, Ballu, Dunham Bush, Rcool, Rinnai, Tornado, Zanussi。

**随 AC Freedom 或 AUX Home 销售**（依据厂商说明书或用户报告）：ANDE, Argo, TECO, York。

**采用相同电子元件**——此类设备只要配有出厂 Wi-Fi 模块并使用这两个应用之一即可：Abion, AC Electric, Almacom, Arielli, Baxi, Baymak, Biryusa, Centek, Climer, Costway, DAX, Dimstal, Electrolux, Elgin, Energolux, Erisson, Family Line, Fujico, Green Energy, Hyundai, iClima, Idea, IGC, IKON, Ishimatsu, Kenwood, Klimaire, Komanchi, Lanzkraft, Leberg, LGen, Loriot, Mirage, Monroe, Neoclima, Neoline, One Air, Osaka, Pioneer（2016 年以前）, Quadro, Roda, Rovex, Royal Clima, RVX, Sakata, Samurai, Saturn, Scarlett, Sevra, Shivaki, Smart Air, SmartWay, Snow Leopard, Soling, Subtropic, Supra, Tesla, Timberk, Toyotomi, Vertex, Vortex, VOX, Xigma, Zephir。

### 设备使用哪种 Wi-Fi 模块

所有模块都由 Broadlink 制造，集成会自行区分。品牌和型号都无法说明设备使用哪种模块——同一型号曾搭配不同的模块销售。应用中显示的固件编号可以说明：

| 模块 | 应用中的固件 | 路由器中的名称 |
|---|---|---|
| 较旧，经典 Broadlink 协议（类型 `0x4E2A`；其他类型为[实验性支持](#实验性支持)） | 10xxx | — |
| 较新，AUX 固件，在 AC Freedom 中设置 | 52xxx, 62xxx | `AC_SMT-xx-xx-xx` |
| 较新，在 AUX Home 中设置 | 例如 71xxx | `AUX_SMT-xx-xx-xx` |

大约 2020 年以后生产的 ANDE、Argo、AUX、Centek、Rcool、Rinnai、Tornado 和 York 设备中都见过较新的模块。

### 实验性支持

较旧的模块会报告其 Broadlink 类型，而 AC Freedom 支持的空调不止 `0x4E2A` 这一种类型：多联机和 VRF 系统、以 0.5° 为步进的设备、没有自动模式或有更多风速档位的设备（类型 `0x62C0`、`0xAF7F`、`0xAF82`、`0x621F`、`0x6228`、`0x51C5`、`0x6245`、`0xAC56`、`0x4EA4`）。AirCore **以实验方式**接受它们：它们和其他设备一样被发现和添加，解码方式也相同，但目前还没有任何一种在真实设备上得到确认。此类设备的设备页面显示“Air conditioner (type 0x…, experimental)”。无论能否正常工作，都请在 [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) 中告知品牌和型号：一种类型正是凭用户的报告才成为受支持的类型。

**热泵、除湿机和移动空调**目前尚不能解码。但通过地址添加此类设备仍然有帮助：表单会提示其类型尚不受支持，Home Assistant 日志中会出现一条以 `AirCore: device type` 开头的警告，记录设备的应答内容。请提交[“Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) issue，附上该行和型号，我们将与您一起开发支持。

**Intelligent AC 应用的空调**（TCL、Hyundai 等）通过同类模块使用另一种语言，同样尚不能解码；通过地址添加此类设备，同样会把其状态写入日志。在应用中绑定的模块可能被锁定而不返回状态；这时日志中的那一行会说明这一点，提交 issue 依然有帮助。

### 不支持的设备

- **加热水的热泵**：AC Freedom 也能控制它们，但它们属于另一类设备，目前尚不能解码；如何提供帮助，请参阅[实验性支持](#实验性支持)。
- **Kentatsu KSGMA26HFAN1 和 Royal Clima RCI-PF40HN**：它们使用不同的协议。

您的品牌不在列表中，或列出的品牌无法使用？请[提交 issue](https://github.com/maxmirazh33/aircore/issues/new/choose)，注明品牌、型号和固件编号：列表正是根据此类报告维护的。

## 设置之外还能读取什么

除了模式、温度和风速，集成还会报告制冷循环的状态：

- **压缩机是否真正在运行**——而不是“设备是否开机”；
- **压缩机输出**（百分比）；
- **室内盘管、室外盘管和压缩机的温度**；
- **室外温度**，来自室外机的温度计；
- **除霜**——室外机化冰时制热暂停；
- **故障代码**——设备出现故障时上报的代码，一切正常时为 0。

这样就能看到压缩机真实的启动。正是启动造成设备磨损、推高耗电量，而仅凭空气温度只能猜测。

模式、设定温度、风速和两个方向的摆风还在 climate 实体之外另作为传感器提供，因为 Home Assistant 对 climate 属性只绘制温度的历史记录。

<!-- ha-marketplace:exclude-start -->
## 安装

**Home Assistant 2026.11 及更新版本**：打开“设置 → Marketplace”，找到 **AirCore** 并安装。

**较旧版本**：在 HACS 中找到 **AirCore**，安装集成，然后重启 Home Assistant。

下面的按钮会打开两者中适合您版本的那一个：

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxmirazh33&repository=aircore&category=integration)

**手动安装**：将 `custom_components/aircore` 复制到您配置目录的 `custom_components` 文件夹中，然后重启 Home Assistant。
<!-- ha-marketplace:exclude-end -->

## 添加设备

设置 → 设备与服务 → 添加集成 → **AirCore**。

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=aircore)

表单和实体名称跟随 Home Assistant 的语言，共有 12 种语言：英语、俄语、西班牙语、德语、法语、荷兰语、意大利语、波兰语、葡萄牙语（巴西）、土耳其语、捷克语和简体中文。

### 您网络中的设备

设备会在网络中被自动发现：从列表中选择您的设备并为其命名。如果设备没有响应（位于不同子网、路由器过滤广播），请手动输入其地址：针对单个地址的探测可以通过，MAC 则直接从设备本身读取。

<details>
<summary>截图：添加空调</summary>

![添加表单列出在网络中找到的空调；列表中没有的空调可按地址添加。](images/add-zh-Hans.png)

</details>

添加一台设备之后，其余设备无需再走对话框。集成每次启动时都会搜索网络，并把找到的设备放在“设备与服务”页面的**已发现**下，每台只需命名即可。刚刚接入 Wi-Fi 网络的设备也会出现在那里，被路由器分配了新地址的设备同样如此——它会通过 MAC 被识别，新地址会被保存。

### 较新模块的访问码

较新的模块用访问码为连接加密，并且只交出一次访问码：52xxx 固件在每次通电后交出，更新的固件只在模块设置时交出。集成在添加设备时获取并保存它。在 AC Freedom 中设置的设备通常可以直接添加：据用户报告，该应用通过云端访问设备，不会取走访问码。

如果模块不交出访问码，说明它已经交出过了，很可能交给了设置它的那个应用。此时表单提供两种方式：

- **登录 AUX Home 并从中获取**——集成登录一次，按 MAC 找到设备，并取得 AUX Home 云端为其保存的访问码。电子邮件和密码只用于这一次请求，不会被保存；此后通过本地网络访问设备。一个 AUX Home 账户同一时间只能在一处保持登录，因此手机上的应用会被登出，需要重新登录。
- **输入访问码**——十个字符（与 AUX Home 云端中显示的一致），或二十位十六进制数字。

使用 52xxx 固件时，将设备断电一分钟后重新添加也可以。

对上述任何方式都不应答的模块仍然可以通过蓝牙访问。绑定到 AUX Home 应用的模块在那里接受任何人的会话——会话密钥由固件守护，并非秘密——并向 AUX Home 所列出的访问码开放控制。当访问码无法通过网络打开会话，而模块又在 Home Assistant 的蓝牙可见范围内时，设备会通过蓝牙添加：此后通过一条在两次轮询之间保持的蓝牙连接进行轮询，且该设备条目在 Home Assistant 启动时需要模块在蓝牙中可见。在没有自带蓝牙的 Home Assistant 上，由设备附近充当蓝牙代理的 ESP32 来完成。据一位用户报告，在 62018 固件上，通过这条路径状态和命令都能正常工作；无论在您的设备上是否可用，请写在 [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) 中。

### 尚未连接 Wi-Fi 的设备：通过蓝牙

带蓝牙的较新模块（62xxx 固件以及 AUX Home 的模块）可以由 Home Assistant 自己设置，无需任何厂商应用：

1. 用遥控器让设备进入 Wi-Fi 配网模式，就像厂商应用在添加设备时要求的那样。
2. Home Assistant 通过其蓝牙适配器或蓝牙代理听到它，并在**已发现**下提供——或者在表单的列表中选择它，它标有“蓝牙：尚未连接 Wi-Fi”。
3. 输入名称、2.4 GHz 网络及其密码。

模块会应答其访问码并加入网络，集成会在它出现在网络中时立即添加——如果 Home Assistant 在路由器后面听不到它，则会询问其地址。模块不绑定任何厂商账户，之后仍然可以添加到 AUX Home 应用中。有些固件在应用设置模块时会给它一个新的访问码；这时 AirCore 会向模块索取，如果应用先取走了，就通过**登录 AUX Home 并从中获取**重新添加设备。

通过蓝牙的设置已在一台 62018 固件的模块上成功：它接受了网络并交出了访问码。无论在您的设备上是否可用，请写在 [issue](https://github.com/maxmirazh33/aircore/issues/new/choose) 中。

### 路由器之后

当 Home Assistant 通过路由器（另一个 VLAN 或子网）访问设备时，其模块的端口必须双向放行：较旧模块为 UDP 80，较新模块为 TCP 12416。对于较新模块，还需要填写 MAC 地址：连接的密钥依赖于它，而隔着路由器无从得知。路由器的客户端列表中可以看到它。

这类设备的地址变化后，没有任何机制能找到它。在集成页面上点开它旁边的三个点，选择**重新配置**并输入新地址：表单会检查在那里应答的是否为同一台设备。

## 无法添加设备时

| 表单提示 | 含义及处理方法 |
|---|---|
| 设备无响应 | 探测没有得到任何应答。设备与 Home Assistant 之间必须放行 UDP 端口 80（较旧模块）或 TCP 端口 12416（较新模块）；能 ping 通并不能证明端口畅通。 |
| ……尚不受支持 | 有一台 Broadlink 设备应答了，但 AirCore 还无法解码其类型。它的应答记录在日志中一条以 `AirCore: device type` 开头的警告里：请提交 [“Another device”](https://github.com/maxmirazh33/aircore/issues/new?template=other-device.yml) issue，附上该行和型号。 |
| 模块拒绝本地控制：它已在厂商应用中被锁定 | 设置该设备的应用锁定了它的模块，之后模块不再接受其他客户端。请在 AC Freedom 中重新添加设备，并在其连上网络后、应用询问房间之前立即停止设置；或在 BroadLink 应用中解除锁定（打开设备，点击右上角的 …，「Lock device」）。 |
| ……不允许集成读取设备 | 较新的模块接受了连接，之后没有任何应答。如果 MAC 是手动输入的，请检查；否则请提交 issue 并附上调试日志。 |
| 模块未接受此访问码 | 输入的访问码不是该模块的：请检查后重试。 |
| 模块未接受来自 AUX Home 云端的访问码 · 设备未接受它自己通过蓝牙提供的访问码 | 模块拒绝了它本应认识的访问码：请提交 issue 并附上调试日志。 |
| AUX Home 拒绝了电子邮件或密码 | 请检查它们：应与登录 AUX Home 应用时使用的相同。AirCore 会在所有区域服务器上查找账户，所选国家/地区只决定先询问哪一个服务器。 |
| AUX Home 拒绝了登录：… | 表单会显示服务器给出的原因。用手机号、Google 或 Facebook 创建的账户需要先在 AUX Home 应用中设置密码；多次尝试失败后，请先在应用中登录一次，然后重试。 |
| 此账户中没有该 MAC 地址的空调 | 请使用添加了该设备的账户登录（共享的设备也可以）。 |
| 设备已接收网络，但未提供访问码 | 设备当时不在配网模式。用遥控器重置其 Wi-Fi 后重试。 |

**添加到 AC Freedom 的设备没有响应**。有些固件下，设备一旦添加到应用中，模块就不再在本地网络上应答。用户报告以下方法有效：在应用中删除设备，重置其 Wi-Fi 模块，然后在应用中进行配对，只进行到设备加入 Wi-Fi 网络为止，不完成“添加设备”这一步。

要在添加设备时查看连接的每个步骤，可在不重启的情况下开启调试日志：在“开发者工具”→“动作”中切换到 YAML 模式并执行：

```yaml
action: logger.set_level
data:
  custom_components.aircore: debug
```

然后重试并查看日志。对于已添加的设备，集成选项中的**调试日志（每个步骤和原始数据帧）**可实现同样的效果，并可在那里再次关闭。

模块的访问码永远不会写入日志；MAC 会写入，如需公开日志，请将其遮盖。

## 选项

集成上的“配置”按钮：

| 选项 | 默认值 | 原因 |
|---|---|---|
| 设置轮询间隔（秒） | 30 | 模式、目标温度和风速很少变化 |
| 传感器轮询间隔（秒） | 30 | 温度和压缩机数据通过单独的请求获取 |
| 传感器、开关和功率限制 | 开 | 关闭后只保留 climate 实体 |
| 响应超时（秒） | 5 | 如果设备离接入点较远，请调高 |
| 调试日志（每个步骤和原始数据帧） | 关 | 立即把 AirCore 的每个步骤和每次轮询的原始数据帧写入日志，无需 configuration.yaml 或重启；关闭后日志恢复原样 |
| 重新提供设备拒绝的功能 | 关 | 设备拒绝某项功能后出现，见下文 |

## 实体

每台空调对应一个设备：

- **climate**——模式（制冷、制热、除湿、仅送风、自动），目标温度以 0.5° 为步进，风速（自动、低、中、高、静音、强劲），垂直导风板（摆风、自动和五个固定位置）以及水平摆风（开/关）；
- **传感器**——空气温度、室内盘管温度、压缩机输出、室外温度、室外盘管温度、压缩机温度，以及用于历史记录的模式、目标温度、风速和两个方向的摆风；
- **二元传感器**——压缩机运行、除霜；
- **诊断传感器**——故障代码；
- **开关**——显示屏、睡眠模式、节能模式、健康（负离子）、自清洁、防霉干燥、iFeel（遥控器测温）、电辅热、功率限制；
- **少数型号才有的功能开关**——童锁、舒适风、无风感制冷、新风、人体感应、空气质量灯（带新风模块的机型上显示空气洁净程度的灯）；没有该功能的设备会拒绝它，见下文；
- **按钮**——检查功能；
- **数字**——功率限制等级。

<details>
<summary>截图：设备页面</summary>

![一台设备的设备页面。](images/device-zh-Hans.png)

</details>

**室外机温度计**只有变频设备才有。没有温度计的设备不会发送这些数据，传感器保持为空。设备关机几分钟后，其室外部分会停止通信，三个读数都保持原值，直到它再次上报：每隔几个小时一次，或在设备开机时。停机一小时后压缩机仍显示三十度，就是这种残留值。天冷时，即使设备关机，室外部分也会每隔几个小时醒来一次，压缩机温度会自行升高；两个房间的读数可能相差十度，因为每个传感器保留的是各自室外机的最后读数。

**节能模式**就是遥控器上的 ECO 按钮。设备在制冷时接受它；在制热和送风模式下，设备会自行把开关关回去。

**电辅热**是部分设备在热泵之外配备的电加热器。设备只在制热模式下保持其开启：在其他任何模式下或关机时，设备都会自行把开关关回去。

**功率限制**使变频设备的压缩机不超过所选的满负荷输出比例，范围为 30 到 100 %。选择等级即开启限制；关闭限制后，设备会忘记该等级。受限的设备在严寒或酷暑中可能达不到设定温度。并非每台变频设备都支持：在试过的设备中，一台 AUX 设备会保持限制，而 Zanussi 设备会丢弃限制并把开关关回去。

**没有独立控制的功能**——显示屏上的华氏度、设备的时钟以及其余功能——保持遥控器或应用设置的样子：来自 Home Assistant 的命令会把这里没有名称的位原样发回。

设备页面还会显示 Wi-Fi 模块的固件版本（如果模块上报的话）。

### 设备缺少某项功能时

设备各不相同：有的没有健康（负离子）功能，有的没有电辅热，定频设备的室外机没有温度计。协议不会说明设备有哪些功能，因此每台设备都会得到全部实体，由 AirCore 自行缩小范围：

- **与设备状态不符的功能**无法开启，Home Assistant 会说明原因：节能模式仅在制冷时且不能与功率限制同时使用，电辅热仅在制热时，睡眠模式仅在制冷、除湿和制热时，舒适风不能在制热和自动模式下使用，无风感制冷仅在制冷时，自清洁仅在关机时，健康（负离子）、iFeel、童锁和人体感应仅在运行时，童锁开启时除童锁本身外一律不可用。空气质量灯仅在新风开启时可用。开关保持原样。自动化应先切换模式，或在同一动作中切换。
- **设备缺少的功能**会立即查明：功能开启后，AirCore 在几秒内两次回读设备，设备丢弃的功能变为不可用，并有通知说明是哪项功能、在哪台设备上。如果设备之后自行报告它已开启，例如通过遥控器设置，它会再次提供；选项中的**重新提供设备拒绝的功能**会忘记这一切。
- 设备页面上的**检查功能**可一次查明：它把适合当前模式的每项功能打开后立即关闭，并记住设备保留了哪些。电源和模式保持不变，因此其他模式的功能需在该模式下再按一次；自清洁不在检查之列，因为它会启动冻结室内盘管的循环。设备每收到一条命令都会蜂鸣。设备曾报告为开启的功能永远不会被视为缺失。
- **背后没有温度计的传感器**保持为空，或显示一个从不变化的值。从不除霜的设备上，**除霜**始终为关。

<details>
<summary>截图：“检查功能”的结果</summary>

![“检查功能”的通知：空调具备哪些功能，缺少哪些（现已隐藏），以及哪些在当前模式下未检查。](images/check-zh-Hans.png)

</details>

您的设备用不到的实体可以在设备页面上禁用。保留也没有坏处。

## 示例

这些示例大多来自一个装有三台此类设备的家中每天运行的自动化，并已精简到核心部分。实体名称只是占位符：Home Assistant 会根据您给设备起的名称生成它们，确切名称请查看实体列表。

### 房间有人时制冷

存在传感器比日程更清楚房间何时需要制冷。当有人的状态持续两分钟且房间较热时开启，所有人离开五分钟后关闭：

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

根据房间本身的温度而不是天气来判断，可以避免把本已凉爽的房间进一步降温。

### 不要在高负荷下关机

在高输出时停机比在低输出时停机对压缩机损伤更大。房间没人后，先让输出降下来：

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

### 按压缩机运行小时数而不是按日历自清洁

自清洁循环会让室内盘管结霜再融化，把灰尘冲掉。这个过程噪音大，还会让房间变冷，值得在设备真正工作过一段时间后再运行——冬天只制热的设备不需要每月清洁。统计压缩机实际运行的小时数，并在温暖的下午、设备关机且房间无人时启动循环：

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

按“设备处于制冷模式”来计数是错误的：恒温控制会让设备在压缩机停转的情况下保持制冷模式好几个小时。压缩机传感器显示的才是真实情况。

### 夜间关闭显示屏并静音风扇

设备的显示屏会照亮黑暗的卧室，每次调风速都会发出提示音。夜里关闭显示屏并把风速设为静音，早上再恢复：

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

如果您有会关闭的窗帘或“睡觉”开关，用它们作为触发器比时钟更好。

### 盘管结冰时发出警告

盘管温度一直低于零度，意味着滤网堵塞或制冷剂不足：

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

### 统计每天的压缩机启动次数

磨损压缩机的是启动次数，而不是运行时间。设备本身没有这样的计数器，但很容易搭建：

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

同一辅助传感器使用 `time` 模式时，可以显示压缩机今天运行了多少小时。

## 隐私与网络

- **日常使用完全在本地**。轮询和指令只在 Home Assistant 和设备之间通过本地网络或蓝牙传输，不向任何云端发送任何数据。
- **只询问一次 AUX Home 云端**，并且仅在较新模块不交出访问码、而您选择登录时才会。电子邮件和密码只为这一次请求发送到 AUX 的服务器，不会被保存。AirCore 不是 AUX 的产品：AUX 随时可能更改其云端，届时这种方式可能失效。本地控制不依赖于它。
- **蓝牙用于两件事**：设置设备，以及控制通过蓝牙添加的设备。设置时，Wi-Fi 网络及其密码通过蓝牙发送给模块；Home Assistant 两者都不保存。模块还会收到它本来就会使用的 AUX Home 云端地址。
- **保存的内容**：地址、MAC，以及较新模块的访问码，保存在该设备的配置条目中。诊断信息不包含地址、MAC 和访问码。

这些模块的本地协议就像一把不牢靠的锁：任何能通过网络访问到设备的人都能控制它，无论是否使用本集成。请参阅 [SECURITY.md](../SECURITY.md)。

## 移除

设置 → 设备与服务 → **AirCore** → 设备旁边的三个点 → “删除”。实体和设备会随条目一起消失。空调本身不会丢失任何东西：集成不在其上保存任何设置，也不需要解除配对。

要完全移除集成，请删除 `custom_components/aircore`（或在 HACS 或 Marketplace 中移除），然后重启 Home Assistant。

## 已知限制

**定时器**不提供。设置帧中确实带有遥控器的定时器——小时、分钟以及一个启用它的位——但把它发回去会让每条指令都重新启用定时器，因此 AirCore 写入时会把它排除在外。

**iFeel** 可以开关，但无法向设备输入您自己的传感器读数——协议中没有写入外部温度的指令。开启 iFeel 后，设备使用遥控器上的温度。

**超出部件可能范围的读数**（盘管高于 80 °C、室外空气高于 70 °C、压缩机高于 95 °C）会被丢弃：设备偶尔会发送损坏的数据包，其中多个值同时跳变，一秒后又恢复。这些上限特意定得很宽：制热时盘管会超过五十度；下限则不做截断，因为结冰的盘管确实会低于零度。

**水平导风板**只有两种状态——摆动或不摆动。中间位置不会上报，尽管遥控器可以让它停在任意位置。

**固件版本**对较新的模块不显示：它们没有能返回固件版本的请求。

**能耗**——厂商应用显示的是云端统计；设备不会通过本地网络上报。

**压缩机字段**是按照字节布局读取的，不同品牌之间可能有所不同。与设备状态相矛盾的读数会被丢弃，而不是显示为一个看似合理但错误的数字：设备关机时上报压缩机在运行，会显示为停止；温度计读数超出部件可能范围时，其传感器保持为空。

## 工作原理

较旧的模块通过 UDP 端口 80 使用经典 Broadlink 协议。较新的模块通过 TCP 端口 12416 把相同的请求传给设备，会话以模块的访问码和 MAC 为密钥，并在设置期间通过蓝牙获取 Wi-Fi 网络。帧、密钥和设置消息的说明见 [docs/PROTOCOL.md](PROTOCOL.md)。

## 报告设备、参与贡献

能用的设备、不能用的设备、一个想法——[issue 表单](https://github.com/maxmirazh33/aircore/issues/new/choose)会询问有帮助的信息。如何搭建测试、翻译及其他事项，请参阅 [CONTRIBUTING.md](../CONTRIBUTING.md)。

## 许可证

MIT

AirCore 是独立项目，并非由 Broadlink、AUX 或设备制造商制作、认可或支持。提及它们的名称只是为了说明本项目适用于哪些设备和应用。
