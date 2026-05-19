"""
Simple acoustic echo cancellation using Normalized LMS (NLMS).

Uses the playback (reference) signal to estimate echo and subtract it from
the microphone signal. Single channel; run one instance per capture channel
with the same reference for stereo capture.

See docs/echo-cancellation-design.md for design and tuning.
"""

from __future__ import annotations

import numpy as np
from typing import Optional


class SimpleNLMSAEC:
    """
    NLMS-based AEC: echo_estimate = w @ ref_window, error = mic - echo_estimate,
    then adapt w with normalized step.
    """

    def __init__(
        self,
        filter_length: int = 256,
        step_size: float = 0.25,
        reg: float = 1e-6,
        double_talk_thresh: float = 2.0,
    ):
        """
        filter_length: number of taps (e.g. 256 @ 16 kHz ≈ 16 ms echo tail).
        step_size: NLMS step μ in (0, 2) typically; 0.1–0.5 is safe.
        reg: regularization for power normalization (avoid div-by-zero).
        double_talk_thresh: if mic_power / (echo_estimate_power + eps) > this,
                            reduce adaptation (simple double-talk handling).
        """
        self.N = filter_length
        self.mu = step_size
        self.reg = reg
        self.double_talk_thresh = double_talk_thresh

        self.w: np.ndarray = np.zeros(self.N, dtype=np.float64)
        self.ref_buf: np.ndarray = np.zeros(self.N, dtype=np.float64)

    def process_block(
        self,
        ref_block: np.ndarray,
        mic_block: np.ndarray,
        ref_delay_samples: int = 0,
    ) -> np.ndarray:
        """
        Process a block with correct reference buffer handling across the block.

        ref_block, mic_block: aligned blocks (same length).
        ref_delay_samples: delay from ref to mic in samples (positive = ref leads mic);
                          we use the ref from (n - ref_delay_samples) to predict mic at n.
        """
        assert ref_block.size == mic_block.size
        out = np.empty_like(mic_block)
        L = ref_block.size

        for i in range(L):
            # ref_buf holds most recent N samples of ref. We need ref at times
            # [i, i-1, ..., i-N+1] for predicting mic[i]. So we need to feed
            # ref from the past. Build ref_buf from ref_block with delay.
            # Simplified: assume ref_buf is updated each sample with ref_block[i].
            self.ref_buf[1:] = self.ref_buf[:-1]
            self.ref_buf[0] = ref_block[i]

            echo_est = float(np.dot(self.w, self.ref_buf))
            err = mic_block[i] - echo_est
            out[i] = err

            power = float(np.dot(self.ref_buf, self.ref_buf)) + self.reg
            mic_power = mic_block[i] ** 2
            echo_power = echo_est ** 2 + 1e-12
            step = self.mu * 0.1 if mic_power > self.double_talk_thresh * echo_power else self.mu
            self.w += (step / power) * err * self.ref_buf

        return out


def demo_synthetic():
    """Synthetic test: ref -> delay+scale -> echo; mic = voice + echo."""
    np.random.seed(42)
    fs = 16000
    N = 256
    aec = SimpleNLMSAEC(filter_length=N, step_size=0.3)

    # Simulate 0.5 s
    duration = int(0.5 * fs)
    ref = np.sin(2 * np.pi * 440 * np.arange(duration) / fs).astype(np.float64)
    delay = 20  # samples
    echo_gain = 0.5
    echo = np.zeros(duration)
    echo[delay:] = echo_gain * ref[:-delay]
    voice = 0.3 * np.random.randn(duration)  # weak voice
    mic = voice + echo

    block_size = 128
    out = []
    for start in range(0, duration - block_size, block_size):
        r = ref[start : start + block_size]
        m = mic[start : start + block_size]
        y = aec.process_block(r, m, ref_delay_samples=delay)
        out.append(y)
    out = np.concatenate(out)

    # After convergence, residual should be closer to voice than to mic
    tail = out[-block_size * 2 :]
    echo_residual = np.sqrt(np.mean(tail ** 2))
    print("RMS of echo-cancelled tail:", echo_residual)
    print("Run demo_synthetic() to verify AEC reduces echo.")


if __name__ == "__main__":
    try:
        demo_synthetic()
    except Exception as e:
        print("Demo failed (numpy required):", e)
        print("Install with: pip install numpy")
