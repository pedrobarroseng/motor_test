"""
ensaios.py - Painel de ensaios automatizados via terminal para a bancada motor_test.

Funcionalidades:
  1) Controle interativo por % (SET PCT) — sobe/desce suave (1% / 150 ms),
     ideal para levantar curva de RPM (testo 470) e Corrente (Minipa ET-3177)
     e encontrar o deadband de partida de 1% em 1%.
  2) Bateria de Rampas automaticas (N repeticoes, CSV individual por repeticao).
  3) Bateria de Degraus automaticos (N repeticoes, CSV individual por repeticao).
  4) Bateria completa de Injeccao de Falhas via software (FAULT_INJ: saltos >= 512,
     deriva lenta/flutuante e ruido controlado) com tabela de taxa de deteccao
     e falsos positivos salva em CSV e Markdown.
  5) Validacao de Falha Serial (watchdog SERIAL_TIMEOUT de 1,5 s).

Sempre rode ensaios de Degrau, Rampa, Injeccao de Falhas e Falha Serial SEM HELICE.
"""
import csv
import glob
import os
import random
import statistics
import sys
import threading
import time
from datetime import datetime

import serial
from serial.tools import list_ports

BAUD = 115200
CSV_HEADER = [
    "timestamp_ms", "pwm_us", "adc_raw", "throttle_pct",
    "esc_type", "system_state", "protocol", "dshot_value", "dshot_frame"
]
PASTA_RAW = "data/raw"


def escolher_porta():
    candidatas = sorted(
        p.device for p in list_ports.comports()
        if any(k in p.device.lower() for k in ("ttyacm", "ttyusb", "com"))
    )
    if not candidatas:
        candidatas = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))

    if len(candidatas) == 1:
        padrao = candidatas[0]
        resp = input(f"Porta detectada [{padrao}] (Enter para usar ou digite outra): ").strip()
        return resp or padrao
    if len(candidatas) > 1:
        print("Portas detectadas:")
        for i, p in enumerate(candidatas, 1):
            print(f"  {i}) {p}")
        resp = input("Escolha o numero ou digite a porta: ").strip()
        if resp.isdigit() and 1 <= int(resp) <= len(candidatas):
            return candidatas[int(resp) - 1]
        return resp or candidatas[0]
    return input("Nenhuma porta detectada. Digite a porta (ex.: /dev/ttyACM0 ou /dev/ttyUSB0): ").strip() or "/dev/ttyACM0"


