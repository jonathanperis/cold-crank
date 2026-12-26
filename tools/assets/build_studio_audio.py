#!/usr/bin/env python3
"""Studio-grade 44.1 kHz 16-bit Industrial/Arctic Foley, Round-Robin Variations & 4-Stem Adaptive OST.

Uses Python + numpy only ($0.00, zero external copyright risk, deterministic seeded synthesis).
Overwrites the 14 canonical WAV bank files at crisp 44.1 kHz plus adds:
  - Round-robin _v2/_v3 variations on 6 high-frequency combat/mech cues (12 files)
  - sfx_ui_confirm.wav & sfx_ui_error.wav (2 files)
  - 4-stem adaptive industrial OST: mus_{calm,blizzard,combat,whiteout}_stem.wav (8s bar-aligned loops)
"""

import math
import os
import wave
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "audio")
SR = 44100


def _soft_limit(x: np.ndarray, drive: float = 1.1) -> np.ndarray:
    return np.tanh(x * drive) * 0.92


def _lowpass(x: np.ndarray, cutoff_hz: float) -> np.ndarray:
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff_hz))
    dt = 1.0 / SR
    alpha = dt / (rc + dt)
    out = np.empty_like(x)
    y = 0.0
    for i in range(len(x)):
        y += alpha * (float(x[i]) - y)
        out[i] = y
    return out


def _bandpass(x: np.ndarray, lo_hz: float, hi_hz: float) -> np.ndarray:
    return _lowpass(x, hi_hz) - _lowpass(x, lo_hz)


def _crossfade_loop(x: np.ndarray, fade_s: float = 0.6) -> np.ndarray:
    f = int(SR * fade_s)
    if f <= 0 or f * 2 >= len(x):
        return x
    t = np.linspace(0.0, 1.0, f, endpoint=False)
    head = x[:f] * t + x[-f:] * (1.0 - t)
    return np.concatenate([head, x[f:-f]])


def _write_wav(name: str, samples: np.ndarray) -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    s = np.clip(_soft_limit(samples.astype(np.float64), 1.05), -0.98, 0.98)
    pcm = (s * 32767.0).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return os.path.getsize(path)


def _gen_wind() -> np.ndarray:
    rng = np.random.default_rng(1940)
    n = int(SR * 5.6)
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    lo = _lowpass(noise, 260.0)
    mid = _bandpass(noise, 320.0, 1150.0)
    hi = _bandpass(noise, 1400.0, 3200.0)
    gust = 0.55 + 0.45 * np.sin(t * math.tau * 0.36 + 0.6 * np.sin(t * math.tau * 0.18))
    whistle_f = 220.0 + 55.0 * np.sin(t * math.tau * 0.28)
    whistle = np.sin(np.cumsum(whistle_f) * math.tau / SR) * (0.045 + 0.03 * gust)
    raw = lo * 1.45 + mid * 0.95 * gust + hi * 0.22 * gust * gust + whistle
    return _crossfade_loop(raw, 0.6)


def _gen_city() -> np.ndarray:
    rng = np.random.default_rng(1945)
    n = int(SR * 4.6)
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    sub = _lowpass(noise, 140.0) * 1.25
    steam = _bandpass(noise, 900.0, 2600.0) * 0.12
    chug = 0.65 + 0.35 * np.sin(t * math.tau * 3.5)
    piston = (
        np.sin(t * math.tau * 46.0) * 0.34
        + np.sin(t * math.tau * 92.0) * 0.15
        + np.sin(t * math.tau * 138.0) * 0.07
    ) * chug
    clank_phase = (t * 2.0) % 1.0
    clank = np.exp(-clank_phase * 28.0) * np.sin(t * math.tau * 210.0) * 0.08
    return _crossfade_loop((sub + piston + steam + clank) * 0.58, 0.6)


def _gen_whistle(base_f: float, dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n) / SR
    u = t / dur
    env = np.minimum(1.0, u / 0.07) * np.minimum(1.0, (1.0 - u) / 0.24)
    p = base_f * (0.982 + 0.018 * np.minimum(1.0, u / 0.14))
    ph = np.cumsum(p) * math.tau / SR
    chord = np.sin(ph) * 0.48 + np.sin(ph * 1.498) * 0.30 + np.sin(ph * 2.004) * 0.16 + np.sin(ph * 2.99) * 0.06
    steam = _bandpass(rng.uniform(-1.0, 1.0, n), 1200.0, 4800.0) * 0.20
    return _lowpass((chord + steam) * env * 0.85, 2800.0)


