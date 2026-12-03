# Work Order: ECON-SCREEN-V06-03-IMPL — Q7 가격 필수 분리, 거래량 보고 전용 진단, 결측 Bar 사용 보고, 03 식별 연결

이 파일은 불변이다. 발행(C1) 후 수정하지 않는다. 계약 변경은 docs/tasks/ECON-SCREEN-V06-03-IMPL/ERRATA-<NNN>.md(ACCEPTED)로만 한다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.3
WORK_ORDER_ID: ECON-SCREEN-V06-03-IMPL
TASK_ID: ECON-SCREEN-V06-03-IMPL
TITLE: ECON-SCREEN-V06-03 제한 구현(사전등록 13절 2단계)
VERSION: 1.0
STATUS: ISSUED
CANONICAL_BASE_SHA: 81caf03c62e2f7ce7eefd21f093774b4fae86775 (branch codex/econ-screen-v06-03, 03 사전등록 고정 C2)
CANONICAL_BASE_TREE: ed84e37ffc47f1843732d6355e4fe211d41d000a
ENTRY_HEAD: 81caf03c62e2f7ce7eefd21f093774b4fae86775 (branch codex/econ-screen-v06-03)
ENTRY_TREE: ed84e37ffc47f1843732d6355e4fe211d41d000a
TARGET_BRANCH: codex/econ-screen-v06-03-impl
TARGET_WORKTREE: C:/MoneyLab-futval-v8-01-precheck (재사용. .venv의 editable 설치가 이 worktree의 src를 가리킨다)
WORKSPACE_METHOD_EXCEPTION: 이 task의 WORKSPACE_SETUP에 한해 TARGET_WORKTREE에서 CANONICAL_BASE_SHA를 기준으로 git switch -c codex/econ-screen-v06-03-impl을 1회 실행한다. 다른 task에 적용되지 않는다.
GIT_HOST_WORKTREE: C:/MoneyLab-gov-automation-03
PYTHON: C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe (재사용. 설치·갱신 없음)
PREREGISTRATION_PATH: docs/research_econ_screen_v06_03_preregistration.md
PREREGISTRATION_SHA256: bf6abdcd8cf1f46f72399dd75b46927f308f79c0c09aaf0f569a0edd925fa737
PREVIOUS_TASKS: ECON-SCREEN-V06-01 계열(중단 종결), ECON-SCREEN-V06-02 계열(IMPL C2 417227fa6d609ad9c546e053cd5ea3c309b440b3, RUN PREPARE 품질 STOP 중단 종결), ECON-SCREEN-V06-03(사전등록 고정, Work Order C1 e5a668c4e33ed6fa65fa4ed52588db1c6f10c621, CLOSEOUT_REPORT_PASS). 그 기록은 바꾸지 않는다.

WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: NOT_APPLICABLE
REQUIRED_CI_CHECKS: NOT_APPLICABLE
BUNDLE_ELIGIBLE: YES
BUNDLE_MAX_RANGE: IMPLEMENTATION..CLEAN_COMMIT_E2E
EVIDENCE: 이 task의 모든 실행 출력은 SYNTHETIC / NOT_EVIDENCE다. 실제 pull·원본·산출물은 열지 않는다.

## GATE_SEQUENCE

GATE_SEQUENCE: CONTRACT_REVIEW -> WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> CHANGE_REVIEW -> CLOSEOUT_REPORT

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- 단일 gate 승인 형식
  - WORKSPACE_SETUP: GATE_AUTHORIZATION: ECON-SCREEN-V06-03-IMPL WORKSPACE_SETUP WO_SHA256=<64 hex> WO_BYTES=<n> WO_LF=<n>
  - 그 밖: GATE_AUTHORIZATION: ECON-SCREEN-V06-03-IMPL <GATE> WO@<C1 SHA>
- 묶음은 docs/tasks/README.md §14 BGA-0–BGA-10을 따른다. 구간은 BUNDLE_MAX_RANGE 안이다. gate마다 보고하고 전진 조건을 다시 확인해 통과하면 다음 gate로 간다.
- CONTRACT_REVIEW, WORKSPACE_SETUP, CHANGE_REVIEW, CLOSEOUT_REPORT는 묶지 않는다.
- 프로젝트 저장소의 git commit은 C1(WORKSPACE_SETUP)과 C2(COMMIT gate) 각 1회만 허용한다. 시험이 tmp_path 안에 만드는 임시 저장소의 커밋은 프로젝트 커밋이 아니다.
- settings·guard 승인 창은 사용자가 그 창에서 따로 승인한다. BGA는 그것을 대신하지 않는다.
- 상태 변경은 각각 별도 호출로 한다. 검사 명령 뒤에 파이프·자르기·리디렉션·다른 명령을 붙이지 않는다. 실패를 숨기는 연결(|| true, ; true 등)을 쓰지 않는다. 표준입력 heredoc은 명령 본문의 입력 전달이며 출력 리디렉션이 아니다.
- 이 Work Order는 TASK_COMPLETE를 선언하지 않는다.

## ABSOLUTE_RULES

ABSOLUTE_RULES:
- 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, docs/tasks/README.md)과 고정된 03 사전등록이 우선한다. 충돌하면 STOP한다.
- 01·02 사전등록·계약·중단 기록은 바꾸지 않는다. 02의 Q7 INVALID는 02에서 그대로 유효하며 이 작업은 01·02를 재개하지 않는다.
- 03은 품질 결과를 안 뒤의 사후 설계다(03 사전등록 0.2절). 이 구현은 그 지위를 바꾸거나 데이터 품질을 입증하지 않는다.
- 실거래·주문·지갑·키·자금은 범위 밖이다.

