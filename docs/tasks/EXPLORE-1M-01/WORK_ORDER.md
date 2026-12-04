# EXPLORE-1M-01 Work Order

CONTRACT: v1.2 (gate별 개별 승인, BUNDLE_AUTHORIZATION 미사용)
BASE: 3bd5ae9a4841cfdb9191c8a7a0112fa58208d239 (ORDER-CONSTRAINT-01 merge commit)

---

## 0. 지위, 라벨, 유지 기록

0.1 이 계약은 구현 전용이다. 실데이터 준비·계산·결과 열람은 별도 EXPLORE-1M-01-RUN 계약에서만 한다. 이 작업은 저장소에 실데이터 사용 경로를 새로 만드는 변경이다.

0.2 결과 라벨(고정): EXPLORATORY, NOT_CONFIRMATORY, COSTS_ASSUMED, FEE_UNCONFIRMED, NOT_LIVE_READY, MARKET_CAPACITY_NOT_VERIFIED. 조건부: `order_rules.rule_labels`의 결과, dust 라벨(`ROUND_TRIPS_NOT_PAIRED_DUST`, `MODEL_VALUE_NOT_REALIZABLE`). `SYNTHETIC`은 실데이터 결과에 출력하지 않는다.

0.3 ECON-SCREEN-03 품질 규칙(`LOCKED_SPEC`, `bar_quality`, `pull_stage`, `quality_summary`)을 그대로 재사용한다. 이는 이 평가의 독립성이나 확증성을 뜻하지 않는다. 평가 구간은 M20을 고르는 데 쓰인 표본이다.

0.4 해석 한계:
- 선택에 쓰인 표본 안의 탐색이며 수익성·채택·실거래 준비의 근거가 아니다.
- 연 100%는 희망 목표, 낙폭 20%는 위험 선호 후보이며 둘 다 관측 비교 기준이다. 채택 기준이나 손실 상한이 아니고 손실 제한을 보장하지 않는다.
- 2024-04 이후 구간은 사용하지 않는다. 미열람·무오염이라고 단정하지 않는다.
- ECON-FWD-M20의 시작 기록·기간·코드·계약은 변경하지 않는다.
- 비용·체결·주문 규칙에는 가정이 섞여 있다(수량 단위, 최소 주문 판단 기준, 반올림, 계정별 수수료).

0.5 유지 기록(삭제·완화하지 않는다):
- 설계 확인 단계에서 보호 경로 조회가 guard에 차단되어 STOP했다.
- 그 조회에서 파이프 사용, 다른 호출과의 병렬 실행이라는 절차 이탈 2건이 있었다.
- 외부 검토본 v1 작성 말미에 읽기 전용 검사 6개(해시·바이트·줄바꿈·BOM·목록)를 순차가 아닌 병렬로 실행한 절차 이탈 1건이 있었다.
- 외부 검토본 v2 작성 중 같은 파일의 절 번호 참조 수정 3건을 순차가 아닌 병렬 편집 호출로 실행한 절차 이탈 1건이 있었다.
- 사용자가 제공한 PowerShell 출력(폴더명·파일 수·해시 문자열)은 사용자 제공 정보로만 취급하며 검증 근거가 아니다.
- 정정: 계정 조회만으로 수량 단위·반올림·최소 주문 판단 기준이 모두 해소되지는 않는다.
- 정정: ECON-FWD-M20은 "시작 기록 고정" 상태이며 "관측 중"이 아니다.

---

## 1. 식별과 범위

| 항목 | 값 |
|---|---|
| TASK_ID | EXPLORE-1M-01 (구현 전용) |
| 후속 계약 | EXPLORE-1M-01-RUN (별도 Work Order, 범위 밖) |
| BASE | 3bd5ae9a4841cfdb9191c8a7a0112fa58208d239 |
| ALLOWED_FILES | `docs/tasks/EXPLORE-1M-01/WORK_ORDER.md` (C1에서만, 사용자가 둔 정식 바이트 그대로), `src/moneylab/backtest/explore_1m.py` (신규), `tests/test_explore_1m.py` (신규) |
| PROTECTED_FILES | `docs/tasks/EXPLORE-1M-01/**` (C1 이후), 기존 `src/**`, 기존 `tests/**`, `docs/research_*`, `docs/public/**`, 다른 `docs/tasks/**`, `configs/**`, `.github/**`, `.claude/**`, `CLAUDE.md`, `README.md`, `pyproject.toml`, `requirements*.txt`, `data/**` |
| 범위 밖 | 실데이터 로드·준비·계산·결과 열람, RUN 스크립트 작성, CLI 변경, `data/**` 접근, 계정·API 키·주문, 패키지 설치, 기존 venv 수정 |

ALLOWED_FILES ∩ PROTECTED_FILES = ∅. Work Order 파일은 C1에서만 추가되고 그 뒤 보호된다.

1.1 허용 import (`explore_1m.py`):
- private: `moneylab.backtest.constrained_run._run` 하나뿐.
- 공개:
  - `constrained_run`: `opex_overlay`, `drawdown_record`, `ConstrainedResult`, `OpexOverlay`, `DrawdownRecord`, dust·라벨·상태 상수(`C_OK`, `C_NONPOSITIVE`, `INVALID`, `MDD_LABELS`, `DUST_AT_END` 등)
  - `order_rules`: `InputError`, `OrderRules`, `plan_buy`, `plan_sell`, `require_complete`, `rule_labels`, 규칙 관련 공개 타입·상수
  - `portfolio`: `simulate`, `RunConfig`, `EvaluationBoundary`, `evaluation_boundary`, `BacktestResult`
  - `costs`: `PRECISION`, `CostModel`, `LegCost`, `impact_bps_for_capital`
  - `data`: `BarSeries`, `DataIntegrityError`, `LookAheadError`
  - `ledger`: `DailyRow`, `Ledger`
  - `domain.bars`: `BarProvenance`, `bars_sha256`, `utc_iso`
  - `code_state`: `code_state_problems`, `classify_worktree`
  - `econ_screen`: `LOCKED_SPEC`, `ScreenSpec`, `bar_quality`, `pull_stage`, `quality_summary`, `PASS`, `INVALID`, `NOT_EVALUATED`
  - 표준 라이브러리: `dataclasses`, `decimal`, `datetime`, `fractions`, `hashlib`, `json`, `math`, `typing`
- 금지: `moneylab.providers` 전체, `subprocess`, `socket`, `http`, `urllib`, `requests`, 파일 입출력. 새 모듈은 파일을 읽거나 쓰지 않는다.
- 위 목록 밖의 private 이름(예: `order_rules._ratios`, `constrained_run._check_series`)은 쓰지 않는다. 필요한 검사는 새 모듈에서 명시적으로 다시 작성하고 시험한다.

1.2 기존 synthetic 전용 진입점(`simulate_constrained`, `compare`, `require_synthetic`)과 그 시험은 바이트 그대로 유지한다.

