# Resultados Experimentais — Validação no Osciloscópio (Dia 1)

Registro consolidado das medições elétricas de exatidão, temporização, integridade de quadro e latência de resposta realizadas na bancada `motor_test` para o artigo do **CROS**.

---

## 1. Setup Experimental

| Item | Especificação / Configuração |
|---|---|
| **Controlador** | Arduino Mega 2560 (ATmega2560, 16 MHz) — firmware `Motor_test.ino` + `saida_esc.cpp/.h` (Timer4 modo 14 Fast PWM + Timer3 CTC 1 kHz) |
| **Osciloscópio** | **Minipa MVB DSO Series (100 MHz)**, 2 canais simultâneos |
| **Canais e Conexões** | **CH1 (azul):** pino 8 (saída `OC4C`, sinal do ESC) · **CH2 (amarelo):** pino 24 (`PIN_TRIGGER`, pulso de 50 µs em eventos de Reset/`LOCKED`) · GND comum |
| **Ponteiras e Aquisição** | Atenuação **10×** (ponteira física e menu `P. Prova: 10X`), acoplamento **DC**, `Limite BW: Off`, escala vertical `2,00 V/div`, nível de trigger `2,48 V` (borda de subida) |
| **Condição da Carga** | **Saída em aberto (sem ESC e sem hélice)** — validação elétrica do gerador de sinais. *Nota metodológica:* será realizada verificação complementar de integridade com o ESC conectado durante os ensaios de carga (para comprovar ausência de queda de tensão ou ruído de chaveamento no sinal recebido pelo ESC). |

### Nota metodológica sobre os pontos de operação no teste de Reset
- A latência de atualização (`ΔT`) entre o comando interno e a mudança elétrica no pino 8 depende **exclusivamente do período de repetição do protocolo** (`20,00 ms` no PWM a 50 Hz; `1,00 ms` no DShot a 1 kHz) e do instante assíncrono do acionamento, **não** do percentual de aceleração.
- No **PWM**, adotou-se **100% do curso Uni (`1900 µs`)** antes do Reset por clareza visual (a queda de `1900 µs` para `1000 µs` na escala `5,00 ms/div` distingue inequivocamente o último pulso de operação do primeiro pulso de parada).
- No **DShot150 e DShot300**, adotou-se **~50% do curso Uni**, já que a duração de todo quadro de 16 bits é fixa (~107 µs e ~53 µs, respectivamente) independentemente do valor de aceleração.
- Em todas as repetições, `Tb` foi fixado em `0,00` (borda de subida do CH2) e `Ta` posicionado na borda de subida do **primeiro pulso/quadro de parada à direita de `0,00`**. Como `pulsarTrigger()` mantém o pino 24 em `HIGH` por `50 µs` antes de chamar `saidaEscreverParado()`, qualquer quadro DShot iniciado em `t ≥ 60 µs` já carrega o quadro de parada `0x0000`.

---

## 2. Exatidão, Temporização e Integridade do Sinal (Blocos A e B)

