---
name: abap-coding-standards
description: Rules for writing and reviewing ABAP 7.50 (SAP) code — coding standards, Clean ABAP, error handling, LUW/COMMIT, AUTHORITY-CHECK, DDIC, internal tables, Open SQL, CDS/AMDP, HR infotypes (PA/OM/PD), BAPI/RFC. Apply when editing .abap files or abapGit exports; when reviewing, auditing or refactoring a diff, class, method, function module, report, BAdI or enhancement; when fixing a short dump (ST22) or an ATC/abaplint finding; and when the user mentions ABAP, SAP, SE80/ADT, abapGit, or asks in Russian — "отревью", "правь метод", "отчёт ABAP", "инфотип". Targets NetWeaver 7.50 — no post-7.50 statements or types. Not for the SAP frontend (Fiori/SAPUI5, Web Dynpro), output forms (Smart Forms/Adobe), IDoc/ALE, BW/analytics, or ABAP Cloud.
compatibility: Target SAP NetWeaver 7.50 (ABAP). No runtime dependencies, no network access needed.
metadata:
  lang: en
  id: skill:abap-coding-standards
  kind: skill
  author: e.filippovskih@vk.team
  tags:
  - abap
  - clean-abap
  - sap
  - review
  scope: personal
  team: ""
  project: ""
  targets:
  - personal
---

# ABAP — rules and constraints

> Skill `abap-coding-standards` (ABAP 7.50), extended with Clean ABAP rules (SAP styleguides).
> Later-release syntax is marked `(7.5x+)`; the version index is in `reference/style.md`.
> Rules are split by topic into `reference/*.md` — open only the file for the current topic (see "Reference map").

## Review vs own code
- **Own code** = code you write/edit yourself (new diff, new methods) — follow all rules strictly.
- **Others' code** = existing legacy / review without edits — a factual error or a wrong result is a finding at its **usual severity**; only purely stylistic rules (`SELECT *`, `WITH DEFAULT KEY`, case/formatting/pretty-printer) fall to P3.
- Unclear — ask.
- **[behavior]** Project rules and conventions win over this skill. Name each departure; a convention never excuses a wrong result, lost write or authorization bypass.

## Priorities — severity levels on review

- **P0 — Blocker**: a dump on a supported, expected execution path; data corruption; injection / authorization bypass — do not merge until fixed.
- **P1 — Critical**: wrong result (races, lost/corrupted money, wrong write, unhandled error) — must fix. A dump caused only by invalid input or an out-of-contract API call is normally P1; state the concrete invalid state and where it must be rejected.
- **P2 — Substantial**: slow (`SELECT` in loop, O(n²)), fragile, hard to test — worth fixing, a separate task is fine.
- **P3 — Minor**: style (naming, case, formatting); others' code — per "Review vs own code". In passing or skip. **Exception:** a refactoring trigger missed on a line the change itself writes or rewrites (`reference/refactoring-legacy.md`) is a P3 finding and is reported; untouched legacy is still skipped.
- **Downgraded (P2 → P3, in passing; never below P2 without explicit context):** two cases only, both `errors.md` (`[P2]` — "Write under a lock", "COMMIT in chunks"): a write without `ENQUEUE/DEQUEUE` where concurrency is provably impossible (single-user dialog/report — an unobserved race is not proof); `COMMIT` in chunks in mass loading where every chunk is self-consistent.
- **Exception to that downgrade — broken LUW (P1):** one money/data operation split into independent `COMMIT`s: an interruption leaves a half-saved state — a payment without its items, a header without its rows, an error swallowed while `COMMIT` still runs. A defect, not "COMMIT in a loop".

**Markers:** `[P#]` denotes finding severity; `[info]` is verified context, not a finding; `[behavior]` guides the agent, not code review. `**does not exist:**` marks a verifiable negative API claim.

**Citing rules:** cite the trailing `rule:` slug (`rule:<slug>`); every rule has one. Line numbers are display only. Cite code evidence by object, never source line. A defect that no rule owns (found via "Logic above rules") is cited as `(logic)` with its code evidence — never invent a `rule:` slug for it.

## Review flow
1. Verify references and logic ("Context — don't invent", "Logic above rules").
2. Run the checklist by topic (open the relevant `reference/*.md`) and assign each finding a level.
3. Report in order P0 → P3.

## Review report
The report: findings in severity order, then what was covered and not.

- **[behavior]** One finding per line: **`<severity> <object> (<rule:slug>) — breakage (P0/P1: scenario) — fix`**; for a rule-less defect use `<severity> <object> (logic) — breakage (P0/P1: scenario) — fix`, anchored in code (and a verified SAP/local source if it relies on standard semantics). Quote decisive code, not rules. No concrete fix means a question, not a finding.
- **[behavior]** End with `Checked: ...` and `Not checked: ...`; mention the unavailable local syntax check (activation happens in SAP). State explicitly when there are no findings.

