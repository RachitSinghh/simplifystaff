# SimplyStaff — Frontend Specification Document

Nov 27, 2026 · Based on `documents/PRD.md`, `documents/DESIGN.md`, `documents/TECHNICAL.md`, `documents/SECURITY.md`

This document defines two things. Part A is the design system for the application screens, the dashboards, tables, forms, shift grid and modals that `apps/web` actually ships. Part B is the integration spec for every third-party service the app calls at runtime, what it does, which endpoint is called, what we send and what comes back.

`documents/DESIGN.md` already defines a full token system, lifted from Cal.com's marketing site. That file says plainly it does not cover "the actual booking widget surface, the product, not a marketing surface." That is exactly our gap. SimplyStaff has no marketing site yet, it is an internal tool, a staff directory, a shift grid, dashboards. So Part A below does not replace DESIGN.md and does not edit it. It reuses every color, type size, radius and spacing token already defined there, and adds the product-specific components DESIGN.md was never meant to cover: tables, modals, the shift grid, status badges, an OTP input, a sidebar.

On the "pick something like Cal.com" brief: Cal.com's actual scheduling engine is not an API we integrate with. DESIGN.md already treats it as a visual reference only, the look and feel, not the product. The workaround is what Part A does, borrow the visual language, build our own shift and attendance module per `documents/TECHNICAL.md` §3.

If a rule here conflicts with DESIGN.md's own tokens, DESIGN.md wins for anything it already defines. This file only fills the gaps.

---

## Part A. Design System

### A1. Foundation tokens (inherited from DESIGN.md, not redefined)

| Token group | Source | Reused as-is |
| --- | --- | --- |
| Color palette | DESIGN.md `colors:` | `primary` #111111, `canvas` #ffffff, `surface-soft` #f8f9fa, `surface-card` #f5f5f5, `surface-strong` #e5e7eb, `hairline` #e5e7eb, `ink` #111111, `body` #374151, `muted` #6b7280, `success` #10b981, `warning` #f59e0b, `error` #ef4444, `brand-accent` #3b82f6, badge pastels `#fb923c` `#ec4899` `#8b5cf6` `#34d399` |
| Border radius | DESIGN.md `rounded:` | `sm` 6px, `md` 8px, `lg` 12px, `xl` 16px, `pill`/`full` 9999px |
| Spacing | DESIGN.md `spacing:` | 4px base unit, `xxs` 4 through `xxl` 48 |
| Buttons | DESIGN.md `button-primary`, `button-secondary`, `button-icon-circular` | Used unchanged for in-app actions |
| Text input | DESIGN.md `text-input`, `text-input-focused` | Used unchanged |
| Elevation | DESIGN.md `0 1px 2px rgba(0,0,0,0.05)` and `0 4px 12px rgba(0,0,0,0.08)` | Used unchanged for modals and dropdowns |

One deliberate typography change for the app: **Cal Sans is marketing-only**. In-app headings use Inter 600 (`{typography.title-lg}` / `title-md}` / `title-sm}`), never the display sizes. A dashboard heading at 64px with negative tracking would read as a landing page, not a tool someone uses forty hours a week. Inter alone, set tighter and smaller, is the whole type system inside the product.

### A2. Status colors

No new hex values. Attendance and KPI status reuse DESIGN.md's existing semantic colors directly, since both are a three-state "good / caution / bad" scale that already exists:

| State | Attendance | KPI progress | Color token |
| --- | --- | --- | --- |
| Good | On time | On track | `{colors.success}` #10b981 |
| Caution | Late | At risk | `{colors.warning}` #f59e0b |
| Bad | Absent | Off track | `{colors.error}` #ef4444 |

Role tags in the staff directory reuse the badge pastel set, keeping green and red out of that set since those two colors are already claimed by attendance and KPI status and reusing them for roles would make a profile page look like it's flagging a problem:

