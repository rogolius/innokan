# Stare sesiune — innokan

**Data:** 2026-12-11 · **Versiune:** v0.10.2 · **CI:** verde (toate 4 job-urile)
**Repo:** https://github.com/rogolius/innokan (public)

## Ce e gata

- **Aplicație completă**: Kanban Scrum (board dnd-kit, sprinturi, epice, etichete, story points, WIP limits, burndown/velocity, taskuri cu comentarii/checklist/atașamente, auth JWT cu roluri, temă dark/system, notificări email webhook Resend/SendGrid, webhook-uri incoming, audit log, rate limiting, password strength zxcvbn)
- **Teste**: 56 backend (pytest) + 18 frontend (Vitest) + 15 E2E (Playwright) = 89, toate verzi în CI
- **CI/CD**: `.github/workflows/ci.yml` (pytest+safety, Vitest+audit+build, E2E, Docker build) + `release.yml` (Release automat pe tag)
- **Deploy**: Docker Compose funcțional testat (backend :8000 intern, frontend nginx :8080, volum `innokan-data`)
- **Alembic**: migrări la pornire (`run_migrations()` în lifespan), migrare inițială cu backfill task_events
- **Arhitectură**: etapele 1-2 din `ARCHITECTURE_REVIEW.md` implementate (WIP pe server 409, task_events append-only, burndown din evenimente)

## Cum se rulează local

```bash
# Backend (port 8123 — 8000 e ocupat pe mașinaasta)
cd backend && .venv/bin/uvicorn app.main:app --port 8123

# Frontend (port 5174 — 5173 e ocupat; proxy /api -> 8123 în vite.config.ts)
cd frontend && npm run dev

# Seed demo
cd backend && .venv/bin/python scripts/seed_demo.py

# Teste
cd backend && .venv/bin/python -m pytest tests/ -q
cd frontend && npm test
# E2E (necesită backend+frontend pornite):
cd frontend && E2E_BASE_URL=http://localhost:5174 ../backend/.venv/bin/python -m pytest tests/e2e/ -v
```

Conturi demo: admin@innokan.ro/Admin123!, sm@innokan.ro/Sm12345!, dev@innokan.ro/Dev12345!

## Convenții commit/versionare

- Conventional Commits; `scripts/version.mjs --bump` creează tag SemVer (feat→minor, fix→patch, BREAKING→major)
- Commit + push după fiecare feature (cerut explicit de utilizator)
- Utilizatorul comunică în română; UI-ul aplicației e în română

## Restul roadmap-ului (din ARCHITECTURE_REVIEW.md)

| Etapă | Conținut |
|-------|----------|
| 3 | Service layer complet (sprint/task/report) + serializers partajați (sprint_out/task_out între routere) |
| 4 | `POST /tasks/reorder` batch (acum N request-uri per drag) + selectinload/agregate anti-N+1 în task_out |
| 5 | TanStack Query (BoardPage întâi) + split TaskDialog (466 linii) |
| 6 | openapi-typescript + refactor restul E2E cu mai puține selectoare fragile |
| 7 | ruff/mypy + pre-commit + error boundary + code splitting (bundle >500kB, recharts) |
| 8 | utcnow→timezone-aware (128 warnings), audit log fără commit intern, webhook anti-replay, pagination |

Alte recomandări de producție (documentate în SECURITY.md, nelucrate): 2FA TOTP, Sentry, backup automat DB, HTTPS.

## Known issues minore

- `datetime.utcnow()` deprecated (warnings în teste) — etapa 8
- E2E lasă task-uri "Task E2E <random>" în DB-ul de test (titluri unice, deci nu strică rerun-urile)
- Avertismente oxlint (fast refresh, exhaustive-deps în TaskDialog) — etapa 5/7
- Pe mașina de development, porturile 8000/5173 sunt ocupate de alte servicii → backend 8123, frontend 5174
