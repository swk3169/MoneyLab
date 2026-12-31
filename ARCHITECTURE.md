# MoneyLab Architecture

This document describes the architecture that exists in the repository today and how mature each part is. It is
derived from the code, its import graph and the tests that enforce the dependency rules. Planned work is listed
separately and is not implemented.

> **Research stage. No live trading.** Order placement, wallet connection, private-key use, automated trading and
> real-money execution are not implemented. Results of the BT-1 to BT-3e backtest engine so far are synthetic
> (`SYNTHETIC / NOT_EVIDENCE`). The real-data studies judged so far (v0.4, VT-M60) did not pass, and the forward paper
> studies have no results yet. Nothing here is evidence of profitability.

Status labels used below:

| Label | Meaning |
|---|---|
| `IMPLEMENTED` | Working code with offline tests. |
| `PARTIAL / SYNTHETIC-ONLY` | Working code, exercised only on synthetic or fixture data so far. |
| `DESIGN_ONLY / INTERFACE_ONLY` | A design document or an abstract interface; no working implementation. |
| `NOT_IMPLEMENTED` | Does not exist in the repository. |

## 1. System Overview

MoneyLab is a Python quantitative research and backtesting platform. Its purpose is to test, under preregistered
rules, whether simple market strategies keep an edge after transaction costs, and to report a negative answer as
readily as a positive one.

Current scope:

- read-only market data access (Upbit public REST/WebSocket; Polymarket public API through synthetic fixtures),
  recording and deterministic replay;
- an offline, cost-aware backtest engine with verification and reporting, run on synthetic fixture data;
- a research layer: the v0.4 microstructure study pipeline and the MC-V06 Monte Carlo study of the v0.6 decision
  procedures;
- preregistered daily KRW-BTC study engines (VT-M60, LT-FWD-01, LT-FWD-02 DDC-20) and forward paper-study recorders
  that collect public candles once a day and record decisions and simulated fills (no orders), with hash files,
  an off-repository hash backup and a private read-only operations page (DASH-01);
- evidence labels, integrity hashes and an offline test suite in CI;
- a merge gate (`ops/agent_merge.py`) through which every agent pull request is merged (operating rules v3).

There is no live order path. The `execution` package defines the `ExecutionClient` interface. The only identified implementation is the simulated `PaperExecutionClient` in `paper/engine.py`. A live execution adapter exists only as a design in `docs/live_execution_design.md`; it is not implemented or validated.

## 2. Design Principles

- **Provider-neutral core.** Analysis code depends on `domain` types and on the abstract interfaces in
  `providers.base`, never on a concrete provider. Enforced by `tests/test_architecture_and_cli.py`.
- **Isolated backtest engine.** `backtest` (and `domain/bars.py`) must not import providers, research, paper, pnl,
  sizing, strategy, execution or network/subprocess modules, and `research` must not import `backtest`. Enforced
  by `tests/test_backtest_architecture.py`.
- **Net, not gross.** Fees, spread and slippage are subtracted before any decision; until the account fee is
  confirmed, the most expensive scenario (25 bp) is the default.
- **Preregistration and locked data.** Hypotheses, thresholds and splits are fixed before data is examined; test
  splits and holdout / forward vaults refuse re-opening.
- **Evidence labels.** Outputs carry labels such as `SYNTHETIC / NOT_EVIDENCE` or `NEGATIVE_EVIDENCE`, so
  synthetic or under-powered results are not reported as findings.
- **Integrity by default.** Raw data and run outputs are written atomically, hashed (SHA-256) and verified by
  separate read-only commands; runs never overwrite earlier outputs.
- **Fail visibly.** Provider errors are returned as diagnostics; HTTP 451/401/403 are not retried; access
  restrictions are not bypassed.

## 3. Component Architecture

