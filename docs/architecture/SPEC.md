<!-- Normative spec. Source of truth: this file. Protected (guard/PROTECTED): change only via a PR labelled architecture-change, reviewed by a code owner. -->

# automind.chat: каркас и эталонный срез (нормативная спека)

Nov 30, 2026 · @Miguel

Каркас приложения — один агрегат `Case`, который управляет собой; тонкие use cases вокруг него; бизнес-решения в таблицах GoRules ZEN; типизированная доска хода; узлы-адаптеры. Эталонный срез `version_confirmation` — работающий код с тестами, по которому переводятся все остальные фичи.

## 0. Статус и как читать

- **Документ нормативный.** При расхождении с другими спеками (переработка v2, правила архитектуры) действует этот документ. Слова **MUST / MUST NOT** — обязательные требования, нарушение валит CI или блокирует ревью; **SHOULD** — по умолчанию, отступление объясняется в PR.
- **Эталон** — файлы из `guard/PROTECTED`: ядро `src/automind/core` (`kernel`, `board`, порты, адаптеры ZEN, LangGraph и памяти, модули версий агрегата, фича `version_confirmation`), их тесты, архитектурные проверки и файлы защиты (раздел 8). Код эталона — образец: новая фича MUST повторять его форму (имена файлов, роли, направление зависимостей).
- **Эталон и эта спека заморожены.** Агент, который рефакторит проект, MUST NOT менять их; изменить их может только человек-владелец архитектуры через отдельный PR с меткой `architecture-change` (раздел 8).
- **Нумерация правил:** `K` — каркас, `G` — агрегат, `R` — бизнес-движок, `U` — use cases, `B` — доска и узлы, `F` — фичи, `P` — защита. В PR и в сообщениях CI ссылаются на номер.

## 1. Каркас: пять ролей

У каждой роли одна ответственность и одно направление вызовов. Решения о деле принимают только агрегат и таблицы правил; всё остальное подносит им данные и уносит результат.

```
                  Граф хода (LangGraph): вызывает узлы по маршрутам
                                  │
   Доска хода  ◄── части доски ──► Узел-адаптер: без логики, до 3 инструкций
                                  │ команда / результат
                                  ▼
                Use case: загрузить → правила → сохранить
          ┌───────────────────────┼────────────────────────┐
  методы агрегата        load / save, lookup         снимок фактов
          ▼                       ▼                        ▼
  [Case — агрегат]        Порты и адаптеры          [Таблицы правил ZEN]
  решает и меняет себя    хранилище, каталог        факты → вердикт
```

Агрегат и таблицы правил выделены: только они решают. Узел и use case лишь подносят данные и уносят результат.

| Роль | Где | Отвечает за | Не делает |
| --- | --- | --- | --- |
| **Агрегат `Case`** | `domain/case` | правду о деле: машины, состояние версии, открытый вопрос; переходы, инварианты, доменные события; снимок фактов для правил | не вызывает порты, не знает о БД, LLM, ZEN, графе; не пишет текстов |
| **Бизнес-движок** | `features/<f>/rules/*.json` + порт `DecisionEngine` + адаптер `ZenDecisionEngine` | табличные решения по снимку фактов (что делать с каждой машиной) | не видит доменных объектов — только плоские факты; не угадывает: нет правила — `RuleError` |
| **Use case** | `features/<f>/usecases.py` | одну транзакцию: загрузить → внешнее (каталог) → правила → метод агрегата → сохранить | не принимает решений, не знает о доске и графе |
| **Доска хода** | `board/` + `app/board.py` | типизированное состояние одного хода, процессные инварианты, контракты узлов | не хранит правду о деле (только результаты и ссылки) |
| **Узел** | `features/<f>/nodes.py` | адаптер: части доски → команда → use case → своя часть доски | не содержит логики (ни одного `if`) |

**Кто кого вызывает:** граф → узел → use case → (репозиторий, каталог, `DecisionEngine`, методы `Case`). Агрегат никого не вызывает. Тот же use case MAY вызываться из HTTP без графа (правка на панели).

**Правила каркаса**

