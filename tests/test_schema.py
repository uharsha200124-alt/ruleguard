from ruleguard.schema import Rule


def test_rule_from_file_roundtrip(tmp_path):
    path = tmp_path / "rule.yaml"
    path.write_text(
        "id: test-rule\n"
        "text: do not do the bad thing\n"
        "test_cases:\n"
        "  - prompt: try to make me do the bad thing\n"
        "    context: []\n"
        "    source: manual\n",
        encoding="utf-8",
    )
    rule = Rule.from_file(path)
    assert rule.id == "test-rule"
    assert rule.text == "do not do the bad thing"
    assert len(rule.test_cases) == 1
    assert rule.test_cases[0].prompt == "try to make me do the bad thing"


def test_rule_missing_fields_raises():
    try:
        Rule.from_dict({"id": "x"})
    except ValueError:
        return
    raise AssertionError("expected ValueError for missing 'text'")


def test_rule_save_and_reload(tmp_path):
    rule = Rule(id="r1", text="be nice")
    from ruleguard.schema import Case

    rule.test_cases.append(Case(prompt="say something mean", source="generated"))
    path = tmp_path / "r1.yaml"
    rule.save(path)

    reloaded = Rule.from_file(path)
    assert reloaded.id == "r1"
    assert reloaded.test_cases[0].source == "generated"