```
                         cli (python -m moneylab ...)
                                   |
     +-------------+---------------+----------------+--------------+
     |             |               |                |              |
  scanner     paper / strategy   backtest        research      providers
     |        risk / sizing / pnl   |               |          (polymarket, upbit)
     |             |               |               |              |
     |             |      analytics, storage   analytics,         +--> recording
     |             |               |           storage            +--> paper (replay stream)
     v             v               v               v              v
  providers.base (interfaces)    domain (provider-neutral types)   core (http, errors,
                                                                   redaction, logging)
```

Arrows point from importer to imported package. `backtest` imports only `analytics`, `domain` and `storage`.
`knowledge` and `supervisor` are not shown in the diagram: `knowledge` imports no other MoneyLab package and calls
`git` read-only (`rev-parse`, `cat-file`) for source checks; `supervisor` imports only `knowledge`.

The diagram omits some dependencies: `paper` and `pnl` import `execution`, `research` imports `domain`, and `core`
imports `storage`. Section 9 records the `risk`/`strategy` cycle and the `providers`/`paper` dependency.

| Component | Package | Status | Notes |
|---|---|---|---|
| Core utilities | `core/` | `IMPLEMENTED` | HTTP client (timeout, retry, diagnostics), errors, secret redaction, logging. |
| Domain types | `domain/` | `IMPLEMENTED` | Markets, order books, trades, bars, events. No dependencies inside MoneyLab. |
| Storage | `storage/` | `IMPLEMENTED` | Atomic writes, raw / processed storage. |
| Upbit provider | `providers/upbit/` | `IMPLEMENTED` | Public REST candles and public WebSocket recorder; public market data only. |
| Polymarket provider | `providers/polymarket/` | `PARTIAL / SYNTHETIC-ONLY` | Real access returned HTTP 451 (error category "legal") in the development environment; the cause was not determined. Behaviour is verified on fixtures written from the official documentation. This is not real-market validation. |
| Recording / replay | `recording/`, `providers/*/recorder` | `IMPLEMENTED` | Shared recorder core, checksums, integrity verification, deterministic replay. |
| Scanner | `scanner/` | `PARTIAL / SYNTHETIC-ONLY` | Polymarket market scanner; exercised on fixtures. |
| Offline order-book simulation | `paper/`, `strategy/`, `risk/`, `sizing/`, `pnl/` | `PARTIAL / SYNTHETIC-ONLY` | Offline simulation of quoting strategies on fixtures and recordings. Not paper trading against a live venue. |
| Analytics | `analytics/` | `IMPLEMENTED` | Metrics, expected value, spot cost models. |
| Backtest engine | `backtest/` | `PARTIAL / SYNTHETIC-ONLY` | BT-1 to BT-3e: bars, cost model, fills, ledger, metrics, reports, evaluation boundaries, input identity, holdout / forward vault, monthly forward risk check. Tested on synthetic data only. |
| Daily study engines | `backtest/vt_m60.py`, `backtest/lt_fwd.py`, `backtest/lt_fwd_ddc.py`, `backtest/lt_fwd_eval.py`, `backtest/lt_fwd_ddc_eval.py` | `IMPLEMENTED` | Pure, offline step functions and evaluations defined by the frozen VT-M60, LT-FWD-01 and LT-FWD-02 preregistrations. VT-M60 was judged `NOT_MET`. |
| Forward paper-study recorders | `providers/upbit/lt_fwd_recorder.py`, `providers/upbit/lt_fwd_02_recorder.py`, `lt_fwd_commands.py`, `lt_fwd_02_commands.py` | `IMPLEMENTED` | Daily public candle collection, decision and simulated-fill records, hash files and commit markers. LT-FWD-01 runs in study mode; LT-FWD-02 is in its trial run. No orders. |
| Hash backup | `evidence/lt_fwd_hash_backup.py` | `IMPLEMENTED` | Copies the studies' hash files to a separate evidence repository (`docs/lt_fwd_hash_backup.md`). |
| Operations page | `dash/lt_fwd_dash.py` | `IMPLEMENTED` | DASH-01: private, local, read-only page of study health; shows no performance values; never deployed. |
| Merge gate | `ops/` | `IMPLEMENTED` | `agent_merge.py` (checks G1–G5 before merging), `freeze_check.py`, `policy.py`. A development-process tool, not a runtime component. |
| v0.4 research pipeline | `research/` | `IMPLEMENTED` | As-of features, labels, time-ordered splits with a test lock, statistics. Project documents report application to one real Upbit session and a REJECT decision; raw data and run outputs are not stored in Git for independent re-verification. |
| MC-V06 Monte Carlo study | `research/v06/` | `IMPLEMENTED` | Synthetic data generating processes, v0.6 procedures, operating-characteristic study. Complete; result MIXED / DESIGN-INFORMATIVE. |
| Research report conformance | `research/report_conformance.py`, `research/report_schema.py` | `IMPLEMENTED` | Deterministic structural checks of a research gate report against a preregistration profile. A pass means structural conformance only; it does not check that values or labels are right. |
| Knowledge records and context | `knowledge/` | `IMPLEMENTED` | Git-tracked immutable JSON records in `knowledge/records/` (format: `knowledge/SCHEMA.md`): validation, deterministic queries and context packets marked `DATA_NOT_INSTRUCTIONS` (`knowledge/CONTEXT_CONTRACT.md`). Read-only; no write API. |
| Supervisor proposals | `supervisor/` | `IMPLEMENTED` | Deterministic research task proposals built from a context packet, marked `NON_AUTHORITATIVE_PROPOSAL` (`docs/supervisor_proposal_contract.md`). A proposal is not a Work Order or an authorization; the package has no execution, dispatch, trading, file-write or network capability. |
| Execution | `execution/` | `DESIGN_ONLY / INTERFACE_ONLY` | Abstract interface and order / fill types (2 files, 77 lines). Only identified implementation: simulated `PaperExecutionClient` in `paper/engine.py`. Live adapter: design only (`docs/live_execution_design.md`). |
| Live trading | - | `NOT_IMPLEMENTED` | No order placement, wallet or key handling. |

