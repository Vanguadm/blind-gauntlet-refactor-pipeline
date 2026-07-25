---
name: blind-gauntlet-refactor-pipeline
description: >-
  Use when the user wants to run the law-governed Blind Gauntlet
  Red-Yellow-Green-Refactor pipeline (20 Critics + 20 Verifiers + 10 Closer/Auditors
  gating a change through a 6-layer VM Conduit before merge), or asks to invoke the
  20-20-10 agent formation on a target file. Trigger: /blind-gauntlet-refactor-pipeline.
  IMPORTANT: agent scoring is still randomized and VM Conduit gates are still forced
  GREEN under --mock — never report scoring/conduit output as a real verification
  result. The GIT LAYER, however, is now REAL and non-reversible unless --no-git is
  passed: every run provisions an actual private GitHub repo (`gh repo create`), Phase
  YELLOW creates a real isolated git worktree in the target workspace, and the Queen's
  Chamber performs a real merge transaction (real `git merge --abort` on veto) and
  pushes the sealed result to the run repo. --no-git is the only true no-side-effect
  mode. See "Implementation Status" below for exactly what is real vs. simulated.
---

# Skill: Blind Gauntlet & Law-Governed Refactor Pipeline
`blind-gauntlet-refactor-pipeline`

A scaffold for a law-governed agentic pipeline modeling Red-Yellow-Green-Refactor TDD, Work Tree De-Noising (King's Prejudices), parallel double-blind evaluation (20 Critics vs. 20 Verifiers Gauntlet), and transactional merge (Queen's Chamber) with 10 Closer/Auditor Agents (20-20-10 formation).

---

## Implementation Status (read this first)

The **agent layer is simulated; the git layer is real** (as of 2026-07-25). Be precise about which is which:

- **Agent scoring is simulated.** The 50 personas are scored with randomized values (`random.randint`), not real model calls. There is no model backend. Running an agent phase (`green`, `gauntlet`, `merge`, `all`) **without** `--mock` exits with code 5 and a "not implemented" message.
- **The VM Conduit is bypassed in mock mode.** Layers Z/Y/X shell out to `eslint`/`tsc`/`vitest`, but in `--mock` their result is forced GREEN regardless of exit code. Layers B and 2 are largely hardcoded GREEN. Treat conduit output as a UI demo, not a real gate.

What *is* real — every item below performs actual side effects unless `--no-git` is passed:

- **Run repository provisioning.** `--phase red` (or `all`) calls `gh repo create <name> --private` and creates an actual private repo under the authenticated GitHub account (named `blind-gauntlet-run-<timestamp>-<target-file-slug>`); later phases reuse it via `.blind_gauntlet/runs.json` (per-workspace, gitignored).
- **Phase YELLOW worktree isolation.** A real `git worktree add -b gauntlet/<run-slug>` cut from the target workspace repo's current HEAD, placed under `.blind_gauntlet/worktrees/`. The minimal implementation is authored and committed inside that worktree; the user's checked-out branch is never touched.
- **The Queen's Chamber merge transaction.** Real `git checkout -B gauntlet/<run-slug>-txn <base>` + `git merge --no-commit --no-ff gauntlet/<run-slug>` inside the run worktree; the Closers audit the merged-but-unsealed tree; a veto executes a real `git merge --abort` (guarded `reset --hard` fallback); approval seals the merge and **pushes it to the run repo** (`HEAD:refs/heads/main`) through gh's credential helper. Success removes the worktree; any failure leaves it intact for inspection (exit 4/7/8).
- **Credential handling.** `GH_TOKEN` resolves from the skill-root `.env` (see `.env.example`) > ambient env > gh keyring login; it reaches subprocesses only via environment (never argv/URLs) and is registered with the Contex Wall scrubber. Also real, as before: path-sandboxing, the log scrubber, asyncio plumbing, persona loading.

To make the agent layer real, the work remaining is: wire a model backend into `PersonaEngine.run_persona_eval`'s live branch and stop forcing GREEN in `run_vm_conduit`.

---

## The 20-20-10 Agent Formation

The pipeline leverages an adversarial and coordinating formation of **50 specialized agents** to verify code quality and integrity:

