# abap-coding-standards

**Стандарты написания кода ABAP 7.50 — навык для написания и проверки классических программ ABAP с помощью AI-агентов.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub release](https://img.shields.io/badge/release-v1.8.0-blue)](https://github.com/distherion/abap-coding-standards/releases/tag/v1.8.0)

[Русский](README.ru.md) | [English](README.md)

Список правил для написания и проверки **классического ABAP 7.50 (NetWeaver)** с помощью
AI-агентов: стандарты написания кода, Open SQL, LUW/транзакции, обработка ошибок,
безопасность, типы данных, классы, тестирование, параллелизм, CDS/AMDP, OData,
файловый ввод/вывод и интеграция.

> **Цель:** классический ABAP 7.50 (NetWeaver). **Не** ABAP Cloud / S/4HANA RAP.

## Зачем этот навык

- **Clean ABAP + практический опыт.** Правила из SAP styleguides и проверенной
  документации SAP, с реальными ошибками из практики и неочевидными деталями API.
- **Проверка по серьёзности.** Каждое правило помечено `[P0]`–`[P3]`, поэтому агент
  выдаёт замечания в порядке важности (сначала серьёзные, потом мелочи).
- **Загрузка по требованию.** Правила разбиты по темам в 49 файлах `reference/*.md`;
  агент открывает только файл нужной темы, а не весь список правил целиком.
  `reference/_sections.md` индексирует разделы больших файлов, чтобы читать их
  выборочно, а не целиком.
- **Устойчивые ссылки на правила.** Каждое правило имеет уникальный `rule:<slug>`,
  поэтому замечания и перекрёстные ссылки остаются корректными при перестановке файлов.
  Дефекты, не охваченные ни одним правилом, ссылаются как `(logic)` с конкретным подтверждением в коде.
- **Независимость от инструмента.** Чистый Markdown — работает в Claude Code, OpenCode,
  Codex, Cursor и любом LLM через system prompt.

## Как работает

Правила используют явные маркеры:

| Маркер      | Значение |
|-------------|----------|
| `[P0]`–`[P3]` | Серьёзность замечания при проверке (P0 = блокер … P3 = стиль) |
| `[info]`  | Факт/справка (синтаксис, платформа, лимиты имён); не замечание |
| `[behavior]` | Инструкция агенту (как искать, когда спрашивать); не замечание |
| `<!-- rule: <slug> -->` | Уникальный устойчивый идентификатор правила; ссылаться как `rule:<slug>` |

Замечания проверки выводятся в порядке P0 → P3:

- **P0 — Blocker:** дамп, порча данных, инъекция / обход авторизации. Не принимать.
- **P1 — Critical:** неверный результат (гонки, потерянные/испорченные деньги, неверная запись, необработанная ошибка).
- **P2 — Substantial:** медленно (`SELECT` в цикле, O(n²)), хрупко, тяжело тестировать.
- **P3 — Minor:** стиль (имена, регистр, форматирование, читаемость).

## Установка

Навык — чистый Markdown (`SKILL.md` + `reference/`), стандартная структура навыков для агентов.
Скопируй папку `abap-coding-standards/` в каталог навыков своего инструмента или подключи по инструкции:

### Claude Code

```bash
cp -r abap-coding-standards ~/.claude/skills/     # глобально
cp -r abap-coding-standards .claude/skills/      # на уровне проекта
```

### OpenCode

```bash
cp -r abap-coding-standards ~/.config/opencode/skills/     # глобально
cp -r abap-coding-standards .opencode/skills/              # на уровне проекта
```

Или подключи папку без копирования, через `opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "skills": { "paths": ["path/to/abap-coding-standards/abap-coding-standards"] }
}
```

### Codex

В новых версиях Codex навыки подхватываются из `.codex/skills/` (или через `AGENTS.md`); если загрузчика навыков нет — вставь правила в `AGENTS.md` или в свой prompt/agent.

### Cursor

Положи правила в `.cursor/rules/*.mdc` (project или global rules).

### Любой LLM

Вставь нужный `reference/*.md` в system prompt.

> Храни `abap-coding-standards/SKILL.md` и `abap-coding-standards/reference/` вместе.

## Структура репозитория

```
abap-coding-standards/
├── README.md             # документация (англ.)
├── README.ru.md          # документация (рус.)
├── CONTRIBUTING.md       # как сообщать о проблемах и открывать PR
├── LICENSE               # MIT
└── abap-coding-standards/             # сам навык — на английском
    ├── SKILL.md          # точка входа, процесс проверки, карта reference
    ├── MAINTENANCE.md    # как поддерживается навык (инварианты, рантаймы)
    └── reference/        # 49 файлов по темам + индекс разделов, лениво подгружаются
        ├── _sections.md            # индекс разделов больших reference-файлов
        ├── alv.md                  # вывод через ALV (SAP List Viewer), классические списки
        ├── booleans.md             # булевы значения, условия, встроенные функции
        ├── cds-amdp.md             # CDS Views, AMDP (SQLScript)
        ├── class-pool.md           # пул классов, локальные/глобальные классы, CCDEF/CCIMP, конструкторы
        ├── classes.md              # классы, проектирование методов, DI
        ├── conversions.md          # присваивания и преобразования, CONV/EXACT, представление значений
        ├── data.md                 # типы, переменные, ссылки, структуры
        ├── datetime.md             # даты, время, временные метки, часовые пояса
        ├── ddic.md                 # словарь данных: ключи таблиц, буферизация, append-структуры, домены/DE
        ├── dynamic-rtti.md         # динамическое программирование, RTTI/RTTS
        ├── dynpro.md               # классические экраны Dynpro: PBO/PAI, CHAIN/FIELD, LOOP AT SCREEN
        ├── enhancements.md         # enhancement points/sections, неявные опции, переключатели
        ├── errors-handling.md      # проверки результатов, catch, resumable exceptions
        ├── errors.md               # обработка ошибок, исключения, LUW/ENQUEUE/COMMIT
        ├── expressions.md          # ловушки выразительного ABAP (COND/SWITCH/REDUCE/VALUE)
        ├── files-io.md             # файловый I/O (DATASET, gui_upload/download, sXML, email, Excel)
        ├── formatting.md           # форматирование: длина строки, переносы, вызовы и параметры
        ├── formatting-details.md   # детали форматирования: цепочки, регистр, пунктуация, SELECT
        ├── hr-pa.md                # HR PA: мастер-данные, фреймворк, чтение, контейнеры
        ├── hr-pa-write.md          # HR PA: путь записи — trial/flush, блокировки, сообщения
        ├── hr-pa-write-dispatch.md # HR PA: путь записи — маппинг NITF vs OITF, LUW на вызов
        ├── hr-payroll.md           # HR: результаты расчёта, RGDIR, чтение кластеров
        ├── hr-pd.md                # HR PD/OM: объектный слой — чтение, экземпляры, связи
        ├── hr-pd-msg-buffer.md     # HR PD/OM: сообщения, буфер/memento, авторизация
        ├── hr-pd-write.md          # HR PD/OM: путь записи — объектный слой, dispatch BL
        ├── integration.md          # batch input (BDC), память, BAdI, RFC/HTTP
        ├── itab.md                 # внутренние таблицы: объявления и операторы
        ├── itab-operations.md      # внутренние таблицы: операции, циклы, доступ
        ├── ldb.md                  # логические БД (LDB-PNP/PNPCE/PCH), чтение инфотипов HR/OM
        ├── local-editing.md        # локальная правка .abap: кодировки, артефакты, извлечение методов
        ├── logging.md              # логирование (cl_reca_message_list, Application Log)
        ├── logic-review.md         # логические дефекты вне чек-листа (состояние, порядок, границы)
        ├── luw.md                  # LUW: update task, V1/V2, SET UPDATE TASK LOCAL
        ├── naming.md               # имена и идентификаторы
        ├── numbers.md              # деньги, арифметика, округление, переполнение
        ├── odata.md                # OData (SEGW / Gateway)
        ├── odata-v4.md             # особенности OData v4 (SEGW V4)
        ├── open-sql.md             # Open SQL, производительность, buffer, client, JOIN
        ├── parallel.md             # параллелизм, bgRFC/aRFC, фоновые задания
        ├── refactoring-legacy.md   # рефакторинг затронутых legacy-методов, триггеры
        ├── references.md           # ссылочные переменные, IS BOUND, касты, время жизни
        ├── report-events.md        # отчёты и блоки событий, экран выбора, SUBMIT
        ├── security.md             # безопасность, динамический SQL, авторизация, инфотипы HR
        ├── signatures.md           # сигнатуры методов/FM, передача параметров
        ├── signatures-calls.md     # вызовы методов, доступ к общим таблицам, IS SUPPLIED
        ├── strings.md              # строки, текст, срезы, шаблоны
        ├── structures.md           # структуры, CORRESPONDING, конструкторы
        ├── style.md                # язык и стиль, "Version" (чего нет в 7.50)
        └── testing.md              # ABAP Unit: принципы, тест-классы, двойники, assertion
```

## Источники

Правила собраны из источников ниже. Отдельные правила могут содержать ссылки на авторитетные источники (SAP Help / ABAPDocu, спецификации); здесь приведён общий каталог источников (см. `CONTRIBUTING.md`).

**Официальные источники SAP**

- [Clean ABAP — SAP styleguides](https://github.com/SAP/styleguides/blob/main/clean-abap/CleanABAP.md) · [ABAP Code Reviews — SAP styleguides](https://github.com/SAP/styleguides/blob/main/abap-code-review/ABAPCodeReview.md)
- [SAP Help Portal](https://help.sap.com) · [Документация ABAP Keyword 7.50 (ABAPDocu)](https://help.sap.com/doc/abapdocu_750_index_htm/7.50/en-US/index.htm) · [SAP Support Notes / База знаний](https://support.sap.com/en/my-support/knowledge-base.html)

**Спецификации**

- [OData CSDL XML 4.01 (OASIS)](https://docs.oasis-open.org/odata/odata-csdl-xml/v4.01/os/odata-csdl-xml-v4.01-os.html) — области имён entity set и navigation property (`odata-v4.md`)

**Статический анализ и инструменты**

- [SAP/code-pal-for-abap](https://github.com/SAP/code-pal-for-abap) — проверки Clean ABAP в SCI/ATC
- [SAP/abap-cleaner](https://github.com/SAP/abap-cleaner) — правила очистки в ADT (100+ проверок); источник правил цепочек, устаревших операторов и форматирования в `style.md`/`data.md`/`classes.md`
- [larshp/abapOpenChecks](https://github.com/larshp/abapOpenChecks) — открытые проверки SCI/ATC (7.40 SP02+)
- [abaplint/abaplint](https://github.com/abaplint/abaplint) · [rules.abaplint.org](https://rules.abaplint.org) — линтер для репозиториев abapGit
- [abapGit/abapGit](https://github.com/abapGit/abapGit) — Git-клиент для ABAP; основа правил локального редактирования (`reference/local-editing.md`) и abapGit-сериализации, которую читают abaplint/SonarQube в CI

**Обучающие материалы**

- [SAP-samples/abap-oo-basics](https://github.com/SAP-samples/abap-oo-basics) — основы ООП
- [SAP-samples/abap-cheat-sheets](https://github.com/SAP-samples/abap-cheat-sheets) — синтаксис ABAP кратко, с исполняемыми демо-примерами
- [SchwarzIT/abap_oo_patterns](https://github.com/SchwarzIT/abap_oo_patterns) — паттерны проектирования ООП
- [ilyakaznacheev/abap-best-practice](https://github.com/ilyakaznacheev/abap-best-practice) — список общих принципов чистого ABAP
- [dotabap.org](https://dotabap.org) — каталог open-source проектов ABAP

## Вклад

Вклад приветствуется — как сообщать о проблемах и открывать PR, см. [CONTRIBUTING.md](CONTRIBUTING.md).

## Лицензия

[MIT](LICENSE)