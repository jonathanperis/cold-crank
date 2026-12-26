#!/usr/bin/env python3
"""Studio-grade 44.1 kHz 16-bit Industrial/Arctic Foley, Round-Robin Variations & 4-Stem Adaptive OST.

Uses Python + NumPy FFT 4th-order Butterworth filters (-24 dB/oct, zero scipy dep, $0.00).
- Overwrites the 14 canonical WAV bank files at crisp 44.1 kHz
- Adds round-robin _v2/_v3 variations on 6 high-frequency combat/mech cues (12 files)
- Adds sfx_ui_confirm.wav & sfx_ui_error.wav (2 files)
- Adds 4-stem adaptive industrial OST: mus_{calm,blizzard,combat,whiteout}_stem.wav
  EXACTLY 352,800 samples (8.000s bar-aligned loops at 60/120 BPM with circular wrap crossfade)
- Applies 20 ms cosine fade-out on every one-shot SFX tail (zero click cutouts)
"""

import math
import os
import wave
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "audio")
SR = 44100
OST_SAMPLES = SR * 8  # Exact 352,800 samples = 8.000 s bar-aligned loop


def _soft_limit(x: np.ndarray, drive: float = 1.05) -> np.ndarray:
    return np.tanh(x * drive) * 0.92


def _lowpass(x: np.ndarray, cutoff_hz: float, order: int = 4) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    fc = max(25.0, float(cutoff_hz))
    resp = 1.0 / np.sqrt(1.0 + (freqs / fc) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * resp, n=len(x))


def _highpass(x: np.ndarray, cutoff_hz: float, order: int = 4) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(x), d=1.0 / SR)
    fc = max(15.0, float(cutoff_hz))
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(freqs > 0.0, fc / np.maximum(freqs, 1e-6), 1e9)
        resp = 1.0 / np.sqrt(1.0 + np.minimum(ratio, 1e6) ** (2 * order))
    resp[0] = 0.0
    return np.fft.irfft(np.fft.rfft(x) * resp, n=len(x))


def _bandpass(x: np.ndarray, lo_hz: float, hi_hz: float, order: int = 4) -> np.ndarray:
    return _lowpass(_highpass(x, lo_hz, order), hi_hz, order)


def _fade_oneshot(x: np.ndarray, fade_in_ms: float = 3.0, fade_out_ms: float = 22.0) -> np.ndarray:
    out = x.copy()
    fi = min(len(out) // 4, int(SR * fade_in_ms / 1000.0))
    fo = min(len(out) // 2, int(SR * fade_out_ms / 1000.0))
    if fi > 1:
        out[:fi] *= 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, fi)))
    if fo > 1:
        out[-fo:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo)))
    return out


def _circular_loop(x_ext: np.ndarray, target_len: int, fade_s: float = 0.35) -> np.ndarray:
    """Wrap-crossfade an extended buffer into EXACTLY target_len samples (zero phase drift!)."""
    f = min(int(SR * fade_s), len(x_ext) - target_len)
    if f <= 0:
        out = x_ext[:target_len].copy()
        edge = min(256, target_len // 8)
        w = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, edge)))
        out[:edge] *= w
        out[-edge:] *= w[::-1]
        return out
    out = x_ext[:target_len].copy()
    tail = x_ext[target_len : target_len + f]
    # Equal-power cosine crossfade seamlessly merges tail into head
    t = np.linspace(0.0, 1.0, f, endpoint=False)
    win_in = np.sin(t * (math.pi * 0.5))
    win_out = np.cos(t * (math.pi * 0.5))
    out[:f] = out[:f] * win_in + tail * win_out
    return out


def _write_wav(name: str, samples: np.ndarray) -> tuple[int, np.ndarray]:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    s = np.clip(_soft_limit(samples.astype(np.float64), 1.05), -0.98, 0.98)
    pcm = (s * 32767.0).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return os.path.getsize(path), s


def _gen_wind() -> np.ndarray:
    rng = np.random.default_rng(1940)
    target_n = int(SR * 5.0)
    fade_n = int(SR * 0.6)
    n = target_n + fade_n
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    lo = _lowpass(noise, 240.0)
    mid = _bandpass(noise, 260.0, 920.0)
    hi = _bandpass(noise, 950.0, 1850.0)
    gust = 0.55 + 0.45 * np.sin(t * math.tau * 0.4 + 0.5 * np.sin(t * math.tau * 0.2))
    whistle_f = 210.0 + 48.0 * np.sin(t * math.tau * 0.2)
    whistle = np.sin(np.cumsum(whistle_f) * math.tau / SR) * (0.04 + 0.025 * gust)
    raw = lo * 1.45 + mid * 0.92 * gust + hi * 0.16 * gust * gust + whistle
    return _circular_loop(raw, target_n, 0.6)


