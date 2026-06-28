# Changelog

All notable changes to the **AI App Factory** project will be documented in this file.

---

## [1.0.0] - 2026-06-28

### Added
- Complete Engineering Blueprint for AI App Factory.
- CommandRunner module implemented (`command_models`, `command_exceptions`, `command_runner`) as the secure OS execution engine.
- BenchService module implemented (`bench_service`) as the first Bench CLI consumer of CommandRunner.
- GitService module implemented (`git_service`) as the dedicated Git CLI service layer.
- GitManager module implemented (`git_manager`) as the business-level Git workflow orchestration layer.
- AppManager minimum length validation fixed (2-character minimum enforced).
- LoggingManager module implemented (`logging_manager`) as the centralized, backend-agnostic structured logging abstraction.
- ProviderRegistry module implemented (`provider_registry`) as the extensible registry for AI provider registration and discovery.
- AIProviderBase abstract class implemented (`provider_base`) defining the contract for all AI provider integrations.
- AIRequest and AIResponse dataclasses implemented (`ai_models`) establishing the provider-agnostic request/response contract.
- ProviderConfig and ProviderCapabilities dataclasses implemented (`provider_config`) establishing the provider-agnostic configuration and capabilities layer.
- RequirementAnalyzer module implemented (`requirement_analyzer`, `requirement_models`, `requirement_exceptions`) providing provider-agnostic structured application requirement analysis.
- PromptTemplateEngine module implemented (`prompt_template_engine`, `prompt_models`, `prompt_exceptions`) managing thread-safe dynamic prompt templates.
- TemplateLibrary module implemented (`template_library`) providing 11 built-in production-quality ERP/Frappe prompt templates across Analysis, Generation, Validation, and Self-Healing categories.
- AIExecutor module implemented (`ai_executor`, `ai_executor_exceptions`) providing centralized, retry-capable, latency-measuring AI execution orchestration.
- OpenRouterClient module implemented (`openrouter_client`, `openrouter_exceptions`) as the first concrete AIProviderBase provider using stdlib urllib with no third-party SDK dependencies.
- ProviderFactory module implemented (`provider_factory`, `provider_factory_exceptions`) as the centralized, thread-safe factory enforcing provider-agnostic instantiation across the entire AI Layer.
- AppGenerationOrchestrator module implemented (`app_generation_orchestrator`, `app_generation_models`, `app_generation_exceptions`) as the central workflow engine wiring the complete end-to-end AI generation pipeline.
- DocTypeGenerator module implemented (`doctype_generator`, `doctype_generator_models`, `doctype_generator_exceptions`) as the first Generation Layer component converting RequirementAnalysis output into Frappe DocType JSON definitions.
- WorkspaceGenerator module implemented (`workspace_generator`, `workspace_generator_models`, `workspace_generator_exceptions`) as the second Generation Layer component converting RequirementAnalysis workspace specs into Frappe Workspace JSON definitions.
- ReportGenerator module implemented (`report_generator`, `report_generator_models`, `report_generator_exceptions`) as the third Generation Layer component converting RequirementAnalysis report specs into Frappe Report JSON definitions.
- DashboardGenerator module implemented (`dashboard_generator`, `dashboard_generator_models`, `dashboard_generator_exceptions`) as the fourth Generation Layer component converting RequirementAnalysis dashboard specs into Frappe Dashboard JSON definitions.
- PrintFormatGenerator module implemented (`print_format_generator`, `print_format_generator_models`, `print_format_generator_exceptions`) as the fifth Generation Layer component converting RequirementAnalysis print format specs into Frappe Print Format JSON definitions.
- Evolved `RequirementAnalysis` model and `REQUIREMENT_SCHEMA` to natively support `print_formats` and `webforms` as first-class fields, refactoring `PrintFormatGenerator` to use them directly.
- WebFormGenerator module implemented (`webform_generator`, `webform_generator_models`, `webform_generator_exceptions`) as the sixth Generation Layer component converting RequirementAnalysis web form specs into Frappe Web Form JSON definitions.
- Enhanced `GeneratedWebForm` and `WebFormGenerator` to preserve and populate the `success_message` and include `has_success_message` in metadata.
- Evolved `RequirementAnalysis` model and `REQUIREMENT_SCHEMA` to natively support `fixtures` as a first-class field.
- FixtureGenerator module implemented (`fixture_generator`, `fixture_generator_models`, `fixture_generator_exceptions`) as the seventh Generation Layer component converting RequirementAnalysis fixture specs into Frappe Fixture JSON definitions.
- GenerationOrchestrator module implemented (`generation_orchestrator`, `generation_orchestrator_exceptions`, `generation_models`) coordinating all seven generators in a deterministic order, validating return types, aggregating artifacts and execution metadata, and packaging into a unified `GenerationResult`.
- ApplicationPipeline module implemented (`application_pipeline`, `pipeline_exceptions`, `pipeline_models`) coordinating Requirement Analysis, Generation, Validation, and Build stages in a deterministic workflow, validating inputs, handling expected/unexpected exceptions, and returning a unified `PipelineResult`.
- AIAppFactory facade module implemented (`ai_app_factory`, `ai_app_factory_exceptions`) providing a single public framework entry point, including bootstrap capability via `create_default()` classmethod, configuration snapshot, validation helper, and metadata utilities.
- Bootstrap and Dependency Injection module implemented (`bootstrap`, `bootstrap_exceptions`) under bootstrap package providing lazy singleton caching, robust configuration validation/merger policies, and dynamic graph wiring.
- CLI module implemented (`cli`, `cli_exceptions`) under cli package, supplying a thin presentation layer with command argument parsing, global info commands, logging, and error-grouping capabilities.
- Frappe Integration Layer implemented (`api`, `frappe_adapter`, `integration_models`, `frappe_integration_exceptions`, `v1/api`) providing a thin adapter translating requests/responses/exceptions between Frappe and core AIAppFactory.
- ValidatorRegistry module implemented (`validator_registry`, `validator_registry_exceptions`) under validators package providing a thread-safe, validator-agnostic central registry for registration and creation of validations.
- BaseValidator module implemented (`base_validator`, `base_validator_exceptions`) in validators package establishing the common abstract interface, shared validation helpers, and error combination rules.
- Implemented seven concrete validators (`doctype_validator`, `workspace_validator`, `report_validator`, `dashboard_validator`, `print_format_validator`, `webform_validator`, `fixture_validator`) inheriting from `BaseValidator` and registering via the registry.
- ValidationOrchestrator module implemented (`validation_orchestrator`, `validation_models`, `validation_orchestrator_exceptions`) enabling discovery of matching validator per artifact, error aggregation across remaining objects, exception wrapping, execution timing, and strong metadata output.
- BuilderRegistry module implemented (`builder_registry`, `builder_registry_exceptions`) under builders package providing a thread-safe, builder-agnostic central registry for registration and creation of builders.
- BaseBuilder module implemented (`base_builder`, `base_builder_exceptions`, `builder_models`) under builders package defining the common build contract, build_many orchestration, BuildResult model, and protected filesystem/directory utilities with configurable overwrite policies.
- DocTypeBuilder module implemented (`doctype_builder`, `doctype_builder_exceptions`) under builders package, converting validated GeneratedDocType objects into structured Frappe folders, JSON schemas, controller code files, and init files on disk.
- Implemented six remaining concrete builders under builders package:
  - WorkspaceBuilder (`workspace_builder`, `workspace_builder_exceptions`)
  - ReportBuilder (`report_builder`, `report_builder_exceptions`)
  - DashboardBuilder (`dashboard_builder`, `dashboard_builder_exceptions`)
  - PrintFormatBuilder (`print_format_builder`, `print_format_builder_exceptions`)
  - WebFormBuilder (`web_form_builder`, `web_form_builder_exceptions`)
  - FixtureBuilder (`fixture_builder`, `fixture_builder_exceptions`)