def _gen_morse() -> np.ndarray:
    rng = np.random.default_rng(1942)
    n = int(SR * 0.80)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for a, b in [(0.02, 0.095), (0.145, 0.22), (0.27, 0.47), (0.53, 0.61)]:
        mask = (t >= a) & (t <= b)
        env = np.zeros(n)
        idx = np.where(mask)[0]
        if len(idx) > 0:
            ramp = np.minimum(1.0, np.arange(len(idx)) / 180.0) * np.minimum(1.0, np.arange(len(idx))[::-1] / 220.0)
            env[idx] = ramp
        out += env * (np.sin(t * math.tau * 760.0) * 0.42 + np.sin(t * math.tau * 1520.0) * 0.07)
    static = _bandpass(rng.uniform(-1.0, 1.0, n), 1000.0, 4200.0) * 0.08
    return out + static


def _gen_cold_crank(seed: int = 1951, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 0.78)
    t = np.arange(n) / SR
    u = t / 0.78
    cough = np.where(((t * (1.0 + 0.08 * (seed % 3))) % 0.175) < 0.088, 1.0, 0.18)
    fly_f = (94.0 * pitch) - (50.0 * pitch) * u
    ph = np.cumsum(fly_f) * math.tau / SR
    fly = np.sin(ph) * 0.50 + np.sin(ph * 2.0) * 0.22
    grit = _bandpass(rng.uniform(-1.0, 1.0, n), 240.0, 1800.0) * 0.65
    scrape = np.sin(t * math.tau * (420.0 * pitch)) * np.exp(-t * 5.0) * 0.12
    return _lowpass((fly + grit + scrape) * cough * (1.0 - u * 0.60) * 0.85, 2200.0)


def _gen_radar_ping(seed: int = 1947, pitch: float = 1.0) -> np.ndarray:
    n = int(SR * 0.58)
    t = np.arange(n) / SR
    f = 980.0 * pitch
    env = np.exp(-t * 6.2) * np.minimum(1.0, t / 0.005)
    body = np.sin(t * math.tau * f) * 0.62 + np.sin(t * math.tau * f * 2.0) * 0.18
    echo = np.where(t > 0.18, np.exp(-(t - 0.18) * 7.5) * np.sin((t - 0.18) * math.tau * f) * 0.20, 0.0)
    return (body * env) + echo


def _gen_alarm() -> np.ndarray:
    n = int(SR * 1.15)
    t = np.arange(n) / SR
    u = t / 1.15
    env = np.minimum(1.0, u / 0.06) * np.minimum(1.0, (1.0 - u) / 0.15)
    freq = 365.0 + 235.0 * (0.5 + 0.5 * np.sin(t * math.tau * 1.9 - math.pi * 0.5))
    ph = np.cumsum(freq) * math.tau / SR
    return _lowpass((np.sin(ph) * 0.52 + np.sin(ph * 2.0) * 0.18 + np.sin(ph * 3.0) * 0.08) * env * 0.78, 2600.0)


def _gen_gunfire(seed: int = 1944, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 0.36)
    t = np.arange(n) / SR
    raw = rng.uniform(-1.0, 1.0, n)
    t_gap = 0.092 + (seed % 3) * 0.012
    env = (
        np.where(t >= 0.008, np.exp(-((t - 0.008) * 48.0)), 0.0)
        + np.where(t >= 0.008 + t_gap, np.exp(-((t - (0.008 + t_gap)) * 46.0)), 0.0)
        + np.where(t >= 0.008 + 2 * t_gap, np.exp(-((t - (0.008 + 2 * t_gap)) * 40.0)), 0.0)
    )
    crack = np.sin(t * math.tau * (135.0 * pitch)) * 0.42
    tail = _lowpass(raw, 650.0) * np.exp(-t * 8.0) * 0.25
    return _lowpass((raw * 0.85 + crack) * env * 0.85 + tail, 5200.0)


def _gen_artillery(seed: int = 1943, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 1.05)
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    punch_f = (98.0 * pitch) * np.exp(-t * 4.8) + 27.0 * pitch
    ph = np.cumsum(punch_f) * math.tau / SR
    punch = np.sin(ph) * np.exp(-t * 3.4) * 0.85
    blast = _lowpass(noise, 780.0) * np.exp(-t * 2.5) * 1.65
    crack = _bandpass(noise, 1400.0, 4800.0) * np.exp(-t * 16.0) * 0.65
    return (punch + blast + crack) * 0.72


