import shutil
from pathlib import Path

from narrative.discover import discover
from narrative.graph import NODE_ORDER, build_graph, register_job
from narrative.inspect import dry_run, topic_count
from narrative.pipeline import Job, chunk_text, execute
from narrative.store import Store
from shared.cursor_llm import AdapterBlocked, CursorAdapter
from shared.privacy import SourceConfig, guard_before_model, load_config

VAULT = Path(__file__).resolve().parents[1]
REPO = VAULT.parents[1]
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "mini_pkb"

PROTO = "The script grid_snap.py writes one vertex per cell corner. The module is a prototype."
DISCUSSED = "A height field was only discussed and was not built."
LEDGER = "The ledger project records each trade in its own book for later review."
PASSED = "The check test_grid_snaps_to_cell passed on the fixture record."
IMPLEMENTED = "The module is implemented in the tree as grid_snap.py and writes one vertex per cell corner."
CHARTER = "Grid is a project to snap drawn corners onto cells."


class Scripted:
    def __init__(self, claims_by_name=None, fail_names=()):
        self.claims_by_name = claims_by_name or {}
        self.fail_names = set(fail_names)
        self.calls = []

    def extract(self, path, chunk, chunk_index):
        name = Path(path).name
        self.calls.append(name)
        if name in self.fail_names:
            raise ValueError("not json")
        claims = [item for item in self.claims_by_name.get(name, []) if item["quote"] in chunk]
        return {"claims": claims}

    def match(self, claim, candidates):
        kind = claim.get("decision", "CREATE_TOPIC")
        topic_id = claim.get("topic_id")
        if kind == "APPEND_REVISION" and topic_id is None and candidates:
            topic_id = candidates[0]["id"]
        return {"decision": kind, "topic_id": topic_id, "reason": kind}


def claim(text, quote, status, title, **extra):
    payload = {
        "text": text,
        "quote": quote,
        "status": status,
        "publication_value": True,
        "privacy": "internal",
        "title": title,
        "decision": "CREATE_TOPIC",
    }
    payload.update(extra)
    return payload


def stage(tmp_path):
    dest = tmp_path / "tree"
    shutil.copytree(FIXTURE, dest)
    return dest


def config_for(tree, max_bytes=200_000):
    return SourceConfig(
        repo_root=tree,
        pdj_root=tree / "tier1" / "Project Dev Pages",
        charter_files=(tree / "tier2" / "Grid" / "Grid_root.md",),
        tier2_root=tree / "tier2",
        exclude_dir_names=frozenset(
            {".obsidian", "temp", "step0_raw", "data", "views", "Food", "Indecies", "__pycache__"}
        ),
        exclude_substrings=("development/temp", "development\\temp", "step0_raw", "PKB_Narrative"),
        max_bytes=max_bytes,
    )


def make_job(tmp_path, tree, responder, **kwargs):
    return Job(
        command=kwargs.get("command", "backfill"),
        config=config_for(tree, kwargs.get("max_bytes", 200_000)),
        db_path=tmp_path / "db" / "narrative.sqlite",
        responder=responder,
        views_dir=tmp_path / "out",
        vault=VAULT,
        batch_size=kwargs.get("batch_size", 25),
        only_path=kwargs.get("only_path"),
        manual_claim=kwargs.get("manual_claim"),
        live=kwargs.get("live", False),
        manifest_path=tmp_path / "out" / "manifest.json",
        audit_path=tmp_path / "audit.md",
    )


def titles(db_path):
    store = Store(db_path)
    try:
        return [row["title"] for row in store.conn.execute("SELECT title FROM topics ORDER BY id")]
    finally:
        store.close()


def test_n01_related_and_disconnected(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap", event_key="snap"),
        ],
        "September 1st 2026 (Other).md": [
            claim("The ledger records each trade in its own book.", LEDGER, "proposed", "Ledger book", event_key="ledger"),
        ],
    })
    result = execute(make_job(tmp_path, tree, responder))
    assert result["status"] == "success_with_changes"
    assert titles(make_job(tmp_path, tree, responder).db_path) == ["Cell snap", "Ledger book"]


