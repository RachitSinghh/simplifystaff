# SimplyStaff — Production Build Ticket List (PRD Part 2)

Scope: **PRD Part 2 only** — the multi-company SaaS build, to start once a buyer (the restaurant owner or another customer) commits. This file assumes `documents/TICKETS.md` (the Part 1 showcase) is already built. Tickets below are written as **extends** (builds on an existing Part 1 ticket/table) or **new** (nothing like it exists yet) — see PRD's "From Showcase to Production" table for the full hardened/extended/rebuilt/new breakdown this file follows.

Each ticket: description, acceptance criteria, dependencies, priority, and a **Phase** tag mapping to PRD's release plan (1 = harden the foundation, weeks 1–4; 2 = complete the core, weeks 5–9; 3 = add the SaaS layer, weeks 10–12; 5 = second sector, after two paying restaurants; **Backlog** = nice-to-have, not phase-gated, slot in opportunistically). Phase 4 (pilot) has no new feature tickets — PRD defines its gate as "two weeks of daily use with no data incident," which is an operating period, not a build item.

Priority key: **must-have** = the product cannot be sold without it. **nice-to-have** = improves the experience, can follow in a later release. (Same two-tier system as Part 1 — PRD Part 2's feature table doesn't define a third tier either.)

---

## Epic 0 — Harden the Foundation (Phase 1 gate: isolation tests pass, security review finds no open serious issues)

### ISO-1 — Automated tenant-isolation test suite
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md FOUND-3 (tenant-scoping dependency)

**Description:** Build an automated test suite that creates two or more companies with overlapping data shapes and proves, for every entity type (employees, locations, shifts, attendance, KPIs, targets, progress entries), that a request authenticated as Company A can never read, list, or mutate a row belonging to Company B — directly or through a nested relation (e.g. fetching a shift by ID that belongs to another company). PRD calls a tenant leak a release blocker, not a soft target, so this suite is the evidence that gate is met, and it must run in CI on every PR, not just once by hand.

**Acceptance criteria:**
- The suite covers every table listed in TECHNICAL.md §3 with a company_id column.
- At least one test attempts cross-company access by ID (not just by list filter) for each entity type, since list endpoints are the easy case to get right and direct-by-ID lookups are where leaks actually happen.
- The suite runs in CI and fails the build on any violation.
- A deliberately introduced leak (e.g. temporarily removing a `WHERE company_id` filter in a test branch) causes the suite to fail, proving it actually catches the failure mode it exists for.

---

### ISO-2 — Postgres row-level security as a second, independent lock
**Priority:** must-have · **Phase:** 1
**Depends on:** ISO-1

**Description:** Per SECURITY.md §3's explicit flag: the showcase enforces tenant boxing only in application code. Before a second paying company's data sits in the same tables as the first, add native Postgres row-level security (RLS) policies on every `company_id`-scoped table as an independent second lock — so a bug in the application-level check alone doesn't mean a full leak. Set the current company via a session variable (e.g. `SET app.current_company_id`) at the start of each request's DB session, and write an RLS policy per table that filters on it.

**Acceptance criteria:**
- Every table with a `company_id` column has an RLS policy enabled, not just a default-permit policy left in place.
- Running ISO-1's test suite with the application-level `get_current_company` dependency intentionally bypassed (simulating the exact bug this ticket defends against) still blocks cross-company access, proving RLS works independently of the app-layer check.
- Normal application queries are unaffected in behavior or noticeably in latency.

---

### ISO-3 — Pre-Phase-2 security review and remediation
**Priority:** must-have · **Phase:** 1
**Depends on:** ISO-1, ISO-2, all Phase 1 auth/admin tickets

**Description:** Run a security review (internal or external) against the hardened foundation — auth, roles, tenant isolation, audit logging — before moving into Phase 2 feature work, per the PRD's explicit Phase 1 gate. Track every finding to resolution; none marked "serious" may remain open.

**Acceptance criteria:**
- A written review record exists (findings, severity, resolution) and is kept alongside the project's other documents.
- Zero open findings classified as serious/high at the point Phase 2 work begins.

---

### ISO-4 — Rate-limit the one-time code endpoint
**Priority:** must-have · **Phase:** 1
**Depends on:** ACCT-2 (real OTP delivery)

**Description:** Implement SECURITY.md §5's "can wait until paying, must be solved before then" item #1: rate-limit `POST /api/v1/auth/otp/request` and `/verify` per phone number and per IP, so nobody can run up real SMS costs or brute-force a code by spamming requests. Surface the existing "Too many attempts. Try again in a few minutes." copy from SECURITY.md §4 once the limit trips (the Part 1 showcase ticket AUTH-3 already wrote this UI copy against a backend that didn't yet enforce it — this ticket is what makes it real).

**Acceptance criteria:**
- Exceeding a defined attempt threshold on a single phone number within a time window blocks further attempts and returns the documented message.
- The limit is enforced server-side regardless of client behavior; it cannot be bypassed by retrying from a different session with the same phone number.
- Legitimate retry-after-waiting succeeds once the window clears.

---

### ISO-5 — Phone-number recovery path
**Priority:** must-have · **Phase:** 1
**Depends on:** ACCT-1, ACCT-2

**Description:** SECURITY.md §1 flags this as unbuilt in the showcase: if a staff member's phone number changes or stops working, there is currently no self-serve way back in — someone with admin access must manually update the record. Build at minimum an admin-assisted recovery flow (an HR admin or manager updates the employee's phone number, which immediately revokes old sessions and allows a fresh OTP to the new number) and document that a self-serve path is explicitly out of scope unless revisited.

