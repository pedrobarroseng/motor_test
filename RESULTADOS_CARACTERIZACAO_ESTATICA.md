# Resultados Experimentais — Caracterização Estática com Carga Real (Experimento 4B)

Registro consolidado do **Experimento 4B** (caracterização estática de rotação e corrente DC sob carga aerodinâmica real) executado via controle suave por terminal (`Motor_test/ensaios.py`, Opção 1 `SET PCT`, rampa `1% / 150 ms`) para o artigo do **CROS**.

---

## 1. Configuração Experimental e Instrumentação

- **Motor:** DJI 2312 960 KV (CW, 12N14P, estator 23×12 mm, especificação contínua de referência ~12–15 A / ~225 W).
- **Carga mecânica:** Hélice original **DJI 9450** (`9,4 × 5,0"` ≈ 239 mm, porca autotravante preta CW), montada em suporte rígido impresso em 3D parafusado em prancha de madeira, operada exclusivamente em sentido **horário (CW)**.
- **Alimentação:** Bateria **Turnigy Multistar High Capacity 5200 mAh 4S 10C LiPo** (4S1P, `14,8 V` nominal / `16,8 V` carga completa, 52 A contínuos, XT60).
- **Instrumentação externa:**
  - **Rotação (RPM):** Tacômetro óptico **testo 470** (`0563 0470`), precisão `±0,2% + 1 dígito`, modo óptico sem contato com marcador refletivo no rotor.
  - **Corrente DC (A):** Alicate amperímetro **Minipa ET-3177** (escala `60 A DC`, resolução `0,01 A`, sensor Hall sobre condutor positivo único, zerado via `Z/F` em `0%` antes dos ensaios; precisão especificada válida de `10%` a `100%` da faixa → `≥ 6,0 A`).
- **ESCs comparados:**
  1. **B-Cube Mark4 (MAK4) 4-in-1 ESC** (`EFM8BB21F16G`, firmware **Bluejay**, capacitor Rubycon `35 V 560 µF`) em **`DShot300 Uni`**.
  2. **Blue Robotics Basic ESC 500 — Standard (`BESC500`)** (50 A contínuos, calibrado de fábrica em `1100–1500–1900 µs`, deadband nominal `±25 µs`) em **`PWM Bi`** (apenas quadrante positivo CW: `0% = 1500 µs`, `+80% = 1900 µs`).
- **Dados brutos locais:** `data/raw/ensaio_estatico_rpm_corrente.csv` e `data/raw/anotacoes_rpm_corrente.txt`.

---

## 2. Teste 1 — B-Cube Mark4 / Bluejay (`DShot300 Uni`, Hélice DJI 9450 CW, 4S)

### 2.1 Zona morta de partida (Deadband)
- **`1%` (`DShot 65`):** acionamento intermitente (impulsos periódicos seguidos de parada, tanto subindo de `0% → 1%` quanto descendo de `2% → 1%`).
- **`2%` (`DShot 83`):** início de rotação contínua estável em **3/3 repetições (100%)**.

### 2.2 Curva Estática (`0%` a `60%`, $N = 3$; limite de desync observado em `70%`, $N = 1$)

| Comando (%) | Sinal DShot | $N$ | Rotação (RPM, média ± DP) | Corrente DC (A, média ± DP) | Potência Est. @ 14,8 V (W) | Observação |
|---:|---:|---:|---:|---:|---:|---|
| `0%` | `0` | 3 | `0,0 ± 0,0` | `0,00 ± 0,00` | `0,0` | Parado (`ZERO` do ET-3177) |
| `10%` | `227` | 3 | `1302,7 ± 4,7` | `0,09 ± 0,02` | `1,3` | Abaixo de 6 A (indicativo) |
| `20%` | `407` | 3 | `2434,0 ± 13,1` | `0,33 ± 0,03` | `4,8` | Abaixo de 6 A (indicativo) |
| `30%` | `587` | 3 | `3519,7 ± 11,6` | `0,80 ± 0,06` | `11,9` | Abaixo de 6 A (indicativo) |
| `40%` | `767` | 3 | `4497,7 ± 26,7` | `1,63 ± 0,00` | `24,1` | Repetibilidade exata (`1,63 A` nas 3 reps) |
| `50%` | `947` | 3 | `5411,7 ± 26,7` | `2,86 ± 0,03` | `42,3` | Linearidade RPM vs. % ($R^2 = 0,9969$) |
| `60%` | `1127` | 3 | `6254,0 ± 37,8` | `4,55 ± 0,06` | `67,4` | Máximo estável sob carga 9450 em 4S |
| **`70%`** | `1307` | **1** | **`6405`** | **`8,34`** | **`123,4`** | **Perda de sincronismo (*desync*) + ruído anômalo; ensaio interrompido por segurança** |

- **Repetibilidade entre repetições (`10%–60%`):** desvio padrão de rotação entre `0,33%` e `0,60%` da média (`4,7` a `37,8 RPM`) e de corrente entre `0,00 A` e `0,06 A`.
- **Detecção de *desync* em `70%`:** na Rep 1, ao passar de `60%` (`6297 RPM`, `4,62 A`) para `70%`, a rotação praticamente estagnou (`6405 RPM`, apenas `+108 RPM`) enquanto a corrente saltou `+3,72 A` (`8,34 A`, quase o dobro) acompanhada de ruído anômalo — assinatura clássica de perda de sincronismo de comutação do firmware Bluejay (calibrado para motores FPV de alto KV) acionando motor de baixo KV (960 KV) sob alta inércia/torque em 4S. Por segurança, as Reps 2 e 3 foram limitadas a `60%`.

---