def _gen_city() -> np.ndarray:
    rng = np.random.default_rng(1945)
    target_n = int(SR * 4.0)
    fade_n = int(SR * 0.6)
    n = target_n + fade_n
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    sub = _lowpass(noise, 130.0) * 1.30
    steam = _bandpass(noise, 550.0, 1550.0) * 0.10
    chug = 0.65 + 0.35 * np.sin(t * math.tau * 3.5)
    piston = (
        np.sin(t * math.tau * 46.0) * 0.36
        + np.sin(t * math.tau * 92.0) * 0.16
        + np.sin(t * math.tau * 138.0) * 0.07
    ) * chug
    clank_phase = (t * 2.0) % 1.0
    clank = np.exp(-clank_phase * 28.0) * np.sin(t * math.tau * 210.0) * 0.07
    return _circular_loop((sub + piston + steam + clank) * 0.58, target_n, 0.6)


def _gen_whistle(base_f: float, dur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n) / SR
    u = t / dur
    env = np.minimum(1.0, u / 0.07) * np.minimum(1.0, (1.0 - u) / 0.24)
    p = base_f * (0.982 + 0.018 * np.minimum(1.0, u / 0.14))
    ph = np.cumsum(p) * math.tau / SR
    chord = np.sin(ph) * 0.48 + np.sin(ph * 1.498) * 0.30 + np.sin(ph * 2.004) * 0.16 + np.sin(ph * 2.99) * 0.06
    steam = _bandpass(rng.uniform(-1.0, 1.0, n), 800.0, 2200.0) * 0.16
    return _fade_oneshot(_lowpass((chord + steam) * env * 0.85, 2200.0))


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
    static = _bandpass(rng.uniform(-1.0, 1.0, n), 850.0, 2600.0) * 0.06
    return _fade_oneshot(out + static)


def _gen_cold_crank(seed: int = 1951, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 0.82)
    t = np.arange(n) / SR
    u = t / 0.82
    cough = np.where(((t * (1.0 + 0.08 * (seed % 3))) % 0.175) < 0.088, 1.0, 0.18)
    fly_f = (94.0 * pitch) - (50.0 * pitch) * u
    ph = np.cumsum(fly_f) * math.tau / SR
    fly = np.sin(ph) * 0.50 + np.sin(ph * 2.0) * 0.22
    grit = _bandpass(rng.uniform(-1.0, 1.0, n), 240.0, 1600.0) * 0.58
    scrape = np.sin(t * math.tau * (420.0 * pitch)) * np.exp(-t * 5.0) * 0.12
    return _fade_oneshot(_lowpass((fly + grit + scrape) * cough * (1.0 - u * 0.65) * 0.85, 1900.0), fade_out_ms=45.0)


def _gen_radar_ping(seed: int = 1947, pitch: float = 1.0) -> np.ndarray:
    n = int(SR * 0.62)
    t = np.arange(n) / SR
    f = 980.0 * pitch
    env = np.exp(-t * 6.2) * np.minimum(1.0, t / 0.005)
    body = np.sin(t * math.tau * f) * 0.62 + np.sin(t * math.tau * f * 2.0) * 0.16
    echo = np.where(t > 0.18, np.exp(-(t - 0.18) * 7.5) * np.sin((t - 0.18) * math.tau * f) * 0.20, 0.0)
    return _fade_oneshot((body * env) + echo, fade_out_ms=35.0)


def _gen_alarm() -> np.ndarray:
    n = int(SR * 1.15)
    t = np.arange(n) / SR
    u = t / 1.15
    env = np.minimum(1.0, u / 0.06) * np.minimum(1.0, (1.0 - u) / 0.18)
    freq = 365.0 + 235.0 * (0.5 + 0.5 * np.sin(t * math.tau * 1.9 - math.pi * 0.5))
    ph = np.cumsum(freq) * math.tau / SR
    return _fade_oneshot(_lowpass((np.sin(ph) * 0.52 + np.sin(ph * 2.0) * 0.18 + np.sin(ph * 3.0) * 0.08) * env * 0.78, 2200.0), fade_out_ms=30.0)


def _gen_gunfire(seed: int = 1944, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 0.40)
    t = np.arange(n) / SR
    raw = rng.uniform(-1.0, 1.0, n)
    t_gap = 0.092 + (seed % 3) * 0.012
    env = (
        np.where(t >= 0.008, np.exp(-((t - 0.008) * 48.0)), 0.0)
        + np.where(t >= 0.008 + t_gap, np.exp(-((t - (0.008 + t_gap)) * 46.0)), 0.0)
        + np.where(t >= 0.008 + 2 * t_gap, np.exp(-((t - (0.008 + 2 * t_gap)) * 40.0)), 0.0)
    )
    crack = np.sin(t * math.tau * (135.0 * pitch)) * 0.42
    tail = _lowpass(raw, 620.0) * np.exp(-t * 8.5) * 0.24
    return _fade_oneshot(_lowpass((raw * 0.82 + crack) * env * 0.85 + tail, 3600.0), fade_out_ms=32.0)


