from __future__ import annotations

import pytest

jarvis_desktop = pytest.importorskip("jarvis.jarvis_desktop")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "en"),
        ("", "en"),
        ("   ", "en"),
        ("pt", "pt"),
        (" PT ", "pt"),
        ("es", "es"),
    ],
)
def test_stt_language(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("JARVIS_STT_LANGUAGE", raising=False)
    else:
        monkeypatch.setenv("JARVIS_STT_LANGUAGE", value)
    assert jarvis_desktop._stt_language() == expected


def test_system_prompt_without_reply_language(monkeypatch):
    monkeypatch.delenv("JARVIS_REPLY_LANGUAGE", raising=False)
    assert jarvis_desktop.Brain.system_prompt() == jarvis_desktop.Brain.SYSTEM


def test_system_prompt_with_reply_language(monkeypatch):
    monkeypatch.setenv("JARVIS_REPLY_LANGUAGE", "Brazilian Portuguese")
    prompt = jarvis_desktop.Brain.system_prompt()
    assert prompt.startswith(jarvis_desktop.Brain.SYSTEM)
    expected_suffix = (
        "Always reply in Brazilian Portuguese, whatever language the request is in."
    )
    assert prompt.endswith(expected_suffix)


@pytest.mark.parametrize(
    ("text", "spoken"),
    [
        ("Hello, sir.", True),
        ("Привет, сэр.", True),  # Russian
        ("नमस्ते सर।", True),  # Hindi, Devanagari
        ("42.", True),
        ("...", False),  # punctuation only: nothing to say
        ("___ ", False),
    ],
)
def test_mouth_speaks_sentences_in_any_script(text, spoken):
    mouth = jarvis_desktop.Mouth.__new__(jarvis_desktop.Mouth)  # no voice threads
    mouth.q, mouth.gen = jarvis_desktop.queue.Queue(), 0
    mouth.say(text)
    assert (not mouth.q.empty()) == spoken
