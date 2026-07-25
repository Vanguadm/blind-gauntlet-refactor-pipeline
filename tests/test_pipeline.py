import os
import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from scripts.run_pipeline import (
    validate_and_sanitize_path,
    contex_wall_log_scrubber,
    PersonaEngine,
    RefactorPipeline,
    _slugify_target_file,
    _run_state_path,
    start_new_run_repo,
    get_active_run_repo,
    parse_env_file,
    resolve_gh_token,
    build_git_env,
    register_secret,
    execute_subprocess_safely,
    detect_git_toplevel,
    ensure_run_worktree,
    begin_merge_transaction,
    abort_merge_transaction,
    seal_merge_transaction,
    push_sealed_result,
    _load_run_state,
)

# --- TASK FORCE 3: PATH SANITIZATION TESTS ---

def test_directory_traversal_blocked():
    """Asserts that directory traversal outside the active workspace is blocked."""
    workspace = os.path.abspath("C:\\Users\\james\\projects")
    # Enough parent hops to escape any realistic CWD depth — the old 3-hop input
    # silently stayed inside the workspace when pytest ran from a deep directory.
    untrusted_input = ("..\\" * 12) + "Windows\\System32\\cmd.exe"

    # Updated to match the actual exception message raised by the script
    with pytest.raises(PermissionError, match="Directory Traversal Attempt Blocked"):
        validate_and_sanitize_path(untrusted_input, workspace)


def test_path_sanitization_basename():
    """Asserts that malicious shell markers in filenames are stripped/sanitized."""
    workspace = os.path.abspath("C:\\Users\\james\\projects")
    unsafe_input = "C:\\Users\\james\\projects\\test_file;rm-rf.ts"
    
    sanitized = validate_and_sanitize_path(unsafe_input, workspace)
    # Ensure basename is stripped of unsafe shell delimiters
    assert "test_file" in sanitized
    assert ";" not in os.path.basename(sanitized)


# --- TASK FORCE 2: CONTEX WALL LOG SCRUBBER TESTS ---

def test_contex_wall_stripe_redaction():
    """Asserts that Stripe secret tokens in stdout are successfully redacted."""
    # Split across separate string quotes to prevent static linter from flagging the test file itself
    raw_log = "Error loading Stripe portal: " + "sk_li" + "ve_51MabcXYZ1234567890abcdefghijklmnopqrstuvwxyz"
    clean_log = contex_wall_log_scrubber(raw_log)
    
    assert "sk_li" + "ve_" not in clean_log
    assert "[REDACTED_STRIPE_KEY_BY_CONTEX_WALL]" in clean_log


def test_contex_wall_postgres_redaction():
    """Asserts that PostgreSQL connection credentials in stdout are redacted."""
    raw_log = "prisma:error Connecting to postgresql://james:my_db_password123@localhost:5432/vanguardm_db"
    clean_log = contex_wall_log_scrubber(raw_log)
    
    assert "james" not in clean_log
    assert "my_db_password123" not in clean_log
    assert "postgresql://[REDACTED_DB_URL_BY_CONTEX_WALL]" in clean_log


def test_contex_wall_bearer_token_redaction():
    """Asserts that HTTP Bearer Auth headers are redacted."""
    raw_log = "HTTP/1.1 401 Unauthorized\nAuthorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    clean_log = contex_wall_log_scrubber(raw_log)
    
    assert "eyJhbGciOi" not in clean_log
    assert "Bearer [REDACTED_BY_CONTEX_WALL]" in clean_log


# --- PIPELINE STATE & AGENT ENGINE TESTS ---

def test_gauntlet_average_score():
    """Asserts that the Gauntlet aggregates scores and compiles averages correctly."""
    # Create dummy TS file
    dummy_file = os.path.abspath("dummy_test_file.ts")
    workspace = os.path.abspath(os.getcwd())
    
    # Touch dummy file to avoid load warnings
    with open(dummy_file, "w") as f:
        f.write("// Strict type safety code block")
        
    try:
        pipeline = RefactorPipeline(target_file=dummy_file, workspace_dir=workspace, mock_mode=True)
        
        # Run async execute_blind_gauntlet synchronously via asyncio.run()
        avg_score, outputs = asyncio.run(pipeline.execute_blind_gauntlet("const x: number = 42;"))
        
        # Verify 40 agents were loaded (20 critics, 20 verifiers)
        assert len(outputs) == 40
        assert avg_score >= 1.0 and avg_score <= 10.0
        
        # Verify schema elements in outputs
        for eval_run in outputs:
            assert "persona_id" in eval_run
            assert "score" in eval_run
            assert "findings" in eval_run
    finally:
        if os.path.exists(dummy_file):
            os.remove(dummy_file)


