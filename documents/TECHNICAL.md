# SimplyStaff — Technical Architecture Document

Nov 27, 2026 · Based on `documents/PRD.md`

This document covers the architecture to build now (PRD Part 1, the restaurant showcase) on a foundation that does not need to be rebuilt for PRD Part 2 (multi-tenant production). Every schema and structural decision below is tested against one question: "does this still work when there are 100 companies instead of one?" If yes, we build it now at showcase cost. If a Part-2-only feature would add real cost today (billing, custom roles, SSO), it is called out as **not built yet** so the showcase stays on its 3-4 week budget.

This single file is the source of truth for architecture. Keep it updated as decisions change — do not fork architecture notes into other files.

---

## 1. Tech Stack

| Layer | Choice | Why |
| --- | --- | --- |
| Frontend | Next.js (App Router) | Your stated preference. Also the right fit: staff screens need to be phone-first and fast (PRD NFR: clock-in under 2s on mobile), and Next.js gives server-rendered first paint plus client-side interactivity for the shift grid without a separate API-gateway layer on the frontend side. |
| Frontend UI | Tailwind CSS + shadcn/ui | Already scaffolded in this repo (`apps/web/components.json`, `packages/ui`). No new decision needed — reuse what's there. |
| Frontend data | TanStack Query | Shift grids, attendance, and dashboards are all server-state with polling/refetch needs (e.g. "did the late flag post yet"). TanStack Query gives caching and refetch-on-focus for free instead of hand-rolled `useEffect` fetch logic. |
| Backend | FastAPI (Python) | Your stated preference. Good fit for the KPI/status calculation logic (on track / at risk / off track) and attendance-late-flag logic, which are plain business rules best expressed as typed Python, not SQL triggers or JS glue. |
| Database | PostgreSQL | Your stated preference. Relational joins (employee → location → company, target → KPI → progress) are the natural shape here, and Postgres row-level constraints are exactly how we enforce the PRD's hard rule that no company can read another's data. |
| ORM / migrations | SQLAlchemy 2.0 + Alembic | Standard, mainstream pairing for FastAPI + Postgres. Alembic migrations are required before the first deploy regardless — PRD Part 2 phase 1 gate is "tenant isolation tests pass," which means schema changes must be scripted and reviewable, not applied by hand. |
| Auth | Custom JWT (access + refresh) | Four fixed roles, phone-OTP for staff, email+password for admins — this is simple enough that a full auth framework (fastapi-users, Auth0) is overhead the showcase doesn't need. Revisit if Part 2's SSO (nice-to-have) gets prioritized. |
| File storage | S3-compatible object storage (e.g. Cloudflare R2) | Employee photos need durable storage from day one per PRD ("photo" is a must-have profile field). Object storage with presigned upload URLs keeps large files off the API server and off the Postgres instance. |
| Background jobs | None yet | Showcase has no async work (OTP is simulated, no real SMS). Part 2 adds notifications (email/SMS reminders) — add Celery or a simple APScheduler job only when that ships. Building a job queue now would be solving a problem that doesn't exist yet. |
| Hosting (frontend) | Vercel | Native fit for Next.js, zero-config preview deploys per PR — useful for showing the owner iterations before the demo. |
| Hosting (backend + DB) — **now** | Render | FastAPI + Postgres as a long-running process is a poor fit for Vercel's serverless functions (connection pooling, cold starts on a DB-backed API). Render runs it as a normal always-on service with a managed Postgres instance, live in minutes — the right trade while there's no paying customer yet. |
| Hosting (backend + DB) — **later, once a client signs** | AWS (App Runner + RDS for Postgres, S3 for photos) | Switch when this stops being a showcase and starts being a SaaS someone pays for. AWS gives the room Render doesn't: per-customer scaling, VPC-level network isolation if an enterprise buyer asks for it, and the regional data residency PRD's DPDP/GDPR note will eventually require. Don't pay for that flexibility before there's a client who needs it. |
| Monitoring | None yet (showcase); Sentry when Part 2 starts | PRD's reliability NFRs (backups, monitoring) are explicitly Part 2 scope. Don't pay for or configure it before there's a paying customer. |