## 3. Teste 2 — Blue Robotics Basic ESC 500 (`PWM Bi` CW, Hélice DJI 9450 CW, 4S)

Em `PWM Bi`, a bancada mapeia `0%..+100%` para `1500..2000 µs`, enquanto o BESC500 opera de `1500 µs` (neutro) até `1900 µs` (`+80%` na bancada = `100%` forward no ESC).

### 3.1 Zona morta e histerese bidirecional (medida a vazio em motor DJI 2212 920 KV sem hélice, $N = 3$)

| Direção | $N$ | Limiar de Partida (repouso) | Comportamento ao Reduzir (Histerese) | Limiar de Parada Completa |
|---|---:|---|---|---|
| **Positivo (`+` / CW)** | 3 | **`+5%` (`1525 µs`)** — 3/3 | `+4%` (`1520 µs`) mantém giro; `+3%` (`1515 µs`) oscila/falha | **`+2%` (`1510 µs`)** — 3/3 |
| **Negativo (`−` / CCW)** | 3 | **`-3%` (`1485 µs`)** — 3/3 | `-2%` (`1490 µs`) mantém giro lento | **`-1%` (`1495 µs`)** — 3/3 |

- **Aderência ao datasheet e achados:** a partida positiva em `+5%` (`1525 µs`) coincide exatamente com a borda superior do deadband especificado pelo fabricante (`1500 + 25 µs`). A largura total medida de zona morta foi de `40 µs` (`1485–1525 µs`, leve deslocamento de `+5 µs` no neutro efetivo `~1505 ± 20 µs`), com histerese reprodutível de `10–15 µs` entre partida e parada (típica de controle *sensorless* assistido por *back-EMF*).

### 3.2 Curva Estática sob Carga (DJI 2312 960 KV + Hélice DJI 9450 CW, $N = 1$)

| Comando Bancada (%) | Pulso PWM (µs) | % Efetiva BESC500 | $N$ | Rotação (RPM) | Corrente DC (A) | Potência Est. @ 14,8 V (W) | Observação |
|---:|---:|---:|---:|---:|---:|---:|---|
| `0%` | `1500` | `0,0%` | 1 | `0` | `0,00` | `0,0` | Neutro (`ZERO` do ET-3177) |
| `10%` | `1550` | `12,5%` | 1 | `2268` | `0,40` | `5,9` | — |
| `20%` | `1600` | `25,0%` | 1 | `3461` | `1,25` | `18,5` | — |
| `30%` | `1650` | `37,5%` | 1 | `4704` | `2,57` | `38,0` | — |
| `40%` | `1700` | `50,0%` | 1 | `5944` | `4,85` | `71,8` | — |
| `50%` | `1750` | `62,5%` | 1 | `6965` | **`7,86`** | `116,3` | Dentro da faixa garantida ET-3177 (`≥ 6 A`) |
| `60%` | `1800` | `75,0%` | 1 | `7830` | **`11,56`** | `171,1` | Dentro da faixa garantida ET-3177 (`≥ 6 A`) |
| `70%` | `1850` | `87,5%` | 1 | `8500` | **`15,50`** | `229,4` | Atinge limite contínuo de referência do motor (~15 A / 225 W) |
| **`80%`** | **`1900`** | **`100,0%`** | **1** | **`9046`** | **`19,63`** | **`290,5`** | **Saturação nominal do BESC500; acima da corrente contínua do motor** |
| `90%` | `1950` | `100,0%` (sat.) | — | — | `~19,6` (sat.) | `~290` | **Saturação confirmada; sobreaquecimento de enrolamento do DJI 2312 (ensaio encerrado, $N=1$)** |

- **Linearidade RPM vs. % (`10%–80%`):** $R^2 = 0,9819$.
- **Ausência total de *desync*:** o BESC500 (projetado para propulsores de baixo KV e alto torque) acelerou suavemente até `9046 RPM` e `19,63 A` sem perda de sincronismo, **isolando e confirmando** que o evento em `70%` (`6405 RPM`) no Teste 1 foi uma limitação específica de comutação do firmware Bluejay sob essa carga.
- **Limite térmico do motor ($N=1$ transparente):** ao comandar `90%` (`1950 µs`), o BESC500 permaneceu saturado em `1900 µs` (`~19,6 A`, ~`290 W`, acima da referência contínua de `~12–15 A / ~225 W` do DJI 2312 com hélice 9450, originalmente recomendado para 3S), provocando sobreaquecimento do verniz de uma bobina do estator e encerrando os testes no motor após a Rep 1. O evento é reportado integralmente e reforça a necessidade de proteção térmica/corrente em trabalhos futuros.

---

## 4. Curva Aerodinâmica Unificada e Gráficos Gerados

Ao plotar **Corrente DC vs. RPM** para os pontos estáveis de **ambos os ESCs** (`B-Cube 10–60%` + `Blue Robotics 10–80%`), todos os pontos colapsam sobre a mesma relação cúbica esperada para carga aerodinâmica de hélice:

$$I(\text{RPM}) \approx 0,02486 \cdot \left(\frac{\text{RPM}}{1000}\right)^3 \quad (R^2 = 0,9886)$$

Enquanto o único ponto anômalo fora da curva é exatamente **`B-Cube 70%` (`6405 RPM`, `8,34 A`)**, evidenciando visualmente o salto dissipativo de `+3,79 A` típico de perda de sincronismo!

- **Gráfico 1 (comparativo RPM vs. % e Corrente vs. %):** `data/raw/caracterizacao_estatica_comparativa.png`
- **Gráfico 2 (curva aerodinâmica Corrente vs. RPM + anomalia de *desync*):** `data/raw/caracterizacao_corrente_vs_rpm.png`
