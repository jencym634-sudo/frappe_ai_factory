# Verification Layer, Logging Layer & Testing Strategy

This document details the **Verification Layer**, the multi-channel **Logging Layer**, and the overall **Testing Strategy** for the system.

---

## 1. Verification Layer Design

The **Verification Layer** runs at the end of the generation process (and during Self-Healing repair cycles). It is designed as a series of checks that inspect the generated app assets.

```text
       [ Verification Pipeline ]
                  │
                  ├─► 1. Site Verification      (Site active & responsive)
                  ├─► 2. App Verification       (Code compiles, hooks.py valid)
                  ├─► 3. Module Verification    (Registered in modules.txt)
                  ├─► 4. Workspace Verification (JSON files structured & linked)
                  ├─► 5. Report Verification    (Script reports compile)
                  ├─► 6. Fixture Verification   (Custom fields in hooks export)
                  └─► 7. Git Verification       (Git init and branch clean)
```

### Verification Checks

#### 1. Site Verification (`validators/dependency.py`)
* Checks that the target site exists in the bench (`sites/` directory).
* Validates site connectivity by executing a fast database health check.
* Assures that target site is running compatible Frappe framework versions.

#### 2. App Verification (`managers/app_manager.py`)
* Verifies that the app path exists and contains standard folders.
* Compiles the generated Python controller files (`python -m compileall -q [app_path]`) to intercept syntax errors before bench load.
* Verifies that `hooks.py` parses as a valid Python dictionary structure.

#### 3. Module Verification (`generators/module.py`)
* Confirms that all generated directories have matching entries in `modules.txt`.
* Verifies `__init__.py` files are present in every subdirectory level.

#### 4. Workspace Verification (`generators/workspace_dash.py`)
* Inspects generated Workspace JSON files for layout syntax.
* Checks that link pathways reference valid DocTypes in the system.

#### 5. Report Verification (`generators/reports.py`)
* Performs a syntax check on Python data scripts (`[report].py`).
* Verifies the Javascript filters config contains valid Frappe control fields.

#### 6. Fixture Verification (`generators/fixtures_docs.py`)
* Confirms that Custom Fields and Property Setters generated are registered in `hooks.py` under the `fixtures` variable.

#### 7. Git Verification (`managers/git_manager.py`)
* Executes `git status` via the shell to confirm all files are checked into the repository.
* Confirms that a `.gitignore` has been successfully generated and excludes system-specific cache files.

---

## 2. Logging Layer Design

To facilitate diagnostics, the system maintains separate logging channels under `ai_app_factory/logs/[generation_id]/`:

1. **Generation Logs (`generation.log`)**: Tracks the overall state transitions of the workflow (e.g. `Initializing`, `Validating`, `Generating`, `Installing`, `Verifying`).
2. **Validation Logs (`validation.log`)**: Contains the raw and structured output of failed validation stages, including target schema violations and field errors.
3. **AI Logs (`ai.log`)**: Logs model inputs (compiled prompts), raw token counts, execution latency, and exact JSON responses returned by the provider.
4. **Self-Healing Logs (`self_healing.log`)**: Chronologically records all occurrences of recovery events: the intercepted stack trace, classification tags, applied code repairs, and retry statistics.
5. **Git Logs (`git.log`)**: Captures stdout and stderr from all executed Git command operations (`init`, `add`, `commit`, `remote add`, `push`).

---

## 3. Testing Strategy

The AI App Factory uses three distinct testing layers to ensure robustness.

```text
┌────────────────────────────────────────────────────────────────────────┐
│                      Unit Tests (Fast Execution)                       │
│  - Mock LLM responses with predefined JSON schemas                     │
│  - Mock subprocess runner for bench/git commands                       │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────┴─────────────────────────────────────┐
│                 Integration Tests (Staging Sandbox)                    │
│  - Executed on a sandbox site within the CI pipeline                   │
│  - Runs end-to-end generation from prompt to installation              │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────┴─────────────────────────────────────┐
│                     Self-Healing Chaos Mocks                           │
│  - Intentionally inject syntax/naming errors in mock schemas           │
│  - Verify that detector, classifier, and repairer recover automatically│
└────────────────────────────────────────────────────────────────────────┘
```

### Self-Healing Test Harness Example (Concept)
* **Test Case**: Simulates a schema with duplicate DocType entries.
* **Flow**:
  1. The test triggers generation with the faulty schema.
  2. The parser fails with a validation error.
  3. The Test Harness intercepts the error and routes it through the Self-Healing classifier.
  4. The classifier flags it as a `DuplicateDoctype` recoverable error.
  5. The repairer renames the secondary entity and retries.
  6. The test asserts that generation completes and both DocTypes exist in the final target workspace.
