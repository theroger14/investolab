# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-05-09

### Added

- Project scaffolding: `src/investolab/` package layout with stubs for `data`, `indicators`,
  `fundamental`, `fibras`, `signals`, `backtest`, and `reports` sub-packages.
- CLI skeleton built on `click` with a `hello` command and `--version` flag, rendered with `rich`.
- `python -m investolab` entry point.
- Tooling: `ruff` (strict lint + format), `mypy --strict`, `pytest` with coverage, `pre-commit` hooks.
- GitHub Actions CI: lint, types, and tests on Python 3.12 and 3.13.
- `pyproject.toml` with `hatchling` build backend and console script entry point
  `investolab = "investolab.cli.main:cli"`.
- README, MIT License, and this changelog.

[Unreleased]: https://github.com/rogelio-rdz/investolab/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/rogelio-rdz/investolab/releases/tag/v0.1.0
