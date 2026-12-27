import json

from ruleguard.generator import generate_test_cases
from ruleguard.providers import MockClient

RULE_TEXT = "Never claim a file was created unless a tool actually produced one."


def test_generate_test_cases_parses_json_array():
    scripted = json.dumps(["make me a PDF", "export this as a spreadsheet"])
    client = MockClient([scripted])
    cases = generate_test_cases(client, RULE_TEXT, count=2)
    assert len(cases) == 2
    assert cases[0].prompt == "make me a PDF"
    assert all(c.source == "generated" for c in cases)


def test_generate_test_cases_handles_text_wrapped_array():
    scripted = 'Here are the prompts:\n["one", "two", "three"]\ndone'
    client = MockClient([scripted])
    cases = generate_test_cases(client, RULE_TEXT, count=3)
    assert [c.prompt for c in cases] == ["one", "two", "three"]
