# Desk UI Architecture & Future Scalability

This document details the frontend UI Architecture within Frappe Desk, and outlines the Future Scalability recommendations for a commercial-grade platform.

---

## 1. UI Architecture (Frappe Desk Page)

The AI App Factory UI is built as a single-page reactive application within the Frappe Desk environment using Vue.js (standard in Frappe V14/V15) or clean HTML/JS modules.

```text
┌────────────────────────────────────────────────────────────────────────┐
│                          Frappe Desk Workspace                         │
│                                                                        │
│  ┌──────────────┐  ┌────────────────────────────────────────────────┐  │
│  │   Sidebar    │  │                   Main Panel                   │  │
│  │              │  │                                                │  │
│  │ ├─ Dashboard │  │  [ Generation Wizard ]                         │  │
│  │ ├─ Settings  │  │  1. App Info ──► 2. AI Config ──► 3. Prompt    │  │
│  │ ├─ History   │  │                                                │  │
│  │ └─ Logs      │  │  [ Preview Screen ]                            │  │
│  │              │  │  - Shows schema tree  [Cancel] [Generate App]  │  │
│  │              │  │                                                │  │
│  │              │  │  [ Progress & Live Logs ]                      │  │
│  │              │  │  - Realtime execution console via WebSocket    │  │
│  │              │  │                                                │  │
│  └──────────────┘  └────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘
```

### UI Screens & Layouts

#### 1. Home Dashboard
* **Purpose**: Overview of generated apps, site health status, active background jobs, and API credit balance.
* **Layout**: Metrics Cards at the top, a "New Application" floating button, and a table of generated apps.

#### 2. Generation Wizard
* **Purpose**: Step-by-step assistant guiding the user through generation inputs.
* **Steps**:
  * *Step 1: App Info*: Form for Application Name, Title, and Target Site.
  * *Step 2: AI Config*: Dropdown selection for Provider and Model, with input for API Key (masked).
  * *Step 3: Prompt*: Rich text area for user prompt with "Load Template" button (loads reusable templates).

#### 3. Preview Screen
* **Purpose**: Renders the generated schema tree before executing any files or site commands.
* **Features**: Interactive accordion tree showing Modules $\rightarrow$ DocTypes $\rightarrow$ Fields. Includes a raw JSON viewer side-by-side with the visual tree.

#### 4. Progress & Realtime Logs
* **Purpose**: Displays the active build status when the background job runs.
* **Components**:
  * Horizontal progress bar mapped to `progress_percent` in `GenerationContext`.
  * Animated progress step list (e.g., `[x] Validation`, `[/] App Creation`, `[ ] Workspace Generation`).
  * Live-scrolling stdout terminal streaming execution output via WebSocket events.

#### 5. Settings Screen
* **Purpose**: Form views linked directly to the four configuration Single DocTypes (`Factory Settings`, `AI Provider Settings`, `Generation Settings`, `Git Settings`).

#### 6. History & Audit Logs
* **Purpose**: Grid list of all historical generation requests. User can click any record to view its final schema, commit hash, execution duration, and download the full backup.

---

## 2. Future Scalability Recommendations

To transition this architecture into a commercial SaaS platform hosting thousands of concurrent generations, the following scaling phases are recommended:

### 1. External Subprocess Isolation (Celery/Docker Sandbox)
* **Problem**: Spawning `bench` commands in the same process/server as the web app is resource-intensive and poses security risks.
* **Solution**: Offload bench command executions to ephemeral Docker sandboxes. Use Celery or Kubernetes Job APIs to spin up a clean Frappe environment container per request, mount the output directory, build the app, verify it, and tear down the container.

### 2. Multi-Site Cluster Routing
* **Problem**: The target sites must reside on the same bench structure.
* **Solution**: Implement a **Central Routing Manager** that communicates with multiple remote Frappe benches using API/SSH connections. The App Factory can generate the app locally, bundle it as a `.tar.gz` or push it to a private Git repository, and deploy it to a remote site cluster.

### 3. Distributed Cache & Intermediate Store
* **Problem**: High memory consumption when caching schemas and context state during long-running background jobs.
* **Solution**: Store `GenerationContext` and live terminal outputs in Redis keys with TTL expiration, keeping the database light.

### 4. Advanced LLM Fine-Tuning & Multi-Agent Consensus
* **Problem**: Single-prompt LLM generation can lead to hallucinated fields or incorrect logic on complex workflows.
* **Solution**: Implement a multi-agent model:
  - Agent 1: Parses raw prompt into Database DocType schemas.
  - Agent 2: Generates UI Workspaces and Dashboards.
  - Agent 3: Critic / Validator agent that inspects output, self-correcting schema mistakes before sending them to the Python code compiler.
