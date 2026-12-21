"""Reviewed r157 PCM fixture models; standard library only, no DLL or audio I/O.

The exact r157 observed PCM and RIFF hashes independently anchor both models.
This is not a general one-LSB tolerance or a model of arbitrary recordings.
"""
from __future__ import annotations

import hashlib
import math
import struct

# Original/candidate pairs (PCM digest, full canonical WAV digest), independently
# observed in GitHub Actions run 50795648986 and retained in r157 evidence.
GOLDEN = {
    "silence": (
        ("ad7facb2586fc6e966c004d7d1d16b024f5805ff7cb47c7a85dabd8b48892ca7",
         "5463fcecbaa6a887d2c0ba76b0f93396a42af8f5da96195db08ce7e193739b6b"),
        ("ad7facb2586fc6e966c004d7d1d16b024f5805ff7cb47c7a85dabd8b48892ca7",
         "5463fcecbaa6a887d2c0ba76b0f93396a42af8f5da96195db08ce7e193739b6b"),
    ),
    "pcm_boundary": (
        ("4017b149efbbb7bb5678a0bb52ca3299d9633ade9f24a65b38a71a4992643bb8",
         "95fd7a68197cb81e6a0bc59cfcecb03eec5c3a7b43224db98cc8563f00cbe00c"),
        ("6c5692089359794089ed5687c6b3b9d4c4f301f134b6121f6dd8d48a42767ca7",
         "23dbf45a97b15b378732571f9669db255bd0a570b115e6d06fad2bd86c9cbfa4"),
    ),
    "tone": (
        ("d2900463d8a22d4d79c4eb0458c364c965c98e4999a43ad44281a9d5d67ebdbc",
         "3558b00e8ed88e89d5fe8e8616ed0065a911cb4d431595df8c0156f3cf80a5d6"),
        ("38f8b8f570c51d90e3fe7411d1d7f253a6d7bf3d3bf9283ab60192c9a2c79073",
         "4ce8722b009fe5c623f335f955d4616808c3237f02185f46fce610eaa3102689"),
    ),
}


def float32(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


def historical_pcm(value: float) -> int:
    # Historical clipped float32 scaling into int32, then the upper 16 bits.
    scaled = round(float32(float32(value) * (1 << 31)))
    return min(max(scaled, -(1 << 31)), (1 << 31) - 1) >> 16


def nearest_pcm(value: float) -> int:
    # Candidate PCM implementation after upstream d8c58eeeec106e2fbd590ae4a65cea55b5fcb806.
    # Python round implements nearest/ties-even, matching the reviewed fixture evidence.
    scaled = round(float32(float32(value) * 32768))
    return min(max(scaled, -32768), 32767)


def summarize_model(samples: list[int], rate: int) -> dict:
    pcm = struct.pack(f"<{len(samples)}h", *samples)
    # Construct the exact canonical PCM WAVE header independently of SoundFile
    # and Python's wave writer; not merely the payload digest.
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + len(pcm), b"WAVE", b"fmt ", 16, 1, 1,
        rate, rate * 2, 2, 16, b"data", len(pcm),
    )
    return {
        "channels": 1, "sample_width": 2, "sample_rate": rate, "frames": len(samples),
        "pcm_bytes": len(pcm), "pcm_sha256": hashlib.sha256(pcm).hexdigest(),
        "container_bytes": len(header) + len(pcm),
        "container_sha256": hashlib.sha256(header + pcm).hexdigest(),
    }


def reviewed_pcm_reference() -> dict:
    """Reconstruct only the three pinned fixtures, fail closed on golden drift."""
    fixtures = {
        "silence": ([0.0] * 2048, 44100),
        "pcm_boundary": ([-1, -32767/32768, -.5, -1/32768, -1/65536, 0,
                          1/65536, 1/32768, .5, 32767/32768, 1], 22050),
        "tone": ([float32(.18 * math.sin(2 * math.pi * 220 * (i / 44100)))
                  for i in range(88200)], 44100),
    }
    result = {}
    for name, (samples, rate) in fixtures.items():
        historical = [historical_pcm(value) for value in samples]
        nearest = [nearest_pcm(value) for value in samples]
        original, candidate = summarize_model(historical, rate), summarize_model(nearest, rate)
        actual = tuple((item["pcm_sha256"], item["container_sha256"])
                       for item in (original, candidate))
        if actual != GOLDEN[name]:
            raise RuntimeError(f"Reviewed fixture reconstruction differs from r157 hashes: {name}")
        delta = [b - a for a, b in zip(historical, nearest)]
        if any(value not in (0, 1) for value in delta):
            raise RuntimeError(f"Unreviewed PCM delta for {name}")
        result[name] = {
            "baseline": original, "candidate": candidate,
            "changed_samples": sum(value != 0 for value in delta),
            "min_delta_lsb": min(delta), "max_delta_lsb": max(delta),
        }
    return result
