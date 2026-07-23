---
name: blind-gauntlet-refactor-pipeline
description: >-
  Use when the user wants to run the law-governed Blind Gauntlet
  Red-Yellow-Green-Refactor pipeline (20 Critics + 20 Verifiers + 10 Closer/Auditors
  gating a change through a 6-layer VM Conduit before merge), or asks to invoke the
  20-20-10 agent formation on a target file. Trigger: /blind-gauntlet-refactor-pipeline.
  IMPORTANT: this is still largely a mock-mode simulation — agent scoring is
  randomized, VM Conduit gates are forced GREEN under --mock, and the Queen's Chamber
  merge/push steps are print() statements, not real git operations. One part IS real:
  every run provisions (or reuses) an actual private GitHub repo via `gh repo create`
  under the authenticated account — this is a genuine, non-reversible side effect on
  GitHub, not simulated, and happens regardless of --mock. Never report the scoring or
  merge output as a real verification result; state plainly that those parts are
  simulated. See "Implementation Status" below for exactly what is real vs. simulated.
---

# Skill: Blind Gauntlet & Law-Governed Refactor Pipeline
`blind-gauntlet-refactor-pipeline`

A scaffold for a law-governed agentic pipeline modeling Red-Yellow-Green-Refactor TDD, Work Tree De-Noising (King's Prejudices), parallel double-blind evaluation (20 Critics vs. 20 Verifiers Gauntlet), and transactional merge (Queen's Chamber) with 10 Closer/Auditor Agents (20-20-10 formation).

---

## Implementation Status (read this first)

This is currently a **mock-mode simulation**, not a working verification pipeline. Be precise about what runs today versus what is aspirational:

- **Agent scoring is simulated.** The 50 personas are scored with randomized values (`random.randint`), not real model calls. There is no model backend. Running an agent phase (`green`, `gauntlet`, `merge`, `all`) **without** `--mock` exits with code 5 and a "not implemented" message.
- **The VM Conduit is bypassed in mock mode.** Layers Z/Y/X shell out to `eslint`/`tsc`/`vitest`, but in `--mock` their result is forced GREEN regardless of exit code. Layers B and 2 are largely hardcoded GREEN. Treat conduit output as a UI demo, not a real gate.
- **The Queen's Chamber merge/push steps are not executed.** The `git checkout`/`git merge`/`git merge --abort`/`git push` lines are `print()` statements only. Nothing is branched, merged, rolled back, or pushed.

What *is* real: the path-sandboxing guard, the Contex Wall log scrubber (regex secret redaction), the asyncio concurrency/throttle plumbing, resource/persona loading, and **run repository provisioning**. `--phase red` (or `all`) calls `gh repo create <name> --private` and creates an actual private repo under the authenticated GitHub account (named `blind-gauntlet-run-<timestamp>-<target-file-slug>`); later phases for the same target file look it up from `.blind_gauntlet/runs.json` (per-workspace, gitignored) and reuse it rather than creating a duplicate. This runs unconditionally — it is not gated by `--mock`, and it is not currently wired to receive any pushed content (the merge/push step above still doesn't execute).

To make this a real pipeline, the work remaining is: wire a model backend into `PersonaEngine.run_persona_eval`'s live branch, stop forcing GREEN in `run_vm_conduit`, and replace the printed git checkout/merge/push lines with real `subprocess` git calls targeting the run repo that's already being provisioned.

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

> **Status:** the git staging/merge/abort/push steps described above are currently printed but **not executed** — the retry loop runs against simulated Closer scores only. See "Implementation Status" at the top.

---

## CLI Command Usage

Invoke the Python orchestrator script to manage the pipeline states:

```bash
# Setup RED failing test contracts
python scripts/run_pipeline.py --phase red --file <target_file>

# Verify minimal YELLOW implementation in isolated worktree
python scripts/run_pipeline.py --phase yellow --file <target_file>

# Execute GREEN VM conduit and the 20-20 Gauntlet
# (--mock is currently required; live agents are not implemented)
python scripts/run_pipeline.py --phase green --file <target_file> --mock

# Execute Queen's Chamber 10-Agent audit and (simulated) merge
python scripts/run_pipeline.py --phase merge --file <target_file> --mock

# Run a complete simulation loop using mocked agent scorecards
python scripts/run_pipeline.py --phase all --file tests/dummy.ts --mock
```