def _gen_artillery(seed: int = 1943, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 1.15)
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    punch_f = (98.0 * pitch) * np.exp(-t * 4.8) + 27.0 * pitch
    ph = np.cumsum(punch_f) * math.tau / SR
    punch = np.sin(ph) * np.exp(-t * 3.4) * 0.85
    blast = _lowpass(noise, 680.0) * np.exp(-t * 2.7) * 1.55
    crack = _bandpass(noise, 1100.0, 3200.0) * np.exp(-t * 16.0) * 0.55
    return _fade_oneshot((punch + blast + crack) * 0.72, fade_out_ms=48.0)


def _gen_collapse(seed: int = 1948, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 1.05)
    t = np.arange(n) / SR
    u = t / 1.05
    noise = rng.uniform(-1.0, 1.0, n)
    debris = _lowpass(noise, 820.0) * (0.65 + 0.35 * np.sin(t * math.tau * (11.5 * pitch)))
    sub = np.sin(t * math.tau * (42.0 * pitch)) * 0.50 * (1.0 - u)
    metal = _bandpass(noise, 1200.0, 2900.0) * np.exp(-t * 5.2) * 0.22
    return _fade_oneshot((debris * 1.25 + sub + metal) * (1.0 - u * 0.82) * 0.72, fade_out_ms=48.0)


def _gen_explosion(seed: int = 1949, pitch: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * 1.25)
    t = np.arange(n) / SR
    noise = rng.uniform(-1.0, 1.0, n)
    boom_f = (72.0 * pitch) * np.exp(-t * 3.2) + 25.0 * pitch
    boom = np.sin(np.cumsum(boom_f) * math.tau / SR) * np.exp(-t * 2.6) * 0.85
    roar = _lowpass(noise, 920.0) * np.exp(-t * 2.4) * 1.55
    sizzle = _bandpass(noise, 1600.0, 3800.0) * np.exp(-t * 4.5) * 0.18
    return _fade_oneshot((boom + roar + sizzle) * 0.74, fade_out_ms=55.0)


def _gen_train_horn() -> np.ndarray:
    n = int(SR * 1.0)
    t = np.arange(n) / SR
    u = t / 1.0
    env = np.minimum(1.0, u / 0.08) * np.minimum(1.0, (1.0 - u) / 0.24)
    chord = (
        np.sin(t * math.tau * 146.83) * 0.40
        + np.sin(t * math.tau * 185.00) * 0.32
        + np.sin(t * math.tau * 220.00) * 0.28
        + np.sin(t * math.tau * 293.66) * 0.14
    )
    return _fade_oneshot(_lowpass(chord * env * 0.82, 1600.0), fade_out_ms=30.0)


def _gen_ui_switch() -> np.ndarray:
    n = int(SR * 0.068)
    t = np.arange(n) / SR
    env = np.exp(-t * 92.0)
    click = np.sin(t * math.tau * 1380.0) * 0.48 + np.sin(t * math.tau * 640.0) * 0.38
    return _fade_oneshot(click * env * 0.70, fade_in_ms=1.5, fade_out_ms=16.0)


def _gen_ui_confirm() -> np.ndarray:
    n = int(SR * 0.22)
    t = np.arange(n) / SR
    p1 = np.exp(-t * 22.0) * np.sin(t * math.tau * 587.33)
    p2 = np.where(t >= 0.06, np.exp(-(t - 0.06) * 18.0) * np.sin((t - 0.06) * math.tau * 880.0), 0.0)
    return _fade_oneshot((p1 * 0.42 + p2 * 0.50) * 0.72, fade_in_ms=2.0, fade_out_ms=28.0)


def _gen_ui_error() -> np.ndarray:
    n = int(SR * 0.24)
    t = np.arange(n) / SR
    env = np.minimum(1.0, t / 0.008) * np.exp(-t * 14.0)
    buzz = np.sin(t * math.tau * 195.0) * 0.55 + np.sin(t * math.tau * 207.0) * 0.42
    return _fade_oneshot(_lowpass(buzz * env * 0.75, 1050.0), fade_in_ms=2.0, fade_out_ms=28.0)


