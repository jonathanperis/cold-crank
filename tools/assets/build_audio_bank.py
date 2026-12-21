#!/usr/bin/env python3
"""Procedural 1940s Industrial/Arctic Mechanical WAV Audio Bank Generator (Milestone 9).

Generates 14 rich 16-bit mono 22050 Hz .wav files in src/game/assets/audio/ using Python stdlib only.
Zero external audio licenses required; Steam-safe, deterministic, compact (< 2.2 MB total).
"""

import math
import os
import random
import struct
import wave

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "src", "game", "assets", "audio")
SR = 22050


def _clamp1(x: float) -> float:
    return -0.98 if x < -0.98 else (0.98 if x > 0.98 else x)


def _write_wav(name: str, samples):
    path = os.path.join(OUT_DIR, name)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        raw = struct.pack("<" + "h" * len(samples), *(int(_clamp1(s) * 32767.0) for s in samples))
        wf.writeframes(raw)
    kb = os.path.getsize(path) / 1024.0
    print(f"GENERATED {name:28s} dur={len(samples)/SR:4.2f}s  size={kb:6.1f} KB")


def _lowpass(buf, alpha: float):
    y = 0.0
    out = [0.0] * len(buf)
    for i, x in enumerate(buf):
        y += alpha * (x - y)
        out[i] = y
    return out


def _crossfade_loop(buf, fade_samples: int):
    n = len(buf)
    out = list(buf)
    for i in range(fade_samples):
        t = i / fade_samples
        out[i] = buf[i] * t + buf[n - fade_samples + i] * (1.0 - t)
    return out[: n - fade_samples]


def build_amb_arctic_wind():
    rng = random.Random(1940)
    n = int(SR * 4.5)
    raw = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    lo = _lowpass(raw, 0.055)
    hi = _lowpass(raw, 0.19)
    out = []
    for i in range(n):
        t = i / SR
        gust = 0.55 + 0.45 * math.sin(t * math.tau * 0.42 + 0.7 * math.sin(t * math.tau * 0.18))
        howl = math.sin(t * math.tau * (165.0 + 38.0 * math.sin(t * math.tau * 0.31))) * 0.06 * gust
        out.append((lo[i] * 0.95 + (hi[i] - lo[i]) * 0.48 * gust) + howl)
    return _crossfade_loop(out, int(SR * 0.5))


def build_amb_diesel_city():
    rng = random.Random(1945)
    n = int(SR * 3.5)
    raw = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    rumble = _lowpass(raw, 0.03)
    out = []
    for i in range(n):
        t = i / SR
        chug = 0.65 + 0.35 * math.sin(t * math.tau * 4.0)
        piston = (math.sin(t * math.tau * 46.0) * 0.38 + math.sin(t * math.tau * 92.0) * 0.18) * chug
        hiss = rumble[i] * 0.55
        out.append((piston + hiss) * 0.52)
    return _crossfade_loop(out, int(SR * 0.4))


def build_whistle(base_freq: float, dur: float, seed: int):
    rng = random.Random(seed)
    n = int(SR * dur)
    out = []
    for i in range(n):
        t = i / SR
        u = t / dur
        env = min(1.0, u / 0.08) * min(1.0, (1.0 - u) / 0.22)
        pitch = base_freq * (0.985 + 0.015 * min(1.0, u / 0.12))
        chord = (
            math.sin(t * math.tau * pitch) * 0.52
            + math.sin(t * math.tau * pitch * 1.498) * 0.32
            + math.sin(t * math.tau * pitch * 2.005) * 0.16
        )
        steam = rng.uniform(-1.0, 1.0) * 0.12
        out.append((chord + steam) * 0.72 * env)
    return _lowpass(out, 0.45)


def build_morse():
    n = int(SR * 0.78)
    out = [0.0] * n
    # Short-short-long SOS/blizzard radio pips
    pulses = [(0.02, 0.10), (0.15, 0.23), (0.28, 0.48), (0.54, 0.62)]
    for i in range(n):
        t = i / SR
        on = any(a <= t <= b for a, b in pulses)
        tone = math.sin(t * math.tau * 760.0) * 0.46 if on else 0.0
        crackle = math.sin(t * math.tau * 1520.0) * 0.08 if on else 0.0
        out[i] = tone + crackle
    return out


def build_cold_crank():
    rng = random.Random(1951)
    n = int(SR * 0.72)
    out = []
    for i in range(n):
        t = i / SR
        u = t / 0.72
        cough = 1.0 if (t % 0.18) < 0.09 else 0.22
        grit = rng.uniform(-1.0, 1.0) * 0.45
        flywheel = math.sin(t * math.tau * (88.0 - 46.0 * u)) * 0.55
        out.append((flywheel + grit) * cough * (1.0 - u * 0.65) * 0.78)
    return _lowpass(out, 0.28)


def build_radar_ping():
    n = int(SR * 0.55)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 6.5) * min(1.0, t / 0.008)
        out.append((math.sin(t * math.tau * 980.0) * 0.68 + math.sin(t * math.tau * 1960.0) * 0.22) * env)
    return out


