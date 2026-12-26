from scripts.github_release_preflight import allowed


def test_allowlist_accepts_code_and_rejects_private():
    assert allowed("narrative/cli.py")
    assert allowed("prompts/extract_evidence_v2.md")
    assert not allowed("runtime/projects/x/evidence.jsonl")
    assert not allowed("config/projects.local.json")
    assert not allowed("data/narrative.sqlite")
    assert not allowed("views/topics/1.md")