**Acceptance criteria:**
- An admin/manager with the right role can update an employee's phone number, which invalidates any outstanding OTP and existing sessions tied to the old number.
- The employee can immediately request a fresh OTP at the new number and log in.
- The change is captured in the audit log (ADMIN-2).

---

### ISO-6 — Concurrent shift-grid edit handling
**Priority:** must-have · **Phase:** 2
**Depends on:** SHIFT2-1

**Description:** SECURITY.md §5 flags two managers editing the same week's grid simultaneously as an unresolved risk (each overwriting the other's changes). Implement optimistic concurrency on shift writes (a version/updated_at check that rejects a stale write with a clear "this shift was changed by someone else, reload and retry" response) rather than silently last-write-wins.

**Acceptance criteria:**
- Two concurrent edits to the same shift, where the second is based on stale data, result in the second write being rejected with a clear conflict message, not silently overwritten.
- The grid UI surfaces the conflict and offers a reload action rather than failing silently.

---

### ISO-7 — Branch-transfer mid-review-period policy
**Priority:** must-have · **Phase:** 2
**Depends on:** KPI2-2 (review periods)

**Description:** PRD lists this as an open question: when an employee transfers branches mid-KPI-review-period, does their in-progress target follow them, reset, or split? Pick one policy, implement it, and document the choice in SECURITY.md or TECHNICAL.md so it isn't re-litigated per incident. (Recommended default, absent a stronger signal from the business: the target follows the employee — it was assigned to the person, not the location — unless the KPI is branch-specific, in which case it closes out at the transfer date and a fresh target is assignable at the new branch. Confirm with the business before building if this differs from what they expect.)

**Acceptance criteria:**
- Transferring an employee's `location_id` mid-period does not silently corrupt or orphan their active targets.
- The chosen behavior is implemented consistently across all target types and covered by a test.
- The decision is written down in a project document, not just encoded silently in code.

---

## Epic 1 — Accounts

### ACCT-1 — Email + password login for admins
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md FOUND-2, FOUND-3

**Description:** Extend the Part 1 phone-only login (TICKETS.md AUTH-1) with a second login path: email + password, for admins/owners/HR who do have a work email (PRD Part 2 must-have: "Login by email, or by phone number with a one-time code for staff without email"). Hash passwords with a modern algorithm (e.g. bcrypt/argon2) per the NFR in PRD §"Non-functional requirements — Security." An employee record can have either a phone-OTP identity, an email-password identity, or both.

**Acceptance criteria:**
- An employee with an email and password set can log in through the email path and receives the same JWT access/refresh pair as phone-OTP login.
- Password hashes use a modern, salted algorithm; plaintext passwords are never logged or stored.
- Existing phone-OTP login (Part 1) continues to work unchanged for employees without an email set.

---

### ACCT-2 — Real SMS/WhatsApp OTP delivery (Twilio Verify)
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md AUTH-1, AUTH-2

**Description:** Replace the Part 1 simulated OTP (`OTP_SIMULATION_MODE=true`, dev banner) with real delivery via Twilio Verify, per the exact flow in FRONTEND_SPEC.md B2: `POST /api/v1/auth/otp/request` now calls Twilio's `Verifications` endpoint (`Channel=sms` or `Channel=whatsapp` per the company's configured channel) instead of writing a code to `otp_codes`; `POST /api/v1/auth/otp/verify` calls Twilio's `VerificationCheck` endpoint instead of comparing against our own hash. Per FRONTEND_SPEC B2's note, Twilio holds the code and its expiry once this ships, so the `otp_codes` table becomes unnecessary and can be dropped as a schema simplification. Store `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_VERIFY_SERVICE_SID` server-side only. Set `OTP_SIMULATION_MODE=false`.

**Acceptance criteria:**
- Requesting an OTP sends a real SMS or WhatsApp message via Twilio to the entered phone number — no code is ever returned in an API response or shown in a dev banner in this build.
- Verification correctly reflects Twilio's `valid: true/false` before issuing our own JWT pair.
- `otp_codes` table is dropped via a migration once this ships, with its removal confirmed to not break ISO-5's recovery flow.
- Twilio credentials never reach the browser.

---

### ACCT-3 — Self-serve signup, email verification, free trial
**Priority:** must-have · **Phase:** 3
**Depends on:** ACCT-1

**Description:** Build the "a new company signs up" flow from PRD's user-flows section, step 1: the owner creates an account with an email and password, receives a verification email (via Resend — NOTIF-1's integration), and starts a free trial. This is the entry point to the full onboarding wizard (SAAS-3).

**Acceptance criteria:**
- Submitting the signup form creates a new `companies` row, an owner-role employee record, and sends a verification email.
- The account cannot proceed past verification until the email link is clicked.
- The company starts in an active trial state with a defined trial length, visible to the owner.

---

### ACCT-4 — SSO with Google / Microsoft
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** ACCT-1

**Description:** Standard OAuth2 authorization-code flow for both providers, per FRONTEND_SPEC.md B6 (Google via `accounts.google.com/o/oauth2/v2/auth` + token exchange at `oauth2.googleapis.com/token`; Microsoft via the equivalent `login.microsoftonline.com` endpoints). FRONTEND_SPEC explicitly defers full endpoint/payload detail until this is prioritized — treat this ticket as the trigger to do that detailed spec work first, then implement.

**Acceptance criteria:**
- A user can sign in via Google or Microsoft and is correctly matched to or creates an employee record under the right company.
- No password is required or stored for an SSO-only account.

---

### ACCT-5 — Two-factor authentication
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** ACCT-1

**Description:** Add an optional second factor (TOTP app or SMS) on top of email+password login, for admins who want it.

**Acceptance criteria:**
- An admin can enable/disable 2FA on their own account.
- Login with 2FA enabled requires the second factor before issuing a session.

---

