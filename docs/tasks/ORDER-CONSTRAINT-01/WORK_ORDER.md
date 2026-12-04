# Work Order: ORDER-CONSTRAINT-01 — 100만 원 기준 오프라인 주문 제약 모형

증거 라벨: SYNTHETIC / NOT_EVIDENCE / NOT_LIVE_READY. 이 task의 산출물은 전략 채택, 수익성, 실거래 준비의 근거가 아니다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: ORDER-CONSTRAINT-01
TASK_ID: ORDER-CONSTRAINT-01
TITLE: KRW-BTC 현물 100만 원 기준 오프라인 주문 제약 모형(합성 전용)
VERSION: 1.0
STATUS: ISSUED
PUBLICATION_RULE: STATUS가 PROPOSED인 파일은 계약이 아니며 C1에 쓰지 않는다. 발행본은 사용자가 수락한 검토본(이 규칙의 기준판은 VERSION 0.3)에서 VERSION과 STATUS 두 줄만 승인된 값으로 바꿔 만들고, 그 발행본의 SHA-256·바이트를 SETUP-A 승인문의 WO_SHA256·WO_BYTES로 쓴다. 수락되지 않은 다른 판(0.1, 0.2)은 발행에 쓰지 않는다.
REPOSITORY: swk3169/MoneyLab
CANONICAL_BASE_SHA: 92824d8908fde9962af7c48a588e48a6388ac90e
CANONICAL_BASE_TREE: 802c83ad9ea0fdfa688fda2ac6664b65bac1139a
CANONICAL_BASE_NOTE: 작성 시점 로컬 `origin/main` 참조 값이다. 원격 재확인 전에는 최신이라고 단정하지 않는다. SETUP-A의 ls-remote가 다르면 STOP한다.
TARGET_BRANCH: codex/order-constraint-01
TARGET_WORKTREE: C:/MoneyLab-order-constraint-01
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: Create a merge commit
REQUIRED_CI_CHECKS: ci-tests / pytest (workflow `ci-tests` = .github/workflows/ci-tests.yml, job id `pytest`, windows-latest, app github-actions)
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE
EXECUTOR: Claude Code (이 task의 모든 저장소 변경 gate). 단 PR의 draft 해제는 사용자가 GitHub에서 직접 한다.
PYTHON: C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe (읽기 전용 재사용. 이 venv의 생성·설치·업데이트·설정 변경 금지. 항상 `-B -P`로 실행)
PYTHONPATH: C:/MoneyLab-order-constraint-01/src (LOCAL_CHECKS의 모든 Python 실행에 명시)
TASK_TEMP_ROOT: 승인문에서만 전달하는 저장소 밖 새 경로(계약에 절대경로를 적지 않는다)
SHELL: 모든 명령은 Claude Code의 Bash 도구(Git Bash)에서 실행한다. grep 패턴은 GREP_COMMANDS에 적힌 작은따옴표 문자열 그대로 쓴다.

## GATE_SEQUENCE

GATE_SEQUENCE: DESIGN_INVESTIGATION -> CONTRACT_REVIEW -> WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> PUSH -> PR_CI -> MERGE -> POST_MERGE_AUDIT -> COMPLETE

DESIGN_INVESTIGATION과 CONTRACT_REVIEW는 채팅 보고로 끝났으며(설계 후보 r2 수락, 검토본 0.1–0.3), 이 Work Order가 그 결과다.

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- 명시적 Gate Authorization(APPROVAL_FORMATS)으로 한 gate씩만 진행한다. 건너뛰지 않는다.
- 후퇴는 IMPLEMENTATION으로만, 명시적 승인으로만 한다. COMMIT 뒤 수정은 새 커밋으로 하며 amend하지 않는다.
- 같은 gate의 재실행도 새 승인이다(docs/tasks/README.md §8). 새 승인은 CHECK_BUDGET의 task 전체 누적 상한을 초기화하지 않는다.
- 시험·검사 실패는 docs/tasks/README.md §9에 따라 그 자리에서 STOP이다. 같은 승인 안에서 고쳐 다시 돌리지 않는다. 수정은 새 IMPLEMENTATION 승인으로만 하며 CHECK_BUDGET의 누적 상한 안에서만 가능하다.
- WORKSPACE_SETUP은 SETUP-A(작업 공간 준비) → 사용자 수동 복사 → SETUP-B(C1 검증·커밋)다. SETUP-A 끝에 HANDOFF_PENDING으로 보고하고 멈춘다. 이 대기는 실패나 STOP이 아니다. SETUP-B는 사용자 복사 완료 진술과 별도 재개 승인이 있을 때만 시작하며 SETUP-A를 다시 실행하지 않는다.
- PR_CI와 MERGE 사이: 사용자가 GitHub에서 draft를 직접 해제한다. 이것은 gate가 아니며 Claude의 행위가 아니다. MERGE 승인은 그 해제 뒤에 따로 받는다.

## ABSOLUTE_RULES

ABSOLUTE_RULES: 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, 고정·사전등록 계약)을 참조한다. 복제하지 않고 바꾸지 않는다.

## GOAL

GOAL: 기존 backtest 엔진을 바꾸지 않고, 신규 모듈로 KRW-BTC 현물·무차입·초기 자금 100만 원의 주문 제약(최소 주문 금액, 수량 단위 내림, 수수료 포함 주문 가능 금액, 잔여 현금·dust 기록)을 합성 데이터에서 모형화한다. 원래 M20(A), 주문 제약 적용(B), B에 운영비 overlay(C)를 분리해 비교하고, 운영비·MDD는 보고만 한다.

## BACKGROUND

