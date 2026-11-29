# Architecture & Engineering Design

> **Deterministic where correctness matters. Intelligent where flexibility is needed. Evidence everywhere.**

AutoMind is not a conventional conversational chatbot or an LLM-driven autonomous agent. It is a stateful, domain-oriented decision-support system that combines deterministic business logic, structured domain models, workflow orchestration, external data acquisition, and language models to solve complex, multi-step decision problems.

Its primary responsibility is to help users make informed vehicle-purchasing decisions. It progressively captures requirements, identifies specific vehicles and configurations, researches relevant evidence, evaluates alternatives, checks real-world constraints, and produces structured recommendations.

The central architectural principle is simple:

**The LLM assists the system. It does not govern the system.**

Business state, decision policies, execution boundaries, validation, cost controls, and lifecycle management remain under explicit application control. Language models are used where probabilistic intelligence is valuable: natural-language understanding, ambiguity resolution, research, and explanation.

This distinction is fundamental to AutoMind's engineering approach.

---

## 1. Architectural Philosophy

AutoMind is built around several principles.

| Principle | Architectural implication |
|---|---|
| Domain over conversation | The primary business entity is a structured `Case`, not a message or an LLM response. |
| Deterministic control | Application code, not an LLM, determines the next business action. |
| Explicit state transitions | User input is translated into controlled domain changes. |
| Evidence-based decisions | Research results, assessments, calculations, and their provenance remain distinguishable. |
| Human-in-the-loop | Ambiguous or consequential decisions can require explicit user confirmation. |
| Bounded intelligence | LLM capabilities operate within defined contracts, budgets, and execution boundaries. |
| Recoverable execution | Long-running workflows can be suspended, resumed, and recovered. |
| Observable decisions | Policy outcomes, execution traces, research jobs, and operational metrics are recorded. |
| Incremental evolution | Critical components can be migrated and validated without replacing the entire system at once. |

The result is an architecture in which probabilistic components operate inside a deterministic business process.

### The role of the LLM

AutoMind deliberately avoids delegating unrestricted control to an autonomous agent.

An LLM can:

- Interpret natural-language requirements.
- Extract structured information.
- Resolve ambiguities.
- Help identify vehicle variants.
- Plan and perform research through controlled tools.
- Evaluate the relevance of collected information.
- Explain calculated results in natural language.

An LLM does not independently decide:

- Which business operation must execute next.
- Whether a mandatory requirement has been satisfied.
- Whether research is permitted or affordable.
- Whether user confirmation is required.
- Whether the available evidence is sufficient for a conclusion.
- Whether the workflow can be completed.

These responsibilities belong to deterministic application services and policy rules.

---

## 2. High-Level Architecture

AutoMind's chat subsystem combines Hexagonal Architecture, Domain-Driven Design, workflow orchestration, and human-in-the-loop interaction.

```mermaid
flowchart TD
    A["Application Entry Points<br/>application/usecases"]
    B["Dialogue Orchestration<br/>dialog"]
    C["Application Services<br/>application/services"]
    D["Domain Model<br/>domain"]
    E["Infrastructure & Adapters<br/>infrastructure"]
    F["External Dependencies<br/>PostgreSQL · LLM · Acquisition"]

    A --> B
    B --> C
    C --> D
    E --> F

    B -. "Ports / Context" .-> C
    C -. "Domain operations" .-> D
    B -. "Persistence and external services" .-> E
```

The diagram represents logical responsibilities and dependencies, rather than a rigid call sequence. Individual orchestration nodes may invoke application services directly, while application services access infrastructure through defined ports.

### Architectural layers

| Layer | Responsibility |
|---|---|
| `application/usecases/` | Application entry points and user-facing use cases. |
| `dialog/` | Conversation lifecycle, workflow execution, routing, policy, and confirmations. |
| `application/services/` | Business operations: understanding, identification, research, assessment, feasibility, and reporting. |
| `domain/` | Core business entities, value objects, rules, decisions, and results. |
| `infrastructure/` | Persistence, event delivery, checkpointing, and concrete adapters. |
| `application/ports.py` | Contracts connecting application logic to external capabilities. |

The architecture combines several complementary approaches:

- **Hexagonal Architecture (Ports & Adapters):** application services depend on abstractions rather than concrete infrastructure implementations.
- **Domain-Driven Design:** business concepts and domain rules are represented explicitly.
- **Workflow Orchestration:** LangGraph coordinates multi-step execution, branching, parallel work, and suspension.
- **Human-in-the-loop:** user confirmation is a first-class workflow operation.
- **Event-oriented observability:** execution events and decisions are persisted independently of transient client connections.

---

## 3. Domain Model: The Case Is the Center of the System

The most important domain concept in AutoMind is `Case`.

A Case represents the user's decision problem as structured, evolving business state.

Consider a user who says:

> I need a family car, preferably petrol or hybrid, with a budget of €35,000. Reliability, comfort, and driving dynamics are important. I drive approximately 15,000 km per year.

A conventional chatbot might retain this information as conversation history.

AutoMind transforms it into a structured representation:

```text
CaseFile
 ├── Person
 │    ├── region
 │    ├── annual_mileage
 │    └── ownership_assumptions
 │
 ├── Requirements
 │    ├── budget
 │    ├── energy_type
 │    ├── usage
 │    └── preferences
 │
 ├── Cars
 │    ├── candidate_a
 │    ├── candidate_b
 │    └── candidate_c
 │
 ├── Rejections
 ├── Fit
 └── Weights
```

This is a conceptual representation, not a literal serialization of `CaseFile`.

### CaseDelta: controlled domain evolution

User messages do not arbitrarily overwrite the entire Case.

Instead, interpretation produces a `CaseDelta`: a structured description of proposed changes.

