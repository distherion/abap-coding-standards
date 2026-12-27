# abap-coding-standards

**ABAP 7.50 coding standards — a skill for writing and reviewing classic ABAP code with AI agents.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub release](https://img.shields.io/badge/release-v1.8.0-blue)](https://github.com/distherion/abap-coding-standards/releases/tag/v1.8.0)

[Русский](README.ru.md) | [English](README.md)

A checklist for writing and reviewing
**classic ABAP 7.50 (NetWeaver)** code with AI agents: coding standards, Open SQL,
LUW/transactions, error handling, security, data types, classes, testing,
parallelism, CDS/AMDP, OData, file I/O and integration.

> **Target:** classic ABAP 7.50 (NetWeaver). **Not** ABAP Cloud / S/4HANA RAP.

## Why this skill

- **Clean ABAP + practical experience.** Rules from the SAP styleguides and verified
  SAP documentation, with real-world pitfalls and non-obvious API details.
- **Severity-aware reviews.** Every rule is tagged `[P0]`–`[P3]` so the agent reports
  findings in order of importance (blockers first, minor style notes last).
- **Load on demand.** Rules are split into 49 topic files in `reference/*.md`;
  the agent opens only the file relevant to the current task instead of the whole
  checklist. `reference/_sections.md` indexes the sections of large files so they
  can be read by range rather than in full.
- **Stable rule citations.** Every rule has a unique `rule:<slug>` identifier, so
  review findings and cross-file pointers stay valid when files are reorganized.
  Defects not owned by any rule are cited as `(logic)` with concrete code evidence.
- **Tool-independent.** Pure Markdown — works in Claude Code, OpenCode, Codex, Cursor,
  and any LLM via a system prompt.

## How it works

Rules use explicit markers:

| Marker       | Meaning |
|--------------|---------|
| `[P0]`–`[P3]` | Severity of a review finding (P0 = blocker … P3 = minor style) |
| `[info]`      | A fact/reference (syntax, platform, name limits); not a finding |
| `[behavior]`  | An instruction to the agent (how to search, when to ask); not a finding |
| `<!-- rule: <slug> -->` | Stable unique identifier of a rule line; cite it as `rule:<slug>` |

Review findings are reported in order P0 → P3:

- **P0 — Blocker:** dump, data corruption, injection / authorization bypass. Do not merge.
- **P1 — Critical:** wrong result (races, lost/corrupted money, wrong write, unhandled error).
- **P2 — Substantial:** slow (`SELECT` in loop, O(n²)), fragile, hard to test.
- **P3 — Minor:** style (naming, case, formatting, readability).

## Install

The skill is plain Markdown (`SKILL.md` + `reference/`) — the common agent-skill layout.
Copy the `abap-coding-standards/` folder into your tool's skills directory, or install it per tool:

### Claude Code

```bash
cp -r abap-coding-standards ~/.claude/skills/     # global
cp -r abap-coding-standards .claude/skills/      # project-level
```

### OpenCode

```bash
cp -r abap-coding-standards ~/.config/opencode/skills/     # global
cp -r abap-coding-standards .opencode/skills/              # project-level
```

Or reference the folder without copying, in `opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "skills": { "paths": ["path/to/abap-coding-standards/abap-coding-standards"] }
}
```

### Codex

Newer Codex versions load skills from `.codex/skills/` (or via `AGENTS.md`); if yours has no skill loader — paste the rules into `AGENTS.md` or a custom prompt/agent.

### Cursor

Drop the rules into project or global `.cursor/rules/*.mdc`.

### Any LLM

Paste the relevant `reference/*.md` into the system prompt.

> Keep `abap-coding-standards/SKILL.md` and `abap-coding-standards/reference/` together.

## Repository layout

```
abap-coding-standards/
├── README.md             # documentation (English)
├── README.ru.md          # documentation (Russian)
├── CONTRIBUTING.md       # how to report issues and submit PRs
├── LICENSE               # MIT
└── abap-coding-standards/             # the skill, in English
    ├── SKILL.md          # entry point, review workflow, reference map
    ├── MAINTENANCE.md    # how the skill is maintained (invariants, runtimes)
    └── reference/        # 49 topic files + section index, loaded on demand
        ├── _sections.md            # section index for long reference files
        ├── alv.md                  # output with ALV (SAP List Viewer), classic lists
        ├── booleans.md             # booleans, conditions, built-in functions
        ├── cds-amdp.md             # CDS Views, AMDP (SQLScript)
        ├── class-pool.md           # class pools, local/global classes, CCDEF/CCIMP, constructors
        ├── classes.md              # classes, method design, DI
        ├── conversions.md          # assignments and conversions, CONV/EXACT, rendering values
        ├── data.md                 # types, variables, references, structures
        ├── datetime.md             # dates, times, time stamps, time zones
        ├── ddic.md                 # ABAP Dictionary: table keys, buffering, append structures, domains/DE
        ├── dynamic-rtti.md         # dynamic programming, RTTI/RTTS
        ├── dynpro.md               # classic Dynpro screens: PBO/PAI, CHAIN/FIELD, LOOP AT SCREEN
        ├── enhancements.md         # enhancement points/sections, implicit options, switches
        ├── errors-handling.md      # error checks, catches, resumable exceptions
        ├── errors.md               # error handling, exceptions, LUW/ENQUEUE/COMMIT
        ├── expressions.md          # traps of expression-oriented ABAP (COND/SWITCH/REDUCE/VALUE)
        ├── files-io.md             # file I/O (DATASET, gui_upload/download, sXML, email, Excel)
        ├── formatting.md           # formatting: line length, wrapping, call/parameter layout
        ├── formatting-details.md   # formatting details: chains, case, punctuation, SELECT layout
        ├── hr-pa.md                # HR PA master data: framework, read path, containers
        ├── hr-pa-write.md          # HR PA write path: trial/flush, locks, messages
        ├── hr-pa-write-dispatch.md # HR PA write: NITF vs OITF dispatch, LUW per call
        ├── hr-payroll.md           # HR payroll results, RGDIR, cluster reads
        ├── hr-pd.md                # HR PD/OM object layer: reads, instances, relations
        ├── hr-pd-msg-buffer.md     # HR PD/OM messages, buffer/memento, authorization
        ├── hr-pd-write.md          # HR PD/OM write path: object layer, dispatch BL
        ├── integration.md          # batch input (BDC), memory, BAdI, RFC/HTTP
        ├── itab.md                 # internal tables: declarations and statements
        ├── itab-operations.md      # internal tables: operations, loops, access
        ├── ldb.md                  # logical databases (LDB-PNP/PNPCE/PCH), HR/OM infotype reads
        ├── local-editing.md        # local editing of .abap files: encoding, artifacts, extraction
        ├── logging.md              # logging (cl_reca_message_list, Application Log)
        ├── logic-review.md         # logic defects beyond the checklist (state, order, boundaries)
        ├── luw.md                  # LUW: update task, V1/V2, SET UPDATE TASK LOCAL
        ├── naming.md               # names and identifiers
        ├── numbers.md              # money, arithmetic, rounding, overflow
        ├── odata.md                # OData (SEGW / Gateway)
        ├── odata-v4.md             # OData v4 (SEGW V4) specifics
        ├── open-sql.md             # Open SQL, performance, buffer, client, JOIN
        ├── parallel.md             # parallelism, bgRFC/aRFC, background jobs
        ├── refactoring-legacy.md   # refactoring scope for touched legacy methods, triggers
        ├── references.md           # reference variables, IS BOUND, casts, lifetime
        ├── report-events.md        # reports and event blocks, selection screen, SUBMIT
        ├── security.md             # security, dynamic SQL, authorization, HR infotypes
        ├── signatures.md           # method/FM signatures, parameter passing
        ├── signatures-calls.md     # method calls, generic table access, IS SUPPLIED
        ├── strings.md              # strings, text, slices, patterns
        ├── structures.md           # structures, CORRESPONDING, constructor expressions
        ├── style.md                # language and style, "Version" (what is NOT in 7.50)
        └── testing.md              # ABAP Unit: principles, test classes, doubles, assertions
```

## Sources

The rules are distilled from the sources below. Individual rules may link an authoritative source inline (SAP Help / ABAPDocu, specifications); this section is the general source catalog (see `CONTRIBUTING.md`).

**SAP official**

- [Clean ABAP — SAP styleguides](https://github.com/SAP/styleguides/blob/main/clean-abap/CleanABAP.md) · [ABAP Code Reviews — SAP styleguides](https://github.com/SAP/styleguides/blob/main/abap-code-review/ABAPCodeReview.md)
- [SAP Help Portal](https://help.sap.com) · [ABAP Keyword Documentation 7.50 (ABAPDocu)](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/index.htm) · [SAP Support Notes / Knowledge base](https://support.sap.com/en/my-support/knowledge-base.html)

**Specifications**

- [OData CSDL XML 4.01 (OASIS)](https://docs.oasis-open.org/odata/odata-csdl-xml/v4.01/os/odata-csdl-xml-v4.01-os.html) — entity-set vs navigation-property name scopes (`odata-v4.md`)

**Static analysis & tooling**

- [SAP/code-pal-for-abap](https://github.com/SAP/code-pal-for-abap) — Clean ABAP checks in SCI/ATC
- [SAP/abap-cleaner](https://github.com/SAP/abap-cleaner) — ADT cleanup rules (100+ checks); source of the chaining, obsolete-statement and formatting rules in `style.md`/`data.md`/`classes.md`
- [larshp/abapOpenChecks](https://github.com/larshp/abapOpenChecks) — open SCI/ATC checks (7.40 SP02+)
- [abaplint/abaplint](https://github.com/abaplint/abaplint) · [rules.abaplint.org](https://rules.abaplint.org) — linter for abapGit repos
- [abapGit/abapGit](https://github.com/abapGit/abapGit) — Git client for ABAP; basis of the "Local editing" rules (`reference/local-editing.md`) and of the abapGit serialization that abaplint/SonarQube read in CI

**Learning material**

- [SAP-samples/abap-oo-basics](https://github.com/SAP-samples/abap-oo-basics) — OO basics
- [SAP-samples/abap-cheat-sheets](https://github.com/SAP-samples/abap-cheat-sheets) — ABAP syntax in a nutshell with executable demo examples
- [SchwarzIT/abap_oo_patterns](https://github.com/SchwarzIT/abap_oo_patterns) — OO design patterns
- [ilyakaznacheev/abap-best-practice](https://github.com/ilyakaznacheev/abap-best-practice) — a list of common principles of clean ABAP development
- [dotabap.org](https://dotabap.org) — ABAP open-source catalog

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for how to report
issues and submit pull requests.

## License

[MIT](LICENSE)