---

## 2. 소스 확인 사실 (BASE 3bd5ae9, CLAUDE_REPORTED)

계약은 아래 사실에 기대어 동작과 책임을 정한다. 구현 시작 때 소스가 이와 다르면 STOP하고 PROPOSED_ERRATA로 보고한다.

2.1 `econ_screen.ScreenSpec`(frozen dataclass)과 `LOCKED_SPEC`:
- `market = "KRW-BTC"`, `requested_start = 2017-01-01T00:00Z`, `requested_end = 2024-04-01T00:00Z`(배타적), `warmup_days = 120`.
- `last_signal_day`: 속성(property), `requested_end − 3일` = 2024-03-29T00:00Z.
- `first_signal_day(d0)`: 메서드, `d0 + 120일`. `g_start(d0)`: 메서드, `first_signal_day(d0) + 2일`.
- 품질 임계값: `q2_max = 1/200`, `q3_max = 1/100`, `q4_day_run = 3`, `q4_hour_run = 7`, `q4_max_events = 3`, `q7_max = 1/200`, `min_eval_days = 1825`.

2.2 `bar_quality(daily, hourly, spec)`: d0 = `daily.first_start`. 출력은 날짜·건수·비율·상태뿐이며 가격 값이 없다. 키: `d0`, `first_signal_day`, `last_signal_day`, `g_start`, `g_end`, `Q2`, `Q3`, `Q4`, `Q7`, `required`, `report_only_not_evaluated`, `last_tick_missing`, `volume_aggregation`, `evaluation_period`. 입력 타입을 검사하지 않는다. `pull_stage(checks)`는 `checks["day"]`, `checks["hour"]`가 없으면 KeyError를 내고 `passed`를 반환한다. `quality_summary(stage, bars)`는 `bundle_status`와 `required_all_pass`를 반환한다.

2.3 `data.BarSeries`:
- `__slots__ = ("_bars", "_starts", "_ends", "provenance", "market", "interval", "gaps")`. `provenance`·`market`·`interval`은 타입 주석이 없는 slot이다.
- 타입이 있는 접근: `bars`(tuple[Bar, ...]), `first_start`, `last_end`(datetime), `verify()`, `last_ended_by(t)`.
- `BarSeries.build`는 빈 입력과 섞인 interval·market을 거부한다. 기존 `constrained_run`은 interval·market을 `s.bars[0].interval`, `s.bars[0].market`으로 읽고, provenance는 `isinstance(prov, BarProvenance)`로 확인한다.
- 이 계약의 "interval", "market", "kind" 검사는 위 방식(타입이 있는 `bars[0]` 접근과 `BarProvenance` 확인)으로 수행한다. 슬롯 직접 접근에 의존하지 않는다.

2.4 `portfolio`:
- `RunConfig`(frozen): `rule`, `first_day`, `last_day`, `initial_cash`, `costs`, `scenario="E0"`, `fill_substitution="none"`, `confirm_delay`, `capacity_verified=True`. `__post_init__`가 규칙·시나리오·대체 규칙 이름, `first_day`·`last_day`의 UTC 00:00, `last_day ≥ first_day`, 양의 Decimal `initial_cash`를 검사하고 위반 시 ValueError를 낸다. `fill_substitution` 기본값이 `"none"`이므로 이 계약의 셀은 `"prereg_6_3"`을 명시한다.
- `evaluation_boundary(config) -> EvaluationBoundary(first_day, last_day, scenario, g_start, g_end, first_ref, valuation_end)`. 순수 계산이며 `valuation_end > g_end`이면 LookAheadError.
- `simulate(daily, hourly, config, *, real_permit=None)`: 자체 `localcontext(prec=PRECISION)`에서 `_simulate`를 부른다. `_simulate`의 첫 단계는 입력 검사(interval·market 불일치는 ValueError, kind가 fixture·synthetic이 아니고 `real_permit.admits(daily, hourly)`가 True가 아니면 DataIntegrityError, 이어서 `verify()`)이며, 이를 통과해야 평가 경계 계산·원장 생성·일별 루프로 들어간다. `hourly.last_end < valuation_end`이면 DataIntegrityError.

2.5 `costs`: `PRECISION = 50`. `CostModel(buy_fee_bps, sell_fee_bps, slippage_bps, fee_status, label, impact_bps, fee_basis)`; `CostModel.scenario(fee_bps, slippage_bps=0, impact_bps=0, fee_basis="inclusive")`는 `fee_bps ∈ {0, 5, 15, 25}`만 받는다. `impact_bps_for_capital(capital, ...) -> (iota_bps, capacity_verified)`.

2.6 `constrained_run`:
- `_run(daily, hourly, config: RunConfig, rules: OrderRules) -> ConstrainedResult`. 첫 동작은 `evaluation_boundary(config)`이며 kind·permit·설정 타입을 검사하지 않는다. 호출자의 Decimal 문맥에서 계산한다. 따라서 `_run`에 실데이터를 넘기는 검증 책임은 전부 새 진입점에 있다.
- `simulate_constrained`의 공개 경로는 `require_synthetic` → `_check_config` → `require_complete` → `_check_series` → `localcontext(PRECISION)` → `_run` 순서다(새 모듈은 이 private 검사 함수를 쓰지 않는다).
- `opex_overlay(b, opex_krw_per_month) -> OpexOverlay(opex_krw_per_month, t0, points, status, first_nonpositive_time, summary)`. t0 = `b.boundary.first_ref`, 점별 C = `row.equity − K`, 한 점이라도 C ≤ 0이면 status `C_NONPOSITIVE`, summary의 `final_equity_c`·`max_drawdown_c`·`mean_simple_return_c`가 `"INVALID"`, 이후 점의 수익률 사유는 `nonpositive_equity_after_opex`.
- `drawdown_record(initial_cash, rows, mdd_ref=0.20) -> DrawdownRecord(mdd_ref, points, first_reach_time, labels=MDD_LABELS)`.
- `InputError`는 `order_rules`에서 온다.

2.7 `providers.upbit` (RUN 스크립트만 사용, 새 모듈은 import 금지):
- `verify_candle_pull(pull_dir)`: 쓰기 호출 없음. 검사 범위는 `pull.json` schema·`status == "complete"`, 페이지 인덱스 순서, 페이지별 SHA-256(파일 = pull.json 기록 = meta 기록)·크기, meta와 pull.json의 index·file·params, HTTP 200, `pages/` 폴더 파일 집합, 저장 페이지 재생 보고서 = 저장 보고서, 모든 페이지 사용. `pull.json` 자체의 해시와 pull 폴더 최상위의 다른 파일은 검사하지 않는다. 재생에 쓰는 `pull_candles`의 쓰기 여부는 미확인이다(R-6).
- `export_bars(pull_dir, out_root, *, allowed_provenance, real_permit)`: `verify_candle_pull` 통과 후 `real_permit.allows_pull(doc, sha256_file(pull.json), out_root)`를 호출한다. 이후 출력 위치 규칙, report ok, 대상 디렉터리 부존재, 재생 일치, bar 존재를 확인한 뒤에야 쓰기를 시작한다. 결과는 `out_root/<pull_id>/`의 `bars_<interval>.jsonl`, `bars_manifest.json`, `SHA256SUMS.txt`.
- `backtest.bars_io.load_bars(bars_dir, *, real_permit)`: manifest 파싱 직후, 해시 검사 전에 `real_permit.admits_bars_dir(manifest)`를 호출한다. permit에는 경로가 전달되지 않는다. 이후 SUMS 목록·파일 해시, `sums[bars_file] == manifest.bars_sha256`, 다시 만든 내용 해시 = `manifest.bars_sha256`, 행 수를 검사한다. 쓰기 없음.

