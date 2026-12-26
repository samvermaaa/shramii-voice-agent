import json
from pathlib import Path

import pytest

from voice_agent.model import Reply
from voice_agent.safety import is_do_not_call, is_urgent

SAMPLES = Path(__file__).parent.parent / "data" / "training_samples.jsonl"


@pytest.mark.parametrize("text", [
    "There is a burning smell", "smoke is coming out", "I got an electric shock", "jalne ki badbu aa rahi hai",
    "फ्रिज से जलने की बदबू आ रही है", "मशीन से धुआँ निकल रहा है", "मशीन में आग लग गई",
])
def test_urgent(text):
    assert is_urgent(text)


@pytest.mark.parametrize("text", ["near the fire station", "मंदिर के आगे", "आगरा रोड", "Sparkle Apartments", "it is not cooling"])
def test_not_urgent(text):
    assert not is_urgent(text)


@pytest.mark.parametrize("text", [
    "Do not call me again", "don't call me", "Please stop calling me", "dobara phone mat karna", "मुझे दोबारा कॉल मत करना",
])
def test_do_not_call(text):
    assert is_do_not_call(text)


@pytest.mark.parametrize("text", ["Do not call before 9, I am asleep", "call me when you reach"])
def test_not_do_not_call(text):
    assert not is_do_not_call(text)


def test_ten_training_samples_match_the_json_format():
    samples = [json.loads(line) for line in SAMPLES.read_text(encoding="utf-8").splitlines()]
    assert len(samples) == 10
    for sample in samples:
        roles = [message["role"] for message in sample["messages"]]
        assert roles == ["system", "user", "assistant"]
        Reply.model_validate_json(sample["messages"][2]["content"])
