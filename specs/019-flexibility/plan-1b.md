# План шага 1b: S0 в живом графе (019 §3.4)

Статус: **редакция 2** после ревью (2026-12-04), на вычитку владельцу. Решение владельца от 2026-12-04: сначала PR
**1b-0** («воронка», поведение не меняется), потом PR **1b** («переключение»). Ответы на ревью — раздел 9.

## 0. Почему два шага

Версию машины в легаси пишут 22 функции в 13 файлах (список — раздел 1). В режиме `LIVE` моста
(`core/adapters/legacy/cases.py`) любая такая запись при следующей загрузке даёт `ContractError`: проекция
расходится с `Case`. Значит, S0 включается только тогда, когда **все** эти места перестанут писать версию.

## 1. Шаг 1b-0 — воронка (PR #213)

`chat/domain/case/version_writes.py` — единственный писатель `resolution` / `variant_id` легаси-машины (рядом
`label`, `alternatives`), в виде названных намерений. Поведение не меняется. Все места вызова:

| Файл | Функция | Намерения |
|---|---|---|
| `identification/assessment.py` | `auto_resolve` | `take` |
| `identification/revalidation.py` | `drop_wrong_variant`, `revalidate_level`, `revalidate` | `drop` |
| `identification/revalidation.py` | `split_by_gearbox` | `drop`, `pick` |
| `identification/stages/verify_proposal.py` | `verify_proposal` | `drop` |
| `identification/strategies/catalogue_rows.py` | `_take` | `take`, `propose_found` |
| `identification/strategies/open_world.py` | `_resolve` | `drop`, `propose_found` |
| `identification/strategies/open_world.py` | `_instead_of_rejected` | `drop` |
| `identification/strategies/sourced_versions.py` | `identify` | `propose_found` |
| `interpretation/stages/understood.py` | `pending_answered` | `confirm_proposed`, `drop` |
| `report/blocks/intake_card.py` | `_car_edit` | `propose`, `drop` |
| `dialog/nodes/confirm.py` | `prepare_variants` | `propose`, `unknown_model` |
| `dialog/nodes/confirm.py` | `apply_variants` | `drop` |
| `dialog/nodes/confirm.py` | `_confirm_proposed` | `confirm_proposed` |
| `dialog/nodes/confirm.py` | `_pick_option` | `replace` |
| `dialog/nodes/confirm.py` | `_card_confirmed` | `confirm_card` |
| `domain/case/delta.py` | `_forget_variant` | `forget` |
| `domain/case/rejections.py` | `_take_off` | `forget` |
| `domain/intake/pick.py` | `apply_choice` | `pick`, `drop` |
| `domain/intake/pick.py` | `_apply_level`, `_choose_for_user` | `drop` |

(пути под `backend/src/automind/chat/application/services/`, кроме `dialog/…` и `domain/…` под `chat/`.)

**AST-проверка** (`tests/unit/chat/domain/case/test_version_writes.py`) по всему `src/automind`: вне воронки и
проекции моста ловит `x.resolution = …` (и в кортеже), `x["resolution"] = …` (словарь, `__dict__`),
`setattr` / `__setattr__`, `CaseCar(resolution=…)`, `replace(x, resolution=…)`,
`model_copy(update={"resolution": …})`; то же для `variant_id`. Тест-проба показывает каждую форму.
`label` и `alternatives` проверка не охраняет: проекция сверяет только `(resolution, variant_id)`
(`core_projection.differences`), так что в `LIVE` их запись `ContractError` не даёт; пишутся они тоже воронкой.

## 2. Каждое намерение → что встанет на его место в 1b

