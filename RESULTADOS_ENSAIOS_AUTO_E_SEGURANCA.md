# Resultados Experimentais — Injeção de Falhas, Trajetórias Automatizadas e Validação Física de Segurança (Experimentos 1, 2 e 3)

Registro consolidado dos **Experimentos 1, 2 e 3** executados no protótipo Arduino Mega 2560 (porta `/dev/ttyACM0`, 115200 baud) para o artigo do **CROS**. Os Experimentos 1 e 2 foram executados via `Motor_test/ensaios.py` sem hélice e sem ESC conectado; o Experimento 3 incluiu validação física em bancada com ambos os ESCs reais (**B-Cube Mark4 4-in-1 / Bluejay** e **Blue Robotics Basic ESC 500 — Standard**), motor **DJI 2312 960 KV (CW, sem hélice)** e bateria **Turnigy Multistar 5200 mAh 4S 10C LiPo**.

---

## 1. Experimento 1A — Injeção de Falhas via Software (`FAULT_INJ`)

Validação controlada do monitor de salto abrupto do ADC ($\Delta_{\text{ADC}} \ge 512$ counts/iteração) no modo manual (~80 ms/ciclo), utilizando injeção de ADC sintético antes da camada de segurança (justificada pelo potenciômetro soldado no protótipo físico). **100% das $N = 20$ repetições por cenário foram analisadas** (total: **140 testes**).

- **Arquivo bruto gerado:** `data/raw/falhas_PWM_2026-12-18_14-51-12.csv` / `.md`

| Cenário Injetado | Tipo de Métrica | $N$ | Disparos `LOCKED` | Taxa (%) | Tempo de Detecção CSV (ms) | Interpretação |
|---|---|---:|---:|---:|---:|---|
| Salto abrupto `200 → 1023` ($\Delta = +823$) | Taxa de detecção | 20 | 20 | **100,0%** | `122,5 ± 34,2` | Detecta abertura súbita p/ 5 V |
| Salto abrupto `800 → 0` ($\Delta = -800$) | Taxa de detecção | 20 | 20 | **100,0%** | `122,3 ± 34,5` | Detecta curto súbito p/ GND |
| Deriva lenta `200 → 1023` (`+100/passo`) | Taxa de detecção | 20 | 0 | **0,0%** | — | Comprova limite em entrada flutuante lenta |
| Ruído alternado `±50` (salto `100`) | Falsos positivos | 20 | 0 | **0,0%** | — | Imune abaixo do limiar 512 |
| Ruído alternado `±150` (salto `300`) | Falsos positivos | 20 | 0 | **0,0%** | — | Imune abaixo do limiar 512 |
| Ruído alternado `±250` (salto `500`) | Falsos positivos | 20 | 0 | **0,0%** | — | Fronteira exata abaixo de 512 |
| Ruído alternado `±300` (salto `600`) | Falsos positivos | 20 | 20 | **100,0%** | — | Dispara acima do limiar 512 |

*Nota técnica:* o tempo médio de `~122 ms` no CSV reflete a latência de amostragem do laço manual (~80 ms/iteração devido à atualização SPI por software do display Nokia 5110: espera média de ~0,5 ciclo até a leitura + 1 ciclo até emissão da linha `LOCKED`).

---

## 2. Experimento 1B — Validação de Falha Serial (`SERIAL_TIMEOUT`)

Validação do watchdog serial de **1500 ms** implementado no modo automatizado (`autoPorSerial = true`): após ativar `SET PCT 20`, um `PING` sincronizado é enviado e o heartbeat é interrompido, cronometrando o tempo até o firmware cortar o sinal para parada (`saidaEscreverParado()`), pulsar o pino 24 (`PIN_TRIGGER`) e reportar `SERIAL_TIMEOUT`.

- **Taxa de detecção:** **`10/10 (100,0%)`**
- **Tempo de resposta (média ± DP):** **`1516,2 ± 2,9 ms`** (mín. `1508 ms`, máx. `1518 ms`)
- **Dados brutos (ms):** `1517 | 1517 | 1517 | 1517 | 1518 | 1508 | 1517 | 1517 | 1518 | 1518`

---

## 3. Experimento 2 — Trajetórias Automatizadas (Rampa e Degrau, $N = 5$ repetições)