## Logic above rules
Look beyond the checklist for races, wrong call order/results, lost states, edge cases, silent failures, extra side effects and unset status. Assign each finding P0–P3 and give a concrete fix.
- **[behavior]** Run the minimum logic pass in `reference/logic-review.md`; a defect no rule owns is cited as `(logic)` with code evidence (plus a local/SAP source for standard behaviour), never a fabricated `rule:` slug; name verified areas under `Checked:` and gaps under `Not checked:`.

## Finding sources
- **[behavior]** In doubt about an API, standard SAP behavior, the semantics of an FM/class/infotype, syntax or ABAP limits — check the documentation before answering. Order of sources: first what is **available locally** (the target system's own texts — SE11/SE37/SE80, ABAPDocu or a documentation copy on disk, the repository's docs and exported sources); if the answer is not there and the network is reachable — the internet (SAP Help Portal / ABAPDocu / SAP Notes, then Stack Overflow / SAP Community). Do not invent.
- **[behavior]** When neither a local source nor the network is available, do not guess: say which claim is unverified, what would confirm it, and ask — a rule stated from memory is worse than a stated gap.

## Context — don't invent
- **[behavior]** Do not invent DDIC structures/tables/interfaces/classes/FMs, fields and signatures. No definition or not enough context (inheritance hierarchy, BAdI points) — **ask a clarifying question** before writing code.
- **[behavior]** Verify actual method/component names against the code, not by assumption.
- **[behavior]** **On review, verify every reference against its definition in the repo, do not trust what is written**: `MESSAGE eNNN(class)` ↔ `.msag.xml` (number exists, `&1..&4` matches `WITH`; a stale number is P2, `rule:message-reference-resolves`); class/interface/FM/method names ↔ the declaration (`.clas.abap`/`.intf.abap`/`.fugr.*`/`.prog.*`); fields/components ↔ `TYPES`/`.tabl.xml`; call signature ↔ method declaration. A mismatch is P0–P2; no definition — "context missing, verify", do not assume.

## Automated checks
- **[behavior]** Run available analyzers (ATC in SAP; abaplint/code pal/abapOpenChecks/Sonar on exports), then manually review logic, races and LUW.
- **[behavior]** A green abaplint run is not activation: it cannot replace target-release syntax checks or the FM type check (`signatures.md`, `formal-param-type-exact`). Say so at handoff.
- **[behavior]** Outside SAP, abaplint resolves external names only from configured dependencies. Verify unresolved names against definitions; unknown-name counts without dependencies are sandbox limitations, not code findings.

## Reference map
Open only the file for the topic at hand:

| When the task touches… | Open |
|------------------------|------|
| Local editing of `.abap` files (encoding, generated artifacts, block balance, extraction) | `local-editing.md` |
| Touching legacy methods (refactoring scope, style reference, behavior-preserving triggers) | `refactoring-legacy.md` |
| Logic defects not owned by a rule (state, order, boundaries, failures) | `logic-review.md` |
| Errors, exceptions, LUW/COMMIT, locks, update task, logging | `errors.md`, `errors-handling.md`, `luw.md`, `logging.md` |
| Assignments and type conversions, `CONV`/`EXACT` | `conversions.md` |
| Money and counters, dates and times, strings and texts | `numbers.md`, `datetime.md`, `strings.md` |
| Types, variables, references, structures | `data.md`, `references.md`, `structures.md`, `expressions.md` |
| Tables, database access, table keys | `itab.md`, `itab-operations.md`, `open-sql.md`, `ldb.md`, `ddic.md` |
| HR: PA master data, PD/OM, payroll | `hr-pa.md`, `hr-pa-write.md`, `hr-pa-write-dispatch.md`, `hr-pd.md`, `hr-pd-msg-buffer.md`, `hr-pd-write.md`, `hr-payroll.md` |
| Classes, signatures, method design, tests | `classes.md`, `class-pool.md`, `signatures.md`, `signatures-calls.md`, `testing.md` |
| Language, names, conditions | `style.md`, `naming.md`, `booleans.md` |
| Statement layout, wrapping, parameter alignment, case | `formatting.md`, `formatting-details.md` |
| Security and authorization | `security.md` |
| Output: ALV, classic screens | `alv.md`, `dynpro.md`, `report-events.md` |
| Files, integration, parallel, dynamic code, CDS/OData | `files-io.md`, `integration.md`, `enhancements.md`, `parallel.md`, `dynamic-rtti.md`, `cds-amdp.md`, `odata.md`, `odata-v4.md` |

Большие и многосоставные reference-файлы читай по разделам: оглавление — `reference/_sections.md`, нужный заголовок ищи через `grep -n '^#' reference/<file>`.

## Out of scope
No rule covers these topics — do not improvise: say what is missing and verify against SAP documentation ("Finding sources"): output forms (Smart Forms, SAPscript, Adobe Forms), IDoc/ALE (partner profiles, `IDOC_INBOUND_*`, HRMD_A), classic user exits (CMOD/SMOD — a BAdI **is** covered in `integration.md`, source/function/class enhancements — in `enhancements.md`), Web Dynpro, Fiori/SAPUI5, BW/analytics.