| Намерение (кто вызывает) | В 1b | Поведение |
|---|---|---|
| `propose` (`prepare_variants`) | `Case.propose_versions` в куске `versions` | то же; карточка — `Card` ядра |
| `propose` (чип версии на intake, `_car_edit`) | факт `stated = version` → строка `named-version` → `propose` (3b) | то же: `PROPOSED` |
| `propose_found` (лестница) | лестница версию **не пишет** (D20): найденная строка — в памяти лестницы с ключом отпечатка (3g); `LegacyCatalogue` отдаёт её как `Found` без второго вызова LLM; решает `version_decision` | новая + одна строка каталога → `auto_accept` (как `AUTO_OK`); резолвер → `outside-catalogue` → `propose` (как `PROPOSED`) |
| `propose_found` после выбора за человека в лестнице (`chosen_for_me`) | факт `stated = delegated` → вердикт `confirm`, основание `ASSUMED` (3b) | то же: `CONFIRMED` |
| `take` (`auto_resolve`, `catalogue_rows`) | строка `only-fit` → `AutoMatched` | то же |
| `confirm_proposed` (кнопки карточки версий) | `ConfirmAll` / `PickVariant` в `apply_variants` ядра | то же |
| `confirm_proposed` / `drop` (набранное «да» / «выбери за меня» / «нет» на карточке, `pending_answered`) | вход `typed` куска (3a) | то же |
| `confirm_card` (`_card_confirmed`, «да» на intake) | `ConfirmCars` → `Case.confirm_cars()` (3c) | то же |
| `pick` (`apply_choice`: вариант в вопросе лестницы) | факт `stated = picked` → вердикт `confirm`, основание `STATED` (3b) | то же: `CONFIRMED` |
| `pick` / `drop` (`split_by_gearbox`) | D21: коробка и привод — в `CarIdentity.named`; переопознаётся, только если текущая версия им противоречит (3f) | версия находится поиском, а не подставляется кодом; согласующаяся коробка ничего не сбрасывает |
| `replace` (`_pick_option`) | `PickVariant` | то же |
| `unknown_model` (`prepare_variants`) | вердикт `ask_model` → `UnknownModel` | то же |
| `drop` / `forget` (смена машины: правка, «не эта», чип поля, смена модели) | `CarIdentity.resets` → `Case.sync_cars` (3f) | то же |
| `drop` (выбор за человека в лестнице, `_choose_for_user`) | названное стирается → отпечаток меняется → `sync_cars` + `stated = delegated` | то же |
| `drop` («пропустить» на карточке, `apply_variants`) | `Skip` → состояние `declined` в `Case`, ход кончается фразой `variants_skipped` (3d) | этот ход — то же; следующий — отличие (3d) |
| `drop` (`verify_proposal`: противоречие со сказанным) | для кандидата лестницы — как сейчас (вопрос CHOICES); для уже стоящей версии — правило 3f; противоречащие строки каталог отдаёт как отвергнутые (3h) | то же |
| `drop` (`revalidate`: поколение новой машины снято с продажи) | **регрессия принята (D23)** до S1, метрика `automind_core_offsale_kept_total`, порог 5 % новых машин в неделю | версия остаётся |
| `drop` (`revalidate_level`: уровень комплектации сравнения) | **регрессия принята** до S3, метрика `automind_core_level_kept_total` (3e) | версия остаётся |
| `drop` (`drop_wrong_variant`: версия другой модели, старые данные) | не нужно: смена модели — `resets`; на стенде старых данных нет (ADR-049) | удаляется |

Два разных события «выбери …» названы по-разному: **выбор за человека в лестнице** (`_choose_for_user`: личность
не установилась, названное стирается, найденное берётся) и **«выбери за меня» на карточке версий**
(`ConfirmAll(chosen_for_me)`).

## 3. Решения, которые нужны до 1b

Отмечено, что защищено (→ патч владельца) и что нет.

**3a. Набранный ответ на открытую карточку** — принято ревью «да, с привязкой». Интерпретатор только **называет**
ответ (`confirm_yes`, `choose_for_me`, `confirm_no`). Шов легаси → доска пишет `versions_typed` =
`{question, answer}`, где `question` — id вопроса, открытого в `Case`, **когда интерпретатор читал сообщение**.
Кусок принимает его вторым входом `typed` → узел `apply_typed` → `Case.answer_versions(question, …)` с
`ConfirmAll` / `ConfirmAll(chosen_for_me)` / `Skip`. Свойства:
- **«да, но дизель»**: правка меняет отпечаток → `sync_cars` закрывает вопрос → `question` устарел →
  `AnswerIgnored` → новая карточка по новой машине. «Да» её не подтверждает;
- **«да» без открытой карточки** → `AnswerIgnored`;
- **читается один раз**: секцию пишет шов (кусок с одним STEP) непосредственно перед входом `typed`, и вход
  `typed` достижим только через него, это проверяет сборка. Каждый `apply_typed` читает свежую запись, и в том
  же ходе её же второй раз не применить: вопрос после ответа закрыт → `AnswerIgnored`;
- **никогда не `REREAD`**: набранный ответ — всегда `ConfirmAll` / `Skip`, не `FreeText`; маршрут `apply_typed`
  ведёт только в `ASSESS` (в том числе `AnswerIgnored`), выхода `REREAD` у него нет.
