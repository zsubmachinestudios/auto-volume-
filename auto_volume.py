#!/usr/bin/env python3
"""Auto volume: louder when the room gets noisy, quieter when it calms down.

pip install numpy sounddevice            (Windows also: pip install pycaw)

USE HEADPHONES. With speakers the mic hears your music and the volume chases itself.
Set your favourite volume, start the script, stay at normal noise for 4 seconds.
Changing the volume yourself at any time teaches it a new preference.
"""
import argparse
import math
import re
import subprocess
import sys
from collections import deque

import numpy as np
import sounddevice as sd

RATE = 16000
BLOCK = 1600                      # 100 ms


class Windows:
    def __init__(self):
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        dev = AudioUtilities.GetSpeakers()
        if hasattr(dev, "EndpointVolume"):            # newer pycaw
            self.v = dev.EndpointVolume
        else:                                         # older pycaw
            from ctypes import POINTER, cast
            from comtypes import CLSCTX_ALL
            raw = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            self.v = cast(raw, POINTER(IAudioEndpointVolume))
        self.lo, self.hi, _ = self.v.GetVolumeRange()

    def get(self):
        return self.v.GetMasterVolumeLevelScalar() * 100

    def set(self, pct):
        self.v.SetMasterVolumeLevelScalar(pct / 100, None)

    def to_db(self, pct):         # read Windows' own volume curve
        old = self.get()
        self.set(pct)
        db = self.v.GetMasterVolumeLevel()
        self.set(old)
        return db

    def shift(self, pct, gain_db):
        db = min(max(self.to_db(pct) + gain_db, self.lo), self.hi)
        old = self.get()
        self.v.SetMasterVolumeLevel(db, None)
        new = self.get()
        self.set(old)
        return new


class CubicCurve:
    def shift(self, pct, gain_db):    # dB = 60*log10(pct/100)
        return min(pct * 10 ** (gain_db / 60), 100)


class Linux(CubicCurve):
    def get(self):
        out = subprocess.check_output(
            ["pactl", "get-sink-volume", "@DEFAULT_SINK@"], text=True)
        return float(re.search(r"(\d+)%", out).group(1))

    def set(self, pct):
        subprocess.run(
            ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{round(pct)}%"], check=True)


class Mac(CubicCurve):
    def get(self):
        return float(subprocess.check_output(
            ["osascript", "-e", "output volume of (get volume settings)"], text=True))

    def set(self, pct):
        subprocess.run(
            ["osascript", "-e", f"set volume output volume {round(pct)}"], check=True)


def level_db(stream):
    data, _ = stream.read(BLOCK)          # sleeps until audio is ready: ~0 CPU
    x = data[:, 0]
    x = x - x.mean()                      # remove mic DC offset
    return 10 * math.log10(float(np.dot(x, x)) / x.size + 1e-12)


def floor_db(window):
    # 30th percentile ignores claps, coughs, door slams and short speech
    return float(np.percentile(window, 30))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strength", type=float, default=0.9,
                    help="dB of volume added per dB of extra noise")
    ap.add_argument("--max-boost", type=float, default=200, help="dB")
    ap.add_argument("--max-volume", type=float, default=100, help="percent")
    ap.add_argument("--mic", type=int, help="input device number")
    ap.add_argument("--list", action="store_true", help="list audio devices")
    a = ap.parse_args()
    if a.list:
        print(sd.query_devices())
        return

    vol = {"win32": Windows, "darwin": Mac}.get(sys.platform, Linux)()
    window = deque(maxlen=5)              # last 0.5 seconds

    with sd.InputStream(samplerate=RATE, channels=1, blocksize=BLOCK,
                        device=a.mic, dtype="float32") as mic:
        print("Calibrating, keep it normal...")
        window.extend(level_db(mic) for _ in range(40))
        base_noise = smooth = floor_db(window)
        base_vol = last_set = vol.get()
        print(f"Learned: you like {base_vol:.0f}% at {base_noise:.1f} dB. Ctrl+C to stop.")

        tick = 0
        try:
            while True:
                window.append(level_db(mic))
                tick += 1
                if tick % 5:              # decide twice a second
                    continue

                noise = floor_db(window)
                now = vol.get()
                if abs(now - last_set) > 1.5:      # you touched the volume
                    base_vol = last_set = now
                    base_noise = smooth = noise
                    print(f"\nNew preference: {now:.0f}% at {noise:.1f} dB")
                    continue

                # Track noise changes quickly in either direction.
                smooth += 0.8 * (noise - smooth)
                diff = smooth - base_noise
                diff = math.copysign(max(abs(diff) - 2, 0), diff)   # 2 dB dead zone
                gain = min(max(diff * a.strength, -6), a.max_boost)

                target = vol.shift(base_vol, gain)
                target = min(target, max(a.max_volume, base_vol))
                step = min(max(target - now, -10), 10)
                if abs(step) >= 1:
                    vol.set(now + step)
                    last_set = vol.get()
                print(f"\rnoise {smooth:6.1f} dB | volume {last_set:3.0f}%   ",
                      end="", flush=True)
        except KeyboardInterrupt:
            vol.set(base_vol)
            print(f"\nRestored {base_vol:.0f}%")


if __name__ == "__main__":
    main()
