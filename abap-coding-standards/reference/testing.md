# Unit testing (ABAP Unit)

> Complement to "Testability and dependency injection" in `classes.md`. There — how to make code testable (DI, interfaces); here — how to write the tests themselves. Rules based on Clean ABAP (SAP styleguides).

## Principles

- **[P2]** Test the public, not the private: a test on the public interface (`zif_*`/public methods) survives refactoring. A need to test `PRIVATE`/`PROTECTED` — a signal: the concept wants to be a separate class with its own interface, or the domain logic is buried in glue code (BOPF action, `*_DPC_EXT`). <!-- rule: test-01 -->
- **[P2]** Type the code under test by interface, not class: `DATA cut TYPE REF TO zif_x.`, not `TYPE REF TO zcl_x.` — for integration/service classes that declare an interface (per `classes.md`); a simple `FINAL` value/domain class without an interface is tested directly by its class type. <!-- rule: test-02 -->
- **[P3]** Coverage — a tool for finding forgotten tests, not a KPI. A test without an assert for a percentage — worse than no test (masks a non-trivial refactor). < 100% with honest tests is normal. <!-- rule: test-03 -->
- **[P3]** Test code is more readable than production: it is documentation. Keep tests simpler than production, follow the same conventions. <!-- rule: test-04 -->
- **[P2]** No "manual testing" via `$TMP` copies and test reports checked by eye — automate into a unit test with an assert. <!-- rule: test-05 -->
- **[P2]** Repeatable: the same input gives the same output — no dependence on the current date/time, session state, free DB order or random data unless the behavior itself is time-dependent (then that dependence is the declared case). <!-- rule: test-06 -->
- **[P2]** Isolated: tests must not affect each other — each runs in a clean state, no shared live data and no order dependence; a failure of one test must not corrupt another (see the static-state/`TEARDOWN` note). <!-- rule: test-07 -->

## Test classes

- **[P3]** A local test class in the test-include of the class under test (found on refactor, run in one click). Component-/integration tests — in concrete local test classes (not a `$TMP` report); global `FOR TESTING` classes can provide reusable helpers or an abstract base (fixtures/asserts) shared via inheritance by executable test classes. An **`ABSTRACT`** class is not instantiated as a test class itself; do not conclude that inherited test methods can never run — they may be executed as part of a concrete test subclass. <!-- rule: test-08 -->
- **[P3]** Name the test class by purpose/setup, not "test": `ltc_<public-method>` or `ltc_<common setup>`. Anti-patterns: `ltc_test`, repeating the name of the class under test. <!-- rule: test-09 -->
- **[P3]** Common helper methods (custom asserts, data factories) — in a helper class (`lth_*`), accessed via inheritance or delegation, do not duplicate in each test. <!-- rule: test-10 -->
- **[P2]** Mandatory additions: `FOR TESTING`, `RISK LEVEL HARMLESS` (or `DANGEROUS` — only if the test actually writes to the DB/external systems, in a unit — almost never), `DURATION SHORT`/`MEDIUM`/`LONG`. <!-- rule: test-11 -->
- **[info]** Run from the editor (ADT) — all tests of the class, with coverage, or in preview; the run report shows per-method results. <!-- rule: test-12 -->

## Code under test

- **[P3]** Name the tested object's variable meaningfully (`empty_blog_post`, `simple_blog_post`) or `cut` by default — do not repeat the class with prefixes (`clean_fra_blog_post`). <!-- rule: test-13 -->
- **[P3]** A method with a pile of parameters/data — wrap the call in a helper method that defaults the uninteresting parameters and call it in one line; do not bury the test in junk `VALUE #( ... )`. <!-- rule: test-14 -->

## Injecting test doubles