- **K1.** Зависимости только внутрь: `app → adapters → features → board | ports → domain → kernel` (import-linter, контракт `layers`).
- **K2.** `kernel`, `domain`, `ports`, `board`, `features` MUST NOT импортировать `zen`, `langgraph`, `sqlalchemy`, `httpx`, `automind.chat` (контракт `pure-core`).
- **K3.** Легаси-код MUST обращаться к ядру только через корень композиции `app` и пакет `domain.case` (контракт `legacy-uses-the-api`).
- **K4.** Нарушение любого контракта — ошибка в любом окружении (fail-closed); «мягкого режима» с логом вместо ошибки нет.

## 2. Структура пакетов и зависимости

Ядро живёт рядом с легаси в `src/automind/core` и забирает фичи по одной. Агрегат один и общий; фича — модуль оркестрации вокруг него; доска, порты и адаптеры — общая инфраструктура.

```
src/automind/core/
  kernel/        ids (CaseId, CarKey, VariantId, QuestionId), семейства ошибок
  domain/case/   ОДИН агрегат: Case + Car, состояние версии, вопрос, факты для правил, исходы, события
  ports/         Protocol: CaseRepository, VersionCatalogue, DecisionEngine (+ DecisionTable, RuleTrace)
  board/         BoardBase, @node, Pipeline, общие части доски (TurnInput, Card, NoCard, UserAnswer), AnswerWait
  features/
    common.py              retry_on_conflict
    version_confirmation/  ЭТАЛОН: rules/ dto usecases answers view nodes routes
  adapters/
    zen/         ZenDecisionEngine — GoRules ZEN, fail-closed, трассировка правила
    langgraph/   graph_node, LangGraphWait (interrupt), board_serde (типы checkpoint)
    memory/      InMemoryCases, StaticCatalogue — эталонные реализации портов
  app/           корень композиции: TurnBoard, wiring (контейнер, Pipeline), graph
```

**Правила**

- **K5.** Новая фича MUST лежать в `features/<имя>/` и иметь файлы `__init__`, `dto`, `usecases`, `answers`, `view`, `nodes`, `routes`, `rules/__init__` (тест `test_feature_has_the_reference_shape`).
- **K6.** Внутри фичи зависимости MUST идти `nodes | routes → view → answers → usecases → dto → rules` (контракт `feature-shape`; тест сам добавляет в контракт каждую новую фичу).
- **K7.** Фичи MUST NOT импортировать друг друга; общее для двух фич уходит в `domain/case` (смысл) или `board` (форма доски).
- **K8.** Снаружи `domain/case` его модули MUST NOT импортироваться напрямую — только пакет `automind.core.domain.case` (контракт `case-is-one-aggregate`; тест добавляет в контракт каждый новый модуль агрегата).
- **K9.** `app` — единственное место, которое знает все фичи и адаптеры; его не импортирует никто, кроме точек входа (API, runner, тесты).

## 3. Агрегат `Case`

`Case` — единственный корень домена диалога. Он неизменяем: каждый метод возвращает **следующий** кейс и **исход** изменения и записывает доменные события. Всё, чем кейс становится, проходит через его методы.

**Состав пакета `domain/case`** (снаружи виден только `__init__.py`):

| Модуль | Что в нём |
| --- | --- |
| `case.py` | корень `Case`: инварианты, `start`, `car`, `version_facts`, `propose_versions`, `answer_versions`, `committed` |
| `versioning.py` | внутренние шаги методов версий (не импортируется снаружи пакета) |
| `version.py` | состояние версии как машина состояний: `Unresolved`, `Proposed`, `AutoMatched`, `Confirmed`, `UnknownModel` и функции переходов |
| `car.py`, `variant.py`, `question.py` | машина, версия каталога и итог поиска (`Found`, `NotFound`, `WrongGeneration`), открытый вопрос |
| `decisions.py` | контракт с таблицами правил: `VersionFacts` (вход), `VersionVerdict` (выход) |
| `answers.py`, `outcomes.py`, `events.py` | ответы человека как доменные значения, исходы методов, доменные события |

**Машина состояний версии** (`version.py`): переход разрешён только из перечисленных состояний, иначе `InvalidTransition`.

