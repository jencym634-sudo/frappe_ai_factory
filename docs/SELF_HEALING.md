# Self-Healing Architecture Design

The **Self-Healing Engine** is a fault-tolerance subsystem that ensures the generation pipeline is highly resilient. When a step in the generation or installation process fails, the system does not crash or leave the system in an inconsistent state. Instead, it enters a structured recovery loop.

---

## 1. The Self-Healing Lifecycle

```text
       [ Pipeline Failure Detected ]
                     │
                     ▼
             ┌───────────────┐
             │    DETECT     │  --> Inspects stack traces, stdout/stderr, DB logs
             └───────┬───────┘
                     ▼
             ┌───────────────┐
             │   CLASSIFY    │  --> Categorizes error; Decides: Recoverable?
             └───────┬───────┘
                     ├──────────────────────────────┐
                     ▼ (Yes)                        ▼ (No)
             ┌───────────────┐              ┌───────────────┐
             │    REPAIR     │              │   ROLLBACK    │ --> Reverts DB & Files
             └───────┬───────┘              └───────┬───────┘
                     ▼                              ▼
             ┌───────────────┐              ┌───────────────┐
             │     RETRY     │              │  FAIL & LOG   │ --> Raises SelfHealingFailure
             └───────┬───────┘              └───────────────┘
                     ▼
             ┌───────────────┐
             │    VERIFY     │  --> Reruns Verification Suite
             └───────────────┘
```

---

## 2. Phase Breakdown

### Phase 1: Detect (`self_healing/detector.py`)
* **Objective**: Intercept and parse anomalies during execution.
* **Mechanisms**:
  * **System Exceptions**: Captures Python stack traces during schema parsing or generator file writes.
  * **Shell Execution Failures**: Parses stderr of `bench` commands (e.g. `bench install-app`, `bench migrate`).
  * **Database Log Diagnostics**: Monitors database lock limits or schema sync crashes.
  * **JSON Syntactic Errors**: Captures JSON decoding exceptions from the AI Layer.

### Phase 2: Classify (`self_healing/classifier.py`)
* **Objective**: Determine the root cause and whether the failure can be automatically repaired.
* **Classification Rules**:
  * **Recoverable Errors**:
    * *AI Schema Syntax*: Trailing commas, missing curly braces in AI JSON output.
    * *Circular References*: DocType A links to B, B links to A, and build sequence fails.
    * *Reserved Keyword Collision*: A generated field name uses `select` or `table`.
    * *Naming Length Overruns*: Fieldnames or DocType filenames exceeding boundaries.
    * *Missing Roles*: A permission rule references a Role that doesn't exist on the target site.
    * *Failed Migrations*: Site database synchronization fails due to minor schema mismatches.
  * **Unrecoverable Errors**:
    * *Authentication Failures*: Invalid AI API Key or bad proxy configuration.
    * *Out of Disk Space / Memory*: OS-level resource starvation.
    * *Missing Python Dependencies*: Frappe core package versions missing.

### Phase 3: Repair (`self_healing/repairer.py`)
* **Objective**: Apply automated correction strategies based on the error classification.
* **Repair Strategies**:
  * **JSON Repair Protocol**:
    * *Step 1*: Applies heuristic regex parsing (e.g., closing open brackets, stripping invalid control characters).
    * *Step 2 (LLM Feedback)*: If regex fails, sends a fast, localized "healing prompt" to the AI Provider, detailing the syntax error and requesting a clean JSON block.
  * **Reserved Keyword Patching**: Appends a safe suffix to the fieldname (e.g., changing field `select` to `select_option` or `from` to `from_date`).
  * **Circular Dependency Ordering**: Adjusts the installation order or splits fields into a temporary dynamic custom field fixture applied post-sync.
  * **Schema Refactoring**: Automatically truncates names exceeding length boundaries and logs the rewrite in the `GenerationContext`.
  * **Role Provisioning**: Automatically generates missing standard User Roles in the target database before migrating.

### Phase 4: Retry (`self_healing/repairer.py`)
* **Objective**: Resume the workflow after the patch is applied.
* **Mechanisms**:
  * The orchestrator resets the specific step's status in `GenerationContext`.
  * Reruns the generator using the updated, repaired schema.
  * Limits retries to a maximum of **3 attempts per step** to prevent infinite loops.

### Phase 5: Rollback (`self_healing/rollback.py`)
* **Objective**: In case of unrecoverable errors or failed retries, clean up all generated files and database transactions.
* **Rollback Rules**:
  * **File System Rollback**:
    * The `GitManager` executes `git reset --hard HEAD` and `git clean -fd` within the generated application folder, removing all uncommitted files.
    * If the app was newly initialized, deletes the entire app subdirectory.
  * **Database Rollback**:
    * Drops any newly created MariaDB tables matching `tab[DocType]` for DocTypes that failed verification.
    * Removes entries from `tabDocType`, `tabCustom Field`, `tabProperty Setter` related to the failed run.
  * **Site Registry Rollback**:
    * If the site was created during this run, it uninstalls the app and drops the database for the site if the user configuration requests deletion on failure.

### Phase 6: Verify (`self_healing/detector.py`)
* **Objective**: Rerun the verification checklist on the repaired environment.
* **Execution**: Calls the **Verification Layer** to run validations on the regenerated module, verifying metadata integrity before marking the repair phase as successful.
