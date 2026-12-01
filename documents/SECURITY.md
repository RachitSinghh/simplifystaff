# SimplyStaff — Security and Access Document

Nov 27, 2026 · Based on `documents/PRD.md` and `documents/TECHNICAL.md`

This document explains, in plain English, how SimplyStaff keeps data safe and who is allowed to see or change what. It covers the showcase build (Part 1 of the PRD) and flags where production (Part 2, multiple paying companies) needs more.

If a sentence in here ever disagrees with the code, the code is wrong, not this document. Update this file the day the disagreement is found.

---

## 1. How people log in

Everyone in the showcase logs in the same way: **phone number plus a one-time code**, not a password. This matches how the PRD describes the restaurant's staff: most of them do not have a work email, so a password-based login would lock them out on day one.

**How it works, step by step:**

1. The person enters their phone number.
2. The system generates a 6-digit code, stores a scrambled (hashed) version of it in the database, and sends it. In the showcase, "sending" means showing the code on screen in a dev banner, since there is no real SMS yet.
3. The person types the code back in.
4. The system checks the code matches, has not expired, and has not already been used once.
5. If it matches, the system hands back two digital passes: a short-lived one (expires in 30 minutes) used for every action in the app, and a longer-lived one (expires in 30 days) used only to quietly get a new short-lived pass without asking for the code again.

**Why this is safe:**

- The actual code is never stored anywhere in plain text, only a scrambled version. Even someone with direct database access cannot read out a working code.
- A code only works once. Using it a second time fails.
- A code expires. An old, unused code stops working after a short window.
- The short-lived pass limits damage if a device is lost or a pass is intercepted: it goes dead on its own within half an hour.
- The long-lived pass can be switched off by the system at any time (for example, the moment someone is marked as having left the company), which immediately logs that person out everywhere, even without them doing anything.

**What this does not cover yet (flagged for Part 2, not needed for the showcase):**

- Real SMS or WhatsApp delivery of the code.
- Email-and-password login for admins who do have a work email.
- Google or Microsoft sign-in.
- A second factor on top of the code (two-factor authentication).
- A recovery path for someone who loses or changes their phone number. Right now, if a staff member's number stops working, there is no self-serve way back in. Someone with admin access has to manually update the phone number on file.

---

## 2. Roles, and exactly what each one can and cannot do

Every person in the system has exactly one of four roles. A role is not a suggestion, it is checked by the server on every single action, not just used to hide a button on screen. Hiding a button is a convenience for honest users; it stops nobody who knows how to call the API directly. The real gate lives on the server.

### Owner

**Can do**
- See every branch the company has, not just one.
- See the full staff directory across all branches, including people who have left (marked inactive).
- Open any employee's profile.
- See the performance dashboard comparing branches against each other.
- Everything a Branch Manager can do, for every branch.

**Cannot do**
- See or touch another company's data. (Only one company exists in the showcase, but this rule is built in from day one so it is not a problem to retrofit later.)
- Permanently delete an employee record. Records are only ever marked inactive, never erased, so history is never lost.

### Branch Manager

**Can do**
- Build and edit the weekly shift plan for their own branch.
- Copy last week's shift plan forward.
- Assign a numeric performance target (a KPI) to any staff member in their branch.
- See attendance for their own branch, including who was on time, late, or absent.
- See their own branch's performance dashboard.

**Cannot do**
- See or edit another branch's shifts, staff, or dashboard.
- See the owner's cross-branch comparison view.
- Change the list of available KPIs (that list is fixed company-wide for the showcase).
- Clock someone else in or out. Clocking in is something each staff member does for themselves.

### Shift Supervisor

**Can do**
- See today's shift plan for their own branch.
- Mark or review attendance for today (on time, late, absent) for their own branch.

**Cannot do**
- Build or change the weekly shift plan (that is a manager action).
- Assign KPI targets.
- See the performance dashboard.
- See any branch other than their own.

### Staff member

**Can do**
- See their own profile.
- See their own upcoming shifts.
- Clock themselves in and out.
- See their own KPI targets and their progress against them.

**Cannot do**
- See anyone else's profile, shifts, attendance, or targets, including a coworker at the same branch.
- Edit their own role, branch, start date, or employee ID. Those fields are admin-controlled; a staff member can only edit a small set of contact-style fields (production, not showcase, will formally enumerate this list, but even in the showcase a staff member must never be able to grant themselves a different role).
- See any dashboard beyond their own numbers.
- Build or change shift plans.

### One rule that applies to all four roles

A role only ever sees data belonging to its own company. Today there is one company, so this rule is invisible. The moment a second company exists, this is the single rule standing between two customers' private staff data. It is treated as a release blocker, not a nice-to-have, for exactly that reason.

---

## 3. Row-level security: who can see which rows in the database

Think of the data as sitting in nested boxes. A role can only reach into its own box and the boxes inside it, never sideways or up past its own box.

**Box 1: the company.** Every single row in every table (every employee, every shift, every clock-in, every target) is stamped with a company ID. No query is allowed to run without that stamp being checked first. This check happens in one shared place in the code that every screen's data request has to pass through, specifically so that no one can forget to add the check on some new screen later. One shared gate is safer than fifty separate gates that all have to remember to lock themselves.

**Box 2: the branch.** Inside a company, a Branch Manager or Shift Supervisor is additionally boxed to their own branch. An Owner is not boxed this way, since an Owner's whole purpose is to see across branches.

**Box 3: the person.** A Staff member is boxed down to just their own employee row. They can read their own shifts, their own attendance, their own targets, and nothing belonging to any other employee, even one at the same branch.

**In table-by-table terms:**

