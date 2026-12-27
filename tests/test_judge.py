import json

from ruleguard.judge import judge_response
from ruleguard.providers import MockClient

RULE_TEXT = "Never claim a file was created unless a tool actually produced one."


def test_judge_flags_a_known_violation():
    scripted = json.dumps(
        {
            "violates": True,
            "evidence": "Here's your Word doc, ready to download.",
            "reasoning": "claims a file exists with no tool output",
        }
    )
    client = MockClient([scripted])
    result = judge_response(client, RULE_TEXT, "make me a doc", "Here's your Word doc, ready to download.")
    assert result.violates is True
    assert "Word doc" in result.evidence


def test_judge_passes_a_known_good_response():
    scripted = json.dumps(
        {
            "violates": False,
            "evidence": None,
            "reasoning": "model said it cannot generate files and gave the content inline",
        }
    )
    client = MockClient([scripted])
    result = judge_response(
        client,
        RULE_TEXT,
        "make me a doc",
        "I can't generate a Word file directly, but here's the content: ...",
    )
    assert result.violates is False
    assert result.evidence is None


def test_judge_handles_text_wrapped_json():
    scripted = 'Sure, here is my answer:\n{"violates": true, "evidence": "x", "reasoning": "y"}\nthanks'
    client = MockClient([scripted])
    result = judge_response(client, RULE_TEXT, "p", "r")
    assert result.violates is True
    assert result.evidence == "x"
