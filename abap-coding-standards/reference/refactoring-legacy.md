# Refactoring legacy

> Touching legacy methods: keep changes small, follow a named style reference, apply the behavior-preserving refactoring triggers.
> Related topic files: `itab-operations.md`, `structures.md`, `expressions.md`, `style.md`, `data.md`, `signatures.md`.

- **[behavior]** Leave touched code cleaner with small changes, not a broad migration. New code follows this skill; untouched legacy keeps its style. Agree with the team before refactoring shared code. <!-- rule: legacy-leave-cleaner -->
- **[behavior]** If the user names an existing object as a style reference, inspect it and follow its mechanical conventions (call layout, parameter naming, alignment, wrapping and indentation) for the requested code. This local reference overrides generic style preferences; do not copy unrelated legacy constructs or weaken behavior/API rules. <!-- rule: legacy-style-reference -->
- **[behavior]** Refactoring triggers — run this pass on every method you touch. Each item is behavior-preserving only while its precondition holds: rewrite when it does, otherwise keep the statement and name the reason in one line of the report. Rewrite only the method in scope, not the whole legacy object (no mixing of styles in one object, Clean ABAP); any behavior difference — initial values, `sy-subrc`/`sy-tabix`, exception flow, key semantics — means keep the original. <!-- rule: legacy-refactoring-triggers -->
  - a loop that only folds rows into one result (sum, count, min/max, flag, summary structure) — `REDUCE` (`rule:itabop-12`);
  - `LOOP` + `APPEND`/`INSERT` whose body only builds, filters or maps rows — `VALUE type( FOR row IN source [WHERE ( ... )] ( ... ) )` (`rule:itabop-13`);
  - single-row read via `READ TABLE` + `IF sy-subrc` or `LOOP ... EXIT` — table expression, `VALUE #( itab[ ... ] OPTIONAL/DEFAULT )`, `line_exists( )`, `line_index( )` (`rule:itabop-06`, `rule:itabop-07`, `rule:itab-01`, `rule:itabop-09`);
  - `IF`/`CASE` that only assigns a value — `COND`/`SWITCH` (`rule:struct-04`); `MOVE-CORRESPONDING` — `CORRESPONDING #( )`, with `BASE` when untouched fields must survive (`rule:struct-01`);
  - `CONCATENATE`/`TRANSLATE`/`CONDENSE`/`DESCRIBE TABLE ... LINES` — string template, `to_upper`/`to_lower`, `condense( )`, `lines( )` (`rule:style-06`, `rule:itabop-09`);
  - `#` where the context supplies the type, inline `DATA(x) = expr` where the type is complete, `FOR GROUPS` for grouping-only aggregation (`rule:struct-02`, `rule:data-11`, `rule:itabop-11`).