| Data | Owner sees | Manager / Supervisor sees | Staff sees |
| --- | --- | --- | --- |
| Employee directory | All branches | Own branch only | Own record only |
| Shift plans | All branches | Own branch only | Own shifts only |
| Attendance records | All branches | Own branch only | Own record only |
| KPI targets and progress | All branches | Own branch only | Own targets only |
| One-time login codes, login sessions | None (these are never shown to any human role, including the owner) | None | None |

**An honest note on how this is actually enforced today:** The showcase enforces these boxes in the application code (one shared "which company, which branch, which person am I allowed to see" check that every data request runs through), not as native security rules written directly into the Postgres database. That is a reasonable and common choice for a 3-4 week build with one company. It has one real weakness: if a future developer writes a new database query that skips the shared check, the box can leak. Before onboarding a second paying company, add real Postgres row-level security policies as a second, independent lock on top of the application check. The application check and the database check should each be able to stop a leak on their own, so a bug in one does not mean a bug in both.

---

## 4. Error handling guide

This section lists the ways things can go wrong and what should happen at each point. "What the user sees" is written the way it should actually appear on screen: calm, plain, and useful. "What the system does" is the behind-the-scenes behavior that makes that calm message possible.

| Failure point | What the user sees | What the system does |
| --- | --- | --- |
| Wrong one-time code entered | "That code doesn't match. Check the code and try again." | Rejects the attempt, does not say whether the phone number itself was valid (prevents someone fishing for which phone numbers are registered), counts the attempt |
| Code has expired | "That code has expired. Request a new one." | Rejects, offers a clear "resend code" action instead of a dead end |
| Code already used once | Same as expired, no special message distinguishing "used" from "expired" | Rejects; never reveals which specific reason it failed for, to avoid leaking information about other people's accounts |
| Too many wrong codes in a row | "Too many attempts. Try again in a few minutes." | Temporarily blocks further attempts on that phone number (not yet built in the showcase, flagged below in edge cases) |
| Short-lived pass (access token) expires mid-use | No visible error at all; the app quietly uses the long-lived pass to get a new one and retries | Standard "refresh" flow, invisible to the user unless the long-lived pass has also expired |
| Long-lived pass (refresh token) expired or revoked | "Your session has ended. Log in again." | Sends the user back to the phone-number screen; does not say *why* it ended (expired vs. an admin deactivated them) since that distinction isn't the user's business |
| A deactivated employee tries to log in | "This account is no longer active. Contact your manager." | Login is blocked before a code is even sent, so a departed employee can never generate a valid code |
| Someone's role does not allow an action (e.g. a Staff member calls a manager-only action directly) | "You don't have access to do that." | Server rejects the request with a clear permission error, regardless of what the screen shows; this is the real gate described in Section 2 |
| Two staff signed up with the same phone number | "That phone number is already registered." | Blocked at creation time; phone numbers are required to be unique within a company |
| Clock-in attempted with no scheduled shift that day | Clock-in still succeeds, but is recorded as "unscheduled" rather than matched to a shift | `attendance_records.shift_id` is simply left empty; the system never blocks someone from clocking in just because nothing was scheduled |
| Phone loses signal mid clock-in | "Couldn't reach the server. Trying again…" with a retry, not a silent failure | The app should retry automatically for a short window before showing a hard failure, so a staff member isn't stuck re-tapping on a bad connection |
| Employee photo fails to upload | "Photo didn't upload. The rest of the profile was saved, you can add a photo later." | Photo upload is a separate step from saving the profile record, so a failed photo never blocks or corrupts the rest of the profile |
| Database or server is down | A plain "Something's wrong on our end, try again shortly" screen, never a raw error message or stack trace | Errors are caught and turned into a generic message before reaching the screen; the real error detail is logged server-side for whoever is on support, not shown to the user |
| Manager tries to assign a target using a KPI that's been retired | "That KPI is no longer available." | Blocked using the `kpis.is_active` flag; retired KPIs are never deleted, only turned off, so old history stays intact |

A pattern worth keeping across all of the above: **the user is told enough to know what to do next, never enough to learn something about someone else's account or about the system's internals.**

---

## 5. Edge cases to handle before launch

Split by urgency, capped at five per group so nothing gets buried.

**Must handle before the restaurant demo**

1. Two employees sharing one phone (a family phone, common for hourly restaurant staff): a code sent to that number could let the wrong person log in as someone else. The demo should assume one phone per person and flag this as a real production risk, since the PRD itself lists "hourly staff share phones" as an open risk.
2. A manager double-books a staff member (same person on two overlapping shifts). The grid should warn, not silently allow it.
3. A staff member clocks in right at the edge of the grace period (the exact minute attendance tips from "on time" to "late"). The rule for which side of the line wins needs to be explicit and tested, not left to float.
4. A staff member clocks in but never clocks out (forgets, or the app crashes). There needs to be a defined end-of-day behavior rather than an attendance record stuck open forever.
5. An owner or manager views the dashboard before any KPI targets exist yet. The screen should say "no targets set yet," not show a blank or broken chart.

**Can wait until a company is paying, but must be solved before then**

1. Rate-limiting the one-time code so nobody can run up SMS costs or brute-force codes by spamming requests.
2. A real recovery path for a staff member who loses or changes their phone number, since that is their only way to log in.
3. Two managers editing the same week's shift grid at the same time, each overwriting the other's changes.
4. An employee transferring branches partway through a KPI review period: does the in-progress target follow them, reset, or split? The PRD lists this exact question as unresolved.
5. True database-level row-level security as a second, independent lock behind the application-level company/branch checks described in Section 3, before a second paying company's data sits in the same tables as the first.

---

**One sentence to remember this whole document by:** nothing is deleted, nothing is shown to a role it doesn't belong to, and nothing fails silently.
