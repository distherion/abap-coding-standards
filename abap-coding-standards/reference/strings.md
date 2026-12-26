# Strings and texts

> String processing and translatable text — text tables, long texts, constants, fixed-value texts.
> Related: `data.md` (types and variables), `ddic.md` (domains and data elements), `numbers.md` (conversions of values).

## Texts and translation

- **[P2]** Translatable text — a separate **text table** (`*T`) with a foreign key to the base table, not text columns in the main table. A text table supports SE63 translation, offers several lengths (short/medium/long) for one object and adds a value list / maintenance-view text column automatically. UI texts — a message class or `TEXT-` symbols, not literals (see `errors.md`). <!-- rule: str-01 -->

- **[P3]** One original language for all objects of a project (e.g. English) — easier maintenance and translation; the phrase lengths differ across languages, leave space for them in the UI. <!-- rule: str-02 -->

- **[P3]** Do not show system fields in the UI (`sy-uzeit`, `sy-datum`, `sy-host`, `sy-sysid`, `sy-dbsys`, …) — technical values; only business data reaches the user. <!-- rule: str-03 -->

- **[P2]** Avoid creating constants for text strings: do not wrap human-readable text in `CONSTANTS` (`CONSTANTS BEGIN OF c_msg ... VALUE 'Text'`) — pass the literal directly in the popup/dialog/message call, following the project's convention for those calls. Text that must be translatable belongs in a text symbol (`TEXT-xxx`), a message class or OTR (see `errors.md`), not in a `CONSTANTS` declaration. A constant for a technical value with semantics (file extension, suffix, status code, key) is not a text string and stays allowed. <!-- rule: str-04 -->

- **[P3]** Long texts (SAPscript/SO10) — via `READ_TEXT` (`id`/`language`/`name`/`object` → `TABLES lines`) and `SAVE_TEXT`/`INIT_TEXT`/`CREATE_TEXT`; do not read/store raw text tables by hand. <!-- rule: str-05 -->

- **[P2]** Reading long texts per key in a loop is the N+1 read — every `READ_TEXT` decompresses the cluster of one text, and the fix that always applies is to hoist the read out of the inner loop (collect the keys, read once). A batch reader exists and is the better answer — `READ_TEXT_TABLE`, one call for a set of keys; its signature is not in the public documentation, so confirm the parameters in SE37 on the system before you use it. What stays forbidden either way is the community workaround (a direct `SELECT` from `STXH`/`STXL` plus `IMPORT tline = ... FROM INTERNAL TABLE`) — hand-reading the text clusters is the rule above. <!-- rule: str-06 -->

## Strings

- **[P0]** A slice `dobj+off(len)` (and `substring( val = … off = … len = … )`) raises `CX_SY_RANGE_OUT_OF_BOUNDS` (dump `STRING_OFFSET_TOO_LARGE`) if `[off, off+len)` is not entirely inside the string: empty/short string, `off` past the end. Empty and short strings are supported values, so an unchecked slice on that path can dump. True for both `string` and `c` (for `c`, additionally `len = 0` is invalid); "return an empty string" only comes from an explicit `len = 0` for `string`, not from cutting at the boundary. Fix: `IF strlen( lv_s ) >= off + len` before the slice, or `CATCH cx_sy_range_out_of_bounds`; a slice from the edge — `left`/`right` (they cut at the boundary). If the invalid range can arise only from invalid input or an out-of-contract call, classify that specific finding as P1. <!-- rule: slice-offset-out-of-bounds -->

- **[P1]** `find( )` not found → `-1` (not `0`, not an exception); `occ = -1` — the last occurrence from the end; `occ = 0` — invalid (`CX_SY_STRG_PAR_VAL`). <!-- rule: find-returns-minus1 -->

- **[P1]** `replace( )`: `occ = 0` — replace ALL occurrences, default (`occ = 1`) — only the first. Without `sub`/`pcre` (only `off`/`len`) — replace a span by position; insert without replace — `insert( val = ... sub = ... off = ... )`. <!-- rule: replace-occ-semantics -->

