"""Build the full-length v14 stereo mix using the original song and Portal 2 samples."""

import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from wyg_paths import ASSETS, FFMPEG as FF, ROOT

import argparse
import math
from pathlib import Path
import runpy
import subprocess
import wave

import numpy as np



SAMPLE_RATE = 48_000
SONG = "Aperture Science Psychoacoustics Laboratory - Want You Gone.flac"
SONG_SOURCE_IN = 0.0103
SONG_GAIN = -2.5
DOOR = "sfx/door_metal_medium_close1.wav"


def gain(db):
    return 10 ** (db / 20)


def peak_db(samples):
    return 20 * math.log10(float(np.max(np.abs(samples))))


def decode(ffmpeg, path, *, source_in=0, filters=None):
    cmd = [str(ffmpeg), "-v", "error", "-ss", str(source_in), "-i", str(path), "-map", "0:a:0"]
    if filters:
        cmd += ["-af", filters]
    cmd += ["-ar", str(SAMPLE_RATE), "-ac", "2", "-f", "f32le", "pipe:1"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).copy()


def fade_edges(clip, *, attack, release):
    n_in, n_out = (round(t * SAMPLE_RATE) for t in (attack, release))
    clip[:n_in] *= np.linspace(0, 1, n_in, dtype=np.float32)[:, None]
    clip[-n_out:] *= np.linspace(1, 0, n_out, dtype=np.float32)[:, None]


def mix_audio(out, *, root=ROOT):
    """Write one 48 kHz stereo PCM WAV and return the measured mix settings."""
    root = Path(root).resolve()
    out = Path(out)
    if not out.is_absolute() or out.suffix.lower() != ".wav":
        raise ValueError("--out must be an absolute .wav path")

    timebase = runpy.run_path(str(root / "blender/wyg/tb.py"))
    fps, n_frames = timebase["FPS"], timebase["N_FRAMES"]
    frame_at_beat = timebase["fr"]
    ffmpeg = FF
    assets = ASSETS / "portal2_audio"

    n_samples = round(n_frames / fps * SAMPLE_RATE)
    mix = np.zeros((n_samples, 2), dtype=np.float32)
    song = decode(ffmpeg, ASSETS / "audio" / SONG, source_in=SONG_SOURCE_IN)[:n_samples]
    mix[:len(song)] = song * gain(SONG_GAIN)
    events = []

    def place(clip, start, name, cue_frame):
        end = start + len(clip)
        if not 0 <= start < end <= n_samples:
            raise ValueError(f"{name} falls outside the mix")
        mix[start:end] += clip
        events.append((name, cue_frame, start / SAMPLE_RATE, end / SAMPLE_RATE, peak_db(clip)))

    def impact(name, beat, level, pan, cutoff, duration, *, source_in=0):
        clip = decode(ffmpeg, assets / name, source_in=source_in,
                      filters=f"highpass=f=65,lowpass=f={cutoff}")
        clip = clip[:round(duration * SAMPLE_RATE)]
        fade_edges(clip, attack=0.003, release=0.060)
        clip *= np.sqrt([1 - pan, 1 + pan])
        # The game samples can contain a latch or lead-in before the dominant impact.
        transient = int(np.argmax(np.max(np.abs(clip), axis=1)))
        clip *= gain(level - peak_db(clip))
        frame = frame_at_beat(beat)
        place(clip, round(frame / fps * SAMPLE_RATE) - transient, name, frame)

    impact(DOOR, 220.0, -20.0, 0.0, 2100, 0.47)  # off camera behind us
    impact("sfx/metal_box_impact_hard2.wav", 224.0, -16.5, 0.25, 3000, 0.27)
    impact("sfx/metal_box_impact_soft1.wav", 224.6, -25.0, -0.10, 1900, 0.21, source_in=0.05)
    impact(DOOR, 225.0, -17.0, 0.22, 4500, 0.53)  # door visible beyond the cube

    def voice(name, start_frame, level, pan_keys, *, end_frame=None):
        clip = decode(ffmpeg, assets / name)
        start = round(start_frame / fps * SAMPLE_RATE)
        if end_frame is not None:
            clip = clip[:round(end_frame / fps * SAMPLE_RATE) - start]
        fade_edges(clip, attack=0.012, release=0.048)
        times, positions = zip(*pan_keys)
        pan = np.interp(np.arange(len(clip)) / SAMPLE_RATE, times, positions)
        clip *= np.sqrt(np.column_stack((1 - pan, 1 + pan))) * gain(level)
        place(clip, start, name, start_frame)

    # Frame indices are zero based, checked against the close passes and the wipe.
    voice("vo/space03.wav", 4422, -4.6, ((0.0, -0.30), (0.43, 0.0), (0.75, -0.13)))
    voice("vo/space10.wav", 4515, -7.0, ((0.0, -0.38), (0.31, 0.0), (0.52, 0.38)), end_frame=4532)

    peak = peak_db(mix)
    if peak >= 0:
        raise ValueError(f"Mix exceeds PCM headroom ({peak:.2f} dBFS)")
    pcm = np.rint(mix * 32767).astype("<i2")
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as wav:
        wav.setparams((2, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        wav.writeframes(pcm.tobytes())
    return {"duration": n_samples / SAMPLE_RATE, "peak_dbfs": peak, "events": events}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    result = mix_audio(args.out, root=args.root)
    for name, frame, start, end, level in result["events"]:
        print(f"{name} | frame {frame:g} | {start:.4f}-{end:.4f} s | {level:.2f} dBFS peak")
    print(f'{result["duration"]:.3f} s | 48 kHz stereo PCM | {result["peak_dbfs"]:.2f} dBFS peak')
