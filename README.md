# AcoustiCloak

**Real-time acoustic side-channel scrambler and voice-clone defense for live calls.**

AcoustiCloak sits between your microphone and your call app (Zoom, Discord, Meet, Teams). Every 10.67 ms it looks at
the audio and acts on it, instead of just showing a warning:

* **Stops keystroke eavesdropping.** A 1D-CNN spots key clicks in the 1.2-8.5 kHz band. A vocal-fundamental guard
  keeps it away from your voice. When a click is found, the engine cancels part of it with a phase-inverted copy and
  hides the rest under a Hilbert-envelope-shaped masking burst, so an AI that listens to your typing hears a corrupted click.
* **Flags synthetic voices and coercion.** A DSP detector scores voices that are "too clean and too steady", and an
  on-device NLP parser scores transcripts for scam pressure (urgency, fake authority, OTP and payment requests,
  remote-access requests, including common Indian vishing scripts). When the synthetic-voice defense is on, it
  applies a formant notch and sub-frame micro-jitter to the incoming stream.
* **Runs as a virtual microphone.** Audio goes through VB-CABLE, so your call app receives the protected signal with no speaker echo.
* **Has a local web control center.** Live spectrum (input vs. protected output), tuning sliders and a pressure checker,
  served from `127.0.0.1` with no external dependencies.

Everything runs on the CPU, offline. Nothing leaves your computer.

## Quick start

Requires Python 3.10+ (tested on 3.12). Works on Windows, macOS and Linux for the dashboard, demos, tests and benchmarks.
Live call protection through a virtual microphone is set up for Windows + VB-CABLE.

**Windows, one click:** double-click `setup_windows.bat`.

**Manual:**
```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```
(macOS/Linux: `python3 -m venv venv && venv/bin/pip install -r requirements.txt`, then use `venv/bin/python`.)

### 1. Try it with no microphone
```powershell
.\venv\Scripts\python.exe run_dashboard.py          # opens http://127.0.0.1:8000
.\venv\Scripts\python.exe run_engine.py --demo      # synthetic typing during a call
.\venv\Scripts\python.exe run_engine.py --demo-clone  # synthetic cloned voice
```
In the dashboard pick a **Demo** source and press **Start**.

### 2. Protect a real call
1. Install VB-CABLE and restore your default devices: [docs/VBCABLE_SETUP.md](docs/VBCABLE_SETUP.md).
2. Check your mic: `python scripts/check_mic.py`
3. Start the engine: `python run_engine.py` (or use the dashboard, source **Virtual microphone**).
4. In Discord / Zoom / Meet choose **CABLE Output (VB-Audio Virtual Cable)** as the microphone.

Use `python run_engine.py --list` to see device numbers and `--in-dev X --out-dev Y` to choose them yourself.
Use `--monitor` to hear the processed mic in your headphones (wear headphones to avoid feedback).

### 3. Personalise the model (18 seconds)
```powershell
.\venv\Scripts\python.exe scripts\train_cnn.py
```
You record 8 s of speech and 10 s of typing. The new model replaces `models/acoustic_cnn.pt` (the old one is kept as `.pt.bak`).
`python scripts/train_cnn.py --synthetic` rebuilds the no-microphone baseline.

## Results

The repo ships the exact numbers its own code produces.

**Author's live microphone run (v2 prototype, laptop mic, two 5 s clips, one speaker):**

| Metric | Result |
|---|---|
| Mean / P99 pipeline latency | 0.294 ms / 2.058 ms (frame budget 10.67 ms) |
| Speech false-positive rate | 3.21 % |
| Speech SNR (processed vs. original) | 73.34 dB |
| Jammed-band spectral correlation | 0.170 (1.000 = unchanged) |
| Jammed-band log-spectral distance | 18.62 dB |

**Reproducible offline benchmark** (`python scripts/benchmark_ieee.py --offline`, synthetic audio, seed 2026; latency varies with your CPU):

| Metric | Result |
|---|---|
| Mean / P99 pipeline latency | about 0.3 ms / under 1 ms |
| Keystroke frame recall / precision | 87.8 % / 85.6 % |
| Speech false-positive rate | 3.95 % |
| Speech SNR | 21.35 dB (synthetic fricatives are loud enough to trigger some frames) |
| Jammed-band spectral correlation / LSD | 0.257 / 11.74 dB |
| Loudness of scrambled clicks vs. original | **+4.5 dB louder** at the default masking strength (peak 1.74x) |

**Simulated keylogger** (`python scripts/adversarial_eval.py`, 10 synthetic keys, chance = 10 %):

| Attacker | Quiet room | Typing under speech |
|---|---|---|
| Baseline (clean to clean) | 80.7 % | 69.7 % |
| Naive (trained on clean, tested on protected) | 36.3 % | 25.3 % |
| Adaptive (trained on protected audio) | 55.3 % | 25.0 % |

**Protection vs. audibility** (quiet room, `--mask-gain` sweep, full table in `results/adversarial_mask_gain_sweep.txt`):

| Masking strength | Click loudness | Naive attacker | Adaptive attacker |
|---|---|---|---|
| 2.5 (default) | +4.5 dB | 36.3 % | 55.3 % |
| 1.0 | +0.9 dB | 59.0 % | 69.3 % |
| 0.5 | 0.0 dB | 71.0 % | 76.7 % |