def _cello_chord(t: np.ndarray, freqs, vib_hz: float = 4.6) -> np.ndarray:
    acc = np.zeros_like(t)
    for fi, f in enumerate(freqs):
        # Integer-cycle vibrato frequency so 8s loop seam aligns smoothly
        vib = round(vib_hz * 8.0) / 8.0 + fi * 0.125
        ph = np.cumsum(f * (1.0 + 0.0025 * np.sin(t * math.tau * vib))) * math.tau / SR
        voice = np.sin(ph) * 0.60 + np.sin(ph * 2.0) * 0.22 + np.sin(ph * 3.0) * 0.09 + np.sin(ph * 4.0) * 0.04
        acc += voice
    return _lowpass(acc / max(1, len(freqs)), 580.0)


def _gen_ost_stem(kind: str) -> np.ndarray:
    # ALL 4 stems generate 8.35s then wrap-crossfade into EXACTLY 352,800 samples (8.000s @ 44.1 kHz)!
    fade_s = 0.35
    n_ext = OST_SAMPLES + int(SR * fade_s)
    t = np.arange(n_ext) / SR
    if kind == "calm":
        pad = _cello_chord(t, [73.42, 110.00, 146.83], 4.0)
        swell = 0.68 + 0.32 * np.sin(t * math.tau / 8.0 - math.pi * 0.5)
        return _circular_loop(pad * swell * 0.60, OST_SAMPLES, fade_s)
    elif kind == "blizzard":
        rng = np.random.default_rng(7701)
        pad = _cello_chord(t, [73.42, 103.83, 146.83, 220.00], 5.0)
        howl = _bandpass(rng.uniform(-1.0, 1.0, n_ext), 320.0, 1250.0) * 0.18
        pulse = 0.64 + 0.36 * np.sin(t * math.tau * 0.25)
        return _circular_loop((pad * 0.74 + howl) * pulse * 0.66, OST_SAMPLES, fade_s)
    elif kind == "combat":
        # Phase-aligned 8-bar D1-D1-F1-D1 ostinato (exact D1 seam match + circular wrap!)
        beat = (t * 2.0) % 1.0
        step = (t * 0.5).astype(int) % 4
        notes = np.array([73.42, 73.42, 87.31, 73.42])
        f_seq = notes[step]
        # Smooth attack/decay envelope per beat eliminates step clicks
        atk = np.minimum(1.0, beat / 0.015)
        bass_env = atk * np.exp(-beat * 6.0)
        bass = np.sin(np.cumsum(f_seq) * math.tau / SR) * bass_env * 0.62
        brass = _cello_chord(t, [146.83, 220.00], 4.5) * 0.34
        h_beat = (t * 1.0) % 1.0
        hit = np.minimum(1.0, h_beat / 0.010) * np.exp(-h_beat * 20.0) * np.sin(t * math.tau * 56.0) * 0.30
        raw = _lowpass(bass + brass + hit, 880.0) * 0.72
        return _circular_loop(raw, OST_SAMPLES, fade_s)
    else:  # whiteout
        pad = _cello_chord(t, [55.00, 73.42, 110.00, 146.83], 3.75)
        sub = np.sin(t * math.tau * 36.71) * 0.36
        swell = 0.72 + 0.28 * np.sin(t * math.tau * 0.125)
        return _circular_loop((pad * 0.75 + sub) * swell * 0.68, OST_SAMPLES, fade_s)


def _centroid_hz(sig: np.ndarray) -> float:
    spec = np.abs(np.fft.rfft(sig))
    freqs = np.fft.rfftfreq(len(sig), d=1.0 / SR)
    denom = float(np.sum(spec))
    return float(np.sum(freqs * spec) / denom) if denom > 0 else 0.0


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
        ("sfx_ui_confirm.wav", _gen_ui_confirm()),
        ("sfx_ui_error.wav", _gen_ui_error()),
        ("mus_calm_stem.wav", _gen_ost_stem("calm")),
        ("mus_blizzard_stem.wav", _gen_ost_stem("blizzard")),
        ("mus_combat_stem.wav", _gen_ost_stem("combat")),
        ("mus_whiteout_stem.wav", _gen_ost_stem("whiteout")),
    ]
    for name, buf in jobs:
        sz, s = _write_wav(name, buf)
        total_bytes += sz
        if name.startswith("mus_") or name.startswith("amb_"):
            diffs = np.abs(np.diff(s))
            p99 = float(np.percentile(diffs, 99))
            wrap = float(abs(s[0] - s[-1]))
            print(f"  {name}: len={len(s)} centroid={_centroid_hz(s):.0f}Hz wrap/p99={wrap / max(p99, 1e-6):.2f}x")
    print(f"STUDIO_AUDIO_DONE files={len(jobs)} sr={SR} ost_samples={OST_SAMPLES} total_mb={total_bytes / (1024*1024):.2f}")


if __name__ == "__main__":
    main()