class BancadaSerial:
    """Gerencia comunicacao serial, leitura continua de CSV e heartbeat PING."""

    def __init__(self, porta, baud=BAUD):
        self.ser = serial.Serial(porta, baud, timeout=0.2)
        self.lock = threading.Lock()
        self.rodando = True
        self.ping_ativo = False

        self.ultimo_row = None
        self.total_linhas = 0
        self.protocolo = "?"
        self.esc_type = "?"

        self._gravando = False
        self._arquivo = None
        self._writer = None
        self._linhas_gravadas = 0
        self._mostrar_csv = False

        self._th_leitura = threading.Thread(target=self._loop_leitura, daemon=True)
        self._th_ping = threading.Thread(target=self._loop_ping, daemon=True)
        self._th_leitura.start()
        self._th_ping.start()

    def _loop_leitura(self):
        while self.rodando:
            try:
                raw = self.ser.readline()
            except serial.SerialException:
                break
            if not raw:
                continue
            linha = raw.decode("utf-8", errors="ignore").strip()
            if not linha or linha.startswith("timestamp_ms"):
                continue
            partes = linha.split(",")
            if len(partes) < 7:
                continue
            row = {
                "timestamp_ms": int(partes[0]) if partes[0].lstrip("-").isdigit() else 0,
                "pwm_us": partes[1],
                "adc_raw": int(partes[2]) if partes[2].lstrip("-").isdigit() else -1,
                "throttle_pct": int(partes[3]) if partes[3].lstrip("-").isdigit() else 0,
                "esc_type": partes[4],
                "system_state": partes[5],
                "protocol": partes[6],
                "dshot_value": partes[7] if len(partes) > 7 else "",
                "dshot_frame": partes[8] if len(partes) > 8 else "",
            }
            with self.lock:
                self.ultimo_row = row
                self.total_linhas += 1
                self.protocolo = row["protocol"]
                self.esc_type = row["esc_type"]
                if self._gravando and self._writer is not None:
                    self._writer.writerow(partes)
                    self._linhas_gravadas += 1
                if self._mostrar_csv:
                    print(linha)

    def _loop_ping(self):
        while self.rodando:
            if self.ping_ativo:
                self.enviar("PING")
            time.sleep(0.4)

    def enviar(self, cmd):
        try:
            with self.lock:
                self.ser.write((cmd.strip() + "\n").encode("ascii"))
                self.ser.flush()
        except serial.SerialException:
            pass

    def aguardar_pronto(self):
        print("\n>>> No display Nokia do Arduino, selecione:")
        print("    Protocolo -> Controlar -> Direcao -> Manual (Pot)")
        print(">>> Aguardando telemetria CSV do Arduino...")
        while True:
            with self.lock:
                if self.ultimo_row is not None:
                    prot = self.protocolo
                    esc = self.esc_type
                    st = self.ultimo_row["system_state"]
                    break
            time.sleep(0.1)
        print(f">>> Conectado! Sessao ativa: {prot} {esc} (estado: {st})\n")

    def esperar_novas_linhas(self, n=1, timeout=2.0):
        with self.lock:
            alvo = self.total_linhas + n
        t0 = time.monotonic()
        while time.monotonic() - t0 < timeout:
            with self.lock:
                if self.total_linhas >= alvo:
                    return dict(self.ultimo_row)
            time.sleep(0.01)
        with self.lock:
            return dict(self.ultimo_row) if self.ultimo_row else None

    def iniciar_gravacao(self, caminho):
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with self.lock:
            self._arquivo = open(caminho, mode="w", newline="")
            self._writer = csv.writer(self._arquivo)
            self._writer.writerow(CSV_HEADER)
            self._linhas_gravadas = 0
            self._gravando = True

    def parar_gravacao(self):
        with self.lock:
            self._gravando = False
            n = self._linhas_gravadas
            if self._arquivo is not None:
                self._arquivo.close()
                self._arquivo = None
                self._writer = None
        return n

    def fechar(self):
        self.ping_ativo = False
        self.enviar("STOP")
        self.enviar("FAULT OFF")
        time.sleep(0.1)
        self.parar_gravacao()
        self.rodando = False
        try:
            self.ser.close()
        except Exception:
            pass


def ler_int(prompt, padrao):
    s = input(f"{prompt} [{padrao}]: ").strip()
    return int(s) if s else padrao