BACKGROUND:
- 공용 루프 `backtest/portfolio._simulate`는 매수에 현금 전부, 매도에 수량 전부를 쓰고 보유를 `1 if qty > 0`으로 판정한다. 이 판정은 `ledger.Ledger.verify`와 `round_trips.pair_round_trips`(부분 수량이면 RoundTripError)도 전제로 한다. 따라서 수량 내림·dust를 공용 루프에 넣으면 기존 study의 결과 바이트가 바뀔 수 있다.
- `Ledger.add_trade`는 `LegCost`를 직접 받고, 현금 일부 사용·수량 일부 매도도 항등식(평가액 = 현금 + 수량 × 기준가, 비용 1회 부과, 상대 허용 1e-30)으로 검사한다. 신규 모듈은 이 원장을 그대로 쓴다.
- `costs.CostModel`은 bp 단위 Decimal(`buy_fee_bps`, `sell_fee_bps`, `slippage_bps`, `impact_bps`)을 저장하고, 생성자에서 각 값이 [0, 10000) bp인지와 `slippage_bps + impact_bps < 10000`인지 검사하며 `fee_status = FEE_UNCONFIRMED`, `label = ASSUMED`를 강제한다. 수수료 시나리오에 0과 5 bp가 있다.
- `domain/bars.PROVENANCE_KINDS = ("real", "fixture", "synthetic")`. `portfolio._check_inputs`는 real을 study permit 없이는 거부하지만 fixture는 허용한다.
- 업비트 공개 문서(인증 없이 읽음, 계정 확인 아님): KRW 시장 최소 주문 금액 5,000 KRW와 호가 단위(2,000,000원 이상 1,000원)는 docs.upbit.com/kr/docs/krw-market-info(updatedAt 2026-05-04). 수수료 0.05%는 docs.upbit.com/kr/docs/upbit-strategy-toolkit-reference(updatedAt 2026-07-09)의 참고값과 주문 가능 정보 문서의 예시값이다. BTC 수량 단위는 세 문서 어디에도 없다.
- `pyproject.toml`의 `[tool.mypy] files`에 `src/moneylab/backtest`가 없다. 따라서 CI의 mypy는 신규 모듈을 검사하지 않는다(pyproject는 이번에 바꾸지 않는다).
- PYTHON의 venv는 다른 worktree(C:/MoneyLab-futval-v8-01-precheck)의 것이며 그 worktree의 src를 editable로 가리킨다. PYTHONPATH가 editable 경로보다 먼저 쓰이는지는 미확인이며 LC0에서 실제 import 경로로 확인한다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- WORKSPACE_SETUP SETUP-A: 승인문 WO_SOURCE의 `sha256sum`·`wc -c`가 WO_SHA256·WO_BYTES와 같은지 확인, `git ls-remote origin refs/heads/main` 1회, 로컬 CANONICAL_BASE 객체 확인, TARGET_BRANCH·TARGET_WORKTREE 부재 확인, `git worktree add -b codex/order-constraint-01 C:/MoneyLab-order-constraint-01 <CANONICAL_BASE_SHA>`, 빈 계약 폴더 `docs/tasks/ORDER-CONSTRAINT-01` 생성, HANDOFF 확인 뒤 HANDOFF_PENDING 보고. Claude는 계약 파일을 쓰거나 복사하지 않는다. 객체가 없으면 fetch하지 않고 STOP한다.
- 사용자 복사(Claude 밖): 사용자가 승인된 발행본을 덮어쓰기 없이 원바이트로 `C:/MoneyLab-order-constraint-01/docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md`에 복사하고 진술한다.
- WORKSPACE_SETUP SETUP-B(재개 승인 뒤): RESUME_ENTRY, C1_CHECKS, `git add -- docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md`, STAGED_CHECKS, C1 커밋 1회. 네트워크 없음.
- IMPLEMENTATION(승인 1건당): 첫 승인에서는 ALLOWED_FILES 4개를 생성하고, 이후 승인에서는 승인문의 FIX_TARGETS에 적힌 ALLOWED_FILES만 수정한다. 승인문의 TASK_TEMP_ROOT 아래에 그 승인 전용 새 하위 폴더 `run-<회차>`를 만든다(이미 있으면 STOP). 그 뒤 LOCAL_CHECKS LC0–LC4를 순서대로 1회 실행하고, 실패하면 그 자리에서 STOP·보고한다.
- PRECOMMIT_AUDIT: 읽기·감사와 LC0–LC4 1회(새 `run-<회차>` 폴더 사용).
- COMMIT: ALLOWED_FILES 4개 경로만 명시해 `git add -- <경로들>`, STAGED_CHECKS, 구현 커밋 1회.
- CLEAN_COMMIT_E2E: E2E_GATES.
- PUSH: `git push -u origin codex/order-constraint-01` 1회.
- PR_CI: docs/tasks/README.md §13의 PR 생성 조건(원격 head = 로컬 HEAD = 승인된 SHA, 같은 head/base의 열린 PR 없음)과 APPROVAL_FORMATS의 PR_CI 값이 모두 있으면 `gh pr create -R swk3169/MoneyLab --draft --base main --head codex/order-constraint-01` 1회, 그 뒤 CI_CHECKS의 읽기 조회. PR은 draft로 남겨 두고 Claude는 draft를 해제하지 않는다.
- MERGE: APPROVAL_FORMATS의 MERGE 값이 있으면 §13 사전 검증 1–7을 읽기로 모두 확인한다(1에는 사용자가 이미 draft를 해제했다는 확인이 포함된다). 모두 통과하면 `gh pr merge <N> -R swk3169/MoneyLab --merge --match-head-commit <SHA>` 1회만 실행한다. PR이 아직 draft이거나 다른 검증이 실패하면 merge하지 않고 STOP·보고한다. gh 명령이 실패하면 재시도하지 않고 읽기로 상태만 확인해 보고하고 STOP한다.
- POST_MERGE_AUDIT: `git fetch origin refs/heads/main:refs/remotes/origin/main` 1회(--all·--prune·강제 갱신 금지), §3의 구조 감사(parent 순서, tree 동일, first-parent 범위, ancestry, merge-tree 재계산, branch·worktree 보존).
- COMPLETE: 최종 보고.
- CWD_EXCEPTION: 모든 명령은 절대경로 인자(`git -C`, `--rootdir`, `--config-file`, 파일 절대경로)로 실행하며 호출 사이의 cwd 유지에 의존하지 않는다. 도구가 작업 디렉터리를 인자로 받을 수 없어 cd가 꼭 필요하면, 그 gate의 승인문에 `CWD_EXCEPTION: <명령 이름> <디렉터리>`가 있을 때만 한 호출 안에서 `cd <디렉터리> && <그 명령>` 형태로 실행한다. 승인문에 없으면 STOP한다.

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 승인된 gate 밖의 행위, ALLOWED_FILES 밖 tracked 변경, PROTECTED_FILES 변경(WORKSPACE_SETUP 예외만 허용)
- Claude의 계약 파일 작성·복사, 사용자 복사의 반복 요청, SETUP-A 재실행
- 기존 공용 모듈·고정 연구 코드·사전등록·configs·pyproject·requirements 변경. 필요해지면 STOP하고 PROPOSED_ERRATA로 보고한다.
- 시장 데이터·연구 산출물·세션 JSONL 열람, real·fixture 입력으로 신규 모듈 실행, 연구·수집 실행
- 계정 연동, API key, 인증 API 호출, 실제 주문, 주문 기능 구현, 네트워크 호출 코드
- 전체 pytest 로컬 실행(전체 회귀는 PR CI로 확인)
- PYTHON venv의 생성·설치·업데이트·삭제·설정 변경, pip 실행, 다른 Python·venv·도구로의 대체, 새 venv 생성. 필요한 도구가 없으면 STOP한다.
- `-B -P` 없는 Python 실행, PYTHONPATH 없는 LOCAL_CHECKS 실행, pytest 캐시·ruff 캐시 사용, 저장소 안 또는 기존 폴더에 basetemp·mypy 캐시·임시 출력 두기(모든 임시 출력은 그 승인의 새 `run-<회차>` 폴더 아래에만)
- 같은 승인 안에서 실패 뒤 수정·재실행
- `git add .`, `git add -A`, `--no-verify`, amend, force push, reset, restore, stash, clean, rebase, merge(로컬), cherry-pick, checkout, pull, fetch --all, fetch --prune
- main 변경에 대응한 재기준화: base 갱신, rebase, main을 task branch에 merge, 새 base로 worktree 재생성. main이 움직이면 STOP만 한다.
- hooks·settings·.claude 변경 또는 guard 우회, guard deny·hook 오류 뒤 변형 재시도나 다른 도구로의 대체
- 다른 branch·worktree·untracked·ignored·reference 산출물·.venv·data의 정리·수정·삭제
- PR_CI 밖이나 draft가 아닌 PR 생성, `gh pr ready`를 포함한 Claude의 draft 해제, `gh pr merge`의 `--admin`·`--auto`·`--squash`·`--rebase`·`--delete-branch`·`--force`, `gh pr edit`·`gh pr close`, CI 수동 실행·재실행, gh 명령 자동 재시도, GitHub 보호 규칙 변경
- 결과를 수익성·전략 채택·실거래 준비의 근거로 표현하는 것