Патч владельца: `routes.py` (вход `typed`, маршрут), `nodes.py` (`apply_typed`), секция в `app/board.py`.

**3b. Названное точно: факт `stated`** — принято «да, после ответов». Факт `VersionFacts.stated ∈ {none, version,
picked, delegated}` — что человек сказал о версии сверх признаков:
- `version` — назвал конкретную строку каталога (чип версии на intake, набранный id) → строка `named-version` →
  **`propose`** (как сейчас `PROPOSED`; intake-карточка спросит);
- `picked` — выбрал из вариантов, которые предложила лестница → новый вердикт **`confirm`**, основание `STATED`
  → `Confirmed` → проекция `CONFIRMED` (как сейчас);
- `delegated` — выбор за человека в лестнице → `confirm`, основание `ASSUMED` → `CONFIRMED` (как сейчас);
- `none` — всё как сегодня.
Остальные клетки: `stated ≠ none` бывает только при `lookup = found`, `candidates = 1`, `lead = single` — адаптер
ставит `stated` по тому, нашлась ли названная строка. Если строки нет (удалена), `stated = none` и идёт обычный
поиск по остальным признакам. Модель фактов это запрещает (C4), в сетку такие точки не входят. **Версии не из
каталога** тоже имеют id строки: резолвер и `sourced_versions` пишут версию в каталог (`upsert_variant`) до
того, как её назвать. Патч владельца: `decisions.py` (факт, вердикт), `versioning.py` (`confirm` → `Confirmed`),
`version_decision.json` (строки `picked`, `delegated`, `named-version`, golden, сетка).
**Если «нет»**: выбор в лестнице станет обычным поиском → у б/у лишняя карточка после выбора (регрессия).

**3c. «Да» на intake → `ConfirmCars`** — принято. Use case `ConfirmCars` и узел `confirm_cars` (кусок с одним STEP,
вход `confirm`, выход `ASSESS`); легаси `apply_intake` выходит в него швом. Патч владельца (фича).
**Если «нет»**: запасного варианта нет. «Да» на intake должно подтверждать версии, а легаси-писатель в `LIVE`
запрещён, поэтому без 3c S0 не включается.

**3d. «Пропустить»** — ревью: «где хранится Skip между ходами». Хранится **в `Case`**: `Skip` переводит
предложенные версии в `Unresolved(declined=True)`. Новая строка `version_decision` `declined`
(`state = unresolved ∧ declined`) → `keep`. Флаг живёт, пока машина та же: любое `resets` (смена отпечатка)
даёт свежий `Unresolved()`. Ход после «пропустить» кончается легаси-фразой `variants_skipped` («напишите, какая
именно…»): выход `END` для `VersionsSkipped`.
**Как сейчас в легаси** (по коду, не по тесту): `skip` ставит `UNRESOLVED`, `car.identify` не трогает. На
следующем ходе б/у или неоднозначная машина снова получает ту же карточку (`needs_confirmation`), а новую
однозначную `auto_resolve` молча берёт.
**Отличие 1b** (в список намеренных отличий): после «пропустить» карточка не возвращается, пока человек не
назовёт что-то новое о машине (поколение, год, двигатель, коробку). Ровно это обещает фраза.
Патч владельца: `version.py` (`declined`), `decisions.py` (факт), таблица, `routes.py` (`VersionsSkipped` → `END`).

**Защита от петли в одном ходе** (не про Skip): вердикты без карточки (`ask_generation`, `keep`) оставляют
машину `Unresolved`, и политика могла бы звать кусок снова и снова. Поле хода `TurnState.versions_done` — множество
**ключей опознания** `(машина, отпечаток CarIdentity, ключ памяти лестницы)`, через которые кусок уже прошёл в этом
ходе. Политика не зовёт кусок для машины, чей текущий ключ уже там. Правка в том же ходе меняет отпечаток →
вторая карточка откроется. Лестница, нашедшая версию позже в том же ходе, меняет ключ памяти → новый проход.
Не защищено (легаси-политика + шов).

**3e. Уровень комплектации** — принято «да, со счётчиком»: метрика `automind_core_level_kept_total` (версия
новой машины, найденная на другом уровне, чем уровень сравнения). Порог — как D23 (5 % новых машин в неделю),
после него — уровень как факт дела отдельным PR.

