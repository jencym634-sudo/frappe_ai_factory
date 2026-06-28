# AI Layer & Translation Engine Design

The **AI Layer** translates human-language instructions (prompts) into structured application configurations (schemas) while remaining completely model-agnostic and provider-independent.

---

## 1. Provider-Agnostic AI Client Design

To prevent lock-in to a specific model or API, the AI Layer uses an **Abstract Factory Pattern** (`ai/provider_factory.py`). Every provider integrates via a common interface (`ai/client_interface.py`).

```text
       ┌────────────────────────┐
       │     AIClient (ABC)     │
       └───────────┬────────────┘
                   │
         ┌─────────┼─────────┐
         ▼         ▼         ▼
    ┌────────┐ ┌────────┐ ┌────────┐
    │ OpenAI │ │Gemini  │ │Anthropic│
    │ Client │ │ Client │ │ Client │
    └────────┘ └────────┘ └────────┘
```

### interface: `AIClient` (Abstract Base Class)
* **Method**: `generate_schema(self, prompt: str, schema_template: dict, system_instruction: str) -> str`
  * Receives compiled prompt and returns a validated JSON string.
* **Method**: `get_token_usage(self) -> dict`
  * Tracks input/output token metrics for logging.

### Concrete Clients
1. **OpenAIClient**: Calls the Chat Completions API with structured output parameters (`response_format={"type": "json_object"}`).
2. **GeminiClient**: Invokes the Google GenAI API with JSON Schema configuration constraints.
3. **AnthropicClient**: Calls the Messages API with instructions to respond strictly in valid JSON format.

---

## 2. Prompt Template Architecture

To ensure consistent schema outputs across different domains and prompt lengths, the engine uses **Prompt Templates** (`ai/prompt_template.py`). Templates can be loaded dynamically, allowing reusable patterns.

### Template Compilation Lifecycle

```text
[ User Prompt ] + [ Base Template (Jinja) ] + [ Schema Rules ] 
                          │
                          ▼
            [ PromptTemplate Compiler ]
                          │
                          ▼
             [ Formatted Output Prompt ]
```

### Reusable Prompt Templates
* Prompt templates are stored in JSON/YAML fixtures containing a Jinja-compatible structure:
  ```yaml
  name: "standard_erp"
  description: "Template for standard ERP/DocType applications"
  system_instruction: |
    You are a Frappe Framework expert. Generate a strict JSON schema for the requested application.
    Follow these rules:
    - Return a valid JSON object matching the JSON Schema provided.
    - Do NOT include markdown styling or text formatting.
    - Every DocType must contain proper roles, naming, fields, and child tables.
  base_prompt: |
    Create a Frappe application named "{{ app_title }}" with the following requirements:
    "{{ user_instructions }}"
    
    Translate this into modules, Doctypes, fields, child tables, web forms, print formats, reports, and workspaces.
  ```

---

## 3. Configuration Layer: AI Provider Settings

Settings are stored in the database as a Frappe Single DocType: `AI Provider Settings`. It contains a table mapping provider names to model models, end-point URLs, and token configurations:

| Provider | Enabled | Default Model | Custom Endpoint (Optional) | Rate Limit (RPM) |
| :--- | :--- | :--- | :--- | :--- |
| **OpenAI** | Yes | `gpt-4o` | - | 5000 |
| **Gemini** | Yes | `gemini-1.5-pro`| - | 360 |
| **Anthropic**| No | `claude-3-5-sonnet`| - | 2000 |

### API Key Resolution
API keys are never stored in hardcoded configurations. The `ConfigManager` retrieves them:
1. First checking the `AI Provider Settings` child table where the API Key field is marked as `Password` type (encrypted by Frappe's cryptographic key).
2. If blank, falling back to OS Environment Variables (e.g. `OPENAI_API_KEY`, `GEMINI_API_KEY`).
3. If both are missing, raising a `ConfigurationError`.