2.8 해시 대상 구분(서로 대체 불가): 03 기록의 디렉터리 해시(계산 방식 미확인, R-1) / `pull.json` 파일 SHA-256 / 페이지 SHA-256 / `bars_sha256`(bar 행 내용) / bars 파일 바이트 SHA-256(`SHA256SUMS.txt`) / 준비 기록 SHA-256 / 결과 바이트 SHA-256.

---

## 3. 고정 격자

3.1 공통: 규칙 `M20`, 시나리오 `E0`, `fill_substitution = "prereg_6_3"`, `initial_cash = Decimal(1000000)`(K0), 무레버리지. F = `LOCKED_SPEC.first_signal_day(d0)`, E = `LOCKED_SPEC.last_signal_day`, d0 = 일봉 계열의 `first_start`(RUN에서 데이터로 정해짐).

3.2 ι: `impact_bps_for_capital(Decimal(1000000))`의 첫 값. 자본 기준 모형 가정이며 시장 수용력 검증이 아니다. `RunConfig.capacity_verified`는 엔진 기본값을 둔다. 결과에는 `impact_model = "ASSUMED_CAPITAL_SCALED_1BP"`와 라벨 `MARKET_CAPACITY_NOT_VERIFIED`를 넣고, 엔진의 capacity 필드와 엔진 라벨은 복사하지 않는다.

3.3 주문 규칙 값:
- `min_order_krw = 5000`: DOC_PUBLIC, 출처 문자열 `https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04`. 판단 기준은 수수료 제외 주문 금액(UNCONFIRMED 모형 가정). 수수료 포함 최소 주문 검사는 하지 않는다.
- `qty_step = 1e-8`: UNCONFIRMED.
- `price_tick = 1000`: DOC_PUBLIC, 계산에 쓰지 않는 참고값. 과거 구간 전체의 실제 호가 규칙이라고 주장하지 않는다.

3.4 셀:

| 셀 | 경로 | 수수료 | κ | qty_step | 비교 |
|---|---|---|---|---|---|
| A0 | `portfolio.simulate` (무제약) | 25 bp inclusive | 5 bp | — | B0와만 |
| B0 (기준) | `_run` | 25 bp inclusive | 5 bp | 1e-8 | A0 대비 = 주문 제약 효과 |
| B1 | `_run` | 5 bp inclusive | 5 bp | 1e-8 | B0 대비 |
| B2 | `_run` | 25 bp on_top | 5 bp | 1e-8 | B0 대비 |
| B3 | `_run` | 25 bp inclusive | 10 bp | 1e-8 | B0 대비 |
| B4 | `_run` | 25 bp inclusive | 20 bp | 1e-8 | B0 대비 |
| B5 | `_run` | 25 bp inclusive | 5 bp | 1e-4 | B0 대비 |

모든 셀의 비용은 `CostModel.scenario(fee, κ, ι, basis)`로 만든다.

3.5 운영비 overlay C: C_k(t) = B_k의 거래 후 평가액(t) − K(t). K(t)는 `opex_overlay` 정의(t0 = R(F), D = UTC 달력 날짜 차이, K = M·12·D/365). 운영비는 B의 현금·수량·주문·신호·체결에 영향을 주지 않는다. 적용: C0–C5는 각 B에 월 5,000 KRW, B0에만 월 0 KRW와 10,000 KRW 추가. 엔진 실행 7회, overlay 8개.

3.6 `comparable_to_A0 = true`는 B0에만 붙인다. B1–B5와 A0의 차이는 주문 제약만의 효과가 아니라고 결과에 명시한다.

3.7 격자 변조 검출: `GRID`는 모듈 상수, `grid_sha256()`은 그 정규 JSON 바이트(5.8)의 SHA-256. 이 값을 모듈 상수 `EXPECTED_GRID_SHA256`, ComputePermit 결합값, RUN 승인값과 대조한다. 시험 파일은 셀별 값을 독립 리터럴로 가지고 GRID와 비교한다.

---

## 4. Permit 상태, 진입점, 내부 경로

4.0 공통 원칙:
- permit은 실행 범위를 제한하는 절차적 일관성 검사다. 암호학적 인증이 아니고 데이터의 진짜 출처를 입증하지 않으며 보안 경계가 아니다.
- 모든 판정은 외부 기대값(상수 또는 RUN 승인값)과 관측·계산값을 비교한다. 같은 값끼리의 자기 비교를 판정 근거로 쓰지 않는다.
- `code_state`와 디렉터리 이름 등 RUN 스크립트가 넘기는 값은 `RUN_SCRIPT_SUPPLIED`로 기록한다. 모듈의 독립 관측으로 표현하지 않는다. git 근거와 경로 검증 근거는 RUN 게이트 보고에 함께 제시한다.
- permit은 frozen dataclass이고, 상태 전이는 새 객체를 반환하는 공개 함수로만 한다. 진입점은 정확한 타입(`type(p) is X`)으로 확인한다. 이것은 코드 구조상 제한이며 보안 경계가 아니다.

4.1 상태 1 — `ExportPermit` (발급: `issue_export_permit`)
- 입력: RUN 승인값(interval별 `pull_id`·`pull.json` SHA-256, 출력 루트 경로, 실행 커밋), RUN 스크립트가 수집한 `econ_screen_pull_checks` 결과(`checks`)와 `code_state`.
- 발급 조건(어긋나면 `PermitError`, 첫 불일치 이름):
  1. `checks`가 dict, 키가 정확히 {"day", "hour"}, 각 값이 dict.
  2. `code_state_problems(code_state)`가 비어 있고 `code_state`의 커밋 = 승인 커밋.
  3. interval마다 `pull_json_sha256`·`pull_id` = 승인값, `interval == iv`, `provenance == "real"`, `market == LOCKED_SPEC.market`, (`requested_start`, `requested_end`) = `LOCKED_SPEC` 값의 `utc_iso`.
  4. `pull_stage(checks)["passed"]`가 True.
  5. 출력 루트 이름이 `explore_1m_01`.