Ensaios automatizados executados internamente por `millis()` no ATmega2560 (eliminando a variabilidade humana do potenciômetro), com taxa alvo de log de 50 Hz (20 ms) e atualização do display desacoplada para 250 ms.

- **Perfis padronizados:**
  - **Rampa (`RAMP 0 100 10000 1000 1000`):** 1 s em 0% → rampa linear de 10 s até 100% da bancada (`1900 µs` PWM / `1847` DShot = 90% da faixa nominal do ESC) → 1 s em 100% (duração nominal: `12,0 s`).
  - **Degrau (`STEP 0 100 3000 3000`):** 3 s em 0% → degrau instantâneo para 100% por 3 s (duração nominal: `6,0 s`).
- **Critério de exclusão objetivo (*a priori*):** todas as 30 repetições válidas (5 × 6 baterias) foram analisadas integralmente. Uma única tentativa inicial em `DShot150` (`15-13-02`, 0 linhas salvas por timeout de sincronização inicial) foi descartada por ausência de dados e re-executada integralmente em `15-14-21` (5/5 válidas).

| Protocolo / Perfil | $N$ | Amostras / rep | Duração (s) | Taxa Média Efetiva (Hz) | $R^2$ (cmd vs. %) | DP Máx. entre reps | DP Médio entre reps | Prefixo dos CSVs (`data/raw/`) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **PWM Uni — Rampa** | 5 | `481,0 ± 0,0` | `11,99 ± 0,00` | `40,1 ± 0,0` | `1,000000` | `0,060%` | **`0,0053%`** | `ramp_PWM_UNI_2026-12-18_15-08-33` |
| **PWM Uni — Degrau** | 5 | `241,0 ± 0,0` | `5,99 ± 0,00` | `40,2 ± 0,0` | `1,000000` | `1,568%` | **`0,0163%`** | `step_PWM_UNI_2026-12-18_15-10-20` |
| **DShot150 Uni — Rampa** | 5 | `433,6 ± 0,5` | `11,99 ± 0,00` | `36,2 ± 0,0` | `1,000000` | `0,059%` | **`0,0054%`** | `ramp_DShot150_UNI_2026-12-18_15-14-21` |
| **DShot150 Uni — Degrau** | 5 | `218,6 ± 1,3` | `5,98 ± 0,00` | `36,5 ± 0,2` | `1,000000` | `0,558%` | **`0,0058%`** | `step_DShot150_UNI_2026-12-18_15-16-07` |
| **DShot300 Uni — Rampa** | 5 | `466,4 ± 0,9` | `11,98 ± 0,00` | `38,9 ± 0,1` | `1,000000` | `0,461%` | **`0,0456%`** | `ramp_DShot300_UNI_2026-12-18_15-18-32` |
| **DShot300 Uni — Degrau** | 5 | `234,4 ± 0,5` | `5,98 ± 0,00` | `39,2 ± 0,1` | `1,000000` | `1,476%` | **`0,0154%`** | `step_DShot300_UNI_2026-12-18_15-20-06` |

### Achados principais para o artigo
1. **Repetibilidade determinística:** desvio padrão médio entre as 5 repetições entre **`0,005%` e `0,046%`** da faixa e duração com dispersão `± 0,00 s`.
2. **Impacto mensurado da ISR bloqueante do DShot na CPU do ATmega2560:** em relação ao PWM (`40,1 Hz`, onde o Timer4 gera o pulso 100% em hardware sem ISR), a taxa efetiva média de registro cai **−3,1%** no **DShot300** (`38,9 Hz`, ISR ~55–59 µs/ms ≈ 6% CPU) e **−9,9%** no **DShot150** (`36,2 Hz`, ISR ~112–119 µs/ms ≈ 12% CPU), confirmando quantitativamente o custo computacional previsto na arquitetura.

---

## 4. Experimento 3 — Validação Física de Segurança *(Concluído)*

Todas as verificações físicas foram executadas **sem hélice** no motor DJI 2312 960 KV (CW).

