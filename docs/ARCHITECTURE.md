# Core System Architecture

This document details the software architecture, data models, exception handling, and orchestration flows of the **AI App Factory**.

---

## 1. Architectural Philosophy (Clean Architecture & SOLID)

To guarantee that the generation engine remains robust and extensible, the system is designed using **Clean Architecture** principles. We separate our software into layers with strict dependency rules: core logic does not know about databases, web frameworks, or LLM providers.

```text
+-------------------------------------------------------------------+
|                           UI / API Layer                          |
|             (Desk Wizard, REST routes, Whitelisted APIs)          |
+------------------------------------+------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------+
|                        Workflow Orchestration                     |
|           (GeneratorWorkflow - Coordinates the high-level flow)   |
+------------------------------------+------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------+
|                        Manager Layer                              |
|   (AppManager, SiteManager, GitManager, LoggingManager, AIProvider)|
+------------------------------------+------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------+
|                        Domain / Data Models                       |
|   (GenerationContext, GenerationResult, ValidationResult, etc.)   |
+-------------------------------------------------------------------+
```

### Module Types and Responsibilities
1. **Workflows**: Coordinate the sequence of operations (e.g. Validation $\rightarrow$ App Creation $\rightarrow$ Generation $\rightarrow$ Verification). They maintain state and execute the pipeline steps.
2. **Managers**: Specialized orchestrators for a specific subsystem domain (e.g., GitManager executes shell-based git commands; SiteManager discovered/verifies/creates sites).
3. **Services**: Stateless utility classes that perform background tasks (e.g. queue management, socket-based realtime notifications).
4. **Generators**: Transform abstract JSON schemas into Frappe code and metadata files (e.g., DocType JSON files, custom scripts, Python controller files).
5. **Validators**: Inspect inputs, schemas, and dependencies to prevent syntax or business logic issues.
6. **Data Models**: Immutable/structured data models representing inputs, results, and execution checkpoints.

---

## 2. Data Models (Structured Data Layer)

To avoid raw dictionary passing which introduces key-error bugs, the system defines strict, serializable data structures using Typed Dicts or Pydantic-like dataclasses:

### `GenerationContext` (Central Request Object)
Passed across all managers, validators, and generators.
* **Fields**:
  * `generation_id` (str): Unique UUID for this generation request.
  * `app_name` (str): Name of the app to create (e.g., `school_management`).
  * `app_title` (str): Human-friendly title (e.g., `School Management`).
  * `target_site` (str): Frappe site to install the app on (e.g., `school.local`).
  * `ai_provider` (str): Target LLM provider (e.g., `openai`, `gemini`).
  * `api_key` (str): Secure, decypted API key.
  * `user_prompt` (str): Raw user instructions.
  * `bench_path` (str): Path of the current Frappe bench.
  * `status` (str): Current workflow status (`Pending`, `Validating`, `Generating`, `Verifying`, `Healing`, `Failed`, `Success`).
  * `app_directory` (str): Absolute local path of the generated app directory.
  * `current_step` (str): Active workflow step (e.g., `generate_doctypes`).
  * `progress_percent` (int): Number from 0 to 100 representing generation completion.

### `GenerationResult`
Returned by the Generation Engine workflow upon completion or failure.
* **Fields**:
  * `generation_id` (str): UUID reference.
  * `success` (bool): True if app was successfully generated, installed, and verified.
  * `error_message` (str, optional): Main error details if failed.
  * `generated_modules` (list[str]): List of generated Frappe modules.
  * `generated_doctypes` (list[str]): List of generated DocTypes.
  * `git_commit_hash` (str, optional): Target commit ID after success.
  * `duration_seconds` (float): Total processing time.

### `ValidationResult`
Returned by the validation layer.
* **Fields**:
  * `is_valid` (bool): True if validation passed.
  * `errors` (list[dict]): List of objects containing `field`, `error_type`, and `message`.
  * `sanitized_schema` (dict, optional): Cleaned, parsed JSON representing application architecture.

### `RepairResult`
Returned by the Self-Healing engine after recovery.
* **Fields**:
  * `repaired` (bool): True if healing succeeded.
  * `error_class` (str): Classification of error (e.g., `SyntaxError`, `DuplicateDoctype`).
  * `repair_action` (str): Description of the patch applied.
  * `new_schema` (dict, optional): Modified JSON schema if modified during repair.

### `VerificationResult`
Returned by the Verification layer.
* **Fields**:
  * `passed` (bool): Verification status.
  * `failures` (list[dict]): Objects detailing failing components (`component_type`, `identifier`, `error_message`).

---

## 3. Exception Hierarchy

All custom errors derive from a base application exception, allowing clean, specific try-except capture blocks.

```text
AppFactoryError (Base Exception)
├── ValidationFailedError (Input or Schema validation failed)
├── ConfigurationError (Invalid provider, missing API key, or bad environment)
├── AIProviderError (Rate limits, token limits, or invalid model response)
├── BenchCommandError (Failure executing bench commands: app create, site create, etc.)
│   ├── SiteCreationError
│   ├── AppInstallationError
│   └── DatabaseMigrationError
├── CodeGenerationError (Invalid JSON template generation, directory creation failure)
├── SelfHealingFailure (Self-Healing attempt failed to recover or classify error)
├── GitIntegrationError (Failed git init, commit, or branch push)
└── VerificationFailedError (Post-generation verification checklist did not pass)
```