| Protocolo | Parâmetro | Valor Nominal / Esperado | Valor Medido (Osciloscópio) | Erro / Verificação | Arquivo de Referência |
|---|---|---|---|---|---|
| **PWM (50 Hz)** | Largura de pulso — Mínimo (Uni) | `1000 µs` (`1,00 ms`) | **`1,00 ms`** | Exato (bateria com LCD) | `MAP001.BMP` |
| **PWM (50 Hz)** | Largura de pulso — Meio (Uni) | `1500 µs` (`1,50 ms`) | **`1,50 ms`** | Exato (bateria com LCD) | `MAP002.BMP` |
| **PWM (50 Hz)** | Largura de pulso — Máximo 90% (Uni) | `1900 µs` (`1,90 ms`) | **`1,90 ms`** | Exato (bateria com LCD) | `MAP003.BMP` |
| **PWM (50 Hz)** | Frequência / Período | `50,00 Hz` / `20,00 ms` | **`50,00 Hz` / `20,00 ms`** | **0,00%** | `MAP004.BMP` ⭐ |
| **PWM (50 Hz)** | Níveis lógicos (`Topo` / `Base`) | `5,0 V` / `0,0 V` | **`4,88–4,96 V` / `0,00 mV`** | Íntegro, sem ruído | `MAP001`–`MAP004` |
| **Calibração PWM** | Sequência guiada (`PWM → Calibrar`) | `LOW → 2000 → 1000 → LOW` | **`0 V → 2,00 ms → 1,00 ms → 0 V`** | **100% validada** (`Topo 4,96/4,88 V`) | `MAP005.BMP` ⭐ / `MAP006.BMP` |
| **DShot150 (1 kHz)** | Taxa de bit / Período de bit | `150,00 kHz` / `6,667 µs` *(Timer4: `149,53 kHz` / `6,688 µs`)* | **`149,52 kHz` / `6,69 µs`** | **−0,32% / +0,35%** vs. spec | `MAP008.BMP` ⭐ |
| **DShot150 (1 kHz)** | Tempos de bit (`T0H` / `T1H`) | `2,50 µs` / `5,00 µs` | **`2,50 µs` / `5,00 µs`** *(média quadro: `4,04 µs` vs. `4,06 µs`)* | Exato na grade (`M 2,00 µs`) | `MAP008.BMP` / `MAP009.BMP` |
| **DShot150 (1 kHz)** | Taxa de repetição de quadros | `1,00 kHz` (`1,00 ms`) | **`1,00 ms` (`1 kHz`)** | 6 quadros espaçados em `2 × 500 µs` | `MAP007.BMP` ⭐ |
| **DShot150 (1 kHz)** | Decodificação do quadro (pot 50%, ADC 517) | LCD: `DShot 957`, **`0x77AA`** (`0111 0111 1010 1010`, CRC `A`) | `0111 0111 1010 1010` (**`0x77AA`**) | **16/16 bits + CRC OK** | `MAP008.BMP` ⭐ |
| **DShot300 (1 kHz)** | Taxa de bit / Período de bit | `300,00 kHz` / `3,333 µs` *(Timer4: `301,89 kHz` / `3,313 µs`)* | **`301,84–301,93 kHz` / `3,31 µs`** | **+0,61% a +0,64% / −0,63%** vs. spec | `MAP012.BMP` ⭐ / `MAP010.BMP` |
| **DShot300 (1 kHz)** | Tempo de bit (`T0H`) e média do quadro | `T0H = 1,25 µs` *(média quadro `0x7766`: `2,031 µs`)* | **`T0H = 1,25 µs`** (`2,5 × 500 ns`) / **`+Largura = 2,03 µs`** | Exato | `MAP011.BMP` / `MAP012.BMP` ⭐ |
| **DShot300 (1 kHz)** | Taxa de repetição de quadros | `1,00 kHz` (`1,00 ms`) | **`1,00 ms` (`1 kHz`)** | Confirmado em `M 500 µs` | `MAP026.BMP` ⭐ |
| **DShot300 (1 kHz)** | Decodificação do quadro (pot 50%, ADC 516) | LCD: `DShot 955`, **`0x7766`** (`0111 0111 0110 0110`, CRC `6`) | `0111 0111 0110 0110` (**`0x7766`**) | **16/16 bits + CRC OK** | `MAP012.BMP` ⭐ / `MAP010.BMP` |

*Observação de integridade em DShot:* nas bordas digitais rápidas do DShot150/300 observaram-se pequenos picos transitórios de *overshoot/undershoot* (`Topo ≈ 5,60–5,84 V`, `Base ≈ −0,96 a −1,12 V`), característicos da indutância de laço da garra de terra da ponteira em transições de poucos nanossegundos, sem comprometimento dos níveis lógicos.

---

## 3. Tempo de Resposta no Reset — Latência em 2 Canais (Bloco C)