The application then applies those changes to the current Case, validates the resulting state, and persists the new version.

This creates a clear separation:

1. Understand what the user said.
2. Determine what domain changes are implied.
3. Validate those changes.
4. Apply them to the current Case.
5. Persist the updated version.

The Case is therefore the durable representation of the user's decision problem, while conversation history provides the interaction context.

### Domain organization

| Package | Responsibility |
|---|---|
| `domain/case/` | `CaseFile`, `Car`, `Person`, `Fit`, `Delta`, constraints, and rejections. |
| `domain/understanding/` | Intents and structured representations of extracted information. |
| `domain/identification/` | Vehicle identity, versions, variants, and identification strategies. |
| `domain/intake/` | Initial candidate selection and intake structures. |
| `domain/assessment/` | Evaluation criteria, weights, metrics, reliability, and reviews. |
| `domain/cost/` | Energy expenses, total cost of ownership, and ownership economics. |
| `domain/decision/` | Policy configuration and decision records. |
| `domain/verdict/` | Conclusions, insights, recommendations, and report structures. |

---

## 4. Application Services

The application layer implements business operations over the domain model.

It is intentionally separated from dialogue orchestration: services perform business operations, while the dialogue layer determines when and in what sequence they are executed.

| Service | Responsibility |
|---|---|
| `interpretation/` | Legacy mechanism for interpreting user messages and applying changes. |
| `understanding/` | New structured understanding and intent-resolution mechanism. |
| `identification/` | Identification of specific vehicles and configurations. |
| `research/` | Research planning, execution, and result management. |
| `assessment/` | Assessment of vehicle data and research readiness. |
| `feasibility/` | Validation against hard user constraints and practical requirements. |
| `report/` | Calculations, verdicts, report composition, and explanatory text. |
| `maintenance/` | State recovery and data repair operations. |

One important distinction is the coexistence of `interpretation` and `understanding`.

These are separate implementations representing an ongoing architectural migration, not two names for the same component.

---

## 5. Dialogue Orchestration: LangGraph as the Execution Engine

The `dialog/` package coordinates the complete lifecycle of a conversational turn.

Its main responsibilities include:

- Loading and maintaining workflow context.
- Invoking application services.
- Executing policy decisions.
- Routing between workflow nodes.
- Managing user confirmations.
- Coordinating parallel research.
- Suspending and resuming execution.
- Handling turn completion, cancellation, and recovery.

The main components are:

| Component | Responsibility |
|---|---|
| `graph.py` | LangGraph construction and workflow topology. |
| `runner.py` | Chat and turn lifecycle management. |
| `state.py` | Typed workflow state. |
| `nodes/` | Executable workflow operations. |
| `policy/` | Deterministic next-action selection. |
| `confirmation.py` | Shared confirmation abstraction. |
| `turn/` | Turn entry, execution, completion, and journaling. |
| `prompts/` | Model instructions and task-specific prompts. |
| `understanding_shadow.py` | Transitional execution of old and new understanding mechanisms. |
| `contract/` | Node input/output contracts and state ownership. |

### 5.1. The main execution graph

The primary workflow is defined in `dialog/graph.py`.

```mermaid
flowchart TD
    START([START]) --> LC[load_case]
    LC --> I[interpret]

    I -->|Question or done| END1([END])
    I -->|Interpretation| AD[apply_delta]

    AD -->|Done| END2([END])
    AD --> ID[identify]

    ID --> A[assess]
    A --> P[policy]

    P -->|General| G[general]
    P -->|Ask| ASK[ask]
    P -->|Answer| ANS[answer]
    P -->|Report| REP[report]
    P -->|Confirm| PREP[prepare confirmation]
    P -->|Research| PR[plan_research]
    P -->|Candidates| SC[select_candidates]

    PREP --> WAIT[wait / interrupt]
    WAIT --> APPLY[apply confirmation]
    APPLY --> A

    PR --> FAN[Parallel research jobs]
    FAN --> COL[collect_round]

    COL -->|Remaining gaps| NEXT[next_round]
    NEXT --> FAN

    COL -->|Research complete| AR[after_research]
    AR --> A

    SC --> ID

    G --> END3([END])
    ASK --> END3
    ANS --> END3
    REP --> END3
```

The graph supports several execution patterns:

**Sequential execution**

```text
load_case → interpret → apply_delta → identify → assess → policy
```

**Early completion**

The workflow can return a clarification question or finish a turn without executing the entire graph. This is an intentional business outcome, not necessarily an error.

**Policy loops**

Policy can be evaluated multiple times during one turn. After confirmation, research, or a Case change, the workflow may return to assessment and policy evaluation.

**Parallel execution**

Research tasks are dynamically dispatched through LangGraph's `Send` mechanism.

The graph is therefore not a simple linear conversation pipeline. It is a resumable, branching workflow.

### 5.2. ChatRunner and turn lifecycle

`dialog/runner.py` is the primary entry point for executing a user message within the chat subsystem.

`ChatRunner` is responsible for:

1. Checking whether a turn is already active.
2. Determining whether the incoming message answers an outstanding question.
3. Persisting the user message.
4. Starting a new turn or resuming an existing one.
5. Managing asynchronous execution per chat.
6. Supporting cancellation and recovery of unfinished turns.

An important feature is the ability to resume a suspended LangGraph execution.

For example:

```python
Command(
    resume={
        "choice": "text",
        "text": text
    }
)
```

The user's response is passed to the existing interrupted workflow rather than necessarily creating a new one.

The system also supports structured interaction choices such as:

- `run`
- `skip`
- `option:<id>`
- `edit`

An open question is therefore not merely a message displayed in the UI. It represents a suspended workflow that can be resumed from its persisted execution state.