## GOAL

GOAL: 03 사전등록 13절 2단계의 제한 구현만 한다.
- G1 Q7 필수 판정을 시가·고가·저가·종가 정확 일치로 분리한다(5절).
- G2 같은 비교 가능일의 거래량 집계 불일치를 보고 전용 volume_aggregation으로 기록한다(5절).
- G3 마지막 틱 시각 결측 Bar의 체결·평가 사용을 계산이 끝난 원장과 Bar 시리즈로 사후 집계한다(8.1절).
- G4 연구 식별값을 고정된 03 값으로 연결하고, CLI 도움말·기본 경로 표시를 맞춘다.
- G5 합성 회귀 시험.
simulate·체결·평가·비용·전략·B1·SCREEN_FLAG·다른 품질 기준과 임계값·permit·품질 결속·원자적 잠금·root 고정·사전 검증 순서·커밋 일치 검사·RUNWATCH는 바꾸지 않는다.

## BACKGROUND

BACKGROUND:
- 02 PREPARE에서 Q7이 INVALID(44/2331)였고, 이후 읽기 전용 조사로 44일 모두 거래량 단독 불일치, 시가·고가·저가·종가 불일치 0일이 확인됐다(03 사전등록 0.2절).
- 4전략의 신호·체결·평가·비용·B1·SCREEN_FLAG는 거래량·체결대금·timestamp를 쓰지 않는다(코드 추적, 03 사전등록 5절 필드 구분).
- 이 구현은 가격·성과 결과를 보고 한 변경이 아니다. 두 pull 재사용 검증·prepare·선별 실행은 후속 실행 계약 범위다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- WORKSPACE_SETUP
  - F0 출력(PRESERVATION_CHECK, 상태 변경 전 첫 호출)
  - 진입 확인: HEAD·tree·branch = ENTRY, clean, TARGET_BRANCH의 로컬 branch와 로컬 원격추적 ref(refs/remotes/origin/codex/econ-screen-v06-03-impl) 부재(원격 서버는 조회하지 않는다), docs/tasks/ECON-SCREEN-V06-03-IMPL 부재, 03 사전등록 blob 내용 SHA-256 = PREREGISTRATION_SHA256, data/ 파일의 이름·크기·SHA-256 목록(내용은 열지 않음)
  - git -C C:/MoneyLab-futval-v8-01-precheck switch -c codex/econ-screen-v06-03-impl 81caf03c62e2f7ce7eefd21f093774b4fae86775 1회
  - Work Order를 승인 바이트로 Write 1회, 작성 파일 대조
  - git -C C:/MoneyLab-futval-v8-01-precheck add -- docs/tasks/ECON-SCREEN-V06-03-IMPL/WORK_ORDER.md 1회
  - 커밋 전 확인(staged 경로·내용 SHA-256·diff --cached --check) 후 C1 커밋 1회
  - 종료 시 PRESERVATION_CHECK
- IMPLEMENTATION(진입: HEAD = C1, clean)
  1. 수집 baseline(소스 변경 전, 읽기 전용)
     - 재사용 후보: 세션 기록 11073번째 줄의 도구 호출(2026-11-20T11:05:40Z)의 결과 tool-results/btkdznsdq.txt
     - 재사용 조건(모두 확인될 때만): (a) 그 호출의 command 문자열이 COLLECT_COMMAND와 같음, (b) 그 결과가 해당 파일로 저장됐다는 도구 결과가 세션 기록에 있음, (c) 파일의 ID 줄이 정확히 3,347개이고 모두 "tests/<경로>::<이름>" 형식이며 끝 요약 줄이 "3347/3348 tests collected (1 deselected)"로 시작함, (d) 그 호출 이후 02-IMPL C2(417227fa6d609ad9c546e053cd5ea3c309b440b3) 커밋 호출 전까지 세션 기록에 src/·tests/ 경로의 Edit·Write 도구 호출이 없음, (e) git diff 417227fa6d609ad9c546e053cd5ea3c309b440b3 81caf03c62e2f7ce7eefd21f093774b4fae86775 -- src tests가 비어 있음
     - 하나라도 확인할 수 없으면 파일 시각으로 대신하지 않고, 소스 변경 전에 COLLECT_COMMAND를 1회 실행해 그 출력을 baseline으로 쓴다
  2. T7 기준값: 소스 변경 전에 GOLDEN_COMMAND를 정확히 1회 실행하고 출력 두 줄(GOLDEN_COMBOS, GOLDEN_SHA256)을 기록한다. 다시 실행하지 않는다.
  3. ALLOWED_FILES만 Edit·Write로 수정한다.
  4. PYTEST_TARGET, RUFF, MYPY가 통과할 때까지 FAILURE_RULES 안에서 수정·재실행한다.
  5. 4단계(PYTEST_TARGET·RUFF·MYPY)의 검사가 모두 통과한 뒤 PYTEST_FULL을 백그라운드로 1회 실행하고 완료 알림을 기다린다.
  6. 종료 기준: 변경 ⊆ ALLOWED_FILES. 작업 파일 해시 집합 W와 stage될 내용 해시 집합 S를 기록한다.