- **[P3]** Injection — per `classes.md`; the unique half here: it must not swap a required dependency halfway or bypass the constructor. (FRIENDS injection into private fields after `NEW` — no, see the `LOCAL FRIENDS` rule.) <!-- rule: test-15 -->
- **[P3]** Test doubles — `cl_abap_testdouble=>create( 'zif_x' )` + `configure_call( ... )->returning( ... )`, shorter and clearer than a hand-written stub class. <!-- rule: test-16 -->
- **[P2]** `TEST-SEAM`/`TEST-INJECTION` — a temporary workaround for legacy, not a permanent solution (invasive, tangled in private dependencies). New code — no test seam. <!-- rule: test-17 -->
- **[P2]** `LOCAL FRIENDS` — only to call the `CREATE PRIVATE` constructor of the tested class with a test double. Do not reach through it into private members for mock data (fragile). Declaration syntax and the `DEFERRED` registration it needs — `class-pool.md`. <!-- rule: test-18 -->
- **[P2]** Do not add "test-only" branches to production code (`IF is_unit_test_running = abap_true.`). Exception — test mode as part of the domain (simulated posting, a report in test mode). <!-- rule: test-19 -->
- **[P1]** Do not mock via inheritance and `REDEFINITION` (removes `FINAL`, changes `PRIVATE`→`PROTECTED` — changes the class's behavior in production). For legacy — a test seam; for new code — extract the problematic method into a separate class with an interface. <!-- rule: test-no-redefinition-mock -->
- **[P3]** Do not mock the unnecessary: a data container or a returned table without side effects is used as-is. Do not build test frameworks with "test case IDs" and `CASE` — define the data in place. <!-- rule: test-20 -->

## Test methods

- **[P3]** The name reflects given/expected. The skill's convention — `should_[behavior]_[condition]` (the naming conventions of this skill are in `naming.md`); Clean ABAP — descriptive (`reads_existing_entry`, `throws_on_invalid_key`, `detects_invalid_input`). Both are fine, the main thing — not `test_...` and not cryptic (`get_attributes_wo_w`). If the name does not fit in 30 chars — explain in the first line of the method. <!-- rule: test-21 -->
- **[P3]** The given-when-then pattern (= Arrange-Act-Assert): initialization ("given"), exactly one call to the tested ("when"), the check ("then"). Separate visually (blank lines) or extract into sub-methods. <!-- rule: test-22 -->
- **[P2]** "when" — exactly one call. Several calls = unclear focus, cannot find the cause of a failure. <!-- rule: test-23 -->
- **[P2]** `TEARDOWN` — only if actually needed (cleaning DB/external resources in an integration test). Resetting `cut`/test doubles is redundant — `setup` will overwrite. Note: `setup` re-creates instance state on every test but does **not** reset class-level (static) data, buffers and global switches — reset those explicitly (`TEARDOWN` or in `setup`) or tests leak state into each other. <!-- rule: test-24 -->

## Test data

- **[P3]** Make meaningless data obviously meaningless — `'42'`, `'?=/"&'`, `CONSTANTS some_random_number TYPE i VALUE 782346.`, `CONSTANTS some_nonsense_key TYPE char8 VALUE 'ABCDEFGH'.` — and make differences immediately noticeable (`END1`/`END2`), do not force finding the difference in long identical strings; do not give reason to think `'00000001223678871'` is a real object if it is not. <!-- rule: test-25 -->

## Assertions

- **[P3]** A few focused asserts, exactly about the essence of the test — a pile of asserts means unclear focus and extra coupling between test and production; check the contents (rows/records), not the count (`assert_equals( act = lines( log ) exp = 3 )` is fragile — the number may vary — and blind — the number matches, the contents differ); if a property of the result matters rather than the exact contents (meta-quality), assert that instead of full equality (exact comparison is fragile under a permitted refactor). The right assert type — `assert_equals`/`assert_false`/`assert_initial`/`assert_not_initial`/`assert_bound`/`assert_subrc`/`assert_table_contains`/`assert_differs`/`fail`, not `assert_true( xsdbool( act = exp ) )` (the specific assert gives a description on mismatch). <!-- rule: test-26 -->
- **[P3]** Exceptions in a test: an expected one — `TRY ... cl_abap_unit_assert=>fail( ). CATCH zcx_x. ENDTRY.` (fall via `fail` if it did not come); an unexpected one — propagate it out (`METHODS m FOR TESTING RAISING zcx_x.`), do not catch and wrap into `fail` — the test stays on the happy path, more readable. <!-- rule: test-27 -->
- **[P3]** A duplicated complex assert — extract into a custom helper method (`assert_contains`), do not repeat `TRY/CATCH cx_sy_itab_line_not_found` in each test. <!-- rule: test-28 -->
