# Money and numbers — arithmetic

> Amounts, exact arithmetic, rounding, overflow, number ranges. Read before writing any calculation on money, quantities or counters.
> Related: `datetime.md` (dates and time), `data.md` (types, variables, references), `strings.md` (text).

## Money and amounts

- **[P1]** Money and exact amounts — only `p` (or DDIC `CURR`/`QUAN`), never `f` (binary float): `0.815` in `f` is stored as `8.1499…E-01` and rounds to `0.81`. Never compare floats for equality. <!-- rule: money-p-not-float -->

- **[P1]** `CURR`/`QUAN` copied between fields of different length/decimals loses value silently — no error, no dump: `p LENGTH 8 DECIMALS 2` into `p LENGTH 6 DECIMALS 0` drops the fraction. Align the types, or convert explicitly — `EXACT` raises `CX_SY_CONVERSION_ROUNDING`/`CX_SY_CONVERSION_OVERFLOW` instead of truncating quietly (see the `EXACT` rule below). <!-- rule: curr-quan-silent-loss -->

- **[P3]** Use `CONV` when an expression needs an explicit result type or to control an intermediate calculation/comparison type; it does not make a lossy conversion safe. Ordinary assignments already apply ABAP's conversion rules, and `CONV` does not uniformly change whether a conversion error is catchable. For lossless conversion and text formatting, see `conversions.md`. <!-- rule: num-01 -->

- **[P2]** A `CURR`/`QUAN` field must have a reference field — a `CUKY`/`UNIT` column in the same table/structure. <!-- rule: num-02 -->

- **[P3]** Amount in words (printed forms) — use the standard FM `SPELL_AMOUNT`; do not write your own converter (language, currency and the legal form of the text are not yours to reproduce). <!-- rule: num-03 -->

- **[P1]** Generating document/record numbers — via number range (`NUMBER_GET_NEXT`), not by hand (`MAX + 1` — a race under parallelism). Gaps in numbers are normal: do not require continuity, do not "fix" holes; the buffered number comes from the range. <!-- rule: number-range-not-max-plus-one -->


## Arithmetic and rounding

- **[P1]** Integer division `/` rounds commercially (round half up): `4 / 5 = 1`, `2 / 3 = 1`, `5 / 2 = 3`. The integer part without rounding comes from `DIV`: `4 DIV 5 = 0`, `7 DIV 3 = 2`. Do not confuse them — it gives a wrong result. A percent/ratio must multiply **before** dividing, or the fraction is lost first: `lv_pct = lv_sum * 100 / lv_salary.` is right, `lv_pct = lv_sum / lv_salary * 100.` is wrong for `sum < salary` (the integer `/` truncates to 0). <!-- rule: div-rounds-half-up -->

- **[P1]** `DIV`/`MOD` — non-negative remainder: `-7 DIV 3 = -3`, `-7 MOD 3 = 2` (invariant `n = (n DIV d)*d + (n MOD d)`; the remainder is **always** non-negative and < |divisor| — `7 MOD -3 = 1`, `-7 MOD -3 = 2`). <!-- rule: div-mod-nonneg-remainder -->

- **[P1]** Division by zero: `x / 0` (x≠0), `x DIV 0`, `x MOD 0` → `CX_SY_ZERODIVIDE`; a zero dividend (`0 / 0`, `0 DIV 0`, `0 MOD 0`) — no exception, result is 0. <!-- rule: division-by-zero -->

- **[P1]** `**` returns `f` (binary float, precision loss) when no operand is a decimal floating point type; if an operand is `decfloat16/34` — calc type is `decfloat34`. For an integer power use `ipow( base = ... exp = ... )`. <!-- rule: power-returns-float -->

- **[P1]** Integer overflow (`2147483647 + 1`) → `CX_SY_ARITHMETIC_OVERFLOW` (catchable) — do not rely on wrapping: widen the type (`i` → `int8`/`decfloat34`) or guard the range before the operation. <!-- rule: integer-overflow -->

- **[P1]** Inline `DATA(x) = lv_packed + 1` with a `p` operand gives `p LENGTH 8 DECIMALS 0` — the fraction is lost. For fractions declare the type explicitly: `DATA(x) TYPE p LENGTH 8 DECIMALS 2`. <!-- rule: inline-packed-loses-fraction -->

- **[P1]** `EXACT` on numeric digit loss: rounding/truncation raises a conversion exception (for example `CX_SY_CONVERSION_ROUNDING`); overflow raises `CX_SY_CONVERSION_OVERFLOW` — catch it or guarantee the range. In a typed assignment, `EXACT #( source )` checks the conversion to the target type; unlike `CONV`, it rejects data loss. It is not a blanket validation of compatible values; see `conversions.md` and [EXACT](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abenconstructor_expression_exact.htm). <!-- rule: exact-digit-loss -->

- **[info]** `cl_abap_math` — numeric limits (`min_*`/`max_*` per type, e.g. `cl_abap_math=>min_int4`, `=>max_decfloat34`); the mathematical constants `pi`/`e` are **not** in the 7.50 class — use `acos( -1 )`. Built-in function inventory — `booleans.md`. <!-- rule: num-04 -->

- **[P3]** For the least/greatest of 2–9 numeric operands use `nmin( val1 = ... val2 = ... )` / `nmax( ... )` instead of nested `IF`/`COND` when all candidates are scalar values and the calculation type is appropriate. The result type follows the common calculation type. Preserve explicit sentinel handling and tie/selection logic; these functions do not replace a reduction over rows or a loop that chooses an associated row. See [nmin/nmax](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abennmax_nmin_functions.htm). <!-- rule: num-05 -->

- **[P3]** Choose integer-part functions by their negative-number semantics: `ceil` rounds toward positive infinity, `floor` toward negative infinity, and `trunc` discards the fractional part toward zero (`floor( -1.2 ) = -2`, `trunc( -1.2 ) = -1`). Do not swap them mechanically. `round`/`rescale` are for decimal floating-point values and return `decfloat34`; `round` defaults to commercial rounding, while `rescale` also controls the result scale. See [numeric functions](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abennumerical_functions.htm) and [round/rescale](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/abendec_floating_point_functions.htm). <!-- rule: num-06 -->

- **[P3]** No `ADD`/`SUBTRACT`/`MULTIPLY`/`DIVIDE` — write an arithmetic assignment `lv_x = lv_x + lv_n`; computed assignments `+=`/`-=`/`*=`/`/=` — only from 7.54 (see `style.md`). <!-- rule: num-07 -->
