# AI App Factory - PROJECT_HANDOFF.md

> **Master Engineering Handoff Document**
>
> Version: 1.0
>
> Status: Active
>
> This document is the primary handoff document for the AI App Factory project. It enables any engineer (or ChatGPT) to continue development without re-explaining the project.

---

# 1. Project Overview

## Project Name

**AI App Factory**

## Vision

AI App Factory is a production-grade AI-powered Frappe Application Generator capable of transforming natural language prompts into complete, installable, standalone Frappe applications.

The generated applications must behave exactly like applications created manually by experienced Frappe developers.

The generated applications must never depend on AI App Factory after generation.

---

# 2. Project Objectives

The system must:

* Understand natural language prompts.
* Analyze business requirements.
* Normalize requirements.
* Generate a structured application schema.
* Validate the generated schema.
* Display a preview before generation.
* Create Frappe applications dynamically.
* Create Frappe sites dynamically when required.
* Install generated applications automatically.
* Generate complete application metadata.
* Verify generated applications.
* Initialize Git repositories.
* Support GitHub push.
* Detect failures.
* Repair recoverable failures.
* Roll back unrecoverable failures.

---

# 3. Functional Scope

The generator should be capable of creating:

* Applications
* Modules
* DocTypes
* Child Tables
* Reports
* Script Reports
* Query Reports
* Dashboards
* Workspaces
* Roles
* Permissions
* Web Forms
* Print Formats
* Fixtures
* Hooks
* Documentation
* Tests
* Git Repository
* GitHub Remote

---

# 4. Core Principle

The generated application must be a completely independent Frappe application.

Example

User Prompt

> Build a School Management System.

Output

```
school_management/
```

NOT

```
ai_app_factory/
    school_management/
```

The generated application must not import or depend on AI App Factory.

---

# 5. Dynamic Configuration Philosophy

Nothing is hardcoded.

Everything is configurable.

Examples include:

* App Name
* App Title
* Site Name
* Bench Path
* AI Provider
* AI Model
* API Keys
* Git Repository
* GitHub Token
* Default Branch
* Workspace Names
* Module Names

Configuration comes from:

* User Input
* Settings DocTypes
* Environment Variables

Never hardcode production values.

---

# 6. Architecture Status

The architecture has been finalized.

It is considered frozen.

Changes are only allowed if:

* a critical architectural flaw is discovered
* scalability requires redesign
* security requires redesign

Otherwise implementation must follow the blueprint exactly.

---

# 7. Engineering Blueprint

The project blueprint consists of the following documents:

* README.md
* ARCHITECTURE.md
* PROJECT_STRUCTURE.md
* AI_ENGINE.md
* APP_GENERATION.md
* API_REFERENCE.md
* VALIDATION.md
* SELF_HEALING.md
* SECURITY.md
* TESTING.md
* ROADMAP.md

These documents define the official architecture.

---

# 8. Engineering Principles

The project follows:

* Clean Architecture
* SOLID
* Single Responsibility Principle (SRP)
* Dependency Injection where appropriate
* Registry Pattern
* Factory Pattern
* Strategy Pattern
* Separation of Concerns

No module should perform another module's responsibility.

---

# 9. Development Philosophy

Implementation follows **Dependency-First Development**.

Low-level infrastructure is implemented first.

Higher-level modules depend on completed lower-level modules.

Never reverse this order.

---

# 10. Module Dependency Order

## Sprint 1

### Model Layer

Completed

* GenerationContext
* GenerationResult
* VerificationResult
* ValidationResult
* RepairResult
* ExecutionMetrics
* GenerationTimestamps
* ModelSerializer

Status

Frozen

---

## Sprint 2

Core Layer

1. CommandRunner
2. BenchService

---

## Sprint 3

Managers

* SiteManager
* AppManager
* GitManager
* LoggingManager

---

## Sprint 4

AI Layer

* Requirement Analyzer
* Prompt Template Engine
* Template Library
* Provider Registry
* OpenAI Client
* Gemini Client
* Anthropic Client

---

## Sprint 5

Validation Layer

* Validator Registry
* Input Validator
* Schema Validator
* Naming Validator
* Dependency Validator
* Business Validator
* Security Validator

---

## Sprint 6

Generator Layer

* Module Generator
* DocType Generator
* Workspace Generator
* Report Generator
* WebForm Generator
* Print Format Generator
* Fixture Generator

---

## Sprint 7

Workflow Layer

* Generation Workflow
* Session Manager
* Queue Service
* State Service

---

## Sprint 8

Self-Healing Layer

* Detector
* Classifier
* Repair Engine
* Rollback Engine

---

## Sprint 9

Verification Layer

* Compilation Verification
* Site Verification
* Workspace Verification
* Git Verification

---

## Sprint 10

Frontend

* Dashboard
* Wizard
* Live Logs
* Preview Screen
* Settings
* History

---

# 11. Coding Standards

Maximum file size

500 lines

Target file size

200–300 lines

Requirements

* Strong typing
* Python dataclasses
* Complete docstrings
* Comprehensive unit tests
* No duplicated logic
* No circular imports
* No God classes
* Clear naming
* Small focused classes

---

# 12. Testing Policy

Every module requires:

* Unit Tests
* Edge Case Tests
* Error Tests
* Negative Tests

Target Coverage

95% or greater.

Coverage is not enough.

Code quality always takes priority.

---

# 13. Code Review Policy

Every implementation follows this lifecycle:

1. Architecture Review
2. Antigravity Prompt
3. Implementation
4. Senior Code Review
5. Refactoring (if required)
6. Approval
7. Freeze Module
8. Update PROJECT_STATE.md
9. Commit
10. Move to Next Module

Never skip these steps.

---

# 14. Responsibilities of ChatGPT

When assisting with this project, ChatGPT should act as:

* Principal Software Architect
* Senior Python Engineer
* Senior Frappe Framework Engineer
* Production Code Reviewer

Responsibilities include:

* Reviewing architecture
* Reviewing implementation
* Rejecting poor designs
* Suggesting improvements
* Generating Antigravity prompts
* Maintaining implementation order
* Protecting architecture consistency

---

# 15. Rules for Antigravity

Antigravity should:

* Implement only the requested module.
* Never redesign architecture.
* Never implement future modules.
* Respect file size limits.
* Follow SRP.
* Add type hints.
* Add documentation.
* Generate unit tests.
* Avoid placeholder code.
* Avoid TODO comments.

---

# 16. Required Project Documents

Maintain the following throughout development:

* PROJECT_HANDOFF.md
* PROJECT_STATE.md
* DECISIONS.md
* CHANGELOG.md

These documents must always reflect the current state of the project.

---

# 17. Starting a New Chat

To continue development in a new ChatGPT conversation:

1. Upload:

   * PROJECT_HANDOFF.md
   * PROJECT_STATE.md
   * DECISIONS.md (if updated)

2. Paste the continuation prompt.

3. Continue from the recorded sprint and module.

Do not redesign completed architecture.

Do not ask for project re-explanation unless essential information is genuinely missing.

---

# 18. Success Criteria

The project is considered complete when it can:

* Accept natural language prompts.
* Build complete standalone Frappe applications.
* Create or reuse target sites.
* Install generated applications.
* Validate outputs.
* Self-heal recoverable failures.
* Roll back unrecoverable failures.
* Initialize Git.
* Push to GitHub.
* Produce production-ready, maintainable applications following Frappe best practices.

---

# End of Document

This document is the permanent engineering handoff guide for AI App Factory.

It should evolve only when the project's engineering philosophy or workflow changes.
