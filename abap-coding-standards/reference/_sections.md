# Reference section index

Большие и многосоставные reference-файлы не открывай целиком: найди нужный заголовок через `grep -n '^#' reference/<file>` и читай только соответствующий диапазон. Разделы по файлам:

- `cds-amdp.md`: CDS Views (DDL); AMDP; Reading CDS in Open SQL
- `classes.md`: Method body; Testability and dependency injection
- `class-pool.md`: Program layout; Local declarations (CCDEF/CCIMP); Deferred declarations and forward references; Constructors; Static classes and class constructor; Interface components and attributes
- `conversions.md`: Assignment and conversion behavior; `CONV` and `EXACT`; Formatting and DDIC conversion routines; Structures, tables, and performance
- `data.md`: Variables and declarations
- `datetime.md`: Date arithmetic; Values and conversions
- `ddic.md`: Database tables and keys; Buffering; Append structures; Domains and data elements; Reading DDIC texts and GUIDs
- `errors-handling.md`: Checks and catches; Resumable exceptions
- `files-io.md`: sXML (JSON/XML streaming); Email (CL_BCS_MESSAGE); Excel (.xlsx)
- `hr-pa.md`: Framework entry points; Read path and helpers; Bypass paths and debugging
- `hr-pa-write.md`: Write path — trial and container; Locks and messages; Around a write; Class path only — driving the BL by hand
- `hr-pa-write-dispatch.md`: Entry point
- `hr-pd.md`: Read path and object layer
- `hr-pd-write.md`: Write path
- `hr-pd-msg-buffer.md`: Messages, buffer and authorization
- `integration.md`: Batch input / CALL TRANSACTION (BDC); Memory; BAdI; BOPF; Remote communication (RFC/HTTP)
- `ldb.md`: Logical database PCH (Personnel Planning / OM)
- `logging.md`: Messages; logging
- `numbers.md`: Money and amounts; Arithmetic and rounding
- `parallel.md`: parallelism; bgRFC
- `report-events.md`: Flow of an executable program; INITIALIZATION and selection screen; START-OF-SELECTION/GET/END-OF-SELECTION; Classic lists; SUBMIT
- `security.md`: authorization; Output and encoding (XSS); Dynamic files, code and OS commands; RFC and trusted systems
- `strings.md`: Texts and translation; Strings
- `style.md`: Language and style; Screens and events; Version: what is NOT in 7.50
- `testing.md`: Principles; Test classes; Code under test; Injecting test doubles; Test methods; Test data; Assertions
- `alv.md`, `booleans.md`, `dynamic-rtti.md`, `dynpro.md`, `enhancements.md`, `errors.md`, `expressions.md`, `formatting-details.md`, `formatting.md`, `hr-payroll.md`, `itab-operations.md`, `itab.md`, `luw.md`, `naming.md`, `odata.md`, `odata-v4.md`, `open-sql.md`, `references.md`, `signatures-calls.md`, `signatures.md`, `structures.md`: плоские списки правил без подзаголовков — ищи нужное правило по ключевым словам или `rule:` slug через `grep -n` и читай нужный диапазон, а не файл целиком.