Medição do intervalo `ΔT` entre a borda de subida do trigger no **CH2 (pino 24)** ao acionar o botão físico de **Reset (pino 23)** e a borda de subida do primeiro pulso/quadro de parada no **CH1 (pino 8)**. **100% das repetições válidas foram incluídas** (sem descarte seletivo).

### 3.1 Estatísticas Resumidas

| Protocolo | Repetições ($N$) | Média ± DP | Mediana | Mínimo | Máximo | Teórico Uniforme $[0, T]$ | Redução vs. PWM |
|---|---|---|---|---|---|---|---|
| **PWM (50 Hz)** | 10 | **`11,92 ± 5,16 ms`** | `11,50 ms` | `2,80 ms` | `18,80 ms` | `10,00 ± 5,77 ms` (máx. `20,0 ms`) | 1,0× *(ref.)* |
| **DShot150 (1 kHz)** | 10 | **`0,524 ± 0,256 ms`** *(524,0 ± 256,4 µs)* | `0,520 ms` | `0,120 ms` | `0,880 ms` | `0,500 ± 0,289 ms` (máx. `1,0 ms`) | **22,7× mais rápido** |
| **DShot300 (1 kHz)** | 11 | **`0,498 ± 0,316 ms`** *(498,2 ± 316,4 µs)* | `0,500 ms` | `0,080 ms` | `0,940 ms` | `0,500 ± 0,289 ms` (máx. `1,0 ms`) | **23,9× mais rápido** |

*(Nota: considerando apenas as 10 primeiras repetições do DShot300, a média é `0,506 ± 0,332 ms`; todas as 11 repetições válidas são mantidas conforme critério de análise sem seleção.)*

### 3.2 Dados Brutos por Repetição

| # | PWM (`ms`) | Arquivo PWM | DShot150 (`µs`) | Arquivo DShot150 | DShot300 (`µs`) | Arquivo DShot300 |
|---:|---:|---|---:|---|---:|---|
| 1 | `10,80` | `MAP014.BMP` ⭐ *(s/ cursor: `MAP013`)* | `280,0` | `MAP034.BMP` | `80,0` | `MAP023.BMP` |
| 2 | `18,20` | `MAP016.BMP` ⭐ *(s/ cursor: `MAP015`)* | `460,0` | `MAP035.BMP` ⭐ | `700,0` | `MAP024.BMP` |
| 3 | `6,80` | `MAP017.BMP` | `400,0` | `MAP036.BMP` | `180,0` | `MAP025.BMP` |
| 4 | `2,80` | `MAP018.BMP` | `580,0` | `MAP037.BMP` ⭐ | `500,0` | `MAP026.BMP` ⭐ *(dup: `MAP027`)* |
| 5 | `12,20` | *(anotado sem `PrtSc`)* | `880,0` | `MAP038.BMP` | `820,0` | `MAP028.BMP` ⭐ |
| 6 | `15,40` | `MAP019.BMP` | `120,0` | `MAP039.BMP` | `240,0` | *(anotado sem `PrtSc`)* |
| 7 | `15,80` | `MAP020.BMP` | `660,0` | `MAP040.BMP` | `740,0` | `MAP029.BMP` |
| 8 | `9,40` | `MAP021.BMP` | `880,0` | `MAP041.BMP` | `940,0` | `MAP030.BMP` |
| 9 | `18,80` | `MAP022.BMP` | `680,0` | `MAP042.BMP` | `780,0` | `MAP031.BMP` |
| 10 | `9,00` | *(anotado sem `PrtSc`)* | `300,0` | `MAP043.BMP` | `80,0` | `MAP032.BMP` |
| 11 | — | — | — | — | `420,0` | `MAP033.BMP` |

---

## 4. Catálogo Completo das 43 Imagens do Pendrive (`DSO/MAP001.BMP` – `MAP043.BMP`)

### 4.1 Seleção Recomendada para Figuras do Artigo (Top 6)