### ACCT-6 — Custom roles with granular permissions
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** TICKETS.md FOUND-4

**Description:** Per TECHNICAL.md §3.4's note, the showcase's `role` column is a fixed enum deliberately, "becomes a lookup table only if/when Part 2's custom roles nice-to-have is built." This ticket is that migration: replace or augment the fixed enum with a `roles` + `permissions` table model, and a UI for an HR admin to define a custom role's exact permission set.

**Acceptance criteria:**
- Existing fixed roles (owner, branch_manager, shift_supervisor, staff, employee) continue to work unchanged after migration — this is additive, not a breaking change to FOUND-4's existing checks.
- An HR admin can create a new custom role, assign specific permissions to it, and assign employees to it.
- FOUND-4's enforcement correctly evaluates custom-role permissions with the same rigor as the fixed roles.

---

## Epic 2 — Organization

### ORG-1 — Departments and one direct manager per employee
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md PEOPLE-1, PEOPLE-5

**Description:** Extend the org model beyond Part 1's location-only structure: add a `departments` table (company-scoped) and a `manager_id` self-referencing FK on `employees` (one direct manager per employee, per PRD's "Organization" must-have row). A manager's "My Team" views (across the app) should be derivable from this relationship, not re-implemented per feature.

**Acceptance criteria:**
- An employee can be assigned exactly one direct manager and one department.
- A manager's scope for team-based views (dashboards, shift assignment, target assignment) correctly resolves via `manager_id`, not just via branch/location as in Part 1.
- Circular manager assignment (A manages B manages A) is rejected at write time.

---

### ORG-2 — Org chart view
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** ORG-1

**Description:** A visual tree/chart rendering the company's manager hierarchy from ORG-1's `manager_id` relationships.

**Acceptance criteria:**
- The chart renders correctly for a company with multiple departments and manager levels.
- Clicking a node opens that employee's profile.

---

## Epic 3 — People

### PPL2-1 — Field-level visibility by role
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md PEOPLE-1, PEOPLE-3

**Description:** Part 1's showcase hardcoded a fixed staff-edit field subset (TICKETS.md PEOPLE-1/PEOPLE-3). Production needs this configurable: an HR admin defines, per field on the employee record, which roles can view it and which can edit it (PRD must-have: "Profiles with contact details... where employees edit only a limited set of fields" + "Field-level visibility by role"). Build this as a visibility/editability matrix stored as data, not re-coded per field.

**Acceptance criteria:**
- An HR admin can configure, for at least the fields listed in TECHNICAL.md §3.4, which roles can view vs. edit each one.
- The employee profile UI and the underlying API both respect this configuration — a field hidden from a role in config is also blocked server-side if requested directly.
- Changing the configuration takes effect without a code deploy.

---

### PPL2-2 — CSV import with preview and row-level errors
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md PEOPLE-1

**Description:** Elevate Part 1's optional CSV import (TICKETS.md NICE-3) to the full production spec: a preview step that validates every row before any commit, surfacing errors per row (missing required field, malformed phone/email, duplicate against PPL2-4's detection) so the owner fixes them and re-previews before confirming, per PRD's "a new company signs up" flow step 4 and the production feature table's "CSV import with preview and row-level errors."

**Acceptance criteria:**
- Uploading a CSV shows a full preview table with every row's validation status before any database write occurs.
- Confirming the import only commits rows that passed validation; failed rows are reported back with the specific reason per row, not a generic failure.
- Meets PRD's data-quality success metric target context: fewer than 2% of CSV rows should fail after this preview step in real usage.

---

### PPL2-3 — CSV export of the employee directory
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md PEOPLE-1

**Description:** Export the current (role-scoped) employee directory to CSV, respecting the same company/branch/field-visibility boundaries as the on-screen directory (PPL2-1).

**Acceptance criteria:**
- The exported CSV contains only rows and fields the requesting role is entitled to see — never more than what the UI itself shows that role.
- Export works at both company-wide (owner) and branch-scoped (manager) levels.

---

### PPL2-4 — Duplicate detection on phone, email, employee ID
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md PEOPLE-1

**Description:** Part 1 already enforces per-company phone uniqueness at creation (TICKETS.md PEOPLE-1). Extend this into a proper duplicate-detection check used by both direct creation and CSV import (PPL2-2): check phone, email, and employee_code for existing matches within the company and surface a clear conflict rather than a raw constraint-violation error.

**Acceptance criteria:**
- Creating or importing an employee with a phone, email, or employee_code that already exists in the company is caught before a database constraint error, with a specific "this phone/email/ID is already in use" message naming which field conflicted.
- CSV import (PPL2-2) surfaces this as a row-level error in the preview, not a failed commit after the fact.

---

### PPL2-5 — Custom fields on the employee record
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** PPL2-1

**Description:** Let an HR admin define additional custom fields on the employee record (name, type, required/optional) without a schema migration per field — e.g. a `custom_field_definitions` + `custom_field_values` pair of tables.

**Acceptance criteria:**
- An HR admin can define a new custom field and it appears on every employee's profile form without a deploy.
- Field-level visibility (PPL2-1) applies to custom fields the same way it does to built-in ones.

---

### PPL2-6 — Document attachments on employee records
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** TICKETS.md PEOPLE-4 (R2 photo upload pattern)

**Description:** Reuse PEOPLE-4's presigned-upload pattern for arbitrary document attachments (e.g. signed contracts) against an employee record, rather than just the single photo field.

**Acceptance criteria:**
- Multiple documents can be attached to one employee record, each with a filename, upload date, and uploader.
- Only roles permitted to view that employee's full profile can view/download attachments — same gate as the profile itself.

---

### PPL2-7 — Field-by-field change history
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** ADMIN-2 (audit log)

