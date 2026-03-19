# Packaging And Distribution Plan

## Goal

Turn the repo into a cleanly installable, documented project with repeatable releases.

## Why This Matters

Prototype install scripts and unclear support expectations make adoption and testing harder than they need to be.

## Scope

- Packaging quality.
- Install workflow.
- Release process.
- Documentation and licensing basics.

## Implementation Plan

1. Review the current install script and remove assumptions that do not belong in normal packaging.
2. Make the console entry point and dependency metadata the canonical install path.
3. Add a license.
4. Add release notes, changelog, and versioning policy.
5. Document supported platforms, shells, and known limitations.
6. Add reproducible release build steps.

## Concrete Changes

- Clean up `pyproject.toml`.
- Reduce reliance on shell-profile mutation inside install scripts.
- Add release documentation and version bump process.
- Add optional dev and test extras that match CI.

## Deliverables

- Cleaner install path.
- License and release basics.
- Repeatable packaging flow.

## Risks

- Distribution requirements may differ depending on whether the project targets internal use, open source, or packaged binaries.

## Definition Of Done

- A new developer can install and run the app with one documented workflow.