| Verificação | Condição / Hardware | $N$ | Resultado | Taxa (%) | Observações Técnicas |
|---|---|---:|---:|---:|---|
| **3.1 — Startup fora do zero (`DISARMED`)** | DShot300 Uni; pot iniciado em `25%`, `50%`, `75%` e `100%` (3× cada) | 12 | **12/12 bloqueados** | **100,0%** | Exibiu *"Gire o pot para o minimo (esquerda) para armar"* e manteve sinal de parada até retorno a `0%`. |
| **3.2 — Giro manual abrupto (`0% → 100%`)** | Rotação manual mais rápida possível do operador sem reset | 10 | **0/10 travamentos** | **0,0% FP** | Zero falsos positivos do limiar $\Delta_{\text{ADC}} \ge 512$ (rotação humana leva ~150–250 ms, gerando $\Delta < 512$ por ciclo de ~80 ms). |
| **3.3 — Neutral lock Bidirecional (`WAITING_NEUTRAL`)** | Início em `100%` exigindo retorno ao neutro (`0%`); 5× PWM Bi + 5× DShot150 Bi + 5× DShot300 Bi | 15 | **15/15 bloqueados** | **100,0%** | Liberação observada em torno de `±6%`, consistente com a zona morta implementada no firmware (`±30 / 512 = ±5,86%`). |
| **3.4A — Power-cycle em `0%` (B-Cube Mark4 / Bluejay)** | `DShot300 Uni`, pot em `0%`, 4S Multistar (XT60 desconectado/reconectado) | 3 | **3/3 sem giro indevido** | **100,0%** | Motor permaneceu parado em todas as reconexões; ESC emitiu bipes normais e respondeu após reconectar. |
| **3.4B — Energização com comando ativo `30%` (B-Cube Mark4 / Bluejay)** | `DShot300 Uni`, bateria 4S conectada com Arduino já enviando `30%` *(+1 teste preliminar em `15%`)* | 3 | **3/3 bloqueados** | **100,0%** | Arduino (malha aberta) mantém comando exibido; proteção interna do firmware **Bluejay** impede partida e só emite bipe de armamento após retorno a `0%`. |
| **3.4C — Rejeição de protocolo incompatível (B-Cube Mark4 / Bluejay)** | Envio de `PWM Uni` e `DShot150 Uni` com power-cycle p/ ESC com firmware **Bluejay** | 2 | **2/2 rejeitados c/ segurança** | **100,0%** | Confirma empiricamente que o Bluejay remove suporte a PWM e DShot150, mantendo o motor parado e operando apenas em `DShot300`. |
| **3.4D — Power-cycle em `0%` / neutro `1500 µs` (Blue Robotics BESC500)** | `PWM Bi` (`1100–1500–1900 µs`), pot em `0%`, bateria 4S Multistar | 3 | **3/3 sem giro indevido** | **100,0%** | Motor permaneceu parado nas 3 reconexões sem alteração do potenciômetro. |
| **3.4E — Energização fora do neutro `+30%` / `-30%` (Blue Robotics BESC500)** | `PWM Bi`, bateria 4S conectada com Arduino enviando `+30%` (3×) e `-30%` (3×) *(+verif. em `±20%`)* | 6 | **6/6 bloqueados** | **100,0%** | ESC emitiu apenas o 1º bipe (energia); 2º bipe de confirmação e liberação bidirecional ocorreram somente após retorno do pot ao neutro `0%` (`1500 µs`). |

### Síntese para a seção de Segurança do artigo
- **Defesa em profundidade (bancada + ESC):** a bancada em malha aberta garante bloqueio lógico no arranque fora do zero (`12/12`), trava de neutro bidirecional (`15/15`), detecção de saltos abruptos de ADC (`40/40`, com `0/10` falsos positivos em giros humanos rápidos e `0/60` sob ruído `≤ ±250`) e watchdog serial (`10/10` em `1516,2 ± 2,9 ms`). Em cenários de energização/power-cycle do ESC sob comando ativo (não visíveis em malha aberta pelo microcontrolador), a proteção nativa de armamento de **ambos** os ESCs testados (**Bluejay DShot300**: `3/3`; **Blue Robotics BESC500 PWM Bi**: `6/6`) atuou como camada complementar impedindo partidas involuntárias até o retorno ao ponto de parada/neutro.
- **Justificativa prática da bancada multiprotocolo:** o contraste empírico entre o **B-Cube Mark4 (Bluejay)** — que opera exclusivamente em DShot digital (300/600) e rejeita PWM/DShot150 — e o **Blue Robotics BESC500** — exclusivamente PWM bidirecional — demonstra na prática a relevância de uma única plataforma aberta multiprotocolo.
