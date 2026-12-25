"""Core caption-building logic for Hindi / Roman Hindi video scripts.

Pure standard library. No network, no API keys, works offline — made for
creators who shoot short vertical videos (Reels / Shorts) and need clean,
readable captions from a plain-text script.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict

_SENTENCE_END = re.compile(r"(?<=[।.!?])\s+")
_WHITESPACE = re.compile(r"\s+")


@dataclass
class Caption:
    index: int
    start: float  # seconds
    end: float    # seconds
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


def clean_text(text: str) -> str:
    """Collapse whitespace and strip stray control characters."""
    text = "".join(ch for ch in text if ch == "\n" or not (ord(ch) < 32))
    return _WHITESPACE.sub(" ", text).strip()


def split_sentences(text: str) -> list[str]:
    text = clean_text(text.replace("\n", " "))
    if not text:
        return []
    parts = [p.strip() for p in _SENTENCE_END.split(text)]
    return [p for p in parts if p]


def wrap_sentence(sentence: str, max_chars: int = 32, max_words: int = 7) -> list[str]:
    """Split one sentence into short on-screen chunks.

    Vertical video captions read best at roughly 28-36 characters and
    5-8 words per screen. A single word longer than ``max_chars`` is kept
    whole rather than broken mid-word (important for Devanagari words).
    """
    if max_chars < 8:
        raise ValueError("max_chars must be at least 8")
    if max_words < 1:
        raise ValueError("max_words must be at least 1")
    words = sentence.split()
    chunks: list[str] = []
    current: list[str] = []
    for word in words:
        candidate = " ".join(current + [word])
        if current and (len(candidate) > max_chars or len(current) >= max_words):
            chunks.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        chunks.append(" ".join(current))
    return chunks


def estimate_duration(text: str, words_per_minute: float = 130.0,
                      min_seconds: float = 1.2, max_seconds: float = 6.0) -> float:
    """Estimate how long a caption should stay on screen.

    130 wpm is a comfortable Hindi narration pace for short videos.
    Very short lines still get ``min_seconds`` so viewers can read them.
    """
    if words_per_minute <= 0:
        raise ValueError("words_per_minute must be positive")
    words = max(1, len(text.split()))
    seconds = words / words_per_minute * 60.0
    return round(min(max(seconds, min_seconds), max_seconds), 3)


def build_captions(text: str, max_chars: int = 32, max_words: int = 7,
                   words_per_minute: float = 130.0, gap: float = 0.08,
                   start_at: float = 0.0) -> list[Caption]:
    """Turn a plain script into timed captions, back to back."""
    captions: list[Caption] = []
    clock = float(start_at)
    for sentence in split_sentences(text):
        for chunk in wrap_sentence(sentence, max_chars=max_chars, max_words=max_words):
            duration = estimate_duration(chunk, words_per_minute=words_per_minute)
            captions.append(Caption(len(captions) + 1, round(clock, 3),
                                    round(clock + duration, 3), chunk))
            clock += duration + gap
    return captions


def captions_from_segments(segments: list[dict], max_chars: int = 32,
                           max_words: int = 7) -> list[Caption]:
    """Re-wrap transcription segments (e.g. faster-whisper JSON output).

    Each segment needs ``start``, ``end`` and ``text``. Long segments are
    split into readable chunks and the segment's time is shared between
    chunks in proportion to their word counts.
    """
    captions: list[Caption] = []
    for seg in segments:
        text = clean_text(str(seg.get("text", "")))
        if not text:
            continue
        start, end = float(seg["start"]), float(seg["end"])
        if end <= start:
            end = start + estimate_duration(text)
        chunks: list[str] = []
        for sentence in split_sentences(text):
            chunks.extend(wrap_sentence(sentence, max_chars=max_chars, max_words=max_words))
        if not chunks:
            chunks = [text]
        total_words = sum(len(c.split()) for c in chunks) or 1
        clock = start
        for i, chunk in enumerate(chunks):
            share = (end - start) * (len(chunk.split()) / total_words)
            chunk_end = end if i == len(chunks) - 1 else round(clock + share, 3)
            captions.append(Caption(len(captions) + 1, round(clock, 3),
                                    round(chunk_end, 3), chunk))
            clock = chunk_end
    return captions


def _timestamp(seconds: float, separator: str) -> str:
    if seconds < 0:
        raise ValueError("timestamp cannot be negative")
    total_ms = int(round(seconds * 1000))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{separator}{ms:03d}"


def to_srt(captions: list[Caption]) -> str:
    blocks = [
        f"{c.index}\n{_timestamp(c.start, ',')} --> {_timestamp(c.end, ',')}\n{c.text}"
        for c in captions
    ]
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def to_vtt(captions: list[Caption]) -> str:
    blocks = [
        f"{_timestamp(c.start, '.')} --> {_timestamp(c.end, '.')}\n{c.text}"
        for c in captions
    ]
    return "WEBVTT\n\n" + "\n\n".join(blocks) + ("\n" if blocks else "")


def to_json(captions: list[Caption]) -> str:
    return json.dumps([c.to_dict() for c in captions], ensure_ascii=False, indent=2) + "\n"
