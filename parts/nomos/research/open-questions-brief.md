# Брифинг: открытые вопросы проекта (кроме отбора ячеек)

Второй документ для исследовательских агентов. Первый — [`cell-selection-brief.md`](cell-selection-brief.md) —
про то, **какие ячейки нужны**. Этот — про всё остальное, где модель сейчас держится на догадках:
легитимность, коллизии, условия, компетенция, эффект, масштаб, плюрализм, время, критика.

Правила те же: полный текст, цитата, формат строк для `library/sources.jsonl`. Отличие — в каждом
кластере явно сказано, **какой ответ считается хорошим**: механизм, доктрина, данные или критика.

---

## 0. Контекст в трёх абзацах

**Nomos** — прототип «маркетплейса законов»: территория собирает правовой режим из переиспользуемых
компонентов, а инструмент проверяет сборку на противоречия и разрывы. Норма разбирается на атомы
(восемь отношений Хохфельда), атомы привязаны к цитате в закреплённой редакции, ячейка — сигнатура
`(класс действия, отношение, сила, актор, объект)`.

Что уже работает: проверка совместимости с шестью правилами приоритета, эквивалентность, сосуществование
двух правопорядков, послойная цепочка территории, конкуренция модулей, утверждения о стеке, исполнение
процедур, происхождение, 24 сигнатуры и 8 архетипов, 240 тестов.

Чего нет и что хотим понять: **почему территорию можно считать принявшей режим**, **как правильно
разрешать коллизии между правопорядками**, **как выражать условия и стандарты без потери смысла**,
**кто вправе принимать нормы**, **работает ли это на практике**, **как масштабировать**, **что скажут
критики**. Это не «фичи», это места, где сейчас возможна тихая ошибка.

---

## 1. Карта неясностей

| # | вопрос | почему блокирует | приоритет |
|---|---|---|---|
| Q1 | легитимность принятия режима | без неё продукт — конструктор, а не институт | высокий |
| Q2 | коллизии между правопорядками | наш движок упрощает реальную доктрину | **критический** |
| Q3 | условия, стандарты, оценочные понятия | условия — литералы, а право живёт в «разумности» | **критический** |
| Q4 | компетенция и полномочия | мы сравниваем нормы, не проверяя, кто вправе их принять | **критический** |
| Q5 | эффект: работает ли собранное | нет доказательств пользы, кроме непротиворечивости | высокий |
| Q6 | масштаб и извлечение | 37 модулей — демонстрация, не рынок | высокий |
| Q7 | репутация и рейтинги | без доверия нет выбора | средний |
| Q8 | правовой плюрализм | ячейки из негосударственных порядков | средний |
| Q9 | время: переходные положения, отмена | есть даты, нет переходных режимов | высокий |
| Q10 | понятность для человека | выбор режима требует понимания | средний |
| Q11 | критика и политика | сильные возражения, которые надо знать | высокий |
| Q12 | формальные гарантии | что именно доказано движком | средний |
| Q13 | корпуса, лицензии, API | откуда брать тексты законно и стабильно | высокий |

---

## 2. Кластеры

### Q1. Легитимность: что значит «территория приняла режим»

**Неясно:** кто субъект принятия (государство, муниципалитет, сообщество, частное лицо, DAO,
кооператив, ТСЖ); что считается актом принятия (голосование, подпись, регистрация, обычай); как
проверить это третьей стороне; что делать с авторскими модулями, которые нигде не действуют.

**Зачем:** без ответа стек остаётся «мнением о наборе документов», а рынок — каталогом.

**Искать:** правовые лаборатории (charter cities, special economic zones, free cities), полицентричное
управление, частное право (lex mercatoria), уставы кооперативов и ТСЖ, кондоминиумы, общинное
самоуправление, правосубъектность DAO, «частные города», договорные юрисдикции, принцип субсидиарности,
право на отделение на муниципальном уровне.

**Хороший ответ:** механизм (как фиксируется и проверяется принятие) + доктрина (почему это законно) +
данные (кейсы, где это уже делали).

```
"charter cities" legal framework adoption
"special economic zone" legal autonomy governance
"polycentric law" private law society
"lex mercatoria" authority enforceability
"community land trust" governance rules adoption
"homeowners association" covenants legal nature
"DAO" legal personality jurisdiction
"subsidiarity" principle municipal law
"secession" municipal level legal
"legal pluralism" state recognition
```

### Q2. Коллизии: как на самом деле разрешаются конфликты правопорядков

**Неясно:** наши правила (`lex superior`, `specialis`, `posterior` + объявленный порядок территории) —
карикатура на доктрину. Как учитывать сверхимперативные нормы (ordre public), обратную отсылку
(renvoi), федеральный приоритет, пропорциональность, основные права, предварительные вопросы.