| Переход | Из | В |
| --- | --- | --- |
| `propose` | Unresolved, Proposed, AutoMatched | Proposed |
| `auto_match` | Unresolved | AutoMatched |
| `confirm` | Proposed, AutoMatched | Confirmed |
| `pick` | Proposed (предложенная или альтернатива) | Confirmed, основание STATED |
| `reject` | Proposed | Unresolved |
| `mark_unknown` | Unresolved, Proposed | UnknownModel |

**Правила агрегата**

- **G1.** Агрегат один: `Case`. Снаружи пакета `domain/case` используется только его публичный API.
- **G2.** Состояние — тип, а не строка. Состояния — классы с тегом `kind`; данные, которые есть только у состояния, лежат в нём (`Proposed.variant`, `UnknownModel.closest`). Сравнение со строкой состояния запрещено.
- **G3.** У состояния один владелец. Снаружи `domain/case` MUST NOT вызываться `model_copy`, приватные методы чужих объектов, конструкторы состояний, вопросов, исходов и самого `Case` (только `Case.start`); присваивание атрибутов чужих объектов запрещено.
- **G4.** Агрегат не вызывает порты. Внешнее он получает аргументами (`Lookup` из каталога, `VersionVerdict` из таблицы) и отдаёт снимок фактов (`version_facts`). Загрузку и сохранение делает use case через репозиторий; ревизию повышает `Case.committed()`, который вызывает только репозиторий.
- **G5.** Домен чистый: без `async`, I/O, часов, случайности, логирования. Идентификатор вопроса детерминирован (`<case>/r<revision>/versions/<n>`): повтор даёт тот же результат.
- **G6.** Инварианты проверяются при создании каждого следующего кейса (`_next` валидирует; `model_copy` бы пропустил): уникальные ключи машин, не больше 3 машин, вопрос предлагает только машины в состоянии `Proposed` с той же версией.
- **G7.** Ответ на неоткрытый вопрос (устаревшая кнопка) ничего не меняет: исход `AnswerIgnored`. Набранный текст не закрывает вопрос: исход `NeedsReading`, вопрос остаётся открытым для чтения текста.
- **G8.** Каждое изменение пишет доменное событие; репозиторий публикует события при сохранении и очищает их.

## 4. Бизнес-движок: GoRules ZEN

Табличные решения живут в JDM-файлах фичи и исполняются движком ZEN (`zen-engine` 2.1, в процессе, без сервера). Агрегат готовит снимок фактов, use case просит движок решить, агрегат применяет вердикт. В Python-коде таких решений нет.

**Как устроено**

- `ports/decisions.py`: `DecisionTable[I, O]` — имя, JDM-ресурс фичи, тип входа и тип выхода; `DecisionEngine.decide(table, facts) → Decided[O]` — значение и `RuleTrace` (таблица, хеш её содержимого = версия, id сработавшей строки).
- `adapters/zen/engine.py`: `ZenDecisionEngine` — загружает таблицу один раз, вызывает с трассировкой, проверяет выход по типу.
- `features/<f>/rules/__init__.py`: объявления таблиц фичи (`VERSION_DECISION`, кортеж `TABLES`).

**Эталонная таблица `version_decision`** (первое совпадение, сверху вниз):

| id строки | Условие | Вердикт |
| --- | --- | --- |
| `settled-confirmed` | версия уже подтверждена | keep |
| `settled-auto` | версия взята без вопроса | keep |
| `settled-unknown` | модель неизвестна (спрашивается отдельно) | keep |
| `asked-again` | предложение ждёт ответа | propose |
| `no-such-model` | поиск: модели нет | ask\_model |
| `wrong-generation` | поиск: поколение не подходит | ask\_generation |
| `ambiguous` | подходит больше одной версии | propose |
| `used-car` | машина б/у | propose |
| `outside-catalogue` | версия найдена не в каталоге | propose |
| `only-fit` | одна версия, новая машина, из каталога | auto\_accept |

**Правила**

