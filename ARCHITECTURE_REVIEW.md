# Revizie arhitecturală — innokan

**Data:** 2026-12-11 · **Versiune analizată:** v0.9.0
**Scope:** backend FastAPI, frontend React, teste, CI/CD

---

## Verdict general

Aplicația funcționează și are o structură curată pentru scala actuală (~5.400 linii TS + ~1.700 linii Python), dar există **3 probleme arhitecturale reale** și mai multe îmbunătățiri care devin costisitoare dacă sunt amânate:

| # | Problemă | Severitate |
|---|----------|------------|
| 1 | Reguli de business în routere (fără service layer) + WIP limits neaplicate pe server | **Mare** |
| 2 | Burndown calculat din `completed_at` care se suprascrie (istoriu distructibil) | **Mare** |
| 3 | Fără migrații Alembic (`create_all` doar) | **Mare la primul deploy cu schema nouă** |
| 4 | N+1 queries la listarea taskurilor | Medie |
| 5 | Fără TanStack Query — fetch manual + optimistic updates fragile | Medie |
| 6 | `TaskDialog` de 466 linii (god-component) | Medie |
| 7 | Tipuri TS duplicate manual față de schemele Pydantic | Medie |
| 8 | `datetime.utcnow()` deprecated (128 avertismente în teste) | Mică |
| 9 | Teste E2E cu selectori care nu există în DOM (`[data-task-card]`) | Mică (dar E2E va pică în CI) |
| 10 | Fără linters Python (ruff/mypy), fără pre-commit | Mică |

---

## Backend

### 1. Lipsă service layer (prioritate 1)

**Situația:** logica de business e în routere:
- `sprints.py`: regula „un singur sprint activ" e în `start_sprint`
- `reports.py`: calculul burndown/velocity (135 linii) e direct în router
- `tasks.py`: recalcularea pozițiilor și `completed_at` e împrăștiată în 3 locuri (create/update/move)
- `projects.py` importă `sprint_out` din `sprints.py` (import între routere = semn de stratificare greșită)

**Ce recomand:**
```
app/
  routers/       # doar HTTP: validare input, coduri status, dependencies
  services/      # reguli de business: sprint_service, task_service, report_service
  crud.py        # (opțional) acces la date, sau direct în servicii
```
Routerele devin subțiri (5-15 linii/endpoint), regulile testabile fără HTTP, iar `sprint_out`/`task_out` mută într-un modul partajat (`serializers.py` sau în servicii).

### 2. WIP limits doar pe frontend (prioritate 1)

**Situația:** limitările WIP sunt afișate în `Column.tsx` dar **API-ul permite oricâte taskuri** pe o coloană. Orice client care ocolește UI-ul (curl, alt client) încalcă regula.

**Ce recomand:** validare în `task_service.move_task` / `update_task` — dacă noua coloană depășește `project.wip_<status>`, returnează `409` cu mesaj. Frontend-ul afișează eroarea + undo.

### 3. Istoric distructibil pentru burndown (prioritate 1)

**Situația:** `burndown` citește `completed_at` din task. Dacă un task e mutat din `done` înapoi și din nou în `done`, `completed_at` se resetează (`update_task`: `elif task.status != "done": task.completed_at = None`) și istoricul sprintului se distruge. Graficul din trecut nu mai e reproductibil.

**Ce recomand:** tabel append-only `task_events` (task_id, event_type, old_status, new_status, timestamp, user_id). Burndown se calculează din evenimente. Avantaje bonus: activitate de echipă, audit complet, „de ce s-a schimbat velocity".

### 4. Fără Alembic (prioritate 1 înainte de producție)

**Situația:** `Base.metadata.create_all` — adăugarea unui câmp nou (ex. `task.priority`) nu migrează datele existente; DB-urile vechi rămân rupte.

**Ce recomand:** `alembic init` + prima migrare din schema curentă; în Dockerfile, `alembic upgrade head` înainte de uvicorn.

### 5. N+1 queries (prioritate 2)

**Situația:** `task_out()` accesează `task.epic`, `task.sprint`, `task.comments`, `task.checklist`, `task.attachments` — doar `labels` are `selectin`. Listarea a 100 taskuri = sute de queries.

**Ce recomand:** `selectinload` pentru epic/sprint + agregate cu subquery pentru count-uri (`func.count(...).group_by`), nu `len(relație)` care încarcă rânduri întregi.

### 6. Poziții: N request-uri per drag (prioritate 2)

**Situația:** `BoardPage.onDragEnd` trimite **un request per task din coloană** + mutarea taskului. Drag pe o coloană cu 20 taskuri = 21 request-uri paralele, fără transacționalitate — la refreshul din mijloc, ordinea se strică.

**Ce recomand:**
- Endpoint unic `POST /tasks/reorder` cu lista `{id, position}` — transacțional
- Poziționare cu „gap" (ex. 1024, 2048…) e deja OK; la coliziuni, reindexare pe coloană

### 7. Altele backend

- **`datetime.utcnow()`** → `datetime.now(timezone.utc)` (deprecated; 128 warnings). Atenție: SQLite stochează naive — standardizează pe UTC-aware peste tot și convertește la serializare.
- **`audit.log_action` face `db.commit()` intern** — periculos: commit-parțial în mijlocul cererii. Trebuie `flush()` și commit la final de request (sau middleware).
- **`webhooks.py` folosește `db.query(...)`** (stil legacy 1.x) în rest de cod 2.0-style `select()`. Unifică pe `select()`.
- **Webhook GitHub fără anti-replay:** verifică `X-GitHub-Delivery` (deduplicare) și timestamp; altfel un request interceptat poate fi re-trimis.
- **`main.py` importă `limiter` din `routers/auth.py`** (workaround circular) — mută `limiter` în `app/rate_limit.py`.
- **Fără handler global de excepții** pentru erori SQLAlchemy → 500 cu stack în log, generic client. Adaugă `@app.exception_handler`.
- **Fără pagination** pe listări — OK pentru echipe mici, dar adaugă `limit/offset` de acum (ieftin).
- **`schemas.py` 277 linii** — sparge pe domenii (`schemas/users.py`, `schemas/tasks.py`…) sau păstrează până crește.