- PRECOMMIT_AUDIT(읽기와 감사만)
  - 실제 변경 경로 집합을 확정하고(⊆ ALLOWED_FILES) 그 집합으로 W·S를 기록한다. git diff --check exit 0, PROTECTED diff 0, 예상 밖 untracked 0
  - BGA-8 (A): COLLECT_COMMAND 1회, baseline 대비 감소한 ID 0, ALLOWED_FILES 밖 시험 파일 변경 0, skip·skipif·xfail 추가 0
  - BGA-8 (B): "독립 검토 필요"로 보고하고 CHANGE_REVIEW에서 다룬다
  - 기존 단정 변경 목록(파일·행·이유)과 TEST_RULES 부합 여부, D1–D6 spot check, T7 상수 = IMPLEMENTATION 2단계(GOLDEN_COMMAND)의 GOLDEN_SHA256, W·S 불변
- COMMIT(독립 gate)
  - git -C C:/MoneyLab-futval-v8-01-precheck add -- <PRECOMMIT_AUDIT에서 확정한 실제 변경 경로 명시> 1회
  - 커밋 전 필수 확인: staged 경로 집합 = PRECOMMIT_AUDIT에서 확정한 실제 변경 집합, staged blob 내용 SHA-256 집합 = S, git diff --cached --check exit 0. 하나라도 다르면 커밋하지 않고 STOP한다
  - C2 커밋 1회
  - 커밋 후 확인: parent(C2) = C1, C2 변경 집합 = PRECOMMIT_AUDIT에서 확정한 실제 변경 집합, commit blob 내용 = S, clean
- CLEAN_COMMIT_E2E(진입: HEAD = C2, clean)
  - PYTEST_TARGET 1회(백그라운드 가능), CLI_HELP_PREPARE·CLI_HELP_RUN 각 1회. 전체 pytest와 GOLDEN_COMMAND는 반복하지 않는다
  - 실제 변경 집합의 작업 파일 내용(LF 정규화)과 C2 blob 내용 SHA-256이 같다
  - 실행 전후 git status(ignored 포함)가 같다
  - 종료 시 PRESERVATION_CHECK
- CHANGE_REVIEW(별도 승인. 진입: HEAD = C2, clean)
  - 구현 작성에 참여하지 않은 별도 에이전트에게 읽기 전용 도구(Read·Grep·Glob)만 주어 C1..C2 변경분, 03 사전등록, 관련 코드·시험을 검토하게 한다
  - 질문: D1–D6 충족, Q7 필수 판정에서 거래량만 빠지고 비교 가능일·임계값·민감도는 그대로인지, volume_aggregation이 판정·표시·묶음 상태에 들어가지 않는지, 8.1절 정의(체결가를 준 Bar의 interval 판정, ref_close·last_close만 평가 사용으로 셈, carried 제외, uses·unique_bars·합집합, COUNTED·NOT_COUNTED와 0의 구분)의 충족, 평가 Bar 재조회가 엔진 규칙과 같은지와 시험이 독립 기대값으로 확인하는지, T7이 GOLDEN_COMMAND와 같은 입력·제외 키·직렬화 규칙을 쓰는지, simulate·체결·평가·비용·B1·SCREEN_FLAG 계산 불변, 기존 permit·품질 결속·원자적 잠금·root 고정·커밋 일치 검사의 비약화, 시험이 거부 사유까지 검증하는지
  - 결과는 발견 사항(파일·행·조건·영향·계약 근거·최소 수정)과 실행 차단 여부로 보고한다. 증거 등급은 CLAUDE_REPORTED(별도 에이전트)다
  - 이 gate는 파일·Git을 바꾸지 않는다
- CLOSEOUT_REPORT: 읽기 전용 보존 확인과 보고

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 실데이터: 원본·실패 pull·02 prepare 산출물·감시 기록·기존 산출물의 열람·수정·삭제, candles-pull(dry-run 포함), candles-verify, econ-screen-prepare·run의 실제 데이터 실행, 네트워크
- 측정·감시: 합성 자원 측정(econ-screen-measure 포함), RUNWATCH 실행. GOLDEN_COMMAND는 측정이 아니며 IMPLEMENTATION 2단계에서 1회만 허용한다
- 계약: 01·02·03 사전등록, 이전 Work Order·ERRATA, 이 Work Order의 수정
- 범위 확장
  - simulate·find_fill·portfolio·ledger·benchmarks·costs·전략·평가 구간·비용·B1·SCREEN_FLAG·LOCKED_SPEC(seed 포함)·다른 품질 기준과 임계값·수집 진행 조건 변경
  - 범용 추적 도구, 다중 study 프레임워크, 추가 전략, 범용 리팩터링, 비차단 정리, RUNWATCH 코드 수정
  - ALLOWED_FILES 밖 docstring 정리
- 시험 약화: permit·품질 결속·경로·해시·clean·커밋·잠금 검사를 mock으로 바꾸거나 조건 완화, 기존 단정 삭제·완화(TEST_RULES 예외 제외), 운영 CLI에 시험용 옵션 추가, 기존 함수를 다시 호출한 값만으로 평가 Bar 기대값을 만드는 것, GOLDEN 값이나 GOLDEN 입력을 다시 만들어 T7을 맞추는 것
- Git: fetch, push, PR, merge, git add의 전체 지정, amend, no-verify, reset, restore, stash, rebase, cherry-pick, 지정 외 checkout·switch·커밋
- 실행과 정리: 셸 출력 폐기·리디렉션·분기, 실패를 숨기는 연결, 임시 스크립트 파일, guard·hook·settings·권한 규칙·메모리 변경, 기존 산출물·다른 branch·worktree·untracked·ignored 항목의 변경·정리

## ALLOWED_FILES