**Render → AWS migration path (when the time comes):**
Both run the same Docker container and the same `DATABASE_URL`-driven Postgres connection, so the migration is infra, not code:
1. Provision RDS Postgres, `pg_dump`/`pg_restore` the Render database into it.
2. Deploy the existing `apps/api` Dockerfile to App Runner (or ECS Fargate for more control), point `DATABASE_URL` at RDS.
3. Move employee photos from Render's attached storage (or R2, if already using it) to S3 — same presigned-URL pattern, different bucket.
4. Repoint `NEXT_PUBLIC_API_URL` on the Vercel-hosted frontend at the new backend URL, cut over DNS.
No schema change, no application code change — this is why §3's tenant-isolation design (everything scoped by `company_id`, nothing hardcoded to one host) matters more than which host you pick first.

**Not chosen / deliberately deferred:**
- **GraphQL** — the showcase has a handful of REST-shaped resources (employees, shifts, attendance, KPIs). REST + OpenAPI (FastAPI generates this for free) is less machinery.
- **Redis** — no caching or session-store need yet at 25 staff / 2 branches. Add when dashboard query load actually becomes slow (PRD performance NFR gives a concrete trigger: directory search over 1s at 1,000 records).
- **Multi-schema or database-per-tenant isolation** — PRD foundation rule 1 says "every record carries a company ID," not "every company gets its own database." A shared schema with a `company_id` column on every table, enforced through one shared query-scoping dependency, meets the isolation requirement with far less operational overhead than provisioning a database per customer. Revisit only if a specific enterprise customer contractually requires physical isolation.

---

## 2. Monorepo & Folder Structure

This repo is already a pnpm/Turborepo monorepo (`apps/*`, `packages/*`). The plan is to add the FastAPI service as a sibling app, not a separate repo, so the frontend and backend stay versioned together through the showcase → production transition.

```
simplystaff/
├── apps/
│   ├── web/                        # Next.js app (exists)
│   │   ├── app/
│   │   │   ├── (auth)/
│   │   │   │   └── login/
│   │   │   ├── (owner)/
│   │   │   │   ├── dashboard/
│   │   │   │   └── directory/
│   │   │   ├── (manager)/
│   │   │   │   ├── shifts/
│   │   │   │   └── targets/
│   │   │   ├── (staff)/
│   │   │   │   ├── my-shifts/
│   │   │   │   ├── my-profile/
│   │   │   │   └── my-performance/
│   │   │   └── layout.tsx
│   │   ├── components/
│   │   │   ├── directory/
│   │   │   ├── shifts/
│   │   │   ├── attendance/
│   │   │   ├── kpis/
│   │   │   └── dashboard/
│   │   ├── lib/
│   │   │   ├── api-client.ts        # typed fetch wrapper, attaches JWT
│   │   │   ├── auth.ts              # session read/refresh helpers
│   │   │   └── roles.ts             # role → allowed-route map (UI-side only; server is the real gate)
│   │   └── hooks/
│   │
│   └── api/                        # FastAPI service (new)
│       ├── app/
│       │   ├── main.py
│       │   ├── core/
│       │   │   ├── config.py        # env var loading (pydantic-settings)
│       │   │   ├── security.py      # JWT encode/decode, password hashing
│       │   │   └── deps.py          # get_db, get_current_employee, get_current_company
│       │   ├── db/
│       │   │   ├── base.py
│       │   │   └── session.py
│       │   ├── models/              # SQLAlchemy models, one file per entity
│       │   │   ├── company.py
│       │   │   ├── location.py
│       │   │   ├── employee.py
│       │   │   ├── job_title.py
│       │   │   ├── shift.py
│       │   │   ├── attendance.py
│       │   │   ├── kpi.py
│       │   │   ├── target.py
│       │   │   └── audit_log.py
│       │   ├── schemas/             # Pydantic request/response models, mirrors models/
│       │   ├── api/
│       │   │   └── v1/
│       │   │       ├── router.py
│       │   │       └── routes/
│       │   │           ├── auth.py
│       │   │           ├── employees.py
│       │   │           ├── shifts.py
│       │   │           ├── attendance.py
│       │   │           ├── kpis.py
│       │   │           └── dashboards.py
│       │   └── services/            # business logic: late-flag calc, KPI status calc
│       │       ├── attendance_service.py
│       │       └── kpi_service.py
│       ├── alembic/
│       │   ├── versions/
│       │   └── env.py
│       ├── tests/
│       ├── pyproject.toml
│       ├── alembic.ini
│       ├── Dockerfile
│       └── package.json             # thin shim so Turborepo can run `dev`/`lint` on this app — see config note below
│
├── packages/
│   ├── ui/                         # shared shadcn components (exists)
│   ├── eslint-config/              # (exists)
│   └── typescript-config/          # (exists)
│
└── documents/
    ├── PRD.md
    └── TECHNICAL.md                # this file
```