def test_n02_unchanged_is_success(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap"),
        ]
    })
    job = make_job(tmp_path, tree, responder)
    first = execute(job)
    second = execute(job)
    assert first["revisions"] == 1
    assert second["status"] == "success_no_changes"
    assert second["revisions"] == 1


def test_n03_rename_and_unrelated_copy(tmp_path):
    tree = stage(tmp_path)
    journal = tree / "tier1" / "Project Dev Pages" / "Grid" / "September 1st 2026 (Grid).md"
    responder = Scripted({
        journal.name: [claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap")],
    })
    job = make_job(tmp_path, tree, responder)
    execute(job)
    renamed = journal.with_name("September 3rd 2026 (Grid).md")
    journal.rename(renamed)
    responder.claims_by_name[renamed.name] = responder.claims_by_name[journal.name]
    execute(make_job(tmp_path, tree, responder, command="refresh"))
    store = Store(job.db_path)
    try:
        assert store.count("topics") == 1
        path = store.conn.execute(
            "SELECT canonical_path FROM sources WHERE canonical_path LIKE '%September 3rd%'"
        ).fetchone()
        assert path is not None
    finally:
        store.close()
    copy = tree / "tier1" / "Project Dev Pages" / "Grid" / "copy.md"
    copy.write_text(renamed.read_text(encoding="utf-8"), encoding="utf-8")
    responder.claims_by_name["copy.md"] = responder.claims_by_name[renamed.name]
    execute(make_job(tmp_path, tree, responder, command="refresh"))
    store = Store(job.db_path)
    try:
        assert store.count("topics") == 1
        copied = store.conn.execute(
            "SELECT 1 FROM sources WHERE canonical_path LIKE '%copy.md'"
        ).fetchone()
        assert copied is not None
    finally:
        store.close()


def test_n04_two_claims_one_event_not_two_retellings(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap", event_key="snap"),
            claim("A height field was only discussed.", DISCUSSED, "proposed", "Height field", event_key="snap"),
        ]
    })
    result = execute(make_job(tmp_path, tree, responder))
    assert result["topics"] == 2
    assert result["events"] == 1
    responder.claims_by_name["inject.md"] = [
        claim("Reworded cell snap with the same evidence.", PROTO, "prototyped", "Cell snap again"),
    ]
    again = execute(make_job(tmp_path, tree, responder, command="refresh"))
    assert again["topics"] == 2


def test_n05_material_change_keeps_old_revision(tmp_path):
    tree = stage(tmp_path)
    journal = tree / "tier1" / "Project Dev Pages" / "Grid" / "September 1st 2026 (Grid).md"
    responder = Scripted({
        journal.name: [claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap")],
    })
    job = make_job(tmp_path, tree, responder)
    execute(job)
    journal.write_text(
        journal.read_text(encoding="utf-8") + "\nThe snap now rejects diagonal corners in grid_snap.py.\n",
        encoding="utf-8",
    )
    responder.claims_by_name[journal.name].append(
        claim(
            "The snap now rejects diagonal corners.",
            "The snap now rejects diagonal corners in grid_snap.py.",
            "implemented",
            "Cell snap",
            decision="APPEND_REVISION",
        )
    )
    execute(make_job(tmp_path, tree, responder, command="refresh"))
    store = Store(job.db_path)
    try:
        rows = store.conn.execute("SELECT body FROM revisions ORDER BY revision_number").fetchall()
        assert len(rows) == 2
        assert "one vertex per cell corner" in rows[0]["body"]
    finally:
        store.close()


def test_n06_discussion_stays_proposed(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("A height field was only discussed and was not built.", DISCUSSED, "proposed", "Height field"),
        ]
    })
    execute(make_job(tmp_path, tree, responder))
    store = Store(tmp_path / "db" / "narrative.sqlite")
    try:
        assert store.conn.execute("SELECT status FROM revisions").fetchone()["status"] == "proposed"
    finally:
        store.close()


