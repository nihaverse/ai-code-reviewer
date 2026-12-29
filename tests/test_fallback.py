import pytest

from app.llm.fallback import FallbackClient


class Working:
    def __init__(self, text):
        self.text = text
        self.calls = 0

    def generate(self, prompt):
        self.calls += 1
        return self.text


class Broken:
    def __init__(self):
        self.calls = 0

    def generate(self, prompt):
        self.calls += 1
        raise RuntimeError("503")


def test_uses_primary_when_it_works():
    primary, secondary = Working("gemini"), Working("groq")
    client = FallbackClient(primary, secondary)
    assert client.generate("hi") == "gemini"
    assert secondary.calls == 0


def test_falls_back_when_primary_fails():
    client = FallbackClient(Broken(), Working("groq"))
    assert client.generate("hi") == "groq"


def test_stays_on_secondary_once_primary_failed():
    primary = Broken()
    client = FallbackClient(primary, Working("groq"))
    client.generate("one")
    client.generate("two")
    assert primary.calls == 1


def test_raises_when_both_fail():
    client = FallbackClient(Broken(), Broken())
    with pytest.raises(RuntimeError):
        client.generate("hi")

