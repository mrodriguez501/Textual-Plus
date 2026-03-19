# Terminal Robustness Complete

- Split terminal rendering into a dedicated renderer service.
- Added explicit per-tab degraded state and preserved recent output for fallback rendering.
- Hardened shell startup validation before PTY spawn.
- Added focused regression tests for invalid shell startup and degraded render fallback behavior.
