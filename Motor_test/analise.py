import glob
import os
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

# ------------------------------------------------------------------
# Helpers for PWM and DShot files (Manual 'ARMED' and Automated 'AUTO')
# ------------------------------------------------------------------
# Old CSVs (PWM-only firmware) have no "protocol" column -> treated as PWM.
# PWM rows use pwm_us (microseconds); DShot rows use dshot_value (0..2047).
#
# command_pct puts both protocols on the same scale (% of the full ESC range):
#   PWM uni   : 1000..2000 us        -> 0..100 %   (firmware limit 1900 us = 90 %)
#   PWM bi    : 1500 us = 0, 1000/2000 us = -100/+100 %
#   DShot uni : 0 = stop, 48..2047   -> 0..100 %   (firmware limit 1847 = 90 %)
#   DShot bi  : 0 = stop, 48..1047 = -0..-100 %, 1048..2047 = +0..+100 %  (3D mode)


def load(path_or_name):
    path = path_or_name if os.path.exists(path_or_name) else f"data/raw/{path_or_name}"
    df = pd.read_csv(path)
    if 'protocol' not in df.columns:
        df['protocol'] = 'PWM'
    if (df['system_state'] == 'AUTO').any():
        df = df[df['system_state'] == 'AUTO'].copy()
    else:
        df = df[df['system_state'] == 'ARMED'].copy()
    if df.empty:
        raise ValueError(f"No ARMED/AUTO rows found in {path}")
    df['timestamp_ms'] = df['timestamp_ms'] - df['timestamp_ms'].iloc[0]
    return df


def is_dshot(df):
    return str(df['protocol'].iloc[0]).startswith('DShot')


def is_auto(df):
    return (df['system_state'] == 'AUTO').all() or (df['adc_raw'] < 0).all()


def signal(df):
    """Native signal sent to the ESC + axis label."""
    if is_dshot(df):
        return df['dshot_value'].astype(float), 'DShot value (0-2047)'
    return df['pwm_us'].astype(float), 'PWM (us)'


def command_pct(df):
    bi = df['esc_type'].iloc[0] == 'BI'
    if is_dshot(df):
        v = df['dshot_value'].astype(float)
        if not bi:
            return np.where(v == 0, 0.0, (v - 48) / 1999 * 100)
        return np.where(v == 0, 0.0,
                        np.where(v >= 1048, (v - 1048) / 999 * 100, -(v - 48) / 999 * 100))
    us = df['pwm_us'].astype(float)
    return (us - 1500) / 500 * 100 if bi else (us - 1000) / 1000 * 100


def r2(df):
    # Manual (ARMED): linearity of ADC -> command mapping.
    # Automated (AUTO, adc_raw = -1): linearity of commanded % -> ESC command.
    x = df['throttle_pct'].astype(float) if is_auto(df) else df['adc_raw'].astype(float)
    y = command_pct(df)
    if np.std(x) == 0 or np.std(y) == 0:
        return np.nan
    return float(np.corrcoef(x, y)[0, 1] ** 2)


def trial_metrics(df):
    dt = df['timestamp_ms'].diff().dropna()
    dt_med = float(dt.median()) if len(dt) else np.nan
    fs_hz = 1000.0 / dt_med if dt_med and dt_med > 0 else np.nan
    dur_s = float(df['timestamp_ms'].iloc[-1]) / 1000.0
    return len(df), dur_s, fs_hz


def name(df, label):
    return f"{label} - {df['protocol'].iloc[0]}"


def print_metrics(df, label, r_sq):
    n, dur_s, fs_hz = trial_metrics(df)
    ref = "throttle_pct" if is_auto(df) else "adc_raw"
    print(f"[{name(df, label)}] samples={n} | duration={dur_s:.2f} s | "
          f"fs={fs_hz:.1f} Hz | R² (command vs {ref}) = {r_sq:.5f}")


