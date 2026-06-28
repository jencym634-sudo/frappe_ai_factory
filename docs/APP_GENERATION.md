# Generation Engine & Preview Workflow Design

The **Generation Engine** translates a validated JSON application schema into a fully structured, independent Frappe application. 

---

## 1. The Preview Workflow

To avoid executing destructive shell operations or initializing Git states on invalid assumptions, the system implements a **Preview Workflow** before running any commands.

```text
[ LLM Output ] ──> [ Validation Layer ] ──> [ Generate Preview State ]
                                                      │
                                                      ▼
[ Confirm / Modify ] <── [ WebSocket Notification ] <── [ Desk UI Preview Screen ]
         │
         ▼
[ Executing Bench Commands & App Generation ]
```

### Preview Lifecycle
1. The AI Provider generates the app structure.
2. The Validation Layer validates the output.
3. The Orchestrator saves the schema to a temporary file (`/tmp/preview_<generation_id>.json`) and updates `GenerationContext.status` to `Awaiting Approval`.
4. A WebSocket message (`ai_app_factory_preview_ready`) is emitted to the Desk UI.
5. The UI displays the **Preview Screen**, rendering a visual tree of the proposed application (Modules, DocTypes, Child Tables, Workspaces, Reports).
6. The user has two options:
   * **Approve & Build**: Invokes `/api/method/ai_app_factory.api.generation_routes.approve_generation` which resumes the background job thread.
   * **Modify Prompt / Cancel**: Discards the context or accepts feedback input to adjust the generation prompt.

---

## 2. Code Generation Engine Sub-components

Once approved, the engine starts writing to the target app directory (`generators/*`).

### 1. Module Generator (`generators/module.py`)
* **Task**: Creates module directories in the generated app (e.g. `school_management/school_management/academic_portal`).
* **Implementation**: Creates the directory, registers it in `modules.txt`, and generates the default `__init__.py` files.

### 2. DocType & Child Table Generator (`generators/doctype.py`)
* **Task**: Creates the metadata JSON files for DocTypes and Child Tables.
* **Implementation**:
  * For standard DocTypes: Writes `[doctype].json` into `[module]/doctype/[doctype]/[doctype].json` with `istable: 0`.
  * For Child Tables: Writes JSON with `istable: 1` and `custom: 0`.
  * Automatically sets standard tracking columns (`name`, `owner`, `creation`, etc.) and field lists.
  * Writes a minimal Python controller boilerplate (`[doctype].py`) and JS handler (`[doctype].js`).

### 3. Role & Permission Generator (`generators/roles_permissions.py`)
* **Task**: Generates security metadata.
* **Implementation**:
  * Creates custom `Role` entries if required.
  * Adds custom permissions inside the DocType's JSON file (`permissions` array) containing access flags (`read`, `write`, `create`, `delete`, `submit`, `cancel`, `amend`).

### 4. Workspace & Dashboard Generator (`generators/workspace_dash.py`)
* **Task**: Generates workspace layouts and analytic charts.
* **Implementation**:
  * Workspace: Writes workspace JSON configs specifying menu links, quick entries, and cards.
  * Dashboard: Writes Dashboard metadata linking to custom reports and charts.

### 5. Report Generator (`generators/reports.py`)
* **Task**: Generates standard Script/Query/Script Report configurations.
* **Implementation**: Creates a folder in `[module]/report/[report_name]` containing the `.json`, `.py` (for data generation), and `.js` (for filters) files.

### 6. Print Format Generator (`generators/print_format.py`)
* **Task**: Generates standard print templates for transaction documents.
* **Implementation**: Generates a standard Jinja2 print template (`.html` and `.json`) linked to the respective DocType.

### 7. Web Form Generator (`generators/web_form.py`)
* **Task**: Generates public-facing HTML web forms.
* **Implementation**: Creates Web Form JSON configurations mapping fields from the database to clean web layouts.

### 8. Fixture Generator (`generators/fixtures_docs.py`)
* **Task**: Configures app fixtures.
* **Implementation**:
  * Writes default fixtures configuration in `hooks.py` (e.g. exporting custom fields, property setters).
  * Writes default fixture JSON structures in the app's `fixtures/` directory.

### 9. Documentation Generator (`generators/fixtures_docs.py`)
* **Task**: Generates user and developer guides.
* **Implementation**: Writes a detailed `README.md`, developer guides under the `docs/` folder, and inline docstrings/type annotations in python files.