| Role | Color token |
| --- | --- |
| Owner | `{colors.badge-violet}` #8b5cf6 |
| Branch manager | `{colors.brand-accent}` #3b82f6 |
| Shift supervisor | `{colors.badge-orange}` #fb923c |
| Staff | `{colors.surface-strong}` #e5e7eb background, `{colors.ink}` text (the default role gets the neutral tag, not a color) |

### A3. App shell and navigation

The menu-by-role table in PRD Part 2 ("End-to-end product") is the actual spec here, this just gives it pixels.

- **Sidebar** (`sidebar-nav`): 240px wide, `{colors.canvas}` background, 1px `{colors.hairline}` right border. Logo and company name top, menu items below in `{typography.nav-link}`. The active item gets a `{colors.surface-card}` background pill, `{rounded.md}`, the same "pill-in-pill" idea DESIGN.md uses for `nav-pill-group`, reused here for nav state instead of a left-border accent bar.
- **Top bar**: 64px, same height as DESIGN.md's `top-nav`, carries the page title, a role badge (A2), and the signed-in person's avatar with a dropdown for "Log out."
- **Desktop vs mobile split**: per PRD's compatibility NFR, admin and manager screens (People, Locations, KPI Library, Reports, Settings, Schedule) are desktop-first, the sidebar stays visible down to 1024px and collapses to a hamburger drawer below that. Staff screens (Home, My Shifts, My Profile, My Performance) are phone-first and never show the sidebar, staff get a **bottom tab bar** instead, four icons, `{colors.canvas}` background, 1px top hairline, active tab in `{colors.primary}`, fixed to the viewport bottom.
- **Directory** is the one screen every role can see, so it renders the sidebar on desktop and folds into the bottom tab bar's "Directory" slot on a staff member's phone.

### A4. Data table

Not covered by DESIGN.md, which has no tables, only cards. New component, built from existing tokens:

| Part | Spec |
| --- | --- |
| Header row | `{colors.surface-soft}` background, `{typography.caption}` text in `{colors.muted}`, uppercase, 44px tall |
| Body row | 48px tall, `{typography.body-sm}` text in `{colors.ink}`, 1px `{colors.hairline}` bottom border |
| Row hover | `{colors.surface-card}` background | 
| Row click target | the whole row opens the record, not just a link inside it |
| Sort indicator | small chevron in `{colors.muted}` next to the active column header |
| Zebra striping | none, the hairline divider is enough separation at this density |
| Empty state | centered `{typography.body-md}` in `{colors.muted}`, one line stating what's missing and the action that fixes it, e.g. "No staff yet. Import a CSV or add one by hand." |

DESIGN.md's own iteration guide says "never document hover," written for a marketing site where hover adds nothing. A data table is a different kind of surface, hover is how a person tracks which row their cursor is over across 25+ rows, so it's specified here deliberately rather than carried over by default.

### A5. Shift grid

The weekly grid is the one screen with no analog anywhere in DESIGN.md.

- **Layout**: 7 day columns across the top, rows are either time slots or staff names depending on view density (PRD doesn't fix this, build staff-as-rows first since that matches "assign staff to a cell," add a time-slot view later only if a manager asks for it).
- **Empty cell**: `{colors.surface-soft}` background, 1px dashed `{colors.hairline}` border, centered `+` in `{colors.muted}`, click opens the assign-shift modal.
- **Assigned cell**: `{colors.canvas}` background, solid 1px `{colors.hairline}` border, `{rounded.sm}`, shows the shift's start–end time in `{typography.caption}` and the employee name in `{typography.body-sm}`.
- **Draft vs published**: a draft shift carries a small `badge-pill` reading "Draft" in `{colors.muted}` on `{colors.surface-card}`. Publishing removes the badge, the grid itself does not change color, the badge is the only signal, so published and draft cells don't compete visually.
- **Conflict**: SECURITY.md's edge case #2 ("grid should warn, not silently allow") gets a 3px `{colors.error}` left border on both overlapping cells plus a small warning icon, the manager still can double-book, the UI just refuses to stay quiet about it.
- **Copy-last-week**: a `button-secondary` fixed above the grid, not inside it, since it acts on the whole week, not one cell.

### A6. KPI progress bar

- Track: `{colors.surface-strong}`, 6px tall, `{rounded.pill}`.
- Fill: the A2 status color for that target's current state, width proportional to progress against the target value.
- Label: `{typography.caption}` showing the current value over the target, e.g. "91% / 95%", right-aligned above the bar.

### A7. Stat card (dashboards)

Extends DESIGN.md's `feature-icon-card` (canvas background, hairline border, `{rounded.lg}`, `{spacing.lg}` padding) with one addition: a headline number in `{typography.display-sm}` (28px, the smallest display size, large enough to scan a dashboard at a glance without borrowing the marketing site's 64px hero scale) and a `{typography.body-sm}` label underneath in `{colors.muted}`. No trend arrows or sparkline, PRD's dashboard spec is headcount, attendance rate, late arrivals and KPI status as plain numbers, not a trends feature anyone asked for.

