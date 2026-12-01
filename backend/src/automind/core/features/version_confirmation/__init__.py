"""Feature `version_confirmation` — THE REFERENCE SLICE. Every other feature copies its shape:

    rules/        decision tables (GoRules JDM) + their typed declarations
    dto.py        commands and results of the use cases, outcome sections of the board
    usecases.py   one class per use case: load → outside → rules → aggregate → save
    answers.py    the wire format of the person's answer → domain answers (anti-corruption mapper)
    view.py       results → the card the client renders (pure)
    nodes.py      node adapters: board sections → command → use case → board section
    routes.py     where the graph goes after each node, read from the board

The business logic is not here: it is in `automind.core.domain.case` and in `rules/*.json`."""