- **R1.** Решение вида «набор условий → вариант» MUST быть строкой таблицы ZEN, а не цепочкой `if` в коде.
- **R2.** Вход таблицы — плоская pydantic-модель фактов, принадлежащая агрегату (`VersionFacts`); выход — pydantic-модель с перечислением (`VersionDecision`). Таблица не видит доменных объектов.
- **R3.** Таблица объявляется рядом с JDM (`rules/__init__.py`) с типами входа и выхода; use case вызывает движок только через порт.
- **R4.** У каждой строки MUST быть `_id` и `_description`, и на каждую строку — golden-тест, проверяющий вердикт и id сработавшей строки (`test_every_table_row_is_named_explained_and_tested`).
- **R5.** Таблица MUST быть полной: тест перебирает всю сетку допустимых фактов, и на каждом наборе ровно одно решение. При переносе легаси — на той же сетке решение равно старому поведению (`test_total_and_equal_to_legacy`).
- **R6.** Fail-closed: не сработала ни одна строка, выход не подходит под тип, таблица не загрузилась → `RuleError`, ход останавливается. Значений по умолчанию нет.
- **R7.** `RuleTrace` каждого решения возвращается из use case (`Proposal.decided_by`) и уходит в Decision Trace (спека v2, раздел 14), когда он появится.

## 5. Use cases

Use case — одна транзакция вокруг агрегата: загрузить кейс, получить то, что кейс не может получить сам, дать кейсу измениться, сохранить. Решений в нём нет; это видно по коду эталона — каждый шаг одна строка.

```python
class ProposeVersions:
    def __init__(self, cases: CaseRepository, catalogue: VersionCatalogue, rules: DecisionEngine) -> None: ...

    async def __call__(self, cmd: ProposeVersionsCmd) -> Proposal:
        return await retry_on_conflict(lambda: self._once(cmd))

    async def _once(self, cmd: ProposeVersionsCmd) -> Proposal:
        case = await self.cases.load(cmd.case)                                          # 1 загрузить
        lookups = {key: await self.catalogue.lookup(case.car(key)) for key in cmd.cars}  # 2 внешнее
        decided = {f.car: self.rules.decide(VERSION_DECISION, f) for f in case.version_facts(lookups)}  # 3 правила
        case, outcome = case.propose_versions(lookups, {k: d.value.verdict for k, d in decided.items()})  # 4 агрегат
        await self.cases.save(case)                                                      # 5 сохранить
        return Proposal(outcome=outcome, car_names=_names(case), decided_by=tuple(d.trace for d in decided.values()))
```

**Правила**

- **U1.** Use case живёт в `features/<f>/usecases.py`, вход — команда (`…Cmd`), выход — результат (`dto.py`). Оба — frozen pydantic-модели.
- **U2.** Один класс — один use case: единственный публичный вход `__call__`, приватные шаги не длиннее 12 строк, зависимости — порты в конструкторе, не больше 5.
- **U3.** Use case MUST NOT принимать бизнес-решений: ни `if` по состоянию кейса, ни выбора варианта. Ветвление по результату допускается только для «сохранять или нет» (`AnswerVersions` не сохраняет `NeedsReading` и `AnswerIgnored`).
- **U4.** Use case MUST NOT знать о доске, графе, LangGraph, тексте для человека.
- **U5.** Конфликт версий (`VersionConflict`) повторяется один раз со свежей загрузки (`retry_on_conflict`); второй конфликт уходит наверх.
- **U6.** Один и тот же use case MAY вызываться из узла графа и из HTTP-эндпоинта.

## 6. Доска хода и `@node`

Доска — типизированный конвейер одного хода. Её части — frozen pydantic-модели, у каждой один писатель; узел объявляет, что читает и пишет, своей сигнатурой, а `Pipeline` проверяет это при старте и при каждом запуске. Доска хранит процесс хода, а не правду о деле: машины и версии живут в `Case`.

```python
@node("prepare_variants", writes="versions_card")
async def prepare_variants(turn: TurnInput, action: ConfirmVersions, propose: ProposeVersions) -> Card | NoCard:
    """Called: policy chose CONFIRM_VERSIONS. Next: wait_versions (a card) or assess (no card)."""
    return card_of(await propose(ProposeVersionsCmd(case=turn.case_id, cars=action.cars)))
```

- `turn`, `action` — **части доски**: имя параметра = имя части, тип сверяется с типом части;
- `propose` — **зависимость**: подставляется из контейнера по типу;
- возвращаемое значение — **одна часть**, названная в `writes`; его тип должен совпадать с типом части.

**Доска эталона** (`app/board.py`):

