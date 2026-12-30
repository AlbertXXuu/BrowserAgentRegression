# Changelog

All notable changes are documented here. Releases use semantic versioning.

## [Unreleased]

### Added

- Optional `hronaut-mcp-deepseek` command and `hronaut-mcp/<model>` driver: a repository-local
  adapter that runs the DeepSeek model loop against a running Hronaut MCP browser and scores the
  original fixture document independently before cleanup. `verify` accepts the new command only
  with its own driver, `real-agent` evidence kind and a Hronaut run identity whose model route,
  tool-schema digest and execution limits are present and consistent. Install with the `hronaut`
  extra. Existing commands, fixtures and evidence are unchanged.
- `hronaut-mcp-deepseek` attempts record `scored`. An attempt without an accepted score keeps
  placeholder checkpoints, names no first-failure checkpoint and counts toward no failure
  checkpoint. On this path `verify` requires actual booleans for checkpoints, `passed` and
  `scored`, and finite durations and limits; only the archived pilot-01 report may omit `scored`.
- `hronaut-mcp-deepseek` registers every declared attempt up front and saves the report before the
  first attempt and after each terminal result. A cancelled run still scores a quiescent page,
  closes its workspace, records the remaining attempts as cancelled and exits with `130`. The
  report is written before the optional trace, and report and trace paths that reach the same file
  are refused before the run starts.
- `--provider openrouter --upstream-provider <slug>` for that command, recorded in the run
  identity as a third-party route to the model; the default remains DeepSeek's own API.
- One-attempt Hronaut MCP pilot evidence (`docs/evidence/hronaut-mcp-pilot-01.*`).

## [1.1.3] - 2026-10-24

### Fixed

- Reject incomplete or overfilled task/driver/variant cells even when summaries are recomputed.
  Bind drivers and evidence kind to the report command, and real-agent drivers to the declared
  agent/model. Retain the existing schema and frozen evidence files.

### Added

- Document the one-task Hronaut MCP integration pilot and link it from CONTRIBUTING.
  The guide includes runnable BAR baseline commands, current adapter seams, validation cases,
  and the connection details needed before implementing a named adapter.

### Changed

- Update package, CLI, Studio and bilingual installation instructions to `v1.1.3`.

## [1.1.2] - 2026-08-31

### Fixed

- Keep all three checkpoint nodes in each Studio row equal in height and align their marker,
  percentage, and annotation tracks across the supported desktop viewport range.
- Allow long checkpoint IDs and the first-divergence annotation to wrap inside their own grid cells
  without overlap or horizontal overflow.

## [1.1.1] - 2026-08-31

### Fixed

- Correct the current-software quick start to clone `v1.1.1`, where the documented Studio exists,
  while retaining `v1.0.0` as the immutable research and evidence reproduction baseline.

## [1.1.0] - 2026-08-31

### Added

- Added a dependency-free, loopback-only `studio` command with the AlvenX product design language,
  preserved v1 evidence visualization, and an in-memory zero-key demo control.
- Bundled integrity-checked AlvenX masters, Instrument Sans, and a compact evidence fallback so the
  Studio remains functional from an installed wheel.

### Changed

- Normalize current software, runtime, Studio, and documentation identity as the `v1.1.0`
  presentation and maintenance closure release while preserving the unchanged `v1.0.0`
  research/evidence baseline.

## [1.0.0] - 2026-08-24

### Added

- Stable evidence schema `1.0` and protocol identifier.
- `verify` command for internal accounting, checkpoint, fixture-hash, and credential-field checks.
- `doctor` command that verifies the matching Chromium build and a live packaged fixture.
- Actionable exit code `2` when Playwright is installed without its matching browser binary.
- Python 3.11–3.13 unit CI, browser integration CI, evidence checks, and installed-wheel smoke tests.
- Versioned deterministic v1 oracle and calibration evidence.

### Changed

- Declared the tested local harness and CLI as v1 while retaining the unvalidated external-adoption
  question as an explicit project boundary.
- Updated packaging metadata, bilingual quick start, release documentation, and repository checks.

### Compatibility

- Phase 0 schema `0.2` evidence remains accepted by `verify`.
- Phase 0 schema `0.1` files remain historical artifacts but are outside the v1 compatibility promise.

[1.0.0]: https://github.com/AlbertXXuu/BrowserAgentRegression/releases/tag/v1.0.0
[1.1.0]: https://github.com/AlbertXXuu/BrowserAgentRegression/releases/tag/v1.1.0
[1.1.1]: https://github.com/AlbertXXuu/BrowserAgentRegression/releases/tag/v1.1.1
[1.1.2]: https://github.com/AlbertXXuu/BrowserAgentRegression/compare/v1.1.1...v1.1.2
[1.1.3]: https://github.com/AlbertXXuu/BrowserAgentRegression/releases/tag/v1.1.3
