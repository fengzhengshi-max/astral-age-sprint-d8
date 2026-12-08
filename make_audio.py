#!/usr/bin/env python3
"""Original synth-pad soundtrack for the Astral Age pilot.

60 seconds, 44.1 kHz stereo WAV: a slow A-minor-add9 pad (detuned sines
with a slow swell), a quiet pentatonic arpeggio on top, and a 55 Hz sub
drone. Everything is synthesised here from scratch — no samples, no loops.
"""
import wave

import numpy as np

SR = 44100
DUR = 60.0
OUT = "audio.wav"


def sine(freq, t):
    return np.sin(2 * np.pi * freq * t)


def main():
    n = int(SR * DUR)
    t = np.arange(n) / SR
    mix = np.zeros(n)

    # --- pad: Am9 chord, slow attack, gentle breathing LFO ---
    pad_freqs = [110.0, 164.81, 220.0, 246.94, 261.63, 329.63]
    pad = np.zeros(n)
    for f in pad_freqs:
        pad += 0.5 * sine(f, t) + 0.3 * sine(f * 1.003, t)
    pad /= len(pad_freqs)
    attack = np.minimum(1.0, t / 8.0)
    release = np.minimum(1.0, (DUR - t) / 6.0)
    swell = 0.75 + 0.25 * np.sin(2 * np.pi * 0.05 * t)
    mix += pad * attack * release * swell * 0.5

    # --- sub drone ---
    mix += 0.22 * sine(55.0, t) * attack * release

    # --- arpeggio: A minor pentatonic, one soft pluck every 0.75 s ---
    scale = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    step = 0.75
    arp = np.zeros(n)
    idx = 0
    for start in np.arange(2.0, DUR - 2.0, step):
        f = scale[idx % len(scale)]
        idx += 3  # walk the scale in fourths for a wandering feel
        s0 = int(start * SR)
        length = int(1.6 * SR)
        seg = np.arange(length) / SR
        note = sine(f, seg) * np.exp(-seg * 2.2)
        arp[s0:s0 + length] += note
    mix += arp * 0.16

    # --- high shimmer: very quiet octave cluster, fades in late ---
    shimmer = sine(1760.0, t) + sine(2637.0, t)
    gate = np.clip((t - 30.0) / 20.0, 0, 1) * release
    mix += shimmer * gate * 0.02

    mix /= np.max(np.abs(mix)) + 1e-9
    mix *= 0.7
    stereo = np.stack([mix, mix], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("wrote", OUT, "%.1f s" % DUR)


if __name__ == "__main__":
    main()
