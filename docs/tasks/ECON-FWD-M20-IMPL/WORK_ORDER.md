# Work Order: ECON-FWD-M20-IMPL — ECON-FWD-M20 구현과 오프라인 검증 (사전등록 14절 3·4단계)

이 문서는 외부 정본이다(STATUS: ISSUED, VERSION 1.2). 1.0 발행본을 C1 전에 1.1, 1.2로 개정한 것이며, 발행·개정 기록은 끝의 ISSUANCE_RECORD에 있다.
- 발행은 어떤 gate의 실행 승인도, 구현·Git 작업의 승인도 아니다. 각 gate는 GATE_TRANSITION_RULES의 Gate Authorization으로만 시작한다.
- 이 파일의 SHA-256·바이트·LF는 발행 보고로 고정한다. 정본은 발행 후, 그리고 C1 후 수정하지 않는다. 계약 변경은 docs/tasks/README.md §5의 ERRATA(사용자 수락, ACCEPTED, Ce 커밋)로만 한다.
- 이 계약이 승인 범위로 두는 것은 구현과 오프라인 시험(사전등록 14절 3·4단계)뿐이다. 실행 코드 식별값 확정, 시작 승인(T_go), F·L 확정, 수집, 품질 확인, 실행, 결과 열람(14절 5–12단계)은 범위 밖이다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.3
WORK_ORDER_ID: ECON-FWD-M20-IMPL
TASK_ID: ECON-FWD-M20-IMPL
TITLE: ECON-FWD-M20 별도 study 구현과 fixture 전용 오프라인 검증
VERSION: 1.2
STATUS: ISSUED
CANONICAL_BASE_SHA: 6f5cb16351f7cef6e8dc559ea080ddc5897c9bac (ECON-FWD-M20 C2, branch codex/econ-fwd-m20, 원격 없음)
CANONICAL_BASE_TREE: 17d46aae0364c208630161326079ee662c5b1ce0
BASE_PARENT: 5cd9f09e855e68e1d110c15e57fdfd5d87b4c612 (ECON-FWD-M20 C1)
BASE_NOTE: base는 원격 main이 아니라 로컬 C2다. main 병합을 가정하지 않는다. README §3 WORKSPACE_SETUP의 "base SHA가 원격과 일치" 진입 조건은 이 task에서 "TARGET_WORKTREE의 HEAD·tree가 CANONICAL_BASE_SHA·CANONICAL_BASE_TREE와 일치"로 대체한다(WORKSPACE_METHOD_EXCEPTION).
TARGET_BRANCH: codex/econ-fwd-m20-impl
TARGET_WORKTREE: C:/MoneyLab-futval-v8-01-precheck (재사용)
WORKSPACE_METHOD_EXCEPTION: 이 task의 WORKSPACE_SETUP에 한해 TARGET_WORKTREE에서 HEAD = CANONICAL_BASE_SHA인 상태로 `git -C C:/MoneyLab-futval-v8-01-precheck switch -c codex/econ-fwd-m20-impl`을 1회 실행한다. 새 worktree는 만들지 않는다. branch codex/econ-fwd-m20은 C2에 그대로 둔다. 다른 task에 적용되지 않는다.
GIT_HOST_WORKTREE: C:/MoneyLab-gov-automation-03
SESSION_ROOT: C:/MoneyLab-futval-v8-01-precheck (= TARGET_WORKTREE. 이 task의 Claude Code 세션은 TARGET을 루트로 새로 시작한 세션이다)
COMMAND_CWD: C:/MoneyLab-futval-v8-01-precheck (= SESSION_ROOT. 모든 Python·pytest·ruff·mypy 실행의 작업 디렉터리. CWD_RULES)
SESSION_REQUIREMENT: CONTRACT_REVIEW부터 CLOSEOUT_REPORT까지 모든 gate를 TARGET을 루트로 하는 같은 새 Claude Code 세션에서 수행한다. 다른 루트의 세션(C:/MoneyLab-auto-18 등)에서는 어떤 gate도 수행하지 않는다. /add-dir, 설정·권한 변경, 세션 밖으로의 cd와 그 유지에 의존하는 절차를 쓰지 않는다.
OTHER_WORKTREE_PROTECTED: C:/MoneyLab-auto-18 (AUTO-18 worktree. 이 task의 세션 루트가 아니며 P6로만 보호 확인한다)
PYTHON: C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe (재사용. editable 대상 C:\MoneyLab-futval-v8-01-precheck\src, Python 3.14.8. 설치·갱신·삭제 없음. 항상 -B로 실행)
RUFF: C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/ruff.exe (재사용, --no-cache)
TASK_TEMP_ROOT: C:/Users/USER/AppData/Local/Temp/moneylab-econ-fwd-m20-impl (저장소 밖 task 전용 임시 경로. 하위 pytest-basetemp/, mypy-cache/만 쓴다)
PREREGISTRATION_PATH: docs/research_econ_fwd_m20_preregistration.md
PREREGISTRATION_SHA256: 383fe2e46bd16bd828dc8ca851763c360cb94c5f7b907089822fc1dd198b24b1
PREREGISTRATION_BLOB: f929f4b003753df505316094ec654f3c004e5401 (C2 tree 안의 blob ID)
PREREGISTRATION_BYTES: 33744
PREREGISTRATION_LF: 321
WORK_ORDER_PATH: docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: CONTRACT_REVIEW
ACCEPTED_ERRATA: NONE
MERGE_METHOD: NOT_APPLICABLE (push·PR·merge 범위 밖)
REQUIRED_CI_CHECKS: NOT_APPLICABLE
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE
COMMIT_TRAILER: NONE (사용자 계약. 커밋 메시지에 trailer를 붙이지 않는다)
EVIDENCE: 합성·fixture 데이터만 쓴다. 산출물은 SYNTHETIC / NOT_EVIDENCE다. 실데이터 수집·열람·계산·결과는 없다.

## GATE_SEQUENCE

GATE_SEQUENCE: CONTRACT_REVIEW -> WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> CLOSEOUT_REPORT

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- gate마다 별도 Gate Authorization이 필요하다. 묶지 않는다(BUNDLE_ELIGIBLE: NO). 각 gate 보고 뒤 멈춘다.
- C1 전 gate(CONTRACT_REVIEW, WORKSPACE_SETUP)는 C1이 아직 없으므로 정본 외부 발행 파일의 식별값을 쓴다.
  - GATE_AUTHORIZATION: ECON-FWD-M20-IMPL CONTRACT_REVIEW WO_SHA256=<64 hex> WO_BYTES=<n> WO_LF=<n> WO_SOURCE=<정본 발행 파일 절대 경로>
  - GATE_AUTHORIZATION: ECON-FWD-M20-IMPL WORKSPACE_SETUP WO_SHA256=<64 hex> WO_BYTES=<n> WO_LF=<n> WO_SOURCE=<정본 발행 파일 절대 경로>
  - WO_* 값은 WO_SOURCE 파일의 V1 값과 같아야 한다. 다르면 STOP한다. WO_SOURCE는 이 정본 파일(WORK_ORDER.review-v1.2.md)이다. 이전 발행본(WORK_ORDER.review-v1.1.md, WORK_ORDER.review.md)과 기준 검토본(WORK_ORDER.review-draft.md)은 WO_SOURCE가 될 수 없다. 1.0·1.1을 대상으로 한 이전 CONTRACT_REVIEW 승인은 이 1.2에 적용되지 않는다.
- C1 이후 gate: GATE_AUTHORIZATION: ECON-FWD-M20-IMPL <IMPLEMENTATION|PRECOMMIT_AUDIT|COMMIT|CLEAN_COMMIT_E2E|CLOSEOUT_REPORT> WO@<C1 40 hex>
- 후퇴는 IMPLEMENTATION으로만, 명시적 승인(GATE_AUTHORIZATION: ECON-FWD-M20-IMPL IMPLEMENTATION WO@<C1> ROLLBACK_FROM=<GATE>)으로 한다. COMMIT 이후의 수정은 새 커밋이다(amend 금지). 새 커밋은 후퇴 뒤 PRECOMMIT_AUDIT와 COMMIT을 다시 승인받는다.
- 저장소 커밋은 C1(WORKSPACE_SETUP)과 Ci(COMMIT, 후퇴 시 Ci2 등 각 1회), 그리고 사용자가 수락하고 별도 승인한 ERRATA 고정 Ce만 허용한다.
- 이 Work Order는 TASK_COMPLETE를 선언하지 않는다. 종결 flag는 CLOSEOUT_REPORT_PASS다.

## STAGE_MAPPING

STAGE_MAPPING:
- 사전등록 14절 3단계(구현 계약): 이 Work Order의 C1 완료
- 14절 4단계(구현과 오프라인 시험): IMPLEMENTATION, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E
- 14절 5–12단계: 범위 밖. Ci의 SHA·tree는 5단계의 후보 값으로만 보고하며 확정이 아니다.

## ABSOLUTE_RULES