### 5.3. TurnExecution

`dialog/turn/execution.py` manages actual graph execution.

Its responsibilities include:

- Creating or restoring execution budgets.
- Constructing `TurnContext`.
- Transitioning the turn into `RUNNING`.
- Invoking `graph.ainvoke()`.
- Inspecting the resulting state through `aget_state()`.
- Detecting interrupts and returning pending questions.
- Handling cancellation and expected early completion.
- Processing execution failures.

A significant implementation detail is:

```text
thread_id = chat_id
```

LangGraph uses one persistent thread per chat, rather than creating a separate thread for every message.

This allows workflow state to survive between turns and supports resuming interrupted execution.

### 5.4. TurnState versus Case

`dialog/state.py` defines `TurnState`, the state used by LangGraph.

It contains workflow-specific information such as:

- Chat and turn identifiers.
- User input and language.
- Interpretation results.
- Case version.
- Assessments.
- Policy decisions.
- Research plans and job results.
- Confirmation data.
- Notifications and report blocks.
- Execution budgets and limits.

It does not contain the complete `CaseFile`.

This is intentional.

`CaseFile` represents durable business state. `TurnState` represents workflow execution state.

Duplicating the entire Case inside LangGraph checkpoints would create competing copies of the same business data and introduce synchronization problems.

Instead, workflow nodes access Case through `TurnContext` and the appropriate application ports.

### 5.5. State reducers

LangGraph state supports reducer-based updates.

For example, research results use an append-oriented reducer:

```python
def results(old, new):
    if new and new[0] == RESET:
        return list(new[1:])
    return [*(old or []), *(new or [])]
```

This allows parallel research nodes to contribute results without replacing previously accumulated data.

The `RESET` marker explicitly starts a new result collection cycle.

---

## 6. Understanding: From Natural Language to Domain Changes

AutoMind currently contains two generations of message understanding.

### 6.1. Legacy Interpretation

Located in:

```text
application/services/interpretation/
```

The legacy service separates understanding from application.

Its main operations are:

- `read()` — converts user input into a `Reading`, containing an interpretation or a clarification question.
- `apply()` — applies the resulting interpretation to the Case and returns an `Applied` result.

Not every input requires an LLM call.

The system can handle several situations deterministically:

- Predefined UI actions.
- Selection of an already presented option.
- Editing a vehicle.
- Known interaction presets.

Ordinary free-form text is sent to the model for interpretation.

The application phase then performs specialized transformations, including delta application, preference preservation, default handling, fact extraction, energy-related information extraction, and expected-question resolution.

The calling workflow node is responsible for persistence.

### 6.2. New Understanding

Located in:

```text
application/services/understanding/
```

The new mechanism introduces a more structured interpretation pipeline.

Its main components include:

| Component | Responsibility |
|---|---|
| `understander.py` | Understanding entry point. |
| `engine.py` | Processing engine. |
| `resolver.py` | Ambiguity resolution. |
| `rules.py` | Understanding rules. |
| `checks.py` | Consistency checks. |
| `validate.py` | Result validation. |
| `shadow.py` | Shadow execution support. |
| `as_interpretation.py` | Compatibility with the legacy interpretation interface. |

The objective is to represent user intent more explicitly, including actions, questions, Case changes, refusals, and validation results.

### 6.3. Incremental migration: S3 → S4

The transition between the two systems is designed to avoid a disruptive replacement.

```mermaid
flowchart TD
    U[User message] --> SH[read_with_shadow]

    SH --> OLD[Legacy Interpretation]
    SH --> NEW[New Understander]

    OLD --> OLDRES[Legacy Reading]
    NEW --> REC[UnderstandingRecord]

    OLDRES --> STORE[Persist observations]
    REC --> STORE

    OLDRES --> RESULT[Return legacy Reading]
```

In S3, the legacy implementation remains authoritative while the new system executes in shadow mode and records its results.

This enables comparison and analysis using real user interactions.

In S4, when `understanding_decides` is enabled, the new implementation becomes authoritative for ordinary free-form text, while the legacy implementation remains available as a fallback.

This is a controlled migration strategy for a critical application component, rather than a one-time replacement.

---

## 7. Vehicle Identification

Vehicle identification is a dedicated domain process, not a simple text search.

Its main coordinator is `IdentificationService`.

The objective is to transform incomplete descriptions such as:

```text
Honda Civic 1.5, approximately 2020
```

into an identified vehicle or a set of concrete candidates suitable for further research.

The identification process supports several outcomes:

| Outcome | Meaning |
|---|---|
| `IDENTIFIED` | Vehicle identity established, or candidates available for confirmation. |
| `CHOICES` | Specific alternatives are available for user selection. |
| `NEED` | Additional information is required. |
| `NOT_FOUND` | Identification was attempted but no suitable vehicle was found. |

### Identification pipeline

| Stage | Responsibility |
|---|---|
| `normalise_name` | Normalize vehicle names. |
| `year_first` | Handle year-related identification. |
| `catalogue_lookup` | Search the vehicle catalogue. |
| `place_market` | Establish the relevant market. |
| `ask_model` | Request missing model information. |
| `narrow_ladder` | Narrow generations and variants. |
| `offer_engines` | Present engine alternatives. |
| `verify_proposal` | Validate proposed identities. |
| `settle` | Finalize identification. |

The system supports multiple identification strategies:

- `CatalogueRows` — identification through catalogue records.
- `OpenWorld` — identification beyond a closed catalogue.
- `SourcedVersions` — identification using versions supported by available sources.

The important distinction is that vehicle identity is not established through textual similarity alone.

Market, generation, engine, configuration, and available catalogue evidence all contribute to identification.

An unresolved identity is a normal workflow outcome. The system can request clarification rather than silently assuming an incorrect configuration.

