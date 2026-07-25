# CLAUDE.md

This file provides guidance to Claude Code when working in this repository.

## What this is

A Claude Code skill scaffold (`SKILL.md` + `scripts/` + `resources/` + `tests/`) that
models a law-governed agentic Red-Yellow-Green-Refactor TDD pipeline: a 20-20-10 formation
of Critic/Verifier/Closer agents (the "Blind Gauntlet" and "Queen's Chamber") gates every
change through a 6-layer VM Conduit before merge. It is the codebase's attempt to
formalize the manual "blind gauntlet" multi-agent review pattern used elsewhere in this
workspace (see the `*-gauntlet` staging repos and the `feedback_blind_gauntlet` pattern)
into a reusable, scriptable pipeline.

**Read `SKILL.md`'s "Implementation Status" section before trusting any output from this
tool.** As of 2026-07-25 the git layer is REAL; the agent layer is still simulated:
- Agent scoring (`PersonaEngine.run_persona_eval`) is `random.randint`, not a real model call.
- Non-mock runs of `green`/`gauntlet`/`merge`/`all` exit with code 5 ("not implemented").
- The VM Conduit's Z/Y/X layers shell out to real tools but force GREEN in `--mock` mode
  regardless of exit code; layers B and 2 are hardcoded GREEN.

What is real (all git side effects are skipped only under `--no-git`):
- Run-repo provisioning: `--phase red`/`all` creates an actual private GitHub repo.
- Phase YELLOW worktree isolation: a real `git worktree add -b gauntlet/<run-slug>` cut
  from the workspace repo's HEAD, recorded in `.blind_gauntlet/runs.json`.
- Queen's Chamber merge: real `git checkout -B <txn>` + `git merge --no-commit --no-ff`,
  a Closer veto triggers a real `git merge --abort`, approval seals the merge and pushes
  it to the run repo (`HEAD:refs/heads/main`) via gh's credential helper.
- Credential layer: `GH_TOKEN` from the skill-root `.env` (see `.env.example`) > ambient
  env > gh keyring login; the token reaches subprocesses only via env, never argv, and is
  registered with the Contex Wall scrubber. Path-sandboxing, the scrubber, asyncio
  plumbing, and persona loading remain real as before.

## Stack

Python 3 (stdlib only for the pipeline: `argparse`, `asyncio`, `subprocess`, `re`, `json`).
Tests use `pytest`. No `requirements.txt`/`pyproject.toml` exists yet — install `pytest`
manually to run the test suite.

## Commands

```bash
# Run from the WORKSPACE you want gated (the target file's repo), not this repo's root
python scripts/run_pipeline.py --phase red --file <target_file>     # creates a REAL private run repo
python scripts/run_pipeline.py --phase yellow --file <target_file>  # creates a REAL isolated worktree
python scripts/run_pipeline.py --phase green --file <target_file> --mock
python scripts/run_pipeline.py --phase merge --file <target_file> --mock   # REAL merge txn + push
python scripts/run_pipeline.py --phase all --file tests/dummy.ts --mock --no-git  # fully offline demo

pytest tests/                 # unit tests (all git/gh calls mocked — no network)
```

`--mock` is currently required for `green`/`gauntlet`/`merge`/`all` — live agent scoring is
not implemented. `--no-git` skips every real gh/git side effect and prints the commands
instead; a run started with `--no-git` cannot be continued without it (exit 6).

Exit codes: 1 conduit fail · 2 gauntlet fail · 3 path violation · 4 merge retries exhausted ·
5 non-mock agents not implemented · 6 no active run / no-git mismatch · 7 no workspace
repo or yellow not run · 8 push failed · 130 interrupted.

Auth: copy `.env.example` to `.env` and set `GH_TOKEN` (fine-grained PAT, Administration RW
over all repos + Contents RW). Without it the pipeline uses the ambient `GH_TOKEN` or the
gh CLI's keyring login.

## Branches (repo hygiene note)

The GitHub remote carries three branches: `main` (lowercase, has a `README.md` commit),
`Main` (capital — GitHub's leftover auto-init commit containing only `README.md`, otherwise
unrelated to real work), and `fix/pipeline-defects` (the default branch / `HEAD`, most
up to date, does **not** include the `main` branch's README commit). This local clone
tracks `fix/pipeline-defects`. The `Main`/`main` case collision is a latent trap on
case-insensitive filesystems — worth deleting the stray `Main` branch and reconciling
`main` into `fix/pipeline-defects` (or vice versa) before doing further work here.

## Next steps to make this real

1. Wire a real model backend into `PersonaEngine.run_persona_eval`'s live branch.
2. Stop forcing GREEN in `run_vm_conduit` under `--mock`.

(The former item 3 — real git calls in the Queen's Chamber — landed 2026-07-25: worktree
isolation, merge transaction with real `git merge --abort` rollback, and push to the run
repo are now executed, not printed.)