def _gen_collapse(seed: int = 1948, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 0.96)
    t = np.arange(n) / SR
    u = t / 0.96
    noise = rng.uniform(-1.0, 1.0, n)
    debris = _lowpass(noise, 980.0) * (0.65 + 0.35 * np.sin(t * math.tau * (11.5 * pitch)))
    sub = np.sin(t * math.tau * (42.0 * pitch)) * 0.50 * (1.0 - u)
    metal = _bandpass(noise, 1500.0, 3800.0) * np.exp(-t * 5.2) * 0.25
    return (debris * 1.25 + sub + metal) * (1.0 - u * 0.76) * 0.72


def _gen_explosion(seed: int = 1949, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 1.12)
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    boom_f = (72.0 * pitch) * np.exp(-t * 3.2) + 25.0 * pitch
    boom = np.sin(np.cumsum(boom_f) * math.tau / SR) * np.exp(-t * 2.4) * 0.85
    roar = _lowpass(noise, 1200.0) * np.exp(-t * 2.0) * 1.65
    sizzle = _bandpass(noise, 2200.0, 6200.0) * np.exp(-t * 3.8) * 0.22
    return (boom + roar + sizzle) * 0.74


def _gen_train_horn() -> np.ndarray:
    n = int(SR * 1.0)
    t = np.arange(n) / SR
    u = t / 1.0
    env = np.minimum(1.0, u / 0.08) * np.minimum(1.0, (1.0 - u) / 0.22)
    chord = (
        np.sin(t * math.tau * 146.83) * 0.40
        + np.sin(t * math.tau * 185.00) * 0.32
        + np.sin(t * math.tau * 220.00) * 0.28
        + np.sin(t * math.tau * 293.66) * 0.14
    )
    return _lowpass(chord * env * 0.82, 1800.0)


def _gen_ui_switch() -> np.ndarray:
    n = int(SR * 0.065)
    t = np.arange(n) / SR
    env = np.exp(-t * 92.0)
    click = np.sin(t * math.tau * 1380.0) * 0.48 + np.sin(t * math.tau * 640.0) * 0.38
    return click * env * 0.70


def _gen_ui_confirm() -> np.ndarray:
    n = int(SR * 0.18)
    t = np.arange(n) / SR
    p1 = np.exp(-t * 22.0) * np.sin(t * math.tau * 587.33)
    p2 = np.where(t >= 0.06, np.exp(-(t - 0.06) * 18.0) * np.sin((t - 0.06) * math.tau * 880.0), 0.0)
    return (p1 * 0.42 + p2 * 0.50) * 0.72


def _gen_ui_error() -> np.ndarray:
    n = int(SR * 0.22)
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / 0.008) * np.exp(-t * 14.0)
    buzz = np.sin(t * math.tau * 195.0) * 0.55 + np.sin(t * math.tau * 207.0) * 0.42
    return _lowpass(buzz * env * 0.75, 1100.0)


def _cello_chord(t: np.ndarray, freqs, vib_hz: float = 4.6) -> np.ndarray:
    acc = np.zeros_like(t)
    for fi, f in enumerate(freqs):
        ph = np.cumsum(f * (1.0 + 0.003 * np.sin(t * math.tau * (vib_hz + fi * 0.2)))) * math.tau / SR
        # Warm bowed sawtooth harmonics rolled off by lowpass
        voice = np.sin(ph) * 0.58 + np.sin(ph * 2.0) * 0.24 + np.sin(ph * 3.0) * 0.11 + np.sin(ph * 4.0) * 0.05
        acc += voice
    return _lowpass(acc / max(1, len(freqs)), 620.0)


