# Skill: Blind Gauntlet & Law-Governed Refactor Pipeline
`blind-gauntlet-refactor-pipeline`

A law-governed agentic pipeline enforcing Red-Yellow-Green-Refactor TDD, Work Tree De-Noising (King's Prejudices), parallel double-blind evaluation (20 Critics vs. 20 Verifiers Gauntlet), and secure transactional merge (Queen's Chamber) with 10 Closer/Auditor Agents (20-20-10 formation).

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

---

## CLI Command Usage

Invoke the Python orchestrator script to manage the pipeline states:

```bash
# Setup RED failing test contracts
python scripts/run_pipeline.py --phase red --file <target_file>

# Verify minimal YELLOW implementation in isolated worktree
python scripts/run_pipeline.py --phase yellow --file <target_file>

# Execute GREEN VM conduit and the 20-20 Gauntlet
python scripts/run_pipeline.py --phase green --file <target_file>

# Execute Queen's Chamber 10-Agent audit and Transactional Merge
python scripts/run_pipeline.py --phase merge --file <target_file>

# Run a complete simulation loop using mocked agent scorecards
python scripts/run_pipeline.py --phase all --file tests/dummy.ts --mock
```
