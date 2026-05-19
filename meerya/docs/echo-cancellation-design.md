# Simple Echo Cancellation Design (Meerya)

## Goal

Reduce **acoustic echo**: the speaker plays audio (music, prompts, far-end voice), and the microphones pick it up. We want to remove that echo from the mic signal so downstream processing (e.g. voice activity, ASR, or sending to far-end) sees mostly the user’s voice and ambient noise, not the device’s own playback.

## Assumptions

- **Hardware**: Pi Zero 2 W, WM8962 codec (stereo ADC + DAC), MAX9744 → speaker. Playback and capture over the same I2S link to the codec.
- **Stereo**: We have one **reference** (playback) stream and one **capture** (mic) stream. With 4 mics we may mix to stereo (e.g. L/R) and run AEC per channel using the same playback reference for both.
- **Causal reference**: We always have the playback samples in software before or at the same time as the corresponding capture; no need for a separate “reference” mic.

## High-Level Block Diagram

```
  [Playback] ──► [Speaker] ──► [Room] ──┐
       │                              │
       │ (reference)                  │ (acoustic path)
       ▼                              ▼
  [AEC] ◄──────────────────────── [Mic]
       │
       ▼
  [Mic - Echo] = cleaner signal for VAD/ASR/telephony
```

- **Reference (far-end) signal**: The samples we send to the DAC (and thus to the speaker).
- **Mic signal**: What the ADC captures (user + room + echo of playback).
- **AEC block**: Estimates echo from reference, subtracts it from mic, outputs “echo-cancelled” mic.

## Algorithm: NLMS Adaptive Filter

A simple and robust approach is **Normalized LMS (NLMS)**:

1. **Model**: Assume the echo is (approximately) the output of a **linear filter** driven by the reference:  
   `echo[n] ≈ sum_k w[k] * ref[n-k]`.
2. **Estimate**: Keep a filter **w** of length **N** (e.g. 8–32 ms at 16 kHz → 128–512 taps). Each sample, predict echo from the current reference buffer, subtract from mic to get error.
3. **Adapt**: Update **w** with the NLMS rule so that the error (echo residual) gets smaller when the user is not speaking (single-talk). Step size is normalized by reference power for stability.

**Double-talk**: When the user speaks and the speaker plays at the same time, we should slow or freeze adaptation so we don’t cancel the user’s voice. A simple heuristic: if the mic energy is much higher than the estimated echo, treat as double-talk and reduce step size or freeze **w**.

**Output**: Emit `mic - echo_estimate` (and optionally apply a small nonlinear post-process to clip remaining peaks). No need for a separate “comfort noise” injector for this simple design.

## Parameters (Tuning)

| Parameter    | Role | Suggested range |
|-------------|------|------------------|
| Filter length N | Echo tail duration (ms) × fs | e.g. 256 @ 16 kHz (~16 ms) |
| Step size μ     | Adaptation speed vs stability | 0.1–0.5 (NLMS) |
| Double-talk thresh | Mic vs echo energy ratio to freeze/slow adapt | Tune on device |

Sample rate should match the WM8962 interface (e.g. 16 kHz or 48 kHz). Longer tails need larger N and more CPU.

## Where It Runs

- **On the Pi**, in the capture path:
  - Either in the same process that does playback (so it has access to the playback buffer as reference), or
  - In a small daemon that reads reference from a shared buffer/ringbuffer and processes capture frames.

- **Data flow**:
  1. Playback thread/app writes samples to DAC (and keeps last N samples in a ringbuffer as reference).
  2. Capture thread reads ADC frames.
  3. For each capture frame, AEC reads the corresponding reference segment (with optional delay alignment if there’s a fixed DAC→ADC delay), runs NLMS, outputs echo-cancelled frame.

- **Latency**: AEC adds one block of processing delay (e.g. 4–16 ms depending on block size). Acceptable for voice.

## Implementation Options

1. **Python + NumPy**  
   Good for prototyping and tuning on the Pi. Process in chunks (e.g. 64–256 samples); use a small ringbuffer for reference. May be marginal on Pi Zero for 48 kHz stereo.

2. **C or C++**  
   Same algorithm with fixed-point or float; call from Python via pybind11 or a small subprocess, or integrate into an existing C audio pipeline. Best for low CPU and real-time.

3. **Speex DSP / WebRTC**  
   Use an existing AEC (e.g. `speexdsp` AEC, or WebRTC AEC3). Heavier but more robust; good if you need stronger performance later.

This design sticks to a **simple NLMS** so you can run it on Pi Zero and iterate (tune N, μ, double-talk) without pulling in large libraries first.

## Limitations

- **Linear echo only**: NLMS models a linear room response. Nonlinear distortion (e.g. from the speaker or amp) will leave residual echo; more advanced AEC (or a light nonlinear post-filter) can help later.
- **Stereo**: We run one AEC per capture channel, each using the same mono (or L+R downmix) reference. If playback is stereo and the two channels differ a lot, consider one reference per output channel or a stereo reference vector (more taps).
- **Latency and delay**: If the hardware has a fixed delay from DAC output to ADC input (e.g. buffer + acoustic path), we can add a fixed delay to the reference before filtering, or absorb it in the first part of **w** if N is large enough.

## Files in This Repo

- **`docs/echo-cancellation-design.md`** (this file): design and tuning notes.
- **`aec/simple_nlms_aec.py`**: minimal NLMS AEC reference implementation (Python 3, NumPy); process one channel at a time; use playback buffer as reference and mic buffer as capture.
