"""Hindi Caption Tool — readable captions for Hindi short videos."""
from .core import (
    Caption,
    build_captions,
    captions_from_segments,
    clean_text,
    estimate_duration,
    parse_script_lines,
    split_sentences,
    to_json,
    to_srt,
    to_vtt,
    wrap_sentence,
)

__version__ = "0.2.0"
__all__ = [
    "Caption", "build_captions", "captions_from_segments", "clean_text",
    "estimate_duration", "parse_script_lines", "split_sentences", "to_json", "to_srt", "to_vtt",
    "wrap_sentence", "__version__",
]