**Description:** Surface a per-field change history on the employee profile (who changed what, when) — this is a UI/query layer on top of ADMIN-2's audit log, not a separate storage mechanism.

**Acceptance criteria:**
- Viewing an employee's profile history shows each changed field, old value, new value, who made the change, and when — sourced from the audit log, not a duplicate log.

---

## Epic 4 — Shifts & Attendance

### SHIFT2-1 — Shift templates and branch opening hours
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md SHIFT-1, PEOPLE-5

**Description:** Add reusable shift templates (a named, repeatable shift shape — role, time range) and wire up `locations.opening_hours` (already in the schema per TECHNICAL.md §3.2, "unused but harmless to store now" in Part 1) to warn a manager when a shift is scheduled outside a branch's opening hours, per PRD's "weekly shift scheduling with shift templates, branch opening hours and copy-last-week."

**Acceptance criteria:**
- A manager can save a shift as a reusable template and apply it to a new cell without re-entering the time range each time.
- Scheduling a shift outside the branch's configured opening hours surfaces a warning (not a hard block, consistent with Part 1's SHIFT-4 "warn, don't silently allow" pattern).

---

### SHIFT2-2 — Shift swap requests with manager approval (production)
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md NICE-2 (showcase version, if built), SHIFT2-1

**Description:** Elevate the Part 1 nice-to-have swap mechanic (TICKETS.md NICE-2) to a full must-have production feature per PRD's user flow "a manager plans the week" step 4: a staff member requests a swap, the manager approves or declines, and the grid reflects the outcome. If NICE-2 was never built in Part 1, build the full flow here directly rather than retrofitting a partial one.

**Acceptance criteria:**
- A staff member can request a swap against any published shift belonging to a coworker in their own branch.
- A manager sees all pending swap requests for their branch, and approving one atomically reassigns both shifts (no state where only one side updates).
- Staff are notified of the outcome via their configured channel (NOTIF-1/NOTIF-2).

---

### SHIFT2-3 — Attendance reports per person, branch, and period
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md ATT-1, ATT-3

**Description:** Build a reporting view beyond Part 1's live attendance table: filterable by person, branch, and date range, producing on-time/late/absent summaries and exportable to CSV (ties into DASH2-3's generic export capability), per PRD must-have "Attendance records and reports per person, branch and period."

**Acceptance criteria:**
- A manager can filter attendance by any date range within their branch; an owner can additionally filter across branches.
- Report totals (on-time %, late count, absent count) match a manual spot-check against the underlying `attendance_records` rows for a test period.

---

### SHIFT2-4 — Clock-in restricted to branch location
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** TICKETS.md ATT-1

**Description:** Optionally require a staff member's device location (or a branch-local QR/kiosk check-in) to be within range of the branch before accepting a clock-in, addressing PRD's open question "should clock-in be limited to the branch location?"

**Acceptance criteria:**
- The restriction is a per-company toggle (some customers may not want it), not a hardcoded global behavior.
- When enabled, a clock-in attempt from clearly outside the configured radius is rejected with a clear message; when disabled, behavior is unchanged from Part 1.

---

## Epic 5 — KPIs & Targets

### KPI2-1 — KPI weighting and overall score
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md KPI-1, KPI-2, KPI-3

**Description:** Add a `weight` to each target (or KPI-per-role default weight) and compute an employee's overall performance score as the weighted combination of their individual KPI statuses/values, per PRD must-have "Weighting and an overall score."

**Acceptance criteria:**
- An admin/manager can set a weight per target; weights for one employee's active targets are validated to make sense together (e.g. documented handling if they don't sum to 100 — decide and enforce one rule).
- The overall score is computed consistently and displayed on both the manager's team view and the employee's own performance view.

---

### KPI2-2 — Review periods that lock when closed
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md KPI-2, KPI-3

**Description:** Build a `review_periods` concept (company-scoped, start/end dates) that targets associate with. When a period closes, its targets and progress entries become read-only — no further progress entries or target edits — and final scores are calculated and stored in the employee's history, per PRD's "a review period closes" user flow.

**Acceptance criteria:**
- Attempting to add a progress entry or edit a target against a closed review period is rejected server-side.
- Closing a period triggers final score calculation and storage for every target in it, and this stored result is what historical views read — not a live recalculation against now-locked data.
- A new period starting lets managers assign new targets or explicitly carry an existing one forward (not an automatic silent carry-over).

---

### KPI2-3 — Starter KPI sets by role and sector (template-driven)
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md KPI-1, TEMPL-1

**Description:** Generalize Part 1's single hardcoded restaurant KPI set (seeded via TICKETS.md FOUND-5) into sector-template-driven starter sets, per PRD must-have "Starter KPI sets by role and sector." Loading a sector template (TEMPL-1) inserts the right `kpis` rows for that sector — this ticket is the KPI side of the template system, TEMPL-1 is the general engine.

**Acceptance criteria:**
- Loading the restaurant template inserts exactly the KPI set from PRD's sector template table (on-time attendance, customer rating, upsell rate, sales per shift, food waste).
- The same mechanism works generically for a second sector's starter set without new KPI-specific code — only new template data.

---

### KPI2-4 — Cascading goals (company → team → person)
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** KPI2-1

**Description:** Let a company-level or team-level goal cascade into derived individual targets, per PRD nice-to-have "Cascading goals from company to team to person."

**Acceptance criteria:**
- Setting a company-level goal can generate or link to team/individual targets that roll up to it.
- Progress on the parent goal reflects aggregated progress from its children.

---

### KPI2-5 — Employee acknowledgment of a target
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** TICKETS.md KPI-5

**Description:** Require/allow an employee to explicitly acknowledge (sign off on) a newly assigned target before it's considered active.

