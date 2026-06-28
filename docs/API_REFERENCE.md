# API Layer & REST Reference Design

The **API Layer** acts as the external interface of the AI App Factory. All endpoints are built using Frappe's whitelisted methods framework (`frappe.whitelist()`) and are subject to security controls.

---

## 1. Authentication & Security

All API routes require authentication unless explicitly configured otherwise.
* **Desk Sessions**: Web-based users authenticated via Frappe session cookies.
* **REST Clients**: Token-based authentication using HTTP Headers:
  ```http
  Authorization: token [api_key]:[api_secret]
  ```
* **Rate Limiting**: Enforced via standard Frappe request limits (configured in `site_config.json`).

---

## 2. API Endpoints

### 1. Initialize Generation
Starts the background generation flow.
* **Route**: `/api/method/ai_app_factory.api.generation_routes.initialize_generation`
* **Method**: `POST`
* **Payload**:
  ```json
  {
    "app_name": "school_management",
    "app_title": "School Management Portal",
    "target_site": "school.local",
    "ai_provider": "gemini",
    "prompt": "Create a School Management App with Students, Teachers, and Exams."
  }
  ```
* **Response (202 Accepted)**:
  ```json
  {
    "status": "success",
    "message": "App generation initialized. Awaiting schema validation and preview approval.",
    "data": {
      "generation_id": "c60bf80e-df51-4e4b-9721-72996d9cc7d1",
      "current_status": "Validating",
      "progress_percent": 10
    }
  }
  ```

---

### 2. Get Preview Schema
Retrieves the generated metadata and schema tree for verification before execution.
* **Route**: `/api/method/ai_app_factory.api.generation_routes.get_preview_schema`
* **Method**: `GET`
* **Parameters**:
  * `generation_id` (UUID string)
* **Response (200 OK)**:
  ```json
  {
    "status": "success",
    "data": {
      "generation_id": "c60bf80e-df51-4e4b-9721-72996d9cc7d1",
      "app_name": "school_management",
      "modules": ["Academic", "Billing"],
      "doctypes": [
        {
          "name": "Student",
          "fields": [{"fieldname": "first_name", "fieldtype": "Data", "reqd": 1}],
          "permissions": [{"role": "Academic Manager", "read": 1, "write": 1}]
        }
      ],
      "workspaces": ["Academic Desk"],
      "reports": ["Student Enrollment Summary"]
    }
  }
  ```

---

### 3. Approve Schema & Execute Build
Approves the generated structure and tells the engine to run bench commands.
* **Route**: `/api/method/ai_app_factory.api.generation_routes.approve_generation`
* **Method**: `POST`
* **Payload**:
  ```json
  {
    "generation_id": "c60bf80e-df51-4e4b-9721-72996d9cc7d1"
  }
  ```
* **Response (200 OK)**:
  ```json
  {
    "status": "success",
    "message": "Build commands and app generation started in background job."
  }
  ```

---

### 4. Cancel Generation
Aborts the active preview and purges temporary files.
* **Route**: `/api/method/ai_app_factory.api.generation_routes.cancel_generation`
* **Method**: `POST`
* **Payload**:
  ```json
  {
    "generation_id": "c60bf80e-df51-4e4b-9721-72996d9cc7d1"
  }
  ```
* **Response (200 OK)**:
  ```json
  {
    "status": "success",
    "message": "Generation aborted and temporary context deleted."
  }
  ```

---

### 5. Get Generation Status & Logs
Checks the current execution status and retrieves chronological logs.
* **Route**: `/api/method/ai_app_factory.api.generation_routes.get_status`
* **Method**: `GET`
* **Parameters**:
  * `generation_id` (UUID string)
* **Response (200 OK)**:
  ```json
  {
    "status": "success",
    "data": {
      "generation_id": "c60bf80e-df51-4e4b-9721-72996d9cc7d1",
      "status": "Generating",
      "progress_percent": 65,
      "current_step": "create_doctypes",
      "logs": [
        "2026-06-28 11:51:02 [INFO] Input validated successfully.",
        "2026-06-28 11:51:05 [INFO] Schema preview generated and approved by user.",
        "2026-06-28 11:51:08 [INFO] Site school.local exists and is active.",
        "2026-06-28 11:51:12 [INFO] App school_management created successfully on bench.",
        "2026-06-28 11:51:15 [INFO] Generating DocType metadata JSON..."
      ]
    }
  }
  ```
