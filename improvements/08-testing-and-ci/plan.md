# Testing And CI Plan

## Goal

Make regressions visible early and keep the repository in a continuously releasable state.

## Why This Matters

The current test suite already catches real breakage. The next step is to make that coverage broader, more reliable, and enforced automatically.

## Scope

- Unit tests.
- Integration tests.
- Cross-platform CI.
- Code quality checks.

## Implementation Plan

1. Fix the currently failing terminal tests and establish a green baseline.
2. Add tests for unsaved-buffer prompts, delete confirmation, watcher behavior, and error recovery.
3. Expand terminal tests to cover degraded mode and session failure paths.
4. Add type checking and linting.
5. Run CI on macOS and Linux with pinned dependency sets.
6. Add a required quality gate for tests and static checks.

## Concrete Changes

- Add a GitHub Actions workflow or equivalent CI config.
- Split tests by layer: services, components, integration.
- Add helpers for repeatable TUI interaction tests.
- Add failure-focused regression tests for previously fixed bugs.

## Deliverables

- Automated CI.
- Better regression coverage.
- More confidence during refactors.

## Risks

- PTY-based tests can be flaky if environment assumptions are not controlled carefully.

## Definition Of Done

- Pull requests or local changes can be validated by one documented test command and CI pipeline.
