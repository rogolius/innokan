# Analiză de securitate — OWASP Top 10

## ✅ Măsuri deja implementate

### A01:2021 – Broken Access Control
- ✅ **JWT cu expiration** (24h implicit)
- ✅ **Roluri**: `admin`, `scrum_master`, `developer` cu permisiuni granulare
- ✅ **Dependențe `require_roles()`** pe endpoint-urile sensibile:
  - Creare/ștergere proiect → doar `admin`/`scrum_master`
  - Ștergere proiect → doar `admin`
  - Gestionare utilizatori → doar `admin`
  - Păstrare sprint → doar `admin`/`scrum_master`
- ✅ **Verificare ownership** pe resurse (ex: nu poți șterge task din alt proiect)
- ✅ **Protecție la auto-ștergere** (admin nu își poate șterge contul)

### A02:2021 – Cryptographic Failures
- ✅ **Parole hash-uite cu bcrypt** (salt automat, cost implicit 12)
- ✅ **JWT semnat cu HS256** (secret din env, min. 32 chars recomandat)
- ✅ **Fără date sensibile în log-uri** (emailurile sunt logate doar la nivel INFO în notifier)
- ⚠️ **HTTPS nu e forțat** (necesită reverse proxy cu TLS — ex: nginx/Caddy)

### A03:2021 – Injection
- ✅ **SQLAlchemy ORM** → protecție automată la SQL injection
- ✅ **Pydantic validation** pe toate input-urile (typed, validated)
- ✅ **Fără concatenare de string-uri în SQL** (toate query-urile folosesc ORM)
- ✅ **File upload validat** (nume fișier sanitizat cu `uuid`, extensie păstrată dar nu executată)

### A04:2021 – Insecure Design
- ✅ **Principiul least privilege** (developer nu poate șterge proiecte/sprinturi)
- ✅ **Rate limiting pe autentificare** nu e implementat (recomandat: `slowapi`)
- ✅ **Session timeout** prin expiration JWT (24h)
- ⚠️ **Lipsă CSRF protection** (nu e critic pentru API REST cu JWT în header, dar de menționat)

### A05:2021 – Security Misconfiguration
- ✅ **CORS configurat strict** (doar `localhost:5173` și `127.0.0.1:5173`)
- ✅ **Secret din environment variable** (nu hardcodat)
- ✅ **Upload directory separat** (`/data/uploads` în Docker, nu în root)
- ⚠️ **Headers de securitate lipsă** (X-Frame-Options, X-XSS-Protection, CSP) — de adăugat în nginx
- ⚠️ **Debug mode dezactivat în producție** (FastAPI nu are debug mode, dar `--reload` nu trebuie folosit în prod)

### A06:2021 – Vulnerable and Outdated Components
- ✅ **Dependencies fixate** în `requirements.txt` cu `>=` (nu `*`)
- ✅ **npm cu lockfile** (`package-lock.json`)
- ⚠️ **Scanare automată lipsă** (recomandat: `safety` pentru Python, `npm audit` pentru Node)

### A07:2021 – Identification and Authentication Failures
- ✅ **Parole min. 6 caractere** (validat în Pydantic)
- ✅ **Fără parole în log-uri** (hash-urile sunt stocate, nu logate)
- ✅ **Email unic** (constraint în DB + verificare la creare)
- ⚠️ **Lipsă password strength validation** (recomandat: `zxcvbn` pentru Python)
- ⚠️ **Lipsă 2FA/MFA** (nu e critic pentru app intern, dar de menționat)

### A08:2021 – Software and Data Integrity Failures
- ✅ **JWT semnat** (nu poate fi modificat fără secret)
- ✅ **CI/CD cu teste** (nu deploi cod nevalidat)
- ⚠️ **Lipsă SRI (Subresource Integrity)** pentru asset-uri CDN (nu folosim CDN extern)

### A09:2021 – Security Logging and Monitoring Failures
- ✅ **Logging implementat** (`logging` în notifier și webhooks)
- ✅ **Erori logate cu context** (emailuri, subiecte, provider)
- ⚠️ **Lipsă alerting** (recomandat: Sentry pentru error tracking)
- ⚠️ **Lipsă audit log** (cine a modificat ce și când — necesită tabel `audit_logs`)

### A10:2021 – Server-Side Request Forgery (SSRF)
- ✅ **Webhook incoming validat** cu HMAC signature (dacă e configurat secret)
- ✅ **Timeout la request-uri externe** (`httpx.AsyncClient(timeout=10)`)
- ✅ **Fără request-uri către URL-uri furnizate de user** (notifier doar către API-uri cunoscute: Resend/SendGrid)

---