**Config note:** `pnpm-workspace.yaml` already globs `apps/*`, which means pnpm/Turborepo expects every folder under `apps/` to have a `package.json`. Since `apps/api` is Python, give it a minimal `package.json` with scripts that shell out to the real tooling, e.g. `"dev": "uvicorn app.main:app --reload"`, `"lint": "ruff check ."`. This keeps `turbo dev` / `turbo lint` working across both apps from the repo root without pulling Python into the JS dependency graph.

---

## 3. Database Schema

Every table below carries a `company_id` from day one (PRD foundation rule 1), even though the showcase only ever has one company row. Retrofitting tenant isolation after the fact is the single most expensive mistake this PRD explicitly warns against — it costs nothing to add the column now and a rewrite to add it later.

All primary keys are UUIDs, not auto-increment integers. Reasoning: once there are multiple companies, sequential integer IDs leak information across tenants (row counts, creation order) and make data export/import between environments harder. UUIDs cost a few extra bytes per row and are worth it before any customer data exists.

### 3.1 `companies`
The tenant boundary. One row today, one row per paying customer in production.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| name | text | |
| sector | text | `restaurant`, `agency`, `real_estate`, `clinic` — drives which template was loaded. Fixed to `restaurant` for the showcase. |
| logo_url | text, nullable | Shown across the app per the "nice-to-have" branding item. |
| is_active | boolean, default true | Super admin suspends an account by flipping this, not by deleting the row (Part 2). |
| created_at | timestamptz | |

### 3.2 `locations`
A branch. "Branch" in the PRD maps to this table.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| company_id | UUID, FK → companies | |
| name | text | e.g. "Branch 1" |
| address | text | |
| timezone | text | Needed so "late arrival" is computed against the branch's local time, not server time. |
| opening_hours | jsonb, nullable | Used by shift-template warnings in Part 2; unused but harmless to store now. |
| created_at | timestamptz | |

### 3.3 `job_titles`
Per PRD foundation rule 2: job titles are data, never hardcoded. This is what makes sector templates possible later — loading a template means inserting rows here, not shipping new code.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| company_id | UUID, FK → companies | |
| name | text | e.g. "Waiter", "Chef", "Cashier" |
| is_active | boolean, default true | |