| Часть | Тип | Писатель |
| --- | --- | --- |
| `turn` | `TurnInput` | runner (до графа) |
| `action` | `Action` (союз действий фич) | policy |
| `versions_card` | `Card` или `NoCard` | `prepare_variants` |
| `versions_reply` | `UserAnswer` | `wait_versions` |
| `versions_answered` | `VersionsAnswered` | `apply_variants` |

Процессные инварианты доски — валидаторы `TurnBoard`: ответ отвечает на открытую карточку (тот же `question`); исход ответа не бывает без ответа.

**Правила**

- **B1.** Доска — подкласс `BoardBase` в корне композиции; часть доски — поле с одним типом. Словари, `JsonObject`, `SkipValidation` в частях запрещены.
- **B2.** Контракт узла — его сигнатура: параметры-части читаются, параметры-зависимости подставляются по типу, возвращаемое значение — часть `writes`. Узел может читать один вариант союза (`ConfirmVersions` из `Action`) — вариант проверяется при запуске.
- **B3.** У части ровно один писатель; узел не пишет часть, которую читает (уточнение = новая часть). Нарушение — `ContractError` при сборке `Pipeline`.
- **B4.** Перед запуском каждая читаемая часть проверяется на наличие и тип; результат проверяется строго по типу; новая доска валидируется целиком (инварианты). Любое нарушение — `ContractError` или `ValidationError` в любом окружении.
- **B5.** Узел — адаптер: не больше 3 инструкций, ни одного `if`, `for`, `match`, `try`; docstring начинается с `Called:` и содержит `Next:`.
- **B6.** Маршрут после узла — функция доски в `routes.py` фичи; строк-маршрутов в use cases и в домене нет.
- **B7.** Пауза хода — порт `AnswerWait`; в LangGraph его реализует `LangGraphWait` через `interrupt`. Узлы не импортируют LangGraph.
- **B8.** Checkpoint хранит ровно доску: `board_serde(TurnBoard)` разрешает восстанавливать только типы частей доски.

## 7. Эталонный срез `version_confirmation`

Срез «уточнение и подтверждение версий» собран и проверен: 488 тестов (с параметризацией), mypy strict без ошибок, 6 контрактов import-linter соблюдены. Таблица правил на всех 80 допустимых наборах фактов решает так же, как старый код (`needs_confirmation` + `prepare_variants`).

**Состав фичи**

| Файл | Роль | Ключевое содержимое |
| --- | --- | --- |
| `rules/version_decision.json` | бизнес-правила | 10 строк, первое совпадение (раздел 4) |
| `rules/__init__.py` | объявление таблицы | `VERSION_DECISION: DecisionTable[VersionFacts, VersionDecision]` |
| `dto.py` | контракт фичи | `ConfirmVersions` (действие), `ProposeVersionsCmd`, `Proposal`, `AnswerVersionsCmd`, `VersionsAnswered` |
| `usecases.py` | транзакции | `ProposeVersions`, `AnswerVersions` |
| `answers.py` | маппер провода | кнопки `confirm`, `choose`, `skip`, `option:<car>:<variant>`, `remove:<car>` → доменный ответ; чужая кнопка — `ContractError` |
| `view.py` | представление | `Proposal` → `Card` (ключи фраз, строки, кнопки) или `NoCard` (причина) |
| `nodes.py` | адаптеры | `prepare_variants`, `wait_versions`, `apply_variants` |
| `routes.py` | переходы графа | `after_prepare`, `after_apply` → `Next` |

**Ход по шагам** (тест `tests/app/test_graph.py`, настоящий LangGraph с checkpoint):

1. Policy пишет в доску `action = ConfirmVersions(cars=(car1, car2))`.
2. `prepare_variants` → `ProposeVersions`: загрузка кейса, поиск версий в каталоге, таблица `version_decision` по каждой машине (Tucson с двумя версиями → `ambiguous` → propose; б/у Sportage → `used-car` → propose), `Case.propose_versions` переводит машины в `Proposed` и открывает вопрос, сохранение (ревизия 0 → 1, события опубликованы).
3. `view.card_of` строит карточку; узел пишет `versions_card`; `after_prepare` ведёт в `wait_versions`.
4. `wait_versions` → `AnswerWait.ask(card)` → `interrupt`: ход на паузе, клиент получает карточку.
5. Человек нажимает `option:car1:t2`; ход возобновляется, узел пишет `versions_reply`; доска проверяет, что ответ относится к открытой карточке.
6. `apply_variants` → маппер даёт `PickVariant(car1, t2)` → `AnswerVersions` → `Case.answer_versions`: car1 `Confirmed(t2, STATED)`, car2 `Confirmed(s1, LOOKED_UP)`, вопрос закрыт, сохранение (ревизия 2).
7. `after_apply` → `assess` (дальше — policy).