**Зачем:** это ядро продукта; ошибка здесь — тихий неверный ответ.

**Искать:** международное частное право (Rome I/II, applicable law), ordre public, mandatory rules,
federal preemption, doctrine of precedent иерархии, формальные модели разрешения конфликтов
(defeasible logic, dynamic logic), критика lex posterior, кейсы CJEU/ECtHR о конфликте режимов.

**Хороший ответ:** формальная модель применимости (кто применяет, к какому факту, почему) + правило
разрешения с обоснованием + границы.

```
"private international law" applicable law formal model
"ordre public" exception conflict of laws
"mandatory rules" overriding statute
"federal preemption" doctrine formal
"renvoi" conflict of laws
"conflict of laws" computational model
"legal conflict resolution" dynamic logic
"lex posterior" critique necessity
"proportionality" review formal model
"preliminary reference" CJEU dataset
```

### Q3. Условия, стандарты и оценочные понятия

**Неясно:** условия у нас — литералы с объявленными противоположностями. «Разумные усилия»,
«соразмерно», «без неоправданной задержки», «существенное нарушение» так не выразить. Как представлять
стандарты, бремя доказывания, дискрецию?

**Зачем:** без этого ячейка описывает только механические нормы, а их меньшинство.

**Искать:** open texture, legal standards vs rules (Kaplow), defeasible reasoning, argumentation
frameworks, burden of proof, evidence law formal models, «reasonableness» в контрактах, grading
conditions, fuzzy logic critique.

**Хороший ответ:** механизм представления стандарта (кто решает, по каким признакам, что считается
доказанным) — либо аргументированный вывод, что это вне формализации.

```
"open texture" law Hart formalization
"legal standards" vs rules Kaplow
"defeasible reasoning" legal burden of proof
"argumentation frameworks" law
"standards of proof" formal model
"reasonable efforts" contract interpretation
"discretion" administrative law formalization
"vagueness" legal language computational
"grading" legal conditions
```

### Q4. Компетенция: кто вправе принимать нормы

**Неясно:** у нас есть ранг инструмента, но нет компетенции: может ли город принять эту норму, есть ли
у органа полномочие, что происходит при превышении (ultra vires). Делегации в слоях есть, обоснования
нет.

**Зачем:** стек может быть логически непротиворечив и юридически ничтожен.

**Искать:** competence norms, ultra vires, делегирование в административном праве, enabling statutes,
конститутивные нормы (Searle), институциональные факты, формальные модели полномочий (Sartor),
иерархия норм, «компетенция как модальность».

**Хороший ответ:** модель компетенции (кто, в каких пределах, с каким следствием превышения) и способ
её проверки на стеке.

```
"competence norms" AI and law
"ultra vires" administrative act
"delegation" administrative law limits
"enabling statute" authority scope
"constitutive norms" institutional facts
"legal power" formal model Sartor
"hierarchy of norms" Kelsen formalization
"jurisdiction" competence legal ontology
```

### Q5. Эффект: работает ли собранный режим

**Неясно:** мы доказываем непротиворечивость и полноту, но не пользу. Есть ли данные, что такие сборки
применяются лучше, дешевле, понятнее? Как измерять эффект нормы?

**Зачем:** без этого проект — упражнение в аккуратности.

**Искать:** empirical legal studies, compliance/enforcement data, measurement of legal effectiveness,
judicial interpretation datasets, case law corpora (CJEU, ECtHR, national), «outcome validity» в
legal AI, оценки реформ (ex ante evaluation), cost of legal services, access to justice metrics.

**Хороший ответ:** данные (какие корпуса и метрики существуют) или честный вывод, что измеримых
данных нет и почему.

```
"empirical legal studies" compliance measurement
"legal effectiveness" measurement indicators
"judicial interpretation" dataset
"CJEU" case law corpus API
"ex ante evaluation" regulation methodology
"access to justice" metrics
"cost of legal services" data
"outcome validity" legal AI
```

### Q6. Масштаб: как кодируют тысячи норм и сколько это стоит

**Неясно:** наш путь — ручная кодировка + правила извлечения (macro 0.54/0.67, условия 0.00). Сколько
стоит принятый атом у других? Какие есть практики контроля качества (интер-аннотаторское согласие)?

**Зачем:** без масштаба нечего собирать; без цены нельзя планировать.