# --- RUN REPOSITORY PROVISIONING TESTS ---
# `gh repo create` is always mocked here: these must never make a real network call.

def test_slugify_target_file_strips_unsafe_chars():
    assert _slugify_target_file("scripts/run_pipeline.py") == "run-pipeline"
    assert _slugify_target_file("Some Weird File!!.ts") == "some-weird-file"


def test_get_active_run_repo_raises_when_no_run_started(tmp_path):
    with pytest.raises(RuntimeError, match="No active run found"):
        get_active_run_repo(str(tmp_path / "target.ts"), str(tmp_path))


def test_start_new_run_repo_persists_state_for_reuse(tmp_path):
    target_file = str(tmp_path / "target.ts")
    with patch(
        "scripts.run_pipeline.execute_subprocess_safely",
        return_value=(0, "https://github.com/Vanguadm/blind-gauntlet-run-fake\n"),
    ) as mock_exec:
        created = start_new_run_repo(target_file, str(tmp_path))

    assert created["repo_url"] == "https://github.com/Vanguadm/blind-gauntlet-run-fake"
    assert mock_exec.call_args.args[0][:3] == ["gh", "repo", "create"]
    assert os.path.exists(_run_state_path(str(tmp_path)))

    # A later phase for the same file must reuse the same repo, not create a new one.
    reused = get_active_run_repo(target_file, str(tmp_path))
    assert reused == created


def test_start_new_run_repo_raises_on_gh_failure(tmp_path):
    target_file = str(tmp_path / "target.ts")
    with patch(
        "scripts.run_pipeline.execute_subprocess_safely",
        return_value=(1, "error: name already exists on this account"),
    ):
        with pytest.raises(RuntimeError, match="gh repo create failed"):
            start_new_run_repo(target_file, str(tmp_path))

    # A failed provisioning attempt must not leave a stale/partial state file.
    assert not os.path.exists(_run_state_path(str(tmp_path)))


# --- CREDENTIAL RESOLUTION & ENV INJECTION TESTS ---
# GH_TOKEN plumbing: .env parsing, precedence, subprocess env forwarding.
# No real tokens, no network — everything here is synthetic.

def test_parse_env_file_handles_comments_blanks_quotes_and_export(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# a comment\n"
        "\n"
        'export GH_TOKEN="abc"\n'
        "FOO='bar'\n"
        "BAZ=raw value\n"
        "NOEQUALS\n"
    )
    values = parse_env_file(str(env_file))
    assert values == {"GH_TOKEN": "abc", "FOO": "bar", "BAZ": "raw value"}


def test_parse_env_file_missing_file_returns_empty_dict(tmp_path):
    assert parse_env_file(str(tmp_path / "nope.env")) == {}