- Standardized standard BuildResult metadata format to output absolute paths and app_root relative paths across all builders (including DocTypeBuilder).
- Registered all seven builders inside `builders/__init__.py` via `register_builtin_builders`.
- BuildOrchestrator module implemented (`build_orchestrator`, `build_orchestrator_exceptions`) under builders package coordinating builder discovery, instance caching, execution delegation, validation of child BuildResults, and structured metadata compilation.
- Directory and package layout mapping responsibilities.
- Clean Architecture diagrams and data models (`GenerationContext`, `GenerationResult`, `ValidationResult`, `RepairResult`, `VerificationResult`).
- Exception hierarchy definition.
- 8-stage Validation Layer design (JSON, AI Schema, Naming, Duplicate, Frappe, Security, Dependency, Business validations).
- Self-Healing loop architecture (Detect -> Classify -> Repair -> Retry -> Rollback -> Verify).
- AI Translation Engine design featuring prompt template configurations and provider-agnostic wrappers.
- App Generation Engine featuring the Preview Workflow.
- API REST endpoints and background job processing design.
- Configuration settings DocTypes (`Factory Settings`, `AI Provider Settings`, `Generation Settings`, `Git Settings`) and role & permission setups.
- Verification checks for sites, apps, modules, workspaces, reports, fixtures, and git status.
- Logging layer schemas for multiple system logging channels.
- Desk UI layout designs for Home, Wizards, Settings, Progress, and History.
- Future Scalability Recommendations roadmap.