**Искать:** legal annotation IAA (Cohen's kappa) benchmarks, statute annotation corpora, LLM extraction
of legal rules, cost per annotation, OpenFisca/Catala coverage and effort, Rules as Code pilots,
краудсорсинг в праве, качество разметки.

**Хороший ответ:** числа (стоимость, согласие, yield) + метод контроля качества, который можно
повторить.

```
"inter-annotator agreement" legal annotation kappa
"statute annotation" corpus guidelines
"LLM" extraction legal rules evaluation
"cost per annotation" legal corpus
"OpenFisca" coverage effort
"Catala" formalization effort
"rules as code" pilot evaluation
"crowdsourcing" legal codification quality
```

### Q7. Репутация: как не превратить рейтинг в шум

**Неясно:** рейтинг модулей и авторов; Sybil-атаки; независимость экспертизы; сертификация; что
известно о доверии на рынках.

**Зачем:** выбор территории опирается на доверие; без модели доверия рейтинг — украшение.

**Искать:** reputation systems design, Sybil (есть), expert certification, Delphi method, peer review
of standards, marketplace trust empirical studies, manipulation of ratings, «signals» в экономике
качества (Spence), certification bodies.

**Хороший ответ:** механизм (как устроить стимулы и проверку) + данные о том, что он работает.

```
"reputation system" design incentives
"expert certification" legal domain
"Delphi method" legal consensus
"peer review" standards quality
"marketplace trust" empirical study
"rating manipulation" detection
"signaling" quality uncertainty market
"certification body" governance
```

### Q8. Правовой плюрализм: можно ли брать ячейки не у государства

**Неясно:** наш пул формально открыт (авторские модули), но культурно государство-центричен. Как
относиться к обычному праву, религиозному праву, стандартам ISO, частным кодексам, «мягкому праву»?
Как не воспроизвести колониальную оптику?

**Зачем:** «планетарный пул» без плюрализма — это пул национальных законов.

**Искать:** legal pluralism, customary law formalization, indigenous data sovereignty, religious law
codification, lex mercatoria, private standards incorporation by reference, interlegality, критика
legal centralism, «мягкое право» в регулировании.

**Хороший ответ:** доктрина (как описывать негосударственные порядки) + механизм (как их
кодировать, не присваивая смысл).

```
"legal pluralism" computational representation
"customary law" formalization
"indigenous data sovereignty" law
"religious law" codification comparative
"lex mercatoria" transnational
"private standards" incorporation by reference
"interlegality" legal theory
"soft law" effectiveness
```

### Q9. Время: переходные положения, отмена, аннулирование

**Неясно:** у нас есть `valid_from`/`valid_to` и редакции, но нет переходных положений, отличия
отмены от аннулирования, retroactivity, «вступление в силу» vs «применимость».

**Зачем:** исторические вопросы («что действовало на дату факта») — реальный сценарий, а не край.

**Искать:** temporal legal reasoning, transitional provisions, retroactivity formal models, abrogation
vs annulment (Governatori), point-in-time legislation APIs, official consolidation practice,
commencement vs applicability, sunset clauses.

**Хороший ответ:** модель времени (три оси: вступление, действие, применимость) и правило для
переходных случаев.

```
"transitional provisions" legal formal model
"retroactivity" law formal analysis
"abrogation" "annulment" difference
"point in time" legislation API
"consolidation" legislation official practice
"commencement" vs "applicability" law
"sunset clause" design
"temporal legal reasoning" defeasible
```

### Q10. Понятность: сможет ли человек выбрать режим

**Неясно:** мы предполагаем, что территория «выбирает». Понимает ли не-юрист, что выбирает? Есть ли
исследования о понятности правовых текстов и о выборе правовых режимов?

**Зачем:** если выбор непонятен, легитимность фиктивна.

**Искать:** legal design, plain language empirical studies, comprehension of rights, informed consent
comprehension, choice architecture in law, user studies of legal tech, access to justice self-help,
«legal consciousness».

**Хороший ответ:** данные о понимании + дизайн-принципы, которые можно проверить.

```
"legal design" comprehension study
"plain language" law empirical
"informed consent" comprehension research
"choice architecture" legal
"user study" legal technology
"legal consciousness" research
"access to justice" self-represented
```

### Q11. Критика: что нам скажут и как отвечать

**Неясно:** «маркетплейс законов» вызывает предсказуемые возражения: regulatory arbitrage, race to
the bottom, forum shopping, коммодификация права, технократический сциентизм, колониальность,
«код вместо политики». Мы должны знать сильнейшие версии этих аргументов.

**Зачем:** без ответа на них проект не выйдет за пределы репозитория.

**Искать:** regulatory arbitrage, race to the bottom, law market critique (O'Hara/Ribstein и
критики), rules as code critique (Waddington, «silences»), technocratic solutionism, coloniality of
law, commodification, «code is law» critique, forum shopping inequality.

**Хороший ответ:** критика (сильнейшая формулировка) + что мы можем ответить механизмом, а что —
только признать ограничением.

```
"regulatory arbitrage" critique
"race to the bottom" regulation
"law market" critique O'Hara Ribstein
"rules as code" critique
"technocratic" law critique
"coloniality" legal transplants
"commodification" of law
"code is law" critique Lessig
"forum shopping" inequality
```

### Q12. Формальные гарантии: что именно доказано

**Неясно:** наш движок детерминирован и протестирован, но не доказан. Можно ли доказать звуковость
обнаружения конфликтов на фрагменте? Что даёт model checking / SMT / Alloy для норм?

**Зачем:** «проверено» и «доказано» — разные слова, и мы это соблюдаем; но полезно знать, что
доказуемо в принципе.

**Искать:** formal verification of legal reasoning, model checking norms, SMT deontic, Alloy legal
models, soundness/completeness of defeasible systems, input/output logic implementations, Hohfeld
formalizations.

**Хороший ответ:** формальная цель (какое свойство, на каком фрагменте) + инструмент + границы.

```
"formal verification" legal reasoning
"model checking" normative systems
"SMT" deontic logic
"Alloy" legal model
"soundness" defeasible logic
"input/output logic" implementation
"Hohfeld" formalization proof
```

### Q13. Корпуса, лицензии и API

**Неясно:** откуда брать тексты законно, стабильно и с историей версий; какие API реальны; что с
глобальным Югом.

**Зачем:** масштаб упирается в данные, а не в код.

**Искать:** legislation.gov.uk API, EUR-Lex Cellar/SPARQL и ELI, GovInfo bulk (US), laws-lois (CA),
LexML (BR), lex (UA), AfricaLII/LII, India Code, парламентские API; лицензии Open Government;
консолидация и история; качество OCR.

**Хороший ответ:** таблица «источник — формат — лицензия — история — ограничения» с проверенными
ссылками.

```
"legislation.gov.uk" API data
"EUR-Lex" Cellar SPARQL ELI
"GovInfo" bulk data XML
"laws-lois" Canada API
"LexML" Brazil open data
"AfricaLII" legal information institute
"open government licence" legislation reuse
"consolidated legislation" version history API
```

---

## 3. Формат результата

Строка библиотеки плюс два поля, которых нет в первом брифинге:

```json
{"id":"kebab-id","title":"...","authors":["..."],"year":2024,"url":"https://...","type":"paper",
 "status":"partial","relevance":"core","question":"Q2","kind":"mechanism",
 "claim":"что этот источник меняет в нашей модели","note":"чем полезен и чем ограничен"}
```

* `question` — Q1…Q13, чтобы синтез собирался по вопросам, а не по статьям;
* `kind` — одно из `mechanism` (можно внедрить), `doctrine` (можно сослаться и уточнить границу),
  `data` (корпус, метрика, API), `critique` (возражение, которое надо знать), `negative`
  (доказано, что подхода нет — тоже результат).

Синтез по вопросу: 5–8 строк «что известно, чем доказано, где граница, что мы можем внедрить».
Пробелы — отдельным списком. Пятёрка обязательного чтения — по каждому вопросу, если набралось.

---

## 4. Проверка и отбор

1. Полный текст; аннотация — только для `partial`.
2. Цитата с разделом/страницей для каждого утверждения в синтезе.
3. Дата и версия (для стандартов — редакция).
4. Первичность: обзор — указатель, не доказательство.
5. Не копировать чужие тексты в репозиторий; только ссылки и короткие цитаты.
6. Вендорские страницы, SEO-подборки, блоги без метода — `rejected` с причиной.

**Включать:** формальные модели; эмпирические данные; доктринальные обзоры с позицией; API и
лицензии; сильные критические аргументы.

**Исключать:** «тренды LegalTech», пресс-релизы, описания продуктов без метода, статьи без автора и
даты, всё про коммерческие маркетплейсы товаров.

---

## 5. Приоритеты

**Сначала (критические):** Q2 коллизии, Q3 условия/стандарты, Q4 компетенция. Это места, где движок
может дать уверенный неверный ответ.

**Затем (продуктовые):** Q1 легитимность, Q5 эффект, Q9 время, Q13 данные.

**Потом (усиливающие):** Q6 масштаб, Q7 репутация, Q8 плюрализм, Q10 понятность.

**В конце:** Q11 критика (читать заранее, но отвечать после того, как понятна механика) и Q12
формальные гарантии.

Стоп-условие то же: три независимых источника на утверждение; меньше пяти релевантных — «вопрос
тонкий», с объяснением.

---

## 6. Что мы сделаем с результатом

* Q2 и Q4 → новые правила или явные отказы в движке (`C5_*`, `NC-*`), с тестами.
* Q3 → отдельный тип условия (`standard` с процедурой оценки) либо документированный отказ.
* Q1 → модель принятия (манифест, подпись, запись) — фаза легитимности.
* Q5 → метрика эффекта или честная фиксация, что её нет.
* Q9 → переходные положения в модели времени.
* Q13 → импортёры источников с проверкой лицензии.
* Q11 → раздел «Возражения» в README, чтобы критика была видна до того, как её принесут.
