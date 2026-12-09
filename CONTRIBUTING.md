# Contributing to InsightForge 2.0

Thank you for considering contributing to **InsightForge 2.0**. Please follow the workflow and repository standards below so changes stay secure, tested, and easy to review.

## Development Workflow

1. **Fork & Clone** the repository and create a descriptive feature branch from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   ```
2. **Follow Local Setup** in [docs/local-development.md](docs/local-development.md).
3. **Keep Secrets Out of Git**:
   - Never commit `.env`, API keys, JWT secrets, encryption keys, or PostgreSQL connection strings containing passwords.
   - Use `.env.example` files as templates with placeholders only.
4. **Write Focused Tests**:
   - Backend (`backend/tests/`): add pytest tests covering new routes, tools, orchestration steps, or storage logic.
   - Frontend (`frontend/src/__tests__/`): add Vitest + React Testing Library tests for components and client workflows.

## Verification Checklist Before Opening a PR

Run all checks locally before pushing your branch:

```bash
# Backend unit tests
cd backend
python -m pytest tests/ -v

# Frontend unit tests & production build
cd ../frontend
npx vitest run
npm run build
```

## Documentation Updates

If your change adds or modifies an API endpoint, agent node, tool, environment variable, or database model:
- Update the relevant specification in `docs/` (`api-reference.md`, `database-schema.md`, `agent-workflow.md`, etc.).
- Keep UI copy and README statements aligned with the verified implementation.