def test_resolve_gh_token_env_file_wins_over_ambient(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("GH_TOKEN=file_tok\n")
    monkeypatch.setattr("scripts.run_pipeline._SKILL_ROOT", str(tmp_path))
    monkeypatch.setenv("GH_TOKEN", "ambient_tok")
    assert resolve_gh_token() == ("file_tok", "skill .env")


def test_resolve_gh_token_falls_back_to_ambient(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.run_pipeline._SKILL_ROOT", str(tmp_path))
    monkeypatch.setenv("GH_TOKEN", "ambient_tok")
    assert resolve_gh_token() == ("ambient_tok", "ambient GH_TOKEN")


def test_resolve_gh_token_none_when_absent(tmp_path, monkeypatch):
    monkeypatch.setattr("scripts.run_pipeline._SKILL_ROOT", str(tmp_path))
    monkeypatch.delenv("GH_TOKEN", raising=False)
    assert resolve_gh_token() == (None, "gh keyring")


def test_build_git_env_injects_token_and_disables_prompts(monkeypatch):
    monkeypatch.setenv("SOME_MARKER", "kept")
    env = build_git_env("t0k")
    assert env["GH_TOKEN"] == "t0k"
    assert env["GIT_TERMINAL_PROMPT"] == "0"
    assert env["GH_PROMPT_DISABLED"] == "1"
    assert env["SOME_MARKER"] == "kept"


def test_build_git_env_without_token_omits_gh_token(monkeypatch):
    monkeypatch.delenv("GH_TOKEN", raising=False)
    env = build_git_env(None)
    assert "GH_TOKEN" not in env
    assert env["GIT_TERMINAL_PROMPT"] == "0"


def test_contex_wall_redacts_registered_secret_literal(monkeypatch):
    monkeypatch.setattr("scripts.run_pipeline._REGISTERED_SECRETS", [])
    # Short odd-shaped literal no regex would ever match — proves literal scrubbing.
    register_secret("zz9!oddball")
    clean = contex_wall_log_scrubber("remote: auth as zz9!oddball rejected")
    assert "zz9!oddball" not in clean
    assert "[REDACTED_REGISTERED_SECRET_BY_CONTEX_WALL]" in clean


def test_execute_subprocess_safely_forwards_env_to_subprocess_run():
    fake_proc = SimpleNamespace(returncode=0, stdout="ok", stderr="")
    with patch("scripts.run_pipeline.subprocess.run", return_value=fake_proc) as mock_run:
        code, out = execute_subprocess_safely(
            ["git", "status"], cwd=".", env={"GH_TOKEN": "x", "PATH": os.environ.get("PATH", "")}
        )
    assert code == 0
    kwargs = mock_run.call_args.kwargs
    assert kwargs["env"] == {"GH_TOKEN": "x", "PATH": os.environ.get("PATH", "")}
    assert kwargs["shell"] is False


def test_start_new_run_repo_injects_env_and_keeps_token_out_of_argv(tmp_path, monkeypatch):
    fake_token = "github_" + "pat_" + ("F" * 70)
    (tmp_path / ".env").write_text(f"GH_TOKEN={fake_token}\n")
    monkeypatch.setattr("scripts.run_pipeline._SKILL_ROOT", str(tmp_path))
    target_file = str(tmp_path / "target.ts")
    with patch(
        "scripts.run_pipeline.execute_subprocess_safely",
        return_value=(0, "https://github.com/Vanguadm/blind-gauntlet-run-fake\n"),
    ) as mock_exec:
        start_new_run_repo(target_file, str(tmp_path))
    assert mock_exec.call_args.kwargs["env"]["GH_TOKEN"] == fake_token
    assert all(fake_token not in arg for arg in mock_exec.call_args.args[0])


# --- REAL WORKTREE ISOLATION & MERGE TRANSACTION TESTS ---
# All git commands are mocked (command-sequence assertions only) — these must
# never touch a real repository or the network.

def _recording_exec(rules):
    """Returns (fake_exec, calls). rules: list of (argv_prefix_tuple, (code, out)).
    First matching prefix wins; unmatched commands return (0, "")."""
    calls = []

    def fake_exec(command_args, cwd, timeout=30, env=None):
        calls.append({"args": list(command_args), "cwd": cwd, "env": env})
        for prefix, result in rules:
            if command_args[: len(prefix)] == list(prefix):
                return result
        return (0, "")

    return fake_exec, calls


def test_detect_git_toplevel_raises_outside_repo():
    fake_exec, _ = _recording_exec([
        (("git", "rev-parse", "--show-toplevel"), (128, "fatal: not a git repository")),
    ])
    with patch("scripts.run_pipeline.execute_subprocess_safely", side_effect=fake_exec):
        with pytest.raises(RuntimeError, match="not inside a git repository"):
            detect_git_toplevel(".")


def test_ensure_run_worktree_creates_branch_and_worktree_sequence(tmp_path):
    toplevel = str(tmp_path / "proj")
    os.makedirs(toplevel)
    target_file = os.path.join(toplevel, "file.ts")
    run_entry = {"repo_name": "r", "repo_url": "u", "created_at": "20260725-120000"}
    fake_exec, calls = _recording_exec([
        (("git", "rev-parse", "--show-toplevel"), (0, toplevel + "\n")),
    ])
    with patch("scripts.run_pipeline.execute_subprocess_safely", side_effect=fake_exec):
        updated = ensure_run_worktree(target_file, str(tmp_path), run_entry)

    expected_slug = "20260725-120000-file"
    expected_path = os.path.join(str(tmp_path), ".blind_gauntlet", "worktrees", expected_slug)
    commands = [c["args"][:3] for c in calls]
    assert ["git", "rev-parse", "--show-toplevel"] in commands
    assert ["git", "worktree", "prune"] in commands
    add_call = next(c for c in calls if c["args"][:3] == ["git", "worktree", "add"])
    assert add_call["args"] == ["git", "worktree", "add", "-b", f"gauntlet/{expected_slug}", expected_path]
    assert add_call["cwd"] == toplevel

    assert updated["run_slug"] == expected_slug
    assert updated["branch"] == f"gauntlet/{expected_slug}"
    assert updated["worktree_path"] == expected_path
    assert updated["repo_toplevel"] == toplevel
    # Persisted for later phases
    assert _load_run_state(str(tmp_path))[target_file]["worktree_path"] == expected_path


def test_ensure_run_worktree_is_idempotent_when_already_recorded(tmp_path):
    run_entry = {
        "repo_name": "r", "repo_url": "u", "created_at": "x",
        "worktree_path": str(tmp_path), "branch": "gauntlet/x", "repo_toplevel": str(tmp_path),
        "run_slug": "x",
    }
    with patch("scripts.run_pipeline.execute_subprocess_safely") as mock_exec:
        result = ensure_run_worktree(str(tmp_path / "f.ts"), str(tmp_path), dict(run_entry))
    assert result["worktree_path"] == str(tmp_path)
    mock_exec.assert_not_called()


def test_ensure_run_worktree_reuses_existing_branch_without_dash_b(tmp_path):
    toplevel = str(tmp_path / "proj")
    os.makedirs(toplevel)
    target_file = os.path.join(toplevel, "file.ts")
    run_entry = {"repo_name": "r", "repo_url": "u", "created_at": "20260725-120000"}
    fake_exec, calls = _recording_exec([
        (("git", "rev-parse", "--show-toplevel"), (0, toplevel + "\n")),
        (("git", "worktree", "add", "-b"), (128, "fatal: a branch named 'gauntlet/20260725-120000-file' already exists")),
    ])
    with patch("scripts.run_pipeline.execute_subprocess_safely", side_effect=fake_exec):
        ensure_run_worktree(target_file, str(tmp_path), run_entry)

    add_calls = [c["args"] for c in calls if c["args"][:3] == ["git", "worktree", "add"]]
    assert len(add_calls) == 2
    assert add_calls[0][3] == "-b"
    assert add_calls[1][3] != "-b"  # fallback: reuse the surviving branch


def test_runs_json_old_entries_without_worktree_fields_still_load(tmp_path):
    target_file = str(tmp_path / "target.ts")
    with patch(
        "scripts.run_pipeline.execute_subprocess_safely",
        return_value=(0, "https://github.com/Vanguadm/blind-gauntlet-run-fake\n"),
    ):
        start_new_run_repo(target_file, str(tmp_path))
    entry = get_active_run_repo(target_file, str(tmp_path))
    assert entry.get("worktree_path") is None  # old schema loads without KeyError


def test_merge_transaction_success_sequence(tmp_path):
    fake_exec, calls = _recording_exec([])
    with patch("scripts.run_pipeline.execute_subprocess_safely", side_effect=fake_exec):
        ok, _ = begin_merge_transaction(str(tmp_path), "txn", "basesha", "gauntlet/x")
    assert ok is True
    assert [c["args"] for c in calls] == [
        ["git", "checkout", "-B", "txn", "basesha"],
        ["git", "merge", "--no-commit", "--no-ff", "gauntlet/x"],
    ]
    assert all(c["cwd"] == str(tmp_path) for c in calls)


def test_merge_transaction_conflict_runs_abort(tmp_path):
    fake_exec, calls = _recording_exec([
        (("git", "merge", "--no-commit"), (1, "CONFLICT (content): merge conflict in file.ts")),
        (("git", "rev-parse", "-q", "--verify", "MERGE_HEAD"), (0, "deadbeef")),
    ])
    with patch("scripts.run_pipeline.execute_subprocess_safely", side_effect=fake_exec):
        ok, log = begin_merge_transaction(str(tmp_path), "txn", "basesha", "gauntlet/x")
    assert ok is False
    assert "CONFLICT" in log
    assert ["git", "merge", "--abort"] in [c["args"] for c in calls]


def test_abort_merge_transaction_is_guarded(tmp_path):
    # No merge in progress -> reset --hard to base instead of merge --abort
    fake_exec, calls = _recording_exec([
        (("git", "rev-parse", "-q", "--verify", "MERGE_HEAD"), (1, "")),
    ])
    with patch("scripts.run_pipeline.execute_subprocess_safely", side_effect=fake_exec):
        abort_merge_transaction(str(tmp_path), "basesha")
    commands = [c["args"] for c in calls]
    assert ["git", "reset", "--hard", "basesha"] in commands
    assert ["git", "merge", "--abort"] not in commands


def test_merge_transaction_noop_merge_skips_commit(tmp_path):
    # "Already up to date" leaves no MERGE_HEAD -> seal must not commit
    fake_exec, calls = _recording_exec([
        (("git", "rev-parse", "-q", "--verify", "MERGE_HEAD"), (1, "")),
        (("git", "rev-parse", "HEAD"), (0, "basesha\n")),
    ])
    with patch("scripts.run_pipeline.execute_subprocess_safely", side_effect=fake_exec):
        sealed = seal_merge_transaction(str(tmp_path), "seal: msg")
    assert sealed == "basesha"
    assert ["git", "commit", "-m", "seal: msg"] not in [c["args"] for c in calls]


def test_push_sealed_result_uses_gh_credential_helper_and_plain_url(tmp_path):
    repo_url = "https://github.com/Vanguadm/blind-gauntlet-run-fake"
    with patch("scripts.run_pipeline.execute_subprocess_safely", return_value=(0, "ok")) as mock_exec:
        code, _ = push_sealed_result(str(tmp_path), repo_url, env={"GH_TOKEN": "tok"})
    assert code == 0
    assert mock_exec.call_args.args[0] == [
        "git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
        "push", repo_url, "HEAD:refs/heads/main",
    ]
    assert mock_exec.call_args.kwargs["timeout"] == 120
    assert mock_exec.call_args.kwargs["env"] == {"GH_TOKEN": "tok"}
    # No token material in argv, no userinfo in the URL
    assert all("tok" not in arg for arg in mock_exec.call_args.args[0])
    assert "@" not in repo_url


def test_queens_chamber_audit():
    """Asserts that the 10 Closer/Auditor agents validate files in the Queen's Chamber."""
    dummy_file = os.path.abspath("dummy_closer_file.ts")
    workspace = os.path.abspath(os.getcwd())
    
    with open(dummy_file, "w") as f:
        f.write("// Staged integration file")
        
    try:
        pipeline = RefactorPipeline(target_file=dummy_file, workspace_dir=workspace, mock_mode=True)
        
        # Run async execute_queens_chamber_audit synchronously via asyncio.run()
        avg_score, outputs = asyncio.run(pipeline.execute_queens_chamber_audit("export default {}"))
        
        assert len(outputs) == 10
        assert avg_score >= 1.0 and avg_score <= 10.0
    finally:
        if os.path.exists(dummy_file):
            os.remove(dummy_file)


# --- MOCK SCORER "any" WORD-BOUNDARY TESTS ---

def _mock_eval_score(content):
    """One mock persona eval with the RNG pinned: base score 10, and the penalty
    coin-flip always lands on "apply" — so the returned score alone reveals
    whether the 'any' code-smell check matched the content."""
    engine = PersonaEngine()
    persona = {"id": "v_1", "name": "Verifier 1", "role": "QA Engine"}
    with patch("scripts.run_pipeline.random.randint", return_value=10), \
         patch("scripts.run_pipeline.random.random", return_value=0.9), \
         patch("scripts.run_pipeline.random.uniform", return_value=0.0):
        result = asyncio.run(engine.run_persona_eval(persona, content, is_mock=True))
    return result["score"]


def test_mock_scorer_penalizes_real_any_type():
    """A genuine TypeScript `any` reference still triggers the -2 typing penalty."""
    assert _mock_eval_score("const x: any = load();") == 8


def test_mock_scorer_ignores_any_inside_words():
    """'many'/'company' must NOT trigger the penalty — the substring match made
    mock GREEN statistically unpassable (mean 8.5 -> ~7.5) for ordinary prose."""
    assert _mock_eval_score("Many components; the company ships many banners.") == 10