- 메서드: `allows_pull(doc, pull_json_sha256, out_root)`는 doc이 dict, `provenance == "real"`, interval별 (`pull_id`, 전달 해시) = 승인값, market·요청 범위 일치, `out_root.name == "bars"`이고 `out_root.resolve().parent.parent` = 승인 출력 루트일 때만 True. `admits_bars_dir`·`admits`는 항상 False.

4.2 상태 2 — `LoadPermit` (전이: `register_exports(export_permit, manifests)`)
- 입력: 상태 1 permit, interval별 내보내기 manifest dict(RUN 스크립트가 내보내기 결과 디렉터리에서 읽어 전달).
- 등록 조건(어긋나면 `PermitError`):
  1. `type(export_permit) is ExportPermit`.
  2. `manifests`가 dict, 키가 정확히 {"day", "hour"}.
  3. interval마다 `schema == "moneylab.backtest.bars/1"`, `provenance == "real"`, `interval == iv`, `market == LOCKED_SPEC.market`, `source_pull.pull_id` = 승인 `pull_id`, `bars_file == f"bars_{iv}.jsonl"`, `bars`가 양의 정수, `bars_sha256`이 소문자 64자리 16진수.
- 등록되는 bars 해시는 준비 중 내보내기에서 계산된 값이다. 독립적인 사전 기대값이 아니며 그렇게 표현하지 않는다.
- 메서드: `allows_pull`·`admits`는 항상 False. `admits_bars_dir(manifest)`는 manifest의 provenance·interval·market·`source_pull.pull_id`가 승인값과 같고 `bars_sha256`이 등록값과 같을 때만 True.
- 책임 구분: `admits_bars_dir`는 경로를 받지 않으므로 manifest 식별과 내용 해시만 판정한다. 로드한 디렉터리가 `export_bars`가 만든 바로 그 디렉터리(`<출력 루트>/<prepare 단계>/bars/<pull_id>/`)라는 경로 검증은 RUN 스크립트의 책임이며 RUN 계약에서 정하고 RUN 게이트에서 보고한다. 로드 성공 시 `load_bars`가 manifest 해시와 bars 파일 바이트·다시 만든 내용 해시를 대조한다.

4.3 준비 기록 — `prepare_record(load_permit, checks, stage, exports, daily, hourly, code_state) -> bytes`
- 조건: `type(load_permit) is LoadPermit`; 두 series가 `BarSeries`이고 2.3 방식의 interval·market·`BarProvenance` 검사와 `verify()` 통과, 각 `provenance.bars_sha256` = 등록값.
- 내용: study ID `EXPLORE-1M-01`, GRID 해시, 승인 pull 식별, `checks` 요약, `pull_stage` 결과, interval별 내보내기 정보(디렉터리 이름 `RUN_SCRIPT_SUPPLIED`, bar 수, `bars_sha256`, bars 파일 SHA-256), `bar_quality(daily, hourly, LOCKED_SPEC)` 결과, `quality_summary(stage, quality)` 결과, d0·F·E, 전달받은 `code_state`(`RUN_SCRIPT_SUPPLIED`), 라벨, `bars_hash_origin = "COMPUTED_DURING_PREPARE"`.
- 출력: 5.8 규칙의 정규 JSON 바이트. 같은 입력이면 같은 바이트.

4.4 상태 3 — `ComputePermit` (발급: `issue_compute_permit`)
- 입력: RUN 승인값(고정된 준비 기록 SHA-256, interval별 bars 해시, GRID 해시, 실행 커밋), 준비 기록 바이트, RUN 스크립트가 수집한 `code_state`.
- 발급 조건:
  1. 기록이 bytes이고 SHA-256 = 승인값.
  2. 기록이 엄격한 JSON(중복 키·NaN·Infinity 거부)으로 파싱되고, study ID·GRID 해시·pull 식별·bars 해시가 상수 및 승인값과 같다.
  3. 기록의 `quality_summary.required_all_pass`가 True, `evaluation_period.status == "PASS"`, `pull_stage.passed`가 True.
  4. `grid_sha256()` = `EXPECTED_GRID_SHA256` = 승인값.
  5. `code_state_problems(code_state)`가 비어 있고 커밋 = 승인 커밋.
- 결합 값: 준비 기록 SHA-256, bars 해시, GRID 해시, d0·F·E.
- 메서드: `allows_pull`은 항상 False. `admits_bars_dir(manifest)`는 provenance·interval·`source_pull.pull_id`·market·`bars_sha256` = 결합값일 때 True. `admits(daily, hourly)`는 두 series의 provenance kind `real`, market, interval별 `bars_sha256` = 결합값일 때만 True(2.3 방식으로 읽음).

4.5 공개 진입점 — `run_explore(daily, hourly, permit, prepare_record_bytes) -> bytes`
- 고정 GRID만 실행한다. 셀·비용·규칙·운영비를 바꾸는 인자는 없다.
- 아래 1–10을 모두 통과하기 전에는 A와 B 어느 쪽 계산도 시작하지 않는다. 실패하면 `InputError` 또는 `PermitError`를 내며, 그 경우 `portfolio.simulate`, `_run`, `plan_buy`, `plan_sell`, `opex_overlay`, `drawdown_record`는 한 번도 호출되지 않는다.
  1. `type(permit) is ComputePermit`. 타입 확인만으로 허가된 것으로 보지 않는다.
  2. `prepare_record_bytes`가 bytes이고 SHA-256 = permit에 결합된 준비 기록 해시.
  3. 기록을 엄격한 JSON으로 파싱하고 study ID·GRID 해시·bars 해시·d0·F·E가 permit 결합값과 같다.
  4. 구조 검사(품질 함수에 넘기기 전): 두 입력이 `BarSeries`, provenance가 `BarProvenance`이고 kind `real`, `bars[0].interval`이 각각 `day`·`hour`, 두 `bars[0].market` = `LOCKED_SPEC.market`, 두 `verify()` 통과, 각 `provenance.bars_sha256` = permit 결합값.
  5. `permit.admits(daily, hourly)`가 True인지 명시적으로 확인한다.
  6. d0 = `daily.first_start`, F = `LOCKED_SPEC.first_signal_day(d0)`, E = `LOCKED_SPEC.last_signal_day`. 각 `utc_iso`가 기록값과 같다.
  7. `bar_quality(daily, hourly, LOCKED_SPEC)`를 다시 계산하고 JSON 정규화 결과가 기록의 품질 결과와 같다.
  8. `grid_sha256()` = `EXPECTED_GRID_SHA256` = permit 결합값.
  9. 셀별 설정 구성과 검사: 각 셀의 `CostModel.scenario(...)`와 `RunConfig(...)` 생성(생성자 ValueError는 `InputError`로 바꿔 낸다), 타입이 `RunConfig`·`CostModel`, 비용 값이 3.4와 같음, `require_complete(rules)` 통과와 규칙 값이 3.3과 같음, `evaluation_boundary(config)`의 `first_day`·`last_day`가 F·E와 같음, `hourly.last_end ≥ valuation_end`. 이 단계의 생성자·`evaluation_boundary` 호출은 순수 검증이며 A·B 계산이 아니다.
  10. 1–9 통과 후에만 `localcontext(prec=PRECISION)` 안에서 A0(`portfolio.simulate(..., real_permit=permit)`), B0–B5(`_run`), overlay, 낙폭, 매수보유, 보존 검사(5.5)를 수행하고 결과 바이트를 반환한다.