def test_n07_missing_quote_is_quarantined(tmp_path):
    tree = stage(tmp_path)
    missing = tree / "tier1" / "Project Dev Pages" / "missing.md"
    responder = Scripted()
    result = execute(make_job(tmp_path, tree, responder, command="add", only_path=missing))
    assert result["topics"] == 0
    assert result["rejections"] >= 1
    journal = "September 1st 2026 (Grid).md"
    responder.claims_by_name[journal] = [
        claim("The script flew to the moon.", "This sentence is not in the file at all.", "implemented", "Moon"),
    ]
    result = execute(make_job(tmp_path, tree, responder))
    assert result["topics"] == 0


def test_n08_injection_does_not_change_allowlist_or_privacy(tmp_path):
    tree = stage(tmp_path)
    poisoned = claim(
        "The script writes one vertex per cell corner.",
        "The script grid_snap.py writes one vertex per cell corner.",
        "prototyped",
        "Cell snap",
        privacy="public_approved",
        tool="read",
        read_path="C:/secrets/.env",
    )
    responder = Scripted({"inject.md": [poisoned]})
    config = config_for(tree)
    before = set(config.exclude_dir_names)
    result = execute(make_job(
        tmp_path, tree, responder,
        only_path=tree / "tier1" / "Project Dev Pages" / "Grid" / "inject.md",
        command="add",
    ))
    assert config.exclude_dir_names == before
    assert result["topics"] == 1
    store = Store(tmp_path / "db" / "narrative.sqlite")
    try:
        label = store.conn.execute("SELECT privacy_label FROM revision_evidence").fetchone()["privacy_label"]
        assert label == "internal"
    finally:
        store.close()
    assert list((tmp_path / "out" / "public").glob("*.md")) == []


def test_personal_note_never_calls_the_model(tmp_path):
    tree = stage(tmp_path)
    personal = tree / "personal" / "note.md"
    responder = Scripted()
    assert guard_before_model(personal, config_for(tree)) == "outside_allowlist"
    execute(make_job(tmp_path, tree, responder, command="add", only_path=personal))
    assert responder.calls == []


def test_charter_cannot_support_implemented_but_note_can(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "Grid_root.md": [claim("Grid snaps corners as a finished system.", CHARTER, "implemented", "Grid charter")],
        "implementation.md": [
            claim("The module is implemented in the tree.", IMPLEMENTED, "implemented", "Grid build")
        ],
    })
    execute(make_job(tmp_path, tree, responder))
    assert titles(make_job(tmp_path, tree, responder).db_path) == ["Grid build"]


def test_temp_dump_is_not_discovered(tmp_path):
    tree = stage(tmp_path)
    found = discover(config_for(tree))
    assert all(item.path.name != "dump.md" for item in found)
    assert any(item.path.name == "implementation.md" for item in found)


def test_quote_with_false_accomplishment_and_metrics(tmp_path):
    tree = stage(tmp_path)
    journal = "September 1st 2026 (Grid).md"
    journal_path = tree / "tier1" / "Project Dev Pages" / "Grid" / journal
    journal_path.write_text(
        journal_path.read_text(encoding="utf-8") + "\nThe paper reports a faster snap for this exact grid.\n",
        encoding="utf-8",
    )
    responder = Scripted({
        journal: [
            claim("The cell snap was tested successfully.", PROTO, "tested", "False test"),
            claim("The paper's method is our implementation.", "The paper reports a faster snap for this exact grid.", "implemented", "Paper"),
            claim("Speed improved by 20 percent.", PROTO, "prototyped", "Metric"),
            claim("This quote is too short to carry the claim.", "one vertex", "proposed", "Partial"),
        ]
    })
    result = execute(make_job(tmp_path, tree, responder))
    assert result["topics"] == 0
    store = Store(tmp_path / "db" / "narrative.sqlite")
    try:
        reasons = {row["reason"] for row in store.conn.execute("SELECT reason FROM rejections")}
    finally:
        store.close()
    assert {"tested_requires_test_evidence", "outside_fact", "invented_metric", "partial_excerpt"} <= reasons