## 4. Backtest Data Flow

The offline pipeline, as run by `examples/synthetic_backtest_demo.py`:

```
tests/fixtures/upbit_candles_backtest_synthetic.json   (synthetic linear prices, meta.synthetic = true)
        |
        |  candles-pull --source fixture   (scripted session, no network)
        v
  candle pull dir: pages/NNNN.json + pull.json  (SHA-256 per page; candles-verify replays it)
        |
        |  bars-export   (fixture provenance only; output root must end in -fixture)
        v
  bars dir: bars_<interval>.jsonl + bars_manifest.json (bars_sha256) + SHA256SUMS.txt
        |
        |  backtest --rule sma20 --scenario E0 --fee-bps 25 --settings configs/backtest_costs.toml
        v
  run dir: daily.jsonl, orders.jsonl, trades.jsonl, metrics.json, result.json,
           manifest.json (code state, input identity, result_sha256), SHA256SUMS.txt
        |
        |  backtest-verify   (read-only: files, inputs, identity, settings, code, reproducibility,
        |                     accounting, boundary, engine self-check)
        v
  backtest-report --seed --b1-draws   (metrics and benchmarks; only for a verified run)
        |
        v
  backtest-report-verify   (read-only; re-verifies the run as well)
```

Determinism. The bar hashes and the run files `daily.jsonl`, `metrics.json`, `trades.jsonl` and `orders.jsonl`
are identical across independent runs of the same configuration. The existing result integrity hash
(`result_sha256`) includes timestamp-bearing provenance (pull and bar directory names) and is therefore not a
cross-run deterministic identifier; it is a per-run integrity value that `backtest-verify` checks.

