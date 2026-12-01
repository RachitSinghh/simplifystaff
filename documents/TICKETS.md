# SimplyStaff — Showcase Build Ticket List

Scope: **PRD Part 1 only** (the restaurant demo, 3–4 week build). Part 2 (production/multi-tenant) is intentionally not ticketed — the PRD itself says "open Part 2 only after the restaurant meeting," and TECHNICAL.md frames the showcase architecture as "built now, not rebuilt later." Re-run this exercise against Part 2 once a buyer commits.

Each ticket is self-contained: description, acceptance criteria, dependencies, priority. Paste the description + acceptance criteria straight into an AI coding tool as the task brief. IDs encode dependency order within an epic, not execution order across epics — follow the dependency graph at the bottom.

Priority key: **must-have** = demo breaks without it. **nice-to-have** = only if time remains, never delays the meeting. (The showcase PRD doesn't define a "should-have" tier — every listed feature is explicitly must-have or nice-to-have, so this list preserves that split rather than inventing a middle tier.)

---

## Epic 0 — Foundation & Infrastructure

### FOUND-1 — Scaffold the FastAPI backend as a monorepo app
**Priority:** must-have
**Depends on:** none

**Description:** Add `apps/api` as a sibling to the existing `apps/web` Next.js app inside this pnpm/Turborepo monorepo. Create the folder structure: `app/main.py`, `app/core/{config.py,security.py,deps.py}`, `app/db/{base.py,session.py}`, `app/models/`, `app/schemas/`, `app/api/v1/{router.py,routes/}`, `app/services/`, `alembic/`, `tests/`, plus `pyproject.toml`, `alembic.ini`, `Dockerfile`. Because `pnpm-workspace.yaml` globs `apps/*` and expects every app to have a `package.json`, add a minimal `package.json` to `apps/api` with `"dev": "uvicorn app.main:app --reload"` and `"lint": "ruff check ."` so `turbo dev`/`turbo lint` work across both apps from the repo root without pulling Python into the JS dependency graph. Load config via `pydantic-settings` reading the env vars listed in TECHNICAL.md §4 (`DATABASE_URL`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `ENVIRONMENT`, `OTP_SIMULATION_MODE`, `CORS_ORIGINS`, `S3_*`).

**Acceptance criteria:**
- `pnpm turbo dev` starts both `apps/web` and `apps/api` from the repo root.
- `GET /health` (or FastAPI's auto `/docs`) responds on the configured port.
- CORS is configured to allow the Vercel preview + local dev URLs for `apps/web`.
- No Python dependency leaks into the JS workspace graph.

---

### FOUND-2 — Database schema and Alembic migrations for all core tables
**Priority:** must-have
**Depends on:** FOUND-1

**Description:** Using SQLAlchemy 2.0 models + Alembic migrations (never hand-applied schema changes — PRD foundation rule 6 forbids shortcuts that must be torn out later), create the tables defined in TECHNICAL.md §3: `companies`, `locations`, `job_titles`, `employees`, `otp_codes`, `refresh_tokens`, `shifts`, `attendance_records`, `kpis`, `targets`, `kpi_progress_entries`. Every table except `companies` itself carries a `company_id UUID FK → companies`, even though the showcase only ever has one company row — this is PRD foundation rule 1 and is cheap now, expensive to retrofit. All primary keys are UUIDs, not auto-increment integers. Use the exact field lists and types from TECHNICAL.md §3.1–3.11 (e.g. `employees.employee_code` auto-generated like `EMP-0001`, unique per company not globally; `employees.is_active` with every "current staff" query filtering on it per foundation rule 5 — deactivate, never delete; `attendance_records.status` enum `on_time`/`late`/`absent`; `shifts.status` enum `draft`/`published`/`cancelled`; `kpis.direction` enum `higher_is_better`/`lower_is_better`).

**Acceptance criteria:**
- `alembic upgrade head` creates every table listed above with correct FKs, enums, and nullability exactly matching TECHNICAL.md §3.
- Every non-`companies` table has a `company_id` column with a FK constraint.
- `employees.is_active` defaults to `true`; no delete endpoint exists anywhere for an employee row.
- A migration can be run forward and backward cleanly (`alembic downgrade -1` then `upgrade head` again) with no manual SQL fixups needed.

---

### FOUND-3 — Tenant-scoping dependency (`get_current_company`)
**Priority:** must-have
**Depends on:** FOUND-2

**Description:** Build exactly one shared FastAPI dependency in `app/core/deps.py` — `get_current_company(employee = Depends(get_current_employee))` — that every route filters through to get the caller's `company_id`. This is the single structural guarantee against a tenant leak: TECHNICAL.md is explicit that the only way to make a leak structurally impossible with one developer is one shared gate every query passes through, not a `WHERE company_id = ...` added by hand on fifty separate endpoints. No route handler should query any table without going through this dependency.

**Acceptance criteria:**
- `get_current_company` exists in exactly one place and is importable by every route module.
- A code review / grep check confirms no raw query in `app/api/v1/routes/*` bypasses it.
- A unit test proves a request with a valid token for Company A cannot retrieve a row whose `company_id` belongs to Company B (even though showcase only seeds one company, write the test as if two existed).

---

### FOUND-4 — Role-permission dependency and server-side enforcement
**Priority:** must-have
**Depends on:** FOUND-3

**Description:** Build a `require_role(*roles)` dependency (or equivalent) usable on any route to restrict access to `owner`, `branch_manager`, `shift_supervisor`, or `staff`, per the full capability matrix in SECURITY.md §2 (e.g. only `owner`/`branch_manager` can assign KPI targets; only `owner` sees cross-branch data; `branch_manager`/`shift_supervisor` are boxed to their own `location_id`; `staff` is boxed to their own `employee_id` row). Per SECURITY.md §3's "nested boxes" model and TECHNICAL.md's config note #2, this check lives only in FastAPI route dependencies — the Next.js `lib/roles.ts` map is UI convenience for hiding menu items, never the actual gate.

**Acceptance criteria:**
- Every route in `app/api/v1/routes/*` declares its required role(s) explicitly.
- A `staff` JWT calling a manager-only endpoint (e.g. assign-target) directly via HTTP gets a 403 with the message "You don't have access to do that" (SECURITY.md §4), regardless of what the frontend renders.
- A `branch_manager` JWT cannot read another branch's shifts, employees, or attendance even with a valid, well-formed request.
- An automated test suite covers at least one denied case per role per entity type (employees, shifts, attendance, targets, dashboards).

---

### FOUND-5 — Seed script: 25 staff, 2 branches, 4 weeks of history
**Priority:** must-have
**Depends on:** PEOPLE-1, SHIFT-1, ATT-1, KPI-1, KPI-2, KPI-3

**Description:** Write `apps/api/app/db/seed.py` (a standalone script, not an Alembic migration — TECHNICAL.md's config note #5 keeps seed data separate from schema history so resetting demo data never means rewriting migrations) that creates one company (`sector = restaurant`), two locations, a realistic job-title list (owner, branch manager, chef, waiter, cashier, kitchen helper), 25 employees distributed across both branches and roles, 4 weeks of shift + attendance history with a realistic mix of on-time/late/absent, the starter KPI set (on-time attendance, customer rating, upsell rate, food waste), and targets + progress entries for a meaningful subset of staff so the KPI progress bars and dashboards have real data to show.

**Acceptance criteria:**
- Running `python -m app.db.seed` against a fresh database populates all of the above with no errors.
- The script is idempotent or clearly documented as destructive-and-rerunnable (safe to reset demo data before a run-through).
- At least one branch shows a visibly different attendance/KPI pattern than the other, so the owner dashboard's branch comparison has something real to show.
- Running the script twice in a row either no-ops cleanly or clearly wipes and reseeds — no silent duplicate rows.

---

## Epic 1 — Shared UI Foundation

### UI-1 — Core design-system components (table, modal, toast, specialized inputs)
**Priority:** must-have
**Depends on:** none (uses existing Tailwind + shadcn/ui scaffold in `apps/web`)

**Description:** Build the product-specific components defined in FRONTEND_SPEC.md Part A that have no equivalent in DESIGN.md (which only covers the marketing-site token system): the **data table** (A4 — 44px header row in `surface-soft`/caption/muted/uppercase, 48px body rows, hairline bottom border, row-hover in `surface-card`, whole-row click target, no zebra striping, named empty states like "No staff yet. Import a CSV or add one by hand."), the **modal/dialog** (A9 — confirm size 480px / form size 640px, `ink` 40%-opacity overlay, `button-destructive` variant for deactivate/delete only, collapses to a full-screen bottom sheet under 768px), **toast** (A10 — bottom-center mobile / bottom-right desktop, 4s auto-dismiss, success/error dot), **loading skeletons** (A10 — shape-matched pulse, no spinners for anything slower than a tap), and the specialized inputs in A8: native `<input type="date">`, phone input with a fixed country-code prefix as plain text, and the **6-box OTP input** (40×48px boxes, auto-advance on entry, backspace returns focus to the previous box). All must reuse DESIGN.md tokens directly (colors, radii, spacing, elevation) — no new hex values, no new radius scale.

**Acceptance criteria:**
- Each component is a reusable component in `apps/web/components/` (or `packages/ui`), not a one-off inline implementation duplicated per screen.
- The OTP input auto-advances on digit entry and returns focus on backspace, verified by keyboard-only interaction.
- The modal becomes a bottom sheet below 768px viewport width, verified in a browser resize test.
- Every color/radius/spacing value traces to a DESIGN.md token — no literal hex or px value introduced that doesn't already exist in that file.
- WCAG 2.1 AA keyboard navigation works on the table, modal, and OTP input (tab order, focus trap in modal, escape to close).

---

### SHELL-1 — App shell: role-based sidebar, top bar, bottom tab bar
**Priority:** must-have
**Depends on:** UI-1

**Description:** Build the navigation shell per FRONTEND_SPEC.md A3, driven directly by the menu-by-role table in PRD Part 2's "End-to-end product" section (the showcase subset: Employee → Home/My Shifts/My Profile/My Performance/Directory; Supervisor → + Today's Shift/Attendance; Manager → + My Team/Schedule/Targets/Team Dashboard; Owner → + People/Locations/KPI Library/Reports — scale this to the showcase's actual four roles and screens, not the full Part 2 menu). Desktop admin/manager screens get a 240px sidebar (`canvas` background, hairline right border, active item as a `surface-card` pill) that collapses to a hamburger drawer below 1024px. Staff-facing screens (Home, My Shifts, My Profile, My Performance) never show the sidebar — they get a fixed bottom tab bar instead (4 icons, `canvas` background, 1px top hairline, active tab in `primary`). Directory is the one screen every role sees, so it lives in the sidebar on desktop and in the bottom tab bar's "Directory" slot on a staff member's phone.

**Acceptance criteria:**
- Logging in as each of the four seeded roles shows exactly the menu items that role is entitled to per SECURITY.md §2 — no manager-only link visible to a staff login, even though FOUND-4 is the real gate.
- Sidebar collapses to a hamburger drawer at <1024px; staff routes show the bottom tab bar instead of a sidebar at every width.
- Top bar shows page title, a role badge (FRONTEND_SPEC A2 color mapping), and the signed-in person's avatar with a "Log out" dropdown.

---

## Epic 2 — Authentication

### AUTH-1 — Phone + OTP backend, simulated delivery
**Priority:** must-have
**Depends on:** FOUND-2, FOUND-3

**Description:** Implement `POST /api/v1/auth/otp/request` (`{phone}`) and `POST /api/v1/auth/otp/verify` (`{phone, code}`) per SECURITY.md §1. On request: generate a 6-digit code, store only a *hashed* version in `otp_codes` (never plaintext), set an expiry, and — since `OTP_SIMULATION_MODE=true` for the showcase — return the code in the API response for a dev banner instead of sending real SMS (TECHNICAL.md §4). On verify: check the code matches, has not expired, has not already been consumed; reject silently on any failure without revealing *which* reason (SECURITY.md §4 — don't leak whether a phone number is even registered, or whether a code was wrong vs. expired vs. reused). On success, issue a JWT access token (30 min expiry) and refresh token (30 days, stored hashed in `refresh_tokens`) per TECHNICAL.md §4's `ACCESS_TOKEN_EXPIRE_MINUTES`/`REFRESH_TOKEN_EXPIRE_DAYS`. Block login entirely, before a code is even sent, for any employee with `is_active = false` ("This account is no longer active" — SECURITY.md §4).

**Acceptance criteria:**
- A code is never retrievable in plaintext from the database — only `code_hash` is stored.
- Reusing a consumed code, or using an expired code, both fail with the same generic rejection (no distinguishing message).
- A deactivated employee's OTP request is blocked before any code is generated.
- Successful verification returns both an access token and a refresh token, each with the correct expiry baked in.
- Two employees cannot share a phone number within the same company — duplicate phone + company is rejected at employee-creation time (feeds PEOPLE-1).

---

### AUTH-2 — Token refresh and session revocation
**Priority:** must-have
**Depends on:** AUTH-1

**Description:** Implement the silent-refresh flow: when an access token expires mid-use, the client presents the refresh token to get a new access token without re-prompting for a code (SECURITY.md §1, §4 — "no visible error at all"). Implement refresh-token revocation tied to deactivation: the moment an employee is marked inactive, their `refresh_tokens` rows are revoked (`revoked_at` set), logging them out everywhere immediately without any action on their part. A revoked or expired refresh token returns "Your session has ended. Log in again." without stating *why* (expired vs. admin-revoked isn't the user's business, per SECURITY.md §4).

**Acceptance criteria:**
- An access token nearing expiry is silently refreshed by the client with no visible interruption, as long as the refresh token is still valid.
- Deactivating an employee (via the admin UI or API) immediately revokes all of that employee's `refresh_tokens` rows.
- A request using a revoked or expired refresh token returns the generic "session ended" message, never a reason.

---

### AUTH-3 — Login screen and OTP entry (frontend)
**Priority:** must-have
**Depends on:** AUTH-1, UI-1

**Description:** Build the phone-number entry screen and the OTP-entry screen using the UI-1 OTP input component. Show the dev banner with the simulated code when `OTP_SIMULATION_MODE` is on (never in a real-delivery build). Surface every error state exactly as written in SECURITY.md §4's table: wrong code → "That code doesn't match. Check the code and try again."; expired → "That code has expired. Request a new one." with a resend action; too many attempts → "Too many attempts. Try again in a few minutes." (note: rate limiting itself is edge-case ATT-/SECURITY §5 item, deferred to pre-paying-customer — this ticket only needs the UI message to exist once the backend supports it); deactivated account → "This account is no longer active. Contact your manager."

**Acceptance criteria:**
- Entering a wrong code shows the exact copy from SECURITY.md §4, not a generic error.
- The OTP boxes auto-advance and support backspace-to-previous (from UI-1).
- A successful verify redirects to the correct role's home screen (SHELL-1).
- The dev banner only renders when the environment is in simulation mode.

---

### AUTH-4 — Frontend session handling (`lib/auth.ts`, `lib/api-client.ts`)
**Priority:** must-have
**Depends on:** AUTH-2, AUTH-3

**Description:** Build `apps/web/lib/api-client.ts` (typed fetch wrapper that attaches the JWT to every request) and `apps/web/lib/auth.ts` (session read, silent refresh trigger, logout) per TECHNICAL.md §2's folder plan. Logout clears local session state and calls a backend endpoint to revoke the current refresh token.

**Acceptance criteria:**
- Every authenticated API call from the frontend goes through `api-client.ts` — no component constructs its own fetch with a manually-attached token.
- A 401 from the API triggers exactly one silent-refresh attempt before falling back to the login screen.
- "Log out" (from SHELL-1's top-bar dropdown) clears the session and revokes the server-side refresh token.

---

### AUTH-5 — Client-side role map (`lib/roles.ts`) feeding the shell
**Priority:** must-have
**Depends on:** FOUND-4, SHELL-1

**Description:** Build `apps/web/lib/roles.ts`: a role → allowed-route map used only to decide what SHELL-1 renders (which sidebar items, which bottom-tab items). Document in-code that this is UI convenience only — FOUND-4's server-side dependency is the real gate, per TECHNICAL.md §4 config note #2 and PRD foundation rule 3 ("permissions are checked on the server, and not only hidden on the screen").

**Acceptance criteria:**
- Every route rendered conditionally by `roles.ts` is also independently enforced by a FOUND-4 server dependency — verified by directly calling the API as a lower-privileged role and confirming a 403, even if the UI never shows that route.
- Removing or bypassing `roles.ts` entirely (e.g. via browser devtools) does not grant any additional *data* access — only changes what's visually offered.

---

## Epic 3 — People (Staff Directory & Profiles)

### PEOPLE-1 — Employee CRUD API with auto-generated employee codes
**Priority:** must-have
**Depends on:** FOUND-2, FOUND-3, FOUND-4

**Description:** Build `app/api/v1/routes/employees.py`: create, list, get-by-id, update, and deactivate (never delete — foundation rule 5) employee records, scoped through FOUND-3/FOUND-4. On create, auto-generate `employee_code` in the `EMP-0001` format, unique per `company_id` (not globally — TECHNICAL.md §3.4). Enforce phone-number uniqueness per company at creation time (SECURITY.md §4 — "That phone number is already registered."). Role, branch (`location_id`), start date, and employee ID are admin-controlled fields; a `staff`-role caller hitting the update endpoint on their own record can only change a limited contact-style field set (phone aside, since that's the login identifier — exact field list to be finalized but must exclude `role`, `location_id`, `employee_code`, `start_date` per SECURITY.md §2's staff-member "cannot do" list).

**Acceptance criteria:**
- Creating an employee auto-assigns a unique, correctly-formatted `employee_code` scoped to that company.
- Creating a second employee with a phone number already used in the same company is rejected with the documented message.
- A `staff`-role PATCH to their own record attempting to change `role` or `location_id` is rejected server-side, even though no such control exists in the UI.
- Deactivating an employee sets `is_active = false` and `end_date`; no code path can hard-delete an employee row.
- A `branch_manager` cannot list or fetch employees from a different `location_id`; an `owner` can see all.

---

### PEOPLE-2 — Staff directory UI (search, role badges)
**Priority:** must-have
**Depends on:** PEOPLE-1, UI-1, SHELL-1

**Description:** Build the directory screen using the UI-1 data table: columns for photo, name, employee code, role (badge-pill colored per FRONTEND_SPEC A2 — owner=violet, branch manager=brand-accent blue, shift supervisor=orange, staff=neutral), branch, and phone. Support search-by-name only for the showcase (the demo flow is "search for a name and open a profile" — filters/sorting beyond that is a Part 2 feature per PRD's production feature table, not showcase scope; don't build it here). Clicking any row opens that employee's profile (PEOPLE-3). Respect FOUND-4's branch-boxing: an `owner` sees both branches, everyone else sees only their own.

**Acceptance criteria:**
- Searching by partial name filters the table correctly across both branches for an owner login, and only the manager's own branch for a manager login.
- Role badges render with the exact colors specified in FRONTEND_SPEC A2.
- Clicking a row (not just a link inside it) navigates to that employee's profile — per the A4 "row click target" spec.
- Empty state (no results) shows the documented copy pattern, not a blank table.

---

### PEOPLE-3 — Employee profile page (view/edit with field-level restriction)
**Priority:** must-have
**Depends on:** PEOPLE-1, PEOPLE-2

**Description:** Build the profile detail/edit screen: name, employee code, role, branch, phone, address, emergency contact, start date, photo. Admin/manager views show full edit access to the fields their role is permitted to touch (SECURITY.md §2); a staff member viewing their own profile can edit only their limited contact-style field subset (PEOPLE-1) and sees the rest read-only. Use native `<input type="date">` for start date (UI-1, FRONTEND_SPEC A8).

**Acceptance criteria:**
- An owner/manager can edit role, branch, start date for an employee they're permitted to manage; a staff member viewing their own profile cannot edit those same fields (UI disables them, and PEOPLE-1 rejects the request server-side if attempted directly).
- A staff member cannot open another employee's profile at all — the route itself is blocked server-side, not merely hidden in the directory.
- Saving an edit persists correctly and reflects immediately on next load (no stale cache).

---

### PEOPLE-4 — Employee photo upload (Cloudflare R2 presigned flow)
**Priority:** must-have
**Depends on:** PEOPLE-1, PEOPLE-3

**Description:** Implement the full flow from FRONTEND_SPEC.md B1: frontend calls `POST /api/v1/employees/{id}/photo/presign` with `{content_type}`; backend (holding R2 credentials server-side only — `S3_ACCESS_KEY`/`S3_SECRET_KEY`/`S3_ENDPOINT`/`S3_BUCKET`, TECHNICAL.md §4) requests a short-TTL presigned PUT URL scoped to that employee's object key and returns `{upload_url, object_key}`; frontend `PUT`s the image bytes directly to R2 with the exact `Content-Type` used at signing time (a mismatch 403s — R2 signs `Content-Type` into the URL); on a successful PUT, frontend calls `PATCH /api/v1/employees/{id}` with `{photo_url: object_key}` to persist it. Per SECURITY.md §4, a failed photo upload must never block or corrupt the rest of the profile save — it's a separate step with its own failure message: "Photo didn't upload. The rest of the profile was saved, you can add a photo later."

**Acceptance criteria:**
- The browser never sees an R2 access key or secret at any point in the flow.
- A photo upload failure (simulate by killing the network mid-PUT) leaves the rest of the profile record intact and shows the documented message, with no blocked save.
- A successfully uploaded photo displays correctly on the directory row and the profile page afterward.

---

### PEOPLE-5 — Branches (locations) management
**Priority:** must-have
**Depends on:** FOUND-2, FOUND-3

**Description:** Build CRUD for `locations` (TECHNICAL.md §3.2 — name, address, timezone, nullable opening_hours) scoped to the company. The showcase needs exactly two sample branches, but build the screen as general CRUD, not two hardcoded rows, since PRD foundation rule 2 forbids hardcoding data like this into code. `timezone` must be stored and used for all late-arrival calculations against that branch's local time, not server time (TECHNICAL.md §3.2, §4 config note #4).

**Acceptance criteria:**
- An owner can view, create, and edit locations; a manager/supervisor cannot create or edit locations, only see their own assigned one.
- The two seeded branches (FOUND-5) are real rows created through this same code path, not inserted as a special case.
- Late-arrival logic anywhere in the app reads the employee's assigned branch's `timezone`, never the server's local time.

---

### PEOPLE-6 — Job titles as editable company data
**Priority:** must-have
**Depends on:** FOUND-2, FOUND-3

**Description:** Build CRUD for `job_titles` (TECHNICAL.md §3.3), scoped to the company, with an `is_active` soft-disable rather than delete. This is what PRD foundation rule 2 means by "job titles... stored as editable data and never typed into the code" — and it's what makes future sector templates possible without new code, since loading a template later just means inserting rows here.

**Acceptance criteria:**
- The seeded job titles (owner, branch manager, chef, waiter, cashier, kitchen helper) exist as rows in `job_titles`, not as a hardcoded enum or frontend constant anywhere in the codebase.
- An owner can add/rename/retire a job title through the admin UI without a code deploy.
- Employee records reference `job_title_id`, not a free-text duplicate of the title string.

---

## Epic 4 — Shifts & Scheduling

### SHIFT-1 — Shift data model and CRUD API
**Priority:** must-have
**Depends on:** FOUND-2, FOUND-3, FOUND-4, PEOPLE-5

**Description:** Build `app/api/v1/routes/shifts.py` for `shifts` (TECHNICAL.md §3.7): create/update/list shifts scoped by `location_id`, with `employee_id` nullable (an open, unassigned slot), `status` enum `draft`/`published`/`cancelled`, and `created_by` tracking the manager. Enforce that only `owner`/`branch_manager` can create or edit shifts, and only for their own branch (except owner, cross-branch) — per SECURITY.md §2.

**Acceptance criteria:**
- A `branch_manager` can create, edit, and list shifts only for their own `location_id`; attempting to touch another branch's shifts 403s.
- A `shift_supervisor` can read today's shifts for their branch but cannot create or edit any shift (SECURITY.md §2 — "building the weekly plan is a manager action").
- `employee_id` can be left null to represent an open slot.

---

### SHIFT-2 — Weekly shift grid UI (manager view)
**Priority:** must-have
**Depends on:** SHIFT-1, UI-1

**Description:** Build the weekly grid per FRONTEND_SPEC.md A5: 7 day columns, staff-as-rows (build this orientation first, per the spec's explicit call — a time-slot-as-rows view is deferred until a manager actually asks for it). Empty cell = `surface-soft` background, dashed hairline border, centered "+" that opens an assign-shift modal (UI-1 form-size modal). Assigned cell = solid hairline border, `rounded.sm`, shows start–end time (caption) and employee name (body-sm). Draft shifts carry a "Draft" badge-pill; publishing removes the badge without changing the cell's base color, so draft/published don't visually compete.

**Acceptance criteria:**
- A manager can click an empty cell to open the assign modal, pick a staff member and time range, and save it as a draft shift.
- Draft shifts show the "Draft" badge; publishing a shift (or the whole week) removes the badge and nothing else changes visually.
- The grid only shows the manager's own branch; an owner can switch between branches.

---

### SHIFT-3 — Copy-last-week
**Priority:** must-have
**Depends on:** SHIFT-2

**Description:** Build the "copy last week" `button-secondary` positioned above the grid (not inside it, since it acts on the whole week — FRONTEND_SPEC A5). It duplicates the prior week's shift rows into the current week as new `draft`-status rows (TECHNICAL.md §3.7 — "the copy-last-week button duplicates draft rows for the new week").

**Acceptance criteria:**
- Clicking "copy last week" creates a full new set of draft shifts matching the prior week's assignments, for the currently viewed branch and week only.
- The copied shifts are `draft`, never auto-published.
- Running copy-last-week twice doesn't silently double the grid — either it's blocked, confirmed, or clearly additive/idempotent by design (pick one and test it).

---

### SHIFT-4 — Shift conflict detection and warning
**Priority:** must-have
**Depends on:** SHIFT-1, SHIFT-2

**Description:** Implement SECURITY.md §5 edge case #2 (must-handle-before-demo): if a manager assigns the same employee to two overlapping shifts, the grid must warn, not silently allow it. Per FRONTEND_SPEC A5: render a 3px `error`-colored left border plus a small warning icon on both overlapping cells. The manager can still choose to double-book — the UI refuses to stay quiet about it, it doesn't block the action outright.

**Acceptance criteria:**
- Assigning a second overlapping shift to an employee who already has one that week visibly flags both cells with the error border + icon, without preventing the save.
- The conflict check runs against the employee's full shift list for that week, not just shifts visible in the current grid view.

---

### SHIFT-5 — Staff "My Shifts" view
**Priority:** must-have
**Depends on:** SHIFT-1, AUTH-5, SHELL-1

**Description:** Build the phone-first staff view of their own upcoming shifts (PRD's "Staff view of their own upcoming shifts on a phone," must-have). Read-only; a staff member sees only shifts where `employee_id` matches their own.

**Acceptance criteria:**
- A staff login sees only their own shifts, never a coworker's, even at the same branch.
- The view renders usably on a phone viewport (<768px) with no sidebar, consistent with SHELL-1's staff-route rules.
- Only `published` shifts are shown to staff (a draft shift the manager hasn't published yet should not appear in a staff member's "My Shifts" — confirm this against SHIFT-2/3's publish flow and implement accordingly).

---

## Epic 5 — Attendance

### ATT-1 — Clock-in/out API with server-computed late flag
**Priority:** must-have
**Depends on:** SHIFT-1

**Description:** Build `app/api/v1/routes/attendance.py`: clock-in and clock-out endpoints writing to `attendance_records` (TECHNICAL.md §3.8). On clock-in, compute `status` (`on_time`/`late`/`absent`) and `minutes_late` server-side by comparing `clock_in_at` against the linked shift's `start_time` plus a grace period, converted through the branch's `timezone` (never server time — TECHNICAL.md §4 config note #4). Store the computed status, don't recompute it on every dashboard read. If no scheduled shift exists for that employee that day, clock-in still succeeds and is recorded with `shift_id = null` rather than being blocked (SECURITY.md §4). Implement edge case #3 from SECURITY.md §5: the exact minute a clock-in tips from on-time to late must be an explicit, tested boundary (e.g. clock-in at exactly `start_time + grace_period` — pick and document which side wins, then test it).

**Acceptance criteria:**
- Clocking in before the grace period deadline records `on_time`; clocking in after records `late` with correct `minutes_late`; the exact boundary second has a passing test proving which side it falls on.
- Clocking in with no scheduled shift that day succeeds with `shift_id = null`, never a blocked/error response.
- All comparisons use the employee's branch timezone, not UTC or server-local time, for the late-flag calculation itself (storage stays UTC per TECHNICAL.md §4 config note #4).

---

### ATT-2 — Clock-in/out UI (staff phone)
**Priority:** must-have
**Depends on:** ATT-1, AUTH-5

**Description:** Build the staff-facing clock-in/clock-out button on the phone-first Home screen. Handle the network-flake edge case from SECURITY.md §4: on a failed request, show "Couldn't reach the server. Trying again…" and retry automatically for a short window before surfacing a hard failure — never a silent failure or an immediate dead end on a bad mobile connection.

**Acceptance criteria:**
- Clocking in/out succeeds and immediately reflects the correct status (on time/late) on screen without a page reload.
- Simulating a dropped connection mid-request shows the retry message and recovers automatically if connectivity returns within the retry window.
- Meets PRD's performance NFR: clock-in responds in under 2 seconds on a mobile connection in normal conditions.

---

### ATT-3 — Attendance records view (per branch, per day)
**Priority:** must-have
**Depends on:** ATT-1

**Description:** Build the attendance list for `shift_supervisor` (today's shift, mark/review attendance for their branch) and `branch_manager`/`owner` (broader view — manager sees their branch, owner sees all branches) per SECURITY.md §2 and the PRD's "Attendance record per person per day showing on time, late or absent." Use the UI-1 data table with status shown via the A2 color mapping (on_time=success green, late=warning amber, absent=error red).

**Acceptance criteria:**
- A shift_supervisor sees today's attendance for their branch only; a branch_manager sees their branch's full attendance history; an owner sees all branches.
- Status colors match the A2 mapping exactly.
- The table correctly reflects records with `shift_id = null` (unscheduled clock-ins) without crashing or mis-rendering.

---

### ATT-4 — Open-ended clock-out handling
**Priority:** must-have
**Depends on:** ATT-1

**Description:** Implement SECURITY.md §5 edge case #4 (must-handle-before-demo): a staff member clocks in but never clocks out (forgets, or the app crashes). Define and implement an explicit end-of-day behavior — e.g. a scheduled job or end-of-day check that marks any `attendance_records` row with `clock_in_at` set and `clock_out_at` still null (past the shift's end time, or past end of day) as needing resolution, rather than leaving it open forever with no defined state.

**Acceptance criteria:**
- A clock-in with no matching clock-out by end of the shift/day is handled by a defined, tested rule (document which rule you chose — e.g. auto-close at shift end, or flag for manager review) rather than remaining indefinitely open with undefined downstream behavior.
- Dashboards and reports (DASH-*, ATT-3) don't break or show nonsensical duration data for a record in this state.

---

## Epic 6 — KPIs & Targets

### KPI-1 — KPI library (fixed starter set, data not code)
**Priority:** must-have
**Depends on:** FOUND-2, FOUND-3

**Description:** Build CRUD for `kpis` (TECHNICAL.md §3.9 — name, unit, direction enum `higher_is_better`/`lower_is_better`, `is_active`). The showcase starter set (on-time attendance, customer rating, upsell rate, food waste) must be inserted as rows via FOUND-5's seed script, not hardcoded as strings anywhere in the frontend — "direction" matters here specifically so food waste (lower is better) and on-time attendance (higher is better) compute on-track/off-track in opposite directions correctly downstream in KPI-3.

**Acceptance criteria:**
- The four starter KPIs exist as `kpis` rows with correct `direction` values.
- Retiring a KPI (`is_active = false`) blocks new target assignment against it ("That KPI is no longer available." — SECURITY.md §4) without deleting historical targets/progress that reference it.
- No KPI name or unit string is hardcoded in frontend components — they're fetched from this table.

---

### KPI-2 — Target assignment API
**Priority:** must-have
**Depends on:** KPI-1, PEOPLE-1

**Description:** Build create/list endpoints for `targets` (TECHNICAL.md §3.10 — employee_id, kpi_id, target_value, period_start/end, assigned_by). Only `owner`/`branch_manager` can assign a target, and only to staff within their own branch scope (SECURITY.md §2 — manager "can assign a numeric performance target to any staff member in their branch"). Reject assignment against a retired KPI (KPI-1).

**Acceptance criteria:**
- A branch_manager can assign a target to a staff member in their own branch; cannot assign to a staff member in a different branch.
- Assigning against an `is_active = false` KPI is rejected with the documented message.
- `assigned_by` correctly records the acting manager/owner's employee id.

---

### KPI-3 — Progress entries and derived status calculation
**Priority:** must-have
**Depends on:** KPI-2

**Description:** Build `kpi_progress_entries` (TECHNICAL.md §3.11 — target_id, value, recorded_at, recorded_by) create/list endpoints, plus a service function (`app/services/kpi_service.py` per TECHNICAL.md §2's folder plan) that derives the target's current progress-vs-target status from the *latest* entry rather than storing it redundantly — accounting for the KPI's `direction` (KPI-1) so a lower-is-better metric like food waste computes correctly against its target.

**Acceptance criteria:**
- Status/progress displayed anywhere in the app is always computed from the latest `kpi_progress_entries` row for that target, never a stale stored duplicate.
- A `higher_is_better` KPI (e.g. on-time attendance) and a `lower_is_better` KPI (e.g. food waste) both compute visually-correct progress against the same generic calculation logic — verified with a unit test for each direction.
- `recorded_by` is tracked for every entry.

---

### KPI-4 — Target assignment UI (manager)
**Priority:** must-have
**Depends on:** KPI-2, UI-1

**Description:** Build the "assign target" form-size modal (UI-1 A9) for a manager/owner to pick a staff member, a KPI, a numeric target value, and a period start/end (native date inputs, A8). Show a confirmation toast on success.

**Acceptance criteria:**
- The KPI dropdown only shows `is_active = true` KPIs.
- Submitting assigns correctly and the new target appears immediately on the assignee's "My Performance" view (KPI-5) without a manual refresh.
- Retired KPIs never appear as a selectable option, consistent with KPI-2's server-side rejection.

---

### KPI-5 — KPI progress bar component and staff "My Performance" view
**Priority:** must-have
**Depends on:** KPI-3, UI-1

**Description:** Build the progress bar component per FRONTEND_SPEC A6 (6px `surface-strong` track, `rounded.pill`, fill colored by the A2 status mapping, caption label like "91% / 95%" right-aligned above the bar) and the staff-facing "My Performance" screen showing their own active targets with this bar, per PRD's must-have "Staff dashboard with own attendance and targets."

**Acceptance criteria:**
- The fill color matches the A2 three-state mapping (on track=success, at risk=warning, off track=error) derived from KPI-3's calculation.
- A staff member sees only their own targets here, never a coworker's (FOUND-4 enforced, verified at the API level not just hidden in UI).
- The label correctly shows current-value-over-target-value for both higher-is-better and lower-is-better KPIs.

---

## Epic 7 — Dashboards

### DASH-1 — Owner dashboard API (headcount, attendance rate, late arrivals, KPI status per branch)
**Priority:** must-have
**Depends on:** PEOPLE-1, ATT-1, KPI-3

**Description:** Build an endpoint aggregating, per branch: headcount, attendance rate (on-time ÷ total expected clock-ins over a period), late arrivals this week, and KPI status breakdown — exactly the PRD must-have list for the owner dashboard. Scope results to all branches for `owner`, and to the caller's own branch for `branch_manager` (reusing the same endpoint with FOUND-3/4 scoping rather than building two separate endpoints).

**Acceptance criteria:**
- An owner's response includes both branches with correctly separated per-branch numbers; a manager's response includes only their own branch.
- Numbers match a manual spot-check against the seeded data (FOUND-5) for at least one branch.
- Meets PRD's performance NFR: responds fast enough to load the dashboard UI (DASH-2) within 3 seconds for a company of this seeded size.

---

### DASH-2 — Owner dashboard UI (branch comparison)
**Priority:** must-have
**Depends on:** DASH-1, UI-1

**Description:** Build the owner's dashboard screen using the FRONTEND_SPEC A7 stat-card component (canvas background, hairline border, `rounded.lg`, a `display-sm` 28px headline number, `body-sm` muted label underneath — no trend arrows or sparklines, since PRD only asks for plain numbers here) laid out so the two branches are visually comparable side by side, per PRD's must-have "Owner dashboard with headcount by branch, attendance rate, late arrivals this week and KPI status per branch." Include the dashboard's "no targets set yet" empty-state handling from SECURITY.md §5 edge case #5 — never a blank or broken chart when no KPI data exists yet for a branch.

**Acceptance criteria:**
- Both seeded branches render side-by-side with their respective headcount, attendance rate, late-arrivals, and KPI status numbers.
- Viewing the dashboard for a hypothetical branch with zero targets assigned shows "no targets set yet" copy, not an empty/broken widget (test this against a branch or company state with no targets, even if the final seed always has some).
- Stat cards use exactly the A7 spec — no added trend arrows or sparklines beyond what's specified.

---

### DASH-3 — Staff dashboard (own attendance and targets)
**Priority:** must-have
**Depends on:** ATT-1, KPI-3

**Description:** Build the staff home-screen summary of their own attendance record and active targets, per PRD's must-have "Staff dashboard with own attendance and targets." This can share components with KPI-5's "My Performance" view but is the landing/home summary specifically.

**Acceptance criteria:**
- A staff login sees only their own numbers, enforced at the API level.
- Renders correctly on a phone viewport as the Home tab in SHELL-1's bottom tab bar.

---

### DASH-4 — Stat-card count-up animation (owner dashboard, first mount only)
**Priority:** nice-to-have
**Depends on:** DASH-2

**Description:** Implement the one deliberate motion exception from FRONTEND_SPEC A12: the owner dashboard's stat cards count up from 0 to their fetched value over 1.5 seconds (ease-out) on first render only — not on every TanStack Query refetch. Build it as a lightweight `requestAnimationFrame` loop (~15 lines), not a new animation dependency. Must respect `prefers-reduced-motion` by rendering the final value immediately when that's set.

**Acceptance criteria:**
- The count-up runs once per page mount, not on background refetches of the same data.
- No new npm dependency is added for this effect.
- `prefers-reduced-motion: reduce` skips the animation entirely and shows the final number immediately.

---

## Epic 8 — Nice-to-Haves (only if time remains, never delay the meeting)

### NICE-1 — Restaurant name and logo across the app
**Priority:** nice-to-have
**Depends on:** PEOPLE-5, SHELL-1

**Description:** Add `companies.logo_url` (already in the TECHNICAL.md §3.1 schema) and surface the company name + logo in the sidebar/top bar (SHELL-1). PRD explicitly flags this as "cheap and tends to change how an owner reacts" — build it early if there's any slack, but it does not block the core demo story.

**Acceptance criteria:**
- Uploading/setting a logo URL displays it in the sidebar header and top bar across all screens.
- Absence of a logo falls back cleanly to a text wordmark, no broken image icon.

---

### NICE-2 — Shift swap request between two staff members
**Priority:** nice-to-have
**Depends on:** SHIFT-1, SHIFT-2

**Description:** Allow a staff member to request a swap of their assigned shift with another staff member's shift; a manager approves or declines. This is Part 2's full-fledged feature scaled down — showcase only needs the request + approve/decline mechanic, not the full production workflow.

**Acceptance criteria:**
- A staff member can submit a swap request referencing their own shift and a target coworker's shift.
- A manager sees pending swap requests for their branch and can approve (which actually reassigns both shifts) or decline (no change).
- A staff member cannot approve their own swap request.

---

### NICE-3 — CSV import of the real staff list
**Priority:** nice-to-have
**Depends on:** PEOPLE-1

**Description:** Build a CSV upload for employee records with a preview step, scaled down from Part 2's full "preview with row-level errors" to whatever is feasible in showcase time — even a basic preview + bulk-create is enough to let the owner import his actual staff list live in the meeting if he brings one (PRD's demo success criteria explicitly calls out "he shares real data, such as a staff list").

**Acceptance criteria:**
- Uploading a CSV with the expected columns previews the rows before committing.
- At minimum, rows with a missing required field or a duplicate phone number are flagged rather than silently imported or silently dropped.
- A successful import creates real `employees` rows through the same PEOPLE-1 code path (auto employee_code, uniqueness checks included) — not a separate bulk-insert bypassing those rules.

---

### NICE-4 — Manager comments on a target
**Priority:** nice-to-have
**Depends on:** KPI-2

**Description:** Allow a manager to leave a free-text comment on a target, visible to the assigned staff member on their "My Performance" view (KPI-5).

**Acceptance criteria:**
- A manager can add a comment to a target they assigned; the comment is visible to that staff member and to other managers of the same branch, not to staff elsewhere.
- No comment-on-comment threading or editing is required — single free-text note per target is sufficient for the showcase.

---

### NICE-5 — Real SMS/WhatsApp delivery for new shifts
**Priority:** nice-to-have
**Depends on:** SHIFT-2, AUTH-1

**Description:** Replace or supplement the in-app shift notification with a real outbound SMS/WhatsApp message when a shift is published, using the same provider pattern documented for OTP in FRONTEND_SPEC.md B2 (Twilio Verify is specified there for login codes specifically — for a generic "new shift" notification message rather than a verification code, evaluate whether Twilio's Messaging API or Verify's templated messages fit before committing code; this ticket may need a short provider-fit spike before implementation).

**Acceptance criteria:**
- Publishing a shift for a staff member triggers a real outbound message (not just the in-app "Draft" badge removal) when this feature is enabled.
- Message delivery failures don't block the publish action itself — publishing succeeds regardless of notification delivery status, consistent with the "never let a secondary action block the primary one" pattern already used for photo uploads (PEOPLE-4) and profile saves.
- Credentials for the provider are server-side only, never exposed to the browser.

---

## Dependency Graph (build order)

```
FOUND-1 → FOUND-2 → FOUND-3 → FOUND-4
                                  │
UI-1 ─────────────────────────→ SHELL-1 ─→ AUTH-5
                                               │
AUTH-1 → AUTH-2 → AUTH-3 → AUTH-4 ────────────┤
  │                                           │
  ├──────────────────────────────────────────▶ (everything below needs AUTH-4 + AUTH-5
  │                                              for route-level access control)
  │
PEOPLE-5 ─┐
PEOPLE-6 ─┤
          ▼
PEOPLE-1 → PEOPLE-2 → PEOPLE-3 → PEOPLE-4
          │
          ▼
SHIFT-1 → SHIFT-2 → SHIFT-3
          │           │
          ▼           ▼
       SHIFT-4      SHIFT-5
          │
          ▼
ATT-1 → ATT-2
  │  └─→ ATT-3
  └────→ ATT-4

KPI-1 → KPI-2 → KPI-3 → KPI-4
                  │
                  ▼
                KPI-5

PEOPLE-1 + ATT-1 + KPI-3 → DASH-1 → DASH-2 → DASH-4
                              │
                              ▼
                            DASH-3

PEOPLE-1 + SHIFT-1 + ATT-1 + KPI-1/2/3 → FOUND-5 (seed script, build last before demo rehearsal)

NICE-1..5: slot in opportunistically once their stated dependency ticket is done, never ahead of a must-have.
```

Build Epic 0 and Epic 1 first — every other epic depends on them. Within Epics 3–7, backend tickets (PEOPLE-1, SHIFT-1, ATT-1, KPI-1/2/3, DASH-1) should land before their paired UI tickets so the frontend has a real API to point at from day one, not a mocked one to rip out later.
