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
    speaker: str | None = None
    translation: str | None = None

    @property
    def display_text(self) -> str:
        lines = []
        if self.speaker:
            lines.append(f"{self.speaker}: {self.text}")
        else:
            lines.append(self.text)
        if self.translation:
            lines.append(self.translation)
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return asdict(self)


_SPEAKER_RE = re.compile(r"^([A-Za-z\u0900-\u097F][\w \u0900-\u097F]{0,24}):\s+(.+)$")


def parse_script_lines(text: str) -> list[tuple[str | None, str, str | None]]:
    """Parse script lines: optional 'Speaker: Hindi || English translation'."""
    out = []
    for raw in text.splitlines():
        line = clean_text(raw)
        if not line:
            continue
        translation = None
        if "||" in line:
            line, translation = [x.strip() for x in line.split("||", 1)]
        speaker = None
        m = _SPEAKER_RE.match(line)
        # Avoid treating times/URLs as speakers: name must contain a letter
        # and the rest must not start with //
        if m and not m.group(2).startswith("//"):
            speaker, line = m.group(1).strip(), m.group(2).strip()
        out.append((speaker, line, translation or None))
    return out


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
    # Reading time: long words / Devanagari need a little more screen time.
    seconds = max(seconds, len(text) / 17.0)
    # Natural pause after sentence-ending punctuation.
    if text.rstrip().endswith(("।", ".", "!", "?")):
        seconds += 0.25
    elif text.rstrip().endswith((",", ";", ":")):
        seconds += 0.12
    return round(min(max(seconds, min_seconds), max_seconds), 3)


def build_captions(text: str, max_chars: int = 32, max_words: int = 7,
                   words_per_minute: float = 130.0, gap: float = 0.08,
                   start_at: float = 0.0) -> list[Caption]:
    """Turn a plain script into timed captions, back to back."""
    captions: list[Caption] = []
    clock = float(start_at)
    lines = parse_script_lines(text)
    if not lines:
        lines = [(None, text, None)]
    for speaker, line, translation in lines:
        chunks: list[str] = []
        for sentence in split_sentences(line):
            chunks.extend(wrap_sentence(sentence, max_chars=max_chars, max_words=max_words))
        trans_chunks: list[str] = []
        if translation:
            for sentence in split_sentences(translation):
                trans_chunks.extend(wrap_sentence(sentence, max_chars=max_chars + 8, max_words=max_words + 2))
        for i, chunk in enumerate(chunks):
            duration = estimate_duration(chunk, words_per_minute=words_per_minute)
            tr = None
            if trans_chunks:
                # Spread translation chunks across Hindi chunks.
                if i < len(trans_chunks):
                    tr = trans_chunks[i]
                    if i == len(chunks) - 1 and len(trans_chunks) > len(chunks):
                        tr = " ".join(trans_chunks[i:])
            captions.append(Caption(len(captions) + 1, round(clock, 3),
                                    round(clock + duration, 3), chunk,
                                    speaker=speaker, translation=tr))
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
                                    round(chunk_end, 3), chunk,
                                    speaker=seg.get("speaker") or None,
                                    translation=(seg.get("translation") if i == 0 else None)))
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
        f"{c.index}\n{_timestamp(c.start, ',')} --> {_timestamp(c.end, ',')}\n{c.display_text}"
        for c in captions
    ]
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def to_vtt(captions: list[Caption]) -> str:
    blocks = [
        f"{_timestamp(c.start, '.')} --> {_timestamp(c.end, '.')}\n{c.display_text}"
        for c in captions
    ]
    return "WEBVTT\n\n" + "\n\n".join(blocks) + ("\n" if blocks else "")


def to_json(captions: list[Caption]) -> str:
    return json.dumps([c.to_dict() for c in captions], ensure_ascii=False, indent=2) + "\n"