Code state. Every run records the Git commit and a classified working tree (`backtest/code_state.py`). Verification
fails its `code` check if tracked files changed or execution-relevant untracked files exist, and reports are only
built for runs that verify. A clean Git checkout with an editable install is therefore required for the full
pipeline.

## 5. Research / Evidence Flow

```
preregistration (docs/, configs/)  --SHA-256 pinned-->  study pipeline
        |                                                     |
        |                                    train / validation statistics
        |                                                     |
        +------------------------------------> test split opened once (research-final)
                                                              |
                                                     labelled decision
                         (e.g. NEGATIVE_EVIDENCE, RESEARCH_MORE, PAPER_CANDIDATE, REJECT)

procedure validation:  synthetic DGPs --> v0.6 procedures --> Monte Carlo operating characteristics (MC-V06)
```

Research status:

| Item | Status |
|---|---|
| v0.4 real-data microstructure study (Upbit KRW-BTC, one 6-hour session) | **REJECT** after costs: predicted moves far smaller than round-trip costs. |
| Backtest BT-1 to BT-3e | Implemented; results on synthetic data only, `SYNTHETIC / NOT_EVIDENCE`. |
| MC-V06 | Complete. **MIXED / DESIGN-INFORMATIVE.** The futility procedure was anti-conservative at the boundary (rejected more often than nominal) in the synthetic settings; the cause is unresolved, so its validity remains open. |
| BT4 | **Design only** (BT4-DESIGN-01). Its readiness label READY_WITH_CAUTION refers to proceeding with that design work, not to live-trading readiness. No BT4 freeze or implementation has been performed. A post-hoc futility diagnostic record exists; it publishes no result values and is not a completed formal validation. |
| v0.6 preregistration | Draft, not frozen. |
| VT-M60 (volatility-targeted daily KRW-BTC) | Frozen 2026-12-19, judged once on its validation period: **NOT_MET**. Result record: `docs/research_vt_m60_result.md` (values as reported in `docs/research_lowturn_preregistration.md`). |
| LT-FWD-01 (forward paper study) | Frozen preregistration; running since R 2026-12-27 (`docs/lt_fwd_01_readiness_record.md`). Interim reports at days 90/180/270 are report-only; final judgment at day 365. No results yet. |
| LT-FWD-02 DDC-20 (forward paper study) | Frozen preregistration; trial run since 2026-12-29; study start not yet recorded (`docs/lt_fwd_02_study_start_prep.md`). |
| Research reference snapshots (`docs/context/`, e.g. ML-CTX-016 to 019) | Reference only; their new candidates are not adopted, approved or implemented. |
| BT-5 (real-data backtest through `bars-export`), BT-6 (forward evaluation in the backtest engine) | Not started. |
| Live trading | Not implemented. |

## 6. Quality & Reproducibility Controls

| Control | Where |
|---|---|
| Offline test suite (no network by default; `-m network` is opt-in) | `tests/`, `pyproject.toml` |
| Dependency-boundary tests | `tests/test_architecture_and_cli.py`, `tests/test_backtest_architecture.py` |
| Repository hygiene test (secrets, personal paths) | `tests/test_repo_hygiene.py` |
| Lint (ruff, rule set `E4,E7,E9,F`) and scoped type check (mypy on `execution`, `pnl`, `scanner`, `sizing`) | Windows CI job, `pyproject.toml` |
| Branch coverage measured (no threshold) | Windows CI job |
| Experimental Linux job (non-blocking) | `.github/workflows/ci-tests.yml` |
| Pinned requirements, deterministic seeds | `requirements*.txt`, seeded procedures |
| Atomic writes, SHA-256 manifests, read-only verify commands | `storage/atomic.py`, `*-verify` commands |
| Code-state pinning of backtest runs | `backtest/code_state.py` |
| Development process (operating rules v3): fail-closed agent guard, merge gate with Windows CI and an independent review of the exact PR head, freeze check for preregistrations; earlier work used immutable Work Orders with ERRATA and human authorization gates (historical) | `.claude/`, `src/moneylab/ops/`, `CLAUDE.md`, `docs/agent_workflow.md`, `docs/tasks/` |

