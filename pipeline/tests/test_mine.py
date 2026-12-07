"""Unit tests for phrase normalization and overlapping pattern matching."""

from marco_pipeline.ingest import extract_video_id
from marco_pipeline.mine import _find_pattern_hits, normalize_phrase, normalize_token


def test_normalize_uk_us_and_contractions() -> None:
    assert normalize_token("Flavour!") == "flavor"
    assert normalize_token("it's") == "its"
    assert normalize_token("It’s") == "its"
    assert normalize_phrase("Method creates flavour.") == ["method", "creates", "flavor"]


def test_extract_video_id() -> None:
    assert extract_video_id("https://www.youtube.com/watch?v=SucmIpub4tQ&t=42s") == "SucmIpub4tQ"
    assert extract_video_id("https://youtu.be/2W06fwhSYPw") == "2W06fwhSYPw"
    assert extract_video_id("hAjd2f19A4s") == "hAjd2f19A4s"


def test_longest_pattern_wins_on_overlap() -> None:
    words = [
        {"raw": "It's", "norm": "its", "start": 10.0, "end": 10.2, "prob": 0.95, "seg_idx": 0, "seg_text": "It's as simple as that.", "no_speech_prob": 0.01},
        {"raw": "as", "norm": "as", "start": 10.2, "end": 10.35, "prob": 0.95, "seg_idx": 0, "seg_text": "It's as simple as that.", "no_speech_prob": 0.01},
        {"raw": "simple", "norm": "simple", "start": 10.35, "end": 10.7, "prob": 0.96, "seg_idx": 0, "seg_text": "It's as simple as that.", "no_speech_prob": 0.01},
        {"raw": "as", "norm": "as", "start": 10.7, "end": 10.85, "prob": 0.95, "seg_idx": 0, "seg_text": "It's as simple as that.", "no_speech_prob": 0.01},
        {"raw": "that.", "norm": "that", "start": 10.85, "end": 11.2, "prob": 0.97, "seg_idx": 0, "seg_text": "It's as simple as that.", "no_speech_prob": 0.01},
    ]
    phrases = [
        {"id": "its-as-simple-as-that", "label": "It's as simple as that", "category": "Simplicity", "priority": "core", "patterns": ["it's as simple as that", "as simple as that"], "pad_before": 0.15, "pad_after": 0.8},
        {"id": "its-simple", "label": "It's simple", "category": "Simplicity", "priority": "core", "patterns": ["it's simple", "simple"], "pad_before": 0.15, "pad_after": 0.8},
    ]
    hits = _find_pattern_hits(words, phrases, "test1234567", 30.0)
    assert len(hits) == 1
    assert hits[0]["phrase_id"] == "its-as-simple-as-that"
    assert hits[0]["end"] == 12.0  # includes 0.8s Marco stare padding
