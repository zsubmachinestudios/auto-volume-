# AutoVolume 🎧📈

A lightweight, cross-platform Python script that dynamically adjusts your system volume in real time based on ambient room noise—keeping your music consistent whether you're in a quiet room or a noisy café.

---

## 💡 The Idea & How It Works

Normally, when background noise suddenly rises (fans, traffic, chatter), you have to manually reach for the volume keys, and then turn it back down when things get quiet again.

**AutoVolume** solves this automatically by establishing your personal comfort baseline:
1. **4-Second Calibration:** On startup, it records your current system volume (e.g., `60%`) alongside the current ambient noise floor in your room. This teaches the script: *"The user likes 60% volume at this noise level."*
2. **Dynamic Scaling:** After a **2 dB dead zone** (to ignore tiny micro-fluctuations), it boosts your volume by **0.5 dB for every 1 dB** increase in ambient noise.
3. **Smooth Auto-Return:** When the environment quiets down again, it gently eases the volume back to your baseline.
4. **Ultra-Lightweight:** Processes 100 ms audio chunks and sleeps between intervals, keeping CPU usage near zero.

---

## ✨ Features

* **Cross-Platform:** Works out of the box on **Windows, Linux, and macOS**.
* **Smart Baseline Calibration:** Adapts to whatever volume and environment you start in—no manual thresholds required.
* **Built-In Ear Protection:** Boost is capped at **+10 dB**, and maximum volume is hard-capped at **85%** (or your starting volume, if higher) to prevent sudden loud spikes from hurting your ears.
* **Customizable Sensitivity:** Easily tune how aggressively the volume reacts using `--strength`.

---

## 🚀 Quick Start & Installation

### 1. Install Dependencies

**Windows:**
```bash
pip install numpy sounddevice pycaw
```

**Linux / macOS:**
```bash
pip install numpy sounddevice
```

### 2. Run the Script

```bash
python auto_volume.py
```

*(Keep your room at its normal baseline noise level for the first 4 seconds while it calibrates.)*

---

## 🎛️ Usage & Tuning Flags

### Select a Specific Microphone (Recommended for Bluetooth)
If you use Bluetooth headphones, Windows/macOS may switch your headphones into low-quality "Hands-Free / Call Mode" if the script opens the headset's built-in mic. Instead, tell the script to listen through your **laptop's built-in microphone**:

1. List all available audio input devices:
```bash
python auto_volume.py --list
```

2. Run the script using your laptop mic's device index `N`:
```bash
python auto_volume.py --mic N
```

### Adjust Boost Sensitivity (`--strength`)
The default boost ratio is `0.5` (0.5 dB volume boost per 1 dB of extra room noise). You can customize how aggressive it feels:

* **More aggressive boost** (e.g., noisy commute or loud fan):
```bash
python auto_volume.py --strength 0.7
```

* **Subtler boost** (e.g., quiet office or late-night listening):
```bash
python auto_volume.py --strength 0.3
```

---

## ⚠️ Important Tips for Best Results

* **🎧 Use Headphones:** Do not use this with external speakers. On speakers, your microphone will hear your own music, assume the room got louder, and enter a feedback loop that boosts volume up to the safety cap. *(Preventing this requires acoustic echo cancellation.)*
* **🎙️ Disable Mic "Enhancements" / Auto-Gain:** In your OS sound settings, turn off automatic gain control (AGC) or noise suppression on the mic you select—otherwise, Windows/macOS will artificially flatten the room noise changes the script is trying to measure.
* **📱 Platform Note:** Designed for desktop OSes (**Windows, Linux, macOS**). It will not run natively on Android without a platform-specific audio volume backend.