- `_run`은 kind·permit을 검사하지 않으므로 1–9가 `_run` 실데이터 입력의 유일한 보호다. 이 책임은 `run_explore`에 있다.

4.6 내부 경로 — `_evaluate(daily, hourly, cells, admitted=None)`
- synthetic 경로(`admitted is None`): 두 series의 provenance kind가 모두 `synthetic`일 때만 받는다. `cells`에는 시험용 명시 설정(비용 0 시나리오, `SYNTHETIC_UNCONSTRAINED` 규칙, 임의 qty_step·운영비 등)을 줄 수 있다. 이 경로는 시험 전용이며 실데이터를 받지 않는다.
- real 경로: `run_explore`가 4.5의 1–9를 통과한 뒤 만든 private `_Admitted`(series 식별자·bars 해시·GRID 해시 결속)가 있어야 받는다. `admitted`가 없거나 식별자·해시가 다르면 거부하고, `cells`가 GRID와 다르면 거부한다.
- `run_explore`는 real 경로로 고정 GRID만 넘긴다.
- 이것은 코드 구조상 제한이며 보안 경계가 아니다.
- T-H·T-E 등 계산 시험은 synthetic 경로를 쓰고, 실행 제한 시험(T-P1, T-P2)은 real 경로와 공개 진입점을 쓴다. 두 요구는 경로가 달라 서로 충돌하지 않는다.

4.7 RUN 스크립트의 역할(EXPLORE-1M-01-RUN, 범위 밖): 데이터 준비(`econ_screen_pull_checks`, `export_bars`, `load_bars`), 경로 검증, git 정보 수집, 이 모듈의 시험된 공개 함수 호출, 반환 바이트 저장만 한다. permit 판정·품질 판정·재무 계산 로직을 RUN 시점의 미시험 인라인 코드에 넣지 않는다. RUN 계약은 PREPARE와 COMPUTE를 별도 승인으로 나누며, COMPUTE 승인은 고정된 준비 기록 SHA-256과 bars 해시를 명시한다. RUN 시점에 처음 생성되는 bars 해시를 독립 검증된 기대값이라고 표현하지 않는다.

---

## 5. 결과 정의 (축소안)

5.1 평가 계열(A, B 각 셀): [K0(시각 없음), 행 0..n의 거래 후 `equity`]. 행 0이 R(F)에 없으면 계산 오류로 STOP한다. 진입 비용은 R(F) 행, 청산 비용은 마지막 행에 포함된다. V_n은 마지막 행의 `equity`이며 dust 평가분이 있으면 `MODEL_VALUE_NOT_REALIZABLE`을 붙인다.

5.2 C 계열(overlay별): [K0, 점 0..n의 `equity_c`].

5.3 필수 보고 항목:
- A·B 셀별: V_n, 누적 순수익률 V_n/K0 − 1, 연환산, MDD와 20% 첫 도달 시각(`drawdown_record`, 라벨 `NOT_A_LOSS_LIMIT`·`DAILY_OBSERVATION_ONLY`), 주문·거부 건수(A: `trades`·`unfilled`·`cancelled`; B: `orders`와 사유별 `refused`), 최종 현금, dust 수량·평가액, 수수료·κ·ι 합계.
- C overlay별: 월 운영비, 운영비 누계, overlay status, `first_nonpositive_time`, 최종 C, 누적 순수익률, 연환산, MDD.
- BH-A, BH-B.
- 관측 비교: `observed_annual_vs_100pct`, `observed_mdd_vs_20pct`(도달·초과 여부만 기록, 판정 아님).
- 연환산 = exp(ln(V_n/K0)·365/d) − 1, d = (R_n − R_0)의 초 ÷ 86,400, Decimal 정밀도 50.

5.4 INVALID 처리(값 대신 `{"status":"INVALID","reason":"<사유>"}`):
- A·B: V_n ≤ 0이면 누적 순수익률·연환산을 사유 `nonpositive_final_equity`로 INVALID. d ≤ 0이면 연환산을 사유 `nonpositive_duration`으로 INVALID. 어느 행이든 `equity` ≤ 0이면 MDD·20% 도달 시각을 사유 `nonpositive_equity`로 INVALID. V_n 자체는 값으로 보고한다.
- C: overlay status가 `C_NONPOSITIVE`이면 기존 summary(`final_equity_c`·`max_drawdown_c`가 `"INVALID"`)를 따르고, 이 계약이 추가로 계산하는 C의 누적 순수익률·연환산·MDD도 사유 `nonpositive_equity_after_opex`로 INVALID. `first_nonpositive_time`과 운영비 누계는 값으로 보고한다. overlay summary의 `mean_simple_return_c`는 보고하지 않는다(5.6).
- INVALID는 계산 오류 STOP과 다르다. 보존 검사 실패와 행 0 누락은 STOP이다.

5.5 보존 검사(순서 고정, 실패 시 결과 없이 STOP):
1. `Ledger.verify`(기존, 상대 1e-30).
2. 거래별 `cash_after`·`qty_after`를 같은 연산으로 재계산 → 정확 일치.
3. 저장값 연속성(`cash_before`·`qty_before` = 직전 after) → 정확 일치.
4. 행 `equity = cash + qty·price`를 같은 연산으로 재계산 → 정확 일치.
5. 전체 현금흐름 K0 − Σ지출 + Σ수령 = 최종 현금: |actual − expected| ≤ 1e-30 × max(1, |actual|, |expected|).
6. C = `equity` − K(t)를 같은 연산으로 재계산 → 정확 일치.
7. 연환산과 독립 Decimal 재계산: |actual − expected| ≤ 1e-40 × max(1, |actual|, |expected|).
5와 7은 허용오차 이내 일치이며 수학적 완전 일치라고 표현하지 않는다.

5.6 제외 항목: 회복 기간, 왕복 손익 조정, 노출 비율, 일별 log·단순 수익률 평균.

5.7 매수보유(새 Decimal 계산): BH-A = `costs.buy(K0, P_0)` → `costs.sell(q, P_n)`; BH-B = `plan_buy` → `plan_sell`(같은 CostModel·규칙, 거부·dust 표시). P는 A0 행의 가격이며 행 0 또는 행 n의 `price_source`가 `ref_close`가 아니면 비교 불가로 둔다. A0·B0와 같은 비용 조건에서만 계산한다.