---

## 4. Communication & SRP Flow (SRP Enforcement)

To communicate between layers while keeping files under 500 lines and maintaining the Single Responsibility Principle:
1. **No direct couplings**: Managers do not talk directly to other managers.
2. **Context Passing**: The `GenerationContext` is updated statefully as it moves through the Orchestrator, but individual managers return immutable "Result" objects (`ValidationResult`, `VerificationResult`).
3. **Event Notification**: Managers publish execution milestones via the `LoggingManager` and `realtime` events. They do not write frontend code or interface with WebSocket libraries directly.

### Request Flow Diagram
```text
  [ User Action ]
         │
         ▼
 ┌───────────────┐
 │ API Layer     │  --> Validates API auth, enqueues request
 └───────┬───────┘
         │  (GenerationContext)
         ▼
 ┌───────────────┐
 │ Generator     │  --> Coordinates high-level state machine
 │ Workflow      │
 └───────┬───────┘
         │
         ├───────────────────────┬────────────────────────┬──────────────────────┐
         ▼                       ▼                        ▼                      ▼
 ┌───────────────┐       ┌───────────────┐        ┌───────────────┐      ┌───────────────┐
 │ Validation    │       │ App / Site    │        │ Generation    │      │ Self-Healing  │
 │ Layer         │       │ Managers      │        │ Engine        │      │ Engine        │
 └───────────────┘       └───────────────┘        └───────────────┘      └───────────────┘
   (Verify inputs,         (Bench/Site             (Writes code,          (Detects and
    schema, keys)           execution)              configs, docs)         repairs failures)
```

---

## 5. Background Job & Realtime Progress Architecture

Since app generation involves spawning system subprocesses (such as `bench new-app`, `bench new-site`, `bench install-app`, and `pip install`), it is a blocking operation. The architecture runs the flow entirely inside **Frappe Background Jobs**.

### Job Enqueuing Workflow
1. User clicks **Generate App** in the Desk interface.
2. The REST API endpoint receives inputs, maps them to a `GenerationContext` data model.
3. The API invokes `frappe.enqueue` pointing to `ai_app_factory.workflows.generator_workflow.execute_generation_job`.
   - **Queue name**: `long` (prevents interference with fast system emails/events).
   - **Timeout**: 1800 seconds (30 minutes to allow site compilation).
4. The API returns a successful JSON response containing the `generation_id` and the initial pending status.

### Realtime Communication Protocol
1. As the orchestrator transitions from `Validating` to `Creating Site` to `Generating Code`, it invokes `LoggingManager.log_step(context, progress_percent, message)`.
2. The `LoggingManager` writes the log line to `ai_app_factory/logs/<generation_id>.log` on disk.
3. Simultaneously, it fires `frappe.publish_realtime` to push progress updates:
   - **Event Name**: `ai_app_factory_progress`
   - **Payload**:
     ```json
     {
       "generation_id": "uuid-string",
       "step": "generate_doctypes",
       "progress_percent": 45,
       "message": "Generating DocType configuration files for Student, Teacher...",
       "status": "Generating"
     }
     ```
4. The client Desk UI listens to this event on the Socket.io connection and updates the Progress Bar and Realtime Logs Console accordingly.

---

## 6. System Class Interaction Diagram

```text
┌────────────────────────┐         ┌────────────────────────┐
│   GeneratorWorkflow    │ ──────> │   GenerationContext    │ (State Carrier)
└───────────┬────────────┘         └────────────────────────┘
            │
            ├───────────────> [1. Validators] ───> input_validator.py, schema_validator.py
            │
            ├───────────────> [2. Managers]   ───> site_manager.py, app_manager.py, git_manager.py
            │
            ├───────────────> [3. AIProvider] ───> provider_factory.py ──> client_interface.py
            │
            ├───────────────> [4. Generators] ───> doctype.py, workspace_dash.py, web_form.py
            │
            ├───────────────> [5. Verification]───> site_verification, app_verification
            │
            └───────────────> [6. SelfHealing] ───> detector.py, classifier.py, repairer.py
```

---

## 7. Sequence Diagram (Successful Generation Flow)

```text
User UI           API Layer       Workflow      AI Provider      App/SiteMgr      GitManager
   │                  │               │               │               │               │
   │─── Generate ────>│               │               │               │               │
   │    App request   │── Enqueue ───>│               │               │               │
   │                  │   job & return│               │               │               │
   │<── Ref ID ───────│   202 Accepted│               │               │               │
   │                  │               │               │               │               │
   │                  │               │── Get Schema ─>               │               │
   │                  │               │<── JSON Schema│               │               │
   │                  │               │               │               │               │
   │                  │               │── Check/Create Site/App ─────>│               │
   │                  │               │<── Success ───────────────────│               │
   │                  │               │               │               │               │
   │                  │               │── Write Code & Config Files ─>│               │
   │                  │               │<── Success ───────────────────│               │
   │                  │               │               │               │               │
   │                  │               │── Init Git & Commit ─────────────────────────>│
   │                  │               │<── Commit Hash ──────────────────────────────│
   │                  │               │               │               │               │
   │<── Web Socket ───│<── Realtime ──│── Verification passed         │               │
   │    Completed     │    Update     │               │               │               │
```