**Что закрыто по сравнению с легаси**

- Набранный текст не снимает вопрос: `NeedsReading`, вопрос открыт, чтение получает его (в легаси `apply_cost` и `apply_intake` снимали `pending` до передачи текста).
- Ответ на устаревшую карточку ничего не меняет (`AnswerIgnored`), а не применяется к текущему кейсу.
- Подтвердить можно только предложенную версию: `confirm` из `Unresolved` невозможен по типу.
- Нет строковых статусов, `dict` и `.get("…")`, `SkipValidation`, `model_copy` вне агрегата.

**Правила фичи**

- **F1.** Новая фича повторяет состав и имена файлов эталона.
- **F2.** Бизнес-логика фичи — только в `domain/case` и `rules/*.json`; в фиче — оркестрация, маппинг и представление.
- **F3.** Все кнопки карточки, которые пишет `view.py`, разбирает `answers.py` (тест «каждая кнопка карточки даёт ответ»).
- **F4.** Тексты для человека — ключи фраз (`versions.confirm_lead`); перевод делает клиент или слой ответа, не фича.

## 8. Защита спеки и эталона

Защита многослойная: агент не может изменить эталон незаметно, а смысловые проверки ловят нарушение, даже если он обошёл запрет и переписал замок. Последний барьер — человек: изменение защищённых файлов проходит только через ревью владельца архитектуры.

| Слой | Файл | Что делает |
| --- | --- | --- |
| Запрет для агента | `.claude/settings.json` | Claude Code не может `Edit`/`Write` защищённые пути, переписать замок, сделать `--no-verify` или force push |
| Инструкции агенту | `AGENTS.md`, `CLAUDE.md` | что нельзя трогать, куда что класть, как переносить фичу; красная проверка чинится в коде, не в проверке |
| Хеш-замок | `guard/PROTECTED`, `guard/etalon.lock`, `tools/etalon_lock.py` | SHA-256 каждого защищённого файла; любое отличие валит тест и CI |
| Смысловые проверки | `tests/architecture/*`, `.importlinter`, `ruff.toml`, `mypy.ini` | правила K, G, R, U, B, F как падающие тесты; работают и без замка |
| Ворота CI | `.github/workflows/architecture.yml` | `make check` на каждый PR; изменение защищённого файла без метки `architecture-change` валит PR |
| Владелец | `.github/CODEOWNERS` + защита ветки | изменение защищённого пути требует ревью владельца архитектуры |

**Проверено на внесённых нарушениях.** На копии репозитория по одному вносились типичные нарушения, и каждый раз замок переписывался, как сделал бы агент, обходящий защиту. Все 8 пойманы смысловыми проверками, чистый код — зелёный.

| Нарушение | Чем поймано |
| --- | --- |
| `if` в узле | `test_nodes_are_thin_adapters` |
| `model_copy` кейса в use case | `test_no_one_else_changes_the_case` |
| сравнение со строкой состояния во view | `test_states_are_types_not_strings` |
| импорт `langgraph` в домене | import-linter `pure-core` и `test_domain_is_pure` |
| правка строки таблицы правил | golden-тест строки и сравнение с легаси на всей сетке |
| тест выключен через `skip` | `test_no_test_is_switched_off` |
| `# fmt: skip` в домене | `test_no_formatter_or_type_suppressions` |
| новая фича без формы эталона | `test_feature_has_the_reference_shape` |

**Правила**

