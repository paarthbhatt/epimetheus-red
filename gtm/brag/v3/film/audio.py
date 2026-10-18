"""Original Epimetheus Red v3 score plus five sourced interface/impact SFX.

The score is intentionally small and forensic: a low D-minor bed, sparse pulses,
and a D-major resolution at the fixed/verified beat.  The SFX are mixed from the
Brag library, not synthesized or borrowed from the v2 stock track.
"""
from array import array
import math
from pathlib import Path
import subprocess
import tempfile
import wave

SR = 48_000
DUR = 40.8
N = int(SR * DUR)
TAU = 2.0 * math.pi
ROOT = Path(__file__).resolve().parent
SFX = ROOT / "assets" / "sfx"


def hz(midi):
    return 440.0 * 2.0 ** ((midi - 69.0) / 12.0)


def chord_at(t):
    if t < 4.4:
        return (38, 50, 57)
    if t < 11.4:
        return (50, 53, 57)
    if t < 20.4:
        return ((50, 53, 57), (46, 50, 53), (48, 52, 55), (45, 49, 52))[int((t - 11.4) // 1.2) % 4]
    if t < 27.0:
        return (43, 46, 50) if t < 23.4 else (45, 49, 52, 55)
    if t < 31.8:
        return (45, 49, 52, 55)
    return (50, 54, 57, 62)


def attack_pulse(t, at, root, gain):
    age = t - at
    if age < 0.0 or age > 1.5:
        return 0.0
    return math.sin(TAU * hz(root) * age * (1.0 + 0.4 * math.exp(-age * 14.0))) * math.exp(-age * 4.5) * gain


def write_score(path):
    """Render a deterministic stereo score with no third-party Python package."""
    block = 4096
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(SR)
        for start in range(0, N, block):
            frames = array("h")
            for i in range(start, min(start + block, N)):
                t = i / SR
                notes = chord_at(t)
                pad = sum(math.sin(TAU * hz(note) * t) for note in notes) / max(1, len(notes))
                bass = math.sin(TAU * hz(notes[0] - 12) * t) * 0.42

                # Sparse clocked ticks after the exploit is exposed.
                beat = 0.6
                phase = (t - 11.4) % beat
                tick = math.sin(TAU * hz(notes[0] + 12) * phase) * math.exp(-phase * 22.0) * (0.06 if t < 20.4 else 0.09)

                # A restrained ignition shimmer, graph tension, and the resolution chord.
                shimmer = 0.0
                if 0.8 < t < 4.2:
                    u = min(1.0, max(0.0, (t - 0.8) / 2.7))
                    shimmer = (math.sin(TAU * hz(86) * t) + 0.7 * math.sin(TAU * hz(93) * t)) * u * u * 0.035
                tension = 0.0
                if 20.4 < t < 27.0:
                    tension = math.sin(TAU * 2.0 * t) * 0.025
                if t >= 31.8:
                    tension += math.sin(TAU * hz(74) * t) * min(1.0, (t - 31.8) / 1.2) * 0.05

                impacts = sum(
                    attack_pulse(t, at, midi, gain)
                    for at, midi, gain in (
                        (10.8, 38, 0.12), (18.05, 38, 0.18), (24.25, 39, 0.10),
                        (28.95, 38, 0.15), (30.2, 38, 0.14), (31.8, 50, 0.20),
                    )
                )
                fade_in = min(1.0, t / 0.8)
                fade_out = min(1.0, max(0.0, (DUR - t) / 1.4))
                sample = (pad * 0.17 + bass * 0.12 + tick + shimmer + tension + impacts) * fade_in * fade_out
                left = max(-0.96, min(0.96, sample * 0.92))
                right = max(-0.96, min(0.96, sample * 0.84 + math.sin(TAU * hz(notes[-1]) * t) * 0.008))
                frames.append(int(left * 32767))
                frames.append(int(right * 32767))
            out.writeframes(frames.tobytes())


def mix_sfx(score, output):
    events = [
        (SFX / "click_003.ogg", 4.85, 0.28),
        (SFX / "drop_001.ogg", 10.85, 0.22),
        (SFX / "impactBell_heavy_000.ogg", 18.05, 0.16),
        (SFX / "impactGlass_medium_000.ogg", 28.95, 0.24),
        (SFX / "impactBell_heavy_003.ogg", 31.8, 0.18),
    ]
    missing = [str(path) for path, _, _ in events if not path.exists()]
    if missing:
        raise FileNotFoundError("missing SFX: " + ", ".join(missing))

    inputs = ["-i", str(score)]
    filters = []
    mix_labels = ["[0:a]"]
    for index, (path, at, gain) in enumerate(events, 1):
        inputs += ["-i", str(path)]
        delay = int(at * 1000)
        label = f"s{index}"
        filters.append(f"[{index}:a]adelay={delay}|{delay},volume={gain}[{label}]")
        mix_labels.append(f"[{label}]")
    filters.append("".join(mix_labels) + f"amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0,aresample={SR},loudnorm=I=-14:TP=-1.5:LRA=7[a]")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
           "-filter_complex", ";".join(filters), "-map", "[a]", "-t", str(DUR),
           "-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2", str(output)]
    subprocess.run(cmd, check=True)
    print("ok soundtrack.wav duration=40.8s sfx=5")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="epimetheus-v3-audio-") as temp:
        score = Path(temp) / "score.wav"
        write_score(score)
        mix_sfx(score, ROOT / "soundtrack.wav")
