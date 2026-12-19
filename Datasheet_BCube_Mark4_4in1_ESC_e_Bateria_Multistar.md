# Especificações Técnicas — B-Cube Mark4 (MAK4) 4-in-1 ESC e Bateria Turnigy Multistar 5200 mAh 4S

Documento técnico compilado a partir das especificações oficiais dos fabricantes (`bcuberc.com` e `hobbyking.com`) para substituição do Skystars KO60A II na pasta `Artigo_Cros`.

---

## 1. Controlador 4-in-1: B-Cube Mark4 (MAK4) BLHeli_S 4-in-1 ESC

**Fonte:** Especificação oficial do fabricante B-Cube RC (`bcuberc.com`).

| Parâmetro | Especificação | Observação |
|---|---|---|
| **Fabricante / Modelo** | B-Cube (BCube) Mark4 / MAK4 4-in-1 ESC | Série 45A/60A (sem serigrafia de corrente na PCB; ambas superam com folga o DJI 2312 de ~12–15 A) |
| **Tensão de Entrada** | 2S–6S LiPo (3S–6S recomendado) | Compatível com bateria 4S (14,8 V nominal / 16,8 V máx.) |
| **Corrente Contínua** | **45 A** *(var. 45A)* ou **60 A** *(var. 60A)* | Sem marcação nominal na PCB (hardware série Mark4) |
| **Corrente de Pico (Burst)** | **50 A (10 s)** *(var. 45A)* ou **70 A (5 s) / 65 A (10 s)** *(var. 60A)* | — |
| **Microcontrolador (MCU)** | EFM8BB21F16G (8 bits) | — |
| **Firmware** | **Bluejay** (original de fábrica: BLHeli_S `J_H_30_REV16_7`) | Firmware instalado na unidade de bancada é **Bluejay** (fork open-source do BLHeli_S) |
| **Protocolos Suportados** | **DShot300 / DShot600** (com Bluejay) | *Nota:* Bluejay remove suporte a PWM analógico, Oneshot, Multishot e DShot150 (confirmado em bancada: armou/girou apenas em DShot300) |
| **BEC Integrado** | Não possui (sem regulador 5 V) | Alimentação lógica externa na bancada |
| **Sensor de Corrente** | Integrado (saída analógica p/ FC) | Capacitores de filtragem pré-instalados na placa |
| **Dimensões** | 41,0 × 39,5 × 5,0 mm | Furação de montagem: 30,5 × 30,5 mm |
| **Peso** | ~13 g | — |

---

## 2. Bateria: Turnigy Multistar High Capacity 5200 mAh 4S 10C LiPo

**Fonte:** Especificação oficial HobbyKing (`hobbyking.com`).

| Parâmetro | Especificação |
|---|---|
| **Fabricante / Modelo** | Turnigy Multistar High Capacity 5200 mAh 4S 10C |
| **Configuração / Tensão Nominal** | 4S1P / **14,8 V** (carga completa: 16,8 V) |
| **Capacidade** | 5200 mAh |
| **Taxa de Descarga Contínua** | 10C (**52 A**) |
| **Taxa de Descarga de Pico (10 s)** | 20C (**104 A**) |
| **Taxa Máxima de Carga** | 2C |
| **Dimensões** | 142 × 49 × 29 mm |
| **Peso** | ~433 g |
| **Conectores** | Descarga: XT60 · Balanceamento: JST-XH |

> **Nota operacional (4S + DJI 2312 960 KV):** em 4S (14,8 V nom.), a rotação teórica a vazio é ~14.208 RPM (até ~16.100 RPM com bateria cheia em 16,8 V). O sistema DJI E310 suporta 2S–4S, recomendando atenção à temperatura e corrente sob carga com hélice 9450 em 4S.