**Acceptance criteria:**
- A newly assigned target shows an "acknowledge" action to the employee; the manager can see whether it's been acknowledged yet.

---

### KPI2-6 — Self-assessment and manager comments per period
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** KPI2-2, TICKETS.md NICE-4 (manager comments, if built)

**Description:** At the close of a review period, let the employee submit a self-assessment and the manager leave a comment, both attached to that period's locked record.

**Acceptance criteria:**
- Self-assessment and manager comment are both tied to a specific closed `review_period`, not a loose free-floating note.
- Both are visible in the employee's performance history for that period going forward.

---

## Epic 6 — Dashboards

### DASH2-1 — Role-based dashboards (employee / manager / company)
**Priority:** must-have · **Phase:** 2
**Depends on:** TICKETS.md DASH-1, DASH-2, DASH-3

**Description:** Generalize Part 1's owner/staff-only dashboards into the full three-tier set PRD requires: employee (own numbers, same as Part 1 DASH-3), manager/team (their team's numbers, new), and company (full cross-branch view, extends Part 1 DASH-1/2). Each respects FOUND-4's existing scoping rules — this is a UI/aggregation expansion, not a new permission model.

**Acceptance criteria:**
- A manager has a dedicated team dashboard distinct from the owner's company-wide view, showing only their team's numbers.
- All three tiers are backed by the same underlying aggregation logic (DASH2-2) parameterized by scope, not three independently-written queries that can drift.

---

### DASH2-2 — Branch and team comparison
**Priority:** must-have · **Phase:** 2
**Depends on:** DASH2-1

**Description:** Extend Part 1's two-branch comparison (TICKETS.md DASH-2) to an arbitrary number of branches/teams, since production companies aren't capped at two locations, per PRD must-have "Branch and team comparison."

**Acceptance criteria:**
- The comparison view scales correctly to 3+ branches/teams without layout breakage (test with at least 5).
- Sorting/filtering the comparison (e.g. by attendance rate, worst-to-best) works correctly at this scale.

---

### DASH2-3 — CSV export of any dashboard table
**Priority:** must-have · **Phase:** 2
**Depends on:** DASH2-1

**Description:** Add a generic "export to CSV" action to every dashboard table, per PRD must-have and the user flow "an owner's weekly review" step 3 ("exports the table to CSV if needed"). Build this as one reusable export utility against the table component, not a bespoke export per screen.

