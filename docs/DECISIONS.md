# AI App Factory - DECISIONS.md

> **Architecture Decision Record (ADR)**
>
> Version: 1.0
>
> Last Updated: 2026-06-28
>
> This document records major engineering and architectural decisions made during the development of AI App Factory. Decisions should never be deleted. If a decision changes, add a new record explaining the change.

---

# ADR-001 — Clean Architecture

**Status**

Accepted

## Decision

The project will follow **Clean Architecture**.

## Reason

Clean Architecture provides:

* Long-term maintainability
* Low coupling
* High cohesion
* Easier testing
* Better scalability
* Easier replacement of components

## Consequences

Every module must have a single responsibility.

No layer may violate dependency direction.

---

# ADR-002 — Standalone Generated Applications

**Status**

Accepted

## Decision

Generated applications must be completely independent of AI App Factory.

## Reason

Generated applications should be installable on any Frappe Bench without requiring AI App Factory.

## Consequences

Generated applications:

* must not import AI App Factory
* must not depend on AI App Factory
* must contain their own metadata
* must contain their own roles
* must contain their own permissions

---

# ADR-003 — Dynamic Configuration

**Status**

Accepted

## Decision

Nothing should be hardcoded.

## Reason

Enterprise customers use different:

* AI providers
* Bench paths
* Site names
* Git providers
* Models
* Tokens

Hardcoding would make the platform unusable.

## Consequences

Everything must come from:

* Settings DocTypes
* Environment Variables
* User Input

---

# ADR-004 — Architecture Freeze

**Status**

Accepted

## Decision

The engineering blueprint is frozen.

## Reason

Constant redesign slows implementation and increases technical debt.

## Consequences

Architecture changes are allowed only when:

* critical bug discovered
* security issue
* scalability limitation

Otherwise implementation must follow the blueprint.

---

# ADR-005 — Dependency-First Development

**Status**

Accepted

## Decision

Modules will be implemented according to dependency order.

## Order

Model Layer

↓

Core Layer

↓

Services

↓

Managers

↓

AI Layer

↓

Validation Layer

↓

Generator Layer

↓

Workflow Layer

↓

Self-Healing

↓

Verification

↓

Frontend

## Reason

Higher-level modules depend on lower-level infrastructure.

---

# ADR-006 — File Size Standard

**Status**

Accepted

## Decision

Maximum source file length:

500 lines

Target:

200–300 lines

## Reason

Smaller files are:

* easier to review
* easier to test
* easier to maintain
* easier to refactor

---

# ADR-007 — Strong Typing

**Status**

Accepted

## Decision

Generic dictionaries should be replaced by strongly typed dataclasses wherever practical.

## Reason

Strong typing improves:

* IDE support
* readability
* maintainability
* compile-time checking
* testability

## Consequences

Models should use dedicated dataclasses instead of generic dictionaries.

---

# ADR-008 — Generic Serialization

**Status**

Accepted

## Decision

Serialization is handled by a dedicated `ModelSerializer`.

## Reason

Serialization is a separate responsibility.

Keeping it outside business models improves SRP compliance.

## Consequences

Business models must not contain:

* JSON serialization
* JSON deserialization
* persistence logic

---

# ADR-009 — Registry Pattern

**Status**

Accepted

## Decision

Registries will manage dynamic discovery of:

* AI Providers
* Validators
* Generators
* Templates

## Reason

Allows future extensions without modifying existing code.

Supports Open/Closed Principle.

---

# ADR-010 — Command Execution Isolation

**Status**

Accepted

## Decision

All operating system commands must pass through `CommandRunner`.

## Reason

Never expose direct `subprocess` usage throughout the application.

## Consequences

Only CommandRunner may execute:

* bench
* git
* python
* shell commands

Every other module delegates command execution.

---

# ADR-011 — Bench Abstraction

**Status**

Accepted

## Decision

Bench operations must be encapsulated inside `BenchService`.

## Reason

Managers should not know how bench commands work.

## Consequences

BenchService becomes the only layer responsible for:

* bench new-app
* bench new-site
* install-app
* migrate
* build
* export-fixtures

---

# ADR-012 — Self-Healing First

**Status**

Accepted

## Decision

Recoverable failures should be repaired automatically before failing the generation.

## Reason

AI-generated applications may contain minor errors.

Automatic recovery improves reliability.

## Consequences

Generation pipeline becomes:

Detect

↓

Classify

↓

Repair

↓

Retry

↓

Verify

↓

Rollback (only if necessary)

---

# ADR-013 — Verification Before Success

**Status**

Accepted

## Decision

Application generation is never considered successful until verification passes.

## Reason

File generation alone is insufficient.

The application must also:

* compile
* install
* verify
* initialize Git
* pass integrity checks

---

# ADR-014 — Git Integration

**Status**

Accepted

## Decision

Generated applications should be Git-ready immediately after creation.

## Reason

Developers should be able to:

* commit
* branch
* push
* collaborate

without manual setup.

---

# ADR-015 — Mandatory Unit Testing

**Status**

Accepted

## Decision

Every implementation module requires unit tests before approval.

## Minimum Standard

* Success cases
* Failure cases
* Edge cases
* Negative cases

Target Coverage

95%+

---

# ADR-016 — Senior Engineering Review

**Status**

Accepted

## Decision

Every completed module must undergo senior engineering review before being frozen.

## Review Includes

* Architecture
* SRP
* SOLID
* Naming
* Testing
* Security
* Scalability
* Performance
* Maintainability

No module is considered complete without review.

---

# ADR-017 — Documentation as First-Class Citizen

**Status**

Accepted

## Decision

Documentation evolves alongside implementation.

## Required Documents

* README.md
* PROJECT_HANDOFF.md
* PROJECT_STATE.md
* DECISIONS.md
* CHANGELOG.md

## Reason

A project should remain understandable even if the original developers are unavailable.

---

# Future Decisions

Add new ADRs here as the project evolves.

Example:

ADR-018

ADR-019

ADR-020

...

Never modify historical decisions.

Append new decisions instead.

---

# End of Document

This document is the permanent architectural decision log for AI App Factory and should accompany every major engineering milestone.