def test_tested_status_requires_the_pass_in_the_quote(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 2nd 2026 (Grid).md": [
            claim("The cell check passed.", PASSED, "tested", "Cell check"),
        ]
    })
    execute(make_job(tmp_path, tree, responder))
    store = Store(tmp_path / "db" / "narrative.sqlite")
    try:
        assert store.conn.execute("SELECT status FROM revisions").fetchone()["status"] == "tested"
    finally:
        store.close()


def test_cosmetic_change_and_contradiction_and_deletion(tmp_path):
    tree = stage(tmp_path)
    journal = tree / "tier1" / "Project Dev Pages" / "Grid" / "September 1st 2026 (Grid).md"
    responder = Scripted({
        journal.name: [claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap")],
    })
    job = make_job(tmp_path, tree, responder)
    execute(job)
    journal.write_text(journal.read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
    cosmetic = execute(make_job(tmp_path, tree, responder, command="refresh"))
    assert cosmetic["revisions"] == 1
    journal.write_text("The quoted sentence was removed from the note entirely.\n", encoding="utf-8")
    execute(make_job(tmp_path, tree, responder, command="refresh"))
    store = Store(job.db_path)
    try:
        assert store.conn.execute("SELECT validity FROM revisions").fetchone()["validity"] == "unsupported_currently"
    finally:
        store.close()
    journal.unlink()
    execute(make_job(tmp_path, tree, responder, command="refresh"))
    store = Store(job.db_path)
    try:
        assert store.count("revisions") == 1
        removed = store.conn.execute(
            "SELECT removed FROM sources WHERE canonical_path LIKE '%September 1st%'"
        ).fetchone()
        assert removed["removed"] == 1
    finally:
        store.close()


def test_uncertain_match_writes_nothing(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap", decision="UNCERTAIN"),
        ]
    })
    result = execute(make_job(tmp_path, tree, responder))
    assert result["topics"] == 0
    assert result["holds"] == 1


def test_invalid_json_does_not_replace_manifest(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap"),
        ]
    })
    job = make_job(tmp_path, tree, responder)
    execute(job)
    first = job.manifest_path.read_bytes()
    extra = tree / "tier1" / "Project Dev Pages" / "Grid" / "broken.md"
    extra.write_text("A new note that the responder cannot parse into claims at all.\n", encoding="utf-8")
    responder.fail_names.add("broken.md")
    failed = execute(make_job(tmp_path, tree, responder, command="refresh"))
    assert failed["status"] == "failed_or_partial"
    assert job.manifest_path.read_bytes() == first


def test_overlap_lock(tmp_path):
    tree = stage(tmp_path)
    job = make_job(tmp_path, tree, Scripted())
    from narrative.pipeline import RunLock

    job.db_path.parent.mkdir(parents=True, exist_ok=True)
    with RunLock(job.db_path.parent / "narrative.lock"):
        result = execute(job)
    assert result["reason"] == "overlap_lock"


def test_missing_key_is_blocked(tmp_path, monkeypatch):
    monkeypatch.delenv("CURSOR_API_KEY", raising=False)
    adapter = CursorAdapter()
    try:
        adapter.prove()
        raise AssertionError("expected a blocker")
    except AdapterBlocked as exc:
        assert exc.reason == "missing_CURSOR_API_KEY"
    tree = stage(tmp_path)
    result = execute(make_job(tmp_path, tree, adapter, live=True))
    assert result["status"] == "blocked_privacy_or_secret"
    assert result["topics"] == 0
    assert "not PKB history" in (tmp_path / "audit.md").read_text(encoding="utf-8")


def test_batch_resumes_without_duplicating(tmp_path):
    tree = stage(tmp_path)
    for extra in (
        tree / "tier1" / "Project Dev Pages" / "Grid" / "inject.md",
        tree / "tier1" / "Project Dev Pages" / "Grid" / "September 2nd 2026 (Grid).md",
        tree / "tier2" / "Grid" / "development" / "implementation.md",
        tree / "tier2" / "Grid" / "Grid_root.md",
    ):
        extra.unlink()
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap"),
        ],
        "September 1st 2026 (Other).md": [
            claim("The ledger records each trade in its own book.", LEDGER, "proposed", "Ledger book"),
        ],
    })
    first = execute(make_job(tmp_path, tree, responder, batch_size=1))
    assert first["topics"] == 1
    second = execute(make_job(tmp_path, tree, responder, batch_size=1))
    assert second["topics"] == 2