ALLOWED_FILES(C2에서 변경할 수 있는 최대 범위. 실제 변경 경로는 PRECOMMIT_AUDIT에서 확정하며, 필요 없는 파일은 변경하지 않는다):
- M src/moneylab/backtest/econ_screen.py (D1–D4)
- M src/moneylab/cli.py (D5: econ-screen 도움말·기본 경로 표시 문자열과 관련 주석·docstring만)
- M tests/test_econ_screen.py
- M docs/backtest_design.md (15.1절 문구와 17절 개정 이력 행만)

## CONTRACT_FILE_EXCEPTION

CONTRACT_FILE_EXCEPTION:
- A docs/tasks/ECON-SCREEN-V06-03-IMPL/WORK_ORDER.md (WORKSPACE_SETUP 전용, 승인 바이트로 최초 1회). ALLOWED_FILES에 속하지 않는다.

## PROTECTED_FILES

PROTECTED_FILES:
- docs/tasks/** (위 예외의 최초 생성 1회 제외)
- docs/research_*_preregistration*.md, configs/**
- docs/** 중 docs/backtest_design.md를 뺀 전부(docs/incidents/** 포함)
- src/moneylab/** 중 ALLOWED_FILES의 src 경로를 뺀 전부(providers/**, backtest/portfolio.py, execution.py, ledger.py, benchmarks.py, costs.py, strategy.py, data.py, bars_io.py, settings.py, domain/**, runwatch/**, config.py, research/** 포함)
- tests/** 중 tests/test_econ_screen.py를 뺀 전부(tests/fixtures/**, tests/test_upbit_*.py, tests/test_bar_export.py, tests/test_skills.py, tests/test_runwatch.py 포함)
- .claude/**, .github/**, CLAUDE.md, README.md, .gitignore, .gitattributes, pyproject.toml, requirements*.txt
- data/** 전부

INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅

## DESIGN_CONTRACT

DESIGN_CONTRACT:
- D1 Q7 필수 판정(econ_screen.bar_quality)
  - 비교 가능일 정의(d0 이상 2024-03-31 이하, 일봉과 그날 1시간봉 24개가 모두 있는 날)는 그대로다.
  - 불일치일은 시가 ≠ 첫 1시간봉 시가, 종가 ≠ 마지막 1시간봉 종가, 고가 ≠ 1시간봉 최대 고가, 저가 ≠ 1시간봉 최소 저가 중 하나라도 해당하는 날이다. Decimal 정확 비교. 거래량은 넣지 않는다.
  - 임계값 spec.q7_max(1/200), _ratio_check의 0.5배·2배 민감도, 비교 가능일 0이면 NOT_EVALUATED(reason no_comparable_day)는 그대로다. first_mismatch는 가격 불일치 기준이다.
  - rule 문구는 가격 필드 정확 일치와 거래량 제외 사실(사전등록 0.2절의 사후 선택)을 적는다.
  - required의 키 집합 {Q2, Q3, Q4, Q7}, quality_summary, evaluation_period, last_tick_missing은 그대로다.
- D2 거래량 집계 진단(econ_screen.bar_quality, 보고 전용)
  - 반환 dict에 "volume_aggregation"을 더한다. 비교 가능일이 1 이상이면 {"status": "REPORTED", "comparable_days": <int>, "mismatched_days": <int>, "ratio": "<분자>/<분모>", "comparison": "exact Decimal: daily volume vs sum of 24 hourly volumes", "report_only": true}, 0이면 {"status": "NOT_EVALUATED", "reason": "no_comparable_day", "report_only": true}(건수 키 없음).
  - 합산은 기존과 같은 Decimal 정밀도 경로(localcontext prec 100)를 쓴다. 허용 오차를 두지 않는다.
  - required, quality_summary, 묶음 상태, 경제성 계산, screen_flags에 넣지 않는다. 값·차이·날짜를 기록하지 않는다.
- D3 결측 Bar 사용 보고(사전등록 8.1절)
  - 조합 결과 dict에 "null_last_tick_bar_use"를 더한다. run_matrix에서 simulate가 끝난 뒤 원장(res.ledger)과 run_matrix가 받은 daily·hourly BarSeries로 계산한다. simulate·find_fill·portfolio·ledger는 바꾸지 않는다.
  - 대상 Bar: last_tick_ms가 None인 Bar.
  - 체결: 원장 trades의 각 행에서 체결가를 준 Bar를 (interval, fill_bar_start)로 정한다. interval은 fill_kind가 "primary"면 execution.SCENARIOS[scenario].bar_interval, "substituted"면 "hour", "virtual_fallback"이면 "hour"다. 그 Bar를 해당 series에서 시작 시각으로 찾지 못하거나 fill_kind가 그 밖의 값이면 ScreenComputationError로 멈춘다(0으로 바꾸지 않음).
  - 평가: 원장 daily의 각 행에서 price_source가 "ref_close" 또는 "last_close"이면 hourly에서 ref_time까지 끝난 마지막 1시간봉(엔진 portfolio.simulate의 valuation과 같은 규칙: 끝 시각 ≤ ref_time인 Bar 중 가장 늦게 끝나는 것)을 평가 Bar로 정한다. "carried"는 세지 않는다. 그 밖의 값이거나 Bar를 찾지 못하면 ScreenComputationError로 멈춘다.
  - 기록: {"status": "COUNTED", "fills": {"uses": <int>, "unique_bars": <int>}, "valuations": {"uses": <int>, "unique_bars": <int>}, "union_unique_bars": <int>, "unique_key": "(interval, start_utc)", "fill_note": "engine approximate fills from OHLCV bars, not exchange order fills", "report_only": true}. uses는 반복 사용을 포함한 행 수, unique_bars는 고유 Bar 수, union_unique_bars는 체결·평가 합집합의 고유 Bar 수다. 0은 COUNTED에서 집계 결과가 0건일 때만 쓴다.
  - not_computable 경로의 조합: {"status": "NOT_COUNTED", "reason": NOT_COMPUTABLE_REASON, "report_only": true}(건수 키 없음).
  - screen_flags, B1, describe의 기존 키·값, assert_finite 대상 값은 바꾸지 않는다.
- D4 03 식별(econ_screen 상수)
  - STUDY_ID = "ECON-SCREEN-V06-03"
  - PREREGISTRATION_PATH = "docs/research_econ_screen_v06_03_preregistration.md"
  - PREREGISTRATION_SHA256 = "bf6abdcd8cf1f46f72399dd75b46927f308f79c0c09aaf0f569a0edd925fa737"
  - REAL_ROOT_NAME = "econ_screen_v06_03"
  - SCHEMA, LOCKED_SPEC(seed 20261119 포함), EVIDENCE_REAL, FIXTURE_SUFFIX, 계산 함수는 바꾸지 않는다.
  - permit·품질 결속·원자적 잠금·root 고정·사전 검증 순서·커밋 일치 검사는 그대로이며 상수만 03을 가리킨다.
- D5 CLI 표시(cli.py): econ-screen-prepare·run·measure의 도움말, --out 기본 경로 표시, 관련 주석·docstring의 study 식별을 03 값으로 맞춘다. 인자·기본값 계산·동작·출력 문구의 의미는 바꾸지 않는다.
- D6 문서(docs/backtest_design.md): 15.1절에 03 연결(Q7 가격 필수 분리, 거래량 보고 전용 진단, 결측 Bar 사용 보고, 사후 설계 지위)을, 17절에 이력 행 1개를 더한다.

## TEST_RULES

TEST_RULES:
- 모든 새 시험은 오프라인이며 합성 입력만 쓴다. tmp_path 밖에 쓰지 않는다. 실제 응답·Bar 값을 복사하지 않는다.
- 필수 시험
  - T1 Q7 경계: 가격 필드(시가·고가·저가·종가 각각 최소 1회) 불일치일 수가 임계값 아래·같음·초과인 세 경우에서 PASS·PASS·INVALID와 mismatched_days를 단정한다.
  - T2 거래량만 불일치: Q7의 status·mismatched_days·first_mismatch, required, quality_summary는 거래량 변경 전과 같고, volume_aggregation의 mismatched_days·ratio만 달라진다.
  - T3 비교 가능일 0: Q7 NOT_EVALUATED, volume_aggregation NOT_EVALUATED(건수 키 없음).
  - T4 Bar 식별(단위): 손으로 만든 BarSeries와 원장 행으로 primary(E0 1시간봉, E2 일봉), substituted, virtual_fallback 체결과 ref_close·last_close 평가의 평가 Bar를 식별한다. 기대 Bar 시작 시각은 시험 코드에 상수로 적는다. 기존 조회 함수의 반환값으로 기대값을 만들지 않는다.
  - T5 Bar 식별(통합): 합성 시리즈에서 특정 1시간봉을 빼고 특정 Bar의 last_tick_ms를 None으로 둔 뒤 run_matrix(또는 simulate 뒤 집계 함수)를 실행해, last_close 평가와 null Bar 사용 건수가 시험에 적은 상수 기대값과 같음을 단정한다.
  - T6 같은 Bar 반복 사용: uses는 반복을 세고 unique_bars는 세지 않으며, union_unique_bars는 체결·평가에 함께 쓴 Bar를 한 번만 센다. carried 행은 세지 않는다. 알 수 없는 fill_kind·price_source와 찾을 수 없는 Bar는 ScreenComputationError.
  - T7 불변: GOLDEN_COMMAND와 정확히 같은 입력(spec 값, 합성 시리즈 시작 2019-01-01T00:00Z와 끝 spec.requested_end, seed 7, label "E2E", kind "fixture", DEFAULT_SETTINGS_FILE, screen_flags period_ok True), 같은 제외 키(각 조합 dict 최상위의 "null_last_tick_bar_use" 하나), 같은 직렬화 규칙으로 SHA-256을 계산해 IMPLEMENTATION 2단계의 GOLDEN_SHA256 상수와 같음을 단정한다. 조합 수가 GOLDEN_COMBOS와 같고, 모든 조합의 null_last_tick_bar_use가 COUNTED이며 건수가 모두 0임도 단정한다.
  - T8 NOT_COMPUTABLE: 모든 조합이 NOT_COUNTED와 사유이고 건수 키가 없다.
  - T9 03 식별: permit은 03 사전등록 해시와 econ_screen_v06_03 root만 받는다. 02 해시와 econ_screen_v06_02 root는 거부하며 거부 사유 문구까지 단정한다.
  - T10 기존 permit·품질 결속·원자적 잠금·root·커밋 일치·사전 검증 순서 시험과 아키텍처 시험이 03 식별값으로 통과한다.
- 기존 단정 변경은 다음만 허용한다. PRECOMMIT_AUDIT에 파일·행·이유를 보고한다.
  - 02 식별 문자열·해시·root 이름을 03 값으로 바꾸는 것(02-IMPL T8 시험을 03 식별 시험으로 바꾸는 것 포함)
  - test_t4_q7_exact_and_not_evaluated에서 Q7 불일치를 만드는 변경 필드를 거래량에서 가격 필드(시가·고가·저가·종가 중 하나)로 바꾸는 것. 그 시험의 나머지 단정(mismatched_days 1과 PASS, q7_max 0의 INVALID, 비교 가능일 0의 NOT_EVALUATED와 required_all_pass False)은 유지한다. 거래량만 바꾼 경우의 결과는 T2로 단정한다
  - bar_quality 결과나 조합 dict의 키 집합 전체를 비교하는 단정에 volume_aggregation·null_last_tick_bar_use 키를 반영하는 것, Q7 rule 문구 단정을 새 문구로 바꾸는 것
  - 그 밖의 삭제·완화는 금지한다

## CHECK_COMMANDS

CHECK_COMMANDS(아래 문자열 그대로 단독 호출. 출력 자르기·리디렉션·파이프 없음):
- COLLECT_COMMAND (상한 600 s)
  cd C:/MoneyLab-futval-v8-01-precheck && PYTHONDONTWRITEBYTECODE=1 timeout 600 .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider --collect-only -q
- GOLDEN_COMMAND (상한 900 s. IMPLEMENTATION 2단계, 소스 변경 전 1회. 아래 여는 줄부터 PYEOF 줄까지가 명령 전체다)
  cd C:/MoneyLab-futval-v8-01-precheck && PYTHONDONTWRITEBYTECODE=1 timeout 900 .venv/Scripts/python.exe -I -B -X utf8 - <<'PYEOF'
  import hashlib
  import json
  from dataclasses import replace
  from datetime import UTC, datetime
  from decimal import Decimal
  from moneylab.backtest import econ_screen as es
  from moneylab.backtest.settings import DEFAULT_SETTINGS_FILE
  spec = replace(es.LOCKED_SPEC, requested_start=datetime(2018, 12, 1, tzinfo=UTC),
                 requested_end=datetime(2021, 1, 1, tzinfo=UTC), rules=("M20", "R5"), fees_bps=(0, 25),
                 capitals_krw=(Decimal(1_000_000), Decimal(10_000_000)), b1_draws=5, min_eval_days=365,
                 min_round_trips=2)
  daily, hourly = es.synthetic_bars(datetime(2019, 1, 1, tzinfo=UTC), spec.requested_end, seed=7, label="E2E",
                                    kind="fixture")
  combos = es.run_matrix(daily, hourly, spec, DEFAULT_SETTINGS_FILE)
  flags = es.screen_flags(combos, spec, True)
  EXCLUDED = ("null_last_tick_bar_use",)
  doc = {"combos": [{k: v for k, v in c.items() if k not in EXCLUDED} for c in combos], "flags": flags}
  data = json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
  print("GOLDEN_COMBOS", len(combos))
  print("GOLDEN_SHA256", hashlib.sha256(data).hexdigest())
  PYEOF
  - 명령 본문의 각 줄은 위에서 앞 두 칸 들여쓰기를 뺀 문자열이다.
  - 직렬화 규칙: json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False), default 인자 없음, UTF-8. Decimal·datetime 등 JSON 기본형이 아닌 값이 있으면 예외로 끝나며 변환하지 않는다(기존 결과는 출력 파일 직렬화 json_bytes와 같은 기본형만 담는다).
  - 비교 대상: 기존 run_matrix의 조합 목록 전체와 screen_flags 결과. 제외 키는 각 조합 dict 최상위의 "null_last_tick_bar_use" 하나뿐이다(변경 전 코드에는 없어 제외가 아무 것도 지우지 않는다). 기존 조합·표시 결과에는 study ID·실행 시각 키가 없으므로 다른 제외 키는 없다.
- PYTEST_TARGET (상한 2400 s, 백그라운드 가능. -rs로 skip 사유 출력)
  cd C:/MoneyLab-futval-v8-01-precheck && PYTHONDONTWRITEBYTECODE=1 timeout 2400 .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q -rs tests/test_econ_screen.py tests/test_backtest_core.py tests/test_backtest_run.py tests/test_backtest_cli.py tests/test_backtest_architecture.py tests/test_architecture_and_cli.py tests/test_skills.py
- RUFF (상한 120 s)
  cd C:/MoneyLab-futval-v8-01-precheck && timeout 120 .venv/Scripts/ruff.exe check --no-cache src/moneylab/backtest/econ_screen.py src/moneylab/cli.py tests/test_econ_screen.py
- MYPY (상한 300 s)
  cd C:/MoneyLab-futval-v8-01-precheck && PYTHONDONTWRITEBYTECODE=1 timeout 300 .venv/Scripts/python.exe -B -m mypy --cache-dir .venv/.mypy_cache src/moneylab/backtest/econ_screen.py
- PYTEST_FULL (상한 5400 s, 백그라운드, 완료 알림 대기)
  cd C:/MoneyLab-futval-v8-01-precheck && PYTHONDONTWRITEBYTECODE=1 timeout 5400 .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q -rs
- CLI_HELP_PREPARE (상한 60 s)
  cd C:/MoneyLab-futval-v8-01-precheck && PYTHONDONTWRITEBYTECODE=1 timeout 60 .venv/Scripts/python.exe -B -m moneylab econ-screen-prepare --help
- CLI_HELP_RUN (상한 60 s)
  cd C:/MoneyLab-futval-v8-01-precheck && PYTHONDONTWRITEBYTECODE=1 timeout 60 .venv/Scripts/python.exe -B -m moneylab econ-screen-run --help
- 상한 도달은 STOP한다. 검사 대상에서 파일을 빼서 실패를 피하지 않는다.

## FAILURE_RULES

FAILURE_RULES(BGA-4, BGA-10):
- ALLOWED_FILES 밖 시험의 실패는 원인과 관계없이 수정하지 않고 STOP한다.
- tests/test_econ_screen.py에서 이 작업이 추가한 시험과 TEST_RULES가 허용한 단정 변경 시험의 실패, ALLOWED_FILES의 src 경로에서 생긴 RUFF·MYPY 실패만 BUDGET 안에서 ALLOWED_FILES를 고쳐 같은 명령으로 다시 실행한다.
- tests/test_econ_screen.py라도 이 작업이 바꾸지 않은 기존 시험이 실패하면 STOP한다.
- GOLDEN_COMMAND가 변경 전 코드에서 예외·비정상 종료·상한 도달로 끝나면 소스를 바꾸지 않은 상태로 STOP하고 PROPOSED_ERRATA로 보고한다. 입력·직렬화를 바꿔 다시 실행하지 않는다.
- T7이 GOLDEN 값과 다르면 계산 경로가 바뀐 것으로 보고 STOP한다. GOLDEN 값을 다시 만들거나 시험 입력을 바꿔 맞추지 않는다.
- 기존 단정의 변경은 TEST_RULES의 허용 범위 안에서만 하며, 실패를 피하려는 변경은 하지 않는다.
- PYTEST_FULL에서 위 STOP 대상이 실패하면 STOP한다. 신규·수정 시험만 실패하면 예산 안에서 고치고 PYTEST_FULL을 1회 더 실행할 수 있다(최대 2회).
- COMMIT 이후 수정·실패는 STOP한다.
- 같은 실패가 연속 상한에 닿거나 예산을 넘으면 STOP한다.

## BUDGET

BUDGET(BGA-6 초기값. 실제 묶음 승인은 C1 생성 뒤 BUNDLE_AUTHORIZATION으로 한다):
- 묶음 전체 21600 s, 명령별 상한은 CHECK_COMMANDS를 따른다
- 전체 pytest 최대 2회(기본 1회), GOLDEN_COMMAND 정확히 1회, COLLECT_COMMAND 최대 2회(baseline 재사용 불가 시 1회 + PRECOMMIT_AUDIT 1회), IMPLEMENTATION 수정 반복 최대 4회, 같은 실패 연속 최대 2회, 도구 호출 최대 200회
- 자원 측정: simulate·B1 계산 경로를 바꾸지 않으므로 합성 측정을 반복하지 않는다. 01 구현 단계 측정값과 그 한계(prepare·재검증·출력 미포함, Python heap만)를 그대로 쓴다. D3 사후 집계의 추가 비용은 측정하지 않으며 미측정 한계로 남긴다(03 사전등록 12절)

## PRESERVATION_CHECK

PRESERVATION_CHECK:
- F0(WORKSPACE_SETUP 첫 호출, 상태 변경 전): GIT_HOST_WORKTREE의 for-each-ref --sort=refname --format="%(refname) %(objectname)", worktree list --porcelain, rev-parse HEAD HEAD^{tree}, status --porcelain=v1 --untracked-files=all --ignored=matching 원문 전체(표지 F0V0603IMPL)
- ref 분류
  - TASK: refs/heads/codex/econ-screen-v06-03-impl(생성 -> C1 -> C2)
  - OBSERVED: refs/codex/turn-diffs/checkpoints/**(기록만)
  - PRESERVE: 그 밖 전부. 하나라도 변하면 STOP한다. 다음을 포함한다.
    - refs/heads/codex/econ-screen-v06-03 = 81caf03c62e2f7ce7eefd21f093774b4fae86775
    - refs/heads/codex/econ-screen-v06-02-run = 6959070ee66e48cc9052bcc3edcec4d4439b38f5
    - refs/heads/codex/econ-screen-v06-02-impl와 refs/remotes/origin/codex/econ-screen-v06-02-impl = 417227fa6d609ad9c546e053cd5ea3c309b440b3
    - refs/heads/codex/econ-screen-v06-02 = 01262a7570379c9845358ea0e0c1be6723dd33a1
    - refs/heads/codex/econ-screen-v06-01-run = bee1d2e3b3f0863c3a82a6bc2221914cf8a066ab
    - refs/heads/codex/econ-screen-v06-01-impl-03와 refs/remotes/origin/codex/econ-screen-v06-01-impl-03 = 3b34ece3da58dd0cc4099da92238da9d17e83590
    - refs/heads/codex/runwatch-01 = a3197059f0c1bc41e41ba0d2c7700836cb795645
    - refs/heads/codex/futval-v8-01-run와 그 원격 ref = c3d98eda9b969875f8eb7b05eb24ce3301e2dbd4
- worktree: TARGET_WORKTREE를 제외하고 항목 단위로 비교한다. TARGET_WORKTREE의 기대 변화는 branch 전환과 HEAD가 C1·C2로 가는 것뿐이다.
- host: HEAD·tree·status가 F0와 같다.
- data: 진입 목록의 파일 이름·크기·SHA-256 전체를 도구 출력에 남기고(직접 리디렉션하지 않음), 종료 시 같은 목록과 같으며 새 파일이 없다. 다음 디렉터리의 파일 수·해시 목록 다이제스트도 함께 대조한다.
  - data/raw/upbit/candles_v06/day_KRW-BTC_20261119T190841411418Z/: 27개, 93771f84d66b375e7e779124c46b4e62a7932d976fbfcc67b67551db5893dae8
  - data/raw/upbit/candles_v06/hour_KRW-BTC_20261119T190858838984Z/: 445개, da643a341087b6e9de0bfe959988117714a492a97b1dde3ff2d6d7d8f5187e51
  - data/raw/upbit/candles_v06/hour_KRW-BTC_20261120T120317568468Z/: 575개, de2392008754f63a241f8387e8357fe766716a1cdd3496fc597cb069919e7047
  - data/processed/econ_screen_v06_02/prepare-20261120T121021739944Z/: 9개, da488fc396e038b0cc9214b5e2f844d4944bcc1513c26ce205511a89675474d9
  - data/processed/runwatch_econ_screen_v06_02_prepare-a1/: 4개, a84b50424f5769b9f59e11e6fef09e138da85000ed8774e6ce440eaea14f870b
- 저장소 안 새 ignored 항목이 없다(.venv/.mypy_cache 내부 갱신만 허용).
- 비교 시점: WORKSPACE_SETUP 종료, CLEAN_COMMIT_E2E 종료, CLOSEOUT_REPORT

## UNTRACKED_AND_IGNORED

UNTRACKED_AND_IGNORED:
- 예상 untracked: WORKSPACE_SETUP의 Work Order(Write 뒤 add 전). 그 밖은 STOP이다.
- 시험 임시 자원은 pytest tmp_path(OS 임시 영역)만 허용한다. 임시 git 저장소의 커밋은 git -c user.name=econ-screen-test -c user.email=test@example.invalid -c commit.gpgsign=false -c core.hooksPath=<tmp_path 안의 빈 디렉터리>로 만든다. 그 호출로 승인 창이 생기면 STOP한다.

## COMMIT_PLAN

COMMIT_PLAN:
- C1(WORKSPACE_SETUP): parent = CANONICAL_BASE_SHA, A docs/tasks/ECON-SCREEN-V06-03-IMPL/WORK_ORDER.md, 메시지 docs(task): add ECON-SCREEN-V06-03-IMPL work order
- C2(COMMIT gate 1회): parent = C1, PRECOMMIT_AUDIT에서 확정한 실제 변경 집합(⊆ ALLOWED_FILES), 메시지 feat(backtest): split ECON-SCREEN-V06-03 Q7 and report null-bar use
- 본문·trailer 없음. CANONICAL_BASE_SHA..C2 변경 경로는 Work Order와 그 실제 변경 집합뿐이다. ALLOWED_FILES 수를 맞추려고 필요 없는 파일을 바꾸지 않는다.
- COMMIT 이후 수정·실패는 STOP이며 후퇴하지 않는다.

## EXPECTED_ASK

EXPECTED_ASK(guard 규칙 기준. 실제 발생은 보장하지 않음):
- WORKSPACE_SETUP: task-contract(Work Order 최초 Write) 최대 1회, git-commit 1회
- IMPLEMENTATION: settings 편집 승인 창은 ALLOWED_FILES 경로당 최대 1회(최대 4회). guard ASK 0
- PRECOMMIT_AUDIT: 0
- COMMIT: git-commit 1회
- CLEAN_COMMIT_E2E: 0
- CHANGE_REVIEW: 0(별도 에이전트는 읽기 전용 도구만 쓴다)
- 그 밖의 ASK·거절·무응답·DENY는 STOP

## REQUIRED_REPORT

REQUIRED_REPORT:
- gate별 HEAD·parent·tree, 변경 집합, W·S, PROTECTED diff, status(ignored 포함)
- 검사 결과·소요 시간·skip 사유, 수정 횟수, baseline 출처와 재사용 조건 (a)–(e) 확인 결과 또는 새 수집 결과, GOLDEN_COMMAND 출력 두 줄, BGA-8 (A) 결과, 기존 단정 변경 목록
- D1–D6 대응 위치와 T1–T10 결과
- CHANGE_REVIEW 발견 사항과 실행 차단 여부(CLAUDE_REPORTED 별도 에이전트)
- PRESERVATION_CHECK 분류별 결과
- 증거 등급(GIT_VERIFIABLE, CLAUDE_REPORTED, INDEPENDENT), GUARD_EVENTS, DEVIATIONS, PROPOSED_ERRATA, ISSUES, <GATE>_PASS = YES / NO, READY_FOR_<NEXT_GATE> = YES / NO

## STOP_CONDITIONS

STOP_CONDITIONS:
- 진입 상태: ENTRY·base·tree·branch 불일치, clean 아님, 대상이 미리 있음, 사전등록·Work Order 해시 불일치
- 범위: ALLOWED_FILES 밖 변경, PROTECTED 변경, 예상 밖 untracked, 저장소 안 새 ignored 항목
- 검사: 기존 시험 실패, GOLDEN_COMMAND 실패, T7 GOLDEN 불일치, 예산 초과, COMMIT 이후 수정·실패, 수집 ID 감소, 시간 상한 도달, 허용 외 단정 변경
- 계약: 03 사전등록과 구현의 충돌(PROPOSED_ERRATA 보고)
- 보존: PRESERVE ref·worktree·host·data 변화
- 리뷰: CHANGE_REVIEW에서 실행 차단 결함 발견
- 도구: guard deny, 예상 밖 ASK, 권한 거절·무응답, 셸·도구 오류, 결과 불명
- STOP 뒤 변형 재시도는 하지 않는다.

## FOLLOW_UP_PLAN

FOLLOW_UP_PLAN(이 Work Order의 승인 범위가 아니다. 각각 별도 계약·승인):
- 실행 계약(03 사전등록 13절 3–8단계): 두 pull 재사용 검증(오프라인, 수집 없음), 품질 확인(prepare), 예산 승인, 선별 1회, 무결성 확인, 별도 결과 열람. EXEC_COMMIT은 이 작업의 C2 위의 실행 Work Order 커밋으로 정한다.
- 공개 백업 여부는 따로 결정한다.