---

## 8. Deterministic Policy Engine

The policy engine is one of the most important architectural components in AutoMind.

Located in:

```text
dialog/policy/
```

Its central rule is:

> **The model never chooses the action.**

The next business action is determined by deterministic Python rules operating on a structured `Situation`.

### 8.1. Rule evaluation

`dialog/policy/decide.py` evaluates an ordered collection of rules.

The current rule order is:

| Priority | Rule | Responsibility |
|---:|---|---|
| 1 | `PassLimit` | Enforce policy evaluation limits. |
| 2 | `ReportAfterTimeout` | Determine whether to report using available results after a timeout. |
| 3 | `PanelEdit` | Handle edits originating from the UI panel. |
| 4 | `Candidates` | Determine whether candidate vehicles should be presented. |
| 5 | `GeneralAnswer` | Handle general questions. |
| 6 | `IntakeStep` | Determine the next initial-intake operation. |
| 7 | `MissingEssentials` | Detect missing mandatory information. |
| 8 | `IntakeCard` | Determine whether initial requirements need confirmation. |
| 9 | `Variants` | Request confirmation of identified vehicle variants. |
| 10 | `StaleData` | Determine whether additional research is necessary. |
| 11 | `AnswerOrReport` | Answer using existing evidence or generate a report. |

The first rule that produces an actionable outcome wins.

Conceptually:

```python
for rule in RULES:
    outcome = rule.check(s, cfg)

    if outcome.action is not None:
        return Decision(
            action=outcome.action,
            decided_by=rule.name,
            trail=tuple(trail),
        )
```

This is a Chain of Responsibility-style design with an additional observability feature: the decision trail.

The trail records which rules were evaluated, allowing the system to explain why a particular action was selected.

### 8.2. Situation: an explicit decision snapshot

`dialog/policy/situation.py` constructs the input to policy evaluation.

It brings together:

- Current `CaseFile`.
- Case version.
- Vehicle assessments.
- Request type.
- Research cost.
- Research approval or refusal.
- Case modification status.
- Feasibility state.
- Previous report fingerprint.
- Policy pass number.

It also validates important invariants.

For example:

1. Assessment must cover exactly the vehicles currently present in the Case.
2. Assessment must correspond to the current Case version.

With `strict_inputs` enabled, violations cause the turn to fail. In lenient mode, violations are logged and execution can continue with available data.

This prevents silent inconsistencies between independently executed workflow nodes.

### 8.3. Decisions versus routes

Policy returns a structured `Decision` containing an `Action`, rather than merely returning a node name.

The action can carry additional information, including vehicles, questions, reasons, and other routing data.

`dialog/policy/routes.py` translates these actions into workflow destinations and continuation types:

| Continuation | Meaning |
|---|---|
| `END` | Finish the current turn. |
| `SUSPEND` | Pause execution and wait for user input. |
| `LOOP` | Continue through assessment and policy evaluation. |

This creates an important separation:

**Policy decides what should happen. LangGraph determines how that action is executed.**

### 8.4. Why not delegate routing to an agent?

If an LLM independently controlled workflow decisions, the system's behavior would become dependent on probabilistic model output.

It could potentially make inconsistent decisions about:

- Whether to ask a question.
- Whether to start research.
- Whether to exceed a cost threshold.
- Whether sufficient evidence exists.
- Whether user confirmation is mandatory.
- Whether a report can be finalized.

In AutoMind, model errors can affect the quality of interpretation or research, but they cannot independently override the business routing rules.

This makes the workflow more predictable, testable, and auditable.

---

## 9. Human-in-the-Loop: Confirmation as a First-Class Operation

User confirmation is implemented through a shared abstraction in:

```text
dialog/confirmation.py
```

A confirmation follows a consistent three-stage lifecycle:

```mermaid
flowchart TD
    A["prepare_<kind>"] --> B["wait_<kind>"]
    B --> C["apply_<kind>"]
    C --> D["Return to assessment"]
```

- `prepare` constructs the confirmation request and available choices.
- `wait` suspends execution using a LangGraph interrupt.
- `apply` processes the user's response and updates the relevant state.

The graph currently defines five confirmation configurations:

| Kind | Purpose |
|---|---|
| `intake` | Confirm initial requirements and candidate vehicles. |
| `variants` | Confirm identified vehicle configurations. |
| `cost` | Approve the estimated cost of planned research. |
| `feasibility` | Confirm feasibility-related conclusions. |
| `limit` | Decide whether to continue research after reaching a limit. |

These are configurations of a common mechanism, rather than five completely independent implementations.

### Persistent execution compatibility

LangGraph restores execution using checkpoint state and node identifiers.

Consequently, node IDs are part of the persistence compatibility surface.

Changing an identifier such as `wait_cost` may affect the ability to resume already suspended workflows.

This is an important consideration when evolving the graph or deploying workflow changes.

---

## 10. Research Engine: Structured, Parallel, and Incremental

Research is not implemented as a single instruction asking an agent to find everything about a vehicle.

It is divided into independently executable research jobs.

### 10.1. Research planning

The planner works with combinations of:

```text
Vehicle × Research Area
```

For example:

```text
Honda Civic
 ├── specifications
 ├── reliability
 ├── reviews
 ├── maintenance
 └── depreciation

Toyota Corolla
 ├── specifications
 ├── reliability
 ├── reviews
 ├── maintenance
 └── depreciation
```

This is an illustrative research plan, not a requirement to execute every area for every vehicle.

Planning considers:

- Identified vehicles.
- Existing collected information.
- Previous research history.
- Missing or insufficient data.
- Data freshness.
- Additional user-requested research areas.

### 10.2. Parallel execution