## 🔧 Îmbunătățiri recomandate (puncte slabe identificate)

### 1. **Rate limiting pe autentificare** (A07)
Instalează `slowapi` și protejează `/api/auth/login`:
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/auth/login")
@limiter.limit("5/minute")
async def login(...):
    ...
```

### 2. **Password strength validation** (A07)
Adaugă `zxcvbn` în requirements și validează la creare/update utilizator:
```python
from zxcvbn import zxcvbn

result = zxcvbn(password)
if result["score"] < 2:  # 0-4, minim 2 recomandat
    raise HTTPException(422, detail="Parolă prea slabă")
```

### 3. **Security headers în nginx** (A05)
Adaugă în `frontend/nginx.conf`:
```nginx
add_header X-Frame-Options "SAMEORIGIN" always;
add_header X-Content-Type-Options "nosniff" always;
add_header X-XSS-Protection "1; mode=block" always;
add_header Referrer-Policy "strict-origin-when-cross-origin" always;
add_header Content-Security-Policy "default-src 'self'; ..." always;
```

### 4. **Audit log** (A09)
Creează tabel `audit_logs` și loghează acțiunile sensibile:
```python
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(100))  # "create_project", "delete_task"
    resource_type: Mapped[str] = mapped_column(String(50))
    resource_id: Mapped[int | None]
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    details: Mapped[str] = mapped_column(Text)  # JSON cu detalii
```

### 5. **Scanare dependențe în CI** (A06) ✅ IMPLEMENTAT
Adăugat în `.github/workflows/ci.yml`:
```yaml
- name: Scanare dependențe Python
  run: |
    pip install safety
    safety check --json

- name: Audit npm
  run: npm audit --audit-level=high
```

### 6. **HTTPS în producție** (A02)
Folosește Caddy sau nginx cu Let's Encrypt:
```caddyfile
innokan.example.com {
    reverse_proxy /api/* backend:8000
    reverse_proxy /* frontend:80
}
```

### 7. **Webhook secret pentru incoming** (A10) ✅ IMPLEMENTAT
Am adăugat `WEBHOOK_SECRET` în config — setează-l în `.env`:
```bash
WEBHOOK_SECRET=cheie-secreta-hmac-32-chars-minimum
```

### 8. **Teste E2E cu Playwright** ✅ IMPLEMENTAT
Teste automate pentru fluxuri complexe UI:
- Autentificare și autorizare
- Creare/ștergere proiecte și taskuri
- Drag & drop pe board
- Rapoarte și sprinturi
- Rulare: `npm run test:e2e`

### 9. **2FA / MFA** (A07) — RECOMANDARE PT. PRODUCȚIE
Pentru conturi admin, implementează 2FA cu TOTP:
```python
import pyotp

# La creare cont admin
otp_secret = pyotp.random_base32()
user.otp_secret = otp_secret

# La login
if user.otp_secret:
    totp = pyotp.TOTP(user.otp_secret)
    if not totp.verify(user_provided_code):
        raise HTTPException(401, "Cod 2FA invalid")
```

### 10. **Monitorizare cu Sentry** (A09) — RECOMANDARE PT. PRODUCȚIE
Adaugă Sentry pentru error tracking:
```python
import sentry_sdk

sentry_sdk.init(
    dsn="https://xxx@sentry.io/xxx",
    traces_sample_rate=1.0,
)
```

### 11. **Backup automat DB** — RECOMANDARE PT. PRODUCȚIE
Creează script de backup periodic:
```bash
#!/bin/bash
# backup.sh — rulează zilnic cron
DATE=$(date +%Y%m%d_%H%M%S)
docker compose exec -T backend sqlite3 /data/innokan.db ".backup '/data/backups/innokan_$DATE.db'"
# Păstrează ultimele 30 de backup-uri
find /data/backups -name "innokan_*.db" -mtime +30 -delete
```

---

## ✅ Concluzie

Aplicația are un **nivel mediu-de-bun de securitate** pentru un app intern:
- ✅ Protejată împotriva celor mai comune atacuri (SQLi, XSS, CSRF parțial)
- ✅ Autentificare solidă cu JWT + bcrypt
- ✅ Separare clară de roluri și permisiuni
- ⚠️ **Lipsesc câteva măsuri de "defense in depth"** (rate limiting, audit log, password strength)

**Pentru producție**, recomand:
1. Adăugare rate limiting + password strength
2. Security headers în nginx
3. HTTPS obligatoriu
4. Audit log pentru acțiuni sensibile
5. Monitoring cu Sentry

Dar pentru un **tool intern de echipe mici**, aplicația e **suficient de sigură** dacă rulezi în rețea privată/VPN.
