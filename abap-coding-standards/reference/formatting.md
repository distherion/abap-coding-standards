# Formatting

> Layout of statements and calls — line length, wrapping, parameter alignment, case and indentation.
> Related: `style.md` (language rules, screens and the release index), `signatures.md` (definition/call order and parameter semantics), `itab.md` (table statements), `open-sql.md` (the `SELECT` statement itself).

- **[P3]** **Line length** — target fewer than 120 characters and wrap genuinely long expressions. Treat 120 as a soft limit: a slight overrun is acceptable when wrapping would materially harm alignment or readability (especially in parameter/component lists). Wrap when the overrun is substantial or the wrap improves scanning; do not sacrifice alignment just to meet the exact count. <!-- rule: fmt-01 -->
- **[P1]** No chained operational statements (`CATCH:`, `WHEN:`, `SELECT`/`UPDATE` chains): each chain element is a separate statement — `CATCH: cx_a, cx_b, cx_c.` is `CATCH cx_a. CATCH cx_b. CATCH cx_c.` and only the last block gets the handler code (the first two catch nothing); `UPDATE scustom SET: f1 = ..., f2 = ... WHERE id = ...` is two `UPDATE`s — the first without a `WHERE` changes all rows. Write one statement per line; exceptions into one block — `CATCH cx_a cx_b cx_c.` (ABAPDocu "Chained Statements"). <!-- rule: no-chained-statements -->
- **[P3]** No chains in up-front declarations (`DATA:`/`TYPES:`/`CONSTANTS:`/`FIELD-SYMBOLS:`): one declaration per statement; a chain is allowed only for deliberately related declarations and for `TYPES: BEGIN OF … END OF` (Clean ABAP: "Do not chain up-front declarations"). Keep each `FIELD-SYMBOLS <fs> TYPE <type>.` on one line with single spaces — do not column-align declarations or wrap `TYPE`/`LIKE` to the next line; this intentionally differs from SAP pretty-printer output in legacy exports. <!-- rule: fmt-02 -->
- **[P3]** **Structure declaration layout**: write `TYPES:`/`CONSTANTS:` with `BEGIN OF` in the abapGit-compatible layout — the chain keyword on its own line, `BEGIN OF <name>,` on the next line indented one level, the first component on the very next line (no blank line), one component per line with component names and `TYPE` columns aligned, and `END OF <name>.` (or `,` for the next chained type) aligned with `BEGIN OF`. Do not put `TYPES: BEGIN OF` on one line and do not align components under the structure name as bare SAP pretty-printer output does. Example: <!-- rule: fmt-03 -->
  ```abap
  TYPES:
    BEGIN OF ty_item,
      key   TYPE i,
      value TYPE string,
    END OF ty_item,
    tt_item TYPE STANDARD TABLE OF ty_item WITH EMPTY KEY.
  ```
- **[P2]** No chained assignments `a = b = c` — in ABAP this is a **multiple assignment** (the value of `c` is assigned to both `b` and `a`), not a comparison and not an associative chain in the C sense; an inline declaration `DATA(...)` cannot be the destination of a chain. Write separate statements — a chain hides the data flow. <!-- rule: fmt-04 -->
- **[P3]** One blank line to separate logical blocks **inside a method**. Between top-level elements of a class the formatter puts 2–3 blank lines (`ENDMETHOD` → `METHOD`, end of `DEFINITION` → `IMPLEMENTATION`) — that is normal, do not compress to one. <!-- rule: fmt-05 -->
- **[P3]** Close brackets at the end of the line. <!-- rule: fmt-06 -->
- **[P3]** **Method-call and component-list layout**: keep a single-parameter call on one line when it fits the 120-character target, including an explicit section: `mark_ignored_absence_states( CHANGING cs_employee = cs_employee ).` Put a call with several parameters one per line with the names one under another, even when the statement fits. Keep `(` and the first argument on the opening line, together with its section keyword (`EXPORTING`/`IMPORTING`/`CHANGING`/`RECEIVING`/`EXCEPTIONS`) when sections are explicit; put one argument/component per line below, align argument names at their starts in one column and `=` signs in a separate column (values also start in one column), and start a following section keyword in the column of the first section keyword on the line of its first argument. Never put a section keyword on a line of its own. Exception applied first: when keeping the first argument on the call's opening line pushes the aligned continuation past ~130–140 characters, put `(` at the end of the call line and start the aligned block below. Constructor operators (`VALUE`, `COND`, `SWITCH`, `NEW`, `CORRESPONDING`, `REDUCE`, `CONV`, `FILTER`, `CAST`, `REF`) keep their first component/operand/clause on the operator line right after `(`/`#(`, continuation aligned under it — also when nested, deeply nested, or inside the aligned block of a call; never drop the block to a separate line. The 120 limit is soft here for this alignment: an overrun is acceptable. Each nested call/constructor owns its own alignment block; do not shift an outer list to align to nested values; empty constructors stay on one line. `CALL FUNCTION` has its own layout below. Example: <!-- rule: method-call-layout -->
  ```abap
  lo_service->save( iv_pernr = lv_pernr
                    iv_infty = lv_infty ).

  lo_report->build( EXPORTING io_reader     = lo_reader
                              it_path       = lt_path
                    CHANGING  ct_json_paths = lt_paths ).
  ```