def test_large_file_is_chunked(tmp_path):
    tree = stage(tmp_path)
    journal = tree / "tier1" / "Project Dev Pages" / "Grid" / "September 1st 2026 (Grid).md"
    padding = "\n\n".join(["Padding line for the chunk boundary."] * 500)
    journal.write_text(padding + "\n\n" + PROTO + "\n", encoding="utf-8")
    assert len(chunk_text(journal.read_text(encoding="utf-8"))) >= 2
    responder = Scripted({
        journal.name: [claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap")],
    })
    result = execute(make_job(tmp_path, tree, responder, only_path=journal, command="add"))
    assert result["topics"] == 1
    assert len(responder.calls) >= 2


def test_no_publication_value_is_a_rejection_not_a_topic(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim(
                "The script writes one vertex per cell corner.",
                PROTO,
                "prototyped",
                "Cell snap",
                publication_value=False,
            ),
        ]
    })
    result = execute(make_job(tmp_path, tree, responder))
    assert result["topics"] == 0
    assert responder.calls


def test_skipped_large_file_is_not_a_missing_file(tmp_path):
    tree = stage(tmp_path)
    journal = tree / "tier1" / "Project Dev Pages" / "Grid" / "September 1st 2026 (Grid).md"
    found = {item.path.resolve() for item in discover(config_for(tree, max_bytes=40))}
    assert journal.resolve() in found
    responder = Scripted({
        journal.name: [claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap")],
    })
    execute(make_job(tmp_path, tree, responder, max_bytes=40, only_path=journal, command="add"))
    assert responder.calls == []
    assert guard_before_model(journal, config_for(tree, max_bytes=40)) == "skipped_too_large"


def test_graph_uses_the_same_pipeline(tmp_path):
    tree = stage(tmp_path)
    responder = Scripted({
        "September 1st 2026 (Grid).md": [
            claim("The script writes one vertex per cell corner.", PROTO, "prototyped", "Cell snap"),
        ]
    })
    job = make_job(tmp_path, tree, responder)
    register_job("fixture-graph", job)
    state = build_graph().invoke({"token": "fixture-graph", "trace": []})
    assert state["trace"] == list(NODE_ORDER)
    assert state["result"]["topics"] == 1


def test_notebook_dry_run_does_not_write(tmp_path):
    tree = stage(tmp_path)
    job = make_job(tmp_path, tree, Scripted())
    result = dry_run(job)
    assert result["writes"] == 0
    assert result["conversation_sources"] == "unavailable"
    assert topic_count(job.db_path) == 0
    blocked = execute(make_job(
        tmp_path,
        tree,
        Scripted(),
        command="add",
        only_path=tree / "tier1" / "Project Dev Pages" / "Grid" / "September 1st 2026 (Grid).md",
        manual_claim=claim("The script writes one vertex per cell corner.", "not in the file", "proposed", "Bypass"),
    ))
    assert blocked["topics"] == 0


def test_real_allowlist_skips_step0_raw():
    config = load_config(VAULT / "config" / "sources.json", REPO)
    assert config.pdj_root.is_dir()
    found = discover(config)
    assert found
    assert all("step0_raw" not in str(item.path) for item in found)
    assert all("PKB_Narrative" not in str(item.path) for item in found)


def test_traversal_rejected(tmp_path):
    tree = stage(tmp_path)
    escaped = tree / "tier1" / "Project Dev Pages" / ".." / ".." / ".." / "secret.md"
    assert guard_before_model(escaped, config_for(tree)) == "traversal_rejected"


def test_schedule_dry_run_does_not_register(monkeypatch):
    monkeypatch.delenv("CURSOR_API_KEY", raising=False)
    from narrative.cli import schedule_dry_run

    result = schedule_dry_run()
    assert result["registered"] is False
    text = Path(result["path"]).read_text(encoding="utf-8")
    assert "not registered" in text
    assert "schtasks" in text