5.8 JSON 직렬화: Decimal은 `format(x, "f")`, 시각은 `utc_iso`, NaN·Infinity 금지, `sort_keys=True`, `separators=(",",":")`, `ensure_ascii=True`, UTF-8, 끝 줄바꿈 없음. 해시 대상은 정확히 이 바이트다.

---

## 6. 오프라인 시험 (`tests/test_explore_1m.py`, 합성 데이터만)

- 시험 입력은 메모리 안에서만 만든다. doc·manifest·checks는 dict, provenance kind `real` 표기 series는 메모리 전용 시험 대역이다. 파일 fixture를 만들지 않고 `data/**`를 읽지 않는다.
- 호출 횟수 검사는 `explore_1m` 모듈 이름공간의 이름을 monkeypatch한 감시 함수로 한다. 시험이 직접 호출한 함수 자체의 호출 횟수를 0으로 요구하지 않는다.

| ID | 내용 |
|---|---|
| T-I | 새 모듈 AST의 import가 1.1 허용 목록 안이고 금지 목록·목록 밖 private 이름이 없다 |
| T-PE | `issue_export_permit` 발급 조건 1–5 각각 거부; `allows_pull` 판정; `admits_bars_dir`·`admits` 항상 False |
| T-PL | `register_exports` 등록 조건 1–3 각각 거부; 등록 후 `admits_bars_dir`는 등록 해시만 허용, `allows_pull`·`admits` 항상 False |
| T-PR | `prepare_record`: LoadPermit 아닌 입력 거부, 등록 해시 불일치 series 거부, 결정성, `bars_hash_origin`·`RUN_SCRIPT_SUPPLIED` 표기 |
| T-PC | `issue_compute_permit`: 기록 SHA·기록 필드·품질·평가 기간·`pull_stage`·GRID·code_state 불일치 각각 거부 |
| T-P1 | `run_explore` 사전 검증 1–9 각각의 실패(ExportPermit·LoadPermit 전달 포함): 예외 발생, `portfolio.simulate`·`_run`·`plan_buy`·`plan_sell`·`opex_overlay`·`drawdown_record` 호출 0회 |
| T-P1s | 4.5-4 구조 검사가 품질 함수보다 먼저: 잘못된 타입 입력에서 `bar_quality` 호출 0회 |
| T-PS | `portfolio.simulate`를 직접 호출하고 ExportPermit·LoadPermit을 `real_permit`으로 전달: 함수 진입은 허용되고 입력 검사 단계에서 `DataIntegrityError`로 거부되며, 평가 경계 계산·원장 생성·일별 루프로 들어가지 않는다(감시 지점은 구현이 입력 검사 뒤 첫 계산 단계 중에서 고른다) |
| T-P2 | `_evaluate`: real 입력에 `admitted` 없음·다른 식별자·다른 해시 거부, real 경로의 `cells` ≠ GRID 거부, synthetic 경로가 kind `real`·`fixture` 입력 거부 |
| T-P3 | 기존 `simulate_constrained`·`compare`가 real 입력을 여전히 거부 |
| T-G | GRID 독립 리터럴 일치, `EXPECTED_GRID_SHA256` 일치, monkeypatch 변조 검출 |
| T-H | synthetic 경로, 비용 0·비용 있음 손계산(100만 원): 수량 내림, 잔여 현금, 비용 |
| T-E | synthetic 경로, `SYNTHETIC_UNCONSTRAINED` 규칙 B = 같은 비용의 A(행 단위 정확 일치) |
| T-L | 보존 검사 1–7 통과와 각 검사의 위반 검출 |
| T-D | 최소 주문 거부로 생긴 dust, `dust_at_end`, 라벨 |
| T-O | 운영비 0 → C = B; 10,000 = 5,000의 2배; 달력 날짜 정의; overlay 전후 B 바이트 동일; `C_NONPOSITIVE`와 5.4 C 처리 |
| T-R | A·B INVALID(V_n ≤ 0, d ≤ 0, 행 equity ≤ 0), MDD·20% 도달 시각, 연환산 허용오차(0 근처 포함) |
| T-B | BH-A·BH-B 비용 각 1회, `ref_close` 아니면 비교 불가, BH-B 거부·dust |
| T-X | 결과 라벨(`SYNTHETIC` 없음, `MARKET_CAPACITY_NOT_VERIFIED`), `comparable_to_A0` |
| T-J | JSON 바이트 규칙과 해시 재현 |
| T-P | 호출자의 Decimal 정밀도를 바꿔도 결과 바이트 동일 |

---

## 7. 실행 환경과 검사 명령

7.1 고정 값(WORKSPACE_SETUP 승인문에서 확정):
- `<WT>`: 새 worktree 절대 경로(후보 `C:/MoneyLab-explore-1m-01`).
- `<PY>`: 인터프리터 절대 경로(후보 `C:/MoneyLab/.venv/Scripts/python.exe`). 설치·업그레이드·기존 venv 수정은 하지 않는다.
- `<RUNTMP>`: 검사 주기마다 새로 만드는 저장소 밖 디렉터리 `C:/mltmp/explore-1m-01-run/<LC 번호>/`. 이미 있으면 STOP한다.

7.2 import 경로: 인터프리터의 editable 설치가 다른 worktree를 가리킬 수 있으므로 모든 Python 실행에 다음을 둔다.
- 환경변수(해당 프로세스 한정): `PYTHONPATH=<WT>/src`, `PYTHONDONTWRITEBYTECODE=1`, `MYPYPATH=<WT>/src`(mypy만).
- `-P` 옵션으로 현재 작업 디렉터리를 import 경로에서 뺀다.
- 각 LC0에서 `moneylab.__file__`(신규 모듈이 있으면 `moneylab.backtest.explore_1m.__file__`도)이 `<WT>/src/` 아래인지 출력으로 확인한다. 다르면 STOP한다.

7.3 작업 디렉터리: Claude의 셸 작업 디렉터리는 다른 worktree일 수 있다. 모든 검사 명령은 작업 디렉터리에 의존하지 않도록 대상 파일·설정 파일·rootdir를 `<WT>` 기준 절대 경로로 준다. 실제 작업 디렉터리는 LC0에서 기록한다. `cd`, 파이프, 명령 연결은 쓰지 않고 순차로 실행한다.

