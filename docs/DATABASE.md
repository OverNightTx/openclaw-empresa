# Database Schema — Openclaw Empresa

## Overview

Openclaw Empresa uses PostgreSQL 14+ as the primary relational database. The schema is managed with SQLAlchemy ORM models and Alembic for migrations.

## Core Models

### 1. UserModel
**Table:** `users`

User accounts with role-based access control (RBAC).

| Column | Type | Constraints |
|--------|------|-----------|
| id | UUID | Primary Key |
| username | String(100) | UNIQUE, INDEX |
| email | String(255) | UNIQUE, INDEX |
| hashed_password | String(255) | NOT NULL |
| roles | JSON | DEFAULT: `[]` |
| is_active | Boolean | DEFAULT: true |
| created_at | DateTime | Auto-generated |
| updated_at | DateTime | Auto-generated |

**Roles:** admin, auditor, viewer

---

### 2. AuditModel
**Table:** `audits`

Audit records for facilities.

| Column | Type | Constraints |
|--------|------|-----------|
| id | UUID | Primary Key |
| facility_id | String(100) | INDEX |
| facility_name | String(255) | NOT NULL |
| auditor_name | String(255) | NOT NULL |
| status | String(50) | DEFAULT: "pending" |
| compliance_percentage | Float | DEFAULT: 0.0 |
| risk_score | Float | NULLABLE |
| report_data | JSON | NULLABLE |
| created_at | DateTime | Auto-generated |
| updated_at | DateTime | Auto-generated |

**Foreign Keys:** findings (one-to-many)

**Status Values:** pending, in_progress, completed, archived

---

### 3. AuditFindingModel
**Table:** `audit_findings`

Findings identified during an audit.

| Column | Type | Constraints |
|--------|------|-----------|
| id | UUID | Primary Key |
| audit_id | String(36) | FK → audits.id, INDEX |
| category | String(100) | NOT NULL |
| severity | String(50) | NOT NULL |
| description | Text | NOT NULL |
| status | String(50) | DEFAULT: "open" |
| recommendation | Text | NULLABLE |
| created_at | DateTime | Auto-generated |
| updated_at | DateTime | Auto-generated |

**Foreign Keys:**
- audit (many-to-one)
- corrective_actions (one-to-many)

**Severity Levels:** CRITICAL, HIGH, MEDIUM, LOW

**Status Values:** open, in_progress, resolved, closed

---

### 4. CorrectiveActionModel
**Table:** `corrective_actions`

Actions taken to correct audit findings.

| Column | Type | Constraints |
|--------|------|-----------|
| id | UUID | Primary Key |
| finding_id | String(36) | FK → audit_findings.id, INDEX |
| action_description | Text | NOT NULL |
| assigned_to | String(255) | NULLABLE |
| due_date | String(50) | NULLABLE (ISO format) |
| status | String(50) | DEFAULT: "pending" |
| completion_notes | Text | NULLABLE |
| created_at | DateTime | Auto-generated |
| updated_at | DateTime | Auto-generated |

**Foreign Keys:** finding (many-to-one)

**Status Values:** pending, in_progress, completed, overdue

---

## Entity Relationships

```
UserModel
  ├── (created audits)
  └── (assigned corrective actions)

AuditModel
  ├── findings (one-to-many) ──→ AuditFindingModel
  └── report_data (JSON)

AuditFindingModel
  ├── audit (many-to-one) ──→ AuditModel
  └── corrective_actions (one-to-many) ──→ CorrectiveActionModel

CorrectiveActionModel
  └── finding (many-to-one) ──→ AuditFindingModel
```

---

## Database Setup

### Local Development (Docker)

```bash
docker-compose up -d postgres
```

This creates:
- Database: `sst_mvp`
- User: `postgres`
- Password: `postgres_dev_password`
- Port: `5432`

### Alembic Migrations

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Initial Schema

The initial schema is in `backend/migrations/001_init.sql` and includes:
- All base tables
- Indexes on foreign keys
- UUID primary keys
- Timestamp columns (created_at, updated_at)

---

## Indexing Strategy

**Indexed columns:**
- `users.username` — auth lookups
- `users.email` — email-based queries
- `audits.facility_id` — facility lookups
- `audit_findings.audit_id` — finding retrieval
- `corrective_actions.finding_id` — action retrieval

---

## Data Integrity

### Constraints
- **Uniqueness:** username, email (Users)
- **Foreign Keys:** audit_id, finding_id with CASCADE delete
- **Not Null:** Names, descriptions, categories

### Cascade Behavior
- Delete Audit → Delete all associated Findings and Actions
- Delete Finding → Delete all associated Actions

---

## Testing Database

For testing, use the in-memory fixtures in `tests/conftest.py`:
- `setup_test_users` — Pre-configured test users
- `sample_facility_data` — Test facility
- `sample_audit_request` — Test audit workflow
- `sample_coordination_request` — Test coordination workflow

Tests use the live database (configured in docker-compose) during integration tests.

---

## Performance Notes

- **Audit queries:** Use facility_id index for facility-specific audits
- **Finding queries:** Use audit_id index to retrieve findings efficiently
- **User lookups:** Index on username/email for auth performance
- **Compliance reports:** Consider materialized views for complex aggregations

---

## Future Schema Extensions

Planned columns for Phase 2:
- `AuditModel.signed_date` — E-signature date
- `AuditModel.signed_by_id` — FK to auditor user
- `AuditFindingModel.nr_reference` — NR (Norm) reference
- `CorrectiveActionModel.evidence_url` — Completion evidence
