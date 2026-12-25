"""Command line interface: hindi-captions INPUT [-o OUTPUT] [options]"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import build_captions, captions_from_segments, to_json, to_srt, to_vtt

_FORMATS = {"srt": to_srt, "vtt": to_vtt, "json": to_json}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="hindi-captions",
        description="Make readable SRT/VTT/JSON captions from a Hindi or "
                    "Roman Hindi video script (plain text), or re-wrap "
                    "transcription segments JSON (faster-whisper style).",
    )
    p.add_argument("input", help="Script .txt file, or segments .json file")
    p.add_argument("-o", "--output", help="Output file (default: stdout)")
    p.add_argument("-f", "--format", choices=sorted(_FORMATS), default="srt")
    p.add_argument("--max-chars", type=int, default=32,
                   help="Max characters per caption screen (default 32)")
    p.add_argument("--max-words", type=int, default=7,
                   help="Max words per caption screen (default 7)")
    p.add_argument("--wpm", type=float, default=130.0,
                   help="Narration pace in words per minute (default 130)")
    p.add_argument("--segments", action="store_true",
                   help="Treat input as JSON segments [{start,end,text}, ...]")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    path = Path(args.input)
    if not path.is_file():
        print(f"error: input file not found: {path}", file=sys.stderr)
        return 2
    raw = path.read_text(encoding="utf-8")
    try:
        if args.segments or path.suffix.lower() == ".json":
            data = json.loads(raw)
            segments = data["segments"] if isinstance(data, dict) else data
            captions = captions_from_segments(
                segments, max_chars=args.max_chars, max_words=args.max_words)
        else:
            captions = build_captions(
                raw, max_chars=args.max_chars, max_words=args.max_words,
                words_per_minute=args.wpm)
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: could not build captions: {exc}", file=sys.stderr)
        return 2
    if not captions:
        print("error: no caption text found in input", file=sys.stderr)
        return 2
    output = _FORMATS[args.format](captions)
    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Wrote {len(captions)} captions to {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