def _gen_ost_stem(kind: str) -> np.ndarray:
    # Exact 8.0s bar-aligned loop at 60 BPM (D minor industrial/cello palette).
    dur = 8.0
    n = int(SR * dur)
    t = np.arange(n) / SR
    if kind == "calm":
        # Solemn cello drone + distant harmonic fifth
        pad = _cello_chord(t, [73.42, 110.00, 146.83], 4.2)
        swell = 0.65 + 0.35 * np.sin(t * math.tau / dur - math.pi * 0.5)
        return pad * swell * 0.58
    elif kind == "blizzard":
        # Minor-second cold tension + icy bowed high pedal + wind pulse
        rng = np.random.default_rng(7701)
        pad = _cello_chord(t, [73.42, 103.83, 146.83, 220.00], 5.1)
        howl = _bandpass(rng.uniform(-1.0, 1.0, n), 500.0, 1800.0) * 0.22
        pulse = 0.62 + 0.38 * np.sin(t * math.tau * 0.25)
        return _crossfade_loop((pad * 0.72 + howl) * pulse * 0.65, 0.35)
    elif kind == "combat":
        # Rhythmic 120 BPM anvil/industrial bass ostinato (D1-D1-F1-E1) + low brass fifth
        beat = (t * 2.0) % 1.0
        step = (t * 0.5).astype(int) % 4
        notes = np.array([73.42, 73.42, 87.31, 82.41])
        f_seq = notes[step]
        bass_env = np.exp(-beat * 6.5)
        bass = np.sin(np.cumsum(f_seq) * math.tau / SR) * bass_env * 0.65
        brass = _cello_chord(t, [146.83, 220.00], 4.8) * 0.34
        hit = np.exp(-((t * 1.0) % 1.0) * 24.0) * np.sin(t * math.tau * 56.0) * 0.35
        return _lowpass(bass + brass + hit, 980.0) * 0.72
    else: # whiteout
        # Deep apocalyptic sub-organ + D/Bb/C# dread chord
        pad = _cello_chord(t, [55.00, 73.42, 116.54, 138.59], 3.8)
        sub = np.sin(t * math.tau * 36.71) * 0.36
        swell = 0.72 + 0.28 * np.sin(t * math.tau * 0.125)
        return _crossfade_loop((pad * 0.75 + sub) * swell * 0.68, 0.35)


def main() -> None:
    total_bytes = 0
    jobs = [
        ("amb_arctic_wind_loop.wav", _gen_wind()),
        ("amb_diesel_city_loop.wav", _gen_city()),
        ("sfx_shift_whistle_day.wav", _gen_whistle(315.0, 0.88, 11)),
        ("sfx_shift_whistle_night.wav", _gen_whistle(192.0, 0.96, 12)),
        ("sfx_morse_blizzard.wav", _gen_morse()),
        ("sfx_cold_crank_stall.wav", _gen_cold_crank(1951, 1.0)),
        ("sfx_radar_ping.wav", _gen_radar_ping(1947, 1.0)),
        ("sfx_alarm_siren.wav", _gen_alarm()),
        ("sfx_gunfire_burst.wav", _gen_gunfire(1944, 1.0)),
        ("sfx_cannon_artillery.wav", _gen_artillery(1943, 1.0)),
        ("sfx_building_collapse.wav", _gen_collapse(1948, 1.0)),
        ("sfx_chemical_explosion.wav", _gen_explosion(1949, 1.0)),
        ("sfx_train_horn.wav", _gen_train_horn()),
        ("sfx_ui_switch.wav", _gen_ui_switch()),
        # Round-robin variations (v2/v3) for high-frequency cues
        ("sfx_cold_crank_stall_v2.wav", _gen_cold_crank(1952, 0.94)),
        ("sfx_cold_crank_stall_v3.wav", _gen_cold_crank(1953, 1.07)),
        ("sfx_radar_ping_v2.wav", _gen_radar_ping(1954, 0.97)),
        ("sfx_radar_ping_v3.wav", _gen_radar_ping(1955, 1.04)),
        ("sfx_gunfire_burst_v2.wav", _gen_gunfire(1956, 0.95)),
        ("sfx_gunfire_burst_v3.wav", _gen_gunfire(1957, 1.06)),
        ("sfx_cannon_artillery_v2.wav", _gen_artillery(1958, 0.93)),
        ("sfx_cannon_artillery_v3.wav", _gen_artillery(1959, 1.07)),
        ("sfx_building_collapse_v2.wav", _gen_collapse(1960, 0.94)),
        ("sfx_building_collapse_v3.wav", _gen_collapse(1961, 1.08)),
        ("sfx_chemical_explosion_v2.wav", _gen_explosion(1962, 0.93)),
        ("sfx_chemical_explosion_v3.wav", _gen_explosion(1963, 1.06)),
        # Extra UI feedback cues
        ("sfx_ui_confirm.wav", _gen_ui_confirm()),
        ("sfx_ui_error.wav", _gen_ui_error()),
        # 4-stem adaptive industrial cello/sub-bass OST
        ("mus_calm_stem.wav", _gen_ost_stem("calm")),
        ("mus_blizzard_stem.wav", _gen_ost_stem("blizzard")),
        ("mus_combat_stem.wav", _gen_ost_stem("combat")),
        ("mus_whiteout_stem.wav", _gen_ost_stem("whiteout")),
    ]
    for name, buf in jobs:
        total_bytes += _write_wav(name, buf)
    print(f"STUDIO_AUDIO_DONE files={len(jobs)} sr={SR} total_mb={total_bytes / (1024*1024):.2f}")


if __name__ == "__main__":
    main()
