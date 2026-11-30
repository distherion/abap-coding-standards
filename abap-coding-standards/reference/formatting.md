# Formatting

> Layout of statements and calls — line length, wrapping, parameter alignment, case and indentation.
> Related: `style.md` (language rules, screens and the release index), `signatures.md` (definition/call order and parameter semantics), `itab.md` (table statements), `open-sql.md` (the `SELECT` statement itself).

- **[P3]** **Line length** — target fewer than 120 characters and wrap genuinely long expressions. Treat 120 as a soft limit: a slight overrun is acceptable when wrapping would materially harm alignment or readability (especially in parameter/component lists). Wrap when the overrun is substantial or the wrap improves scanning; do not sacrifice alignment just to meet the exact count.
- **[P1]** No chained operational statements (`CATCH:`, `WHEN:`, `SELECT`/`UPDATE` chains): each chain element is a separate statement — `CATCH: cx_a, cx_b, cx_c.` is `CATCH cx_a. CATCH cx_b. CATCH cx_c.` and only the last block gets the handler code (the first two catch nothing); `UPDATE scustom SET: f1 = ..., f2 = ... WHERE id = ...` is two `UPDATE`s — the first without a `WHERE` changes all rows. Write one statement per line; exceptions into one block — `CATCH cx_a cx_b cx_c.` (ABAPDocu "Chained Statements"). <!-- rule: no-chained-statements -->
- **[P3]** No chains in up-front declarations (`DATA:`/`TYPES:`/`CONSTANTS:`/`FIELD-SYMBOLS:`): one declaration per statement; a chain is allowed only for deliberately related declarations and for `TYPES: BEGIN OF … END OF` (Clean ABAP: "Do not chain up-front declarations").
- **[P2]** No chained assignments `a = b = c` — in ABAP this is a **multiple assignment** (the value of `c` is assigned to both `b` and `a`), not a comparison and not an associative chain in the C sense; an inline declaration `DATA(...)` cannot be the destination of a chain. Write separate statements — a chain hides the data flow.
- **[P3]** One blank line to separate logical blocks **inside a method**. Between top-level elements of a class the formatter puts 2–3 blank lines (`ENDMETHOD` → `METHOD`, end of `DEFINITION` → `IMPLEMENTATION`) — that is normal, do not compress to one.
- **[P3]** Close brackets at the end of the line.
- **[P3]** **Parameter and component-list layout**: use one argument/component per line and align names and `=` signs (values then start in the same column). For a parenthesized method call, keep the first actual on the opening line when it fits within the 120-character target; if it would exceed the target only slightly and wrapping would harm alignment/readability, keep it on that line. Otherwise, put `(` at the end of the call line and start the aligned list below it. Exception: when a call has multiple explicit parameter sections or classic `EXCEPTIONS`, put `(` at the end and each section keyword on its own line in one aligned column; for `EXCEPTIONS`, place the first mapping on that same line and align further mappings beneath it (see `signatures.md`). For `VALUE`/`NEW`/`CORRESPONDING`, keep the first component beside `(` under the same soft-limit rule; otherwise start the aligned component block below. Each nested call/constructor owns its own alignment block; do not shift an outer list to align to nested values. Short single-argument calls and empty constructors stay on one line. This is the default ABAP style; when the user names a project reference, follow its mechanical layout as stated in `SKILL.md`.
- **[P3]** **`LOOP AT` header layout**: keep `LOOP AT <source>` and its row target clause (`INTO`, `ASSIGNING`, or `REFERENCE INTO`) on the same line whenever that prefix fits the 120-character target; never move the target clause to a new line just for alignment. Keep a short, single `WHERE` predicate on that line too when the complete header fits. When the header exceeds the target, wrap after the target clause and keep each predicate clear; for multiple predicates, continuation lines may break at `AND`/`OR` for readability. Do not wrap a short header merely because a multiline style is used elsewhere in the object.
- **[P3]** **Operator and clause layout**: keep a simple ABAP statement on one line when the complete statement fits the 120-character target. Do not move a short continuation clause to its own line for alignment — keep compound additions together (`INTO TABLE`, `WITH TABLE KEY`, `TRANSPORTING NO FIELDS`, `ASSIGN ... TO`) and keep `READ TABLE <source>` with its result clause (`INTO`, `ASSIGNING`, `REFERENCE INTO`). If the statement exceeds the target, wrap at clause boundaries after a complete operator/target clause; preserve multiline constructor component lists and long key/predicate lists when they improve scanning. Do not flatten such lists solely to force a one-line statement.
- **[P3]** **`VALUE` table-expression reads**: keep a simple lookup such as `VALUE #( itab[ key = value ] OPTIONAL )` (or `DEFAULT ...`) on one line when it fits the 120-character target, including its inline assignment when possible. Do not split between `VALUE #(` and the table expression, or between the closing `]` and `OPTIONAL`/`DEFAULT`. For a longer multi-component key, keep the table expression attached to `VALUE #(` and wrap only the key components; preserve multiline component lists of an outer structure constructor.
- **[P3] Method declaration layout**: in `METHODS`/`CLASS-METHODS`, put the first formal parameter on the same line as `IMPORTING`, `EXPORTING`, or `RETURNING`, and the first exception class on the same line as `RAISING` (`IMPORTING iv_value TYPE ...`; `EXPORTING ev_value TYPE ...`; `RETURNING VALUE(rv_result) TYPE ...`; `RAISING cx_error`). Align continuation parameters/exception classes beneath the first name. Keep the method name and other parameter sections on their existing lines.
  ```abap
  lo_service->read( iv_pernr = lv_pernr
                    iv_infty = lv_infty
                    iv_begda = lv_begda
                    iv_endda = lv_endda ).

  lo_worksheet->bind_table( ip_table          = mt_data
                            it_field_catalog  = lt_fieldcatalog
                            is_table_settings = VALUE #( nofilters = abap_true ) ).

  mt_data = VALUE #( BASE mt_data
    ( personid = lv_personid
      pernr    = lv_pernr
      begda    = lv_begda ) ).
  ```
