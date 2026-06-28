# Configuration, Settings & Security Layer Design

This document details the configuration layer of the AI App Factory and the role & permission structure generated for target apps.

---

## 1. Configuration Layer Design (Frappe DocTypes)

Settings are managed via four dedicated Single DocTypes within the AI App Factory. This guarantees that all parameters are editable dynamically from the Desk UI, completely eliminating hardcoded configurations.

```text
┌────────────────────────────────────────────────────────────────────────┐
│                          Factory Settings                              │
│  - Concurrent jobs cap    - Base backup directory                      │
│  - Error logging retain   - Default bench location                     │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────┴─────────────────────────────────────┐
│                       AI Provider Settings                             │
│  - Active AI provider    - Encrypted API password keys                 │
│  - Model temperature     - Token cap thresholds                        │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────┴─────────────────────────────────────┐
│                      Generation Settings                               │
│  - Default naming prefix - Code compilation strictness level           │
│  - Self-healing try cap  - Automatic linting on/off flag               │
└──────────────────────────────────┬─────────────────────────────────────┘
                                   │
┌──────────────────────────────────┴─────────────────────────────────────┐
│                          Git Settings                                  │
│  - Default branch name   - Commit template strings                     │
│  - Commit author name    - Encrypted GitHub Personal Access Tokens     │
└────────────────────────────────────────────────────────────────────────┘
```

### Settings Schema Details

#### 1. Factory Settings (`Factory Settings`)
* **Fields**:
  * `concurrent_jobs_cap` (Int): Maximum concurrent generation background jobs.
  * `base_backup_dir` (Data): Target folder for rollbacks and backups.
  * `default_bench_path` (Data): Path to the bench root (e.g., `/home/frappe/frappe-bench`).
  * `enable_self_healing` (Check): Global on/off toggle for the self-healing engine.

#### 2. AI Provider Settings (`AI Provider Settings`)
* **Fields**:
  * `provider_name` (Select): `OpenAI`, `Gemini`, `Anthropic`.
  * `api_key` (Password): Encrypted password field using Frappe's security layer.
  * `api_endpoint` (Data, optional): Custom URL for proxy or local model deployment.
  * `default_model` (Data): Model identifier (e.g., `gemini-1.5-pro`, `gpt-4o`).

#### 3. Generation Settings (`Generation Settings`)
* **Fields**:
  * `app_prefix` (Data): Optional prefix for generated app names.
  * `self_healing_attempts_limit` (Int): Cap for automatic repairs (default `3`).
  * `auto_run_migrations` (Check): Run database migration immediately after installing the app.
  * `strict_verification` (Check): Abort app deployment if any verification check fails.

#### 4. Git Settings (`Git Settings`)
* **Fields**:
  * `default_git_branch` (Data): Default branch name (e.g., `main`).
  * `git_author_name` (Data): Author name for auto-commits.
  * `git_author_email` (Data): Author email for auto-commits.
  * `github_access_token` (Password): Encrypted token to initialize remote repos.

---

## 2. Role & Permission Generation

To ensure that generated apps remain **completely independent of the AI App Factory**, all roles and permissions are written directly into standard Frappe DocType files.

### 1. Generating Independent User Roles
* For every custom role declared in the AI JSON (e.g., `School Admin`, `Teacher`, `Student`), the **Role Generator** creates:
  * A standard Role configuration.
  * Writes it into the `[module]/role/[role_name].json` file of the generated app directory.
  * Upon installation on the target site, Frappe's framework automatically imports these roles, requiring zero external hooks.

### 2. Document Access Control (DocPerm)
* Inside the metadata JSON file of every generated DocType (`[doctype].json`), the engine populates the `permissions` array:
  ```json
  "permissions": [
    {
      "role": "School Admin",
      "read": 1,
      "write": 1,
      "create": 1,
      "delete": 1,
      "submit": 0,
      "cancel": 0,
      "amend": 0
    },
    {
      "role": "Student",
      "read": 1,
      "write": 0,
      "create": 0,
      "delete": 0
    }
  ]
  ```
* These permissions are parsed directly by Frappe's standard ORM and security layer at runtime. The generated app has no runtime dependencies on `ai_app_factory`.