**3f. D21: смена названного переопознаёт, только если версия ей противоречит** (новое, из ревью п. 3). Смена
марки, модели, «новая ↔ б/у» и отказов по-прежнему переопознаёт всегда. Смена названного (поколение, двигатель,
комплектация, коробка, привод, **год**) у машины с версией (`Proposed`, `AutoMatched`, `Confirmed`) переопознаёт
её, только если каталог говорит, что версия противоречит новому названному. Иначе версия остаётся, а названное
обновляется. Суждение каталога передаётся в домен как аргумент (`Case.sync_cars(identities, contradicted)`, как
`lookups` в `propose_versions`). Считает его мост легаси сверкой `verify(row, car)`. У машины без версии любая смена
названного — новый поиск (и сброс `declined`). **Год входит в `CarIdentity`**: `verify_proposal` сверяет MAKE, MODEL,
GENERATION, **YEAR**, ENGINE, а года в `named` сейчас нет. Без этого противоречие по году стало бы тихой
регрессией. Не защищено (`car.py`, `case.py`, `syncing.py`, мост).
*Сделано (019-1b-cutover):* аргумент обращён — `Case.sync_cars(identities, agrees)`, ключи машин, чью версию каталог
признал согласной с новым названным. Без суждения (пустое множество) переопознаётся, как раньше. Суждение моста —
`adapters/legacy/agreeing.py`: `verify` + коробка + привод (`fitting.fits`). Смена комплектации или названной версии
не судится (каталогу нечем сверить) и переопознаёт всегда. `CarIdentity.resets` — другая машина,
`CarIdentity.renames` — смена названного (с годом; предположенный год не назван).
**Отличие** (в список): «автомат» после подтверждённой версии-автомата карточку больше не открывает.

**3g. Память лестницы — не теневое поле версии** (из ревью п. 5). Найденное лестницей хранится как
`car.ladder.found = {key, variant_id}`, где `key` — ключ опознания, при котором её нашли (`settle.key_of`).
`LegacyCatalogue` берёт её, только если `key` равен текущему. Найденное для старой машины у новой не всплывёт, и
стирать при `resets` ничего не нужно. Выбор по 3b идёт в `CarIdentity` (`stated`), не в память лестницы, поэтому
сброс его не стирает. AST-проверка 1b-0 расширяется: `ladder.found` пишет только лестница (`settle.py`).

**3h. Отфильтрованное ≠ не найденное** (из ревью п. 2). Строки, которые противоречат сказанному (`verify`), каталог
убирает так же, как отвергнутые. Если не осталось ни одной, `lookup = all_rejected` → `keep`, а не
`not_found` / `outside-catalogue`. Вопрос с вариантами (CHOICES) задаёт лестница: она сверяет своего кандидата
до передачи и отвечает `CHOICES` (этап INTAKE идёт раньше CONFIRM).

## 4. Что ещё входит в 1b (решено)

- **Политика**: правило `Variants` (`needs_confirmation`) удаляется. Новое зовёт кусок `versions` для машин, чьё
  состояние в `Case` (через проекцию) `UNRESOLVED` или `PROPOSED`, кроме ключей из `versions_done` (3d).
- **Швы** (`core/adapters/legacy/seams.py`): легаси → `action`, легаси → `versions_typed`; выходы `ASSESS` → `assess`,
  `REREAD` → `interpret`, `END` → конец хода (с фразой для `VersionsSkipped`); доска → `versions_done`.
- **Зависимости на ход**: прокси `CaseRepository` / `VersionCatalogue` через `TurnContext` из runtime LangGraph.
- **Карточка**: `Card` → `confirm_request` клиента, тексты по ключам из `locales/{ru,en,es}.yaml`. Ответ клиента →
  `UserAnswer` через `replies.reply`. Фронт не меняется.
- **Удаляются**: легаси `prepare_variants` / `apply_variants` / `wait_variants`, `needs_confirmation`, `SHADOW` и
  его метрика, `version_writes.py`, перепроверки `revalidation` (кроме ушедшего в D21), `drop_wrong_variant`.
  AST-проверка остаётся: поля версии пишет только проекция моста.

## 5. Тесты 1b

Сквозные на LangGraph с checkpoint (Postgres-checkpointer, как на стенде):
1. Карточка → набранная правка в том же ходе → вторая карточка → подтверждение кнопкой.
2. «Пропустить» → фраза; **следующий ход** без нового о машине → карточки нет; ход с годом → новая карточка.
3. Подтверждённая версия-автомат → «автомат» → версия остаётся; → «механика» → переопознание (3f).
4. Подтверждённая версия → противоречие по году → переопознание (3f, год в `CarIdentity`).
5. Выбор варианта в вопросе лестницы → `CONFIRMED` без карточки (3b `picked`); чип версии на intake →
   `PROPOSED` → intake-карточка (3b `version`).
