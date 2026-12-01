"""Error families. Every failure of the core is one of these; nothing is swallowed (fail-closed)."""


class DomainError(Exception):
    """A rule of the domain was broken by the caller: the aggregate refused the change."""


class InvalidTransition(DomainError):
    """A state change that the state machine does not allow (e.g. confirming a version that was never proposed)."""

    def __init__(self, what: str, current: str, requested: str) -> None:
        super().__init__(f"{what}: cannot go from {current} to {requested}")
        self.what, self.current, self.requested = what, current, requested


class InvariantViolated(DomainError):
    """A value that must never exist was about to be created (e.g. a confirmed car without a version)."""


class RuleError(Exception):
    """A business-rule table could not decide: no rule matched, or its output does not fit the declared type."""

    def __init__(self, table: str, detail: str) -> None:
        super().__init__(f"decision table {table!r}: {detail}")
        self.table, self.detail = table, detail


class ContractError(Exception):
    """A node broke its board contract: a section it reads is missing, or it returned something it does not own."""

    def __init__(self, node: str, detail: str) -> None:
        super().__init__(f"node {node!r}: {detail}")
        self.node, self.detail = node, detail
