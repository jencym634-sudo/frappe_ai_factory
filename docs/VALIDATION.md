# Validation Layer Design

The **Validation Layer** acts as the gatekeeper of the AI App Factory generation pipeline. No JSON payload from an AI provider reaches the Generation Engine without passing through all verification checks. This prevents corrupt code, security vulnerabilities, database errors, and Frappe framework naming conflicts.

---

## 1. Validation Pipeline Flow

The Validation Layer is organized as a composite pipeline (`validators/base.py`). Each specific validator implements the `BaseValidator` interface and is executed sequentially. If any validator fails, it returns an invalid `ValidationResult` containing structural/semantic errors, immediately halting the pipeline.

```text
AI Response
    │
    ▼
┌────────────────────────┐
│  1. JSON Validator     │  --> Checks syntax, formatting, parses string to dict
└───────────┬────────────┘
            ▼
┌────────────────────────┐
│  2. Schema Validator   │  --> Validates against AI App JSON Schema (types, fields)
└───────────┬────────────┘
            ▼
┌────────────────────────┐
│  3. Naming Validator   │  --> Enforces naming conventions and length constraints
└───────────┬────────────┘
            ▼
┌────────────────────────┐
│  4. Duplicate Validator│  --> Checks duplicate DocTypes, modules, fields
└───────────┬────────────┘
            ▼
┌────────────────────────┐
│  5. Frappe Validator   │  --> Checks reserved SQL/Python keywords, field limits
└───────────┬────────────┘
            ▼
┌────────────────────────┐
│  6. Security Validator │  --> Detects prompt injection, malicious commands, bad logic
└───────────┬────────────┘
            ▼
┌────────────────────────┐
│ 7. Dependency Validator│  --> Validates required parent DocTypes & app imports
└───────────┬────────────┘
            ▼
┌────────────────────────┐
│  8. Business Validator │  --> Validates workflows, loops, and integrity
└───────────┬────────────┘
            │
            ▼
   Generation Engine
```

---

## 2. Validation Stages & Responsibilities

### Stage 1: JSON Validation (`input_validator.py`)
* **Objective**: Ensure the LLM output is a syntactically correct JSON string.
* **Responsibilities**:
  * Strips markdown decorators (e.g., ` ```json ` and ` ``` `).
  * Executes standard parser (`json.loads`).
  * Catches formatting errors (e.g., trailing commas, unescaped quotes).

### Stage 2: AI Schema Validation (`schema_validator.py`)
* **Objective**: Enforce the structural layout of the JSON response against the AI App Factory schema.
* **Responsibilities**:
  * Validates presence of top-level keys: `app_name`, `modules`, `doctypes`, `reports`, `workspaces`, `dashboards`.
  * Verifies data types (e.g., checking that `doctypes` is a list, and `fields` inside each DocType is a list of objects).
  * Enforces field attribute types: verifying that `fieldtype` is a valid Frappe fieldtype (e.g., `Data`, `Link`, `Select`, `Table`, `Int`, `Float`, etc.).

### Stage 3: Naming Validation (`frappe_validator.py`)
* **Objective**: Confirm naming conventions conform to both PEP8/Python standards and Frappe Desk layout guidelines.
* **Responsibilities**:
  * App Name: Checks snake_case format (e.g., `school_management`).
  * Module Name: Enforces PascalCase or Title Case folder-safe names (e.g., `AcademicPortal`).
  * DocType Name: Enforces singular, PascalCase words (e.g., `StudentAdmission`, NOT `student_admissions` or `Students`).
  * Field Names: Enforces lowercase snake_case (e.g., `first_name`, `admission_date`).
  * Enforces length constraints (DocType name must be less than 140 characters; field names under 64 characters to fit database index limitations).

### Stage 4: Duplicate Validation (`frappe_validator.py`)
* **Objective**: Prevent duplicate entity definitions which trigger build/database merge collisions.
* **Responsibilities**:
  * Checks that no two DocTypes have the same name in the JSON.
  * Checks that no two fields in the same DocType have duplicate `fieldname` values.
  * Queries target site database to ensure generated DocTypes do not conflict with core Frappe/ERPNext DocTypes (e.g., trying to generate a DocType named `User` or `Customer` will fail validation).

### Stage 5: Frappe Validation (`frappe_validator.py`)
* **Objective**: Enforce Frappe framework restrictions and DB reserved keywords.
* **Responsibilities**:
  * Prevents use of Python/SQL reserved keywords as fieldnames (e.g., `select`, `from`, `class`, `import`, `where`, `delete`, `table`).
  * Validates that standard Frappe tracking fields are not explicitly overwritten (e.g., `name`, `owner`, `creation`, `modified`, `modified_by`, `docstatus`).
  * Enforces database index limitations (maximum number of fields in a single DocType should not exceed 150 to prevent MariaDB row-size limits).

### Stage 6: Security Validation (`business_security.py`)
* **Objective**: Prevent prompt injection attacks and malicious logic injection.
* **Responsibilities**:
  * Scans generated script templates or custom code templates for system commands (e.g., `import os`, `subprocess.run`, `eval`, `exec`).
  * Rejects schema configurations attempting to modify system tables (`tabUser`, `tabSessions`) or execute raw SQL queries that are unsafe.
  * Strips/flags HTML/script injections inside field default values or web form headers.

### Stage 7: Dependency Validation (`dependency.py`)
* **Objective**: Verify references between DocTypes are complete and cyclical references are handled.
* **Responsibilities**:
  * Checks all `Link` and `Table` fields: ensures the `options` attribute points to a DocType that is either standard in Frappe (e.g., `User`, `File`) or is defined elsewhere in the incoming generation schema.
  * Resolves build order: constructs a dependency graph to ensure parent DocTypes are created before their child tables, and dependency-linked DocTypes are created first.

### Stage 8: Business Validation (`business_security.py`)
* **Objective**: Validate the logic flow of workflows, dashboards, and role permissions.
* **Responsibilities**:
  * Checks role mappings: ensures that every permission assigned in the DocType matches a role listed in the `roles` section.
  * Workflow integrity: confirms that workflow states have transitions and do not lead to dead-ends.
  * Child Table integrity: ensures child table DocTypes have `istable` set to `1` and parent DocTypes list them using the `Table` fieldtype.