- **[P3]** **`LOOP AT` header layout**: keep `LOOP AT <source>` and its row target clause (`INTO`, `ASSIGNING`, or `REFERENCE INTO`) on the same line whenever that prefix fits the 120-character target; never move the target clause to a new line just for alignment. Keep `WHERE` on the `LOOP AT ...` line together with its first predicate — never move `WHERE` to a separate line. When the complete header exceeds the target, wrap only the additional `WHERE` conditions: put each further condition on its own line starting with its `AND`/`OR` operator, right-aligned so that the operator ends in the `WHERE` column and all conditions start in one column; never leave the operator at the end of the preceding line. Do not wrap a short header merely because a multiline style is used elsewhere in the object. Example: <!-- rule: fmt-08 -->
  ```abap
  LOOP AT lt_list INTO rs_data WHERE begda <= iv_date
                                 AND endda >= iv_date.
  ```
- **[P3]** **Boolean-condition continuation**: keep a simple condition on one line when it fits. In a multiline condition, put each continuation operator (`AND`/`OR`) at the beginning of its continuation line, aligned with the first predicate; keep each predicate together and do not leave the operator at the end of the preceding line. For `LOOP AT ... WHERE`, keep `WHERE` on the `LOOP AT` line with its first predicate and right-align the continuation `AND`/`OR` operators to the `WHERE` column, so that all predicates start in one column (see `fmt-08` and its example). Apply the same layout to `IF`/`ELSEIF`/`CHECK` and SQL predicates (the SQL clause/field layout is described below). <!-- rule: fmt-09 -->
- **[P3]** **Operator and clause layout**: keep a simple ABAP statement on one line when the complete statement fits the 120-character target. Do not move a short continuation clause to its own line for alignment — keep compound additions (`INTO TABLE`, `WITH TABLE KEY`, `TRANSPORTING NO FIELDS`, `ASSIGN ... TO`) together and keep `READ TABLE <source>` with its result clause (`INTO`, `ASSIGNING`, `REFERENCE INTO`). For `APPEND`/`INSERT` with a multiline row constructor, keep the complete target addition (`TO ...`, `INTO TABLE ...`, optionally followed by `ASSIGNING`/`REFERENCE INTO`) together; it may start on a continuation line at the constructor boundary when that improves scanning. If a statement exceeds the target, wrap at clause boundaries after a complete operator/target clause; preserve multiline constructor component lists and long key/predicate lists when they improve scanning. Do not flatten such lists solely to force a one-line statement. <!-- rule: fmt-10 -->
- **[P3]** **`READ TABLE` layout**: keep a short statement, including its result clause and key, on one line when it fits. If it must wrap, keep `READ TABLE <source>` and its row target clause together when that prefix fits; wrap at the boundary before a longer key addition rather than separating the source from `INTO`/`ASSIGNING`/`REFERENCE INTO`. Keep `TRANSPORTING NO FIELDS` together. For a multi-component key, put one component per line and align component names and `=` signs; keep `WITH TABLE KEY <key>` together when it fits, and put `COMPONENTS` before the component list when that addition is used. Example: <!-- rule: fmt-11 -->
  ```abap
  READ TABLE lt_data ASSIGNING <ls_data>
    WITH TABLE KEY z_key
      COMPONENTS pernr = lv_pernr
                 begda = lv_begda.

  READ TABLE lt_cache ASSIGNING <ls_cache> WITH TABLE KEY pernr = iv_pernr
                                                          date  = iv_date.
  ```