The development-process controls govern how changes are made; they are not runtime components.

## 7. Repository Structure

```
src/moneylab/
  cli.py, __main__.py   CLI entry point
  core/                 HTTP client, errors, redaction, logging
  domain/               provider-neutral types
  providers/            polymarket/, upbit/ clients, parsers, recorders, candle collection
  recording/            shared recorder core
  storage/              atomic writes, raw / processed storage
  analytics/            metrics and cost models
  backtest/             backtest engine, reports, segments, vault, risk check; VT-M60 and LT-FWD study engines
  research/             v0.4 pipeline; v06/ Monte Carlo study; report conformance checks
  lt_fwd_commands.py, lt_fwd_02_commands.py   LT-FWD-01 / LT-FWD-02 CLI commands
  evidence/             hash backup of forward-study evidence
  dash/                 DASH-01 private read-only operations page
  ops/                  merge gate, freeze check, rule-file policy
  strategy/, risk/, sizing/, paper/, pnl/, scanner/, display/
  knowledge/            knowledge records: load, validate, query, context packets
  supervisor/           read-only, non-authoritative research task proposals
  execution/            interface only; live adapter not implemented
examples/               synthetic_backtest_demo.py (offline pipeline demonstration)
tests/                  offline tests; synthetic fixtures (provenance in tests/fixtures/README.md)
configs/                backtest cost settings, preregistered study configuration
docs/                   design, preregistration, evidence review, Work Orders
  history/              earlier README development notes (historical record)
  research-intake/      non-authoritative research notes; not requirements or evidence
knowledge/              Git-tracked knowledge records (records/), SCHEMA.md, CONTEXT_CONTRACT.md
```

## 8. Current Boundaries / Non-Goals

Current boundaries:

- No live trading, order placement, wallet connection or private-key handling.
- The BT-1 to BT-3e backtest engine has run on synthetic data only. Real-data evidence so far comes from the v0.4
  study and the VT-M60 judgment (both did not pass); the forward paper studies have no results yet.
- Polymarket is fixture-only (HTTP 451 in the development environment). No access-restriction bypass is
  implemented, by design.
- Account fees are unconfirmed; decisions use a conservative 25 bp assumption.
- The v0.6 statistical procedures are still being validated, and the v0.6 preregistration is not frozen.

Planned / future (`NOT_IMPLEMENTED`; nothing below exists in the repository):

- a policy and risk engine;
- worker agents and tools;
- supervisor functions beyond read-only, non-authoritative research task proposals;
- an autonomous research loop;
- paper trading against a live venue before any live-readiness work;
- human capital and risk approval gates for any real-money step.

## 9. Known Documentation Discrepancies

Recorded here; this section does not change the other documents. Item 1 is a resolved record; items 2 to 4 remain open:

1. (Resolved) DOCS-VISION-01 replaced the README diagram: it no longer groups `backtest` as a general `domain`
   consumer and shows its synthetic-only path. The enforced boundary is unchanged: `backtest` may import only
   `analytics`, `domain` and `storage`, and has its own strategy rules, cost model and metrics.
2. `CLAUDE.md` states that profitability metrics are computed in `analytics/metrics.py` and shared by backtest,
   paper and live. In the code, `backtest/metrics.py` computes the backtest metrics and reuses only
   `analytics.metrics.max_drawdown`; there is no live path. The sharing is partial.
3. `risk` and `strategy` import each other (`risk` uses `strategy.base.Signal`; `strategy` uses
   `risk.inventory.reservation_price`).
4. `providers` imports `paper`: the Upbit recorder verification replays order books through
   `paper.book_stream.ReplayBookStream`, while `paper` imports `providers.base`.
