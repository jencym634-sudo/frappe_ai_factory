# Project & Package Structure

This document outlines the complete folder and package structure of the **AI App Factory** application, adhering to Clean Architecture and strict SOLID principles (particularly Single Responsibility).

---

## 1. Directory Structure Layout

The project follows the standard Frappe App structure, but is highly structured internally to prevent code duplication, enforce the Single Responsibility Principle (SRP), and limit each source file's size to **under 500 lines (target: 200–350 lines)**.

```text
ai_app_factory/
├── ai_app_factory/             # Core Python App Namespace
│   ├── ai/                     # AI Translation & Prompt Layer
│   │   ├── __init__.py
│   │   ├── provider_factory.py # Dynamically instantiates OpenAI, Anthropic, Gemini, etc.
│   │   ├── client_interface.py # Abstract Base Class (ABC) for AI clients
│   │   ├── openai_client.py    # OpenAI concrete wrapper
│   │   ├── anthropic_client.py # Anthropic concrete wrapper
│   │   ├── gemini_client.py    # Gemini concrete wrapper
│   │   └── prompt_template.py  # Prompt compiler & template manager
│   ├── api/                    # API Interface Layer (External REST/Whitelisted endpoints)
│   │   ├── __init__.py
│   │   ├── generation_routes.py# Whitelisted endpoints for app generation flow
│   │   ├── site_routes.py      # Whitelisted endpoints for site operations
│   │   └── settings_routes.py  # Whitelisted endpoints for config retrieval
│   ├── config/                 # Static & Dynamic Configs (Settings wrapper)
│   │   ├── __init__.py
│   │   └── config_manager.py   # Safe lookup for API Keys, Providers, Git Settings
│   ├── constants/              # System-wide Enums & Static Mappings
│   │   ├── __init__.py
│   │   └── schema_keys.py
│   ├── core/                   # Shared Core Logic (Helpers, Bench execution wrapper)
│   │   ├── __init__.py
│   │   ├── bench_runner.py     # Shell Execution wrapper with stdout/stderr capture
│   │   └── file_handler.py     # OS/JSON file read/write operations
│   ├── exceptions/             # Structured Exception Hierarchy
│   │   ├── __init__.py
│   │   └── base.py             # Custom Exception classes
│   ├── generators/             # Generation Engine Sub-components
│   │   ├── __init__.py
│   │   ├── base.py             # ABC for code/configuration generators
│   │   ├── module.py           # Module Directory generator
│   │   ├── doctype.py          # DocType and Child Table generator
│   │   ├── roles_permissions.py# Roles and Custom DocPerm generator
│   │   ├── workspace_dash.py   # Workspaces and Dashboards generator
│   │   ├── reports.py          # Report generator
│   │   ├── print_format.py     # Print Format HTML/Jinja generator
│   │   ├── web_form.py         # Web Form JSON generator
│   │   └── fixtures_docs.py    # Fixtures (custom_field) and Markdown Docs generator
│   ├── installers/             # Site & App installer workflows
│   │   ├── __init__.py
│   │   ├── app_installer.py    # App installation automation
│   │   └── site_installer.py   # Bench site creation automation
│   ├── managers/               # Orchestration & Integration Managers
│   │   ├── __init__.py
│   │   ├── app_manager.py      # CRUD for apps (create, install, upgrade, uninstall)
│   │   ├── site_manager.py     # CRUD for sites (create, discovery, health check)
│   │   ├── git_manager.py      # Git wrapper (git init, commit, status, push)
│   │   └── logging_manager.py  # Logging multiplexer (disk, realtime, DocType logs)
│   ├── models/                 # Pure Data Classes (Validation & Serialization)
│   │   ├── __init__.py
│   │   ├── context.py          # GenerationContext definition
│   │   ├── result.py           # GenerationResult, VerificationResult, etc.
│   │   └── validation_res.py   # ValidationResult & RepairResult
│   ├── self_healing/           # Error Classification & Recovery Engine
│   │   ├── __init__.py
│   │   ├── detector.py         # Inspects stack traces, build failures, json errors
│   │   ├── classifier.py       # Determines if error is recoverable, maps to Repairer
│   │   ├── repairer.py         # Fixes JSON files, schema naming, database constraints
│   │   └── rollback.py         # Transactional folder & DB cleanup
│   ├── services/               # Internal business services
│   │   ├── __init__.py
│   │   ├── queue_service.py    # Interfaces with Frappe Queue / background jobs
│   │   └── state_service.py    # Generation phase progress tracking
│   ├── utils/                  # Utility helpers
│   │   ├── __init__.py
│   │   └── string_helpers.py
│   ├── validators/             # Validation Layer Sub-validators
│   │   ├── __init__.py
│   │   ├── base.py             # BaseValidator interface
│   │   ├── input_validator.py  # Basic JSON structure & inputs check
│   │   ├── schema_validator.py # AI JSON schema completeness & type checks
│   │   ├── business_security.py# Security & Business logic validation
│   │   ├── frappe_validator.py # Reserved keywords, name length validation
│   │   └── dependency.py       # App dependencies checks
│   └── workflows/              # Orchestrator of the entire process
│       ├── __init__.py
│       └── generator_workflow.py # Core orchestrator (Manager of managers)
│
├── docs/                       # Engineering Blueprint & Documentation
├── public/                     # Assets, icons, and frontend desk code
└── tests/                      # Testing suites (Unit, Integration, Mocks)
```

---

## 2. File and Package Rules

To maintain high code quality and strict modularity, all developers must adhere to the following package-level rules:

1. **Max File Length**: No file (including validators, generators, and managers) shall exceed **500 lines**. The ideal length is **200–350 lines**. If a file grows beyond 350 lines, it must be refactored by splitting sub-responsibilities into helper classes or specialized files.
2. **Strict imports (No Circular Dependencies)**:
   - Managers may import services, validators, and generators.
   - Validators, generators, and services **must never** import managers.
   - Core wrappers (`bench_runner`, `file_handler`) must have zero dependencies on other app modules.
3. **No God Classes**: Orchestrators (such as `generator_workflow.py`) must contain *only* high-level flow logic. They delegate all low-level activities (like executing git commands, creating directories, and sending LLM API requests) to specialized managers and services.
4. **Python Type Annotations**: Every method signature must specify argument and return type hints to prevent structural bugs.
