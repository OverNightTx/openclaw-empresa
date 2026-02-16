# Setup — Openclaw Empresa Phase 1A

## Quick Start (5 minutes)

### 1. Prerequisites
- Docker and Docker Compose installed
- Git installed
- (Optional) Python 3.10+ for local development

### 2. Clone & Initialize
```bash
git clone <repo-url>
cd openclaw-empresa
git checkout -b feature/my-feature  # For feature branches
```

### 3. Copy Environment Files
```bash
# Backend
cp backend/.env.example backend/.env

# Root (optional, for AIOS)
cp .env.example .env
```

### 4. Start Services
```bash
docker-compose up -d
```

This brings up:
- PostgreSQL (5432) with database: `sst_mvp`
- Backend FastAPI (8000)
- Frontend React (3000)
- Redis (6379, optional)

### 5. Verify Health
```bash
# Check backend health
curl http://localhost:8000/health

# Check frontend
open http://localhost:3000

# View API docs
open http://localhost:8000/docs
```

---

## Backend Development

### 1. Setup Python Environment (Local)
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run Tests Locally
```bash
cd backend
pytest tests/ -v
```

### 3. Run Linter/Type Checker
```bash
# Linting
flake8 app tests

# Type checking (if mypy is installed)
mypy app
```

### 4. FastAPI Dev Server
```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Database Management

### Create Migration
```bash
cd backend
alembic revision --autogenerate -m "description of changes"
```

### Apply Migrations
```bash
cd backend
alembic upgrade head
```

### Rollback
```bash
cd backend
alembic downgrade -1
```

### View Migration History
```bash
cd backend
alembic current
alembic history
```

---

## Code Organization

### Backend Structure
```
backend/
├── app/
│   ├── main.py              # FastAPI application entrypoint
│   ├── auth/                # Authentication (JWT, roles)
│   ├── audit/               # Audit system (completed: 7 stories)
│   ├── coordination/        # Coordination layer (completed: 8 stories)
│   ├── agents/              # AI agents integration
│   ├── db/                  # Database models, engine, sessions
│   └── common/              # Shared utilities
├── migrations/              # Alembic migrations
├── tests/                   # Pytest test suite (16+ test files)
├── requirements.txt         # Python dependencies
├── Dockerfile               # Production Docker image
└── alembic.ini             # Alembic configuration
```

### Key Files
- **main.py** — 15+ API endpoints, CORS setup, health checks
- **auth/jwt.py** — JWT token creation/verification
- **auth/in_memory_store.py** — In-memory user store (dev)
- **audit/integration.py** — Audit system orchestration
- **coordination/coordination_integration.py** — Coordination system
- **db/models.py** — SQLAlchemy ORM models (User, Audit, Finding, CorrectiveAction)

---

## Testing

### Run All Tests
```bash
pytest tests/ -v
```

### Run Specific Test File
```bash
pytest tests/test_audit_integration.py -v
```

### Run Tests with Coverage
```bash
pytest tests/ --cov=app --cov-report=html
open htmlcov/index.html
```

### Run by Marker
```bash
pytest tests/ -m "audit"      # Audit system tests
pytest tests/ -m "integration" # Integration tests
pytest tests/ -m "not slow"   # Skip slow tests
```

### Test Fixtures (conftest.py)
Available fixtures in `tests/conftest.py`:
- `client` — FastAPI TestClient
- `admin_token`, `auditor_token`, `viewer_token` — JWT tokens
- `admin_headers`, `auditor_headers`, `viewer_headers` — Auth headers
- `setup_test_users` — Pre-configured test users
- `sample_facility_data`, `sample_audit_request` — Test data

---

## Deployment

### Docker Compose (Development)
```bash
docker-compose up -d              # Start all services
docker-compose down               # Stop all services
docker-compose logs -f backend    # View backend logs
docker-compose ps                 # List running containers
```

### Build Production Image
```bash
docker build -t openclaw-empresa:latest -f backend/Dockerfile backend/
docker run -p 8000:8000 -e DATABASE_URL=... openclaw-empresa:latest
```

### Environment Variables
See `backend/.env.example` for all available configuration options.

---

## Common Tasks

### Add a New Python Dependency
```bash
cd backend
pip install package-name
pip freeze > requirements.txt
```

### Restart Backend Service
```bash
docker-compose restart backend
```

### Reset Database
```bash
docker-compose down -v postgres    # Remove postgres volume
docker-compose up -d postgres      # Recreate database
```

### View Database (psql)
```bash
docker exec -it sst_mvp_postgres psql -U postgres -d sst_mvp
```

---

## Troubleshooting

### Backend fails to start
```bash
# Check logs
docker-compose logs -f backend

# Common issue: Port 8000 already in use
lsof -i :8000
kill -9 <PID>
```

### Database connection error
```bash
# Verify postgres is healthy
docker-compose ps postgres

# Check database exists
docker exec sst_mvp_postgres psql -U postgres -l
```

### Tests fail with import errors
```bash
cd backend
pip install -e .  # Install in development mode
pytest tests/
```

### Redis connection issues
```bash
# Redis is optional (profiles: optional)
# To run redis:
docker-compose --profile optional up -d redis
```

---

## Git Workflow

### Create Feature Branch
```bash
git checkout -b feature/story-123-description
```

### Commit Changes
```bash
git add .
git commit -m "feat: implement audit workflow [Story 123]"
```

### Push to Remote
```bash
git push origin feature/story-123-description
```

### Create Pull Request
```bash
gh pr create --title "Story 123 - Audit Workflow" --body "..."
```

---

## Documentation

- **README.md** — Project overview and quick start
- **SETUP.md** — This file (development setup)
- **docs/DATABASE.md** — Database schema documentation
- **docs/stories/** — Development story files
- **docs/architecture/** — System design documents

---

## Support

For issues or questions:
1. Check existing documentation
2. Review test files for usage examples
3. Check FastAPI auto-docs: http://localhost:8000/docs
4. Review git history for similar implementations

---

## Phase 1A Checklist

- ✅ Git repo initialized
- ✅ FastAPI main.py with CORS
- ✅ PostgreSQL docker-compose
- ✅ Redis docker-compose
- ✅ Alembic migrations
- ✅ requirements.txt with all deps
- ✅ Dockerfile multi-stage
- ✅ tests/ directory with conftest.py
- ✅ Audit system (7 stories, 191 tests)
- ✅ Coordination system (8 stories)
- ✅ Auth system (JWT, roles)
- ✅ pytest.ini configuration
- ✅ .gitignore
- ✅ docs/DATABASE.md
- ✅ backend/.env.example
- ✅ SETUP.md (this file)

Ready for `docker-compose up` and `git checkout -b feature/X.Y-story`!
