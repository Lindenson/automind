# `automind.bootstrap`

Composition root of the spec 018 contexts ([ADR-043](../../../../docs/adr/ADR-043-contexts-and-ownership.md) rule 5):
the only module that creates adapters (`*/infrastructure`) and use cases and passes them to each context's `api`.
`automind.delivery` (web, CLI, MCP, worker) calls it; no context imports it. Settings stay in
`automind.shared.infrastructure.config` while acquisition imports them (spec 018 §A).