**Acceptance criteria:**
- Every dashboard table (company, team, employee) has a working CSV export reflecting exactly the filtered/sorted state currently on screen.
- The export respects the same role-scoping as the on-screen data (PPL2-3's principle applied to dashboards).

---

### DASH2-4 — PDF performance summary per employee
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** KPI2-1

**Description:** Generate a one-page PDF summary of an employee's performance (attendance, targets, overall score) for use in review conversations.

**Acceptance criteria:**
- The PDF generates correctly for an employee with a full set of targets and attendance history, and degrades gracefully (no crash, sensible placeholder) for one with sparse data.

---

### DASH2-5 — Heatmaps and configurable widgets
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** DASH2-1

**Description:** Let an owner/admin customize their dashboard layout with configurable widgets, including heatmap-style visualizations (e.g. attendance by day-of-week by branch).

**Acceptance criteria:**
- A user can add/remove/rearrange widgets on their own dashboard without a code change.
- At least one heatmap widget type is available and renders correctly against real seeded data.

---

## Epic 7 — Notifications

### NOTIF-1 — Email notifications via Resend (targets, overdue updates)
**Priority:** must-have · **Phase:** 2
**Depends on:** KPI2-1, KPI2-2

**Description:** Implement the flow from FRONTEND_SPEC.md B3: on target-assigned, target-changed, and overdue-progress-update events, the backend calls `POST https://api.resend.com/emails` with `{from, to, subject, html}`, logs the returned `{id}` against the triggering event, and the frontend shows a confirmation toast ("Notified by email") once the backend call succeeds. No webhook/bounce-tracking in this version, per B3's explicit scope note.

**Acceptance criteria:**
- Assigning or changing a target to an employee with an email on file triggers a real email via Resend.
- An overdue progress update (a target past its expected update cadence with no new entry) triggers a reminder email to the employee and/or their manager.
- `RESEND_API_KEY` is server-side only; the frontend never calls Resend directly.

---

### NOTIF-2 — SMS/WhatsApp notifications for staff without email
**Priority:** must-have · **Phase:** 2
**Depends on:** ACCT-2 (Twilio integration already live for OTP)

**Description:** Extend the Twilio integration already wired for OTP (ACCT-2) to send shift and target notifications over SMS/WhatsApp to staff who have no email on file, per PRD must-have "SMS or WhatsApp for staff without email, used in the restaurant template," and elevate Part 1's nice-to-have shift-SMS ticket (TICKETS.md NICE-5) into this production feature. Use Twilio's Messaging API (not Verify, which is OTP-specific) for general notification content.

**Acceptance criteria:**
- A staff member with no email set receives shift-published and target-assigned notifications over their configured channel (SMS or WhatsApp, per company setting).
- An employee with an email set is not double-notified over both channels for the same event unless explicitly configured to.

---

### NOTIF-3 — Weekly digest for managers
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** NOTIF-1

**Description:** A weekly summary email to managers covering their team's attendance and KPI status for the past week.

**Acceptance criteria:**
- The digest sends on a configurable schedule and reflects that manager's actual team data for the correct date range.

---

### NOTIF-4 — Slack / Microsoft Teams alerts
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** NOTIF-1

**Description:** Optional webhook-based alerts into a customer's Slack or Teams workspace for key events (e.g. a target going off-track).

**Acceptance criteria:**
- A company can configure a webhook URL and select which event types post to it.
- Disabling the integration stops all outbound calls immediately.

---

## Epic 8 — Administration

### ADMIN-1 — Configurable ID format, review periods, basic branding
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md PEOPLE-1, PEOPLE-6

**Description:** Generalize Part 1's hardcoded `EMP-0001` employee-code format (TECHNICAL.md §3.4) into a per-company configurable pattern, let an admin define the company's default review period cadence (feeding KPI2-2), and add basic branding settings (name, logo — extending TICKETS.md NICE-1's logo field into a proper settings screen), per PRD must-have "Configurable ID format, review periods and basic branding."

**Acceptance criteria:**
- Changing the ID format setting affects only newly created employees going forward; existing employee codes are never retroactively changed.
- The default review period setting is what KPI2-2 uses when a manager creates a new period without overriding it.
- Branding settings (name, logo) are visible across the app shell (TICKETS.md SHELL-1), not just on a settings page.

---

### ADMIN-2 — Audit log: changes and sensitive-field views
**Priority:** must-have · **Phase:** 1
**Depends on:** TICKETS.md FOUND-2, FOUND-3

**Description:** Build the `audit_log` table sketched (but deliberately not built) in TECHNICAL.md §3's "Deferred to Part 2" section (`company_id`, `actor_employee_id`, `action`, `entity_type`, `entity_id`, `field_name`, `old_value`, `new_value`, `created_at`), and instrument every write path plus every read of a defined "sensitive field" set (e.g. phone, address, emergency contact, salary-adjacent fields if any exist later) to write a log entry. This is PRD's must-have "Audit log of changes and views of sensitive fields" and the foundation ADMIN-3/PPL2-7 both build on.

**Acceptance criteria:**
- Every create/update/deactivate on `employees`, `shifts`, `targets`, and `kpi_progress_entries` produces a corresponding audit_log row with before/after values.
- A defined list of "sensitive fields" additionally logs on *read*, not just write, with the viewer's identity.
- The log itself cannot be edited or deleted through any application code path — it's append-only.

---

### ADMIN-3 — Full data export for the customer
**Priority:** must-have · **Phase:** 1 or 3
**Depends on:** ADMIN-2, PPL2-3

**Description:** Give a company owner a single action that exports all of their company's data (employees, shifts, attendance, KPIs, targets, progress, audit log) in a portable format, per PRD must-have "Data export and deletion when a customer leaves" and the production features table's "Full data export for the customer." This also satisfies the DPDP/GDPR export-request requirement PRD's non-functional requirements flag.

**Acceptance criteria:**
- An owner can trigger a full export and receive a downloadable archive covering every entity type for their company only.
- The export completes successfully for a company at the seeded showcase scale and is tested at a larger synthetic scale (e.g. 300 employees) against the PRD's performance NFRs.

---

## Epic 9 — SaaS Platform Layer (Phase 3 gate: a new test company signs up and pays without help from us)

### SAAS-1 — Monthly subscription billing (Razorpay Subscriptions)
**Priority:** must-have · **Phase:** 3
**Depends on:** ACCT-3

**Description:** Implement the full flow from FRONTEND_SPEC.md B4: plans (Basic, Pro) created once via `POST /v1/plans`; an owner selecting a plan triggers `POST /api/v1/billing/subscribe` → backend calls Razorpay `POST /v1/subscriptions`; the owner completes payment at Razorpay's hosted checkout (card/bank details never touch our servers); Razorpay webhooks (`subscription.activated`, `subscription.charged`) land on `POST /api/v1/billing/webhook`, verified against `X-Razorpay-Signature` before trusting the payload, and flip the company's plan/active fields. Handle failed payments per PRD's SaaS must-have list.

**Acceptance criteria:**
- A test company can select a plan, complete Razorpay's hosted checkout, and have their account correctly activated on the right plan once the webhook lands.
- An unsigned or incorrectly signed webhook payload is rejected and never applied.
- A failed/declined payment is handled with a clear in-app state (e.g. "payment failed, update your payment method") rather than silently leaving the company in an ambiguous state.
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` are server-side only.

---

### SAAS-2 — Super admin console
**Priority:** must-have · **Phase:** 3
**Depends on:** ADMIN-2 (audit log, for logged support sessions)

**Description:** Build the separate `platform_admins` table (deliberately apart from `employees` per TECHNICAL.md §3's deferred-schema note — "a super admin is not scoped to any one company") and console: list companies, see plan/status, suspend an account (flip `companies.is_active`, never delete), and open a support session into a customer's account that is logged per PRD's "sees no personal employee data unless a customer grants access, and every grant is logged."

**Acceptance criteria:**
- A super admin can list all companies with plan and active/suspended status, and suspend/unsuspend one — suspension blocks all logins for that company's employees without deleting any data.
- Opening a support session into a customer's account requires an explicit grant mechanism and writes an audit_log entry (ADMIN-2) recording who, when, and for how long.
- A super admin cannot view any employee's personal data outside of an active, logged support session.

---

### SAAS-3 — Onboarding wizard (sector pick, template load, first staff import)
**Priority:** must-have · **Phase:** 3
**Depends on:** TEMPL-1, PPL2-2

**Description:** Build the step-by-step flow from PRD's "a new company signs up" user flow: pick a sector → load that template (TEMPL-1) → confirm/add locations and job titles (pre-filled from the template) → upload a staff CSV with preview (PPL2-2) → system generates employee IDs and sends invites by phone or email → land on the dashboard. PRD's goal-1 target: "a new company signs up, picks a sector and has its first 50 staff live within one working day" — this wizard is the thing that makes that achievable.

**Acceptance criteria:**
- Completing the wizard end-to-end for a fresh company (sector pick through first staff import) requires no manual intervention from us.
- The dashboard the owner lands on shows real headcount immediately, consistent with PRD's flow step 6.
- Invites are sent via the correct channel per employee (email if present, phone OTP flow otherwise).

---

### SAAS-4 — Usage tracking per company
**Priority:** must-have · **Phase:** 3
**Depends on:** SAAS-1

**Description:** Track usage metrics per company — employee count, location count, login events — as PRD's SaaS must-have requires, both for the super admin console (SAAS-2) and for future billing-tier enforcement (e.g. per-location pricing per PRD's plans table).

**Acceptance criteria:**
- Employee count, location count, and login counts per company are queryable and visible in the super admin console.
- Counts update in near-real-time as employees/locations are added or removed (deactivated), not on a stale batch job alone.

---

### SAAS-5 — Data export and deletion on offboarding
**Priority:** must-have · **Phase:** 3
**Depends on:** ADMIN-3

**Description:** When a customer cancels/leaves, provide the full export (reusing ADMIN-3) plus an actual deletion path for their data after an appropriate retention window, satisfying PRD's "Data export and deletion when a customer leaves" and the DPDP/GDPR deletion-request NFR.

**Acceptance criteria:**
- Cancelling a subscription triggers an offer to export data (ADMIN-3) before any deletion occurs.
- Deletion, once confirmed and the retention window has passed, actually removes the company's personal data rather than just flipping `is_active` — this is the one deliberate exception to "never delete," scoped specifically to full-company offboarding, not individual employee records within an active company.

---

### SAAS-6 — Annual billing and discount codes
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** SAAS-1

**Description:** Add an annual billing cycle option and promo/discount codes on top of SAAS-1's monthly subscription flow.

**Acceptance criteria:**
- A company can switch between monthly and annual billing; Razorpay reflects the correct cycle.
- A valid discount code correctly reduces the charged amount; an invalid/expired code is rejected with a clear message.

---

### SAAS-7 — In-app help and guided tour
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** SAAS-3

**Description:** A first-run guided tour and persistent in-app help for new companies going through onboarding (SAAS-3) and beyond.

**Acceptance criteria:**
- A new owner sees the guided tour on first login and can dismiss or replay it.
- In-app help content is reachable from every major screen.

---

### SAAS-8 — Customer health score
**Priority:** nice-to-have · **Phase:** Backlog
**Depends on:** SAAS-4

**Description:** A derived score per company based on usage patterns (login frequency, feature adoption, attendance app usage), surfaced in the super admin console (SAAS-2) to flag at-risk accounts.

**Acceptance criteria:**
- The score is computed from SAAS-4's usage data on a defined, documented formula (not a black box) and visible per company in the super admin console.

---

### SAAS-9 — Sentry error monitoring
**Priority:** must-have · **Phase:** 1
**Depends on:** none

**Description:** Per FRONTEND_SPEC.md B5: initialize `@sentry/nextjs` in `apps/web` and `sentry-sdk[fastapi]` in `apps/api`, each with its own DSN (`SENTRY_DSN_WEB`, `SENTRY_DSN_API`). No hand-built API calls — the SDK posts error events automatically once initialized. This belongs in Phase 1 (hardening) since PRD's reliability NFR (monitoring with alerts) is a Phase-1-adjacent requirement, even though B5 is filed under Part 2 integrations generally.

**Acceptance criteria:**
- An unhandled exception in either app is visible in Sentry within the expected latency, with no manual reporting code required at each call site.
- DSNs are the only Sentry-related config; no additional per-error-type integration work is needed beyond initialization.

---

### SAAS-10 — Daily backups with tested restore
**Priority:** must-have · **Phase:** 1
**Depends on:** none

**Description:** Set up automated daily backups of the production Postgres database with a documented, periodically-tested restore procedure, meeting PRD's reliability NFR: "Daily backups with a tested restore, a recovery point of 24 hours or less."

**Acceptance criteria:**
- Backups run daily and are retained per a defined policy.
- A restore has actually been performed against a backup (not just configured) and verified to produce a working database, with the procedure documented for whoever is on call.
- Recovery point objective of ≤24 hours is met by the backup cadence.

---

## Epic 10 — Sector Templates (Phase 2 for the restaurant template; Phase 5 for the rest, after two paying restaurants)

### TEMPL-1 — Sector template engine
**Priority:** must-have · **Phase:** 2
**Depends on:** PEOPLE-6 (job titles as data), KPI2-3

**Description:** Build the general template system PRD describes: "a bundle of defaults loaded when a company picks its sector... sets job titles, departments, starter KPIs, the review period, the dashboard layout, the wording on screens and which modules are switched on." Store each template as data (a structured config/seed bundle), not a code branch — per PRD's explicit rule "a template changes data and settings only. If a sector needs new code, that code becomes a module that templates can switch on." This is the engine; TEMPL-2 through TEMPL-4 are the content that rides on it.

**Acceptance criteria:**
- Loading any template inserts the correct job titles, starter KPIs, default review period, and dashboard wording for that sector — entirely through data, with zero sector-specific `if` branches in application code.
- A "module" (e.g. shifts-and-attendance) can be switched on/off per template without code changes.
- Adding a brand-new template (content only, no engine change) is demonstrably possible without touching the engine code — proven by actually adding one as part of this ticket's verification, even if that template isn't launched yet.

---

### TEMPL-2 — Restaurant template content
**Priority:** must-have · **Phase:** 2
**Depends on:** TEMPL-1

**Description:** Populate the restaurant template per PRD's exact table: job titles (owner, branch manager, chef, waiter, cashier, kitchen helper), starter KPIs (on-time attendance, customer rating, upsell rate, sales per shift, food waste), modules on (shifts and attendance). This is the first template a real customer loads, and PRD's Phase 2 gate explicitly requires it to "run end to end with real data."

**Acceptance criteria:**
- A fresh company selecting "restaurant" during onboarding (SAAS-3) ends up with exactly this job-title/KPI/module set with no manual setup.
- The restaurant template, loaded this way, supports the full PRD Part 2 restaurant user flows (shift planning, clock-in, targets, dashboards) without a gap against anything the showcase already proved out.

---

### TEMPL-3 — Marketing agency template
**Priority:** must-have · **Phase:** 5
**Depends on:** TEMPL-1, two paying restaurant customers (PRD's explicit release gate, not a technical dependency)

**Description:** Populate the marketing agency template per PRD's table: job titles (account manager, designer, copywriter, strategist), starter KPIs (billable utilization, on-time delivery, client retention, leads generated), module: KPIs and targets (no shift/attendance module — desk-based teams per PRD's sector order table).

**Acceptance criteria:**
- Selecting this template at onboarding produces exactly this job-title/KPI/module configuration.
- No shift-grid or clock-in UI is exposed to a company on this template, consistent with "Template only" (no new module) in PRD's sector-order table.

---

### TEMPL-4 — Real estate agency template
**Priority:** must-have · **Phase:** 5
**Depends on:** TEMPL-1, two paying restaurant customers (PRD's explicit release gate)

**Description:** Populate the real estate template per PRD's table: job titles (agent, team lead, administrator), starter KPIs (listings added, viewings held, deals closed, commission target), module: KPIs and targets.

**Acceptance criteria:**
- Selecting this template at onboarding produces exactly this configuration, same verification standard as TEMPL-3.

---

### TEMPL-5 — Sector selector in the onboarding wizard
**Priority:** must-have · **Phase:** 5
**Depends on:** SAAS-3, TEMPL-3, TEMPL-4

**Description:** Part 1 and early Part 2 only ever load the restaurant template (PRD: "Sector templates: restaurant data hardcoded as defaults" in the showcase → "Template system with a sector selector" in production). Once a second sector template exists, the onboarding wizard (SAAS-3) needs an actual selector UI rather than a single implicit choice.

**Acceptance criteria:**
- The onboarding wizard presents a real choice between all live templates (restaurant, marketing agency, real estate), not a single hardcoded path.
- PRD's Phase 5 gate — "template goes live for a pilot customer in under one week of work" — is achievable for a hypothetical fourth template added later, as evidence the selector and engine (TEMPL-1) stayed general.

---

## Explicitly out of scope for this ticket list

Per PRD's "What production does not build in version one," the following are not ticketed anywhere in this file and should go to a backlog noted with the requesting customer, reviewed at the end of Phase 4, not built speculatively now:

- Payroll, tips and compensation management
- Leave balances and full time-off management
- Recruitment and applicant tracking
- Onboarding and offboarding checklists (for employees — distinct from the company-onboarding wizard in SAAS-3)
- Benefits and insurance administration
- 360-degree feedback and peer reviews
- Learning and training management
- Automatic KPI pulls from POS, CRM, or analytics tools
- Native mobile apps
- Custom workflow builders and approval chains
- AI-written summaries or recommendations
- Labor-law compliance tooling for any country
- Public API and third-party marketplace
- The health clinic template and credential tracking (explicitly "only if demand is proven" per PRD's sector-order table)

---

## Dependency Graph (build order, mapped to PRD's release plan phases)

```
PHASE 1 — Harden the foundation (gate: isolation tests pass + security review clean)
  TICKETS.md FOUND-* (already built)
        │
        ▼
  ISO-1 → ISO-2 → ISO-3
  ACCT-1, ACCT-2 → ISO-4, ISO-5
  ADMIN-2 (audit log) → ADMIN-3, PPL2-7
  PPL2-2 → PPL2-3, PPL2-4
  ADMIN-1
  SAAS-9 (Sentry), SAAS-10 (backups)

PHASE 2 — Complete the core (gate: restaurant template runs end-to-end with real data)
  TEMPL-1 → TEMPL-2 ──────────────────┐
  ORG-1 → PPL2-1                      │
  SHIFT2-1 → SHIFT2-2, SHIFT2-3        ├─→ all must pass against TEMPL-2's
  KPI2-1 → KPI2-2 → KPI2-3 (needs TEMPL-1) │   restaurant data before Phase 3 starts
  DASH2-1 → DASH2-2 → DASH2-3         │
  NOTIF-1, NOTIF-2                    │
  ISO-6, ISO-7 ────────────────────────┘

PHASE 3 — Add the SaaS layer (gate: a new test company signs up and pays, unassisted)
  ACCT-3 → SAAS-3 (needs TEMPL-1, PPL2-2) → SAAS-1 → SAAS-4 → SAAS-5
  SAAS-2 (needs ADMIN-2)

PHASE 4 — Pilot (gate: two weeks of daily use, zero data incidents)
  Operational period — no new tickets. Fixes found during the pilot route back
  through the normal ticket process, not a separate phase-4 epic.

PHASE 5 — Second sector (gate: new template live for a pilot customer in <1 week of work)
  Requires: two paying restaurant customers (business gate, not a code dependency)
  TEMPL-3, TEMPL-4 → TEMPL-5

BACKLOG (nice-to-have, no phase gate — slot in opportunistically, never ahead of a
must-have in the phase currently being built):
  ACCT-4, ACCT-5, ACCT-6, ORG-2, PPL2-5, PPL2-6, SHIFT2-4, KPI2-4, KPI2-5, KPI2-6,
  DASH2-4, DASH2-5, NOTIF-3, NOTIF-4, SAAS-6, SAAS-7, SAAS-8
```
