# Packaging And Distribution Complete

- Made `pyproject.toml` and `pip install` the canonical install path for runtime, test, and development environments.
- Reduced the convenience installer to local environment setup and launcher creation without mutating shell profiles.
- Updated CI to install the same development extra that contributors use locally.
- Added baseline distribution metadata and docs: MIT license, changelog, release process, supported platform matrix, and reproducible build notes.
- Changed release packaging to use the documented dev toolchain and bundle the wheel, sdist, and release documentation together.