ABSOLUTE_RULES:
- 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, docs/tasks/README.md)과 동결 사전등록(C2의 PREREGISTRATION_PATH)이 이 Work Order보다 우선한다. 충돌하면 해석으로 메우지 않고 STOP하며 PROPOSED_ERRATA로 채팅에 보고한다.
- 사전등록 바이트, 증거 라벨 FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY, 0절 데이터 사용 범위, 2절 선택 이력을 바꾸지 않는다.
- ECON-SCREEN-V06-03(03)의 코드, 상수, 시험, GOLDEN, 사전등록, Work Order, 산출물, run-lock, branch를 바꾸지 않는다.
- 네트워크 접근, 설치·의존성 변경, push, PR, merge, 실데이터 수집·실행·열람, 주문·지갑·키·자금은 범위 밖이다.
- T_go, F, L을 정하지 않는다. 저장소의 데이터 루트(data/**)에 시작 기록, 수집 기록, prepare, run, run-lock을 만들지 않는다.
- 기존 STOP 상태, PR #40 미결, 연구 공개 백업 보류를 유지한다. 백업 열람·검사·push는 범위가 아니다.
- 가격·성과·sealed/test 데이터, 세션 JSONL·debug 파일·메모리를 읽지 않는다.

## GOAL

GOAL: C2에 동결된 사전등록 r2를 구현하는 별도 study 모듈, 수집 통제·pull 무결성 모듈, 오프라인 CLI를 기존 공용 코드 무변경(cli.py의 정의된 추가 예외 제외)으로 추가하고, 사전등록 12절의 시험 요구와 15절 R1–R7을 fixture·합성 데이터로만 검증한다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- CONTRACT_REVIEW: 읽기만 한다. 판정 flag와 PROPOSED_ERRATA를 채팅으로 보고한다. 다음 세션 확인을 함께 보고한다(SESSION_CHECK):
  - 세션 루트: 독립 `pwd` 결과가 TARGET인지
  - 사용자 관측: 사용자가 새 세션에서 /status와 /hooks로 본 내용(작업 디렉터리, 설정 출처, 등록된 hook)을 사용자가 채팅에 제공한 범위에서 기록한다. Claude가 직접 관측한 것이 아니므로 증거 등급은 INDEPENDENT(사용자 관측)로 쓰고, 제공되지 않은 항목은 미확인으로 둔다.
  - 프로젝트 hook 선언: TARGET의 .claude/settings.json 등 프로젝트 설정 파일에 선언된 hook과 guard 경로를 읽기만으로 확인한다(CLAUDE_REPORTED). 선언은 실제 적용의 증거가 아니다.
  - 실제 적용 경로: 사용자 관측이나 도구 결과 같은 관측 근거가 있을 때만 확인으로 쓰고, 근거가 없으면 "미확인"으로 선언과 구분해 보고한다. guard 판정을 확인하려고 시험 Write·명령 변형을 하지 않는다.
- WORKSPACE_SETUP:
  1. PRESERVATION_CHECK P1–P6의 진입 기준을 기록한다(F0).
  2. 진입 조건 확인: TARGET_WORKTREE의 branch codex/econ-fwd-m20, HEAD = CANONICAL_BASE_SHA, tree = CANONICAL_BASE_TREE, tracked·untracked 변경 0(ignored만 있음), TARGET_BRANCH 부재, WORK_ORDER_PATH 부재, WO_SOURCE V1 일치.
  3. WORKSPACE_METHOD_EXCEPTION의 switch -c 1회.
  4. `mkdir -- C:/MoneyLab-futval-v8-01-precheck/docs/tasks/ECON-FWD-M20-IMPL` 1회.
  5. WO_SOURCE 내용을 끝까지 읽고 변환 없이 Write 도구 1회로 WORK_ORDER_PATH에 최초 작성한다.
  6. V1·V3으로 바이트 동일성을 확인한다.
  7. `git -C <TARGET> add -- docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md` 후 V3(staged blob) 확인.
  8. `git -C <TARGET> commit -m "docs(task): add ECON-FWD-M20-IMPL work order"` 1회(C1).
  9. C1 SHA·parent(= C2)·tree, 커밋 파일 1개, V3(commit blob), PRESERVATION_CHECK.
- IMPLEMENTATION: ALLOWED_FILES 5개의 생성·수정, CHECK_COMMANDS 실행(BUDGET 안), TASK_TEMP_ROOT 하위 생성.
- PRECOMMIT_AUDIT: 읽기와 감사(AUDIT_CHECKS). 실행은 AUDIT_CHECKS가 정한 collect-only 1회뿐이다.
- COMMIT: `git -C <TARGET> add -- <ALLOWED_FILES 5개 경로>` 1회, `git -C <TARGET> commit -m "feat(research): add ECON-FWD-M20 forward study offline implementation"` 1회(Ci).
- CLEAN_COMMIT_E2E: E2E_GATES. 출력은 TASK_TEMP_ROOT 하위에만 둔다.
- CLOSEOUT_REPORT: PRESERVATION_CHECK와 종결 보고.

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 승인된 gate 밖의 행위, ALLOWED_FILES 밖 tracked 변경, PROTECTED_FILES 변경
- Work Order·ERRATA 수정, 사용자 수락·별도 승인 없는 ERRATA 파일 작성
- `git add .`, `git add -A`, `--no-verify`, amend, force push, reset, restore, stash, clean, rebase, cherry-pick, fetch, pull, push, merge, branch 삭제, worktree 추가·삭제
- hooks·settings·.claude·.github·.gitignore 변경, guard 우회, guard deny 뒤 같은 목적의 변형 재시도
- 다른 branch·worktree, untracked·ignored 파일, data/**, .venv/**, 기존 실행 출력·reference 산출물의 정리·수정·삭제·덮어쓰기
- pip 등 설치·의존성 변경, 네트워크 접근, `candles-pull` live 실행, `econ-fwd-*` 명령을 TASK_TEMP_ROOT 밖 출력으로 실행
- 저장소 안의 캐시·임시 출력 생성(.pytest_cache, .mypy_cache, .ruff_cache, __pycache__ 신규)
- 실행 직전 pwd가 TARGET임을 CWD_RULES로 확인하지 않은 Python·pytest·ruff·mypy 실행, cd와 실행을 한 명령으로 묶는 것, 세션 밖 cwd로의 이동과 그 유지에 의존하는 절차, 세션 루트를 바꾸는 이동(worktree 진입 등), /add-dir·설정·권한 변경
- SESSION_REQUIREMENT 밖의 세션에서 gate를 수행하는 것
- C:/MoneyLab-auto-18의 tracked·untracked·ignored 파일(venv, data/processed/auto18, AUTO-19·20 산출물 포함)의 생성·수정·삭제와 본문 열람. AUTO-18 venv를 바꿀 권한은 이 계약에 없다
- 가격·성과·sealed/test 데이터, 세션 JSONL·debug·메모리 열람, 합성 결과 값의 채팅 보고
- 시험·검사 실패 시 허용 오차·단정·fixture·예산을 완화하거나 실행 결과를 보고 기준을 넓혀 통과시키는 것
- 기존 파일을 고치거나 `# type: ignore`·`noqa`로 기존 코드의 mypy·ruff 지적을 숨기는 것

## ALLOWED_FILES

ALLOWED_FILES (정확히 5개):
- A src/moneylab/backtest/econ_fwd.py
- A src/moneylab/providers/upbit/fwd_pulls.py
- M src/moneylab/cli.py (CLI_EDIT_EXCEPTION의 추가만 허용)
- A tests/test_econ_fwd.py
- A tests/test_econ_fwd_collection.py

FILE_COUNT_RULE: COMMIT의 `git add` 경로 수, ruff 대상 수, 변경 집합 크기, 보고의 파일 목록은 모두 5다. WORK_ORDER_PATH는 C1 전용이며 이후 PROTECTED다.

CLI_EDIT_EXCEPTION (src/moneylab/cli.py):
- 근거(소스 대조): 하위 명령은 build_parser() 안에서 `sub.add_parser(...)`와 `set_defaults(func=...)`로 등록되고(cli.py:1099-1318), main()은 `args.func(args, settings)`로 분기한다(cli.py:1321-1334). 따라서 dispatch는 바꿀 필요가 없지만, 등록은 기존 함수 build_parser 안에 줄을 넣지 않고는 할 수 없다. "기존 함수 바이트 불변"은 build_parser에 대해서만 지킬 수 없다.
- 허용하는 변경(모두 순수 삽입, 삭제·수정 줄 0):
  1. 모듈 import 구역(cli.py:139-144 주변)에 새 import 줄 삽입
  2. build_parser 정의 앞(cmd_econ_screen_measure 다음)에 새 모듈 수준 함수들(cmd_econ_fwd_* 와 등록 함수 `_add_econ_fwd_parsers(sub)` 및 그 helper) 삽입
  3. build_parser 안에서 `rf.set_defaults(func=cmd_research_final)` 줄과 `return p` 줄 사이에 `    _add_econ_fwd_parsers(sub)` 한 줄 삽입
- 그 밖의 기존 함수(build_parser의 다른 줄, main, cmd_* 전부, _econ_* helper, candle_window, cmd_candles_pull)는 바이트 불변이다.
- 확인: `git -C <TARGET> diff -U0 -- src/moneylab/cli.py`의 삭제 줄('-'로 시작하는 hunk 줄) 0, build_parser 안 삽입 줄은 위 3번의 한 줄뿐.

## PROTECTED_FILES

PROTECTED_FILES:
- docs/** 전체 (docs/tasks/**, docs/tasks/ECON-FWD-M20-IMPL/**, docs/tasks/ECON-FWD-M20/**, docs/research_econ_fwd_m20_preregistration.md, docs/research_*.md 포함)
- src/moneylab/backtest/** 중 src/moneylab/backtest/econ_fwd.py를 뺀 전부 (econ_screen.py, portfolio.py, strategy.py, execution.py, costs.py, ledger.py, metrics.py, benchmarks.py, cost_analysis.py, round_trips.py, performance.py, data.py, bars_io.py, settings.py, code_state.py, run.py, report.py, segment.py, vault.py, risk_check.py, yearly.py 포함)
- src/moneylab/providers/** 중 src/moneylab/providers/upbit/fwd_pulls.py를 뺀 전부 (candles.py, candle_store.py, bar_export.py 포함)
- src/** 중 위 두 새 파일과 src/moneylab/cli.py를 뺀 전부 (domain/**, storage/**, core/**, research/** 포함)
- tests/** 중 tests/test_econ_fwd.py, tests/test_econ_fwd_collection.py를 뺀 전부 (test_econ_screen.py와 그 GOLDEN, conftest.py, *_helpers.py, tests/fixtures/** 포함)
- configs/**, pyproject.toml, requirements*.txt, CLAUDE.md, README.md, .claude/**, .github/**, .gitignore
- data/** (ignored. 03 산출물과 data/processed/econ_screen_v06_03/run-lock 포함), .venv/** (ignored)
INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅. 위 "뺀 전부" 표기로 성립하며, cli.py는 PROTECTED가 아니고 CLI_EDIT_EXCEPTION으로만 변경한다. 교집합이 생기면 INVALID이고 IMPLEMENTATION에 들어가지 않는다.

## DESIGN_CONTRACT

DESIGN_CONTRACT:

D1 식별값과 상수 (src/moneylab/backtest/econ_fwd.py, 03 모듈의 상수를 import하지 않고 따로 정의)
- STUDY_ID = "ECON-FWD-M20"
- SCHEMA = "moneylab.econ_fwd/1" (prepare·run), START_SCHEMA = "moneylab.econ_fwd.start/1", ATTEMPT_SCHEMA = "moneylab.econ_fwd.attempt/1"
- PREREGISTRATION_PATH = "docs/research_econ_fwd_m20_preregistration.md", PREREGISTRATION_SHA256 = Metadata 값
- EVIDENCE_REAL = "FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY", fixture 모드는 domain.bars.NOT_EVIDENCE
- MODES = ("real", "fixture"), REAL_ROOT_NAME = "econ_fwd_m20", FIXTURE_SUFFIX = "-fixture"
- MARKET = "KRW-BTC"
- RULES = ("M20", "M120"), PRIMARY = ("M20", "E0"), SCENARIOS = ("E0", "E1", "E2")
- FEE_BPS = 25, FEE_BASIS = "inclusive", CAPITAL_KRW = Decimal("10000000"), FILL_SUBSTITUTION = "prereg_6_3"
- LOOKBACK_DAYS = 120, SIGNAL_DAYS = 365, LAST_OFFSET_DAYS = 364 (L = F + 364)
- DAY_RANGE_DAYS = 487, HOUR_RANGE_HOURS = 8784 (D2 범위의 길이, 시험으로 확인)
- Q2_MAX = Fraction(1, 200), Q3_MAX = Fraction(1, 100), Q4_DAY_RUN = 3, Q4_HOUR_RUN = 7, Q4_MAX_EVENTS = 3 (합산 3건 이상이면 실패), Q7_MAX = Fraction(1, 200)
- MAX_RESERVATIONS = 3, MAX_LIVE_CALLS = 3 (interval별)
- DEADLINE_START_DAYS = 3, DEADLINE_END_DAYS = 10 (기한 [L+3 00:00, L+10 00:00) UTC)
- FORBIDDEN_WINDOWS: UTC 시각의 (hour == 0 and minute < 5) 또는 (minute < 3)
- CONFIRM_SECONDS = 120 (마지막 필요 캔들의 끝 L+3 00:00 + 120 s)
- RESERVATION_WINDOW_SECONDS = 900
- IDENTITY_ABS_TOL = 1e-12
- CANDLE_PAGE_COUNT = 200 (페이지당 요청 행 수의 상한 candles.MAX_COUNT이자 두 범위에서의 candles-pull --page-count 기본값. MIN_MAX_PAGES 계산 근거이며 예약·결과 검사의 비교 대상이 아니다), MIN_MAX_PAGES = {"day": 3, "hour": 44} (ceil(범위 bucket 수/200)), RECOMMENDED_MAX_PAGES = {"day": 4, "hour": 45} (candles-pull 기본식 ceil/200 + 1)
- CONSTANTS: 키는 위 목록의 이름(STUDY_ID부터 RECOMMENDED_MAX_PAGES까지, PREREGISTRATION_SHA256 포함, constants_sha256 자신 제외)이고 값은 위 값이다. 직렬화 규칙: Decimal·Fraction은 str(), tuple은 list, NOT_EVIDENCE는 그 문자열 값, FORBIDDEN_WINDOWS는 {"midnight_minutes": 5, "hourly_minutes": 3}로 쓰고, econ_screen.json_bytes로 직렬화한 바이트의 SHA-256이 constants_sha256이다.
- constants_sha256 값은 위 내용과 규칙에서 결정되는 계산값이며 구현 때 계산해 보고한다. 아직 계산하지 않았다는 이유로 계약 미완결이 아니다. 시험(test_constants_match_contract)은 dict 내용을 이 목록과, 해시를 같은 규칙으로 다시 계산한 값과 대조한다.

D2 시작 기록, 날짜와 범위, T-ID
- F = (T_go의 UTC 날짜 00:00) + 1일. T_go가 정확히 00:00:00.000000 UTC여도 F는 다음 날이다("T_go 뒤에 시작하는 첫 UTC 날짜").
- L = F + 364일. 신호일은 F..L의 365개, 엔진 루프는 D = F..L+1, G_end = L+3 00:00 UTC.
- DAY_RANGE = [F − 120일 00:00, L + 3일 00:00) UTC (487일)
- HOUR_RANGE = [F + 1일 00:00, L + 3일 00:00) UTC (8784시간)
- start.json은 econ-fwd-start만 만든다(create-new). 스키마는 D15.
- prepare·run은 start.json의 SHA-256을 manifest에 기록하고, 파일을 다시 읽어 F·L·두 범위를 다시 계산해 대조한다. 파일 없음, SHA 불일치, 계산값 불일치는 STOP(사전등록 3.1절)이며 시작 시점을 추정하지 않는다.
- real 모드 econ-fwd-start 조건: code_state clean, `git rev-parse HEAD` = --approved-commit, `git rev-parse HEAD^{tree}` = --approved-tree, 사전등록 작업 파일의 LF 정규화 SHA와 HEAD blob SHA = PREREGISTRATION_SHA256. 하나라도 다르면 쓰지 않고 거부한다.
- 이 계약에서 econ-fwd-start는 시험의 tmp 경로에서만, 실제 시각과 겹치지 않는 합성 T_go(2090년 이후)로만 실행된다. T_go·F·L은 정해지지 않는다.

D3 수집 시도 기록 (candles-pull live 경로와 그 승인 규칙은 바꾸지 않는다)
- 기록 위치: <root>/collection/<interval>/ (interval ∈ {day, hour}). 모든 기록은 storage.atomic.atomic_create_new_bytes로 만든다. 덮어쓰기·삭제·수정은 하지 않으며, 부모 디렉터리는 명령이 exist_ok로 만든다.
- 예약 식별자: 예약 파일 경로 하나로 통일한다. result와 ruling 명령은 모두 `--reservation <예약 파일 경로>`로 대상을 지정하고, 기록 안에는 reservation_sha256으로 연결한다.
- 파일 이름: attempt-<n>.reserve.json, attempt-<n>.result.json, attempt-<n>.ruling.json (n = 1, 2, 3), 고정 기록 fixed.json.
- 예약(econ-fwd-attempt-reserve): live 명령 직전에 만든다.
  - n = 그 interval의 기존 예약 수 + 1. n > MAX_RESERVATIONS이면 거부한다.
  - reserved_utc = 명령 실행 시점의 로컬 UTC(fixture는 --now 주입).
  - 거부 조건: reserved_utc가 기한 밖이거나 FORBIDDEN_WINDOWS 안, interval이 이미 고정됨, 그 interval에 RESERVED 또는 해소되지 않은(unresolved, D4) 시도가 있음, 전체 판정(D4)이 COLLECTION_STOP·HALTED·STOP_USER_DECISION 중 하나(다른 interval 때문인 경우 포함), 실제 호출 상한 수(calls_max)가 MAX_LIVE_CALLS 이상, --max-pages < MIN_MAX_PAGES[interval], start.json 검증 실패, 미기록 호출 검사(D4) MISMATCH.
  - 예약의 유효성(기한·금지 시간대·상한 통과)은 예약 시점의 조건일 뿐이며, 실제 호출이 적법했다는 근거가 아니다. 실제 호출의 조건은 결과 기록에서 따로 확인한다(D4).
  - 성공하면 실행할 정확한 candles-pull 명령 문자열을 출력한다. 명령에는 --page-count를 넣지 않는다(기본값 사용). 명령을 실행하지 않는다.
- 결과(econ-fwd-attempt-result): 명령이 끝난 뒤 만든다. 예약 1개에 결과 최대 1개다. 그 예약의 첫 result만 create-new로 받아 증거를 보존하고, 이미 result가 있으면 두 번째 result는 파일을 쓰지 않고 거부한다(종료 코드 1).
  - 늦은 결과: 같은 예약에 ruling이 먼저 있었으면(대상은 결과 없는 STALE_RESERVATION) result를 받되 state를 CONFLICT_AFTER_RULING으로 기록한다(D4). 이 경우 ruling의 disposition·actual_call과 관계없이 같다. 기존 ruling·result·fixed 기록은 수정·삭제하지 않으며, 이 result는 fixed.json을 만들지 않는다.
  - pull 디렉터리가 있으면(--pull-dir) fwd_pulls.snapshot과 pull.json 요약, verify_candle_pull 결과, 첫 페이지 meta(pages/0000.meta.json의 received_utc, server_date)로 계산한 확정 기준 시각, 실제 받은 페이지 수(pull.json pages 배열 길이)를 기록한다.
  - pull 디렉터리가 없으면(--no-pull-dir) 그 사실을 기록한다. 명령이 시작됐으나 디렉터리가 없는 실패도 이 방식으로 기록·집계된다.
  - 운영자 입력 --exit-code, --outcome(executed | unknown)을 함께 기록한다. 이 값은 검증되지 않은 운영자 기록이다.
  - 상태 분류는 D4.
  - 결과 기록은 전체 판정과 관계없이 항상 받는다(COLLECTION_STOP·HALTED 뒤에 끝난 호출의 결과와 산출물도 기록·보존한다). 프로그램은 이미 진행 중인 호출을 중단할 수 없으며 중단할 수 있다고 주장하지 않는다.
  - state가 EXECUTED이고 그 interval에 fixed.json이 없으며 어느 interval에도 CONFLICT_AFTER_RULING이 없고(conflict 동안 고정 거부, D4) 그 interval의 앞선 시도가 모두 FAILED·FAILED_NO_DIR이거나 continue ruling으로 해소된 경우에만 같은 명령이 fixed.json(basis "first_executed")을 만든다. 고정은 기록이며, 분석 진행 여부는 전체 판정(READY)이 정한다.
  - fixed.json은 이 경로 하나로만 만들어진다. ruling은 fixed.json을 만들지 않는다.
- ruling(econ-fwd-attempt-ruling): 사용자의 별도 승인 뒤 만든다. 예약 1개에 ruling 최대 1개다. 대상 상태와 처분은 D4. ruling은 운영자 기록이며 동결 규칙, 승인, 실행의 진위를 검증하거나 대체하지 않는다.
- 프로그램이 증명하지 않는 것: 기록은 운영자 입력과 디스크 사실의 대조이며, 실행의 진위·작성자·승인을 증명하지 않는다. 미기록 호출 검사(D4)는 지정된 원시 캔들 루트 안의 디렉터리만 보며, 그 밖의 호출이나 디렉터리를 남기지 않은 호출을 막지도 증명하지도 못한다.

D4 시도 상태, 실제 호출 수, 판정 (OPEN-1 (c), OPEN-2, OPEN-3, 발행 결정 1–4, 개정 1.1 반영)
- 시각의 의미와 근거(서로 대신하지 않는다):
  - reserved_utc: econ-fwd-attempt-reserve 실행 때의 로컬 UTC. 예약 기록의 생성 시각이며 실제 호출 시각이 아니다.
  - pull created_utc: candles-pull이 pull 디렉터리를 만들 때(첫 요청 전) 로컬 시계로 pull.json에 쓴 시각(candle_store.py:77-96). 실제 호출 시작에 가장 가까운 기록이지만 로컬 시계와 기록 파일에만 근거한다.
  - 수신 시각(page received_utc): 각 페이지 응답을 받은 로컬 시각(pages/NNNN.meta.json).
  - 서버 Date(page server_date): 응답 Date 헤더를 해석한 서버 시각(초 단위). 확정 규칙의 기준 시각은 수신 시각과 서버 Date 중 이른 쪽이다(candles.py:235-239).
  - 이 기록들로 확정할 수 없는 것(값 없음, 해석 불가, 시각 사이의 모순)은 UNVERIFIED로 중단한다. 시계 오차, 변조, 도구 결함 등 원인을 단정하지 않는다.
- 결과 기록의 state (아래 순서로 처음 해당하는 것):
  0. CONFLICT_AFTER_RULING: result를 기록할 때 같은 예약의 ruling이 이미 있음. 아래 1–7 분류는 observed_state로 함께 기록한다(증거 기록용이며 이 시도의 state를 대신하지 않는다).
  1. UNKNOWN: pull 없음이고 outcome = unknown, 또는 pull 없음이고 outcome = executed이며 exit_code = 0(성공 주장이지만 디렉터리 없음)
  2. FAILED_NO_DIR: pull 없음이고 outcome = executed이며 exit_code ≠ 0
  3. UNVERIFIED: pull이 있고 다음 중 하나 — 판정에 필요한 pull.json 값(created_utc, market, interval, requested_start, requested_end, settings.max_pages, status)이 없거나 해석 불가, status가 "complete"·"failed"가 아님(예: "running"), 기록 정합 위반(settings.page_count가 정수 1..200이 아니거나, 실제 받은 페이지 수가 정수가 아니거나 0..settings.max_pages 밖이거나, pull.json pages 배열 길이·pages/*.json 본문 파일 수·pages/*.meta.json 수가 서로 다름), 시각 모순(created_utc > 첫 페이지 received_utc), status = "complete"인데 첫 페이지 meta가 없거나 기준 시각을 계산할 수 없음
  4. VIOLATION: pull이 있고 다음 중 하나 — 요청 인자 불일치(market, interval, requested_start, requested_end가 D2 범위와 다름, settings.max_pages ≠ 예약의 max_pages), created_utc < reserved_utc, created_utc가 기한 [L+3 00:00, L+10 00:00) 밖, created_utc가 FORBIDDEN_WINDOWS 안, status = "complete"인데 확정 규칙 미충족(첫 페이지 기준 시각 < L+3 00:02)
  5. STALE: pull이 있고 created_utc − reserved_utc > RESERVATION_WINDOW_SECONDS
  6. EXECUTED: pull이 있고 status = "complete"이고 verify ok
  7. FAILED: pull이 있고 그 밖(status "failed", verify 실패)
- page_count 구분: pull.json settings.page_count는 candles-pull의 페이지당 요청 행 수(--page-count, 1..200)이고, 실제 받은 페이지 수는 pull.json pages 배열 길이다. settings.page_count는 정수 1..200인지(아니면 UNVERIFIED)만 확인해 기록하며 max_pages나 고정값과 같아야 한다고 검사하지 않는다. 예약과 대조하는 요청 인자는 settings.max_pages다.
- 결과 기록이 없는 예약: 평가 시점 now − reserved_utc ≤ 900 s이면 RESERVED(진행 중), 초과하면 STALE_RESERVATION.
- unresolved: UNKNOWN, UNVERIFIED, VIOLATION, STALE, STALE_RESERVATION 중 ruling이 없는 시도. RESERVED는 unresolved가 아니지만 같은 interval의 다음 예약과 prepare를 막는다.
- conflict: CONFLICT_AFTER_RULING인 시도. ruling이 있어도 해소되지 않으며, 이 계약에서는 두 번째 ruling으로 덮을 수 없다(ruling은 예약당 1개). 다음 조치는 별도 사용자 결정이다. conflict가 남은 동안 그 interval과 전체 상태는 STOP_USER_DECISION이고 새 예약, 고정(fixed.json 생성), prepare, run을 거부한다. 이미 FIXED인 interval이라도 conflict를 숨기지 않는다.
- unresolved는 자동으로 해소되지 않는다. 증거(예약·결과 기록, pull 디렉터리, complete·verify 통과 사실)는 그대로 보존한다. pull을 교체·제외·재수집하거나 prepare로 넘기지 않는다.
- VIOLATION·UNVERIFIED pull은 이 계약 안에서 고정·분석에 쓰지 않고 다른 pull로 바꾸지도 않는다. 증거를 보존하고 STOP_USER_DECISION 또는 HALTED로 멈추며, 그 처리는 이 계약 밖의 별도 결정이다.
- ruling 처분(disposition)은 continue와 halt 두 가지뿐이다:
  - continue: 실제 호출 여부가 증거로 해소되고, 동결 규칙상 계속할 수 있는 비위반 상황에만 허용한다. 모든 조건이 필요하다 — 대상 state가 UNKNOWN, STALE, STALE_RESERVATION 중 하나, actual_call이 yes 또는 no(unknown이면 거부), pull 디렉터리가 있으면 actual_call = yes이고 그 pull이 complete·verify 통과가 아니며 checks의 args_match, created_after_reservation, created_before_deadline, created_outside_forbidden이 모두 true, pull 디렉터리가 없을 때만 actual_call = no 가능. continue는 그 시도를 고정하지 않으며 상한·기한 안의 다음 예약을 막지 않는다.
  - continue는 실제 호출이 있었거나 불명확한 기록의 호출 수를 줄이는 데 쓰지 않는다. pull 디렉터리가 있는 시도와 actual_call = yes인 시도는 계속 호출 수에 들어간다.
  - halt: 모든 unresolved 상태에 쓸 수 있다. VIOLATION·UNVERIFIED에는 halt만 허용한다. 그 interval의 수집을 더 진행하지 않는다(HALTED). 동결 규칙의 변경이 필요한 처리는 새 study 또는 사전등록 개정 절차로만 하며, 채팅 결정이나 ruling만으로 유리한 선택(예: 위반 pull 제외 뒤 재수집, 위반 pull 고정)을 허용하지 않는다.
  - ruling은 actual_call(yes | no | unknown)과 근거(evidence)를 기록한다. ruling은 과거 기록을 지우거나 덮어쓰지 않고, 예약 수를 줄이거나 예약을 복구하지 않으며, fixed.json을 만들지 않는다.
- 실제 live 호출 수(사전등록 10절의 "호출 시도", interval별):
  - 집계 단위는 예약이다. 예약 하나는 아래 셋 중 하나로만 분류되며 중복 가산하지 않는다(예: pull 디렉터리가 있고 ruling actual_call = yes여도 1회).
  - called(호출 있음): result의 pull 디렉터리가 있음(CONFLICT_AFTER_RULING 포함), 또는 FAILED_NO_DIR, 또는 ruling actual_call = yes. pull 디렉터리 존재와 실행 근거는 ruling의 actual_call = no보다 우선한다(늦은 pull이 온 no-call ruling 예약은 called).
  - not_called(호출 없음): pull 디렉터리 없는 시도 중 ruling actual_call = no이고 위 called 근거가 없는 것
  - undetermined(미확정): 그 밖(결과·ruling 없는 RESERVED·STALE_RESERVATION, ruling 없는 무디렉터리 UNKNOWN, actual_call = unknown ruling)
  - calls_min = called 예약 수, calls_max = calls_min + undetermined 예약 수
  - 예약은 interval당 최대 3개이므로(불변식) 이 프로토콜에서 calls_min ≤ 3이다. 이 프로토콜만으로 호출 상한이 초과된다고 단정하지 않는다. 기록 조작이나 미기록 호출 등으로 실제 상한 위반이 관측되는 경우(예약 기록 4개 이상 발견, calls_min + 미기록 호출 검사 MISMATCH 디렉터리 수 > MAX_LIVE_CALLS)는 cap_exceeded_observed = true로 기록하고 STOP_USER_DECISION이며, 원인을 단정하지 않는다.
  - 내부 재시도(HttpClient·캔들 클라이언트의 429·5xx·네트워크 오류 재시도, page meta의 attempts)는 pull 하나 안의 일이며 호출 수에 더하지 않는다.
  - 예약 상한 3은 운영 안전 상한(사용자 수락)이고, 실제 호출 상한 3(사전등록)은 calls_max로 지킨다. 예약 수와 실제 호출 수는 따로 세고 보고한다. 예약 기록은 삭제·복구하지 않는다.
- collection 판정(interval별, 위에서부터 처음 해당하는 하나):
  0. STOP_USER_DECISION(conflict): CONFLICT_AFTER_RULING 있음. fixed.json이 있어도 이 판정이 앞선다(fixed.json은 보존하고 보고에 함께 적는다)
  1. FIXED: fixed.json 있음
  2. HALTED: halt ruling 있음
  3. STOP_USER_DECISION: unresolved 있음(RESERVED는 unresolved가 아니다)
  4. COLLECTION_STOP(사전등록 9·10절): RESERVED 없음, 그리고 (calls_min ≥ 3 또는 now ≥ L+10 00:00)
  5. RESERVATION_EXHAUSTED: 예약 수 = 3, calls_min < 3, now < L+10. 그 자체로 COLLECTION_STOP이 아니며 STOP_USER_DECISION으로 집계·보고한다. 임의로 해소하지 않는다. 기한이 지나면 4의 조건에 따라 COLLECTION_STOP이 된다.
  6. COLLECTING: 그 밖(RESERVED 진행 중 포함)
- 전체 판정(위에서부터 처음 해당하는 하나):
  0. STOP_USER_DECISION(conflict·관측된 상한 위반): 어느 한 interval이라도 conflict가 있거나 cap_exceeded_observed = true. 다른 interval의 상태(COLLECTION_STOP·FIXED 포함)는 함께 보고한다.
  1. COLLECTION_STOP: 어느 한 interval이라도 COLLECTION_STOP. 다른 interval의 추가 예약·수집은 하지 않는다. 이미 진행 중인 호출의 결과와 산출물은 기록·보존한다. 다른 interval의 상태(미결 포함)도 함께 보고한다.
  2. HALTED: 어느 한 interval이라도 HALTED
  3. STOP_USER_DECISION: 어느 한 interval이라도 STOP_USER_DECISION 또는 RESERVATION_EXHAUSTED, 또는 미기록 호출 검사 MISMATCH
  4. READY: 두 interval 모두 FIXED(위 0–3에 해당 없음, 즉 conflict·미해결 위반·미결 없음)
  5. COLLECTING: 그 밖(한쪽만 FIXED 포함)
  - HALTED·STOP_USER_DECISION은 전체 READY를 막고, 다른 interval의 예약을 자동으로 진행하지 않는다(예약 거부, D3).
- 미기록 호출 검사: 원시 캔들 루트(--raw-root, 기본 real은 settings.raw_dir/upbit/candles_v06, fixture는 지정 필수)에서 market·interval·requested_start·requested_end가 이 study 범위와 같은 pull 디렉터리 중 어떤 결과 기록에도 연결되지 않은 것이 있으면 MISMATCH이며 전체 판정은 STOP_USER_DECISION(COLLECTION_STOP이 먼저 해당하면 COLLECTION_STOP과 함께 보고)이다.

D5 기한과 확정 규칙의 분리 (F4)
- 기한 판정의 기준은 예약의 reserved_utc(승인된 호출 직전의 로컬 UTC 기록)다. [L+3 00:00, L+10 00:00) 안이고 FORBIDDEN_WINDOWS 밖이어야 예약된다.
- 호출 뒤 얻는 서버 Date는 기한 판정의 호출 전 조건으로 쓰지 않는다. 서버 Date는 candles-pull 기존 확정 규칙(bucket 끝 + 120 s ≤ 로컬 수신 시각과 서버 Date 중 이른 쪽)에만 쓰이며, 결과 기록에서 첫 페이지 기준 시각으로 사후 확인한다.
- 예약 시각의 유효성만으로 실제 호출이 적법했다고 하지 않는다. 실행 인자 불일치, 실행 시각(created_utc)의 기한·금지 시간대 위반, 확정 조건 미충족은 VIOLATION, 예약·실행 시각 간격 초과는 STALE, 기록으로 확정할 수 없는 것은 UNVERIFIED이며, 모두 D4의 STOP_USER_DECISION(ruling 뒤 HALTED 가능)을 따른다.
- RESERVATION_WINDOW_SECONDS(900)는 운영상 일관성 검사다. 승인 유효기간이나 캔들 확정 규칙을 대신하지 않는다. 초과만으로 pull을 영구 제외하거나 자동 재시도하지 않는다.

D6 pull 고정과 무결성 (fwd_pulls.py는 provider 쪽. backtest/econ_fwd.py는 provider를 import하지 않는다)
- snapshot(pull_dir) → {상대 경로(POSIX): 파일 SHA-256}. pull 디렉터리 안 모든 파일(pull.json, pages/*.json, pages/*.meta.json)을 대상으로 한다.
- recheck(pull_dir, 기록된 snapshot, 기록된 pull_json_sha256) → ok 조건: 현재 snapshot = 기록 snapshot(파일 집합과 해시 모두), pull.json SHA 일치, verify_candle_pull ok, bar_export.econ_screen_pull_checks(pull_dir, L+3 00:00)의 결과(pull_dir·pull_dir_name 제외)가 고정 당시 기록과 같음.
- 실패한 시도의 snapshot도 econ-fwd-integrity와 prepare에서 같은 방식(파일 집합·해시)으로 재확인한다(T-COL 7). verify ok는 요구하지 않는다.
- 수집 판정 재계산: prepare 진입과 run의 계산 전에 수집 기록 전체로 D4 전체 판정을 다시 계산한다. READY 또는 COLLECTION_STOP(prepare만 해당, D15)이 아니면, 특히 conflict가 있으면 prepare는 파일 없이, run은 lock·출력·계산 없이 거부한다.
- 재확인 시점: prepare 진입(14절 8단계), run의 계산 전(8단계 재확인), run의 출력 전(10단계, 실행 내부), 별도 오프라인 명령 econ-fwd-integrity(10단계). 시점 사이의 변경(TOCTOU)을 원자적으로 막는다고 주장하지 않는다.
- 실패 처리:
  - prepare에서 실패: bar export·품질 계산을 하지 않고 prepare 문서에 study_status DATA_QUALITY_STOP(reason integrity_before_run)을 기록한다.
  - run 계산 전 실패: lock·출력·계산 없이 거부하고 "DATA_QUALITY_STOP (integrity_before_run)"만 출력한다.
  - run 출력 전 실패: result.json을 만들지 않고 stop.json(stop_class STOP_INTEGRITY_AFTER_RUN, 라벨 없음)만 쓴다. 계산한 값은 어떤 파일에도 쓰지 않는다.
  - econ-fwd-integrity 실패: 파일을 쓰지 않고 실패 항목만 출력하며 종료 코드 1.
  - 어떤 경우에도 다른 pull로 바꾸거나 다시 수집하지 않으며, 원본과 산출물을 고치거나 지우지 않는다.

D7 permit 격리
- EconFwdPermit은 엔진이 permit에 요구하는 세 메서드(allows_pull(doc, pull_json_sha256, out_root), admits_bars_dir(manifest), admits(daily, hourly))를 구현한다. 엔진·bar_export·bars_io는 바꾸지 않는다.
- 필드: mode, study_id, prereg_sha256, start_sha256, market, ranges {"day": [start, end], "hour": [start, end]}, pulls ((interval, pull_id, pull_json_sha256), ...), out_root, bars ((interval, bars_sha256), ...)
- 발행 조건: 사전등록 작업 파일 LF 정규화 SHA와 HEAD blob SHA = PREREGISTRATION_SHA256, start.json 검증 통과, 발행 시점에 다시 계산한 수집 전체 판정(D4) = READY(conflict·cap_exceeded_observed 없음 포함), 두 interval의 fixed.json 존재와 pull.json SHA 일치, pull provenance = mode, pull의 requested 범위 = D2의 interval별 범위, market = MARKET. real 모드는 code_state clean이고 commit = start.json의 approved_commit이며 out_root 이름 = REAL_ROOT_NAME. fixture 모드는 out_root 이름이 FIXTURE_SUFFIX로 끝남. 03 루트 이름 "econ_screen_v06_03"은 두 모드 모두 거부한다.
- 격리: 03의 EconScreenPermit은 FWD pull·bar를 받지 않고(범위 불일치), EconFwdPermit은 03 pull·bar와 고정되지 않은 pull을 받지 않는다. permit이 없으면 일반 경로(bars_io, portfolio, bar_export)의 real 거부는 그대로다.

D8 품질 (사전등록 5절)
- Q1(interval별): verify_candle_pull ok이면 PASS, 아니면 FAIL.
- Q6(interval별): Q1이 PASS일 때만 평가. 충돌 중복 수 + invalid 수 = 0이면 PASS, 아니면 FAIL. Q1이 FAIL이면 NOT_EVALUATED.
- 03의 pull_stage, reached_earliest, 두 pull 시작일 일치 조건은 적용하지 않는다(F2).
- Q2: 결측 일 수 / 487. DAY_RANGE 안의 일봉 시작 시각 집합 기준이며 앞·중간·끝 결측을 모두 센다. ≤ Q2_MAX이면 PASS.
- Q3: 결측 시간 수 / 8784. HOUR_RANGE 기준이며 앞·중간·끝 결측을 모두 센다. ≤ Q3_MAX이면 PASS.
- Q4: DAY_RANGE 전체(lookback 포함)에서 연속 결측 ≥ 3일인 run과 HOUR_RANGE 전체에서 연속 결측 ≥ 7시간인 run을 사건으로 세어 합산한다. G와의 겹침 조건은 쓰지 않는다. 합산 ≥ 3이면 FAIL. run 계산은 econ_screen._missing_runs(starts, lo, hi, step)를 쓴다.
- Q7: 비교 가능일 = 시작 시각이 HOUR_RANGE 안인 일봉 중 그날 1시간봉 24개가 모두 있는 날(최대 366일). open = 첫 시간 open, close = 마지막 시간 close, high = max, low = min이 Decimal로 정확히 같아야 일치한다. 불일치 일 수 / 비교 가능일 ≤ Q7_MAX이면 PASS. 비교 가능일 0이면 NOT_EVALUATED이며 필수 관문 미충족(DATA_QUALITY_STOP)이다. lookback 일봉은 비교하지 않는다.
- 보고 전용: 비교 가능일의 거래량 집계 불일치 일 수, last_tick_missing(interval별 수), null bar 사용 건수(run).
- 적용하지 않는 03 조건: 최소 평가 1,825일, 최소 왕복 20회, 양의 완전 연도 비율.
- 필수 관문 Q1·Q2·Q3·Q4·Q6·Q7 중 하나라도 PASS가 아니면 study_status DATA_QUALITY_STOP이며 조합 계산을 하지 않는다.
- 비율 판정은 Fraction으로 새로 작성한다. 03의 _ratio_check는 사전등록하지 않은 민감도 필드를 출력하므로 쓰지 않는다.

D9 계산 순서 (사전등록 6절)
1. prepare의 study_status = QUALITY_PASS 확인, run 계산 전 무결성 재확인(D6).
2. 조합별 R(F) 사전 검사: ref = execution.SCENARIOS[s].ref_time(F), bar = hourly.last_ended_by(ref), 조건 bar가 있고 bar.end_utc ≤ G_end. 엔진 평가 규칙(portfolio.py:207-212)과 같은 BarSeries.last_ended_by를 쓴다. 조건을 못 채우면 그 조합은 NOT_COMPUTABLE(reason "rf_valuation_price_missing")이며 simulate를 호출하지 않는다.
3. F1 사전 탐지: R(F)를 통과한 조합마다 cfg를 만들고 portfolio.evaluation_boundary(cfg).valuation_end > hourly.last_end이면(portfolio.py:194와 같은 조건) 조합을 하나도 계산하지 않고 study 전체를 STOP_CALCULATION_ERROR(reason "hourly_series_ends_before_valuation_end", 라벨 없음)로 끝낸다. NOT_COMPUTABLE이나 다른 라벨로 재분류하지 않는다.
4. 규칙별 신호 사전 판정: D = F..L마다 strategy.decide(RULES[rule], AsOfView(daily, D + 1일 + 120 s, horizon = G_end), D). value가 None인 날이 하나라도 있으면 그 규칙의 R(F) 통과 조합 전부가 NOT_COMPUTABLE(reason "signal_not_computable", None 날짜 수와 사유별 건수)이며 simulate를 호출하지 않는다. 이 판정은 성과 계산 전에 한다. 시나리오와 무관하다.
5. 남은 조합마다 portfolio.simulate(daily, hourly, RunConfig(rule, F, L, CAPITAL_KRW, cost_model(settings, 25, s, CAPITAL_KRW, fee_basis="inclusive"), scenario=s, fill_substitution="prereg_6_3", capacity_verified=verified), real_permit=permit if real else None).
6. 사후 검사. 하나라도 어기면 STOP_CALCULATION_ERROR(라벨 없음):
   - ledger.daily 366행, daily_log_returns 365개
   - simulate의 signals 값·사유가 4단계 사전 판정과 같음
   - ledger.verify() 통과, round_trip_report의 invariant.holds is True(정확 비교)
   - 체결 기록, 일별 보유 계열, 노출, 왕복 기록이 서로 맞음(보유 계열 합 = 노출 보유일, 체결 0이면 보유 0)
   - 모든 float 유한(econ_screen.assert_finite), 모든 일별 equity_before_trade와 equity > 0
   - D11 항등식
   - 엔진·지표 예외(DataIntegrityError, LookAheadError, AccountingError, RoundTripError, MetricError, ScreenComputationError, ValueError, ArithmeticError)

D10 라벨 (사전등록 9절)
- 조합 라벨은 위에서부터 처음 해당하는 하나만 붙인다: NOT_COMPUTABLE → NO_POSITION → OBSERVED_NET_POSITIVE(순평균 > 0) / OBSERVED_NET_NONPOSITIVE(순평균 ≤ 0).
- NO_POSITION: 체결 0건, 일별 보유 계열 전부 0, 노출 보유일 0이 모두 성립. 셋 중 일부만 성립하면 STOP_CALCULATION_ERROR.
- study 수준 상태: COLLECTION_STOP, DATA_QUALITY_STOP(prepare 품질 실패, 8단계 무결성 실패), STOP_CALCULATION_ERROR, STOP_INTEGRITY_AFTER_RUN, COMPUTED. 두 STOP에는 조합 라벨이 없다.
- 결과 라벨은 PRIMARY(M20, E0)의 라벨이다. M120 결과로 대체하거나 보완하지 않는다.
- 정보 제한: 숫자 기준을 두지 않는다. 왕복 수, 보유일, 노출 비율을 항상 기록하고 "정보 제한" 판단은 결과 열람 보고(범위 밖)에서 한다.
- NO_POSITION 조합에도 미체결·취소 건수를 기록한다.

D11 수치 검증
- 정확 비교:
  - ledger.daily[0].equity_before_trade == 초기 현금(Decimal, 정확)
  - round_trips: 가상 청산 포함 왕복 손익 합 == 최종 자산 − 초기 현금(정밀도 100, 정확)
  - 다리별 비용 항등식은 기존 ledger 검사(상대 1e-30)를 그대로 쓴다.
- float 항등식: |math.fsum(r) − math.log(최종 자산 / 초기 현금)| ≤ IDENTITY_ABS_TOL(1e-12, 절대). r = metrics.daily_log_returns(ledger), 최종 자산 = ledger.daily[-1].equity.
  - math.fsum은 float 합산의 반올림 오차를 줄이는 방법이다(입력 float들의 정확한 합을 마지막에 한 번 반올림). 각 항(log 값)이 이미 가진 반올림 오차는 그대로 남는다.
  - 1e-12는 우선 후보이며 보편적 오차 보장이 아니다. 선례는 tests/test_backtest_core.py:327(절대 1e-12, 196일)이다.
  - 새 연구 조건(예: |r_i| ≤ 1)을 추가하지 않는다.
  - 적용 가능성 검증(T-NUM): Decimal 정밀도 100으로 계산한 Σ ln(E_i+1 / E_i)와 ln(최종/초기)를 기준값으로 두고, float 결과의 오차를 측정해 1e-12 이하인지 확인한다. 합성 경로는 큰 수익률(하루 |r| > 1 포함), 낮은 양의 자산(초기 현금의 1e-6 수준), 수수료 25 bp·κ·ι, 기준 시각 뒤 대체 체결, virtual_fallback 청산을 각각, 그리고 함께 포함한다.
  - T-NUM에서 1e-12를 넘는 경우가 나오면 허용 오차·경로를 바꾸지 않고 IMPLEMENTATION을 STOP하며 PROPOSED_ERRATA로 보고한다.
- 실행 중 비유한 값, 양수가 아닌 자산, 정확 비교 실패, float 항등식 불일치는 모두 STOP_CALCULATION_ERROR다. 허용 오차를 통과시키려고 실행 결과를 보고 기준을 넓히지 않는다.

D12 매수보유 비교 (사전등록 8절)
- 계산: m = benchmarks.market_log_returns(ledger), (c_b, c_s) = benchmarks.leg_cost_logs(costs), r_bh = benchmarks.b2_returns(m, c_b, c_s), 지표 = performance.series_metrics(r_bh, t_days). 진입 비용은 첫 수익률에, 청산 비용은 마지막 수익률에 각 1회.
- 보고: status "compared"일 때 net_mean_difference(전략 순평균 − 매수보유 순평균), cumulative_difference(전략 누적 순수익 − 매수보유 누적 순수익).
- ledger.daily의 price_source에 "carried"가 하나라도 있으면 status "not_comparable_carried"이고 차이 값은 null이며 전략 값은 유지한다. 전략의 carried 건수는 D13 price_sources에 따로 기록한다.
- B1, benchmarks.compare, benchmarks.alignment, econ_screen.describe, econ_screen.screen_flags는 호출하지 않는다. 결과 JSON 어디에도 키나 문자열 값으로 "b1", "B1", "flag", "SCREEN_FLAG"가 나오지 않는다.
- carried 분기는 합성 ledger 단위 시험(T-B2a)으로 검증한다. "R(F) 사전 검사를 통과한 실행에서 carried가 생기지 않는다"는 주장은 Ci 시점의 portfolio.py(207-212, 243-245)·data.py(152)와 T-B2b 시험의 경우들로만 한정하며 일반 증명이 아니다.

D13 조합별 보고값 (사전등록 7절, 라벨이 NOT_COMPUTABLE이 아닌 조합만 metrics를 가짐)
- metrics 필수 키: net_mean_log_return, annualized_net_log_return, cumulative_net_return, mdd, recovery_days, round_trips {including_virtual_exit, completed_only}, holding_days, exposure, break_even_fee, cost_analysis, signal_none {count, by_reason}, fill_kinds {primary, substituted, virtual_fallback}, unfilled, cancelled, price_sources {ref_close, last_close, carried}, null_last_tick_bar_use, buy_and_hold, identity {fsum, ln_ratio, abs_error, tolerance}
- 값의 형식: 숫자 지표는 performance.value 형식({"value": float|null, "reason": str|null, ...}), KRW 금액은 문자열 Decimal, 건수는 int.
- break_even_fee는 cost_analysis 결과에 03과 같은 자본 표기 보정(capital_krw = "10000000", 원 상수는 capital_krw_module_constant)을 한다.
- recovery_days와 null_last_tick_bar_use는 econ_screen의 공개 함수를 쓴다.
- NOT_COMPUTABLE 조합은 metrics = null이고 사유와 사전 판정 정보만 가진다. 성과값을 0으로 바꾸지 않는다.

D14 재사용과 private 의존
- 공용 모듈은 바꾸지 않고 다음 공개 helper를 직접 import한다:
  - backtest.econ_screen: recovery_days, null_last_tick_bar_use, assert_finite, ScreenComputationError, acquire_run_lock, begin_output, finish_output, verify_output, json_bytes, tree_files, lf_normalized_sha256, utc_stamp, synthetic_bars(시험용)
  - backtest.portfolio: simulate, RunConfig, evaluation_boundary / backtest.strategy: decide, RULES / backtest.data: AsOfView, BarSeries, DataIntegrityError, LookAheadError / backtest.execution: SCENARIOS
  - backtest.settings: cost_model, load_cost_settings, settings_hashes / backtest.benchmarks: b2_returns, market_log_returns, leg_cost_logs / backtest.performance: series_metrics, max_drawdown_log, exposure, mean, value, MetricError
  - backtest.round_trips: pair_round_trips, round_trip_report, RoundTripError / backtest.cost_analysis: cost_analysis / backtest.metrics: daily_log_returns, cost_totals, order_counts / backtest.ledger: AccountingError
  - provider 쪽(fwd_pulls.py와 cli.py에서만): providers.upbit.bar_export(export_bars, econ_screen_pull_checks, BarExportError), providers.upbit.candle_store(verify_candle_pull, PULL_FILE), backtest.bars_io.load_bars, storage.atomic(atomic_create_new_bytes, sha256_file)
- private 의존 목록(고정, 1개): backtest.econ_screen._missing_runs. 시험 T-PRIV가 그 동작(앞·중간·끝 결측 run의 첫 결측 시작과 길이, 범위 밖 시작 무시)을 고정한다. 목록 밖 private 이름(밑줄로 시작하는 다른 모듈의 이름)을 import하면 PRECOMMIT_AUDIT 실패다.
- 아키텍처 제약: backtest/econ_fwd.py는 moneylab.providers, moneylab.research, subprocess, 네트워크 모듈을 import하지 않는다(tests/test_backtest_architecture.py가 backtest/**를 자동 검사). git subprocess와 provider 호출은 cli.py와 fwd_pulls.py에 둔다. 이 제약과 충돌하는 재사용이 필요하면 STOP하고 최소 대안을 PROPOSED_ERRATA로 보고한다.

D15 CLI와 입출력 스키마 (cli.py, CLI_EDIT_EXCEPTION. 모든 명령은 오프라인이고 네트워크·live 경로를 호출하지 않는다)
- 공통 옵션: --source real|fixture (기본 real), --out <study root>. real 모드의 root는 settings.processed_dir/econ_fwd_m20로 고정하며 다른 --out은 거부한다. fixture 모드는 --out이 필수이고 이름이 FIXTURE_SUFFIX로 끝나야 한다. --now <ISO UTC>는 fixture 모드 전용이며 real에서 주면 거부한다.
- 종료 코드: 0 = 정상 완료(또는 상태 출력 성공), 1 = 거부·STOP·검사 실패. 3은 쓰지 않는다.
- 명령:
  - econ-fwd-start --t-go <ISO UTC> --approved-commit <40 hex> --approved-tree <40 hex>: <root>/start.json 생성
  - econ-fwd-attempt-reserve --start-record <path> --interval day|hour --max-pages <int> --approval-ref <text> [--raw-root <path>]: 예약 생성, 실행할 candles-pull 명령 출력
  - econ-fwd-attempt-result --start-record <path> --reservation <예약 파일 경로> (--pull-dir <path> | --no-pull-dir) --exit-code <int> --outcome executed|unknown: 결과 생성(예약당 첫 result만, 두 번째는 거부), 조건이면 fixed.json 생성. ruling 뒤 늦은 결과는 CONFLICT_AFTER_RULING으로 기록하고 fixed.json을 만들지 않는다
  - econ-fwd-attempt-ruling --start-record <path> --reservation <예약 파일 경로> --actual-call yes|no|unknown --disposition continue|halt --evidence <text> --ruling-ref <text>: ruling 생성(결과 기록이 없는 STALE_RESERVATION도 이 입력으로 처리. 900 s 이내 RESERVED는 ruling 대상이 아니며 결과 기록으로 처리). fixed.json을 만들지 않는다
  - econ-fwd-collect-status --start-record <path> [--raw-root <path>]: 읽기 전용. 파일을 쓰지 않는다.
  - econ-fwd-prepare --start-record <path> [--raw-root <path>]: prepare-<stamp>/ 생성
  - econ-fwd-run --prepare <dir> --expect-prepare-manifest-sha256 <64 hex>: run-lock 획득 후 run-<stamp>/ 생성
  - econ-fwd-integrity --start-record <path> [--run <dir>] [--raw-root <path>]: 읽기 전용. 파일을 쓰지 않는다.
- 공통 JSON 규칙: 모든 파일은 econ_screen.json_bytes(정렬 키, indent 1, ensure_ascii False, allow_nan False, 끝 LF) 형식. 시각은 "YYYY-MM-DDTHH:MM:SS.ffffffZ" 문자열(UTC), 날짜는 "YYYY-MM-DD", SHA-256은 64자 소문자 hex, Decimal 금액은 문자열. 모든 문서는 필수 키 schema, kind, study_id(= STUDY_ID), mode(MODES)를 가진다. 기록 파일은 만든 뒤 바뀌지 않는다. 아래에서 "필수"가 아닌 키는 없으며, null 허용은 명시한 것만이다.
- start.json (schema START_SCHEMA, kind "start"):
  - t_go: 시각, f: 날짜, l: 날짜, day_range: {start: 시각, end: 시각}, hour_range: {start: 시각, end: 시각}, market: "KRW-BTC"
  - approved_commit: 40 hex, approved_tree: 40 hex, code_state: object(backtest_code_state 결과), prereg: {path: str, sha256: 64 hex, blob_sha256: 64 hex}, constants_sha256: 64 hex, created_utc: 시각
  - 불변식: f·l·두 범위가 D2 식과 같다. 다시 읽을 때 불일치하면 STOP.
- reserve (schema ATTEMPT_SCHEMA, kind "reserve"):
  - interval: "day"|"hour", attempt_no: 1..3, reserved_utc: 시각, start_sha256: 64 hex, approval_ref: 비어 있지 않은 str(검증하지 않음), raw_root: 절대 경로 str
  - expected_args: {market: str, interval: str, start: 시각, end: 시각, max_pages: int(≥ MIN_MAX_PAGES), source: "live"|"fixture"} (page_count는 예약 인자가 아니다)
  - command: str(실행할 candles-pull 명령), previous: [{attempt_no: int, reservation_sha256: 64 hex}](앞선 예약, 없으면 [])
- result (kind "result"):
  - interval, attempt_no, reservation_sha256: 64 hex, recorded_utc: 시각, operator: {exit_code: int, outcome: "executed"|"unknown"}
  - pull: null 또는 {dir: 절대 경로 str, dir_name: str, pull_id: str, pull_json_sha256: 64 hex, created_utc: 시각|null, status: str|null, market: str|null, interval: str|null, requested_start: 시각|null, requested_end: 시각|null(이 여섯 값의 null은 pull.json에 없거나 해석 불가임을 뜻하며 state는 UNVERIFIED), settings_max_pages: int|null, settings_page_count: int|null(페이지당 요청 행 수, 기록 전용), pages_received: int|null(pull.json pages 배열 길이), page_files: int(pages/*.json 본문 수), page_meta_files: int(pages/*.meta.json 수), snapshot: {상대 경로: 64 hex}(비어 있지 않음), snapshot_sha256: 64 hex(snapshot의 정규 JSON SHA), verify: {ok: bool, problems: [str]}, pull_checks: object(econ_screen_pull_checks 결과에서 pull_dir 제외), confirmation: {page0_received_utc: 시각|null, page0_server_date: 시각|null, page0_reference_utc: 시각|null, required_utc: 시각, met: bool|null}}
  - checks: {record_complete, record_consistent, args_match, created_after_reservation, within_reservation_window, created_before_deadline, created_outside_forbidden, confirmation_met} 각 bool|null. pull이 null이면 전부 null, 필요한 값이 없어 계산할 수 없는 항목은 null(이 경우 state는 UNVERIFIED). created_before_deadline은 created_utc가 [L+3 00:00, L+10 00:00) 안인지를 뜻한다. confirmation_met은 status가 "complete"가 아니면 null
  - state: "CONFLICT_AFTER_RULING"|"EXECUTED"|"FAILED"|"FAILED_NO_DIR"|"UNKNOWN"|"UNVERIFIED"|"VIOLATION"|"STALE", state_reasons: [str]
  - observed_state: D4 1–7 분류 값("EXECUTED"|"FAILED"|"FAILED_NO_DIR"|"UNKNOWN"|"UNVERIFIED"|"VIOLATION"|"STALE"). state가 CONFLICT_AFTER_RULING이 아니면 state와 같다
  - prior_ruling_sha256: 64 hex|null. state가 CONFLICT_AFTER_RULING이면 그 ruling의 SHA-256(필수), 아니면 null
  - 불변식: 예약당 result 1개. state가 CONFLICT_AFTER_RULING ⇔ prior_ruling_sha256 ≠ null
- ruling (kind "ruling"):
  - interval, attempt_no, reservation_sha256: 64 hex, result_sha256: 64 hex|null(결과 없는 예약), state_at_ruling: "STALE_RESERVATION"|"UNKNOWN"|"UNVERIFIED"|"VIOLATION"|"STALE", actual_call: "yes"|"no"|"unknown", disposition: "continue"|"halt", evidence: 비어 있지 않은 str, ruling_ref: 비어 있지 않은 str(검증하지 않음), recorded_utc: 시각
  - 거부 조건: 같은 예약의 ruling이 이미 있음(CONFLICT_AFTER_RULING을 두 번째 ruling으로 덮는 시도 포함), 대상 상태가 위 목록 밖(EXECUTED, FAILED, FAILED_NO_DIR, RESERVED, CONFLICT_AFTER_RULING), D4의 처분 제약 위반(VIOLATION·UNVERIFIED에 continue, actual_call unknown에 continue, pull 디렉터리가 있는데 actual_call no, complete·verify 통과 pull에 continue, checks 조건 미충족에 continue)
- fixed.json (kind "fixed"):
  - interval, attempt_no, reservation_sha256: 64 hex, result_sha256: 64 hex, basis: "first_executed", pull_dir: str, pull_id: str, pull_json_sha256: 64 hex, snapshot: {상대 경로: 64 hex}, snapshot_sha256: 64 hex, pull_checks: object, fixed_utc: 시각
  - 불변식: 연결된 result의 state = EXECUTED. interval당 최대 1개. ruling으로 만들어지지 않는다.
- collect-status 출력(파일 없음): interval별 {reservations: int, calls_min: int, calls_max: int, attempts: [{attempt_no, state, observed_state, ruled: bool, call_class: "called"|"not_called"|"undetermined"}], conflicts: [attempt_no], fixed: bool, status}, overall status(D4 목록 중 하나), cap_exceeded_observed: bool, mismatch_dirs: [dir_name]. 가격·성과 값은 없다.
- prepare-<stamp>/ (econ_screen.begin_output/finish_output, kind "prepare"):
  - quality.json: {schema, kind "prepare_quality", study_id, mode, evidence, collection: {overall: str, per_interval: object}, integrity: {ok: bool, failures: [str]}, pulls: {day|hour: {pull_id, verify_ok, status, duplicates_conflicting: int, invalid: int, duplicates_identical: int|null, excluded_out_of_range: int|null, at_or_after_requested_end: int|null, warnings_count: int}} | null, quality: {Q1, Q2, Q3, Q4, Q6, Q7, report_only} | null, study_status: "QUALITY_PASS"|"DATA_QUALITY_STOP"|"COLLECTION_STOP", reasons: [str]}
  - Q 항목 형식: Q1·Q6 {day: 상태, hour: 상태}; Q2·Q3 {status, missing: int, expected: int, ratio: str(Fraction), threshold: str}; Q4 {status, events: [{interval, first_missing: 시각, missing: int}], count: int, max_events: 3}; Q7 {status, comparable_days: int, mismatched_days: int, first_mismatch: 날짜|null, threshold: str}; 상태는 "PASS"|"FAIL"|"NOT_EVALUATED"
  - report_only: {volume_mismatched_days: int|null, last_tick_missing: {day: int, hour: int}}
  - manifest.json: {schema, kind "prepare", study_id, mode, evidence, created_utc, start_sha256, start: start.json 내용, prereg: {...}, constants_sha256, fixed: {day|hour: {fixed_sha256, pull_json_sha256, snapshot_sha256}} | null, bars: {day|hour: {dir, bars: int, bars_sha256}} | {}, permit: object|null, code_state, python: str, quality_sha256}
  - bars/<pull_id>/ (bar_export 결과, QUALITY_PASS 또는 품질 FAIL이어도 export가 끝난 경우)와 SHA256SUMS.txt
  - COLLECTION_STOP: collection이 COLLECTION_STOP이면 export·품질 없이 study_status COLLECTION_STOP 문서를 쓴다. collection이 READY도 COLLECTION_STOP도 아니면 prepare는 파일 없이 거부한다.
- run-<stamp>/ (kind "run"):
  - result.json(study_status "COMPUTED"일 때만): {schema, kind "run_result", study_id, mode, evidence, labels_note: "SYNTHETIC/NOT_EVIDENCE or FORWARD_DESCRIPTIVE; FEE_UNCONFIRMED; COSTS_ASSUMED", start: {t_go, f, l, sha256}, prepare: {dir_name, manifest_sha256}, settings: object(settings_hashes), constants_sha256, study_status: "COMPUTED", primary: {rule: "M20", scenario: "E0", label: str}, combinations: [6개, 순서 (M20,E0),(M20,E1),(M20,E2),(M120,E0),(M120,E1),(M120,E2)]}
    - combination: {rule, scenario, fee_bps: 25, capital_krw: "10000000", label: "NOT_COMPUTABLE"|"NO_POSITION"|"OBSERVED_NET_POSITIVE"|"OBSERVED_NET_NONPOSITIVE", reason: str|null, precheck: {rf: {ref_utc: 시각, bar_start: 시각|null, bar_end: 시각|null, source: "ref_close"|"last_close"|null}, signals: {none_days: int, by_reason: {str: int}}}, metrics: object(D13)|null}
    - 불변식: metrics가 null ⇔ label = NOT_COMPUTABLE. 금지 키·문자열(D12) 없음. 조합 수 = 6.
  - stop.json(STOP일 때만, result.json과 동시에 존재하지 않음): {schema, kind "run_stop", study_id, mode, stop_class: "STOP_CALCULATION_ERROR"|"STOP_INTEGRITY_AFTER_RUN", reason: str, where: str, combination: {rule, scenario}|null}. 성과 값·라벨·부호를 담지 않는다.
  - manifest.json: {schema, kind "run", study_id, mode, evidence, created_utc, start_sha256, prepare_manifest_sha256, permit: object, code_state, python, constants_sha256, output: {file: "result.json"|"stop.json", sha256: 64 hex}}
  - run-lock: <root>/run-lock(econ_screen.acquire_run_lock). 03 루트의 lock은 건드리지 않는다. 계산 전 거부에서는 lock을 만들지 않는다. lock 뒤 실패는 lock과 부분 출력을 남긴다(03 선례).
- 구현 선택·계산값: 함수·클래스의 내부 이름(위에 명시한 CLI 이름·파일 이름·스키마 키·D9의 reason 문자열 제외)은 구현 선택이고, constants_sha256은 D1의 CONSTANTS 내용과 직렬화 규칙에서 결정되는 계산값이다. 둘 다 구현 때 정하거나 계산해 보고하며, 아직 정해지지 않았다는 이유로 이 계약이 미완결인 것은 아니다.

D16 출력 정책 (결과 열람을 만들지 않음)
- econ-fwd-run의 표준 출력: 증거 라벨, 출력 디렉터리 경로, 출력 파일과 SHA256SUMS.txt의 SHA-256, 조합 수(6), "completed" 또는 "STOP <stop_class>", 그리고 "results are not printed; opening them needs its own approval". 라벨, 순평균, 부호, NOT_COMPUTABLE 수, 매수보유 비교는 출력하지 않는다.
- econ-fwd-prepare, econ-fwd-collect-status, econ-fwd-integrity의 출력은 사전등록 10절이 분석 전에 허용한 것(파일 목록, 해시, verify 결과, pull 상태, 오류 분류, 건수, 결측 수, 품질 관문 통과 여부)만이다. 가격·거래량 값은 출력하지 않는다.
- 시험은 결과 파일을 TASK_TEMP_ROOT 아래 pytest tmp 경로 안에서만 읽는다. gate 보고에는 합성 결과의 값을 쓰지 않고 시험 이름·통과·실패만 쓴다.

D17 T_go·F·L 경계
- 이 계약에서 econ-fwd-* 명령은 pytest 시험 안에서만 실행되고, 모든 출력 root·raw root는 tmp 경로이며 settings의 processed_dir·raw_dir는 시험에서 tmp 경로로 바꾼다(monkeypatch).
- 모든 econ-fwd 합성 시험은 tmp_path 아래의 raw·processed·out 경로를 명시적으로 주입한다(--out, --raw-root, --start-record, --prepare 등 경로 인자와 settings). Settings.data_dir의 기본값은 cwd 기준 상대 경로 Path("data")이지만(config.py:38), 작업 디렉터리를 TARGET으로 맞춘 것만으로 기존 연구 데이터가 안전해졌다고 보지 않는다. 경로 주입 없이 기본 data 경로에 닿는 시험은 PRECOMMIT_AUDIT 실패다.
- 저장소 data 루트에 econ_fwd_m20* 경로가 생기면 STOP이다(PRESERVATION_CHECK P4).
- real 모드 시험이 쓰는 real provenance pull은 시험이 tmp 경로에 만든 합성 pull이다(tests/test_econ_screen.py의 real_pulls 선례). 실데이터가 아니다.

## REQUIREMENT_MAPPING

REQUIREMENT_MAPPING (사전등록 조항 → 설계 → 시험 이름 접두어. 시험 파일: S = tests/test_econ_fwd.py, C = tests/test_econ_fwd_collection.py):
- 3.1 시작·T-ID → D2 → S test_tid_*: F·L 계산(T_go 자정 정각 경계 포함), start.json 누락·변조·불일치 시 prepare·run STOP, real 모드 dirty·commit·tree 불일치 거부
- 3.2·3.3 경계·항등식, T-B1–7, R7 → D9, D11 → S test_tb1_* … test_tb7_*(E0·E1·E2 각각: 366행·365개, 첫 E_pre, 항등식, F 진입·L+1 청산 비용 포함, 기준 시각 뒤 대체 체결, virtual_fallback, 왕복 손익 합), S test_tnum_*(D11 합성 경로와 고정밀 기준값)
- 4절 범위, R1 → D2 → S test_r1_*(F−120 일봉이 있으면 M120 F 신호 계산, 없으면 NOT_COMPUTABLE, [F−20, L] 결측 시 M20 NOT_COMPUTABLE, 범위 길이 487·8784)
- R6 → D3 → C test_r6_*(fixture 모드 candles-pull 경로 pull_to_store로 --start/--end 범위 일치, max_pages 부족 시 ProviderError와 failed pull 보존, MIN_MAX_PAGES 미만 예약 거부)
- 5절 품질, T-Q, R3, R4 → D8 → S test_tq_*(Q2·Q3 분모와 앞·끝 결측, Q4 lookback 포함·합산 경계 2/3건, Q7 비교 가능일 정의와 0일 DATA_QUALITY_STOP, 03 조건 미적용, reached_earliest False와 시작일 불일치에도 Q1·Q6 PASS), S test_priv_missing_runs
- 6절 T-K1(a)(b)(c), T-K1-규칙 일치, T-C1, R2 → D9 → S test_tk1_*(품질 실패 시 simulate 호출 0, R(F) 없는 조합만 NOT_COMPUTABLE·simulate 미호출·metrics null, 행·수익률 개수 조작 시 STOP), S test_tk1_rule_*(ref_close, last_close, 가격 없음, G_end 경계 × E0·E1·E2에서 사전 검사의 bar·가격·출처 = 엔진 ledger.daily[0]), S test_tc1_*(데이터 부족 NOT_COMPUTABLE vs 정상 현금 신호 NO_POSITION 또는 부호 라벨), S test_f1_*(끝 1시간봉 결측 → simulate 호출 0으로 STOP_CALCULATION_ERROR, 사전 탐지를 건너뛴 직접 호출은 엔진 DataIntegrityError와 같은 조건)
- 7절 보고값 → D13 → S test_report_keys_*
- 8절, T-B2, R5 → D12 → S test_tb2_*(매수보유 비용 각 1회, B1·flag 키·문자열 없음), S test_tb2a_carried_synthetic_ledger(not_comparable_carried, 전략 값 유지), S test_tb2b_carried_unreachable_*(R(F) 통과 경로의 결측 패턴에서 carried 0)
- 9절 라벨, T-L → D10 → S test_tl_*(라벨별 fixture, 조합당 하나, 우선순위, NO_POSITION 기록 불일치 STOP, primary 라벨 위치)
- 10절, T-COL 1–8 → D3–D6 → C test_tcol1_*(예약 4번째 거부, 실패 호출 산입, calls_max ≥ 3 시 거부), C test_tcol2_*(page meta attempts > 1이어도 호출 수 1), C test_tcol3_*(기한 경계 L+3 − 1 µs 거부, L+3 00:05 허용, L+10 − 1 µs 허용, L+10 거부, 금지 시간대 거부), C test_tcol4_*(최초 EXECUTED 고정, 이후 교체·재고정 거부), C test_tcol5_*(한쪽 고정 시 READY 아님, prepare 거부), C test_tcol6_*(COLLECTION_STOP 시 bar export·simulate 호출 0), C test_tcol7_*(실패 pull 바이트 불변, 변경 시 integrity 실패), C test_tcol8_*(prepare·run 계산 전 무결성 실패 DATA_QUALITY_STOP·lock 없음, 출력 전 실패 stop.json만·result.json 없음, 다른 pull로 바꾸지 않음)
- 10절 시도 상태(발행 결정 1–4) → D3, D4, D5 → C test_attempt_states_*(RESERVED, STALE_RESERVATION, UNKNOWN, FAILED_NO_DIR, UNVERIFIED, VIOLATION, STALE, EXECUTED, FAILED 분류와 순서; 실행 인자 불일치·created_utc 기한 밖·금지 시간대·확정 조건 미충족은 VIOLATION; created_utc 없음·status "running"·페이지 기록 불일치·created_utc > 첫 수신 시각은 UNVERIFIED; 유효한 예약 뒤의 위반 pull도 VIOLATION), C test_page_count_*(settings.page_count가 max_pages와 달라도 위반 아님, page_count 정수 1..200 밖은 UNVERIFIED, settings.max_pages ≠ 예약 max_pages는 VIOLATION, 받은 페이지 수 > max_pages는 UNVERIFIED), C test_ruling_*(--reservation만으로 결과 없는 STALE_RESERVATION 처리, RESERVED ruling 거부, VIOLATION·UNVERIFIED에 continue 거부·halt 허용, actual_call unknown에 continue 거부, pull 디렉터리가 있는데 actual_call no 거부, complete·verify pull에 continue 거부, 처분 값 fix_literal 등 목록 밖 거부, ruling이 fixed.json을 만들지 않음, 중복 ruling 거부, 예약 수·calls_min·과거 기록 불변), C test_violation_pull_never_fixed(위반 pull이 fixed·prepare로 가지 않고 다른 pull로 바뀌지 않음), C test_unrecorded_dir_mismatch, C test_reservation_exhausted_not_collection_stop(기한 전 STOP_USER_DECISION, 기한 뒤 COLLECTION_STOP), C test_status_precedence_*(interval별 0–6 순서, 전체 0–5 순서: 한쪽 COLLECTION_STOP이면 다른 쪽이 COLLECTING이어도 전체 COLLECTION_STOP·다른 interval 예약 거부·진행 중 결과 기록 허용, 한쪽 HALTED·STOP_USER_DECISION이면 READY 아님·다른 interval 예약 거부, 두 쪽 FIXED일 때만 READY, conflict가 있으면 COLLECTION_STOP·FIXED보다 STOP_USER_DECISION이 앞섬)
- ruling 뒤 늦은 결과(개정 1.1) → D3, D4, D6, D7 → C test_result_first_only(예약당 첫 result만 기록), C test_result_duplicate_refused(두 번째 result 거부·파일 불변·종료 코드 1), C test_late_pull_after_no_call_ruling(STALE_RESERVATION에 actual_call = no ruling 뒤 pull 디렉터리가 있는 result → CONFLICT_AFTER_RULING, observed_state 기록, 그 예약이 called로 집계, 기존 ruling 불변), C test_result_after_yes_call_ruling(actual_call = yes ruling 뒤 result → CONFLICT_AFTER_RULING, 호출 1회만 집계), C test_conflict_with_fixed_interval(이미 FIXED인 interval에서 다른 예약의 conflict 발생 시 interval·전체 STOP_USER_DECISION, fixed.json 보존·보고, READY 아님), C test_conflict_blocks_progress(conflict 동안 두 interval 모두 새 예약 거부, EXECUTED result가 와도 fixed.json 미생성, prepare 파일 없이 거부, run lock 없이 거부, permit 발급 거부, 두 번째 ruling 거부), C test_call_count_no_double_count(pull 디렉터리 + actual_call = yes ruling, FAILED_NO_DIR + yes ruling 등 같은 예약이 1회만 집계, calls_min·calls_max와 call_class)
- 관측된 상한 위반(개정 1.1, 오류 시험으로 구분) → D4 → C test_cap_exceeded_observed_*(조작된 4번째 예약 기록, calls_min + 미기록 MISMATCH 디렉터리 > 3 → cap_exceeded_observed = true·STOP_USER_DECISION·원인 단정 없음). 정상 프로토콜 시험에서는 예약 3개 불변식으로 calls_min ≤ 3임을 확인(C test_reservation_invariant_calls_within_cap)
- 경로 주입(개정 1.1) → D17 → C test_paths_injected_*(econ-fwd 합성 시험이 tmp_path raw·processed·out을 주입하고, 시험 전후 TARGET의 data 하위 파일 목록이 같음)
- 11절 오류 → D6, D9 → S test_stop_keeps_evidence_*(lock·부분 출력·원본 보존)
- T-03 → D7, D14 → S test_t03_*(03 permit이 FWD pull·bar 거부, FWD permit이 03 pull·bar와 미고정 pull 거부, permit 없이 real 거부 유지, 03 루트 이름 거부). 기존 tests/test_econ_screen.py(GOLDEN 포함)는 변경 없이 전체 실행에서 통과
- D1 상수 → S test_constants_match_contract
- D15 스키마 → S·C test_schema_*(필수 키·타입·null 규칙, 금지 키, 불변식)
- D16 출력 정책 → C test_output_policy_*(run·prepare 표준 출력에 라벨·순평균·부호·가격 문자열 없음)
- 오프라인 보장 → C test_offline_*(socket.socket 생성과 core.http.HttpClient 요청을 monkeypatch로 예외 처리한 상태에서 fixture E2E 전 과정 통과)
- fixture E2E → C test_e2e_fixture_*: econ-fwd-start → reserve → pull_to_store(가짜 캔들 client, fixture provenance) → result → collect-status → prepare → run → integrity. 모두 tmp 경로, 합성 데이터, 2090년 이후 합성 날짜.
- live·실데이터 거부 → C test_real_refusal_*(real 모드에 fixture provenance pull 거부, real 루트 밖 --out 거부, 03 루트 거부, real 모드 --now 거부, permit 없는 real bar 거부, start.json 없는 real prepare 거부)
- CLI 등록 → C test_cli_registration_*(8개 명령이 build_parser에 등록되고 기존 명령 목록이 그대로임)

## CHECK_COMMANDS

CHECK_COMMANDS (명령마다 독립 호출. 파이프·체인·리다이렉션·스크립트 없음. 경로는 절대 경로. <T> = C:/MoneyLab-futval-v8-01-precheck, <TMP> = TASK_TEMP_ROOT):
- K1 대상 시험: <PYTHON> -B -m pytest -p no:cacheprovider --basetemp <TMP>/pytest-basetemp -q <T>/tests/test_econ_fwd.py <T>/tests/test_econ_fwd_collection.py
- K2 관련 회귀: <PYTHON> -B -m pytest -p no:cacheprovider --basetemp <TMP>/pytest-basetemp -q <T>/tests/test_econ_screen.py <T>/tests/test_backtest_architecture.py <T>/tests/test_bar_export.py <T>/tests/test_architecture_and_cli.py <T>/tests/test_upbit_candles.py <T>/tests/test_upbit_candles_verify.py
- K3 전체: <PYTHON> -B -m pytest -p no:cacheprovider --basetemp <TMP>/pytest-basetemp -q <T>/tests (failed 0, errors 0)
- K4 수집 수: <PYTHON> -B -m pytest -p no:cacheprovider --basetemp <TMP>/pytest-basetemp --collect-only -q <T>/tests
- K5 ruff(5개): <RUFF> check --no-cache --config <T>/pyproject.toml <T>/src/moneylab/backtest/econ_fwd.py <T>/src/moneylab/providers/upbit/fwd_pulls.py <T>/src/moneylab/cli.py <T>/tests/test_econ_fwd.py <T>/tests/test_econ_fwd_collection.py
  - 판정: 새 파일 4개의 지적 0. cli.py는 IMPLEMENTATION 진입 때 같은 명령을 cli.py에만 실행한 기준선(K5b)과 비교해 새 지적 0.
  - K5b 기준선: <RUFF> check --no-cache --config <T>/pyproject.toml <T>/src/moneylab/cli.py
- K6 mypy(새 모듈 2개, 오류 0 필수): <PYTHON> -B -m mypy --config-file <T>/pyproject.toml --cache-dir <TMP>/mypy-cache <T>/src/moneylab/backtest/econ_fwd.py <T>/src/moneylab/providers/upbit/fwd_pulls.py
  - 새 모듈 두 파일 경로의 오류 0이 PASS 조건이다. 다른 파일의 오류가 출력되면 기존 파일을 고치거나 ignore로 숨기지 않고 STOP하여 보고한다.
- K7 git: git -C <T> status --porcelain=v1 --untracked-files=all --ignored=matching / git -C <T> diff --check / git -C <T> diff --stat / git -C <T> diff -U0 -- src/moneylab/cli.py
- 임시 경로 규칙: pytest는 --basetemp 디렉터리를 실행 시작 때 비울 수 있으므로 <TMP>/pytest-basetemp에는 이 task의 시험 출력 외에 아무것도 두지 않는다. 저장소 안에 캐시·임시 파일을 만들지 않는다(-B, -p no:cacheprovider, --no-cache, mypy --cache-dir). .venv와 data는 바뀌지 않는다. <TMP>는 PRESERVATION_CHECK 대상이 아니며 보고에 경로만 적는다.

CWD_RULES (개정 1.1, 1.2에서 세션 기준으로 바꿈):
- K1–K6과 E2E의 모든 Python·pytest·ruff·mypy 실행은 cwd = TARGET_WORKTREE에서 한다. 명령 안의 경로가 절대 경로라는 이유로 cwd도 맞다고 간주하지 않는다.
- cwd는 TARGET을 루트로 시작한 세션(SESSION_REQUIREMENT)으로 맞춘다. 세션 밖 경로로 cd하거나 그 cwd가 유지되는 것에 의존하지 않는다.
- 각 프로젝트 실행 직전에 독립 `pwd`로 cwd를 확인한다. 결과가 TARGET(/c/MoneyLab-futval-v8-01-precheck 또는 C:/MoneyLab-futval-v8-01-precheck)이 아니면 실행하지 않고 STOP하여 보고한다. cd로 바로잡지 않는다. pwd는 BUDGET의 실행 횟수에 넣지 않는다.
- pwd와 실행을 `&&`·`;` 등으로 묶지 않는다. 세션 루트를 바꾸는 이동(worktree 진입 등 설정·hook 적용이 달라지는 이동)은 하지 않는다.
- git 명령은 계속 `git -C <경로>`로 대상을 명시한다.
- TASK_TEMP_ROOT와 캐시 경로는 저장소 밖에 둔다(위 임시 경로 규칙).

## TIMING

TIMING:
- 도구 전경 한도(600 s)와 시험 실행 한도(3600 s)는 다르다. 실행이 600 s를 넘어 도구가 백그라운드로 넘기거나 처음부터 백그라운드로 실행한 경우, 그것은 같은 실행의 계속이며 실패도 새 실행도 아니다. 완료 통지로 결과를 확인하고 같은 명령을 다시 시작하지 않는다.
- 실행 1회의 벽시계 시간이 3600 s를 넘으면 STOP한다. 새 실행을 시작하지 않고, 도구가 허용하면 그 실행만 중지하며 상태를 보고한다.
- 실행 횟수는 명령을 시작한 시점에 1회로 센다. 백그라운드 전환·확인은 횟수에 더하지 않는다. sleep·반복 polling으로 기다리지 않는다.
- 경과 시간 예산은 gate 승인 메시지 수신부터 그 gate 보고까지의 시간에서 사용자 대기 시간(권한·guard ASK 창 응답 대기, 사용자 메시지 대기)을 뺀 값이다. 실행 중 대기(시험이 도는 시간)는 포함한다.

## BUDGET

BUDGET (사용자 확정 운영값. 검증된 안전 기준이 아니며 상한에 닿으면 STOP한다):
- IMPLEMENTATION: 경과 14400 s(TIMING 기준), K3 전체 3회, K1+K2 합계 12회, K4 1회(기준선), K5 6회(K5b 1회 포함), K6 6회, 수정 반복 5회(실패한 검사 뒤 ALLOWED_FILES를 고치는 1주기 = 1회), 같은 실패 연속 2회, 실행당 3600 s
- PRECOMMIT_AUDIT: K4 1회만(그 밖 실행 없음)
- CLEAN_COMMIT_E2E: K3 1회, K5 1회, K6 1회. 재실행은 새 승인이 필요하다.
- WORKSPACE_SETUP, CONTRACT_REVIEW, CLOSEOUT_REPORT: 시험·검사 실행 없음

## AUDIT_CHECKS

AUDIT_CHECKS (PRECOMMIT_AUDIT, 읽기 전용):
- A1 변경 집합 = ALLOWED_FILES 5개(A 4개, M 1개), PROTECTED diff 0, `git diff --check` 깨끗함, 예상 밖 untracked 0
- A2 cli.py: 삭제 줄 0, CLI_EDIT_EXCEPTION의 3가지 삽입만 있음, build_parser 안 삽입은 한 줄
- A3 시험 약화 수동 확인(README §14 BGA-8 준용): (A) K4 수집 수 ≥ IMPLEMENTATION 진입 기준선 + 새 시험 수, 기존 시험 파일 변경 0, 새 파일에 skip·skipif·xfail·pytest.skip(·pytest.xfail( 없음. (B) 단정 완화, 허용 오차 확대, mock·fixture 우회는 이 확인으로 판정할 수 없으므로 "독립 검토 필요"로 보고하고 PASS로 단정하지 않는다
- A4 econ_fwd.py import 목록에 moneylab.providers·moneylab.research·subprocess·네트워크 모듈 없음. 밑줄로 시작하는 외부 이름 import는 econ_screen._missing_runs 1개뿐
- A5 새 코드에 D16 위반 출력(라벨·순평균·부호·가격) 경로 없음. 결과 스키마에 금지 키 없음
- A6 D1 상수가 이 계약 값과 같음. PREREGISTRATION_SHA256이 Metadata 값과 같음
- A7 저장소 안 새 캐시·임시 파일 0(K7 status의 ignored 목록이 진입 기준과 같음)
- A8 econ-fwd 시험이 tmp_path의 raw·processed·out 경로를 명시 주입하고 기본 data 경로에 닿지 않음(D17). IMPLEMENTATION의 모든 실행 기록에 실행 직전 pwd = TARGET이 남아 있음(CWD_RULES)

## E2E_GATES

E2E_GATES (CLEAN_COMMIT_E2E, 진입: HEAD = Ci, tree = tree(Ci), clean):
- K3 1회: failed 0, errors 0. test_e2e_fixture_*, test_offline_*, test_real_refusal_*, test_cli_registration_*, tests/test_econ_screen.py(GOLDEN 포함)가 포함되어 통과
- K5(판정은 IMPLEMENTATION과 같음), K6(새 모듈 오류 0)
- 실행 전후 TARGET의 git status(ignored 포함) 동일, HEAD·tree 불변
- K3·K5·K6 실행은 CWD_RULES를 따른다(실행 직전 pwd = TARGET)
- PRESERVATION_CHECK P1–P6 통과

## PRESERVATION_CHECK

PRESERVATION_CHECK (WORKSPACE_SETUP 진입 때 기준(F0)을 만들고 이후 gate는 같은 기준과 비교한다. 기존 기준을 새 값으로 대체하지 않는다):
- P1 HOST(GIT_HOST_WORKTREE): `git -C C:/MoneyLab-gov-automation-03 for-each-ref --sort=refname --format="%(refname) %(objectname)"`, `git -C … worktree list --porcelain`, `git -C … rev-parse HEAD HEAD^{tree}`, `git -C … status --porcelain=v1 --untracked-files=all --ignored=matching`
  - 허용되는 변화: refs/heads/codex/econ-fwd-m20-impl 추가와 그 이동(C1, Ci), TARGET worktree 항목의 branch·HEAD
  - refs/codex/turn-diffs/checkpoints/… 의 이름 변화는 OBSERVED 사실(이름과 가리키는 객체)로만 기록하고 원인·생성 주체를 추정하지 않는다. PRESERVE 판정과 분리한다.
  - 그 밖의 ref·worktree·HOST HEAD·tree·status 변화는 STOP
- P2 TARGET: branch, HEAD, tree, `git status --porcelain=v1 --untracked-files=all --ignored=matching`(ignored 목록이 진입 기준과 같음)
- P3 data: `find C:/MoneyLab-futval-v8-01-precheck/data -type f -printf "%s %p\n"`와 `find C:/MoneyLab-futval-v8-01-precheck/data -type f -exec sha256sum -- {} +`의 전체 출력을 진입 기준 목록과 `cmp`로 대조하고 `wc -l`로 줄 수를 확인한다. 누락·잘림·비교 불가는 PASS가 아니다. 출력이 커서 도구가 파일로 저장한 경우 그 파일을 그대로 비교한다.
- P4 `ls -ld -- <T>/data/processed/econ_screen_v06_03/run-lock`(디렉터리), `ls -A -- <T>/data/processed/econ_screen_v06_03/run-lock`(빈 출력), `ls -d -- <T>/data/processed/econ_fwd_m20 <T>/data/processed/econ_fwd_m20-fixture`(둘 다 없음)
- P5 `git -C <T> rev-parse codex/econ-fwd-m20 codex/econ-screen-v06-03-run codex/econ-screen-v06-03-impl codex/econ-screen-v06-03` = 진입 기준(codex/econ-fwd-m20 = CANONICAL_BASE_SHA), C2 tree 안 PREREGISTRATION_PATH blob = PREREGISTRATION_BLOB
- P6 AUTO-18 worktree(C:/MoneyLab-auto-18, TARGET과 따로 판정. 다음으로 한정한다):
  - `git -C C:/MoneyLab-auto-18 rev-parse --symbolic-full-name HEAD`, `git -C C:/MoneyLab-auto-18 rev-parse HEAD`, `git -C C:/MoneyLab-auto-18 status --porcelain=v1 --untracked-files=all`(tracked·untracked 상태. ignored 전체와 venv는 대상이 아니다)
  - data/processed/auto18 기록: `find C:/MoneyLab-auto-18/data/processed/auto18 -type f -printf "%s %p\n"`, `find C:/MoneyLab-auto-18/data/processed/auto18 -type f -exec sha256sum -- {} +`
  - AUTO-19 001·002, AUTO-20 001 산출물: C:/MoneyLab-auto-18/data/processed/controlled_read_export/AUTO-19-FIRST-USE-EXPORT/001, …/AUTO-19-FIRST-USE-EXPORT/002, …/AUTO-20-FIRST-USE-PREREG-EXPORT/001 각각에 같은 두 find(경로·크기, 해시)
  - 해당 경로의 기존 목록: `ls -A -- C:/MoneyLab-auto-18/data/processed/controlled_read_export/AUTO-19-FIRST-USE-EXPORT C:/MoneyLab-auto-18/data/processed/controlled_read_export/AUTO-20-FIRST-USE-PREREG-EXPORT C:/MoneyLab-auto-18/data/processed/auto18`
  - 진입 기준과 cmp로 대조하고 wc -l로 줄 수를 확인한다. 본문은 열지 않는다(경로·크기·해시·이름만). 누락·잘림·비교 불가는 PASS가 아니다. 어떤 변화도 STOP이다. AUTO-18 venv를 바꿀 권한은 추가하지 않는다.
- TARGET 쪽 보존 조건(P2 TARGET venv·ignored 목록, P3 data, P4 03 run-lock·FWD 루트 부재, P5 연구 branch·사전등록 blob)은 새 세션에서도 그대로 적용한다.
- 이 정본 파일(WORK_ORDER.review-v1.2.md), 이전 발행본(WORK_ORDER.review-v1.1.md, WORK_ORDER.review.md), 기준 검토본(WORK_ORDER.review-draft.md)의 SHA-256 불변

## VERIFICATION_COMMANDS

VERIFICATION_COMMANDS (WORKSPACE_SETUP):
- V1(파일 식별): `sha256sum -- <file>`, `wc -c -l -- <file>`, `grep -c -- $'\r' <file>`(0이어야 함), `od -An -tx1 -j <BYTES−2> -- <file>`(마지막 바이트 0a, 그 앞 바이트 0a 아님). 정본 WO_SOURCE와 작성 후 WORK_ORDER_PATH에 각각 실행한다.
- V3(blob 동일성): `git -C <T> hash-object --no-filters -- <WO_SOURCE>`, `git -C <T> hash-object --no-filters -- <T>/docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md`, staged 후 `git -C <T> ls-files -s -- docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md`, C1 후 `git -C <T> rev-parse <C1>:docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md`가 모두 같아야 한다.
- `git add` 때 LF→CRLF 안내 경고는 보고 항목이며, 실제 바이트·blob 불일치만 STOP이다.

## RETRY_AND_FAILURE

RETRY_AND_FAILURE:
- 새 시험(ALLOWED_FILES 시험)의 실패: IMPLEMENTATION 안에서 BUDGET 범위로만 ALLOWED_FILES를 고치고 같은 명령으로 다시 실행한다.
- 기존 시험 실패(회귀), GOLDEN 불일치: STOP. 고치지 않는다.
- T-NUM 허용 오차 초과, 사전등록 문언과 구현의 충돌, 아키텍처 제약과 재사용의 충돌: STOP, PROPOSED_ERRATA.
- K6에서 다른 파일 오류 출력: STOP, 보고(기존 파일 수정·ignore 금지).
- 환경 문제(venv·Python·git 경로 불일치, 도구 crash, 3600 s 초과): STOP. 읽기 전용 관찰 명령만 1회 재실행할 수 있다.
- 범위 밖·보호 diff, SHA·tree 불일치, 예상 밖 untracked, 저장소 안 캐시 생성: 즉시 STOP. 되돌리기 명령을 쓰지 않는다.
- 실행 직전 pwd가 TARGET이 아님, 또는 현재 세션이 SESSION_REQUIREMENT를 충족하지 않음(CWD_RULES): 실행하지 않고 STOP. cd, 세션 이동, /add-dir, 설정 변경, 명령 체인으로 우회하지 않는다.
- guard deny, 예상 밖 ASK, ASK 거절·무응답: STOP. 재시도·변형하지 않는다.
- 예산 초과: STOP.

## STOP_CONDITIONS

STOP_CONDITIONS:
- docs/tasks/README.md §9 전체
- RETRY_AND_FAILURE의 모든 STOP
- PRESERVATION_CHECK 불일치
- WO_SOURCE 또는 작성 파일의 V1·V3 불일치
- data/** 또는 .venv/** 변경, 저장소 data 루트에 econ_fwd_m20* 생성, TASK_TEMP_ROOT 밖 econ-fwd 출력 생성
- 사전등록 C2 blob 변경

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- GIT_VERIFIABLE: CANONICAL_BASE(C2), C1, Ci의 SHA·parent·tree, WORK_ORDER_PATH blob ID와 내용 SHA-256(V3), 커밋 파일 집합(C1 1개, Ci 5개), cli.py diff 통계(삭제 0)
- CLAUDE_REPORTED: K1–K7 결과(시험 수, 수집 수, ruff·mypy 결과), 예산 사용량, PRESERVATION_CHECK 결과, constants_sha256
- INDEPENDENT: 없음(CI 없음). 사용자·외부 검토가 있으면 그것만 기록한다.

## REQUIRED_REPORT

REQUIRED_REPORT:
- TASK_ID, GATE, WORK_ORDER_COMMIT, WORK_ORDER_SHA256
- HEAD·parent·tree, 변경 파일 집합(5개 기준), PROTECTED diff, worktree clean, diff --check
- 시험·검사 결과(합성 결과 값 제외), 예산 사용량, PRESERVATION_CHECK
- 증거 등급, PROPOSED_ERRATA, DEVIATIONS, ISSUES
- <GATE>_PASS = YES / NO, READY_FOR_<NEXT_GATE> = YES / NO
- 보고는 채팅으로만 한다.

## CLOSEOUT

CLOSEOUT:
- CLOSEOUT_REPORT_PASS 조건: Ci가 TARGET_BRANCH에 있고, E2E_GATES 통과, PRESERVATION_CHECK 통과, 사전등록 C2 blob 불변, 예상 밖 변경 0.
- 범위는 로컬 구현·검증의 종결이다. push, PR, merge, main 병합을 하지 않는다.
- 종결 보고는 구현 완료를 연구 결과·관측 시작·실행 승인으로 표현하지 않는다.
- 다음 단계는 사전등록 14절 5단계(실행 코드 식별값 확정)이며 별도 계약과 승인이 필요하다.

## ISSUANCE_RECORD

ISSUANCE_RECORD:
- 기준 검토본: WORK_ORDER.review-draft.md (같은 폴더), SHA-256 be760ec153e4600c9f00cc540f53d3b227ecb7df8c13fde71b00c477a57b77ca. 이 정본은 그 파일을 덮어쓰기 없이 복사한 뒤 아래 결정 범위만 수정했다. 검토본은 보존한다.
- 검토본 작성 때 반영한 사용자 결정: OPEN-1 (c), OPEN-2(RESERVATION_WINDOW 900 s), OPEN-3(예약 상한과 실제 호출 수 분리), OPEN-4(mypy 새 모듈 오류 0), OPEN-5(BUNDLE_ELIGIBLE NO, TIMING).
- 발행 결정 1(ruling과 위반 pull): fix_literal·ruling_fix_literal 제거. 위반·미확인 pull은 이 계약 안에서 고정·분석에 쓰지 않고 다른 pull로 바꾸지 않으며, 증거 보존 후 HALTED/STOP_USER_DECISION. continue는 실제 호출 여부가 증거로 해소된 비위반 상황에만 허용하고 호출 수를 줄이는 데 쓰지 않는다. ruling은 동결 규칙·승인·실행 진위를 검증하거나 대체하지 않는다.
- 발행 결정 2(예약 상한): 예약 최대 3개를 운영 안전 상한으로 수락. 실제 호출 수와 구분하고 예약 기록은 삭제·복구하지 않는다. RESERVATION_EXHAUSTED는 STOP_USER_DECISION이며 그 자체로 COLLECTION_STOP이 아니다. 실제 호출 3회·기한 종료에 따른 COLLECTION_STOP은 사전등록 조건대로 판정한다. 이 상한은 사전등록이 허용하는 추가 호출을 막을 수 있음을 알고 수락한 것이다.
- 발행 결정 3(전체 수집 상태): 한 interval이라도 COLLECTION_STOP이면 전체 COLLECTION_STOP이고 다른 interval의 추가 예약·수집은 하지 않는다. 진행 중 호출을 강제로 중단할 수 있다고 주장하지 않으며 그 결과와 산출물은 보존한다. 한쪽의 HALTED·미결 STOP도 READY를 막고 다른 쪽을 자동 진행하지 않는다. 두 고정 pull이 있고 미해결 위반이 없어야 READY다.
- 발행 결정 4(사후 조건): 실행 인자 불일치, 실행 시각의 기한·금지 시간대 위반, 확정 조건 미충족은 STOP_USER_DECISION. 예약 시각의 유효성만으로 실제 호출의 적법성을 인정하지 않는다. reserved_utc·created_utc·수신 시각·서버 Date의 의미를 구분했다. 메타데이터로 확정할 수 없는 것은 UNVERIFIED로 중단하고 원인을 단정하지 않는다. page_count를 max_pages와 비교하지 않는다(소스상 settings.page_count는 페이지당 요청 행 수이고 받은 페이지 수는 pull.json pages 배열 길이다. D4).
- 발행 결정 5(예산·CLI): 구현 예산 14400 s, 전체 pytest 최대 3회, 대상·관련 합계 12회, 수정 반복 5회, 같은 실패 연속 2회 STOP, E2E 전체 1회 확정. 600 s 백그라운드 전환과 3600 s 실행 한도 구분 유지. CLI_EDIT_EXCEPTION의 순수 삽입 세 곳 수락, 기존 동작의 삭제·변경 불허.
- 발행 결정 6(내부 구현값): 내부 이름과 constants_sha256 값은 구현 선택·계산값이며 계약 미완결 사유가 아니다. CONSTANTS 내용·직렬화 규칙·시험 대조 기준은 D1에 있다.
- 발행은 gate 실행·구현·Git 작업의 승인이 아니다.
- 개정 1.1 (C1 전, 이전 발행본 보존): 이전 발행본 WORK_ORDER.review.md (VERSION 1.0) SHA-256 dc3ac3d1009694fc550676df79ae105abab378c714dcd8311766d216787db901 을 덮어쓰기 없이 복사한 뒤 아래만 바꿨다. 동결 사전등록, 계산, 파일 집합(5개), 예산, 그 밖의 조건은 바꾸지 않았다. 1.0 대상의 CONTRACT_REVIEW 승인은 1.1에 적용되지 않는다.
  - 변경 1(ruling 뒤 늦은 결과): 예약당 첫 result만 create-new로 받고 두 번째 result 거부. ruling이 먼저 있던 예약의 result는 CONFLICT_AFTER_RULING(observed_state, prior_ruling_sha256 기록). 기존 ruling·result·fixed 기록 불변. conflict 동안 interval·전체 STOP_USER_DECISION이며 새 예약·고정·prepare·run·permit 발급 거부. 상태 우선순위에 interval 0·전체 0 단계를 추가해 FIXED·COLLECTION_STOP보다 앞세움. 호출 집계를 예약 단위 called·not_called·undetermined로 바꿔 pull 디렉터리·실행 근거가 actual_call = no보다 우선하고 중복 가산하지 않음. 두 번째 ruling으로 충돌을 덮지 않음(다음 조치는 별도 사용자 결정). 예약 3개 불변식 유지, 관측된 상한 위반은 cap_exceeded_observed로 따로 기록. 관련 스키마(result, ruling 거부 조건, collect-status)와 시험 요구 추가.
  - 변경 2(작업 디렉터리): SESSION_ROOT와 COMMAND_CWD를 Metadata에 추가. CWD_RULES 추가(Python·pytest·ruff·mypy 실행 cwd = TARGET, 독립 cd·pwd 확인, 실행 직전 pwd 불일치 시 실행 없이 STOP, 체인·세션 이동 금지). D17에 tmp_path 경로 명시 주입 의무와 시험 추가, A8 감사 추가. PRESERVATION_CHECK에 SESSION_ROOT용 P6(목록·크기·해시만, 내용 열람 없음, AUTO-19·20 산출물 포함) 추가. WO_SOURCE를 이 파일로 변경.
- 개정 1.2 (C1 전, 이전 발행본 보존): 이전 발행본 WORK_ORDER.review-v1.1.md (VERSION 1.1) SHA-256 3cdda25bd4c22f5e0e47ceb56c9d837ce530a585aff10c16ea073f59d92bb659 를 덮어쓰기 없이 복사한 뒤 아래만 바꿨다. 상태 처리, 동결 사전등록, 계산, 허용 파일(5개), 검사 명령, 예산은 바꾸지 않았다. 1.0·1.1 대상의 CONTRACT_REVIEW 승인은 1.2에 적용되지 않는다.
  - 변경 사유: 1.1의 CWD_RULES는 세션 밖 경로로의 cd와 그 유지에 의존할 수 있었고, 도구 설명상 세션 작업 디렉터리 밖으로의 cd는 다음 호출까지 유지되지 않을 수 있어 실행 직전 pwd 확인에서 STOP이 예상됐다. 사용자는 /add-dir·설정 변경·계약 밖 cd 실험 대신 TARGET을 루트로 하는 새 Claude Code 세션에서 해결하기로 결정했다. P6의 AUTO-18 전체 venv·ignored 해시는 범위가 과도하여 사용자가 대상을 한정했다.
  - 변경 1: VERSION 1.2, STATUS ISSUED, WO_SOURCE를 이 파일로 변경.
  - 변경 2: SESSION_ROOT와 COMMAND_CWD를 C:/MoneyLab-futval-v8-01-precheck로 지정하고, SESSION_REQUIREMENT(CONTRACT_REVIEW부터 CLOSEOUT_REPORT까지 같은 새 세션)와 OTHER_WORKTREE_PROTECTED(C:/MoneyLab-auto-18)를 Metadata에 추가.
  - 변경 3: CWD_RULES에서 세션 밖 cd·유지에 의존하는 절차를 없애고 실행 직전 pwd 확인과 불일치 시 실행 없는 STOP을 유지. FORBIDDEN_ACTIONS·RETRY_AND_FAILURE를 같은 기준으로 맞춤.
  - 변경 4: CONTRACT_REVIEW에 SESSION_CHECK 추가(pwd, 사용자의 /status·/hooks 관측, 프로젝트 hook 선언 읽기, 관측 근거 없는 실제 적용 경로는 미확인).
  - 변경 5: P6을 AUTO-18 HEAD·branch·tracked/untracked 상태, data/processed/auto18 기록, AUTO-19 001·002·AUTO-20 001 산출물의 경로·크기·해시, 해당 경로의 기존 목록으로 한정. 본문 열람 없음, AUTO-18 venv 변경 권한 없음.
  - 변경 6: TARGET venv·기존 data·03 run-lock·연구 branch 보존 조건(P2–P5)이 새 세션에서도 유지됨을 명시.