- **[P3]** String-processing functions such as `to_upper`, `to_lower`, `condense`, `repeat`, `replace`, `shift_left` and `shift_right` return `string`; trailing blanks of fixed-length input fields are ignored. Use them when the result is needed as an expression, but account for the result type at assignments/comparisons (`rule:char-compare-length-adjust`). `condense( )` without optional parameters matches `CONDENSE` without `NO-GAPS`; `NO-GAPS` is not a mechanical swap. `shift_left/right( places = ... )` shortens the returned string, unlike `SHIFT` on fixed-length data. See [processing functions](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abenprocess_functions.htm), [CONDENSE](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abencondense_functions.htm), and [SHIFT functions](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abenshift_functions.htm). <!-- rule: str-07 -->

- **[P3]** To repeat a text fragment a computed number of times, prefer `repeat( val = ... occ = ... )` over a `DO`/`WHILE` loop that only appends that same fragment. `repeat` returns `string`; a negative `occ` raises `CX_SY_STRG_PAR_VAL`, so ensure a derived count is non-negative. See [repeat](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abenrepeat_functions.htm). <!-- rule: str-08 -->

- **[P3]** For the lexicographically least/greatest of 2–9 character-like values, `cmin`/`cmax` can replace scalar comparison chains. They compare left-to-right by code-page order, do not pad shorter fixed-length arguments as relational comparisons can, and return `string`. Use them only when this ordering is intended and the string result is safe for its target type. Fixed-length, same-width digit keys such as `NUMC` have numeric and lexicographic order aligned; variable-width numbers, locale-aware text, date sentinels and row-selection logic need separate treatment. See [cmin/cmax](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abencmax_cmin_functions.htm). <!-- rule: str-09 -->

- **[P2]** Stripping/padding leading zeros in NUMC keys (`PERNR`, `MATNR`, …) — `|{ x ALPHA = OUT }|`/`CONVERSION_EXIT_ALPHA_OUTPUT` (strip) and `|{ x ALPHA = IN }|`/`CONVERSION_EXIT_ALPHA_INPUT` (pad), not `SHIFT ... LEFT DELETING LEADING '0'` (fragile: does not distinguish "all zeros" from an empty string, breaks symmetry with reverse ALPHA input). <!-- rule: str-10 -->

- **[P1]** `strlen( )` counts trailing spaces only in `string`: `strlen( 'abc   ' ) = 3` (`c` literal, fixed length), `strlen( \`abc   \` ) = 6` (`string` literal). `numofchar( )` counts characters except **trailing** blanks (leading/internal spaces count — `numofchar( \`  a b\` ) = 5`). <!-- rule: strlen-vs-numofchar -->

- **[P1]** A character-like comparison first determines a comparison type; the length rules depend on it. Two `c` operands of different length — the shorter is padded with blanks on the right; two `n` — the shorter is padded with `0` on the left. A `d` or `t` against `c`/`n` (`d` also against `string`) truncates the longer operand on the right to the shorter length where documented. `string`/`string` and `string`/`t` are not length-adjusted; trailing blanks in the `string` value count. For `string`/`c`, the `c` operand is converted to `string` and its trailing blanks are ignored, but trailing blanks in the original `string` remain significant. Thus a `string` containing `ABC` equals the `c` literal `'ABC '`; a `string` containing `ABC ` does not equal `'ABC'`. A date/time against a short character literal can intentionally test a prefix (`begda = '2024'`, `sy-datum(4) = '2026'`; `CONV t( '120000' ) = '12'`, but `CONV t( '123000' ) <> '12'`). See [comparison rules](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abenlogexp_character.htm). <!-- rule: char-compare-length-adjust -->

- **[P3]** Control characters — from `cl_abap_char_utilities` (`cr_lf`, `newline`, `horizontal_tab`, `backspace`, `form_feed`, `charsize`), not hand-assembled literals. <!-- rule: str-11 -->
