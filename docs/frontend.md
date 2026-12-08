# Frontend Architecture

The frontend is a Single Page Application (SPA) built with **React 18**, **Vite 5**, **TailwindCSS**, **React Router v6**, and **Zustand**.

---

## Application Shell & Routing (`frontend/src/App.jsx`)

All feature pages are lazy-loaded via `React.lazy` and wrapped in a `Suspense` fallback (`LoadingFallback`).

### Public Routes (`PublicRoute` redirects authenticated users to `/investigations`)
- `/` — `LandingPage`
- `/login` — `LoginPage`
- `/register` — `RegisterPage`

### Protected Routes (`ProtectedRoute` redirects unauthenticated users to `/login`)
Wrapped inside `components/dashboard/Layout.jsx`:
- `/dashboard` — `DashboardPage`
- `/investigations` and `/investigations/:id` — `InvestigationWorkspacePage`
- `/files` — `FilesPage`
- `/analytics` — `AnalyticsPage`
- `/forecast` — `ForecastPage`
- `/sentiment` — `SentimentPage`
- `/anomaly` — `AnomalyPage`
- `/chat` — `ChatPage`
- `/agents` — `AgentsPage`
- `/reports` — `ReportsPage`
- `/settings` — `SettingsPage`

---

## State Management (`frontend/src/store/`)

### 1. Auth Store (`store/index.js` — `useAuthStore`)
- Persists `token` and `user` JSON in `localStorage`.
- Exposes `login`, `register`, and `logout` actions integrated with `authAPI`.

### 2. Investigation Workspace Store (`store/workspaceStore.js`)
Manages the multi-panel workspace lifecycle:
- **Collections:** `investigations`, `activeInvestigation`, `sources`, `executions`, `currentExecution`, `steps`, `toolRuns`, `evidence`, `findings`, `reports`.
- **Actions:** `loadInvestigations`, `selectInvestigation`, `createNewInvestigation`, `attachSourceFile`, `submitInvestigationQuery`, `pollOrStreamExecution`, `retryExecutionRun`, `generateNewReport`.

---

## Workspace Component Hierarchy

```text
InvestigationWorkspacePage
├── InvestigationSidebar      # Investigation list, create/select/archive actions
├── SourceManager             # Upload/attach authorized files to active investigation
├── QuestionComposer          # Query input + idempotency key generation
├── ExecutionProgress         # Live step & tool_run status badges + retry trigger
├── FindingDisplay            # Synthesized markdown summary, key findings & citation chips
├── EvidencePanel             # Interactive evidence cards
│   ├── SqlTableEvidence      # Formatted SQL query + tabular output
│   └── ChartEvidence         # Recharts / Chart.js visualizations
├── ExportMenu                # Trigger PDF / Excel / CSV report generation
└── ReportHistory             # List and download generated investigation reports
```

---

## HTTP & Real-Time Streaming Layer

### Axios Client (`frontend/src/utils/api.js`)
- Reads `import.meta.env.VITE_API_URL || 'http://localhost:8000'`.
- **Request Interceptor:** Attaches `Authorization: Bearer <token>` from `localStorage`.
- **Response Interceptor:** On HTTP `401` (excluding `/api/auth/login`), clears `token` and `user` from `localStorage` and redirects to `/login`.
- **Login Encoding:** Sends `application/x-www-form-urlencoded` via `URLSearchParams` to match FastAPI OAuth2 password form conventions.

### Execution Stream (`frontend/src/services/sse/executionStream.js`)
- Opens `new EventSource(`${API_BASE}/api/v1/executions/${executionId}/events?token=${token}`)`.
- Listens for `execution_started`, `execution_planning`, `execution_running`, `execution_executing`, `execution_synthesizing`, `execution_completed`, `execution_partial`, and `execution_failed`.
- **Automatic Fallback:** If `EventSource` fires `onerror` (e.g., proxy drop or network hiccup), it closes the stream and switches to `setInterval` polling (`getExecution(executionId)` every `3000ms`) until a terminal state (`COMPLETED`, `FAILED`, `PARTIAL`) is reached.

---

## Testing Setup (`frontend/vite.config.js`)

Vitest runs with `happy-dom` and `@testing-library/jest-dom` (`src/setupTests.js`). Existing tests under `frontend/src/__tests__/` verify workspace rendering, state transitions, SSE-to-polling fallback, report export menu, and report history using `vi.mock` stubs for `services/api/workspace` and `services/sse/executionStream`.