The workflow uses LangGraph's dynamic `Send` mechanism.

```mermaid
flowchart TD
    A[plan_research] --> B[Create job records]
    B --> C[fan_out]

    C --> J1[Research job 1]
    C --> J2[Research job 2]
    C --> J3[Research job 3]

    J1 --> D[collect_round]
    J2 --> D
    J3 --> D

    D -->|Evidence gaps remain| E[next_round]
    E --> C

    D -->|Limit reached| F[prepare_limit]
    D -->|Research complete| G[after_research]

    G --> H[assessment]
```

The number of tasks is determined dynamically by the research plan.

This allows independent areas and vehicles to be investigated concurrently.

### 10.3. ResearchService

`application/services/research/service.py` executes individual research jobs.

Its responsibilities include:

- Creating job records.
- Publishing job lifecycle events.
- Checking whether a job has already completed.
- Detecting changes in the identified vehicle.
- Running the acquisition engine.
- Enforcing budgets and timeouts.
- Persisting results.
- Returning results to the next research round.

An important resilience characteristic is that a failure in one research job does not necessarily terminate the entire turn.

For example, an unsuccessful reliability investigation does not have to invalidate successful specification and maintenance research.

The failed job is recorded, allowing the system to communicate incomplete evidence and potentially retry the missing area later.

However, failure of a critical shared dependency, such as the job-record storage itself, is treated as a system-level failure.

### 10.4. Multi-round research

Research can run in multiple rounds.

After each round, the system evaluates whether the collected evidence satisfies the required minimums.

If gaps remain, additional jobs can be scheduled, subject to configured research depth and execution limits.

When a cost or execution limit is reached, the workflow can request user confirmation:

- Continue researching.
- Stop and produce a result using the available evidence.

This makes research limits part of the user-facing decision process rather than merely technical exceptions.

---

## 11. Assessment and Feasibility

Assessment and feasibility are deliberately separate concepts.

### Assessment: readiness and data quality

`application/services/assessment/service.py` prepares the current vehicle evaluation state.

Its responsibilities include:

1. Determining the comparison level.
2. Checking vehicle data through `car_checked`.
3. Building assessments.
4. Loading previous research history.
5. Creating research plans.
6. Estimating research costs.
7. Detecting previously rejected plans.
8. Evaluating data freshness.
9. Initiating feasibility checks when appropriate.

Assessment is not the final vehicle ranking.

It determines what is currently known, how reliable and complete the available data is, and what should happen next.

### Feasibility: real-world constraints

`application/services/feasibility/` addresses a different question:

**Can this vehicle actually satisfy the user's constraints?**

Examples include:

- Purchase budget.
- Operating expenses.
- Passenger and luggage requirements.
- Annual and daily mileage.
- Towing requirements.
- Intended usage conditions.

Feasibility produces structured results, including verdicts, details, and fingerprints.

A vehicle may score highly across subjective comparison criteria while still violating a hard user constraint.

AutoMind therefore keeps feasibility separate from general scoring.

A high ranking must not silently override an explicit requirement.

---

## 12. Reporting: Calculations by Code, Explanations by LLM

Reporting is where AutoMind's separation between deterministic computation and generative intelligence becomes particularly visible.

The report service is implemented in:

```text
application/services/report/
```

Its governing principle is:

> Numbers come from code. The writer explains them. Every number it writes is checked.

### 12.1. Deterministic calculations

The report pipeline combines multiple sources of structured information:

- Technical specifications.
- Vehicle age and market information.
- Used-car prices and facts.
- Energy consumption and expenses.
- Total cost of ownership.
- Reliability and reviews.
- Data completeness.
- Evaluation criteria and weights.
- Comparative metrics.
- Drag-race simulations.
- Final verdicts.
- Additional insights.

These results are calculated and assembled by application code.

The LLM is not the source of truth for numerical values.

### 12.2. Report generation pipeline

```mermaid
flowchart TD
    A[CaseFile] --> B[Load identified vehicles]

    B --> C[Performance simulation]
    B --> D[Vehicle age and market facts]
    B --> E[Ownership cost / TCO]

    C --> F[Criteria scores]
    D --> F
    E --> F

    F --> G[Judge and verdict]
    G --> H[Insights and additional facts]

    H --> I[Assemble report blocks]
    I --> J[Present structured blocks]
    J --> K[Prepare validated facts]

    K --> L[LLM explanation]
    L --> M[Numeric guard]
    M --> N[Final response]
```

### 12.3. The LLM writer

The report writer receives prepared facts and generates explanatory text.

It is deliberately constrained:

- It does not independently calculate the report's numerical metrics.
- It receives structured factual input.
- It does not have unrestricted research tools.
- Its output is checked by a guard mechanism for numerical consistency.

This significantly reduces the risk of a generated explanation introducing unsupported figures.

### 12.4. Three response paths

AutoMind distinguishes between three types of responses:

| Scenario | Execution |
|---|---|
| Full report | Deterministic calculations, verdict, and LLM explanation. |
| Answer using existing research | Recalculate from persisted data and generate an explanation without initiating new research. |
| General question | Direct LLM response using conversational context. |

These paths are implemented through separate workflow nodes, including `report_node`, `answer_node`, and `general_node`.

### 12.5. Report fingerprints

Reports have fingerprints used to detect whether relevant input state has changed.

For example:

- A repeated request with unchanged inputs does not necessarily require regenerating the report.
- Changing evaluation weights can trigger recalculation without repeating external research.
- Changing vehicle requirements can invalidate previously generated results.

This helps distinguish changes requiring new research from changes requiring only recalculation.

---

## 13. Ports & Adapters: Infrastructure Independence

The application layer communicates with external capabilities through interfaces defined in:

```text
application/ports.py
```