1. **20 Parallel Critics (The Gauntlet)**: Focus on code aesthetics, lint hygiene, design systems, and compliance with the "King's Prejudices."
2. **20 Parallel Verifiers (The Gauntlet)**: Focus on functional verification, edge-case test generation, and correctness.
3. **10 Closer/Auditors (The Queen's Chamber)**: Focus on final integration validation, compile checks, and git merge safety.

```
       [ Specialized Agents (SA) ]
                    │  (Raw Outputs & Event Noise)
                    ▼
            [ CONTEXT WALL ] (Log Scrubber & Event Filter)
                    │  (Purified Signal)
                    ▼
           [ THE BLIND GAUNTLET ]
            ├── 20 Parallel Critics  (Design & Style)
            └── 20 Parallel Verifiers (Function & Correctness)
                    │
                    ▼ (Gauntlet Score >= 8.5)
          [ THE QUEEN'S CHAMBER ]
            └── 10 Closer/Auditors (Final Integration Audit)
                    │
                    ▼ (Strict 6-Layer VM Conduit Approved)
               [ git merge ] -> [ Sealed State ]
```

---

## The 6-Layer VM Conduit

All proposed code modifications must programmatically pass through the vertical conduit of the VM Stream. Each check runs sequentially:

* **Z (Syntax/Linter)**: Ensures code complies with modern ESLint and formatting standards with zero errors.
* **Y (Type Safety)**: Runs strict `tsc --noEmit` check to guarantee zero compilation warnings or type mismatches.
* **X (Unit Tests)**: Executes target-specific unit test suites (`vitest` or `pytest`) to verify that the failing test contract is now green.
* **S (Security)**: Scans modified diffs and logs for potential secret leaks, hardcoded credentials, or insecure command injections.
* **B (Build Validation)**: Triggers lightweight compilation check or Next.js layout validation to verify rendering.
* **2 (KISS Complexity)**: Measures code density (lines of code, function nesting, visual clutter). Enforces component simplicity (maximum 150 lines per component).

---

## State Transition Protocols

### Phase 1: RED (Interface Contract)
- **Objective**: Design the interface and write a failing test first.
- **Rigor**: 
  - The test *must* run and *must* throw an assertion failure matching the targeted feature interface.
  - Inject **King's Prejudices** (predefined architectural guidelines, typing boundaries) as static lints.

### Phase 2: YELLOW (Minimal Code & Isolation)
- **Objective**: Implement the absolute minimum code required to make the failing test pass.
- **Rigor**:
  - Code must be authored on an isolated Git worktree or branch.
  - All outputs and crash traces are filtered through the **Contex Wall** log scrubber to redact credentials and filter out noise.

### Phase 3: GREEN (Rigor & Verification)
- **Objective**: Compile type-safety and ensure all tests are green.
- **Rigor**:
  - Programmatically run layers **Z**, **Y**, **X**, and **S** of the VM Conduit.
  - Execute the **20-20 Gauntlet** (Critics & Verifiers) concurrently using asyncio and token-bucket API limiters. Average score must be $\ge 8.5/10$ with zero critical vetoes.

### Phase 4: REFACTOR & Merge (The Queen's Chamber)
- **Objective**: Re-organize layout, optimize performance, and transactionally merge.
- **Rigor**:
  - Run the **10 Closer/Auditor Agents** pass to confirm integration compliance.
  - Stage changes in a clean merge transaction. If the integration test fails, perform an automatic Git abort (`git merge --abort`) and trigger a Retry Loop with feedback (Max 3 attempts).

> **Status:** the git staging/merge/abort/push steps above are **executed for real** (skipped only under `--no-git`); the Closer scores that gate them are still simulated. See "Implementation Status" at the top.

---

## CLI Command Usage

Invoke the Python orchestrator script to manage the pipeline states:

```bash
# Setup RED failing test contracts (REAL side effect: creates a private run repo)
python scripts/run_pipeline.py --phase red --file <target_file>

# YELLOW: creates a REAL isolated git worktree on gauntlet/<run-slug>;
# author the minimal implementation inside it and commit there
python scripts/run_pipeline.py --phase yellow --file <target_file>

# Execute GREEN VM conduit and the 20-20 Gauntlet
# (--mock is currently required; live agents are not implemented)
python scripts/run_pipeline.py --phase green --file <target_file> --mock

# Queen's Chamber: REAL merge transaction + push to the run repo,
# gated by (still simulated) Closer scores
python scripts/run_pipeline.py --phase merge --file <target_file> --mock

# Fully offline demo: --no-git skips every real gh/git side effect
python scripts/run_pipeline.py --phase all --file tests/dummy.ts --mock --no-git
```

Run from the workspace being gated (the target file's repo). Auth: `GH_TOKEN` in the
skill-root `.env` (fine-grained PAT — Administration RW over all repos, Contents RW),
falling back to the ambient env var, then the gh CLI keyring login.
