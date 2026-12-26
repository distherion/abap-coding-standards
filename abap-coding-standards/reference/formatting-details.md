# Formatting details

> Call-chain wrapping, case, punctuation, indentation, formatter settings, parameter `!` escape, and `SELECT` layout.
> Related: `formatting.md` (line length, wrapping, call/parameter layout).

- **[P3]** **Wrap a call chain (`->`) by `)->`**: the closing bracket of the current call and the arrow of the next — together, do not leave `)` at the end of a line separate from `->`. <!-- rule: fmtd-01 -->
- **[P3]** **Case**: keywords — UPPER, everything else (identifiers, type/method/parameter names, fields, built-in functions `lines`/`to_upper`/`xsdbool`) — LOWER. The pretty-printer **can** change the case of identifiers (depends on its setup) — write lower immediately; legacy-upper (`CLASS ZCL_X IMPLEMENTATION.`) — do not flag. <!-- rule: fmtd-02 -->
- **[P3]** **Punctuation**: no space before a comma and period (`TYPE datum.`, not `TYPE datum .`). <!-- rule: fmtd-03 -->
- **[P3]** **Indentation**: spaces, +2/level; no tabs. In a global class or interface, the object declaration starts in column 0, sections indent by 2 spaces, and members indent by 4. In a global class implementation, `METHOD`/`ENDMETHOD` indent by 2 spaces and the method body by 4; nested blocks add 2 spaces per level. <!-- rule: fmtd-04 -->
- **[P3]** **Team formatter settings and named style references**: the team's formatter and a user-named project's mechanical conventions override this guide's defaults, including keyword case, declaration layout, call alignment, chain wrapping, and method indentation. Do not mix layouts or bring a competing formatter; do not mass-reformat legacy code unless explicitly requested. <!-- rule: fmtd-05 -->
- **[info]** The `!`-escape before a parameter name in `METHODS`/`INTERFACES` — placed by the ABAP pretty printer (case protection); do not add by hand, it is normal in exports. <!-- rule: fmtd-06 -->
- **[P3]** **SELECT formatting**: fields from `SELECT`/`WHERE`/`JOIN` — each on its own line, field names one under another (aligned into a column). `ON` — on its own line at the level of `AND`, condition fields in the column: <!-- rule: fmtd-07 -->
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