`Ports` acts as the dependency container for the chat subsystem.

It includes contracts for:

| Port | Responsibility |
|---|---|
| `llm` | Language model operations. |
| `cases` | Case persistence. |
| `turns` | Turn lifecycle management. |
| `events` | Event publication. |
| `jobs` | Research job persistence. |
| `messages` | Conversation history. |
| `estimator` | Research cost estimation. |
| `computations` | Calculation persistence. |
| `research` | Research history. |
| `policy` | Policy configuration. |
| `acquisition` | External data acquisition. |
| `feasibility` | Feasibility persistence. |
| `lineup` | Vehicle lineup retrieval. |
| `market_facts` | Market information. |
| `versions` | Vehicle generation and version data. |
| `outcomes` | Turn outcome recording. |
| `decisions` | Policy decision journaling. |
| `understanding` | Understanding result persistence. |
| `registry` | Source registry operations. |

Some ports are optional, allowing capabilities to be disabled or omitted in specific configurations and tests.

### 13.1. Infrastructure composition

`infrastructure/adapters.py` provides `live_ports()`, which assembles the actual implementations.

The live composition includes:

```text
LiveLLM
  └── LLM Gateway

CaseRepo
TurnRepo
JobRepo
MessageRepo
  └── PostgreSQL repositories

Engine
  └── Acquisition subsystem

DecisionRepo
UnderstandingRepo
ComputationRepo
  └── Persistence

EngineResearchHistory
  └── Research history
```

This is the composition point where application abstractions are connected to concrete infrastructure.

### 13.2. LLM abstraction

`LiveLLM` is a thin adapter around the underlying `llm_gateway`.

It exposes three interaction modes:

| Method | Purpose |
|---|---|
| `structured()` | Schema-constrained structured output. |
| `text()` | Natural-language text generation. |
| `agent()` | Tool-enabled agent execution through `create_agent`. |

The system therefore uses different interaction modes according to the task, rather than treating every model operation as a generic chat completion.

### 13.3. LangGraph checkpointing

`infrastructure/checkpoint.py` configures `AsyncPostgresSaver`.

The checkpoint mechanism stores LangGraph execution state independently of the application's business repositories.

Its tables are managed by the LangGraph checkpointing mechanism rather than by the application's Alembic migrations.

This distinction is important: checkpoint persistence is not a replacement for domain repositories.

---

## 14. LangGraph Node Contracts and State Ownership

Large workflow graphs introduce a subtle but serious engineering risk: shared mutable state.

Without explicit contracts, any node can potentially read or overwrite arbitrary state fields, accidentally destroy accumulated results, or introduce hidden dependencies on other nodes.

AutoMind addresses this through:

```text
dialog/contract/
```

### 14.1. Declarative node contracts

Nodes are defined using a custom `@node` abstraction.

For example:

```python
@node(
    "interpret",
    reads=InterpretIn,
    writes=InterpretOut,
    retry=Retry.PROVIDER
)
async def interpret_node(
    inp: InterpretIn,
    c: TurnContext
) -> InterpretOut:
    ...
```

Each node declares:

- A stable identifier.
- Its permitted input fields.
- Its permitted output fields.
- Its retry policy.
- Its typed execution interface.

### 14.2. Runtime enforcement

`dialog/contract/node.py` performs contract validation.

Checks include:

1. Required input keys exist in `TurnState`.
2. Inputs conform to the declared Pydantic model.
3. Nodes only modify fields they are authorized to write.
4. Returned values conform to the declared output model.
5. Previously accumulated append-only results are not silently lost.
6. A `VersionConflict` can trigger one retry using the updated Case.

`contract/owners.py` defines ownership of individual state fields.

This is conceptually similar to an access-control mechanism for workflow state.

Instead of relying exclusively on developer conventions, the graph has enforceable rules about who can read and modify shared state.

### 14.3. Strict and lenient modes

Contract validation supports different enforcement modes.

In strict mode, violations can terminate the turn.

In lenient mode, violations can be logged and measured, allowing the architecture to introduce stronger guarantees incrementally.

This is particularly valuable in a growing graph with many independently maintained nodes.

---

## 15. Prompts, Agents, and Bounded Intelligence

Prompts are organized by responsibility in:

```text
dialog/prompts/
```

They include instructions for:

- Interpretation and understanding.
- Ambiguity resolution.
- Vehicle identification and versions.
- Vehicle lineup generation.
- Search query planning.
- Research and source discovery.
- Relevance evaluation.
- Data validation.
- Answers based on existing research.
- Report generation.
- General questions.

Specialized research prompts also exist for areas such as technical specifications, reviews, reliability, maintenance, and used-car market information.

### Agents versus workflow orchestration

`dialog/agents.py` defines reporter prompt selection and tool restrictions.

The underlying agent execution uses the LangChain agent API through `create_agent`.

It is important to distinguish two different levels:

**LangGraph**

Coordinates the entire turn: execution order, routing, loops, parallel research, interruptions, and recovery.

**LangChain agents**

Perform individual bounded intellectual tasks, potentially using tools.

**Direct LLM calls**

Use `structured()` and `text()` when a full agent execution is unnecessary.

A particularly deliberate design choice is that the reporter has no research tools.

It receives prepared facts and explains them, rather than independently collecting information to justify a conclusion.

---

## 16. Persistence and State Management

AutoMind separates several types of persistent state.

They have different lifecycles and must not be treated as interchangeable.