---

## Frontend

### 1. Fără server-state library (prioritate 2)

**Situația:** fiecare pagină face `useEffect` + `useState` + fetch manual; re-fetch complet la orice acțiune; optimistic updates de mână în `BoardPage` cu rollback manual.

**Ce recomand:** **TanStack Query**:
- cache + re-fetch la focus, retry, deduplicare
- `useQuery(['tasks', projectId])` înlocuiește 80% din codul de loading/eroare
- `useMutation` cu `onMutate`/`onError` rollback — exact tiparul fragil din board
- Refactor gradual: o pagină o dată, începând cu BoardPage.

### 2. `TaskDialog` = 466 linii (prioritate 2)

**Situația:** un singur component face: form editare + comments + checklist + attachments + loading detail + 10 state-uri. Greu de testat, orice change atinge totul.

**Ce recomand:**
```
components/board/task-dialog/
  TaskDialog.tsx        # layout + oricare tab/sectoare
  TaskFormSection.tsx   # câmpurile principale
  CommentsSection.tsx
  ChecklistSection.tsx
  AttachmentsSection.tsx
hooks/useTaskDetail.ts  # fetch + mutate + refetch
```

### 3. Tipuri duplicate manual (prioritate 2)

**Situația:** `types.ts` (150 linii)Copiată de mână din `schemas.py` — se va dezsincroniza (deja `comments_count` a lipsit o dată).

**Ce recomand:** `openapi-typescript` din schema FastAPI generată automat:
```bash
npx openapi-typescript http://localhost:8123/openapi.json -o src/lib/api-types.ts
```
Generează în CI/pre-commit; tipurile devin mereu corecte.

### 4. Altele frontend

- **Code splitting:** bundle >500kB (recharts e vinovat). `React.lazy` pentru `ReportsPage` + import dinamic al lui recharts.
- **Error boundary** global (`react-error-boundary`) — acum o eroare de randare = ecran alb.
- **Formulare:** 8 pagini cu state manual + validare manuală. **react-hook-form + zod** ar elimina ~30% din codul de pagini și ar da validare consistentă (schema zod partajabilă mental cu Pydantic).
- **API client:** shuffling de strings (`/projects/${id}/tasks`) — cu tipurile generate din OpenAPI, un mic client per domeniune (`tasksApi.list(projectId)`) scapă de litere în șiruri.
- **`useEffect` cu deps incomplete** în `TaskDialog` (warning oxlint) — reparabil cu deps corecte sau TanStack Query.
- **`data-testid` pentru E2E:** testele Playwright caută `[data-task-card]` și `svg.lucide-user` care **nu există în DOM** — testele E2E vor pică. Adaugă `data-testid` pe elementele cheie (task card, butoane nav) și refactorizează selectoarele.

---

## Testare & DevOps

1. **E2E fără date de seed:** testele pornesc de la DB gol — primul test care apasă pe „Aplicația Mobilă" pică. Soluție: `seed_demo.py` rulat în job-ul de CI înainte de teste (există deja!).
2. **Fără linters Python:** adaugă `ruff` (lint+format) și `mypy` în CI + `requirements-dev.txt`. Efort: 30 min.
3. **Pre-commit hooks** (ruff + oxlint + tests rapide): opțional, dar previne commit-uri murdare.
4. **Docker Compose fără healthcheck pe frontend** — backend are, frontend nu; adaugă `HEALTHCHECK` cu `wget --spider localhost:80/`.
5. **Versiune API expusă:** `/api/health` returnează numele app-ului; adaugă și versiunea din `VERSION` (util la deploy-uri).

---

## Roadmap propus (ordonat de valoare/efort)

| Etapa | Schimbare | Efort | Câștig |
|-------|-----------|-------|--------|
| 1 | ~~WIP limits enforce pe server + `task_events` + burndown din events~~ ✅ **FĂCUT (v0.10.0)** | M | Corectitudine date |
| 2 | ~~Alembic + prima migrare + `upgrade head` în Dockerfile~~ ✅ **FĂCUT (v0.10.0)** | M | Deployuri sigure |
| 3 | Service layer complet (sprint/task/report) + serializers partajați | M | Testabilitate, mentenabilitate |
| 4 | `POST /tasks/reorder` batch + `selectinload`/agregate anti-N+1 | S+M | Viteză board |
| 5 | TanStack Query (BoardPage întâi) + split TaskDialog | M | Cod frontend mai curat |
| 6 | openapi-typescript + `data-testid` + refactor E2E + seed în CI | S | E2E care chiar rulează |
| 7 | ruff/mypy + pre-commit + error boundary + code splitting | S | Igienă |
| 8 | ~~utcnow→timezone-aware~~, audit commit, webhook anti-replay, pagination | S | Robusteză |

**Note implementare v0.10.0:**
- `app/services/task_service.py` = începutul service layer-ului (WIP + evenimente); restul regulilor se mută gradual acolo (etape 3)
- `task_events` = append-only; burndown-ul folosește primul eveniment `done` per task, cu fallback pe `completed_at` pentru date legacy; migrarea are backfill
- Migrările Alembic rulează la pornire (`run_migrations()` în lifespan) — dev, teste și Docker folosesc același mecanism
