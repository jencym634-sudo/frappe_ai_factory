# AI App Factory: Complete Engineering Blueprint

Welcome to the **AI App Factory** Engineering Blueprint. This is a production-grade, enterprise-ready, code-free architectural specification for an AI-powered Frappe Application Generator. 

This system does not simply generate standalone DocTypes. Instead, it generates complete, fully functional, self-contained, and independent Frappe applications that can be immediately installed on any target Frappe site, with zero runtime dependency on the AI App Factory itself.

---

## Blueprint Navigation

To read the specific architectural details, please navigate to the corresponding files:

| Document | Description | Key Architectural Components Included |
| :--- | :--- | :--- |
| **[PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)** | Directory & Module Layout | Folder/Package structures, file length limits (<500 lines), module responsibilities. |
| **[ARCHITECTURE.md](ARCHITECTURE.md)** | Core Architecture & Flow | Clean Architecture, Class Interaction, Request/Sequence Diagrams, Data Models (`GenerationContext`, etc.), Exception Hierarchy, Background Jobs. |
| **[VALIDATION.md](VALIDATION.md)** | Multi-Stage Validation Layer | JSON, AI Schema, Business, Security, Frappe, Dependency, Duplicate, and Naming validations. |
| **[SELF_HEALING.md](SELF_HEALING.md)** | Fault Tolerance & Recovery | Self-healing architecture: Detect $\rightarrow$ Classify $\rightarrow$ Repair $\rightarrow$ Retry $\rightarrow$ Rollback $\rightarrow$ Verify. |
| **[AI_ENGINE.md](AI_ENGINE.md)** | AI Translation Layer | Prompt Template Architecture, AI Provider Settings, Schema definition, model-agnostic translation. |
| **[APP_GENERATION.md](APP_GENERATION.md)** | Generation Engine | Generation of DocTypes, Web Forms, Print Formats, Reports, Workspaces, Dashboards, and the Preview Workflow. |
| **[API_REFERENCE.md](API_REFERENCE.md)** | API & Backend Interfaces | API endpoints, whitelisted methods, authentication, and communication protocols. |
| **[SECURITY.md](SECURITY.md)** | Configuration & Roles | Factory Settings, Git Settings, AI Provider Settings, and Role/Permission generation for independent apps. |
| **[TESTING.md](TESTING.md)** | Verification & Testing Strategy | Unit tests, Integration tests, Verification layer details, and Self-healing mock tests. |
| **[ROADMAP.md](ROADMAP.md)** | Roadmap & Scalability | Future Scalability Recommendations, multi-site deployments, performance optimizations. |

---

## Core System Characteristics

1. **Independent App Outputs**: Generated apps have no dependency on `ai_app_factory`. They are standard Frappe applications containing standard directories (`doctype`, `report`, `workspace`, `config`, etc.).
2. **100% Dynamic Execution**: No hardcoded API keys, sites, apps, or AI models. Everything is dynamic, managed via the Configuration Layer, and stored securely.
3. **Fail-Safe Generation via Self-Healing**: Every generation step is monitored. In case of shell errors, syntax failures, or database migration blocks, the Self-Healing engine detects and repairs errors automatically.
4. **Clean Code & SRP Enforcement**: All generated and engine code follows strict Single Responsibility Principle (SRP). Module files are restricted to a maximum of 500 lines (target 200–350 lines).