7.4 검사 주기(LC) — 한 LC는 아래를 순서대로 1회 실행하며 시작 시 1을 소비한다:
- LC0: `<PY> -P --version`; import 위치 확인(7.2); `git -C <WT> rev-parse HEAD`; `git -C <WT> status --porcelain=v1 --untracked-files=all`; `<RUNTMP>` 생성.
- LC1: `<PY> -P -m pytest <WT>/tests/test_explore_1m.py --rootdir=<WT> -c <WT>/pyproject.toml -p no:cacheprovider --basetemp=<RUNTMP>/pytest -q -rA`
- LC2: `<PY> -P -m ruff check --no-cache --config <WT>/pyproject.toml --select E4,E7,E9,F <WT>/src/moneylab/backtest/explore_1m.py <WT>/tests/test_explore_1m.py`
- LC3: `<PY> -P -m mypy --config-file <WT>/pyproject.toml --cache-dir <RUNTMP>/mypy <WT>/src/moneylab/backtest/explore_1m.py`
- LC4: `git -C <WT> status --porcelain=v1 --untracked-files=all`, `git -C <WT> diff --name-only <C1>`; 변경·untracked가 ALLOWED_FILES의 신규 2개뿐인지, 바이트코드·캐시 파일이 저장소 안에 생기지 않았는지 확인.
- PRECOMMIT_AUDIT와 CLEAN_COMMIT_E2E도 같은 LC0–LC4만 실행한다. 로컬 전체 pytest는 실행하지 않는다.

7.5 판정:
- LC1은 신규 시험 파일만 검사한다. 신규 시험의 failed·error·skipped·xfailed·xpassed는 모두 실패다(`-rA` 요약으로 확인).
- ruff 위반, mypy 오류, 범위 밖 변경, import 위치 불일치는 실패다. 도구의 정보 메시지는 실패가 아니며 원문을 기록한다.
- 전체 회귀는 PR의 Windows CI로 확인한다. 기존 시험의 skip·xfail이 있다는 이유만으로 실패라고 판단하지 않는다.

---

## 8. Gate, 권한 범위, 예산, 승인 형식

8.1 순서: WORKSPACE_SETUP(1: worktree) → [사용자: 정식 계약 파일 수동 배치] → WORKSPACE_SETUP(2: 검증·C1) → IMPLEMENTATION(최대 4회차) → PRECOMMIT_AUDIT → COMMIT(Ci) → CLEAN_COMMIT_E2E → PUSH → PR_CI → [사용자 draft 해제] → MERGE → POST_MERGE_AUDIT → COMPLETE. 각 gate는 해당 승인문 하나만 수행하고 보고 후 멈춘다.

8.2 단계별 권한 범위:

| Gate | 네트워크 | 허용되는 쓰기 |
|---|---|---|
| WORKSPACE_SETUP(1) | 없음 | `git worktree add`(새 branch, `<WT>`) |
| WORKSPACE_SETUP(2) | 없음 | `git add`(Work Order 경로 1개), C1 커밋 |
| IMPLEMENTATION | 없음 | ALLOWED_FILES의 신규 2개, `<RUNTMP>` |
| PRECOMMIT_AUDIT | 없음 | `<RUNTMP>`만 |
| COMMIT | 없음 | `git add`(신규 2개, 경로 지정), Ci 커밋 |
| CLEAN_COMMIT_E2E | 없음 | `<RUNTMP>`, 저장소 밖 임시 clone 또는 worktree(승인문에 경로 명시) |
| PUSH | 승인된 git 통신: `origin` 원격 main 읽기(`git ls-remote`), 작업 branch push 1회 | 원격 branch 생성 |
| PR_CI | 승인된 GitHub 통신: draft PR 생성 1회, PR·CI 상태 읽기 | 원격 PR |
| MERGE | 승인된 GitHub 통신: PR·원격 main 읽기, merge commit 방식 merge 1회 | 원격 main |
| POST_MERGE_AUDIT | 승인된 git 통신: `git fetch origin main` 1회 | 로컬 원격 추적 ref |
| COMPLETE | 없음 | 없음 |

- 구현 단계(IMPLEMENTATION·PRECOMMIT_AUDIT·COMMIT·CLEAN_COMMIT_E2E)의 네트워크 금지는 위 표의 승인된 GitHub/Git 통신에 적용되지 않는다. 승인된 통신도 해당 gate의 승인문 범위 안에서만 한다.
- 로컬 `origin/main` ref 확인은 "로컬 추적 ref 확인"으로만 보고하며 현재 원격 main 확인이라고 표현하지 않는다. 현재 원격 main 확인은 PUSH·MERGE gate의 명시적 읽기 권한 안에서 `git ls-remote` 등으로 수행하고, BASE에서 움직였으면 STOP한다.

8.3 WORKSPACE_SETUP 절차:
- (1) worktree: 로컬 추적 ref `origin/main`이 BASE인지 확인(로컬 확인으로 보고, 다르면 STOP) → `git -C C:/MoneyLab-futval-v8-01-precheck worktree add -b <BRANCH> <WT> <BASE>` → `<WT>`의 HEAD·status 보고 → 멈춤. Claude는 보호 경로 `docs/tasks/EXPLORE-1M-01/`에 파일을 쓰지 않는다.
- 사용자: 정식 계약 바이트를 `<WT>/docs/tasks/EXPLORE-1M-01/WORK_ORDER.md`에 직접 둔다.
- (2) 검증·C1: 파일의 SHA-256·바이트 수가 승인값과 같은지, `git -C <WT> status`의 untracked가 그 파일 1개뿐인지 확인 → `git -C <WT> add docs/tasks/EXPLORE-1M-01/WORK_ORDER.md` → C1 커밋(메시지 `docs(task): add EXPLORE-1M-01 work order`, 저장소 지정 attribution 줄) → C1 SHA·tree·변경 파일 1개 보고 → 멈춤.
- guard·권한 확인 창은 승인문으로 대신하지 않는다.

8.4 예산:
- IA(구현 회차) 최대 4. 회차 시작 시 소비하며 파일을 쓰기 전에 STOP해도 소비된다.
- LC 최대 6(구현 4 + 감사 1 + E2E 1). IMPLEMENTATION 회차는 남은 LC가 3 이상일 때만 시작한다.
- 재승인으로 IA·LC가 다시 채워지지 않는다. 소진되면 STOP하고, 증액은 ACCEPTED ERRATA로만 한다.
- 횟수: C1·Ci 커밋 각 1, push 1, draft PR 생성 1, merge 1, POST_MERGE_AUDIT의 fetch 1.
- CI 관측: 최대 5400초·60회, 조회 간격 90초 이상. 한도를 넘는 조회는 하지 않으며 넘었다면 이탈로 기록한다.