def modo_patamares_terminal(b):
    """Opcao 1: controle suave em % pelo terminal (para RPM + Corrente + Deadband)."""
    os.makedirs(PASTA_RAW, exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    caminho = f"{PASTA_RAW}/patamares_{b.protocolo}_{b.esc_type}_{agora}.csv"

    print("\n=== CONTROLE SUAVE POR PORCENTAGEM (SET PCT) ===")
    print(f"Sessao: {b.protocolo} {b.esc_type} | Gravando em: {caminho}")
    print("Comandos:")
    print("  Digite um numero (Uni: 0..100 | Bi: -100..100) -> sobe/desce suave (1% / 150 ms)")
    print("  's' -> parada IMEDIATA (STOP)")
    print("  'q' -> desce suave ate 0% e volta ao menu")
    if b.esc_type == "BI":
        print("ATENCAO: motor DJI 2312 CW tem rosca autotravante — NUNCA use negativos com helice!")

    b.iniciar_gravacao(caminho)
    b.ping_ativo = True
    b.enviar("SET PCT 0")

    try:
        while True:
            with b.lock:
                r = dict(b.ultimo_row) if b.ultimo_row else {}
            sinal = r.get("dshot_value") or r.get("pwm_us") or "?"
            pct_atual = r.get("throttle_pct", "?")
            entrada = input(f"[Atual: {pct_atual}% | Sinal: {sinal}] Novo % (ou s/q): ").strip().lower()

            if entrada == "q":
                print("Descendo suavemente ate 0%...")
                b.enviar("SET PCT 0")
                t0 = time.monotonic()
                while time.monotonic() - t0 < 20.0:
                    r = b.esperar_novas_linhas(1, timeout=0.5)
                    if r and r["throttle_pct"] == 0:
                        break
                b.ping_ativo = False
                b.enviar("STOP")
                break
            elif entrada == "s":
                b.ping_ativo = False
                b.enviar("STOP")
                print(">>> STOP imediato enviado!")
                break
            else:
                try:
                    alvo = int(entrada)
                except ValueError:
                    print("Valor invalido. Digite um inteiro (ex.: 20), 's' ou 'q'.")
                    continue
                if b.esc_type == "UNI" and not (0 <= alvo <= 100):
                    print("Em modo UNI, use valores de 0 a 100.")
                    continue
                if b.esc_type == "BI" and not (-100 <= alvo <= 100):
                    print("Em modo BI, use valores de -100 a 100.")
                    continue
                b.ping_ativo = True
                b.enviar(f"SET PCT {alvo}")
                print(f">>> Alvo ajustado para {alvo}% (rampa suave 1% / 150 ms).")
    finally:
        b.ping_ativo = False
        n = b.parar_gravacao()
        print(f">>> Salvo: {caminho} ({n} linhas)\n")


def rodar_bateria_perfil(b, tipo):
    """Opcoes 2 e 3: roda N repeticoes de RAMP ou STEP salvando 1 CSV por repeticao."""
    os.makedirs(PASTA_RAW, exist_ok=True)
    print(f"\n=== BATERIA AUTOMATICA DE {tipo} (SEM HELICE) ===")
    if tipo == "RAMP":
        ini = ler_int("Inicio (%)", 0)
        fim = ler_int("Fim (%)", 100)
        dur = ler_int("Duracao da rampa (ms)", 10000)
        h_ini = ler_int("Hold inicial (ms)", 1000)
        h_fim = ler_int("Hold final (ms)", 1000)
        cmd = f"RAMP {ini} {fim} {dur} {h_ini} {h_fim}"
        esperado_s = (h_ini + dur + h_fim) / 1000.0
    else:
        ini = ler_int("Inicio (%)", 0)
        alvo = ler_int("Alvo (%)", 100)
        h_ini = ler_int("Hold inicial (ms)", 3000)
        dur = ler_int("Hold no alvo (ms)", 3000)
        cmd = f"STEP {ini} {alvo} {h_ini} {dur}"
        esperado_s = (h_ini + dur) / 1000.0

    reps = ler_int("Numero de repeticoes (N)", 5)
    tag = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    arquivos = []

    print(f"\nComando: {cmd} | Duracao prevista: {esperado_s:.1f} s/rep | Total: {reps} repeticoes")
    input("Pressione Enter para iniciar (Ctrl+C aborta com STOP)...")

    for i in range(1, reps + 1):
        caminho = f"{PASTA_RAW}/{tipo.lower()}_{b.protocolo}_{b.esc_type}_{tag}_rep{i:02d}.csv"
        print(f"\n[{i}/{reps}] Gravando em {caminho} ...")
        b.iniciar_gravacao(caminho)
        b.ping_ativo = True
        b.enviar(cmd)

        t0 = time.monotonic()
        concluido = False
        while time.monotonic() - t0 < esperado_s + 5.0:
            r = b.esperar_novas_linhas(1, timeout=0.5)
            if r and r["system_state"] in ("AUTO_DONE", "SERIAL_TIMEOUT", "AUTO_STOP"):
                concluido = (r["system_state"] == "AUTO_DONE")
                break

        b.ping_ativo = False
        n = b.parar_gravacao()
        arquivos.append(caminho)
        status = "OK (AUTO_DONE)" if concluido else "AVISO (timeout aguardando AUTO_DONE)"
        print(f"    -> {status} | {n} linhas salvas.")
        if i < reps:
            time.sleep(2.0)

    print("\n>>> Bateria concluida! Arquivos gerados:")
    for a in arquivos:
        print(f"    {a}")
    print(">>> Use o Modo 3 do analise.py para gerar o grafico media +- DP de todas as repeticoes.\n")


def rodar_injecao_falhas(b):
    """Opcao 4: bateria automatizada de injecao de falhas FAULT_INJ (Revisor 2)."""
    os.makedirs(PASTA_RAW, exist_ok=True)
    print("\n=== BATERIA DE INJECCAO DE FALHAS VIA SOFTWARE (FAULT_INJ) ===")
    print("Certifique-se de que esta SEM HELICE (pode rodar sem ESC conectado).")
    reps = ler_int("Repeticoes por cenario (N)", 20)
    random.seed(42)

    def resetar_base(valor_base):
        b.enviar(f"FAULT {valor_base}")
        b.esperar_novas_linhas(2, timeout=1.0)
        b.enviar("UNLOCK")
        r = b.esperar_novas_linhas(2, timeout=1.0)
        return r

    def testar_salto(base, destino):
        r0 = resetar_base(base)
        t_ini = r0["timestamp_ms"] if r0 else 0
        b.enviar(f"FAULT {destino}")
        for _ in range(8):
            r = b.esperar_novas_linhas(1, timeout=0.5)
            if r and r["system_state"] == "LOCKED":
                return True, max(0, r["timestamp_ms"] - t_ini)
        return False, None

    def testar_deriva_lenta(base=200, passo=100, fim=1023):
        resetar_base(base)
        atual = base
        while atual < fim:
            atual = min(fim, atual + passo)
            b.enviar(f"FAULT {atual}")
            r = b.esperar_novas_linhas(2, timeout=0.5)
            if r and r["system_state"] == "LOCKED":
                return True, 0
        return False, None

    def testar_ruido(base, amplitude, passos=6):
        resetar_base(base)
        for k in range(passos):
            sinal = 1 if k % 2 == 0 else -1
            val = max(0, min(1023, base + sinal * amplitude))
            b.enviar(f"FAULT {val}")
            r = b.esperar_novas_linhas(2, timeout=0.5)
            if r and r["system_state"] == "LOCKED":
                return True, 0
        return False, None

    cenarios = [
        ("Salto abrupto 200 -> 1023 (dADC=+823)", "deteccao", lambda: testar_salto(200, 1023)),
        ("Salto abrupto 800 -> 0 (dADC=-800)", "deteccao", lambda: testar_salto(800, 0)),
        ("Deriva lenta 200 -> 1023 (+100/passo)", "deteccao", lambda: testar_deriva_lenta(200, 100, 1023)),
        ("Ruido alternado +-50 (salto 100)", "falso_pos", lambda: testar_ruido(500, 50)),
        ("Ruido alternado +-150 (salto 300)", "falso_pos", lambda: testar_ruido(500, 150)),
        ("Ruido alternado +-250 (salto 500)", "falso_pos", lambda: testar_ruido(500, 250)),
        ("Ruido alternado +-300 (salto 600)", "falso_pos", lambda: testar_ruido(500, 300)),
    ]

    resultados = []
    try:
        for nome, tipo, fn in cenarios:
            disparos = 0
            tempos = []
            print(f"\nRodando: {nome} ({reps}x)...")
            for _ in range(reps):
                travou, dt_ms = fn()
                if travou:
                    disparos += 1
                    if dt_ms is not None and dt_ms > 0:
                        tempos.append(dt_ms)
            taxa = 100.0 * disparos / reps
            t_med = statistics.mean(tempos) if tempos else None
            t_dp = statistics.stdev(tempos) if len(tempos) > 1 else 0.0
            resultados.append((nome, tipo, reps, disparos, taxa, t_med, t_dp))
            t_str = f"{t_med:.1f} +- {t_dp:.1f} ms" if t_med is not None else "-"
            print(f"  -> Disparos LOCKED: {disparos}/{reps} ({taxa:.1f}%) | Tempo CSV: {t_str}")
    finally:
        b.enviar("FAULT OFF")
        b.esperar_novas_linhas(1, timeout=0.5)
        b.enviar("UNLOCK")

    agora = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    csv_out = f"{PASTA_RAW}/falhas_{b.protocolo}_{agora}.csv"
    md_out = f"{PASTA_RAW}/falhas_{b.protocolo}_{agora}.md"

    with open(csv_out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cenario", "tipo_metrica", "N", "disparos_LOCKED", "taxa_pct", "tempo_medio_ms", "tempo_dp_ms"])
        for row in resultados:
            w.writerow([
                row[0], row[1], row[2], row[3], f"{row[4]:.1f}",
                f"{row[5]:.1f}" if row[5] is not None else "",
                f"{row[6]:.1f}" if row[5] is not None else "",
            ])

    with open(md_out, "w") as f:
        f.write(f"# Resultados — Injeção de Falhas via Software (`{b.protocolo}`)\n\n")
        f.write("| Cenário | Métrica | N | Disparos `LOCKED` | Taxa (%) | Tempo detecção CSV (ms) |\n")
        f.write("|---|---|---:|---:|---:|---:|\n")
        for nome, tipo, n_rep, disp, taxa, tm, td in resultados:
            t_str = f"{tm:.1f} ± {td:.1f}" if tm is not None else "—"
            f.write(f"| {nome} | {tipo} | {n_rep} | {disp} | {taxa:.1f}% | {t_str} |\n")

    print(f"\n>>> Tabela salva em:\n    {csv_out}\n    {md_out}\n")


def testar_falha_serial(b):
    """Opcao 5: valida watchdog SERIAL_TIMEOUT (1,5 s sem PING)."""
    print("\n=== TESTE DE FALHA SERIAL (WATCHDOG 1,5 s) ===")
    reps = ler_int("Numero de repeticoes (N)", 5)
    tempos = []
    deteccoes = 0

    for i in range(1, reps + 1):
        b.ping_ativo = True
        b.enviar("SET PCT 20")
        time.sleep(0.5)
        # Simula perda de comunicacao: envia um ultimo PING sincronizado e para o heartbeat
        b.ping_ativo = False
        b.enviar("PING")
        t0 = time.monotonic()
        detectou = False
        while time.monotonic() - t0 < 4.0:
            r = b.esperar_novas_linhas(1, timeout=0.2)
            if r and r["system_state"] == "SERIAL_TIMEOUT":
                dt_ms = (time.monotonic() - t0) * 1000.0
                tempos.append(dt_ms)
                deteccoes += 1
                detectou = True
                print(f"  [{i}/{reps}] SERIAL_TIMEOUT detectado em {dt_ms:.0f} ms")
                break
        if not detectou:
            print(f"  [{i}/{reps}] FALHA: nao recebeu SERIAL_TIMEOUT em 4 s")
        time.sleep(1.0)

    if tempos:
        med = statistics.mean(tempos)
        dp = statistics.stdev(tempos) if len(tempos) > 1 else 0.0
        print(f"\n>>> Taxa de deteccao: {deteccoes}/{reps} ({100*deteccoes/reps:.1f}%)")
        print(f">>> Tempo de resposta (watchdog): {med:.1f} +- {dp:.1f} ms (min {min(tempos):.0f}, max {max(tempos):.0f})\n")


def main():
    porta = escolher_porta()
    print(f"Conectando em {porta} a {BAUD} baud...")
    b = BancadaSerial(porta, BAUD)
    try:
        b.aguardar_pronto()
        while True:
            print(f"=== MENU DE ENSAIOS ({b.protocolo} {b.esc_type}) ===")
            print("  1) Controle suave por % no terminal (SET PCT -> RPM / Corrente / Deadband)")
            print("  2) Bateria de Rampas automaticas (N repeticoes -> CSVs)")
            print("  3) Bateria de Degraus automaticos (N repeticoes -> CSVs)")
            print("  4) Bateria de Injeccao de Falhas (FAULT_INJ -> tabela deteccao / falsos positivos)")
            print("  5) Teste de Falha Serial (watchdog 1,5 s -> SERIAL_TIMEOUT)")
            print("  0) Sair")
            op = input("Opcao: ").strip()
            if op == "1":
                modo_patamares_terminal(b)
            elif op == "2":
                rodar_bateria_perfil(b, "RAMP")
            elif op == "3":
                rodar_bateria_perfil(b, "STEP")
            elif op == "4":
                rodar_injecao_falhas(b)
            elif op == "5":
                testar_falha_serial(b)
            elif op == "0":
                break
            else:
                print("Opcao invalida.")
    except KeyboardInterrupt:
        print("\nInterrompido pelo usuario! Enviando STOP...")
    finally:
        b.fechar()
        print("Porta serial fechada com seguranca.")


if __name__ == "__main__":
    main()