## ALLOWED_FILES

ALLOWED_FILES:
- A src/moneylab/backtest/order_rules.py
- A src/moneylab/backtest/constrained_run.py
- A tests/test_order_rules.py
- A tests/test_constrained_run.py

## PROTECTED_FILES

PROTECTED_FILES:
- docs/tasks/ORDER-CONSTRAINT-01/** (WORKSPACE_SETUP 예외만 허용: SETUP-A의 빈 폴더 생성, 사용자의 WORK_ORDER.md 수동 복사 1회, SETUP-B의 그 파일 C1 커밋)
- ALLOWED_FILES 밖의 모든 tracked 경로. 명시적으로 다음을 포함한다:
- src/moneylab/backtest/의 기존 모든 파일(portfolio, ledger, costs, execution, strategy, data, round_trips, performance, metrics, econ_fwd, econ_screen, run 포함), src/moneylab/domain/**, src/moneylab/research/**, 기타 src/** 기존 파일
- tests/의 기존 모든 파일(conftest.py, fixtures/** 포함)
- configs/**, data/**, docs/research_*, docs/public/**, docs/tasks/**(위 예외 제외)
- CLAUDE.md, AGENTS.md, .claude/**, .github/**, docs/agent_workflow.md, README.md, .gitignore, .gitattributes, pyproject.toml, requirements*.txt

INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅ (교집합이 있으면 INVALID)

FILE_SCOPE_BY_GATE:
- WORKSPACE_SETUP: SETUP-A는 빈 폴더 하나(파일 0). 사용자 복사로 생기는 파일은 docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md 하나. C1 파일 집합 = {A docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md}
- IMPLEMENTATION: 작업 트리 변경 = ALLOWED_FILES 4개의 `??`뿐. 그 밖의 미추적·수정 0. 저장소 밖에는 TASK_TEMP_ROOT 아래 새 `run-<회차>` 폴더만 생긴다.
- COMMIT: 구현 커밋 파일 집합 = ALLOWED_FILES 4개(A)
- 그 밖의 gate: 저장소 파일 변경 0
- 감사 범위: 구현 커밋 = ALLOWED_FILES, PR 전체 = ALLOWED_FILES ∪ docs/tasks/ORDER-CONSTRAINT-01/**

## COMMITS

COMMITS:
- C1: parent = CANONICAL_BASE_SHA. 파일 = {A docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md}. 제목 `docs(task): add ORDER-CONSTRAINT-01 work order`
- Ci: parent = C1. 파일 = ALLOWED_FILES 4개. 제목 `feat(backtest): add offline KRW order-constraint model (ORDER-CONSTRAINT-01)`
- 두 커밋 모두 메시지 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- 다른 커밋은 만들지 않는다. 수정은 커밋 전 IMPLEMENTATION 승인의 작업 트리에서만 한다.

## DESIGN_CONTRACT

### D1 모듈 경계
- 신규 모듈은 `portfolio`(A 실행용 `simulate`, `RunConfig`, `evaluation_boundary`, `require_within_boundary`), `ledger`, `costs`, `execution.find_fill`, `execution.SCENARIOS`, `strategy.RULES`·`decide`, `data.AsOfView`·`BarSeries`, `metrics`, `domain.bars`만 import한다. provider·http·네트워크 모듈은 import하지 않는다.
- 기존 공용 파일은 바꾸지 않는다. 구현 중 공용 수정이 필요해지면 STOP하고 이유와 회귀 범위를 PROPOSED_ERRATA로 보고한다.

### D2 입력 계약
- 금액·가격·수량·단위·운영비는 `Decimal`만 받는다. `float`, `int`, `bool`, `None`(허용된 규칙 필드 제외), NaN, 무한대는 `InputError`.
- 현금 ≥ 0, 기준가 P > 0, 수량 ≥ 0, `qty_step` > 0, `min_order_krw` ≥ 0, 월 운영비 ≥ 0, `mdd_ref` ∈ (0, 1). 위반은 `InputError`.
- 요율은 `RunConfig.costs`(`CostModel` 인스턴스)에서만 가져온다. OrderRules에 요율 필드를 두지 않는다. `CostModel`이 아닌 객체는 `InputError`.
- 단위 변환: `CostModel` 필드는 bp이고 계산식은 비율을 쓴다. 변환은 `order_rules._ratios(costs)` 한 곳에서만 한다: f_b = buy_fee_bps/10000, f_s = sell_fee_bps/10000, κ = slippage_bps/10000, ι = impact_bps/10000. 다른 곳에서 bp 값을 직접 쓰지 않는다.
- 요율 범위는 `CostModel` 생성자가 보장한다: 각 bp ∈ [0, 10000)이므로 비율 f ∈ [0, 1), 그리고 `slippage_bps + impact_bps < 10000`은 변환된 비율 기준으로 κ + ι < 1과 같다. `_ratios`는 이 검사를 중복하지 않는다.
- 계산은 `localcontext(prec=50)`(`costs.PRECISION`)에서 한다. KRW 금액은 반올림하지 않는다(업비트 원 단위 처리 미확인).

### D3 규칙 출처
```
Status = "SYNTHETIC_TEST" | "DOC_PUBLIC" | "UNCONFIRMED" | "SYNTHETIC_UNCONSTRAINED"
RuleValue(value: Decimal | None, status: Status, source: str)
OrderRules(min_order_krw: RuleValue, qty_step: RuleValue, price_tick: RuleValue)
OrderRules.synthetic_unconstrained() -> OrderRules
readiness(rules: OrderRules) -> Readiness   # status 항상 "NOT_LIVE_READY", reasons: list[str]
```
- DOC_PUBLIC: value 필수, source에 https URL과 `updatedAt YYYY-MM-DD`가 모두 있어야 한다. 이번 구현의 DOC_PUBLIC 후보는 `min_order_krw` 5000(krw-market-info, 2026-05-04)과 `price_tick` 1000(같은 문서, 가격 2,000,000원 이상)뿐이다.
- `qty_step`: 이번 구현과 시험에는 공개 근거가 없으므로 SYNTHETIC_TEST나 UNCONFIRMED 값만 쓴다. 상태 자체를 영구 금지하지는 않는다(근거가 생기면 별도 task).
- SYNTHETIC_TEST: 합성 시험용 값. 결과 라벨 `RULES_SYNTHETIC`.
- UNCONFIRMED + 값 있음: 그 값으로 계산하고 결과 라벨 `RULES_UNCONFIRMED`. UNCONFIRMED + 값 없음, 또는 필드 누락: `RuleMissing`으로 계산 거부. 제약 해제로 대체하지 않는다.
- SYNTHETIC_UNCONSTRAINED(무제약 합성 모드): `synthetic_unconstrained()`가 만드는 값만 허용한다. 표현은 `min_order_krw = RuleValue(Decimal(0), SYNTHETIC_UNCONSTRAINED, "synthetic")`, `qty_step = RuleValue(None, SYNTHETIC_UNCONSTRAINED, "synthetic")`(내림 없음), `price_tick = RuleValue(None, SYNTHETIC_UNCONSTRAINED, "synthetic")`. 검증 예외: 세 필드가 모두 이 상태가 아니면(일부만 이 상태) `InputError`, 이 상태인데 `qty_step`·`price_tick` 값이 None이 아니거나 `min_order_krw`가 0이 아니면 `InputError`. 값 None은 이 상태에서만 "내림 없음"을 뜻하고, UNCONFIRMED의 None은 `RuleMissing`이다. 이 모드에서 매수·매도는 `CostModel.buy(현금 전부, P)`·`CostModel.sell(수량 전부, P)`를 그대로 쓴다. 결과 라벨 `SYNTHETIC_UNCONSTRAINED`.
- `price_tick`은 기록만 하고 시장가 근사 체결에는 적용하지 않는다(지정가는 범위 밖).
- `readiness`는 어떤 입력에도 NOT_LIVE_READY다. reasons에는 해당하는 미확인 규칙과 항상 다음이 들어간다: 계정 수수료 미확인, 부분 체결 미구현, 주문 상태 대조 미구현, 중복 주문 방지 미구현, 장애 복구 미구현.

### D4 계산 규칙(제약 모드)
기호: P 기준가(체결 bar 종가, 계산용 가격), 매수 체결가 E_b = P/(1−κ−ι), 매도 체결가 E_s = P(1−κ−ι)(비용 적용 후 체결가), s = qty_step. 비용 식은 `costs.py`와 같다: 수수료는 교환 금액에 1회, κ·ι는 체결가로만 반영하며 같은 비용을 두 번 빼지 않는다.
- 매수(현금 K), fee_basis는 `CostModel.fee_basis`를 따른다. inclusive·on_top은 모형 선택이며 업비트 실제 방식으로 확정하지 않는다.
  - inclusive: raw = K(1−f_b)/E_b, Q = floor(raw/s)·s, S = Q·E_b/(1−f_b), fee = S·f_b
  - on_top: raw = K/((1+f_b)E_b), Q = floor(raw/s)·s, S = Q·E_b·(1+f_b), fee = Q·E_b·f_b
  - 교환 금액 N = Q·E_b, slippage_cost = N·κ, impact_cost = N·ι, 잔여 현금 = K − S
- 매도(계좌 수량 q): Q_s = floor(q/s)·s, 남는 수량 = q − Q_s, 원장 기록은 `CostModel.sell(Q_s, P)`.
- floor는 `(x / s).to_integral_value(rounding=ROUND_FLOOR) * s`로 정의한다.
- 최소 주문 판단 금액은 수수료 제외 교환 금액 N이다(매수 N = Q·E_b, 매도 N = Q_s·E_s). 모형 선택이며 미확인이다. N < min_order_krw 또는 Q = 0이면 거부. 내림 뒤의 Q로 판단한다.
- 사후 재검증(prec 50의 Decimal로 계산한 값에 대해, 허용 오차 없이 정확 비교): Q ≥ 0, Q % s == 0, S ≤ K, K − S ≥ 0, Q_s ≤ q, Q_s % s == 0, q − Q_s ≥ 0.
- 자금 초과 처리: 50자리 반올림으로 S > K가 되면 Q를 s 하나만큼 줄이고 S를 다시 계산한다(최대 1회, 결과에 `step_backoff = 1` 기록). 그래도 S > K이거나 Q가 0 이하이거나 최소 주문 미달이면 `refused(buy, insufficient_cash_after_rounding 또는 below_min_order)`. 오차 허용, 음수 잔액 절삭, 0으로 맞추기는 하지 않는다.
- 원장 행은 정확한 Q로 `LegCost`를 직접 만들어 `Ledger.add_trade`에 넘긴다. 같은 S로 `CostModel.buy(S, P)`를 계산한 값과 수량·수수료·비용이 상대 1e-30 이내여야 한다(시험 U2).

### D5 상태 전이(B 루프)
- 신호, 결정 시각, 주문·체결 시각, pending·unfilled·cancel, 대체 체결, 평가 가격, 평가 경계, 가상 청산은 `portfolio._simulate`와 같은 규칙이다.
- 전략 상태 ∈ {FLAT, LONG, FLAT_WITH_DUST}. 신호 비교값은 LONG = 1, 나머지 = 0. 계좌 수량 q는 따로 기록하고, 원장 `DailyRow.position`은 원장 규칙대로 `1 if q > 0`.
- FLAT 또는 FLAT_WITH_DUST에서 매수 신호(체결 bar 있음): D4로 매수 계획. 성공하면 LONG, q = 기존 dust + Q, 기존 dust를 `dust_carried_into_position`으로 기록. 거부되면 `refused` 기록 후 상태 유지. 다음 결정일에 신호가 여전히 1이면 그날 한 번 다시 계획한다(같은 날 재시도 없음).
- LONG에서 매도 신호(체결 bar 있음): Q_s ≥ s이고 N ≥ min이면 매도. 남는 수량 > 0이면 FLAT_WITH_DUST(`dust_from_rounding`), 0이면 FLAT. Q_s = 0이거나 N < min이면 `refused(sell, below_min_order)`를 기록하고 q 전체를 dust(`dust_from_min_order_refusal`)로 표시, 상태는 FLAT_WITH_DUST.
- FLAT_WITH_DUST에서 신호 0: 주문하지 않는다. dust만을 위한 매도·반복 매도·신규 매수로 dust를 없애지 않는다.
- 체결 bar 없음: 기존과 같이 pending. 계획은 실제 체결 시점의 가격·현금으로 세운다.
- 마지막 단계 가상 청산: LONG이면 매도 규칙 적용. 남는 수량은 `dust_at_end`로 기록하고 평가 가격으로 평가하되 `MODEL_VALUE_NOT_REALIZABLE` 표시.
- 기록은 분리한다: `signal_states`(결정일별 신호·전략 상태), `refused`(거부 주문과 사유), `ledger.trades`(체결만), `account`(결정일별 현금·q·dust 수량·dust 평가액).
- dust가 한 번이라도 생기면 왕복 짝은 만들지 않고 `ROUND_TRIPS_NOT_PAIRED_DUST`로 표시한다.

### D6 비교 구조와 입력 차단
```
simulate_constrained(daily: BarSeries, hourly: BarSeries, config: RunConfig, rules: OrderRules) -> ConstrainedResult
compare(daily: BarSeries, hourly: BarSeries, config: RunConfig, rules: OrderRules,
        opex_krw_per_month: Decimal, mdd_ref: Decimal = Decimal("0.20")) -> Comparison
```
- 두 공개 진입점은 각자 맨 처음에 `require_synthetic(daily, hourly)`를 호출한다. `provenance` 속성 없음·None, kind가 "synthetic"이 아님(real, fixture 포함), daily와 hourly의 kind가 다름은 `InputError`. 이 검사는 A 실행(`portfolio.simulate`)과 모든 거래 계산보다 먼저 한다. `real_permit` 인자는 없다.
- 한계: 이 검사는 출처 표기를 검사할 뿐 데이터가 실제로 합성인지 입증하지 않는다.
- A = `portfolio.simulate(daily, hourly, config)`, B = `simulate_constrained(...)`, C = B + 운영비 overlay. A·B·C는 같은 `RunConfig`(초기 자금, CostModel, 시나리오, 대체 체결, confirm_delay)를 쓴다. `config.rule`은 "M20"을 기본 대상으로 하되 `RULES`의 다른 키도 시험에서 거부하지 않는다.
- 차이 출처: A→B는 결정일별 수량 차, 잔여 현금, dust, refused 목록. B→C는 누적 운영비뿐.
- 라벨: SYNTHETIC, NOT_EVIDENCE, NOT_LIVE_READY, FEE_UNCONFIRMED, COSTS_ASSUMED, 그리고 해당하는 RULES_SYNTHETIC·RULES_UNCONFIRMED·SYNTHETIC_UNCONSTRAINED.

### D7 운영비 overlay
- 운영비는 계좌 밖에서 따로 부담한 것으로 보는 보고용 overlay다. B의 현금·수량·신호를 바꾸지 않는다.
- t0 = B의 첫 평가 시각 R(F). 평가 시각 t에서 D(t) = (t의 UTC 날짜 − t0의 UTC 날짜)의 일수(정수, 실제 경과 UTC 날짜 수). 누적 운영비 K(t) = M × 12 × D(t) / 365, K(t0) = 0. 평가 행이 빠진 날이 있어도 D는 날짜로 센다. 윤년·윤일도 분모 365를 유지한다.
- 계산은 prec 50, 반올림 없음. 표시용 값만 1원 단위 ROUND_HALF_EVEN이며, 표시값을 다시 계산에 쓰지 않는다.
- C(t) = B(t) − K(t). 처음으로 C(t) ≤ 0인 시각을 기록하고 상태 `C_NONPOSITIVE`. 그 시각 이후 C의 단순·로그 수익률은 None(사유 `nonpositive_equity_after_opex`), C의 MDD·평균·연환산 등 요약 지표는 수치 없이 `INVALID`. 평가액 계열 자체는 그대로 기록한다.

### D8 MDD 기록
- 계열: 초기 자금, 이어서 일별 거래 후 평가액(`DailyRow.equity`). `backtest.metrics.max_drawdown`과 같은 기준이다.
- 시점별: peak_t, 현재 낙폭 dd_t = 1 − E_t/peak_t, 누적 최대낙폭 mdd_t = max_{u≤t} dd_u. 둘을 따로 기록한다.
- `mdd_ref`(기본 0.20) 이상이 된 첫 시각만 기록하고 라벨 NOT_A_LOSS_LIMIT, DAILY_OBSERVATION_ONLY. 매매에는 영향이 없다. 20% 도달 시 보유분 처리·재진입·장애 대응은 구현하지 않는다(OPEN_ISSUES).

## TEST_GATES

합성 시험(신규 시험 파일 두 개에 둔다. 합성 bar는 `data.provenance_for(..., "synthetic", ...)`로 시험 안에서 만든다. 기대값은 시험 코드에 손계산 Decimal 리터럴로 적는다. 원본 엔진이나 신규 모듈의 실행 결과를 복사해 기대값으로 쓰지 않는다.)

계산 단위(tests/test_order_rules.py):
- U1 입력 계약: (a) 공개 함수에 float·int·bool·NaN·무한대·음수 현금·P ≤ 0·s ≤ 0·mdd_ref 범위 밖을 넘기면 각각 InputError. (b) 잘못된 요율은 실제 `CostModel` 생성자로 시험한다: fee_bps 10000, 음수 bp, `slippage_bps + impact_bps = 10000`이 각각 ValueError이고 그런 CostModel은 만들어지지 않는다. `CostModel`이 아닌 costs는 InputError. (c) UNCONFIRMED 값 없음·필드 누락은 RuleMissing이고 계획 함수가 호출되지 않는다. 타입 계약 밖 가짜 객체로 중복 방어 코드를 통과시키는 시험은 두지 않는다.
- U2 매수 inclusive·on_top(비용 있음, 예: 수수료 5 bp, κ 5 bp, ι 1 bp): 손계산 Q·S·fee·slippage_cost·impact_cost·잔여 현금과 정확히 일치. 같은 S의 `CostModel.buy`와 상대 1e-30 이내.
- U3 최소 주문 경계: N = min은 허용, N이 min보다 s·E_b만큼 작으면 거부. 내림 때문에 미달이 되는 사례 거부.
- U4 매도 내림·남는 수량·N 기준(수수료 제외) 판단, 비용 있음 손계산.
- U5 사후 재검증: Q % s == 0, S ≤ K, 잔량 ≥ 0. S > K가 되도록 만든 경계 사례에서 step_backoff = 1로 해결, 해결 불가 사례는 refused. 음수 잔액이 어디에도 생기지 않는다.
- U6 규칙 출처: URL이나 updatedAt 없는 DOC_PUBLIC 거부. SYNTHETIC_TEST·UNCONFIRMED 값의 결과 라벨이 각각 RULES_SYNTHETIC·RULES_UNCONFIRMED이고 출처 상태가 출력에 그대로 남는다(실제 거래 규칙으로 표시되지 않음).
- U7 무제약 모드: D3의 검증 예외(일부 필드만 이 상태, None이 아닌 qty_step·price_tick, 0이 아닌 min_order)가 각각 InputError. UNCONFIRMED·누락이 무제약으로 바뀌지 않는다.
- U8 readiness: SYNTHETIC_UNCONSTRAINED·SYNTHETIC_TEST·DOC_PUBLIC·UNCONFIRMED 조합 모두 NOT_LIVE_READY와 고정 사유 포함.

루프(tests/test_constrained_run.py):
- L1 정확 일치 고정 사례(비용 0): `CostModel.scenario(0, 0, 0)`(수수료·κ·ι 모두 0), 초기 현금 1,000,000, 규칙 `min_order_krw` 5000(DOC_PUBLIC), `qty_step` 0.00000001(SYNTHETIC_TEST). 일봉 종가 경로를 손으로 정해 M20 신호가 매수 → 매도 → 매수 → 매도로 바뀌는 날을 `strategy.py`의 M20 정의로 손계산해 시험에 적는다. 체결 bar(시간봉) 종가는 차례로 50,000,000(매수, Q = 0.02), 55,000,000(매도, 현금 1,100,000), 44,000,000(매수, Q = 0.025), 40,000,000(매도, 현금 1,000,000)이다. 모든 수량·잔액·평가액(정수 가격 × 위 수량)이 정확히 표현되고 내림이 일어나지 않는다. A와 B 각각의 신호일, 결정·주문·체결 시각, 평가 경계, 매수·매도 분기, 거래 행(수량·현금 전후), 일별 현금·수량·평가액이 손계산 리터럴과 정확히 같다.
- L2 무제약 모드 동치: 여러 왕복과 pending·unfilled·cancel·대체 체결(prereg_6_3)·가상 청산이 있는 비용 있는 합성 경로에서 A와 B의 거래 행·일별 계열이 같다. 서로 다른 두 루프의 분기 동치 확인이며, 핵심 분기마다 손계산 리터럴(체결 종류, 체결 시각, unfilled·cancel 사유)도 함께 단언한다.
- L3 내림 발생 사례: A 대비 B의 Q·잔여 현금·평가액 차이가 손계산 값과 같다.
- L4 연속 전이: LONG → 내림 매도 → FLAT_WITH_DUST → 신호 0(주문 없음) → 매수 신호(dust 합산, dust_carried_into_position 기록) → 매도. 단계마다 `Ledger.verify`가 통과하고 signal_states·refused·trades·account가 분리돼 손계산 기대값과 같다.
- L5 최소 주문 미달 매도: refused 기록, q 전체가 dust, 이후 dust 매도 시도 없음.
- L6 매수 거부: refused 기록, 다음 결정일에만 한 번 재계획, 같은 날 재시도 없음.
- L7 가상 청산 뒤 dust_at_end와 MODEL_VALUE_NOT_REALIZABLE 표시.

보고와 차단(tests/test_constrained_run.py):
- R1 운영비 손계산(M = 5000, 하루 60000/365): 부분 기간 D = 10, 평가 행 누락(날짜 D가 2 증가), 연도 경계(12-31 → 01-01), 윤일 포함 구간(02-28 → 03-01이 D 2)에서 K(t)가 Decimal 기대값과 같고 표시값은 ROUND_HALF_EVEN. A·B 거래는 바뀌지 않는다.
- R2 C ≤ 0 사례: 이후 수익률 None, 요약 지표 INVALID, 수치 출력 없음.
- R3 MDD: dd_t와 mdd_t 계열이 손계산과 같고 mdd_ref 첫 도달 시각 기록, 거래는 바뀌지 않음, NOT_A_LOSS_LIMIT 라벨.
- R4 입력 차단: `compare`와 `simulate_constrained` 각각에 대해 real, fixture, provenance None, provenance 속성 없음, daily·hourly kind 혼합이 InputError이고, `portfolio.simulate`와 매수·매도 계획 함수가 한 번도 호출되지 않는다(호출 감시로 확인).
- R5 import 경계: 두 신규 모듈의 import에 provider·http·requests·urllib·socket이 없다(소스 검사).

LOCAL_CHECKS(IMPLEMENTATION·PRECOMMIT_AUDIT·CLEAN_COMMIT_E2E. T = C:/MoneyLab-order-constraint-01, PY = Metadata의 PYTHON, R = 그 승인의 `<TASK_TEMP_ROOT>/run-<회차>`(새로 만든 빈 폴더). 모든 Python 실행은 `PYTHONPATH=T/src PY -B -P ...` 형태다):
- LC0 환경·import 출처: (a) `PY -B -P -m pytest --version`, `PY -B -P -m ruff --version`, `PY -B -P -m mypy --version`이 모두 성공(하나라도 없으면 설치·대체 없이 STOP). (b) `PYTHONPATH=T/src PY -B -P -c "import moneylab, moneylab.backtest.order_rules as a, moneylab.backtest.constrained_run as b; print(moneylab.__file__); print(a.__file__); print(b.__file__)"`의 세 경로가 모두 T/src 아래다. 다른 worktree의 src가 하나라도 나오거나 import가 실패하면 설치·대체 없이 STOP.
- LC1 신규 시험: `PYTHONPATH=T/src PY -B -P -m pytest -p no:cacheprovider --basetemp R/pytest-basetemp --rootdir T T/tests/test_order_rules.py T/tests/test_constrained_run.py` 전부 통과, 건너뜀·xfail 0.
- LC2 ruff: `PY -B -P -m ruff check --no-cache --select E4,E7,E9,F <ALLOWED_FILES 4개의 T 기준 절대 경로>` 출력 없음.
- LC3 mypy(신규 모듈 명시): `PYTHONPATH=T/src PY -B -P -m mypy --config-file T/pyproject.toml --cache-dir R/mypy-cache --follow-imports silent T/src/moneylab/backtest/order_rules.py T/src/moneylab/backtest/constrained_run.py` 오류 0.
- LC4 범위: HEAD = C1, `git -C T status --porcelain=v1 --untracked-files=all`이 ALLOWED_FILES 4개의 `??` 줄뿐, `git -C T diff --stat HEAD` 출력 없음(tracked 변경 0, 따라서 보호 파일 diff 0), 신규 파일마다 GREP_COMMANDS의 G-CR 결과 `0`과 G-TRAIL 출력 없음.
- LC-X 다른 worktree 상태: LC0 직전과 그 gate의 마지막 LC 단계 직후(IMPLEMENTATION·PRECOMMIT_AUDIT는 LC4, CLEAN_COMMIT_E2E는 LC3)에 `git -C C:/MoneyLab-futval-v8-01-precheck status --porcelain=v1 --untracked-files=all` 출력이 같아야 한다. 한계: 이 비교는 그 worktree의 tracked·untracked 상태만 확인한다. `.venv`는 ignored이므로 venv 내부 파일이 바뀌지 않았음을 증명하지 않는다. venv 불변은 `-B`, 설치·pip 금지, 모든 캐시·임시 출력을 R 아래로 보내는 실행 규칙으로만 유지한다.
- 전체 회귀는 로컬에서 실행하지 않고 PR의 Windows CI로 확인한다. CI mypy는 신규 모듈을 검사하지 않으므로 LC3이 유일한 신규 모듈 타입 검사다.

## GREP_COMMANDS

GREP_COMMANDS(모든 grep은 Git Bash에서 아래 문자열을 그대로 실행한다. 패턴은 작은따옴표로 감싸므로 셸이 바꾸지 않고, `-P`(PCRE)로 해석된다. `<파일>`은 검사 대상 절대경로다. 한 명령에 패턴 하나만 쓴다):
- G-HOMEWIN: `grep -n -i -P '[a-z]:[\\/]+users[\\/]+' <파일>` — 드라이브 문자, 슬래시나 역슬래시 하나 이상, `users`, 다시 슬래시나 역슬래시. 기대: 출력 없음(종료 코드 1).
- G-EMAIL: `grep -n -i -P '@(gmail|naver|daum|hanmail|kakao|outlook|hotmail|yahoo)\.' <파일>` — 개인 메일 도메인 뒤의 점. 기대: 출력 없음(종료 코드 1).
- G-HOMEUNIX: `grep -n -i -P '[\\/]home[\\/][a-z0-9._-]+' <파일>` — `/home/<이름>` 또는 역슬래시 형태. 기대: 출력 없음(종료 코드 1).
- G-CR: `grep -U -a -c -P '\r' <파일>` — CR 바이트가 있는 줄 수(`-U`로 CR을 지우지 않고 `-a`로 바이너리도 텍스트로 읽음). 기대: 출력 `0`(종료 코드 1).
- G-TRAIL: `grep -U -a -n -P '[ \t]+\r?$' <파일>` — 줄 끝(CR 앞 포함)의 공백이나 탭. PCRE에서 `\t`는 탭이다. 기대: 출력 없음(종료 코드 1).
- G-CACHED-CR: `git -C <worktree> grep --cached -c -P '\r' -- <경로들>` — stage된 내용에서 CR이 있는 줄 수. 기대: 출력 없음(종료 코드 1).
- 끝 개행: `wc -c <파일>`로 크기 N을 구한 뒤 `od -A d -c -j <N-1> <파일>` 출력이 `\n` 한 바이트이고, `od -A d -c -j <N-2> <파일>`의 첫 바이트가 `\n`이 아니다.
- 종료 코드 1(일치 없음)은 정상 결과다. 종료 코드 2 이상이나 표준 오류 출력은 명령 오류로 결과로 쓰지 않고 STOP한다.

## E2E_GATES

CLEAN_COMMIT_E2E: HEAD = Ci, Ci의 parent = C1, C1의 parent = CANONICAL_BASE_SHA, status 출력 없음, `git show --name-status --format= HEAD`가 ALLOWED_FILES 4개의 A 줄뿐, `git diff --name-status CANONICAL_BASE_SHA HEAD` 출력이 ALLOWED_FILES 4개와 `A docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md` 다섯 줄뿐(보호 파일 diff 0), `git diff --check CANONICAL_BASE_SHA HEAD` 출력 없음, 계약 blob이 C1과 같음. 그 뒤 새 `run-<회차>` 폴더로 LC-X, LC0·LC1·LC2·LC3 각 1회.

## WORKSPACE_CHECKS

- HANDOFF(SETUP-A 끝): worktree·branch가 TARGET 값, HEAD = CANONICAL_BASE_SHA, `git status --porcelain=v1 --untracked-files=all` 출력 없음, 계약 폴더가 비어 있고 대상 파일 없음.
- RESUME_ENTRY(SETUP-B 시작): HEAD = CANONICAL_BASE_SHA, staged 0, status가 정확히 `?? docs/tasks/ORDER-CONSTRAINT-01/WORK_ORDER.md` 한 줄, 계약 폴더에 다른 파일 없음.
- C1_CHECKS(stage 전): WO_SOURCE와 대상의 `sha256sum`·`wc -c`가 서로 같고 승인문 값과 같으며 `cmp` 출력 없음. 대상 파일에 GREP_COMMANDS의 G-HOMEWIN, G-EMAIL, G-HOMEUNIX를 각각 따로 실행해 모두 출력 없음, G-CR 결과 `0`, G-TRAIL 출력 없음, 끝 개행 확인 통과.
- STAGED_CHECKS(stage 직후, 커밋 전): `git diff --cached --name-status`가 그 커밋의 파일 집합과 정확히 같음(SETUP-B: 계약 파일 A 1줄, COMMIT: ALLOWED_FILES 4개 A), `git diff --cached --check` 출력 없음, 경로마다 `git rev-parse :<경로>` = `git hash-object --path=<경로> <경로>`, G-CACHED-CR 출력 없음.

## CI_CHECKS

CI_CHECKS(PR_CI, 읽기 전용, 새 PR이 자동 시작한 실행만):
- 관측 한도: 첫 조회부터 최대 5400초, 총 조회 60회, 반복 간격 최소 90초. 수동 실행·재실행 없음.
- 필수: PR head SHA(= Ci)의 check-run `pytest`(windows-latest)가 success. 실패·취소·timed out·한도 초과·없음·조회 불가는 STOP.
- Linux job `pytest-linux-experimental`(필수 아님): 실패 목록을 로그로 확인해 기존 기록 세 건(tests/test_agent_guard.py::test_wrapper_passes_real_decisions_through, tests/test_agent_guard.py::test_wrapper_cannot_fix_invalid_json_with_exit_0, tests/test_econ_screen.py::test_v03_t7_economic_results_equal_the_pre_change_golden)과 시험 ID·위치·내용이 같은지 대조한다. 다른 실패, 값이 다른 실패, 확인 불가는 STOP. GOLDEN 기대값은 바꾸지 않는다.
- GitHub 보호 규칙·필수 검사 설정은 읽기 전용으로 조회해 따로 보고하고, 조회 불가는 "미확인"으로 보고한다.
- PR_CI 보고 끝에 PR이 draft 상태임과, 사용자가 GitHub에서 draft를 해제한 뒤 MERGE 승인을 줄 수 있음을 적는다.
- MERGE 사전 검증 7(원격 main = CANONICAL_BASE_SHA): 그 사이 main이 움직였으면 merge하지 않고 STOP·보고한다. 재기준화·rebase·main merge 경로는 이 계약에 없다.

## CHECK_BUDGET

CHECK_BUDGET(모든 상한은 task 전체 누적이다. 새 Gate Authorization은 어떤 상한도 초기화하지 않는다. 상한에 닿으면 STOP하고, 상한을 늘리려면 ACCEPTED ERRATA가 필요하다):
- 항목 IA(IMPLEMENTATION 승인): task 전체 최대 3건. IMPLEMENTATION gate를 시작하면 결과와 무관하게 1건을 소비한다(LC 실행 전에 STOP해도 소비). 승인 1건 안에서는 파일 쓰기 1차례(1회차는 4개 생성, 2·3회차는 FIX_TARGETS 수정)와 LC 실행 1회만 한다.
- 항목 LC(LOCAL_CHECKS 실행): task 전체 최대 5회. LC-X 또는 LC0을 시작하면 그 gate의 LC 실행 1회를 소비한다. LC0에서 STOP해도, LC4까지 통과해도 1회다. LC를 시작하기 전에 STOP한 gate는 LC를 소비하지 않는다.
- 소비 예: IMPLEMENTATION 1회차가 LC1에서 실패하면 IA 1·LC 1 소비. 2회차 통과로 IA 2·LC 2. PRECOMMIT_AUDIT 통과로 LC 3. CLEAN_COMMIT_E2E 통과로 LC 4. 이 경로에서 남는 것은 IA 1·LC 1이다.
- PRECOMMIT_AUDIT나 CLEAN_COMMIT_E2E의 LC가 실패하면 그 gate를 다시 돌리지 않고 STOP한다. 이어서 고치려면 남은 IA와 LC가 있어야 하고, 고친 뒤 PRECOMMIT_AUDIT·CLEAN_COMMIT_E2E를 다시 하려면 그 LC도 남아 있어야 한다. 부족하면 ERRATA 없이는 진행하지 않는다.
- 실행 시간: 명령 하나 900초, IMPLEMENTATION 승인 1건의 경과 3600초. 초과는 그 gate의 STOP이며 이미 소비한 IA·LC는 돌아오지 않는다.
- 커밋: C1 1회, Ci 1회. push 1회, draft PR 생성 1회, merge 1회, main fetch 1회(모두 task 전체). Claude의 draft 해제 명령은 0회다.
- CI 관측: task 전체 5400초, 60회, 90초 간격.
- 네트워크: SETUP-A ls-remote 1회, PUSH, PR_CI·MERGE의 gh 명령과 읽기 조회, POST_MERGE_AUDIT fetch 1회 밖에서는 쓰지 않는다. 시험과 신규 코드는 네트워크를 쓰지 않는다.

## APPROVAL_FORMATS

APPROVAL_FORMATS:
- SETUP-A: `GATE_AUTHORIZATION: ORDER-CONSTRAINT-01 WORKSPACE_SETUP`, `WO_SOURCE: <저장소 밖 정본 위치, 승인문에서만 전달>`, `WO_SHA256: <64hex>`, `WO_BYTES: <정수>`, `BASE: <CANONICAL_BASE_SHA>`
- SETUP-B: 위 값에 더해 `SETUP_PHASE: SETUP-B`, `USER_COPY_DONE: YES`와 사용자 진술(복사 사실, 사용자가 측정한 바이트 수·SHA-256)
- IMPLEMENTATION: `GATE_AUTHORIZATION: ORDER-CONSTRAINT-01 IMPLEMENTATION WO@<C1 SHA>`에 더해 `IMPLEMENTATION_ROUND: <1|2|3>`, `TASK_TEMP_ROOT: <저장소 밖 경로>`, 2회차 이상은 `FIX_TARGETS: <수정할 ALLOWED_FILES 경로>`. 필요하면 `CWD_EXCEPTION: <명령 이름> <디렉터리>`. 회차는 이미 소비한 IA 수 + 1과 같아야 한다.
- PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E: `GATE_AUTHORIZATION: ORDER-CONSTRAINT-01 <GATE> WO@<C1 SHA>`와 `TASK_TEMP_ROOT: <저장소 밖 경로>`. 필요하면 `CWD_EXCEPTION`
- COMMIT, PUSH, POST_MERGE_AUDIT, COMPLETE: `GATE_AUTHORIZATION: ORDER-CONSTRAINT-01 <GATE> WO@<C1 SHA>`
- PR_CI: 위 형식에 더해 `PR_CREATE: YES`, `REPO: swk3169/MoneyLab`, `BASE_BRANCH: main`, `HEAD_BRANCH: codex/order-constraint-01`, `HEAD_SHA: <Ci SHA>`, `PR_TITLE: feat(backtest): add offline KRW order-constraint model (ORDER-CONSTRAINT-01)`, PR 본문 전문(끝 줄 `🤖 Generated with [Claude Code](https://claude.com/claude-code)`)
- MERGE: 위 형식에 더해 `MERGE_EXECUTE: YES`, `REPO: swk3169/MoneyLab`, `PR: <번호>`, `HEAD_SHA: <Ci SHA>`, `DRAFT_RELEASED_BY_USER: YES`(사용자 진술. Claude는 PR 상태를 읽어 다시 확인한다)
- REPO가 swk3169/MoneyLab가 아니면 INVALID. 필수 값이 빠진 승인은 INVALID이며 gate를 시작하지 않는다. 승인은 현재 세션의 사용자 메시지여야 한다. Gate Authorization은 settings·guard 승인 창을 대신하지 않는다.

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- GIT_VERIFIABLE: base·C1·Ci SHA·parent·tree, 커밋 파일 집합, blob ID·크기, Work Order sha256, merge commit parent·tree
- CLAUDE_REPORTED: HANDOFF 확인, RESUME_ENTRY, 원본·대상 동일성, C1_CHECKS, LC0 import 경로와 도구 버전, LC1–LC4·LC-X 결과, 누적 소비량(IA·LC), Linux 실패 대조, MERGE 전 PR의 draft 여부 조회 결과
- INDEPENDENT: PR CI 결과, GitHub 화면(사용자 확인)
- 사용자 진술(증거 등급 아님): 수동 복사 사실과 사용자가 보고한 측정값, GitHub에서 draft를 해제했다는 사실
- 보고 값마다 실행 주체와 방법을 적는다. 시험 결과는 SYNTHETIC / NOT_EVIDENCE다.

## REQUIRED_REPORT

REQUIRED_REPORT:
- TASK_ID, GATE, WORK_ORDER_COMMIT, WORK_ORDER_SHA256, HEAD·parent·tree, 변경 파일 집합(미추적 포함), PROTECTED diff, 검사 이름·횟수, IA·LC의 이번 소비량과 task 전체 누적·잔여(CHECK_BUDGET 대비)
- SETUP-A 끝: `WORKSPACE_SETUP: HANDOFF_PENDING`(실패 아님), 대상 경로와 복사 조건(덮어쓰기 없음, 원바이트), SETUP-B 승인 형식
- IMPLEMENTATION 이후: 회차, LC0 import 경로, 시험 수·통과 수, 실패 내용과 다음 회차에 고칠 파일(실패 시), 공용 수정 필요 여부(필요하면 STOP 사유)
- PR_CI: 조회 횟수·경과 시간, Windows job 결과, Linux 대조, PR이 draft로 남아 있음
- MERGE: draft 해제 확인 결과, §13 사전 검증 1–7 각 결과, merge commit SHA
- 도구 권한 창 관측 여부, 증거 등급, PROPOSED_ERRATA, DEVIATIONS, ISSUES
- <GATE>_PASS = YES / NO, READY_FOR_<NEXT_GATE> = YES / NO

## STOP_CONDITIONS

STOP_CONDITIONS:
- docs/tasks/README.md §9 전부: base·HEAD·tree가 기대와 다름, Work Order sha256이 C1과 다름, ALLOWED_FILES 밖 tracked 변경, PROTECTED_FILES 변경, guard deny·권한 창 거절, 시험 실패·에러·hard gate 불일치, 계약 모순·상위 규칙 충돌, 예상하지 못한 untracked 파일
- docs/tasks/README.md §13의 멈춤: 사전 검증 실패나 확인 불가, head SHA 변경, 필수 CI 미성공·진행 중, 중복 PR, 승인문 필수 값 누락, guard deny·ASK 거절, gh 명령 실패(재시도 없음)
- MERGE 시점에 PR이 아직 draft임(Claude가 해제하지 않는다)
- 원격 main ≠ CANONICAL_BASE_SHA(SETUP-A와 MERGE 사전 검증), 로컬 CANONICAL_BASE 객체 없음(fetch하지 않음), SETUP-A 시작 때 TARGET_BRANCH·TARGET_WORKTREE·계약 폴더가 이미 있음
- WO_SHA256·WO_BYTES 불일치, 원본·대상 불일치, HANDOFF·RESUME_ENTRY·C1_CHECKS·STAGED_CHECKS·E2E 실패
- 공용 모듈·고정 연구·pyproject 변경이 필요해짐
- LC0 실패(도구 없음, import 실패, import 경로가 T/src 밖), LOCAL_CHECKS 실패, 실행 시간 초과, IA·LC 누적 상한 도달, 승인문 IMPLEMENTATION_ROUND가 소비한 IA 수 + 1과 다름
- TASK_TEMP_ROOT의 `run-<회차>`가 이미 있음, 승인문에 없는 cd 필요, LC-X의 다른 worktree 상태 변화
- 필수 CI 미성공·한도 초과·조회 불가, Linux job에 기존 기록과 다른 실패
- hook 오류(guard deny·권한 창 거절과 같게 처리, 변형 재시도 없음)

## OPEN_ISSUES

OPEN_ISSUES(실제 차단과 관측 한계를 구분한다):
- O1 [IMPLEMENTATION 전 확인, 차단 가능] PYTHON venv에 pytest·ruff·mypy가 있는지, PYTHONPATH가 그 venv의 editable 경로(다른 worktree의 src)보다 먼저 import되는지는 아직 확인하지 않았다. LC0에서 처음 확인하며, 실패하면 설치나 대체 없이 STOP하고 사용자 결정을 기다린다(이때도 IA·LC는 소비된다).
- O2 [실거래만 차단, 이번 구현 비차단] BTC 수량 단위, 계정 수수료율과 부과 방식(inclusive·on_top), KRW 원 단위 처리, 최소 주문 판단 금액 기준(수수료 포함 여부). 실거래 전 필수 후속: 부분 체결, 주문 상태 대조, 중복 주문 방지, 장애·재시작 복구.
- O3 [별도 결정, 구현하지 않음] 20% 도달 시 보유분 처리(신규 진입 차단만인지 청산인지), 재진입 조건과 해제 주체, 장애 대응, 운영비를 실제로 계좌 현금에서 낼지. 신규 진입 차단은 손실 제한이 아니다.
- O4 [관측 한계] OHLCV 근사 체결과 κ·ι는 미검증 가정이다. MDD는 일별 평가 시점만 관측한다. 입력 차단은 출처 표기 검사다. CI mypy는 신규 모듈을 검사하지 않는다. LC-X는 ignored venv 내부의 불변을 증명하지 않는다.
- O5 [진행 위험] main이 MERGE 전에 움직이면 사전 검증 7에서 STOP하고, 이 계약 안에는 이어 갈 경로가 없다(새 Work Order나 ERRATA 필요).
