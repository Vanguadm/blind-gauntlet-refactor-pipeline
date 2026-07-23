# PROJECT-BRIEF: blind-gauntlet-refactor-pipeline

- **Date:** 2026-07-23
- **Goal:** Formalize the manual "blind gauntlet" multi-agent review pattern (20 critics +
  20 verifiers + 10 closers) into a scriptable, law-governed TDD/merge pipeline.
- **Status:** retrofit (brief written after the fact) — pulled in from
  `github.com/Vanguadm/blind-gauntlet-refactor-pipeline` (owner: Vanguadm), not originally
  authored in this session.

## Stack / constraints

Python 3, stdlib-only pipeline script (`scripts/run_pipeline.py`) + `pytest` for tests. No
dependency manifest yet. Currently **mock-mode only** — see `CLAUDE.md` for exactly what is
simulated vs. real (agent scoring, VM Conduit gating, and git merge steps are all
simulated/no-op today).

## Next steps

1. Decide whether to keep developing this as a real pipeline (wire a model backend, real
   git merge execution, stop forcing GREEN under `--mock`) or treat it as a design
   reference only.
2. Resolve the `main` / `Main` branch case-collision and the un-merged `README.md` commit
   on the remote before pushing further work.
3. Add a `requirements.txt`/`pyproject.toml` pinning `pytest` (and any future model SDK).

## Echo

This brief is the handoff artifact for this project. Downstream consumers:
- `creating-skills` — input for authoring a project-specific skill, if warranted.
- Any future session picking the project up cold.
