# innokan

Aplicație web **Kanban board cu logică Scrum** — frontend React + shadcn/ui, backend FastAPI, SQLite.

## Funcționalități

- **Board Kanban** cu 5 coloane (Backlog, De făcut, În lucru, Revizuire, Terminat) și drag & drop (dnd-kit)
- **Sprinturi**: creare cu obiectiv și date start/end, pornire/încheiere, progress pe puncte
- **Product Backlog**: taskuri fără sprint, alocabile în sprinturi
- **Story points** (scala Fibonacci), **Epice**, **Etichete**
- **Limitări WIP** pe coloane, cu avertizare vizuală când sunt depășite
- **Rapoarte**: burndown chart (ideal vs real) și velocity (angajate vs finalizate)
- **Carduri de task complete**: descriere, puncte, epic, responsabil, deadline, etichete, comentarii, checklist, atașamente
- **Autentificare JWT** cu roluri: Admin, Scrum Master, Developer
- **Administrare utilizatori** (doar Admin)

## Cerințe

- Python 3.11+
- Node.js 20+

## Rulare

### Backend

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8123 --reload
```

API-ul rulează la `http://localhost:8123` (docs la `/docs`).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Interfața la `http://localhost:5173` (proxy `/api` → `localhost:8123`; ajustează portul în `vite.config.ts` dacă e nevoie).

### Date demo (opțional)

```bash
cd backend
.venv/bin/python scripts/seed_demo.py
```

Creează un proiect demonstrativ cu sprinturi încheiate (pentru velocity), un sprint activ (pentru burndown), epice, etichete și taskuri.

## Conturi demo

| Email | Parolă | Rol |
|---|---|---|
| admin@innokan.ro | Admin123! | Administrator |
| sm@innokan.ro | Sm12345! | Scrum Master |
| dev@innokan.ro | Dev12345! | Developer |

## Versionare (SemVer din commit-uri)

Commit-urile urmează [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` → minor, `fix:` → patch, `feat!:`/`BREAKING CHANGE:` → major

Versiunea se calculează din ultimul tag `v*`:

```bash
node scripts/version.mjs          # afișează versiunea curentă și următoarea
node scripts/version.mjs --bump   # creează tag-ul de release
```

## Notificări email (webhook)

Backend-ul trimite emailuri (prin webhook, nu SMTP) pentru:

- **Task atribuit** — când cuiva i se atribuie un task
- **Sprint încheiat** — toți utilizatorii primesc rezumatul (puncte finalizate/total)

Configurare (`.env` sau variabile de mediu):

```bash
NOTIFY_PROVIDER=resend      # sau sendgrid, sau none (implicit)
NOTIFY_API_KEY=cheia-ta-api
NOTIFY_FROM_EMAIL=cont@domeniu.ro
```

Cu `NOTIFY_PROVIDER=none` (implicit) notificările sunt omise și doar logate — aplicația funcționează normal fără ele.

## Deploy cu Docker Compose

```bash
docker compose up -d --build
```

- Interfața: `http://localhost:8080` (portul poate fi schimbat cu `INNOKAN_PORT=9090 docker compose up -d`)
- API-ul: proxy prin nginx la `/api` → serviciul `backend` intern
- Datele (SQLite + atașamente) persistă în volumul `innokan-data`
- **Setează un secret în producție**: `INNOKAN_SECRET=... docker compose up -d`

## Structură

```
backend/            # FastAPI + SQLAlchemy + SQLite
  app/
    models.py       # User, Project, Sprint, Epic, Label, Task, Comment, ChecklistItem, Attachment
    routers/        # auth, users, projects, sprints, epics, labels, tasks, reports
frontend/           # React + TypeScript + shadcn/ui + dnd-kit + recharts
  src/
    pages/          # Login, Projects, Project (Board/Sprints/Epics/Reports/Settings), Users
    components/     # ui (shadcn), board (Column, TaskCard, TaskDialog)
scripts/            # version.mjs (SemVer din commit-uri)
```