| Prioridade | Arquivo | Subpasta | O que mostra e por que escolher |
|---|---|---|---|
| **Figura 1 (PWM)** | **`MAP004.BMP`** | `PWM` | 5 pulsos PWM em `M 10,0 ms` provando `50,00 Hz`, `20,00 ms`, `+Largura = 1,90 ms`, `4,88 V / 0,00 mV` de uma vez só. *(Opcional complementar: `MAP002.BMP` em `1,50 ms` com zoom `500 µs/div`.)* |
| **Figura 2 (Calibração)** | **`MAP005.BMP`** | `PWM` | Etapa máxima da calibração PWM (`+Largura = 2,00 ms` cravado, `4,96 V`) — opcional, em par com `MAP006.BMP` (`1,00 ms`). |
| **Figura 3 (DShot150)** | **`MAP008.BMP`** | `DShot150` | Quadro completo de 16 bits (`0x77AA`) congelado em `Stop` (`149,52 kHz`, `6,69 µs`, `+Largura = 4,04 µs`). *(Complemento de taxa 1 kHz: `MAP007.BMP`.)* |
| **Figura 4 (DShot300)** | **`MAP012.BMP`** | `DShot300` | Quadro completo de 16 bits (`0x7766`) congelado em `Stop` (`301,84 kHz`, `3,31 µs`, `+Largura = 2,03 µs` — ainda mais limpo que `MAP010.BMP`). *(Zoom do bit 0 `T0H = 1,25 µs`: `MAP011.BMP`.)* |
| **Figura 5 (Latência PWM)** | **`MAP014.BMP`** | `PWM` | Reset 2 canais em PWM com cursor **`ΔT = 10,80 ms`** — pulso amarelo CH2 nítido em `0,00 ms`, queda visível de `1900 µs` para `1000 µs`. *(Alternativa de quase pior caso: `MAP016.BMP`, `18,20 ms`.)* |
| **Figura 6 (Latência DShot)** | **`MAP026.BMP`** | `DShot300` | Reset 2 canais em DShot300 com cursor **`ΔT = 500,0 µs`** — separação perfeita de 1 divisão entre CH2 e CH1, contraste direto ao lado da `MAP014.BMP`! *(Equivalente DShot150: `MAP035.BMP`, `460,0 µs` ou `MAP037.BMP`, `580,0 µs`.)* |

### 4.2 Inventário Completo por Subpasta

- **`PWM` (16 arquivos):**
  - `MAP001.BMP`: PWM Uni `1,00 ms` (`500 µs/div`)
  - `MAP002.BMP`: PWM Uni `1,50 ms` (`500 µs/div`)
  - `MAP003.BMP`: PWM Uni `1,90 ms` (`500 µs/div`)
  - `MAP004.BMP` ⭐: PWM Uni `1,90 ms`, `50,00 Hz`, `20,00 ms` (`10,0 ms/div`)
  - `MAP005.BMP` ⭐: Calibração PWM `2,00 ms` (`500 µs/div`)
  - `MAP006.BMP`: Calibração PWM `1,00 ms` (`500 µs/div`)
  - `MAP013.BMP`: Reset PWM #1 sem cursor *(mesma captura de `MAP014`)*
  - `MAP014.BMP` ⭐: Reset PWM #1 com cursor `ΔT = 10,80 ms`
  - `MAP015.BMP`: Reset PWM #2 sem cursor / menu CH2 *(mesma captura de `MAP016`)*
  - `MAP016.BMP` ⭐: Reset PWM #2 com cursor `ΔT = 18,20 ms`
  - `MAP017.BMP`: Reset PWM #3 `ΔT = 6,800 ms`
  - `MAP018.BMP`: Reset PWM #4 `ΔT = 2,800 ms`
  - `MAP019.BMP`: Reset PWM #6 `ΔT = 15,40 ms`
  - `MAP020.BMP`: Reset PWM #7 `ΔT = 15,80 ms`
  - `MAP021.BMP`: Reset PWM #8 `ΔT = 9,400 ms`
  - `MAP022.BMP`: Reset PWM #9 `ΔT = 18,80 ms`