- **[P3]** **Field-symbol clause layout**: keep `ASSIGNING FIELD_SYMBOL(<fs>)`, `ASSIGNING <fs>` and `TO FIELD_SYMBOL(<fs>)`/`TO <fs>` together with their keyword, and keep the whole target clause on the statement head's line whenever the statement/header fits the 120-character target including indentation. Never start a continuation line with `ASSIGNING`/`TO` and never move `TO ...` or `ASSIGNING ...` to a separate line, neither for alignment nor when wrapping; never leave `FIELD_SYMBOL(...)` alone on a line apart from `ASSIGNING`/`TO`. Do not copy the 80-column wrapping of a legacy pretty-printer export: `LOOP AT ... ASSIGNING ...`, `READ TABLE ... [INDEX ...] ASSIGNING ...`, `APPEND`/`INSERT ... ASSIGNING ...` and `ASSIGN COMPONENT ... OF STRUCTURE ... TO ...` are one line when they fit. If a statement truly exceeds the target, wrap at a clause boundary after the complete target clause — before `WHERE`, `WITH KEY`, `INDEX`, or a further addition — and keep `ASSIGNING`/`TO` on the statement head's line: <!-- rule: fmt-12 -->
  ```abap
  LOOP AT is_employee-p2001_states ASSIGNING FIELD_SYMBOL(<ls_state>).
  READ TABLE cs_group-current_p2001 ASSIGNING FIELD_SYMBOL(<ls_current_2001>) WITH KEY pskey = <ls_delete>-pskey.
  ASSIGN COMPONENT 'ABKRS' OF STRUCTURE <ls_pnnnn> TO FIELD_SYMBOL(<lv_abkrs>).
  ASSIGN COMPONENT <ls_component>-name OF STRUCTURE <ls_employee> TO FIELD_SYMBOL(<lv_component>).
  ```
- **[P3]** **Table-expression key layout**: for `line_exists( )` and other table expressions, keep the first key component on the same line as the opening `[` whenever the table expression prefix fits; do not routinely break immediately after `[`. In a multiline key, put one component per line and align component names and `=` signs; keep the closing `]` with the final component and the enclosing `)` on that line when it fits. If the table expression prefix itself is so long that this would cause a substantial overrun, a break after `[` is acceptable. Example: <!-- rule: fmt-13 -->
  ```abap
  IF line_exists( lt_employee_history[ pernr = lv_pernr
                                       subty = lv_subty
                                       begda = lv_period_start
                                       endda = lv_period_end ] ).
    rv_found = abap_true.
  ENDIF.
  ```
- **[P3]** **Table-constructor comprehension layout**: for `VALUE ... ( FOR ... ( ... ) )`, keep a short `FOR <row> IN <source>` together with a short `WHERE` on the same line. When they need wrapping, break at clause boundaries without separating `FOR` from its iterator/source; keep the generated row constructor as its own component block after the `FOR`/`WHERE` clauses, and align its components as usual. Example: <!-- rule: fmt-14 -->
  ```abap
  rt_data = VALUE #( FOR ls_buf IN st_buf WHERE ( langu = iv_langu )
    ( num_type = ls_buf-num_type
      text     = ls_buf-text ) ).
  ```
- **[P3]** **`VALUE` table-expression reads**: keep a simple lookup such as `VALUE #( itab[ key = value ] OPTIONAL )` (or `DEFAULT ...`) on one line when it fits the 120-character target, including its inline assignment when possible. Do not split between `VALUE #(` and the table expression, or between the closing `]` and `OPTIONAL`/`DEFAULT`. For a longer multi-component key, keep the table expression attached to `VALUE #(` and wrap only the key components; preserve multiline component lists of an outer structure constructor. <!-- rule: fmt-15 -->
- **[P3] Method declaration layout**: keep the method name on its own line; put each parameter section (`IMPORTING`, `EXPORTING`, `CHANGING`, `RETURNING`, `RAISING`) on its own following line and list its parameters below. Align formal names and `TYPE` columns across the declaration; align exception classes below `RAISING`. This is the abapGit-compatible layout. Example: <!-- rule: method-definition-layout -->
  ```abap
  METHODS read
    IMPORTING
      !iv_pernr          TYPE pernr_d
      !iv_begda          TYPE begda
    RETURNING
      VALUE(rv_found)    TYPE abap_bool.
  ```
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
- **[P3]** **`CALL FUNCTION` parameter layout**: keep each section keyword (`EXPORTING`/`IMPORTING`/`CHANGING`/`TABLES`/`EXCEPTIONS`) on its own line in one aligned column; put each parameter on its own following line and align parameter names at their starts in one column and `=` signs in a separate column across the call. Do not align only the `=` signs. For `EXCEPTIONS`, put the first mapping on the same line as the keyword and align further mappings beneath it. Do not apply the parenthesized method-call opening-line rule to `CALL FUNCTION`. <!-- rule: call-function-layout -->