6. «да, но дизель» набранным текстом → «да» не подтверждает, новая карточка (3a); «да» без карточки — ничего.
7. Новая однозначная машина → без вопроса; б/у с явным победителем → карточка.
8. «Да» на intake → `Confirmed` в `Case`, проекция `CONFIRMED`, в `LIVE` нет `ContractError`.
9. Петля: `ask_generation` в одном ходе → кусок один раз (`versions_done`).
10. Найденное лестницей для старой машины не всплывает у новой (3g).

## 6. Сверка поведения

- **Записанные диалоги, бесплатно**: golden-кассеты (`tests/golden`, режим replay — ответы модели записаны) —
  прогон до и после; каждое расхождение — в списке намеренных отличий или ошибка.
- **Чаты стенда**: кассеты из реальных чатов владельца записываются один раз в live-режиме (платно — «да» на
  запись) и прогоняются так же.
- Список намеренных отличий PR: 3d (следующий ход после «пропустить»), 3e, 3f («автомат» не сбрасывает),
  D23, удалённый `drop_wrong_variant`.

## 7. Откат 1b

`git revert` PR → redeploy. Checkpoint стенда сбрасывается ещё раз (форма состояния возвращается). Дела
переживают откат без восстановления: в `LIVE` проекция держит легаси-поля в согласии с `case_v2`, легаси читает их
как раньше. Теряется только то, чего легаси не знает (`declined`, `stated`): безвредно. Бэкап перед выкаткой —
только на случай порчи данных (`scripts/deploy.sh restore`).

## 8. Порядок

1. PR 1b-0 (#213): воронка + этот план.
2. Патч владельца (3a, 3b, 3c, 3d): вход `typed` и `apply_typed`; `ConfirmCars`; факт `stated`, вердикт `confirm`,
   `declined`; строки `picked`, `delegated`, `named-version`, `declined`; `VersionsSkipped` → `END`; golden и сетка.
3. PR 1b: всё остальное (разделы 2–6) одним PR.

## 9. Ответы на ревью (редакция 1 → 2)

| Пункт ревью | Ответ |
|---|---|
| 1. Skip не записан между ходами; ключ флага; порядок | Skip — `declined` в `Case` до смены машины (3d). Флаг хода — по ключу опознания с отпечатком и памятью лестницы. Легаси сейчас на следующем ходе тоже открывает карточку заново (б/у / неоднозначная) — по коду |
| 2. Фильтр только при поиске; список проверок `verify_proposal`; «нет строк» vs «отфильтрованы» | Проверки: MAKE, MODEL, GENERATION, YEAR, ENGINE. Всё входит в `CarIdentity`, если добавить год (3f). Уже стоящая версия сверяется при смене названного (3f). Отфильтрованное → `all_rejected` → `keep`, вопрос задаёт лестница (3h) |
| 3. D21 сбрасывает согласующуюся версию | Правило «только при противоречии» (3f), в списке отличий |
| 4. 3b меняет чип; проекция `STATED`; id не из каталога; другие клетки | Чип → `stated = version` → `propose` (как сейчас). Выбор → вердикт `confirm` → `Confirmed` → `CONFIRMED`. id есть всегда (`upsert_variant`). Другие клетки запрещены моделью фактов (3b) |
| 5. `car.ladder.found` — теневое поле | С ключом опознания, берётся только при совпадении, пишет только лестница, AST (3g) |
| 6. 3a привязать к карточке | id вопроса, один раз, три случая и без `REREAD` (3a) |
| 13 мест → файл:функция | Раздел 1: 22 функции в 13 файлах |
| AST не ловит `replace`, конструктор, `model_copy`, `__dict__`, ключ словаря; `label` / `alternatives` | Расширено в #213 (проба на каждую форму). `label` / `alternatives` проекция не сверяет (раздел 1) |
| «Выбери сам» в двух строках | Два события названы по-разному (раздел 2) |
| Нет запасного варианта для 3b и 3c | Написано в 3b и 3c |
| 3e не измерено | Метрика `automind_core_level_kept_total` |
| Сверка — на чём | Golden-кассеты до и после + кассеты чатов стенда (раздел 6) |
| Откат | Раздел 7 |
| Не хватает сценариев | Раздел 5, сценарии 2–6 |