Figures (`results/fig1_waveform_spectrogram.png`, `results/fig2_latency_distribution.png`) and WAV demos
(`keystrokes_original.wav`, `keystrokes_scrambled.wav`, `speech_protected.wav`) are in [`results/`](results/).

## Known limitations

Read these before quoting any number or using it for a sensitive call.

* **Adaptive attackers still recover information.** The scrambler lowers attack accuracy a lot against a naive attacker, but
  an attacker trained on protected audio recovers much more in a quiet room. It reduces leakage, it does not eliminate it.
* **Stronger protection currently costs audibility.** At the default masking strength the scrambled clicks are about 4.5 dB
  *louder* than the originals, so the other side hears a burst of noise, not silence. Lower **Masking strength** in the
  dashboard (or `mask_gain` in `config.py`) to make them quieter, at the price of weaker protection (table above). "Inaudible
  masking" is not established; test it with listeners and PESQ/STOI before claiming it.
* **The bundled weights are a synthetic baseline.** They make every mode run out of the box. Your own microphone and keyboard
  sound different, so run `scripts/train_cnn.py` for real use.
* **The synthetic-voice detector is a transparent DSP heuristic, not a validated anti-spoofing model.** Its thresholds are
  tuned on the built-in generator. Do not rely on it to catch real voice clones until it is evaluated on ASVspoof.
* **The coercion parser reads text.** Connect a local speech-to-text engine to feed it live transcripts.
* **Voice defense belongs on the remote stream.** On your own microphone, a false alarm would degrade your own voice,
  so it is off by default.
* **Typing while speaking:** frames dominated by voiced speech are skipped by the vocal guard, so some clicks under loud speech are missed.
* **Bluetooth microphones** cut the key-click band. Use the laptop's built-in or a USB microphone as the input.
* PESQ/STOI scoring and a real-keystroke-dataset evaluation are not included yet (see the patent/IEEE notes).

## Repository structure

```
AcoustiCloak/
├── acousticloak/              Core 4-layer Python package
│   ├── config.py              Constants and tunable EngineParams (validated, clamped)
│   ├── dsp.py                 Layer 2: band-pass, FFT, vocal guard, synthetic-voice detector
│   ├── model.py               Layer 3A: 1D-CNN, training, weight loading
│   ├── nlp_guard.py           Layer 3B: coercion / vishing parser
│   ├── scrambler.py           Layer 4: key scrambler, formant notch + micro-jitter
│   ├── audio_io.py            Layer 1: device discovery, VB-CABLE pairing
│   ├── engine.py              Thread-safe engine: live, monitor and demo modes
│   └── synth.py               Synthetic speech, key clicks, noise (demo, tests, baseline model)
├── web/
│   ├── server.py              Stdlib HTTP + Server-Sent Events API (127.0.0.1 only)
│   └── static/index.html      Control center UI
├── scripts/
│   ├── check_mic.py           Mic and VB-CABLE diagnostic
│   ├── train_cnn.py           Live 18 s calibration or --synthetic baseline
│   ├── benchmark_ieee.py      Latency, FPR, SNR, scrambling strength (live or --offline)
│   └── adversarial_eval.py    Simulated keylogger: baseline vs. naive vs. adaptive
├── models/acoustic_cnn.pt     Baseline weights (auto-retrained if the file is missing)
├── results/                   Benchmark summaries, 300-DPI figures, WAV demos
├── docs/                      ARCHITECTURE.md, VBCABLE_SETUP.md, PATENT_AND_IEEE_NOTES.md
├── tests/                     28 unit and integration tests
├── .github/workflows/ci.yml   CI (CPU-only PyTorch, no audio hardware)
├── run_dashboard.py           Launch the web control center
├── run_engine.py              Launch the CLI engine
├── setup_windows.bat          One-click Windows installer
├── requirements.txt
└── LICENSE                    MIT
```

## Command reference

| Task | Command |
|---|---|
| Dashboard | `python run_dashboard.py [--port 8001] [--no-browser]` |
| Virtual mic | `python run_engine.py [--in-dev X --out-dev Y] [--threshold 0.8] [--voice-defense]` |
| No-mic demos | `python run_engine.py --demo` or `--demo-clone` |
| List devices | `python run_engine.py --list` |
| Mic check | `python scripts/check_mic.py` |
| Train on your mic | `python scripts/train_cnn.py` |
| Live benchmark | `python scripts/benchmark_ieee.py` |
| Offline benchmark | `python scripts/benchmark_ieee.py --offline` |
| Attacker simulation | `python scripts/adversarial_eval.py [--with-speech]` |
| Tests | `python -m unittest discover -s tests -v` |

## Before you publish this repository

If you plan to file a patent, **keep the GitHub repository private until the provisional application is filed**.
A public repo, README or commit history can count as public disclosure. See
[docs/PATENT_AND_IEEE_NOTES.md](docs/PATENT_AND_IEEE_NOTES.md).

```powershell
git init
git add .
git commit -m "AcoustiCloak v1.0.0"
git branch -M main
git remote add origin https://github.com/<your-username>/AcoustiCloak.git
git push -u origin main
```
Create the GitHub repository as **Private** first.

## License

MIT License. Copyright (c) 2026 Sachin (thesachinpov).
