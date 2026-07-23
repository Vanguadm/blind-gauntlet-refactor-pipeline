import os
import asyncio
from unittest.mock import patch

import pytest
from scripts.run_pipeline import (
    validate_and_sanitize_path,
    contex_wall_log_scrubber,
    RefactorPipeline,
    _slugify_target_file,
    _run_state_path,
    start_new_run_repo,
    get_active_run_repo,
)

# --- TASK FORCE 3: PATH SANITIZATION TESTS ---

def test_directory_traversal_blocked():
    """Asserts that directory traversal outside the active workspace is blocked."""
    workspace = os.path.abspath("C:\\Users\\james\\projects")
    untrusted_input = "../../../Windows/System32/cmd.exe"
    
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
