# Performance Plan

## Goal

Keep the TUI responsive on larger repositories and during sustained terminal output.

## Why This Matters

A TUI that blocks, flickers, or lags under realistic project sizes will not feel robust, even if it is technically correct.

## Scope

- Startup responsiveness.
- Tree refresh cost.
- Buffer switching cost.
- Terminal output throughput.

## Implementation Plan

1. Measure startup, file tree refresh, open-file latency, and terminal render cost.
2. Identify full-reload paths and replace them with incremental updates where practical.
3. Limit unnecessary editor and terminal redraws.
4. Tune scrollback and history memory usage.
5. Add ignore rules and lazy-loading for large workspaces.
6. Benchmark representative workloads and track regressions in CI where possible.

## Concrete Changes

- Add lightweight instrumentation around key operations.
- Avoid full tree reload on every filesystem event.
- Reduce terminal rendering work on unchanged frames.
- Avoid redundant tab and status updates.

## Deliverables

- Documented baseline metrics.
- Improved responsiveness in normal workflows.
- Reduced UI churn under load.

## Risks

- Premature optimization before architecture cleanup may target the wrong bottlenecks.

## Definition Of Done

- The app remains responsive while watching a real project and while a terminal produces continuous output.