def build_alarm_siren():
    n = int(SR * 1.15)
    phase = 0.0
    out = []
    for i in range(n):
        t = i / SR
        u = t / 1.15
        env = min(1.0, u / 0.06) * min(1.0, (1.0 - u) / 0.14)
        freq = 360.0 + 230.0 * (0.5 + 0.5 * math.sin(t * math.tau * 1.9 - math.pi * 0.5))
        phase += freq / SR
        s = math.sin(phase * math.tau) * 0.55 + math.sin(phase * math.tau * 2.0) * 0.20
        out.append(s * env * 0.72)
    return out


def build_gunfire():
    rng = random.Random(1944)
    n = int(SR * 0.34)
    raw = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    out = []
    for i in range(n):
        t = i / SR
        # 3 crisp rifle/MG bursts
        burst = max(
            math.exp(-((t - 0.01) * 45.0)) if t >= 0.01 else 0.0,
            math.exp(-((t - 0.11) * 45.0)) if t >= 0.11 else 0.0,
            math.exp(-((t - 0.21) * 42.0)) if t >= 0.21 else 0.0,
        )
        crack = math.sin(t * math.tau * 125.0) * 0.40
        out.append((raw[i] * 0.75 + crack) * burst * 0.85)
    return _lowpass(out, 0.55)


def build_artillery_boom():
    rng = random.Random(1943)
    n = int(SR * 0.95)
    noise = _lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.18)
    out = []
    for i in range(n):
        t = i / SR
        punch = math.sin(t * math.tau * (92.0 * math.exp(-t * 4.5) + 28.0)) * math.exp(-t * 3.8)
        blast = noise[i] * math.exp(-t * 2.7) * 1.4
        out.append((punch * 0.75 + blast * 0.65) * 0.88)
    return out


def build_collapse():
    rng = random.Random(1948)
    n = int(SR * 0.88)
    debris = _lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.22)
    out = []
    for i in range(n):
        t = i / SR
        u = t / 0.88
        crumble = 0.65 + 0.35 * math.sin(t * math.tau * 13.0)
        sub = math.sin(t * math.tau * 42.0) * 0.45 * (1.0 - u)
        out.append((debris[i] * 1.15 * crumble + sub) * (1.0 - u * 0.78) * 0.78)
    return out


def build_chem_explosion():
    rng = random.Random(1949)
    n = int(SR * 1.05)
    noise = _lowpass([rng.uniform(-1.0, 1.0) for _ in range(n)], 0.26)
    out = []
    for i in range(n):
        t = i / SR
        boom = math.sin(t * math.tau * (68.0 * math.exp(-t * 3.5) + 26.0)) * math.exp(-t * 2.6)
        roar = noise[i] * math.exp(-t * 2.1) * 1.5
        out.append((boom * 0.72 + roar * 0.75) * 0.90)
    return out


def build_train_horn():
    n = int(SR * 0.95)
    out = []
    for i in range(n):
        t = i / SR
        u = t / 0.95
        env = min(1.0, u / 0.08) * min(1.0, (1.0 - u) / 0.20)
        chord = (
            math.sin(t * math.tau * 146.8) * 0.42
            + math.sin(t * math.tau * 185.0) * 0.34
            + math.sin(t * math.tau * 220.0) * 0.28
            + math.sin(t * math.tau * 293.6) * 0.14
        )
        out.append(chord * env * 0.72)
    return _lowpass(out, 0.38)


def build_ui_switch():
    n = int(SR * 0.06)
    out = []
    for i in range(n):
        t = i / SR
        env = math.exp(-t * 95.0)
        out.append((math.sin(t * math.tau * 1350.0) * 0.55 + math.sin(t * math.tau * 620.0) * 0.35) * env * 0.65)
    return out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    _write_wav("amb_arctic_wind_loop.wav", build_amb_arctic_wind())
    _write_wav("amb_diesel_city_loop.wav", build_amb_diesel_city())
    _write_wav("sfx_shift_whistle_day.wav", build_whistle(315.0, 0.85, 11))
    _write_wav("sfx_shift_whistle_night.wav", build_whistle(192.0, 0.95, 12))
    _write_wav("sfx_morse_blizzard.wav", build_morse())
    _write_wav("sfx_cold_crank_stall.wav", build_cold_crank())
    _write_wav("sfx_radar_ping.wav", build_radar_ping())
    _write_wav("sfx_alarm_siren.wav", build_alarm_siren())
    _write_wav("sfx_gunfire_burst.wav", build_gunfire())
    _write_wav("sfx_cannon_artillery.wav", build_artillery_boom())
    _write_wav("sfx_building_collapse.wav", build_collapse())
    _write_wav("sfx_chemical_explosion.wav", build_chem_explosion())
    _write_wav("sfx_train_horn.wav", build_train_horn())
    _write_wav("sfx_ui_switch.wav", build_ui_switch())
    total_kb = sum(
        os.path.getsize(os.path.join(OUT_DIR, f))
        for f in os.listdir(OUT_DIR)
        if f.endswith(".wav")
    ) / 1024.0
    print(f"AUDIO_BANK_DONE count=14 total={total_kb:.1f} KB out={OUT_DIR}")


if __name__ == "__main__":
    main()