### A8. Inputs beyond text

| Component | Spec |
| --- | --- |
| Select / dropdown | Same shell as `{component.text-input}` (height 40px, `{rounded.md}`, hairline border), a chevron icon right-aligned, options list in a `{rounded.md}` card with the same elevation as a modal |
| Date picker | Native `<input type="date">` on both mobile and desktop. The platform control already meets the accessibility and locale requirements a custom calendar widget would have to rebuild, and PRD's date fields (start date, period start/end) don't need a custom range picker |
| Phone input | `{component.text-input}` with a fixed country-code prefix shown as plain text inside the field, not a separate dropdown, since the showcase and the restaurant template are single-country |
| OTP code input | Six individual 40×48px boxes, `{rounded.sm}`, 1px `{colors.hairline}` border, `{typography.title-md}` numerals, auto-advances focus to the next box on entry, backspace returns to the previous box. Matches the login flow in SECURITY.md §1 |

### A9. Modal / dialog

Not in DESIGN.md's scope at all. Two sizes cover every case in the PRD, a confirm dialog and a form dialog, there is no third size to invent.

| Part | Spec |
| --- | --- |
| Overlay | `{colors.ink}` at 40% opacity, no blur |
| Surface | `{colors.canvas}`, `{rounded.lg}`, drop shadow `0 4px 12px rgba(0,0,0,0.08)` (DESIGN.md's existing elevated-card shadow) |
| Confirm size | 480px max width. Used for "Deactivate employee," "Delete shift," "Publish week" |
| Form size | 640px max width. Used for "Add employee," "Assign target," "Add location" |
| Header | `{typography.title-lg}` title left, `{component.button-icon-circular}` close button right |
| Footer | Right-aligned button row, `button-secondary` ("Cancel") then the primary action |
| Destructive action | New variant, `button-destructive`: `{colors.error}` background, `{colors.on-primary}` text, same shape as `button-primary`. Used only for deactivate/delete actions, never for a routine save |
| Mobile (<768px) | The modal becomes a full-screen sheet sliding up from the bottom, the same collapse pattern DESIGN.md already uses for its hamburger menu, reused here instead of inventing a second mobile pattern |

### A10. Toast and loading

- **Toast**: bottom-center on mobile, bottom-right on desktop, `{colors.ink}` background, `{colors.on-dark}` text, `{rounded.md}`, auto-dismisses after 4 seconds, success toasts get a small `{colors.success}` dot, error toasts a `{colors.error}` dot.
- **Loading**: skeleton rows matching the shape of the data table or card grid underneath them, `{colors.surface-strong}` on a subtle pulse. No spinner-in-a-circle for anything that takes longer than a tap, a skeleton tells the person what's about to appear.

### A11. Accessibility and responsive rules

Carried directly from PRD's non-functional requirements, not a new decision:

- WCAG 2.1 AA, full keyboard navigation on every form and table.
- Touch targets at minimum 40×40px, matching DESIGN.md's own button height, the one place this spec and DESIGN.md already agree without needing a new rule.
- Breakpoints reuse DESIGN.md's scale (mobile <768px, tablet 768–1024px, desktop 1024–1440px), the app simply swaps "hamburger nav" for "bottom tab bar" on the staff-facing routes per A3.

### A12. Motion

No decorative animation. PRD's performance NFRs are a budget, not a suggestion, dashboard load under 3 seconds at 300 employees, clock-in under 2 seconds on mobile, staff screens built phone-first for exactly the weak-connection case where every extra render-blocking transition is felt. Lightweight, static components are the actual performance strategy, animation would be spending that budget on polish instead of on the load time PRD already commits to.

The only motion that exists is functional, not decorative:

| Where | Motion | Duration |
| --- | --- | --- |
| Modal / sheet open and close (A9) | Slide/fade, ease-out | 150ms |
| Toast enter and exit (A10) | Slide/fade | 150ms |
| Skeleton loading (A10) | Opacity pulse loop | ~1.2s |
| Stat-card number, first mount only (A7) | Eased count-up from 0 to the fetched value | 1.5s |
| Button press, input focus | Instant color/border change, no transition | 0ms |

One narrow, deliberate exception to the no-decorative-motion rule: the owner dashboard's stat cards (A7) count up from 0 on their first render, the same technique Dodo Payments uses on their marketing site's stat counters, a 1.5 second `ease-out` tween of the displayed number. It earns the exception because it's cheap in a way the ruled-out cases aren't: it runs once per page mount, not on every TanStack Query refetch, costs a ~15-line `requestAnimationFrame` loop rather than a new animation dependency (Dodo pulls in GSAP, but they already load it for five other things on that page, we'd be loading it for this one), and still respects `prefers-reduced-motion` by rendering the final value immediately when that's set.

Still explicitly not built: animated route transitions, hover-reveal effects, scroll-triggered reveals, and a count-up on anything that re-renders often (a table row, a live attendance status). Those are the textbook case of decorative motion that delights once and then costs load time or distraction on every visit after.

`prefers-reduced-motion` disables even the four rows above, falling back to an instant cut with no transition at all.

---

## Part B. Third-party API and integration spec

Everything below is a service the app calls over the network at runtime. Vercel and Render are infrastructure, not integrations, the app's code never constructs a request to them, so they're out of scope here and already covered in `documents/TECHNICAL.md` §1.

| Service | What it's for | Status |
| --- | --- | --- |
| Cloudflare R2 | Employee photo storage | Showcase, must-have now |
| Twilio Verify | OTP delivery over SMS and WhatsApp | Part 2, showcase simulates this per SECURITY.md |
| Resend | Transactional email | Part 2 |
| Razorpay Subscriptions | Billing | Part 2, phase 3 |
| Sentry | Error monitoring | Part 2 |
| Google / Microsoft OAuth | SSO login | Part 2, nice-to-have, not committed |

### B1. Cloudflare R2 — employee photos

**What it does.** S3-compatible object storage for the one binary asset the PRD requires on day one, the employee profile photo. Already named as the choice in `documents/TECHNICAL.md` §1.

**Flow.**

1. Frontend asks the backend for permission to upload: `POST /api/v1/employees/{id}/photo/presign` with `{content_type: "image/jpeg"}`.
2. Backend (holding the R2 credentials, never the browser) asks R2 for a presigned PUT URL scoped to that employee's object key, with a short TTL. R2's S3 API endpoint is `https://<ACCOUNT_ID>.r2.cloudflarestorage.com`, the bucket addressed as a subdomain or path. Source: Cloudflare R2 presigned URL docs, `developers.cloudflare.com/r2/api/s3/presigned-urls`.
3. Backend returns `{upload_url, object_key}` to the frontend.
4. Frontend does the upload itself, directly to R2, bypassing our own API for the large binary: `PUT <upload_url>` with the image bytes as the body and the exact same `Content-Type` header used when the URL was signed. R2 signs the `Content-Type` into the URL, a mismatched header fails with `403 SignatureDoesNotMatch` (same source as above).
5. On a successful `PUT` (R2 returns `200` with an `ETag`, empty body, standard S3 behavior), frontend calls `PATCH /api/v1/employees/{id}` with `{photo_url: object_key}` to persist it.
6. Display reads the stored object back, either a public bucket URL if the bucket is configured public, or a short-lived presigned `GET` if it's kept private. R2 supports presigned `GET`, `HEAD`, `PUT` and `DELETE` (same source).

**Auth.** R2 API token (S3 access key and secret) lives server-side only, `S3_ACCESS_KEY` / `S3_SECRET_KEY` / `S3_ENDPOINT` / `S3_BUCKET` per `documents/TECHNICAL.md` §4. The browser only ever sees a presigned URL, never the credentials.

**Used in frontend.** The employee profile form's photo upload field (A8 forms).

### B2. Twilio Verify — OTP delivery

**What it does.** Sends and checks the one-time login code over SMS or WhatsApp, replacing SECURITY.md's simulated-code dev banner once real customers are live. Twilio is the pick here over an India-specific vendor like MSG91 or Gupshup because one Verify Service covers both SMS and WhatsApp under the same API shape, a smaller integration surface than wiring two vendors for two channels. Flag this for a cost check against India SMS/WhatsApp volume before committing, an India-first vendor may undercut Twilio at scale, revisit if so.

**Flow.**

1. Staff enters a phone number. Frontend calls our backend: `POST /api/v1/auth/otp/request` with `{phone}`.
2. Backend calls Twilio: `POST https://verify.twilio.com/v2/Services/{ServiceSid}/Verifications` with `To=<E.164 phone>` and `Channel=sms` or `Channel=whatsapp` depending on the company's configured channel (PRD's own open question on which channel staff actually read). Source: `twilio.com/docs/verify/api/verification`.
3. Twilio responds with `{sid, status: "pending", to, channel, send_code_attempts}`. Backend stores the `sid` against the login attempt. Twilio holds the code itself and its expiry, our `otp_codes` table in `documents/TECHNICAL.md` §3.5 becomes unnecessary once this is adopted and can be dropped, a schema simplification, not an addition.
4. Staff enters the 6-digit code (A8 OTP input). Frontend calls `POST /api/v1/auth/otp/verify` with `{phone, code}`.
5. Backend calls Twilio: `POST https://verify.twilio.com/v2/Services/{ServiceSid}/Verifications/{Sid}/VerificationCheck` with `Code=<entered code>`.
6. Twilio responds `{status: "approved" | "pending", valid: true | false}`. Backend issues our own JWT access and refresh pair only when `valid` is `true`, the rest of the login flow is unchanged from SECURITY.md §1.

**Auth.** HTTP Basic Auth with Account SID and Auth Token (or a scoped API Key/Secret pair). Env vars `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_VERIFY_SERVICE_SID`, server-side only.

**Used in frontend.** Phone login screen and the OTP input component (A8).

### B3. Resend — transactional email

**What it does.** Sends the Part 2 email notifications PRD lists as must-have, a target assigned or changed, an overdue progress update, admin signup verification.

**Flow.** A backend event (target assigned, signup submitted) triggers one call: `POST https://api.resend.com/emails` with `{from, to, subject, html}`. Source: `resend.com/docs/api-reference/emails/send-email`. Resend responds with `{id: "<uuid>"}`, which we log against the triggering event for support lookups. No webhook is consumed in v1, delivery and bounce tracking is a later nice-to-have, not built until a real bounce problem shows up.

**Auth.** `Authorization: Bearer <RESEND_API_KEY>`, server-side only.

**Used in frontend.** No direct browser call, this is backend-only. The frontend actions that cause an email (assign-target form, signup form) should show a confirmation toast ("Notified by email") once the backend call succeeds.

### B4. Razorpay Subscriptions — billing

**What it does.** Monthly billing for the SaaS layer, PRD Part 2 phase 3. Razorpay over Stripe because the customers are India-based SMBs paying in INR who expect UPI and netbanking, not just cards. Revisit with Stripe only if and when an international customer signs, the same "don't pay for flexibility before someone needs it" logic `documents/TECHNICAL.md` already applies to the AWS migration decision.

**Flow.**

1. One-time setup, done by us, not per signup: create each plan (Basic, Pro) via `POST /v1/plans`.
2. An owner picks a plan in the onboarding wizard. Frontend calls our backend: `POST /api/v1/billing/subscribe` with `{plan_id}`.
3. Backend calls Razorpay: `POST /v1/subscriptions` with `{plan_id, customer_notify: 1, total_count: <billing cycles>}`. Razorpay responds `{id, short_url, status: "created"}`. Source: `razorpay.com/docs/api/payments/subscriptions`.
4. Frontend sends the owner to Razorpay's own hosted checkout at `short_url`, or opens Razorpay's Checkout.js with the subscription id. Either way, card and bank details never touch our servers.
5. Razorpay posts webhooks back to `POST /api/v1/billing/webhook` on `subscription.activated` and `subscription.charged`. Each payload is `{entity: "event", event: "<name>", payload: {subscription: {entity: {...}}, payment: {entity: {...}}}}`, with the subscription entity carrying `id`, `plan_id`, `customer_id`, `status`, `current_start`, `current_end`, and the payment entity carrying `id`, `amount`, `currency`, `status`, `method`. Source: `razorpay.com/docs/webhooks/subscriptions`. Backend verifies the `X-Razorpay-Signature` header against the webhook secret before trusting any of it, then flips the company's plan/active fields.

**Auth.** HTTP Basic Auth with Key ID and Key Secret for outbound calls, a separate webhook signing secret for verifying inbound calls. Env vars `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`.

**Used in frontend.** The onboarding wizard's plan-selection step, and a billing settings page showing the current plan with a "Manage billing" link out to Razorpay's own hosted portal, not a custom billing UI we'd have to build and maintain ourselves.

### B5. Sentry — error monitoring

**What it does.** Captures unhandled exceptions from both `apps/web` and `apps/api`, named as the Part 2 pick in `documents/TECHNICAL.md` §1.

This one is SDK-based rather than hand-built REST calls. `@sentry/nextjs` wraps the frontend, `sentry-sdk[fastapi]` wraps the backend, each initialized once with a DSN. From then on, the SDK itself posts error events to Sentry's ingest endpoint automatically whenever something unhandled happens, our code never constructs that request directly. The only integration work on our side is initialization and two env vars, `SENTRY_DSN_WEB` and `SENTRY_DSN_API`.

**Used in frontend.** No visible UI. Listed here only so the inventory of outbound network calls is complete.

### B6. Google / Microsoft OAuth — SSO

Nice-to-have in PRD Part 2, not committed, so this stays brief rather than fully speculated. Standard OAuth2 authorization-code flow for both: Google via `accounts.google.com/o/oauth2/v2/auth` then a token exchange at `oauth2.googleapis.com/token`, Microsoft via the equivalent endpoints on `login.microsoftonline.com`. Full endpoint and payload spec is deferred until this is actually prioritized, specifying it in detail now would be building for a feature nobody has asked to build yet.

### B7. Not chosen

| Option | Why not |
| --- | --- |
| Stripe | Weaker India local payment method coverage than Razorpay for an India-first customer base. Revisit if international customers sign |
| MSG91 / Gupshup | Likely cheaper per-message in India, but splits SMS and WhatsApp OTP across two vendor APIs instead of Twilio's one Verify Service. Revisit if Twilio's pricing doesn't hold at volume |
| SendGrid / Postmark | Both are fine, Resend was picked for a simpler API and closer fit with the Vercel-hosted frontend, not because the others are worse |
| Auth0 / fastapi-users | Already ruled out in `documents/TECHNICAL.md` §1 for being more auth framework than four fixed roles and phone-OTP login need |