| Data | Storage component | Purpose |
|---|---|---|
| `CaseFile` | `CaseRepo` | Durable business state. |
| Messages | `MessageRepo` | Conversation history. |
| Turns | `TurnRepo` | Turn lifecycle and execution records. |
| Research jobs | `JobRepo` | Individual research task state. |
| Graph checkpoints | LangGraph Postgres Saver | Workflow recovery. |
| Computations | `ComputationRepo` | Calculation results and inputs. |
| Decisions | `DecisionRepo` | Policy decision history. |
| Understanding | `UnderstandingRepo` | Structured understanding results. |
| Outcomes | `OutcomeRepo` | Turn outcome and quality signals. |
| Events | Event persistence | Client-facing execution history. |

### 16.1. Versioned Case persistence

`CaseRepo.save_version()` implements versioned persistence rather than simply overwriting the existing Case.

Conceptually:

```text
Case v1
   |
   v
Case v2
   |
   v
Case v3
```

The mechanism uses optimistic concurrency control.

Conceptually:

```python
if current_version != expected_version:
    raise VersionConflict(current_version)

save(expected_version + 1)
```

This protects against concurrent operations modifying the same Case based on outdated state.

When a conflict occurs, eligible workflow nodes can retry against the updated version.

### 16.2. Business state versus execution state

Two independent mechanisms are involved:

- `CaseRepo` stores what the system knows about the user's decision problem.
- LangGraph checkpointing stores where workflow execution stopped.

In other words:

**Case answers: What does the system know?**

**Checkpoint answers: Where should execution resume?**

### 16.3. Research job recovery

Research jobs are persisted separately.

When execution is resumed, `ResearchService.run_job()` checks whether a job has already completed.

A job in `DONE` state can reuse its stored result rather than repeating the entire acquisition operation.

This reduces unnecessary external calls during workflow recovery.

### 16.4. Durable events

`infrastructure/events.py` implements an event bus.

Events are:

1. Persisted in the database.
2. Assigned a sequential `seq`.
3. Delivered to subscribed clients.

On reconnection, a client can provide its `last_seq` and receive events it missed.

This supports reconstruction of the user interface state, including:

- Current execution status.
- Research progress.
- Individual job results.
- Pending questions.
- Turn completion.

Events are therefore more than transient WebSocket notifications: they have a persisted history and sequence.

---

## 17. Turn Lifecycle, Resilience, and Budgets

The turn lifecycle is represented in `domain/turn.py` and implemented through components in:

```text
dialog/turn/
```

| Component | Responsibility |
|---|---|
| `entry.py` | Incoming message classification. |
| `execution.py` | Workflow execution. |
| `journal.py` | Lifecycle transitions and journaling. |
| `replies.py` | Response and question handling. |
| `outcome.py` | Outcome recording and signals. |
| `context.py` | Execution context. |
| `endings.py` | Expected early termination handling. |
| `cached.py` | Cached data operations. |

### Failure isolation

The architecture distinguishes between different categories of failures.

Examples of storage-related exceptions defined through the application contracts include:

- `StoreUnavailable`
- `TurnBusy`
- `VersionConflict`

Research jobs have their own failure handling, so an individual failed investigation does not automatically invalidate the entire turn.

Provider retry is also explicit.

Nodes can declare:

```python
retry=Retry.PROVIDER
```

This allows selected transient provider failures to be retried once.

Retry is not intended to conceal:

- Budget exhaustion.
- Business logic failures.
- Arbitrary programming errors.
- Persistent infrastructure failures.

### Execution and research budgets

AutoMind tracks several dimensions of execution cost:

- LLM usage cost.
- Search request cost.
- Number of calls.
- Execution duration.
- Daily budget.
- Research limits.

`LiveEstimator` estimates future research costs using usage statistics and configured pricing.

Policy can then request user approval when the estimated cost reaches a configured threshold.

Research execution also has its own runtime limit enforcement.

This makes cost control part of the application workflow rather than an informal convention inside individual agents.

---

## 18. Additional Application Capabilities

Several components extend the core conversation workflow.

### Chat use cases

`application/usecases/chats.py` implements chat deletion.

The deletion process cancels an active turn, waits for execution to finish, and then removes chat-scoped data and associated checkpoints.

Shared vehicle knowledge is preserved.

### User challenges

`application/usecases/challenge.py` supports user challenges to previously reported values.

The system can recheck claims and their sources and classify the outcome as:

- `CONFIRMED`
- `CORRECTED`
- `REMOVED`
- `UNRESOLVED`

The core challenge decision is designed to operate without requiring an LLM call.

### Maintenance and repair

`application/maintenance/repair.py` provides mechanisms for repairing inconsistent or duplicated data.

This includes updating references to vehicle variants across dependent records and persisted checkpoint data.

It is an operational data-integrity mechanism rather than a normal conversational operation.

### Two distinct cost domains

AutoMind handles two fundamentally different types of cost:

1. **Vehicle ownership cost:** energy, maintenance, tyres, taxes, depreciation, and total cost of ownership.
2. **System execution cost:** LLM usage, external search, acquisition, and research execution.

They belong to different domain concerns and are kept separate.

---

## 19. End-to-End Example

Consider a user request:

> I want a new family car for up to €35,000. Preferably hybrid. Reliability and comfort are important. I'm considering the Honda Civic and Toyota Corolla.

The following sequence illustrates how the subsystems cooperate.