def main():
    mode = input("Mode? (1 = individual, 2 = comparison, 3 = N-trial mean +- std): ").strip()

    if mode == '1':
        file = input("Enter the CSV file name (e.g., ramp_PWM_UNI_..._rep01.csv): ").strip()
        label = input("Label for the plot (e.g., PWM Uni, DShot300 Uni): ").strip()
        df = load(file)
        r_squared = r2(df)
        sig, sig_label = signal(df)
        print_metrics(df, label, r_squared)

        if is_auto(df):
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True)
            ax1.plot(df['timestamp_ms'] / 1000.0, sig, label=f'{label} (R² = {r_squared:.4f})')
            ax1.set_ylabel(sig_label)
            ax1.set_title(f'{df["protocol"].iloc[0]} vs Time - {label}')
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            ax2.plot(df['timestamp_ms'] / 1000.0, df['throttle_pct'], label=label, color='tab:orange')
            ax2.set_ylabel('Commanded Throttle (%)')
            ax2.set_xlabel('Time (s)')
            ax2.set_title(f'Throttle Profile vs Time - {label}')
            ax2.grid(True, alpha=0.3)
            ax2.legend()
        else:
            fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
            ax1.plot(df['timestamp_ms'], sig, label=f'{label} (R² = {r_squared:.3f})')
            ax1.set_ylabel(sig_label)
            ax1.set_title(f'{df["protocol"].iloc[0]} vs Timestamp - {label}')
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            ax2.plot(df['timestamp_ms'], df['throttle_pct'], label=label)
            ax2.set_ylabel('Throttle (%)')
            ax2.set_title(f'Throttle vs Timestamp - {label}')
            ax2.grid(True, alpha=0.3)
            ax2.legend()

            ax3.plot(df['timestamp_ms'], df['adc_raw'], label=label)
            ax3.set_ylabel('ADC Raw')
            ax3.set_xlabel('Timestamp (ms)')
            ax3.set_title(f'ADC Raw vs Timestamp - {label}')
            ax3.grid(True, alpha=0.3)
            ax3.legend()

        out_png = f"data/raw/{os.path.basename(file).replace('.csv', '.png')}"
        plt.tight_layout()
        plt.savefig(out_png, dpi=200)
        print(f"Saved: {out_png}")
        plt.show()

    elif mode == '2':
        file1 = input("Enter the first CSV file name: ").strip()
        file2 = input("Enter the second CSV file name: ").strip()
        label1 = input("Label for the first file (e.g., PWM): ").strip()
        label2 = input("Label for the second file (e.g., DShot300): ").strip()

        df1 = load(file1)
        df2 = load(file2)

        r2_1, r2_2 = r2(df1), r2(df2)
        print_metrics(df1, label1, r2_1)
        print_metrics(df2, label2, r2_2)

        max_time = min(df1['timestamp_ms'].max(), df2['timestamp_ms'].max())
        df1 = df1[df1['timestamp_ms'] <= max_time]
        df2 = df2[df2['timestamp_ms'] <= max_time]

        same = df1['protocol'].iloc[0] == df2['protocol'].iloc[0]
        if same:
            y1, ylab = signal(df1)
            y2, _ = signal(df2)
            title = f'{df1["protocol"].iloc[0]} Comparison vs Time'
        else:
            y1, y2 = command_pct(df1), command_pct(df2)
            ylab = 'Command (% of ESC range)'
            title = 'Command Comparison vs Time'

        both_auto = is_auto(df1) and is_auto(df2)
        if both_auto:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True)
            t1, t2 = df1['timestamp_ms'] / 1000.0, df2['timestamp_ms'] / 1000.0
            ax1.plot(t1, y1, label=f'{label1} (R² = {r2_1:.4f})')
            ax1.plot(t2, y2, '--', label=f'{label2} (R² = {r2_2:.4f})')
            ax1.set_ylabel(ylab)
            ax1.set_title(title)
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            ax2.plot(t1, df1['throttle_pct'], label=label1)
            ax2.plot(t2, df2['throttle_pct'], '--', label=label2)
            ax2.set_ylabel('Commanded Throttle (%)')
            ax2.set_xlabel('Time (s)')
            ax2.set_title('Throttle Profile Comparison')
            ax2.grid(True, alpha=0.3)
            ax2.legend()
        else:
            fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
            ax1.plot(df1['timestamp_ms'], y1, label=f'{label1} (R² = {r2_1:.3f})')
            ax1.plot(df2['timestamp_ms'], y2, label=f'{label2} (R² = {r2_2:.3f})')
            ax1.set_ylabel(ylab)
            ax1.set_title(title)
            ax1.grid(True, alpha=0.3)
            ax1.legend()

            ax2.plot(df1['timestamp_ms'], df1['throttle_pct'], label=label1)
            ax2.plot(df2['timestamp_ms'], df2['throttle_pct'], label=label2)
            ax2.set_ylabel('Throttle (%)')
            ax2.set_title('Throttle Comparison vs Timestamp')
            ax2.grid(True, alpha=0.3)
            ax2.legend()

            ax3.plot(df1['timestamp_ms'], df1['adc_raw'], label=label1)
            ax3.plot(df2['timestamp_ms'], df2['adc_raw'], label=label2)
            ax3.set_ylabel('ADC Raw')
            ax3.set_xlabel('Timestamp (ms)')
            ax3.set_title('Raw ADC Comparison vs Timestamp')
            ax3.grid(True, alpha=0.3)
            ax3.legend()

        out_png = f"data/raw/comparison_{os.path.basename(file1)[:22]}_vs_{os.path.basename(file2)[:22]}.png"
        plt.tight_layout()
        plt.savefig(out_png, dpi=200)
        print(f"Saved: {out_png}")
        plt.show()

    elif mode == '3':
        pattern = input("Prefix in data/raw/ (e.g., ramp_DShot300_UNI_2026-12-18): ").strip()
        label = input("Label for the plot (e.g., DShot300 Uni - Ramp): ").strip()
        paths = sorted(glob.glob(f"data/raw/{pattern}*.csv"))
        if len(paths) < 2:
            raise SystemExit(f"Found {len(paths)} files matching data/raw/{pattern}*.csv (need >= 2).")

        dfs = [load(p) for p in paths]
        N = len(dfs)
        print(f"\nLoaded ALL {N} trials matching '{pattern}*.csv':")
        r2_list, fs_list, n_list, dur_list = [], [], [], []
        for p, df in zip(paths, dfs):
            rv = r2(df)
            cnt, dur, fs = trial_metrics(df)
            r2_list.append(rv)
            fs_list.append(fs)
            n_list.append(cnt)
            dur_list.append(dur)
            print(f"  - {os.path.basename(p)}: n={cnt}, dur={dur:.2f}s, fs={fs:.1f}Hz, R²={rv:.5f}")

        # Common uniform time grid up to the shortest trial
        t_max = min(df['timestamp_ms'].iloc[-1] for df in dfs)
        dt_grid = 20.0  # 50 Hz uniform grid
        t_grid = np.arange(0.0, t_max + 1e-6, dt_grid)

        sig_label = signal(dfs[0])[1]
        Y_sig = np.vstack([
            np.interp(t_grid, df['timestamp_ms'].to_numpy(float), signal(df)[0].to_numpy(float))
            for df in dfs
        ])
        Y_pct = np.vstack([
            np.interp(t_grid, df['timestamp_ms'].to_numpy(float), command_pct(df))
            for df in dfs
        ])

        mean_sig, std_sig = Y_sig.mean(axis=0), Y_sig.std(axis=0, ddof=1)
        mean_pct, std_pct = Y_pct.mean(axis=0), Y_pct.std(axis=0, ddof=1)

        print(f"\n=== SUMMARY (N = {N} trials, 100% included) ===")
        print(f"Samples/trial : {np.mean(n_list):.1f} +- {np.std(n_list, ddof=1):.1f}")
        print(f"Duration      : {np.mean(dur_list):.3f} +- {np.std(dur_list, ddof=1):.3f} s")
        print(f"Sampling rate : {np.mean(fs_list):.2f} +- {np.std(fs_list, ddof=1):.2f} Hz")
        print(f"R²            : {np.nanmean(r2_list):.5f} +- {np.nanstd(r2_list, ddof=1):.5f}")
        print(f"Max pointwise SD (native) : {std_sig.max():.3f} | Mean SD: {std_sig.mean():.3f}")
        print(f"Max pointwise SD (% range): {std_pct.max():.3f}% | Mean SD: {std_pct.mean():.3f}%")

        t_s = t_grid / 1000.0
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True)

        for k in range(N):
            ax1.plot(t_s, Y_sig[k], color='tab:blue', alpha=0.2, lw=0.8)
        ax1.plot(t_s, mean_sig, color='tab:blue', lw=2.0,
                 label=f'Mean (N={N}, R²={np.nanmean(r2_list):.4f})')
        ax1.fill_between(t_s, mean_sig - std_sig, mean_sig + std_sig,
                         color='tab:blue', alpha=0.25, label='±1 SD')
        ax1.set_ylabel(sig_label)
        ax1.set_title(f'{label} — Repeatability across N={N} Trials')
        ax1.grid(True, alpha=0.3)
        ax1.legend()

        for k in range(N):
            ax2.plot(t_s, Y_pct[k], color='tab:orange', alpha=0.2, lw=0.8)
        ax2.plot(t_s, mean_pct, color='tab:orange', lw=2.0, label='Mean (% of ESC range)')
        ax2.fill_between(t_s, mean_pct - std_pct, mean_pct + std_pct,
                         color='tab:orange', alpha=0.25, label='±1 SD')
        ax2.set_ylabel('Command (% of ESC range)')
        ax2.set_xlabel('Time (s)')
        ax2.grid(True, alpha=0.3)
        ax2.legend()

        safe_pat = pattern.replace('/', '_')
        out_png = f"data/raw/stats_{safe_pat}.png"
        plt.tight_layout()
        plt.savefig(out_png, dpi=200)
        print(f"\nSaved: {out_png}")
        plt.show()
    else:
        print("Invalid mode. Choose 1, 2, or 3.")


if __name__ == '__main__':
    main()