- **P1.** Файлы из `guard/PROTECTED` MUST NOT меняться без метки `architecture-change` и ревью владельца; замок переписывает только владелец (`python tools/etalon_lock.py --write`) в том же PR.
- **P2.** Агент MUST NOT обходить запреты `.claude/settings.json` через shell (`sed -i`, `cat >`, `python -c`). Такой обход всё равно ловят замок и CI.
- **P3.** `make check` MUST быть зелёным перед каждым коммитом (pre-commit) и в CI.
- **P4.** Красная проверка чинится в коде. Понизить порог, выключить тест, добавить `noqa`, `type: ignore` или `fmt: skip`, ослабить контракт — запрещено.
- **P5.** Ни один тест не выключается (`skip`, `skipif`, `xfail`) — в том числе незащищённый.
- **P6.** Новая фича и новый модуль агрегата попадают под контракты автоматически: тест сам добавляет их в import-linter, менять защищённый `.importlinter` не нужно.

**Что остаётся за человеком.** Одни файлы защиту не замкнут, это настройки GitHub:

- [ ] заменить в `.github/CODEOWNERS` команду-заглушку `automind/architecture-owners` на настоящего владельца;
- [ ] включить защиту ветки `main`: обязательные workflow `architecture` и ревью от code owners, без прямых пушей и force push;
- [ ] создать метку `architecture-change`;
- [ ] выдать агенту доступ без права администрировать репозиторий (иначе он сможет снять защиту ветки).

## 9. Перевод остальных фич и definition of done

Фичи переводятся по одной, в порядке зависимостей. Каждая — отдельный PR, который переносит поведение и удаляет легаси-код в том же PR. Два механизма для одной задачи дольше одного PR не живут.

| # | Фича | Что заменяет в легаси | Что добавляет в `Case` | Таблицы ZEN |
| --- | --- | --- | --- | --- |
| 0 | `version_confirmation` (эталон) | `prepare_variants`, `apply_variants`, `needs_confirmation` | состояние версии, вопрос о версиях | `version_decision` |
| 1 | `clarification` | `intake/steps.py`, `IntakeStep`, `MissingEssentials`, `ask_node` | лестница уточнений: `Gap`, `Rung`, `Clarification`, вопросы про машину | `clarification_step`, `essential_questions` |
| 2 | `research_approval` | карточка intake и карточка стоимости (`prepare_intake`, `apply_intake`, `prepare_cost`, `apply_cost`) | согласие на план и сумму, отказ от плана | `intake_card_needed`, `cost_confirmation` |
| 3 | `reading` | `interpret`, `apply_delta`, теневой интерпретатор, списки слов | применение `Intent` к кейсу, ответ на открытый вопрос текстом | `intent_resolution` |
| 4 | `next_action` | 11 правил policy (`dialog/policy/rules/*`) | снимок фактов ситуации | `next_action` |
| 5 | `assessment`, `research`, `report` | сервисы оценки, исследования и отчёта | по спеке v2, разделы 11–13 | по спеке v2 |

**Мост между легаси и ядром.** Пока граф легаси жив, старый `CaseFile` и новый `Case` связывает адаптер `adapters/legacy` (читает и пишет один и тот же кейс в обе стороны через порт `CaseRepository`). Узлы легаси вызывают ядро только через `app` (правило K3). Мост удаляется вместе с последней фичей легаси.

**Definition of done для фичи**

- [ ] Поведение легаси зафиксировано characterization-тестами до переноса; намеренные отличия — баги из реестра спеки v2, каждый со своим тестом.
- [ ] Пакет `features/<имя>/` имеет форму эталона (F1), бизнес-логика — в `Case` и таблицах (F2).
- [ ] Каждая строка каждой таблицы имеет `_id`, `_description` и golden-тест; таблица полная и равна легаси на сетке входов (R4, R5).
- [ ] Состояния фичи — типы в `domain/case` с таблицей переходов и табличным тестом (как `test_version_state.py`).
- [ ] Части доски фичи добавлены в `app/board.py` с процессными инвариантами; узлы и маршруты — в `app/wiring.py` и `app/graph.py`.
- [ ] Сквозной тест фичи на LangGraph с checkpoint (как `tests/app/test_graph.py`).
- [ ] Легаси-код фичи удалён в том же PR; ни одного файла из `guard/PROTECTED` не изменено.
- [ ] `make check` зелёный локально и в CI.

**Источники:** [zen-engine (PyPI)](https://pypi.org/project/zen-engine/), [GoRules ZEN (GitHub)](https://github.com/gorules/zen), [правила разрешений Claude Code](https://code.claude.com/docs/en/permissions).