- **`DShot150` (13 arquivos):**
  - `MAP007.BMP` ⭐: DShot150 taxa de quadros `1,00 ms` / `1 kHz` (`500 µs/div`)
  - `MAP008.BMP` ⭐: DShot150 quadro completo `0x77AA` (`20,0 µs/div`, `149,52 kHz`, `6,69 µs`, `Stop`)
  - `MAP009.BMP`: DShot150 zoom bit `0` (`2,00 µs/div`, `T0H = 2,50 µs`, cursor estacionado em `11,76 µs`)
  - `MAP034.BMP`: Reset DShot150 #1 `ΔT = 280,0 µs`
  - `MAP035.BMP` ⭐: Reset DShot150 #2 `ΔT = 460,0 µs`
  - `MAP036.BMP`: Reset DShot150 #3 `ΔT = 400,0 µs`
  - `MAP037.BMP` ⭐: Reset DShot150 #4 `ΔT = 580,0 µs`
  - `MAP038.BMP`: Reset DShot150 #5 `ΔT = 880,0 µs`
  - `MAP039.BMP`: Reset DShot150 #6 `ΔT = 120,0 µs`
  - `MAP040.BMP`: Reset DShot150 #7 `ΔT = 660,0 µs`
  - `MAP041.BMP`: Reset DShot150 #8 `ΔT = 880,0 µs`
  - `MAP042.BMP`: Reset DShot150 #9 `ΔT = 680,0 µs`
  - `MAP043.BMP`: Reset DShot150 #10 `ΔT = 300,0 µs`

- **`DShot300` (14 arquivos):**
  - `MAP010.BMP`: DShot300 quadro completo `0x7766` (`10,0 µs/div`, `301,93 kHz`, `3,31 µs`, `Trig'd`)
  - `MAP011.BMP`: DShot300 zoom bit `0` (`500 ns/div`, `T0H = 1,25 µs`, limpo sem cursor)
  - `MAP012.BMP` ⭐: DShot300 quadro completo `0x7766` (`10,0 µs/div`, `301,84 kHz`, `3,31 µs`, `+Largura = 2,03 µs`, `Stop`)
  - `MAP023.BMP`: Reset DShot300 #1 `ΔT = 80,00 µs`
  - `MAP024.BMP`: Reset DShot300 #2 `ΔT = 700,0 µs` *(obs.: possui segundo pulso de bounce no CH2 em +2,4 ms — válido para estatística, preferir `MAP026` para figura)*
  - `MAP025.BMP`: Reset DShot300 #3 `ΔT = 180,0 µs`
  - `MAP026.BMP` ⭐: Reset DShot300 #4 `ΔT = 500,0 µs` *(melhor imagem para figura do artigo)*
  - `MAP027.BMP`: Duplicata de `MAP026.BMP` (`ΔT = 500,0 µs`)
  - `MAP028.BMP` ⭐: Reset DShot300 #5 `ΔT = 820,0 µs`
  - `MAP029.BMP`: Reset DShot300 #7 `ΔT = 740,0 µs`
  - `MAP030.BMP`: Reset DShot300 #8 `ΔT = 940,0 µs`
  - `MAP031.BMP`: Reset DShot300 #9 `ΔT = 780,0 µs`
  - `MAP032.BMP`: Reset DShot300 #10 `ΔT = 80,00 µs`
  - `MAP033.BMP`: Reset DShot300 #11 `ΔT = 420,0 µs`

---

## 7. Validação Elétrica COM ESC Real Conectado e Alimentado (Dia 18 — Etapa 4A)

Para responder diretamente à crítica sobre o **sinal efetivamente recebido pelo ESC sob operação**, foram realizadas capturas no pino de entrada de sinal dos **dois ESCs reais** alimentados pela bateria **Turnigy Multistar 5200 mAh 4S 10C LiPo**, acionando o motor **DJI 2312 960 KV (sem hélice)** (CH1 10×, acoplamento DC, Trigger em CH1 `↗ 2,48 V`; arquivos em `DSO/DIA 18/MAP001..008.BMP`, cópias no Drive em `Imagens_Osciloscopio/Com_ESC_Conectado_Dia18/`).