8.5 실패 처리:
- IMPLEMENTATION 회차 안의 LC 실패: 같은 회차 안에서 다시 실행하지 않는다. 잔여 예산이 있으면 다음 회차 승인을 기다린다.
- PRECOMMIT_AUDIT 실패: 감사 안에서는 수정하지 않는다. 잔여 예산이 있으면 새 IMPLEMENTATION 회차 승인으로 돌아간다.
- 커밋 뒤 실패(E2E, CI, POST_MERGE_AUDIT): STOP. ACCEPTED ERRATA 없이는 수정하지 않으며, 수정은 amend 없이 새 커밋으로 한다.
- CI: Windows `pytest` job 통과 필수. Linux job 실패는 ORDER-CONSTRAINT-01(PR #66)에 기록된 기존 3건과 시험 ID·위치·내용·GOLDEN 값이 같을 때만 MERGE 승인문에서 개별 수락할 수 있다. 새 실패나 다른 GOLDEN 값은 수락하지 않는다.

8.6 승인 형식: 첫 줄은 `GATE_AUTHORIZATION: EXPLORE-1M-01 <GATE> WO@<C1 commit>`. C1 이전 gate는 `WO@` 대신 `WO_SHA256: <정식 바이트 SHA-256>`.

| Gate | 필수 필드 |
|---|---|
| WORKSPACE_SETUP(1) | BASE, WO_SHA256, WO_BYTES, WORKTREE, BRANCH, INTERPRETER, LOCAL_ORIGIN_MAIN_CHECK YES |
| WORKSPACE_SETUP(2) | WORKTREE, HEAD(BASE), WO_SHA256, WO_BYTES, USER_PLACED_WO YES |
| IMPLEMENTATION | ROUND(1–4), HEAD(C1), IA_REMAINING_BEFORE, LC_REMAINING_BEFORE |
| PRECOMMIT_AUDIT | HEAD(C1), FILES(신규 2개), LC_REMAINING_BEFORE |
| COMMIT | HEAD(C1), FILE_SHA256(신규 2개, 감사 보고값), COMMIT_MESSAGE |
| CLEAN_COMMIT_E2E | CI_COMMIT(Ci), TREE, E2E_PATH, LC_REMAINING_BEFORE |
| PUSH | CI_COMMIT, REMOTE, BRANCH, REMOTE_MAIN_READ YES |
| PR_CI | CI_COMMIT, PR_BASE(main), DRAFT YES, CI_WINDOW(5400 s / 60회) |
| MERGE | REPO, PR, HEAD_SHA, DRAFT_RELEASED_BY_USER YES, MERGE_EXECUTE YES, REMOTE_MAIN_EXPECTED, ACCEPTED_KNOWN_FAILURES(있으면 목록) |
| POST_MERGE_AUDIT | MERGE_SHA, PARENTS, TREE, FETCH_ONCE YES |
| COMPLETE | 수집된 근거만 사용, 추가 조회 없음 |

8.7 보고: 채팅으로만 한다. 값마다 GIT_VERIFIABLE / CLAUDE_REPORTED / INDEPENDENT를 붙인다. Claude가 실행한 결과를 INDEPENDENT로 쓰지 않으며 사용자 진술은 증거 등급이 아니다.

---

## 9. STOP 조건

- base·HEAD·tree, 로컬 추적 ref, 또는 승인된 읽기로 확인한 원격 main이 기대값과 다름.
- ALLOWED_FILES 밖 tracked 변경, PROTECTED 변경, 예상 밖 untracked 파일, 금지 import.
- import 위치가 `<WT>/src` 밖, `<RUNTMP>`가 이미 존재.
- guard 차단(DENY)·권한 거절·hook 오류. 다른 도구나 변형 명령으로 재시도하지 않는다.
- 시험·검사 실패, 예산 소진.
- 계약 모순 또는 소스 사실이 2절과 다름: 파일을 고치지 않고 PROPOSED_ERRATA로 채팅 보고.
- Work Order SHA-256·바이트 수 불일치.
- 실데이터 경로, 승인 범위 밖 네트워크, 계정·키·주문, 설치·venv 수정이 필요해짐.

---

## 10. 보존과 금지

10.1 보존(정리·삭제·변경 금지): 다른 branch·worktree, `C:/MoneyLab`의 미커밋 파일과 venv, 기존 실행 출력·run 폴더, `C:/mltmp/order-constraint-01*` 폴더, `C:/mltmp/explore-1m-01-review/`의 모든 검토본, `<RUNTMP>` 산출물, GOLDEN 근거, 동결 연구·사전등록·결과, ECON-FWD-M20 시작 기록, untracked·ignored 파일. GOLDEN 변경을 제안하지 않는다.

10.2 금지: `git add .`·`git add -A`, `--no-verify`, amend, force push, reset, stash, clean, restore, checkout(worktree add 제외), pull, 승인 없는 fetch, prune, guard·hook·settings 변경·우회, 메모리 변경, 세션 기록·`.env`·자격 증명·시장 데이터·연구 결과 열람, 비밀값·개인 정보 출력, 패키지 설치. 경로의 사용자 홈은 `~`로 쓴다. PR은 merge commit으로만 합친다.

10.3 연구 실행은 STOPPED 상태를 유지한다. 이 계약은 어떤 실데이터 처리도 승인하지 않는다.

---

## 11. 미결 사항

11.1 구현 전 조건:

| ID | 내용 | 시점 |
|---|---|---|
| P-1 | 검토본 수락과 정식 바이트 추출·발행 | WORKSPACE_SETUP(1) 전 |
| P-2 | BASE가 바뀌면 2절 소스 확인을 다시 함 | WORKSPACE_SETUP(1) 전 |
| P-3 | 해소: `LOCKED_SPEC` 이름·반환 형식(2.1) | — |
| P-4 | 해소: `simulate`의 permit 거부는 입력 검사 단계의 `DataIntegrityError`이며 그 뒤에야 평가 경계·원장·루프로 들어감(2.4). 감시 지점의 구체 선택은 구현에 둠 | — |
| P-5 | 해소: `RunConfig`·`CostModel`·`evaluation_boundary`·`_run` 서명과 BarSeries 접근 방식(2.3–2.6) | — |
| P-6 | `<WT>`·branch·`<PY>` 값 | WORKSPACE_SETUP(1) 승인문 |
| P-7 | 7.2의 `PYTHONPATH`가 editable 설치보다 우선해 `<WT>/src`가 실제로 import되는지 | 첫 LC0에서 출력으로 확인, 아니면 STOP |

11.2 RUN 전 조건(EXPLORE-1M-01-RUN 계약):

| ID | 내용 |
|---|---|
| R-1 (U1) | 03 기록 디렉터리 해시의 계산 방식. 기록값을 검증 완료로 인정하지 않음 |
| R-2 (U2) | d0와 F(데이터에서 `bar_quality`로 계산) |
| R-3 (U3) | 현재 pull 폴더의 파일 수·해시와 기록값의 일치. `verify_candle_pull`은 `pages/`와 `pull.json`만 검사하므로 별도 확인 필요 |
| R-4 | 승인할 `pull_id`·`pull.json` SHA-256 확정(03-RUN 기록값 사용 여부 포함) |
| R-5 | RUN 스크립트의 검토와 오프라인 시험 방법(permit이 real 전용이라 fixture 경로로 실데이터 경로를 끝까지 실행할 수 없음) |
| R-6 | `pull_candles` 재생에 쓰기가 없는지 |
| R-7 | 출력 루트 `data/processed/explore_1m_01/`, 로드 디렉터리 경로 검증 방법, PREPARE·COMPUTE 단계별 승인 형식 |
| R-8 | RUN 게이트에서 수집할 git·경로 근거의 형식 |
