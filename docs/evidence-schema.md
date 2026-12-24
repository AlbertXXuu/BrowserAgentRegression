# Evidence protocol v1

Protocol: `browser-agent-regression-controlled-ui-v1`

Schema: `1.0`

## Purpose

An evidence report records enough information to decide whether a candidate browser-agent system
regressed relative to a baseline on the same controlled tasks. The independent fixture checkpoints,
not an agent's self-reported success, determine the result.

## Stable fields

| field | meaning |
| --- | --- |
| `schema_version` | evidence shape; v1 emits `1.0` |
| `protocol_id` | frozen v1 task/variant/scoring protocol |
| `tool_version` | package version that wrote the report |
| `evidence_kind` | `synthetic-calibration` or `real-agent` |
| `created_at` | UTC creation timestamp |
| `task_ids` | evaluated task contracts |
| `command` | CLI experiment that produced the report |
| `environment` | Python, platform, Playwright, and browser versions |
| `fixture_sha256` | hashes for every task HTML and JSON manifest |
| `configuration` | run count, tasks, variants, and optional non-secret run identity |
| `attempts` | ordered checkpoints, first failure, bounded error, duration, and pass flag; `hronaut-mcp-deepseek` attempts also record `scored` |
| `summaries` | success counts/rates and failure-checkpoint counts by cell |
| `regressions` | negative candidate-minus-baseline deltas and localization agreement |

## Validation

`browser-agent-regression verify --report <path>` performs structural and semantic checks:

1. task and variant identifiers are declared and known;
2. every attempt contains exactly the ordered checkpoints for its task;
3. `first_failed_checkpoint` and `passed` agree with checkpoint/error evidence; an attempt with
   `scored: false` (written only by `hronaut-mcp-deepseek`) must instead carry all-false
   placeholder checkpoints, a null `first_failed_checkpoint` and an error, so it counts toward no
   failure checkpoint; for `hronaut-mcp-deepseek` the checkpoint values, `passed` and `scored`
   must be actual booleans and the duration a finite number. An omitted or null `scored` is
   rejected, except in the archived `hronaut-mcp-pilot-01.json`, which predates the flag and is
   recognized by its exact content;
4. the command determines the expected drivers: `reference` for `oracle`, both `reference` and
   `popup-blind` for `demo`/`calibrate`, or the single real-agent driver `<agent>/<model>` named
   by the run identity: `browser-use` for `deepseek`, `hronaut-mcp` for `hronaut-mcp-deepseek`;
   the evidence kind must also match the command. A `hronaut-mcp` identity must also name the
   negotiated MCP protocol, server and client, a `provider` of `deepseek` or `openrouter` with
   the `model_transport` and `thinking` values the adapter writes for that provider and
   exactly that provider's route fields (for `openrouter`: `model_route` matching the model, one
   requested upstream, `upstream_provider_fallbacks: false` and at most one observed upstream),
   a non-empty tool list with a SHA-256 schema digest, and positive, finite step, action and
   time limits, including the tool-call timeout;
5. every declared task/driver/variant cell contains exactly the positive integer run count,
   including failed attempts;
6. summaries and regressions recompute exactly from attempts;
7. fixture hashes match the bytes installed with the package; and
8. no `api_key`, `authorization`, or `token` field exists anywhere in the report.

Schema `0.2` reports from Phase 0 remain supported when their fixture hashes match the packaged
bytes. The earlier `phase0-slice-02` oracle/calibration reports retain different fixture hashes and
continue to be rejected against the current fixtures. Schema `0.1` is retained only as historical
provenance and is not part of the v1 compatibility promise.

## Reproducibility boundary

Pass/fail outcomes, fixture hashes, summaries, regressions, and first-failure localization should be
reproducible for the deterministic drivers. Wall-clock duration, UTC timestamp, OS description,
Playwright version, and browser version are expected to vary. Real-agent outputs may also vary and
must not be interpreted as deterministic evidence from a single run.

Coverage is checked against the report's declared tasks, variants, and repetitions. Verification
does not authenticate the original execution plan or prove that recorded attempts were independently
executed; v1 reports have no signed plan or unique repetition identities.

## Exit codes

- `0`: command completed and met its acceptance condition.
- `1`: experiment completed, but an oracle/calibration/agent acceptance condition failed.
- `2`: invalid input/evidence or runtime/setup failure.
- `130`: `hronaut-mcp-deepseek` was cancelled; every declared attempt was saved first.