| Arquivo (`DIA 18`) | ESC Conectado / Protocolo | Comando | Base de Tempo | Medições no Osciloscópio | Integridade / Destaque |
|---|---|---|---|---|---|
| **`MAP001.BMP`** | Blue Robotics BESC500 (`PWM Bi`) | `0%` (neutro) | `500 µs/div` | `+Largura = 1,50 ms` · `Topo = 4,88 V` · `Base = -160 mV` | Pulso neutro exato (`1500 µs`), onda limpa, sem distorção. |
| **`MAP002.BMP`** | Blue Robotics BESC500 (`PWM Bi`) | `+50%` (CW girando) | `500 µs/div` | `+Largura = 1,75 ms` · `Topo = 4,88 V` · `Base = -160 mV` | **Recomendada p/ artigo:** onda quadrada íntegra com motor girando. |
| **`MAP003.BMP`** | Blue Robotics BESC500 (`PWM Bi`) | `-50%` (CCW girando) | `500 µs/div` | `+Largura = 1,25 ms` · `Topo = 4,88 V` · `Base = -160 mV` | Simetria perfeita em torno de `1,50 ms` com motor girando reverso. |
| **`MAP004.BMP`** | B-Cube Mark4 / Bluejay (`DShot300 Uni`) | `~50%` (girando) | `5,00 µs/div` | `Freq = 301,88 kHz` · `Período = 3,31 µs` · `Topo = 5,76 V` · `Base = -1,44 V` | **Recomendada p/ artigo:** 16/16 bits decodificados = **`0x77AA`** (DShot `957`, CRC `0xA` OK!). |
| `MAP005.BMP` | B-Cube Mark4 / Bluejay (`DShot300 Uni`) | `~50%` (girando) | `5,00 µs/div` | Mesmo quadro da `MAP004` (medidas `--`) | Redundante com `MAP004`. |
| **`MAP006.BMP`** | B-Cube Mark4 / Bluejay (`DShot300 Uni`) | `~50%` (girando) | `10,0 µs/div` | `Freq = 301,93 kHz` · `Período = 3,31 µs` · `Topo = 5,76 V` · `Base = -1,68 V` | Quadro completo em `10 µs/div` (`MAP007.BMP` é duplicata). |
| **`MAP008.BMP`** | B-Cube Mark4 / Bluejay (`DShot300 Uni`) | `0%` (parada) | `10,0 µs/div` | `+Largura = 1,25 µs` · `Freq = 301,84 kHz` · `Período = 3,31 µs` · `Topo = 5,68 V` | **Recomendada p/ artigo:** quadro `0x0000` (16 bits `0`) confirma **`T0H = 1,25 µs`** exato com ESC conectado! |

### Achado de integridade de sinal com ESC conectado
- **Frequência e temporização preservadas:** tanto em PWM (`1,25 / 1,50 / 1,75 ms`) quanto em DShot300 (`301,84–301,93 kHz`, bit `3,31 µs`, `T0H = 1,25 µs`, quadro `0x77AA` com CRC `0xA` íntegro), a conexão do ESC alimentado e o chaveamento do motor não introduziram atraso, queda de nível lógico nem erros de quadro.
- **Ringing transitório em 300 kHz:** nas capturas de DShot300 com o ESC 4-in-1 conectado via jumper longo + garra jacaré da ponta de prova, observaram-se picos estreitos de *overshoot/undershoot* nas bordas (`5,68–5,76 V` / `-1,44` a `-1,68 V`), sem comprometer os patamares lógicos (~`4,8 V` / `0 V`) nem a decodificação pelo firmware Bluejay. Como melhoria de engenharia para revisões futuras da placa, recomenda-se adicionar um resistor série de amortecimento (`100–220 Ω`) próximo ao pino 8 e minimizar o laço de retorno de GND.
