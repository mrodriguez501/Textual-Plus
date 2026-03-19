# Improvements Roadmap

Each subfolder contains a `plan.md` for one improvement area. The plans are written to be implementation-ready so a future request can target a single plan and execute it without re-scoping the work.

Recommended execution order:

1. `01-core-stability`
2. `11-observability-and-error-handling`
3. `03-terminal-robustness`
4. `02-editor-safety`
5. `04-file-tree-and-workspace`
6. `05-app-architecture`
7. `08-testing-and-ci`
8. `07-performance`
9. `06-ux-quality`
10. `10-security-and-data-integrity`
11. `09-packaging-and-distribution`

Architecture note:

The long-term target is a component-oriented TUI where the file tree, editor, and terminal are isolated components with explicit interfaces. They should cooperate through shared app state and commands, but a failure in one component must not freeze or crash the others.