```mermaid
sequenceDiagram
    actor User
    participant Runner as ChatRunner
    participant Graph as LangGraph
    participant Interpret as Understanding
    participant Case as CaseRepo
    participant Identify as Identification
    participant Assess as Assessment
    participant Policy as Policy Engine
    participant Research as Research
    participant Report as ReportService
    participant LLM

    User->>Runner: Submit requirements
    Runner->>Case: Load current Case
    Runner->>Graph: Start turn

    Graph->>Case: Load Case
    Graph->>Interpret: Understand message
    Interpret->>LLM: Extract structured intent
    LLM-->>Interpret: Intent / Delta

    Interpret-->>Graph: Structured result
    Graph->>Case: Apply and persist Delta

    Graph->>Identify: Identify vehicles and versions
    Identify-->>Graph: Identifications / questions

    Graph->>Assess: Assess Case
    Assess->>Research: Read research history
    Assess-->>Graph: Assessments and research plan

    Graph->>Policy: Evaluate Situation
    Policy-->>Graph: Deterministic Action

    alt Confirmation required
        Graph-->>User: Request confirmation
        User->>Runner: Submit choice
        Runner->>Graph: Resume checkpoint
    else Research required
        Graph->>Research: Execute research jobs
        Research-->>Graph: Persisted research results

        Graph->>Assess: Reassess
        Assess-->>Graph: Updated assessment
        Graph->>Policy: Evaluate again
        Policy-->>Graph: Report action
    end

    Graph->>Report: Calculate report
    Report->>LLM: Explain prepared facts
    LLM-->>Report: Explanatory text
    Report-->>Graph: Validated report blocks

    Graph-->>Runner: Final workflow result
    Runner-->>User: Recommendations
```

The diagram represents the logical interaction between subsystems. Actual execution can involve multiple policy evaluations, clarification cycles, research rounds, and confirmation steps.

The important point is that the final recommendation is the result of a controlled process, not simply a generated answer.

---

## 20. Engineering Characteristics and Architectural Trade-offs

The architecture introduces deliberate engineering complexity to gain control over long-running, data-driven AI workflows.

### Key architectural strengths

**1. Deterministic business control**

Policy decisions are made by explicit application rules rather than unrestricted LLM output.

**2. Structured, versioned domain state**

The Case is maintained independently of conversation history and graph checkpoints.

**3. Explicit workflow contracts**

Nodes declare their inputs, outputs, and state ownership, reducing the risk of accidental state corruption.

**4. Recoverable execution**

Persistent checkpoints, research jobs, and event history support interruption and recovery.

**5. Parallel and incremental research**

Independent research tasks can execute concurrently, with failed areas isolated from successful ones.

**6. Separation of facts and explanations**

Numerical calculations and verdicts are produced by application code. The LLM explains the resulting evidence.

**7. Controlled architectural migration**

The S3/S4 understanding migration provides a mechanism for comparing implementations before changing the authoritative execution path.

### Engineering trade-offs

These design choices also introduce areas requiring ongoing attention.

| Area | Engineering consideration |
|---|---|
| Workflow complexity | Cycles, parallel execution, confirmation interrupts, and checkpoint compatibility increase maintenance requirements. |
| Case/checkpoint consistency | Resumed workflows must always operate against valid and current business state. |
| Service boundaries | Complex services must retain clear internal responsibilities as business logic evolves. |
| Infrastructure coupling | Exceptional administrative use cases should be reviewed separately from the normal Ports-based dependency model. |
| Shadow execution | Background comparison must have explicit cancellation, timeout, and failure-isolation semantics. |
| State contracts | Strict enforcement and migration compatibility must be maintained as the graph evolves. |

These are architectural considerations and review areas, not necessarily confirmed production defects.

---

## 21. Recommended Architecture Exploration Order

For developers exploring the implementation, the most effective approach is to follow the business lifecycle and dependency boundaries rather than reading files alphabetically.

| Order | Area | Important paths |
|---:|---|---|
| 1 | Domain model | `domain/case/`, `domain/decision/`, `domain/turn.py` |
| 2 | Turn execution | `dialog/runner.py`, `dialog/turn/execution.py` |
| 3 | Workflow graph | `dialog/graph.py`, `dialog/state.py` |
| 4 | Understanding | `application/services/interpretation/`, `application/services/understanding/` |
| 5 | Identification | `application/services/identification/` |
| 6 | Policy and confirmations | `dialog/policy/`, `dialog/confirmation.py` |
| 7 | Research | `application/services/research/`, `dialog/nodes/research.py` |
| 8 | Assessment and reporting | `application/services/assessment/`, `application/services/report/` |
| 9 | Infrastructure | `application/ports.py`, `infrastructure/` |
| 10 | Contracts and persistence | `dialog/contract/`, infrastructure repositories and checkpointing |

This sequence follows the core architectural dependencies and makes the overall system easier to understand.

---

## 22. Architectural Summary

AutoMind is designed around a clear separation of responsibilities:

| Component | Architectural responsibility |
|---|---|
| `domain` | Defines what the system knows and which business changes are valid. |
| `application` | Implements operations over the domain model. |
| `dialog` | Coordinates the lifecycle and sequence of operations. |
| `policy` | Determines the next business action through deterministic rules. |
| `LangGraph` | Executes, branches, parallelizes, suspends, and resumes workflows. |
| `infrastructure` | Connects application abstractions to databases, models, acquisition, and events. |
| `LLM` | Provides bounded language understanding, research assistance, and explanations. |

The most important architectural decision is not the choice of LangGraph, LangChain, PostgreSQL, or any particular language model.

It is the decision to keep **business authority outside the probabilistic model**.

The model can help interpret incomplete information, investigate complex subjects, and communicate nuanced conclusions. But the application retains ownership of state, rules, execution, validation, and consequential decisions.

This is what makes AutoMind more than an LLM wrapper with a collection of tools.

It is a structured decision-support system in which intelligent components operate within an explicit, observable, and recoverable engineering framework.

---

### Scope of this architecture description

This document describes the `backend/src/automind/chat` subsystem and its principal architectural mechanisms, based on examination of its package structure and key implementations.

It is not a line-by-line reference for every source file. Some external dependencies of the chat subsystem, particularly the internal implementations of `acquisition`, `shared`, observability, and API composition, are outside this scope.

For implementation-level details, the source code and its tests remain authoritative.