### 3.4 `employees`
The staff directory. One table serves all four showcase roles — an owner and a waiter are both rows here, distinguished by the `role` column. This is deliberately not split into a separate `users` table yet: there is no actor in the showcase (like Part 2's platform super admin) who needs to exist without a company and an employee record. Add that split only when the super admin console is built.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| company_id | UUID, FK → companies | |
| location_id | UUID, FK → locations, nullable | Null for an owner who spans branches. |
| employee_code | text | Auto-generated, e.g. `EMP-0001`. Unique per company, not globally — two companies can both have an `EMP-0001`. |
| first_name | text | |
| last_name | text | |
| phone | text | Login identifier for staff. Unique per company. |
| email | text, nullable | Optional; required for admin email+password login in Part 2. |
| password_hash | text, nullable | Null for phone-only staff accounts. |
| role | text (enum) | `owner`, `branch_manager`, `shift_supervisor`, `staff` — fixed set for the showcase. Becomes a lookup table only if/when Part 2's "custom roles" nice-to-have is built; don't build that table now. |
| job_title_id | UUID, FK → job_titles, nullable | |
| address | text, nullable | |
| emergency_contact_name | text, nullable | |
| emergency_contact_phone | text, nullable | |
| photo_url | text, nullable | |
| start_date | date | |
| end_date | date, nullable | Set when the person leaves. |
| is_active | boolean, default true | Per foundation rule 5: employees are deactivated, never deleted. Every query that lists "current staff" filters on this. |
| created_at | timestamptz | |
| updated_at | timestamptz | |

### 3.5 `otp_codes`
Backs phone-number login. In the showcase the "sent" code is just written here and shown in a dev banner instead of actually sent (per PRD: "with the code simulated in the demo"). The table is real so swapping in a real SMS provider later is a one-file change, not a schema change.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| employee_id | UUID, FK → employees | |
| code_hash | text | Never store the plaintext code. |
| expires_at | timestamptz | |
| consumed_at | timestamptz, nullable | |
| created_at | timestamptz | |

### 3.6 `refresh_tokens`
One row per active login session, so a session can be revoked (e.g. on deactivation) without waiting for JWT expiry.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| employee_id | UUID, FK → employees | |
| token_hash | text | |
| expires_at | timestamptz | |
| revoked_at | timestamptz, nullable | |
| created_at | timestamptz | |

### 3.7 `shifts`
One row per scheduled shift slot on the weekly grid.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| company_id | UUID, FK → companies | |
| location_id | UUID, FK → locations | |
| employee_id | UUID, FK → employees, nullable | Null = an open, unassigned slot. |
| shift_date | date | |
| start_time | time | |
| end_time | time | |
| status | text (enum) | `draft`, `published`, `cancelled`. The "copy last week" button duplicates `draft` rows for the new week. |
| created_by | UUID, FK → employees | The manager who built the grid. |
| created_at | timestamptz | |

### 3.8 `attendance_records`
One row per clock-in. This is the module the PRD explicitly calls out to keep separate from core employee records (foundation rule 4) — it references `employees` and `shifts` but nothing in this table is required for the employee directory to function.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| company_id | UUID, FK → companies | |
| employee_id | UUID, FK → employees | |
| shift_id | UUID, FK → shifts, nullable | Null if someone clocks in without a scheduled shift. |
| clock_in_at | timestamptz, nullable | |
| clock_out_at | timestamptz, nullable | |
| status | text (enum) | `on_time`, `late`, `absent`. Computed server-side: `clock_in_at` vs the linked shift's `start_time` + a grace period. |
| minutes_late | integer, default 0 | Stored, not recomputed on every dashboard read. |
| created_at | timestamptz | |

### 3.9 `kpis`
The KPI library. Starter sets ("on-time attendance," "customer rating," etc.) are rows here, inserted when the sector template loads — not hardcoded strings in the frontend.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| company_id | UUID, FK → companies | |
| name | text | |
| unit | text | e.g. `%`, `rating`, `count` |
| direction | text (enum) | `higher_is_better` / `lower_is_better` — needed so "food waste" and "on-time attendance" compute on-track/off-track in opposite directions. |
| is_active | boolean, default true | |

### 3.10 `targets`
A manager's assignment of a numeric goal for one KPI to one employee.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| company_id | UUID, FK → companies | |
| employee_id | UUID, FK → employees | |
| kpi_id | UUID, FK → kpis | |
| target_value | numeric | |
| period_start | date | |
| period_end | date | |
| assigned_by | UUID, FK → employees | |
| created_at | timestamptz | |

### 3.11 `kpi_progress_entries`
Progress toward a target, entered over time. A target's current status (on track / at risk / off track — Part 2 language, but the showcase shows the same progress-vs-target bar) is derived from the latest entry, not stored redundantly.

| Field | Type | Notes |
| --- | --- | --- |
| id | UUID, PK | |
| target_id | UUID, FK → targets | |
| value | numeric | |
| recorded_at | timestamptz | |
| recorded_by | UUID, FK → employees | |

### Deferred to Part 2 (schema sketched here so the shape is known, not built now)

- **`audit_log`** (`company_id`, `actor_employee_id`, `action`, `entity_type`, `entity_id`, `field_name`, `old_value`, `new_value`, `created_at`) — PRD lists this as a Part 2 must-have, not a showcase requirement. Skipping it now avoids instrumenting every write path before there's a customer who needs the trail.
- **`platform_admins`** — the super admin console's users. Deliberately separate from `employees` because a super admin is not scoped to any one company and, per PRD, "sees no personal employee data unless a customer grants access." Needs its own table once that console is built.
- **`subscriptions` / `plans`** — billing. Out of scope until Part 2 phase 3.

### Relationship summary (plain English)

A **company** has many **locations**. Each **employee** belongs to one company and optionally one location, and has one **job title** (free text chosen from that company's own list) and one fixed **role** (owner/manager/supervisor/staff). A **shift** belongs to a location and is optionally assigned to one employee; an **attendance record** is created when someone clocks in, optionally linked back to the shift they were scheduled for. A **KPI** is a company-level metric definition; a **target** points one employee at one KPI with a numeric goal and a date range; **progress entries** are the time-stamped updates against a target. Every one of these rolls up to `company_id`, which is the single column every query filter and every access-control check depends on.

---

## 4. Environment Variables & Config Notes

### `apps/api/.env`
| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://user:pass@host:5432/simplystaff` |
| `JWT_SECRET_KEY` | Signs access/refresh tokens. Generate with `openssl rand -hex 32`, never commit. |
| `JWT_ALGORITHM` | `HS256` is sufficient for a single-service backend. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Short-lived, e.g. `30`. |
| `REFRESH_TOKEN_EXPIRE_DAYS` | e.g. `30`. |
| `ENVIRONMENT` | `development` / `staging` / `production` — gates things like OTP simulation. |
| `OTP_SIMULATION_MODE` | `true` for the showcase: codes are written to `otp_codes` and returned in the API response for the demo, never actually sent. Must be `false` before any real customer uses the product. |
| `CORS_ORIGINS` | Comma-separated list, must include the Vercel preview and production URLs for `apps/web`. |
| `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET` | Object storage for employee photos. |
| `SMS_PROVIDER_*` | Not needed for the showcase (OTP is simulated). Placeholder for Part 2's real SMS/WhatsApp delivery. |

### `apps/web/.env.local`
| Variable | Purpose |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | Base URL of the FastAPI service, e.g. `http://localhost:8000` locally. |
| `NEXT_PUBLIC_APP_ENV` | `development` / `staging` / `production`. |

### Config notes before writing code
1. **Tenant scoping is one shared dependency, not per-route logic.** Build `get_current_company(employee = Depends(get_current_employee))` once in `app/core/deps.py` and require every route to filter through it. PRD Part 2 calls a tenant leak a release blocker — the only way to guarantee that with one developer is to make the leak structurally impossible (every query goes through one function) rather than remembering to add a `WHERE company_id = ...` by hand on every endpoint.
2. **Permissions are enforced in FastAPI route dependencies, not in the Next.js UI.** The frontend `lib/roles.ts` map is for hiding menu items, nothing more — PRD foundation rule 3 is explicit that hiding a button is not access control.
3. **Run Alembic from the start.** Even for the showcase's single deploy, hand-applied schema changes are exactly the kind of shortcut PRD foundation rule 6 forbids ("no shortcuts that must be torn out later").
4. **Store all timestamps in UTC**, convert to a location's `timezone` only at render/compute time (the late-flag calculation in particular). Storing local time would break the moment a company has branches in two timezones.
5. **Seed data belongs in a script, not in migrations.** Keep `apps/api/app/db/seed.py` for the 25 sample staff / 4 weeks of history separate from Alembic migrations, so resetting demo data doesn't require rewriting schema history.
