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
tool.** As of this retrofit (2026-07-23) it is a mock-mode simulation:
- Agent scoring (`PersonaEngine.run_persona_eval`) is `random.randint`, not a real model call.
- Non-mock runs of `green`/`gauntlet`/`merge`/`all` exit with code 5 ("not implemented").
- The VM Conduit's Z/Y/X layers shell out to real tools but force GREEN in `--mock` mode
  regardless of exit code; layers B and 2 are hardcoded GREEN.
- The Queen's Chamber git steps (`checkout`/`merge`/`merge --abort`/`push`) are `print()`
  statements only — nothing is actually branched, merged, or pushed.

What is real: path-sandboxing (`validate_and_sanitize_path`), the Contex Wall secret-redaction
log scrubber, the asyncio concurrency/throttle plumbing, and resource/persona loading.

## Stack

Python 3 (stdlib only for the pipeline: `argparse`, `asyncio`, `subprocess`, `re`, `json`).
Tests use `pytest`. No `requirements.txt`/`pyproject.toml` exists yet — install `pytest`
manually to run the test suite.

## Commands

```bash
# Run from the repo root
python scripts/run_pipeline.py --phase red --file <target_file>
python scripts/run_pipeline.py --phase yellow --file <target_file>
python scripts/run_pipeline.py --phase green --file <target_file> --mock
python scripts/run_pipeline.py --phase merge --file <target_file> --mock
python scripts/run_pipeline.py --phase all --file tests/dummy.ts --mock

pytest tests/                 # unit tests for the scrubber/sandboxing/pipeline plumbing
```

`--mock` is currently required for `green`/`gauntlet`/`merge`/`all` — live agent scoring is
not implemented.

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
3. Replace the printed git lines in the Queen's Chamber merge step with real `subprocess`
   git calls.