- **[P3]** **`CALL FUNCTION` parameter layout**: keep each section keyword (`EXPORTING`/`IMPORTING`/`CHANGING`/`TABLES`/`EXCEPTIONS`) on its own line in one aligned column; put each parameter on its own following line and align the `=` signs into one column across the call. For `EXCEPTIONS`, put the first mapping on the same line as the keyword and align further mappings beneath it. Do not apply the parenthesized method-call opening-line rule to `CALL FUNCTION`.
- **[P3]** **Wrap a call chain (`->`) by `)->`**: the closing bracket of the current call and the arrow of the next — together, do not leave `)` at the end of a line separate from `->`.
- **[P3]** **Case**: keywords — UPPER, everything else (identifiers, type/method/parameter names, fields, built-in functions `lines`/`to_upper`/`xsdbool`) — LOWER. The pretty-printer **can** change the case of identifiers (depends on its setup) — write lower immediately; legacy-upper (`CLASS ZCL_X IMPLEMENTATION.`) — do not flag.
- **[P3]** **Punctuation**: no space before a comma and period (`TYPE datum.`, not `TYPE datum .`).
- **[P3]** **Indentation**: spaces, +2/level; `METHOD`/`ENDMETHOD` — column 0, no leading spaces; no tabs. Write by convention immediately — the diff to abapGit code is clean, do not fight the formatter.
- **[P3]** **Team formatter settings**: use the team's pretty-printer settings, do not bring your own; do not mass-reformat other people's code — a reformatting diff hides the actual change and blocks the review.
- **[info]** The `!`-escape before a parameter name in `METHODS`/`INTERFACES` — placed by the ABAP pretty printer (case protection); do not add by hand, it is normal in exports.
- **[P3]** **SELECT formatting**: fields from `SELECT`/`WHERE`/`JOIN` — each on its own line, field names one under another (aligned into a column). `ON` — on its own line at the level of `AND`, condition fields in the column:
  ```abap
  SELECT
    a~pernr,
    b~endda
    FROM pa0001 AS a
    INNER JOIN pa0007 AS b
      ON  b~pernr = a~pernr
      AND b~begda <= @lv_date AND b~endda >= @lv_date
    WHERE a~pernr = @lv_pernr
    INTO @DATA(ls_wa).
  ENDSELECT.
  ```
