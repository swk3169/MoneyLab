# Work Order: DIAG-M20-DD-01 — M20 선택 표본의 낙폭 시점·지속·회복과 노출·비용 개발 진단

## 0. Metadata

```text
WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2 (편차는 §3)
WORK_ORDER_ID: DIAG-M20-DD-01
TASK_ID: DIAG-M20-DD-01
TITLE: M20 선택 표본의 낙폭 시점·지속·회복과 노출·비용 개발 진단
VERSION: 1.0
STATUS: ISSUED
SUPERSEDES_REVIEW: WORK_ORDER.PROPOSED-v4.md (SHA-256 8ad667dec2db7177ae2b288fc08e96ace5915b60437c559c26527e92d54bc95c, 85916 B, 보존)
EARLIER_REVIEW: WORK_ORDER.PROPOSED-v3.md (SHA-256 c966d03ec8a5ff36e6bbe4a732c52236c3dcaf2f312120f1656eff94dfd42cb3, 78791 B, 보존)
EARLIER_REVIEW: WORK_ORDER.PROPOSED-v2.md (SHA-256 99ac485fceee4a983574ce98da38d0d0817c88124162f78837309a17ef69a27e, 73183 B, 보존)
EARLIER_REVIEW: WORK_ORDER.PROPOSED.md (SHA-256 32d22817a0f8ca73de544542dfe4f96d4064ec439b9be2e8e1081d11d05dd0df, 61769 B, 보존)
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c (과거 기준 커밋, §3 X1)
CANONICAL_BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959
TARGET_BRANCH: codex/diag-m20-dd-01
TARGET_WORKTREE: C:/MoneyLab-diag-m20-dd-01
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: NOT_APPLICABLE (§3 X4)
REQUIRED_CI_CHECKS: NOT_APPLICABLE (§3 X4)
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE
```

- 이 문서는 DIAG-M20-DD-01의 계약 본문이다. 파일 생성이나 `STATUS: ISSUED` 표기 자체는 사용자 수락 또는 실행 승인을 뜻하지 않는다.
- 계약의 적용과 실행은 사용자의 SHA-256·바이트 수 최종 수락 및 각 gate의 별도 승인에 따른다. 수락 여부와 승인 기록은 채팅에 남기며, 이를 반영하려고 계약 바이트를 다시 수정하지 않는다.

## 1. 지위, 목적, 비목적

1.1 목적

- 이미 개발과 전략 선택에 사용한 M20 표본에서 A0, B0, C0, BH-A, BH-B의 낙폭을 기술한다. 낙폭의 시점, 지속, 회복과 그 구간의 노출, 비용을 본다.

1.2 라벨과 고정 문구

- 라벨: `DEVELOPMENT_DIAGNOSTIC`, `NOT_CONFIRMATORY`, `M20_SELECTION_SAMPLE`, `DAILY_OBSERVATION_ONLY`, `NOT_A_LOSS_LIMIT`, `COSTS_ASSUMED`, `FEE_UNCONFIRMED`, `NOT_LIVE_READY`
- 고정 문구 1: "평가 기간 = M20 선택 표본. 개발 진단이며 독립 검증·수익성·채택·실거래 근거 아님"
- 고정 문구 2: "일별 관측 MDD는 장중 낙폭이나 미래 손실 한도가 아님"

1.3 비목적

- 무비용 반사실 비교, 전략 개선(손절·필터·비중 조절), 통계 검정, 순위, 외삽, 채택 판단
- PUSH, PR, MERGE
- 중간 보존 구간 [2024-04-01, 2026-12-04)과 기존 미래구간 M20 연구의 사용·변경
- 종결된 EXPLORE-1M-01-RUN의 코드·계약·입력·산출물·감시 기록·소진 예산의 변경과 재사용

## 2. 고정 식별값

| 이름 | 값 | 근거 |
|---|---|---|
| DIAG_BASE | `dce0b8645800d3b287dca7950dae8c8fd2ad9a1c` | 사용자 결정 |
| ORIGIN_COMMIT | `d78d1f872ec702761ff59a2e8b422851c5af0d19` | EXPLORE-1M-01-RUN 기록 |
| REQUIRED_TREE | `7e4f2d655d1e286798be4b23349424301595c959` (DIAG_BASE와 ORIGIN_COMMIT 모두) | 실행 시 확인 (§13 D2) |
| INPUT_STAGE | `C:/MoneyLab-explore-1m-01/data/processed/explore_1m_01/prepare-g5-01` | 기존 기록 |
| PREPARE_RECORD_FILE | INPUT_STAGE/`prepare_record.json` | 고정 RUN 스크립트 `C:/mltmp/explore-1m-01-run-script/explore_1m_run.py:49-50`(`SUMS_FILE`, `RECORD_FILE`). 저장소 상수가 아니다 |
| PREPARE_RECORD_SHA256 | `8c90b43c2d41c7046b7d5b8129f472b66619a6eb1695789deb68bd3f8cc22dec` | 기존 기록 |
| PREPARE_SUMS_SHA256 | `37ef7f8b5626ce843e1a257b7cfdfc9dee6c921883336d5f82b0c201835465c3` | 기존 기록 |
| PULL_DAY | `day_KRW-BTC_20261119T190841411418Z`, `pull.json` SHA-256 `ec8c774506f9b6969eff8f3aa0e889d999c61f2dda5330073c4bbc06ee229a26` | 기존 기록 |
| PULL_HOUR | `hour_KRW-BTC_20261120T120317568468Z`, `pull.json` SHA-256 `b938f2b6bec6e11c83d4ea9b3e819269574a49b9c749aa122861217df1ecc162` | 기존 기록 |
| BARS_SHA256_DAY | `df7341102de731381ff544ecdc379e0753759c3153d83bc3c81c0d16c3cd6f55` | 기존 기록 (`COMPUTED_DURING_PREPARE`) |
| BARS_SHA256_HOUR | `74545f0b93c1e7d149efc06ff743e83bcc98202dece9790b4eff8b1635392e5e` | 기존 기록 (`COMPUTED_DURING_PREPARE`) |
| GRID_SHA256 | `f04d1f30ed32397e7e5d0230da678db95d92033f72324a325424a63727ee4874` | 기존 기록 |
| D0, F, E | `2017-09-25`, `2018-01-23`, `2024-03-29` | 기존 기록 |
| EXPECTED_RESULT_SHA256 | `bc89e55501421cefce0f1bcc47acee47004f1f284d625c9abc693e3d484f0b55` | 기존 기록 |
| C1, Ci, CI_TREE, CODE_SUMS_SHA256 | WORKSPACE_SETUP, COMMIT에서 확정해 보고 | 미정 |

- 출처 분리
  - 모든 출력에 `INPUT_PREPARED_AT = ORIGIN_COMMIT`과 `DIAG_EXECUTED_AT = Ci`를 따로 적는다.
  - 기존 준비 기록의 `code_state`를 수정하지 않는다. 새 커밋에서 생성한 기록처럼 표시하지 않는다.
- 커밋 비교 부재
  - `issue_compute_permit`은 기록 안의 commit과 permit의 commit을 비교하지 않는다. 비교하는 곳은 조건 5(`code_state.commit == commit` 인자)뿐이다.
  - 이 부재를 승인이나 무결성 보장으로 해석하지 않는다. 계보와 기록 commit은 §13 D2·D5가 따로 검사한다.

## 3. 템플릿 v1.2와의 편차 (이 task 한정)

| 편차 | 템플릿 | 이 task |
|---|---|---|
| X1 기준 커밋 | `CANONICAL_BASE_SHA` = 원격 main에서 확인한 값 | 과거 기준 커밋 `dce0b864…`를 쓴다. 현재 원격 main은 확인하지 않았으며, 확인했다고 표시하지 않는다. ORIGIN_COMMIT과 tree를 같게 해서 §18 RG1이 성립하게 하기 위함이다 |
| X2 gate 순서 | …COMMIT → CLEAN_COMMIT_E2E → PUSH → PR_CI → MERGE → POST_MERGE_AUDIT → COMPLETE | §24의 순서. PUSH·PR_CI·MERGE·POST_MERGE_AUDIT는 범위 밖 |
| X3 `BUDGET_PYTEST` | 3 이하 | 실제 pytest 호출 최대 8회(§23.3) |
| X4 CI 관련 칸 | `REQUIRED_CI_CHECKS`, `MERGE_METHOD`, `PR_TITLE` | PR이 없으므로 `NOT_APPLICABLE` |

## 4. 작업 공간과 역할 경로

| 역할 | 경로 | 권한 |
|---|---|---|
| WT | `C:/MoneyLab-diag-m20-dd-01` | WORKSPACE_SETUP에서 생성. IMPLEMENTATION에서 CODE_ALLOWED만 쓰기. COMMIT에서 Ci. 그 밖의 gate는 git 읽기와 시험 읽기 |
| INPUT_STAGE | §2 | 읽기만 (§5 P2 예외) |
| OUT_ROOT | WT/`data/processed/diag_m20_dd_01` | COMPUTE C9에서만 생성 (§15) |
| COMPUTE_STAGE | OUT_ROOT/`compute-01` | COMPUTE C10에서만 생성. 그 안에 §14의 4개 파일만 쓰기 |
| CODE_ROOT | `C:/mltmp/diag-m20-dd-01-script` | IMPLEMENTATION에서 생성·쓰기. COMMIT에서 `SHA256SUMS.txt` 작성만. 그 뒤 읽기만 |
| TEST_RUNTMP_BASE | `C:/mltmp/diag-m20-dd-01-test` | IMPLEMENTATION 첫 라운드에서 생성. 라운드마다 새 직속 자식 `RUN-<n>`, CLEAN_COMMIT_E2E는 `E2E-1` |
| WATCH_ROOT | `C:/mltmp/diag-m20-dd-01-watch` | PRECHECK에서 생성 (§19.2) |
| WATCH_DIR | WATCH_ROOT/`precheck-01`, WATCH_ROOT/`compute-01` | runwatch가 만들고 감시 기록만 쓴다 |
| REVIEW | `C:/mltmp/diag-m20-dd-01-review` | 계약 검토본 보존. 실행 gate에서 쓰지 않음 |

## 5. 경로 관계 규칙

5.1 비교 방법

- 경로를 비교할 때의 정규화
  - 이미 있는 경로는 `Path.resolve(strict=True)`로 바꾼다.
  - 아직 없는 경로는 가장 가까운 존재하는 조상을 `resolve(strict=True)`한 뒤 남은 구성요소를 붙인다.
  - 그 결과에 `os.path.normcase`를 적용하고, 경로 구성요소 단위로 비교한다. 문자열 접두어 비교는 쓰지 않는다.
- "겹침"은 두 경로가 같거나 한쪽이 다른 쪽의 조상인 경우다.
- reparse point
  - 각 역할 경로와 그 조상(드라이브 루트까지)은 reparse point(junction, symlink)가 아니어야 한다.
  - INPUT_STAGE 안의 모든 항목도 reparse point가 아니어야 한다.
  - 판정은 `os.lstat`의 `st_file_attributes`에 `FILE_ATTRIBUTE_REPARSE_POINT`가 있는지로 한다. 판정할 수 없으면 거부한다.

5.2 PRESERVED 집합

- 종결 RUN
  - `C:/MoneyLab-explore-1m-01`
  - `C:/MoneyLab-explore-1m-01-run-contract`
  - `C:/mltmp/explore-1m-01-run-script`
  - `C:/mltmp/explore-1m-01-run-watch`
  - `C:/mltmp/explore-1m-01-run`
- 리뷰
  - `C:/mltmp/explore-1m-01-review`, `C:/mltmp/explore-1m-01-run-review`
  - REVIEW
  - `C:/mltmp/diag-m20-dd-01-mypy-baseline` (구현 전 mypy 기준선 캐시, §28.3)
- 데이터
  - `C:/MoneyLab-futval-v8-01-precheck/data`
  - `C:/MoneyLab/data` (있을 때)
- 기존 실험
  - `C:/mltmp/order-constraint-01`, `C:/mltmp/order-constraint-01-audit`, `C:/mltmp/order-constraint-01-e2e`
  - 실제 목록은 PRECHECK D1에서 열거해 고정한다.

5.3 규칙

- P1 (읽기 쓰기 구분)
  - 읽기 대상은 INPUT_STAGE, CODE_ROOT(실행 gate), WT의 tracked 파일이다.
  - 쓰기 대상은 OUT_ROOT, COMPUTE_STAGE, CODE_ROOT(IMPLEMENTATION·COMMIT), TEST_RUNTMP_BASE와 그 라운드 디렉터리, WATCH_ROOT와 WATCH_DIR이다.
- P2 (승인된 읽기 전용 포함 허용)
  - INPUT_STAGE는 PRESERVED 원소 `C:/MoneyLab-explore-1m-01` 안에 있다.
  - 이 포함 관계는 INPUT_STAGE를 읽기 전용으로 쓸 때만 허용한다.
  - 읽기 대상끼리, 그리고 읽기 대상과 PRESERVED가 겹치는 것은 거부 사유가 아니다.
- P3 (쓰기 대상의 분리)
  - 각 쓰기 대상은 INPUT_STAGE와 PRESERVED의 어떤 원소와도 겹치지 않는다.
- P4 (쓰기 대상끼리)
  - 쓰기 대상끼리는 서로 겹치지 않는다.
  - 예외는 세 가지 직속 관계뿐이다: COMPUTE_STAGE ⊂ OUT_ROOT, WATCH_DIR ⊂ WATCH_ROOT, 라운드 디렉터리 ⊂ TEST_RUNTMP_BASE.
- P5 (OUT_ROOT 위치)
  - OUT_ROOT의 이름은 `diag_m20_dd_01`이고 parent(OUT_ROOT) = WT/`data/processed`이다.
  - parent(parent(OUT_ROOT)) = WT/`data`이고, parent(parent(parent(OUT_ROOT))) = WT이다.
  - 각 이름과 직속 관계를 §5.1의 정규화 경로로 확인한다.
- P6 (작업 디렉터리)
  - 실행 gate의 작업 디렉터리는 CODE_ROOT다.
  - CODE_ROOT는 INPUT_STAGE, OUT_ROOT, WATCH_ROOT, TEST_RUNTMP_BASE와 겹치지 않는다.
- P7 (넓은 기준 금지)
  - `C:/`나 둘 이상의 역할을 덮는 상위 경로를 허용 기준으로 쓰지 않는다.

5.4 검사 위치

- `diag_run.py`의 `precheck`·`compute`·`view`는 시작할 때 P1–P7을 검사한다.
- runwatch는 감시 디렉터리의 비존재, 조상의 reparse point, `--forbid-under`와의 겹침만 검사한다.

## 6. 커밋 사슬과 파일 범위

6.1 사슬

- DIAG_BASE → C1 → Ci이다. C1의 유일한 부모는 DIAG_BASE이고, Ci의 유일한 부모는 C1이다.
- `diff(DIAG_BASE, C1)` = {`docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md`}
- `diff(C1, Ci)` ⊆ CODE_ALLOWED
- `diff(DIAG_BASE, Ci)` = 위 두 집합의 합
- 기본 거부
  - 이 밖의 tracked 변경, 예상 밖 untracked 파일, PROTECTED 변경은 모두 거부한다.
  - 보호 목록에 올라 있는지와 관계없이 허용 목록 밖이면 거부한다.

6.2 CODE_ALLOWED (C1..Ci)

| 파일 | 변경 범위 |
|---|---|
| `src/moneylab/backtest/explore_1m.py` | §8.1의 public 함수와 그에 필요한 내부 정리. GRID, 상수, `EXPECTED_GRID_SHA256`, 결과 dict 생성, `run_explore`의 반환과 검증 동작은 바꾸지 않는다 |
| `src/moneylab/analytics/metrics.py` | §8.2의 Decimal 함수 추가. 기존 float 함수는 바꾸지 않는다. 유일한 예외는 §8.3의 `relative_spread` None 검사 보강이다 |
| `tests/test_explore_1m.py` | §22.1 시험 추가. T-I 허용 목록에 `moneylab.analytics.metrics`의 새 이름만 추가한다 |
| `tests/test_metrics.py` | §22.2 시험 추가 |

6.3 PROTECTED

- `docs/tasks/DIAG-M20-DD-01/**`
  - 예외는 WORKSPACE_SETUP의 C1에서 승인된 문구 그대로 최초 생성하는 것 하나다.
- CODE_ALLOWED 밖의 모든 tracked 파일. 특히 다음을 포함한다.
  - `costs.py`, `portfolio.py`, `constrained_run.py`, `ledger.py`, `order_rules.py`, `econ_screen.py`, `strategy.py`, `execution.py`, `data.py`, `bars_io.py`, `code_state.py`
  - `domain/bars.py`, `runwatch/**`
  - `.claude/**`, `configs/**`, 사전등록 문서
- 불변식: CODE_ALLOWED ∩ PROTECTED = ∅

6.4 커밋 예산

- C1 1회, Ci 1회.
- amend, push, force, `git add .`, `git add -A`, `--no-verify`를 쓰지 않는다.
- 파일은 경로를 명시해서 add한다.

6.5 외부 CODE_ROOT 파일

- `diag_run.py`
- `test_diag_run.py`
- `pytest.ini`: 내용은 `[pytest]` 한 줄이고 addopts는 없다.
- `SHA256SUMS.txt`: COMMIT에서 만든다.
  - 형식은 `<sha256>  <name>\n` 줄이고 이름순으로 정렬한다.
  - 줄바꿈은 LF, 인코딩은 ASCII이다.

## 7. 인터프리터, import, 환경

7.1 인터프리터

- `PY = C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe`
  - 사용자가 계약 후보로 지정했다(2026-12-09). EXPLORE-1M-01-RUN과 같은 선택이다.
  - 전제는 기존 환경의 읽기 전용 사용이다. 이 venv의 설치된 `moneylab`이 아니라 §7.2의 `PYTHONPATH`로 WT/`src`를 import한다.
  - 실행 때마다 §23.1 L0에서 도구 버전과 실제 import 위치(§7.3.1)를 검증한다. 어긋나면 STOP한다.
- 설치, venv 수정, 버전 변경, `pip` 호출은 금지한다.
- runwatch 자식 명령의 첫 인자는 `PY`의 절대 경로다.

7.2 프로세스별 환경

| 프로세스 | 환경변수 | 플래그 |
|---|---|---|
| 저장소 pytest | `PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src`, `PYTHONDONTWRITEBYTECODE=1` | `-P -B` |
| 외부 pytest | 위와 같음 | `-P -B` |
| ruff | 없음 | — |
| mypy | `MYPYPATH=C:/MoneyLab-diag-m20-dd-01/src`, `PYTHONDONTWRITEBYTECODE=1` | `-B` |
| runwatch 감시자와 자식 | `PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src`, `PYTHONDONTWRITEBYTECODE=1` | 감시자와 자식 모두 `-P -B` |
| `srcpin`, `watchcheck`, `view` | 위와 같음. CWD = CODE_ROOT | `-P -B` |

- 환경변수는 해당 명령 한 건에만 지정한다. 사용자 환경과 다른 프로세스는 바꾸지 않는다.
- `-I`는 `PYTHONPATH`를 무시하므로 쓰지 않는다.

7.3 import 위치와 소스 동일성

7.3.1 import 위치

`diag_run.py`의 모든 하위 명령과, 시험 라운드의 환경 점검(§23.1 L0)은 아래를 확인한다.

- `moneylab.__file__`이 `C:/MoneyLab-diag-m20-dd-01/src/moneylab/__init__.py`다.
- `explore_1m`, `econ_screen`, `bars_io`, `code_state`, `analytics.metrics`, `storage.atomic`, `runwatch.__main__`의 `__file__`이 모두 승인된 WT의 `src` 아래에 있다(§5.1 정규화 경로로 비교).
- 하나라도 다르면 STOP한다.

7.3.2 소스 동일성 규칙 (Ci 이후의 gate: COMMIT의 고정 단계, CLEAN_COMMIT_E2E, PRECHECK, COMPUTE, INTEGRITY)

- 대상 집합 SRC_SET: `git ls-tree -r --name-only <Ci> -- src/moneylab`의 경로 중 `.py`로 끝나는 tracked 파일 전체. 실행 모듈은 모두 이 집합 안에 있어야 한다.
- 파일마다 두 바이트열을 얻는다.
  - W: WT 작업 파일의 원바이트(`open(path, "rb")`)
  - B: Ci blob의 원바이트(`git cat-file -p <Ci>:<path>`의 출력, `--filters`·`--textconv` 없음)
- 판정
  - 정규화 N(x) = x 안의 모든 `\r\n`(CRLF)을 `\n`(LF)으로 바꾼 바이트열. 그 밖의 바이트는 바꾸지 않는다.
  - N(W)나 N(B)에 `\r`이 남아 있으면(단독 CR) `SRC_LONE_CR`로 STOP한다.
  - W = B이면 `RAW_IDENTICAL`이다.
  - W ≠ B이고 N(W) = N(B)이면 `EOL_ONLY_DIFF`이다.
  - 그 밖의 경우 `SRC_MISMATCH`로 STOP한다. BOM 추가·제거, 인코딩 변환, 공백 정리, 그 밖의 문자 변경은 모두 여기에 해당한다.
  - SRC_SET의 파일이 WT에 없거나 읽을 수 없거나 reparse point이면 `SRC_SET_MISMATCH`로 STOP한다. 실제 import된 `moneylab` 모듈의 `__file__`이 SRC_SET 밖이면 같은 사유로 STOP한다.
- `git hash-object`(필터 적용 결과), `git status`, `git diff`의 결과로 이 대조를 대신하지 않는다. 그 결과는 §13 D2의 별도 검사로만 쓴다.
- 보고 (파일마다)
  - `raw_sha256_work` = SHA-256(W), `raw_sha256_blob` = SHA-256(B)
  - `crlf_work`, `crlf_blob` = 각 바이트열의 CRLF 개수
  - `relation` = `RAW_IDENTICAL` 또는 `EOL_ONLY_DIFF`
  - `EOL_ONLY_DIFF`인 파일은 "바이트 동일"이라고 쓰지 않는다. "줄바꿈만 다름(CRLF↔LF), 정규화 후 동일"이라고 쓴다.
- 이 규칙은 SRC_SET에만 적용한다. 계약 파일(WO)과 CODE_ROOT 파일(§6.5)의 원바이트 해시 규칙은 그대로다. 줄바꿈 차이를 허용하지 않는다.
- `core.autocrlf`, 그 밖의 Git 설정, `.gitattributes`를 바꾸지 않는다. 파일 줄바꿈을 다시 쓰지 않는다(재checkout, 변환 도구, 편집기 저장 포함).

7.3.3 실행 바이트 고정 (RUN_SRC_MANIFEST)

- 실제 데이터 실행 worktree는 WT 하나다.
- COMMIT gate에서 Ci 커밋과 CODE_ROOT `SHA256SUMS.txt` 작성 뒤, `diag_run.py srcpin`(§12.1)을 1회 실행해 WT의 SRC_SET 매니페스트를 만든다.
  - 매니페스트 줄 형식: `<raw_sha256_work>  <raw_sha256_blob>  <crlf_work>  <crlf_blob>  <relation>  <path>\n`. path 오름차순, ASCII, LF, 끝 줄도 LF로 끝난다.
  - `RUN_SRC_MANIFEST_SHA256` = 매니페스트 바이트의 SHA-256
  - 매니페스트 전체와 해시를 COMMIT 보고에 적는다. 파일로 저장하지 않는다(CODE_ROOT 파일 집합 §6.5는 그대로).
  - srcpin 단계에서 §7.3.2 판정이 STOP이면 COMMIT gate를 STOP한다. Ci는 고치지 않는다(§23.2).
- 이후 gate의 승인문은 `RUN_SRC_MANIFEST_SHA256`을 승인값으로 적는다.
- CLEAN_COMMIT_E2E, PRECHECK, COMPUTE, INTEGRITY는 같은 WT에서 매니페스트를 다시 계산해 승인값과 같은지 확인한다. 다르면 STOP한다.
  - 같은 Ci 내용이라도 작업 파일의 원바이트가 바뀌면(줄바꿈만 바뀐 경우 포함) 다른 매니페스트이므로 STOP이다.
- E2E checkout
  - 이 계약의 CLEAN_COMMIT_E2E는 별도 checkout을 쓰지 않고 WT에서 실행한다.
  - 별도 checkout을 쓰려면 ERRATA가 필요하다. 그 경우 그 checkout의 매니페스트를 `E2E_SRC_MANIFEST_SHA256`과 줄바꿈 상태로 따로 기록하고, §7.3.2로 같은 Ci 내용인지 확인한다. `E2E_SRC_MANIFEST_SHA256`을 `RUN_SRC_MANIFEST_SHA256` 자리에 쓰거나 둘을 같은 값처럼 보고하지 않는다.

7.3.4 한계

- 감시자 프로세스 자신의 import 위치는 직접 관측하지 않는다.
  - 근거는 자식과 같은 `PY`, 같은 플래그, 같은 `PYTHONPATH`, 같은 작업 디렉터리를 쓴다는 것뿐이다.
  - 이 한계를 보고에 적는다.

7.4 `diag_run.py`의 import

- 허용
  - `moneylab.backtest.explore_1m`의 public 이름. JSON 바이트는 반드시 `explore_1m.canonical_json`(`explore_1m.py:153-157`: 키 정렬, `(",", ":")`, `ensure_ascii=True`, `allow_nan=False`, Decimal은 `format(x, "f")`, 시각은 `utc_iso`, float·NaN 거부, 끝 개행 없음)으로 만든다. `storage.atomic.canonical_json`(`atomic.py:32-34`, `ensure_ascii=False`, `default=str`)은 쓰지 않는다.
  - `moneylab.backtest.econ_screen.LOCKED_SPEC`
  - `moneylab.backtest.bars_io.load_bars`
  - `moneylab.backtest.code_state`의 `classify_worktree`, `parse_porcelain_z`, `code_state_problems`
  - `moneylab.storage.atomic`의 `atomic_create_new_bytes`, `CreateNewError`, `sha256_file` (§14.1). `atomic_write_bytes`는 쓰지 않는다.
  - `moneylab.runwatch.__main__`: 위치 확인 목적으로만 import하고 함수는 호출하지 않는다.
  - 표준 라이브러리 중 `socket`, `urllib`, `http`, `ctypes`를 뺀 것
- 금지
  - `explore_1m`의 private 이름(`_`로 시작하는 것)
  - `moneylab.providers.polymarket`, `moneylab.core.http`, `requests`, `socket`, `urllib`, `http`, `ctypes`
- 재무 계산(지표, 낙폭, 노출, 비용 합계, BH 가치)을 두지 않는다.

7.5 `test_diag_run.py`의 import

- 허용
  - `diag_run`
  - §7.4의 허용 목록
  - `moneylab.providers.upbit.candle_store.pull_to_store`: 합성 pull을 만들 때만 쓴다.
  - 합성 prepare를 만들 때만 쓰는 이름 (고정 RUN 스크립트 `explore_1m_run.py:32-46`, `:804-935`의 준비 절차와 같은 이름):
    - `moneylab.providers.upbit.bar_export`의 `export_bars`, `econ_screen_pull_checks` (`bar_export.py:69`, `:149`)
    - `moneylab.backtest.explore_1m`의 `issue_export_permit`, `register_exports`, `prepare_record`, `OUT_ROOT_NAME`, `INTERVALS` (`explore_1m.py:456`, `:516`, `:580`, `:71-72`)
    - `moneylab.backtest.econ_screen.pull_stage`
  - 표준 라이브러리 전체, `pytest`
- 금지
  - `moneylab.core.http`, `requests`
  - 저장소 `tests/` 아래의 모듈과 conftest

## 8. public 인터페이스

8.1 `explore_1m.py`

- `run_explore_paths(daily, hourly, permit, prepare_record_bytes) -> tuple[bytes, bytes]`
  - `run_explore`와 같은 내부 사전 점검 함수 하나를 거친다. 점검은 1–9이고 순서·조건·예외 종류와 메시지가 같다.
    1. permit 형식
    2. 기록 바이트 해시
    3. 기록 필드와 permit
    4. bars 해시
    5. `admits`
    6. d0·F·E
    7. `bar_quality` 재계산
    8. grid
    9. 고정 GRID
  - 고정 GRID의 셀 7개와 overlay 8개를 한 번 실행한다. 그 한 번의 실행에서 (결과 바이트, paths 바이트)를 함께 만든다.
  - 결과 바이트는 `run_explore`가 같은 입력에서 반환하는 바이트와 같아야 한다.
- `run_explore`
  - 반환값(결과 바이트), 검증 동작, 예외를 바꾸지 않는다.
- `paths_ledger_sha256(paths_bytes, target) -> str`
  - target ∈ {A0, B0}
  - 저장된 원장 문서를 엄격하게 파싱한다. 중복 키, float, NaN을 거부한다.
  - 그 문서의 `canonical_json` SHA-256을 반환한다.
- `reproduction_values(paths_bytes) -> dict[str, str]`
  - §18 RG3 비교 필드를 paths에서 다시 계산한다.
  - 각 값은 `canonical_json`의 Decimal 문자열 형식(`format(x, "f")`)으로 반환한다.
- `diagnostic_summary(paths_bytes, meta) -> bytes`
  - paths를 파싱하고 `analytics.metrics`의 §8.2 함수를 호출한다.
  - `meta`는 §11의 공통 키 값이고, 그대로 담는다.
  - 반환값은 `canonical_json` 바이트다.
- BH 경로
  - §9.8·§9.9 정의로 `explore_1m` 안에서 만든다.
  - 기존 `_buy_and_hold`와 같은 함수(`costs.buy`, `costs.sell`, `plan_buy`, `plan_sell`)를 쓴다.

8.2 `analytics/metrics.py` (Decimal 전용 순수 함수)

- 입력은 시각, phase, 값, 수량, 상태, 이벤트 시각, 비용의 단순 시퀀스다. backtest를 import하지 않는다.
- 함수 내부에서 `decimal.localcontext(Context(prec=50))`를 쓴다. 이는 `explore_1m._context()`(`explore_1m.py:194-196`, `Context(prec=PRECISION)`, `costs.PRECISION = 50`)와 같은 문맥이다. 반올림은 `Context`의 기본값 `ROUND_HALF_EVEN`이다. float 입력은 `TypeError`로 거부한다.
- §9.8·§9.9의 BH 경로 값도 `explore_1m` 안에서 같은 `_context()` 아래에서 계산한다.
- 함수
  - 낙폭 에피소드(§9.6)
  - 기간(§9.6)
  - 노출 구간 분류(§9.5)
  - 관측 인덱스별 비용 창 합계(§9.7)
- 모듈 docstring에 Decimal 절을 추가한다. 기존 float 함수는 바꾸지 않는다. 유일한 예외는 §8.3이다.

8.3 기존 함수 보존 규칙의 한정 예외: `relative_spread`

- 근거: 구현 전 별도 mypy 기준선 검사(§28.3)에서 `metrics.py:88`의 operator 오류 3건이 보고되었다. §23.1 L4b의 오류 0 기준을 유지하기 위해, 이 오류를 허용 목록, `# type: ignore`, 설정 변경, `cast`로 숨기지 않고 코드로 해소한다.
- DIAG_BASE의 정의 (`metrics.py:77-89`):

```python
def spread(best_bid: float | None, best_ask: float | None) -> float | None:
    if best_bid is None or best_ask is None:
        return None
    return best_ask - best_bid


def relative_spread(best_bid: float | None, best_ask: float | None) -> float | None:
    """Spread / mid. Comparable across price levels."""
    s = spread(best_bid, best_ask)
    if s is None:
        return None
    mid = (best_bid + best_ask) / 2
    return s / mid if mid > 0 else None
```

- 허용하는 변경은 `relative_spread` 본문의 None 검사 한 곳뿐이다.
  - `if s is None:`을 `if s is None or best_bid is None or best_ask is None:`으로 바꾼다. 타입 검사기가 다음 줄에서 `best_bid`와 `best_ask`가 `float`임을 확인할 수 있게 하기 위함이다.
  - 서명, docstring, `spread` 호출과 그 위치, `mid` 식 `(best_bid + best_ask) / 2`, 반환식 `s / mid if mid > 0 else None`, 계산 순서는 그대로 둔다.
  - `spread`는 `best_bid`나 `best_ask`가 None일 때만 None을 반환하므로, 추가 조건은 `float | None` 입력에서 반환값을 바꾸지 않는다. 새 예외 경로도 만들지 않는다.
- 금지
  - `relative_spread` 밖의 기존 함수(특히 `spread`) 변경
  - 같은 결과를 내는 다른 식으로 다시 쓰기, 반환 경로 추가·삭제, 예외 처리 추가
  - `assert`로 좁히기 (`python -O`에서 동작이 달라지므로 쓰지 않는다)
- 시험은 §22.2의 `relative_spread` 항목이다. PRECOMMIT_AUDIT는 `metrics.py`의 기존 함수 영역 diff가 위 한 줄뿐인지 확인한다.

## 9. 측정 정의

9.1 관측 계열

- 대상마다 s_0, s_1, …, s_n을 둔다.
- s_0 = (`PRE_TRADE_ANCHOR`, R(F), K0 = 1000000)
  - 체결 시각이 아니다. 기간을 계산할 때만 t(s_0) = R(F)로 쓴다.
- s_i (i = 1…n) = (`POST_TRADE`, R(D_i), 값)
- 정렬 키는 (시각, phase 순서)이고, phase 순서는 `PRE_TRADE_ANCHOR` 0 < `POST_TRADE` 1이다.
- 값과 상태의 원천

| 대상 | 값 | 수량과 상태 |
|---|---|---|
| A0 | A0 원장 DailyRow `equity` | DailyRow `quantity`. 상태 없음 |
| B0 | B0 원장 DailyRow `equity` | DailyRow `quantity`, ConstrainedResult.account의 `state`·`dust_quantity` |
| C0 | C0 OpexPoint `equity_c` | B0과 같음(`state_source = B0`). 운영비는 OpexPoint `opex` |
| BH-A | §9.8 | §9.8의 q |
| BH-B | §9.9 | §9.9의 q와 r |

9.2 관측 격자

- 격자 G는 A0 원장 daily의 `ref_time` 열이다.
  - 엄격히 증가해야 하고 중복이 없어야 한다.
  - 첫 값은 R(F) = 2018-01-24T01:00:00Z, 마지막 값은 R(E+1) = 2024-03-31T01:00:00Z이다.
- B0 daily, C0 points, BH-A, BH-B의 POST_TRADE 시각 열이 G와 길이·순서·값에서 정확히 같아야 한다.
- 누락, 중복, 정렬 오류가 있으면 `GRID_MISMATCH`로 STOP한다.

9.3 B0 daily 행과 account 행의 결속

- 소스 사실 (`constrained_run.py:331-341`, CLAUDE_REPORTED)
  - 각 스텝에서 먼저 기준 시각 이하의 체결이 실행된다.
  - 그다음 `if price is not None:` 블록 안에서 DailyRow와 AccountRow가 같은 `cash`, `qty`, `state`, `price` 변수로 연속 기록된다.
  - 기준 시각 뒤의 대체 체결은 그 다음에 실행된다.
  - 따라서 두 행은 같은 관측 단계(대체 체결 전)의 상태다.
- 실행 검사
  - 두 열의 길이가 같아야 한다.
  - i번째 행마다 `ref_time`, `cash`, `quantity`, `equity`가 정확히 같아야 한다.
  - 상태와 수량의 조합은 아래 셋 중 하나여야 한다.
    - FLAT이고 q = 0
    - LONG이고 q > 0
    - FLAT_WITH_DUST이고 q > 0이며 `dust_quantity` = q
  - 어긋나면 `OBS_STATE_MISMATCH`로 STOP한다. 무시하거나 보간하지 않는다.
- A0에는 account 행과 dust 개념이 없다. dust 관련 값은 null이다.

9.4 이벤트의 관측 귀속

- 체결 k = 체결 시각 ≤ t(s_i)인 가장 작은 i (i ≥ 1)
  - 기준 시각 이하의 체결은 그 행에 귀속된다.
  - 기준 시각 뒤의 대체 체결은 다음 행에 귀속된다.
- 구간 J_i = (t(s_i), t(s_{i+1})], i = 1…n−1
- 내부 이벤트
  - 시각이 (t(s_i), t(s_{i+1})) 안에 있는 체결
  - B0의 거부 주문(`RefusedOrder.fill_time`). 거부된 대체 매도는 체결 없이 상태만 FLAT_WITH_DUST로 바꾸기 때문에 포함한다(`constrained_run.py:313-320`).
- 오른쪽 끝 이벤트
  - 시각이 t(s_{i+1})과 같은 이벤트다. 정규 체결과 가상 청산이 해당하며 s_{i+1}에 반영된다.

9.5 노출 분류

- 위에서부터 처음 해당하는 하나만 적용한다. 분류는 서로 겹치지 않고 빠짐없다. 분모는 n−1이다.
  1. `MIXED`: J_i에 내부 이벤트가 1건 이상
  2. `CASH`: q_i = 0
  3. `DUST_ONLY`: B0과 C0에서 state_i = FLAT_WITH_DUST
  4. `HELD`: 그 밖의 경우
- 오른쪽 끝 이벤트는 분류를 바꾸지 않는다.
- `intervals_held + intervals_cash + intervals_dust_only + intervals_mixed = n−1`이어야 한다. 다르면 계산 오류로 STOP한다.
- `exposure_ratio = intervals_held / (n−1)`
- `exposure_ratio_peak_to_trough`
  - J_i ⊆ (t(s_p), t(s_t)]인 구간에 같은 분류를 적용한다.
  - 해당 구간이 0개이거나 `NO_DRAWDOWN`이면 null이다.
- A0에는 `DUST_ONLY`가 적용되지 않는다. `intervals_dust_only`는 null이다.

9.6 낙폭 에피소드와 기간

- peak_i = max(v_0…v_i), dd_i = 1 − v_i / peak_i, MDD = max dd_i (Decimal 정밀도 50)
- 낙폭 없음
  - MDD = 0이면 `dd_status = NO_DRAWDOWN`이다.
  - 고점, 저점, 회복, 기간, 창 값은 모두 null이다.
- 저점 t: dd = MDD인 가장 작은 인덱스다. `trough_tie_count`는 dd = MDD인 인덱스의 수다.
- 고점 p: p ≤ t이고 v_p = peak_t인 가장 큰 인덱스다(반복된 고점 중 가장 늦은 것).
  - p = 0이면 `peak_phase = PRE_TRADE_ANCHOR`이고, 아니면 `POST_TRADE`다.
- 회복 r: r > t이고 v_r ≥ peak_t인 가장 작은 인덱스다.
  - r = t+1이면 `recovery_status = IMMEDIATE`다.
  - r > t+1이면 `RECOVERED`다.
  - 그런 인덱스가 없으면 `RIGHT_CENSORED`이고, 회복 시각은 null이다.
- 기간
  - 기간 = (t_b − t_a)의 초 / 86400이다(Decimal).
  - `days_peak_to_trough`
  - `days_trough_to_recovery`, `days_peak_to_recovery`: 회복했을 때만 값이 있다.
  - `days_trough_to_recovery_lower_bound`, `days_peak_to_recovery_lower_bound`: `RIGHT_CENSORED`일 때만 값이 있고, 끝 = t(s_n)이다.
  - s_0과 s_1은 시각이 같으므로 0일이 나올 수 있다.

9.7 비용과 운영비 창

- 고점→저점 창 = {체결 : p < k ≤ t}
- 저점→회복 창 = {체결 : t < k ≤ r}. 미회복이면 r = n이고 `*_censored = true`로 표시한다.
- p = 0(s_0 고점)이면 R(F)의 체결(k = 1)이 포함되고, p = 1이면 제외된다.
- 합계는 `fee`, `kappa`, `iota`를 따로 낸다. 각 값은 창 안 체결 행(`TradeRow`, `ledger.py:30-51`)의 필드 합이다.
  - `fee` = Σ `TradeRow.fee`, `kappa` = Σ `TradeRow.slippage_cost`, `iota` = Σ `TradeRow.impact_cost`
  - 가상 청산 행(`virtual = true`)도 체결 행이므로 포함한다.
- 비용 필드의 뜻 (`costs.py:4-16`, `:63-74`, `:112-148`, `order_rules.py:8-12`, `:299-308`). 기준가 P, 수수료율 f, κ, ι, 교환액 N:
  - `fee`: 실제로 주고받은 현금에 붙는 수수료(KRW). 매수 inclusive는 `S·f`(S = 수수료 포함 지급액, 제약 없는 경우 S = K), on_top은 `N·f`(제약 없는 `costs.buy`에서는 `K − N`으로 같은 값), 매도는 `notional·f`(notional = Q·P(1−κ−ι)).
  - `slippage_cost`: κ로 인한 가격 비용을 기준가로 평가한 KRW. 매수는 `N·κ`, 매도는 `Q·P·κ`.
  - `impact_cost`: ι로 인한 가격 비용을 기준가로 평가한 KRW. 매수는 `N·ι`, 매도는 `Q·P·ι`.
  - 세 값은 서로 겹치지 않는 별도 항목이다. 지분 감소 전체의 분해가 아니라 각 항목의 KRW 크기다. 합산값을 "총비용"이나 손익 분해로 표시하지 않는다.
  - `cash_out`은 매수 지급액(수수료 포함), `cash_in`은 매도 수령액(수수료 차감 뒤)이다. 반대 방향 값은 0이다.
- C0 운영비 창은 opex(s_t) − opex(s_p), opex(s_r) − opex(s_t)이고, s_0의 운영비는 0이다.
- 거부 주문에는 비용이 없다.

9.8 BH-A 경로

- 가격 원천은 A0 daily 행의 `price`다.
  - p0 = 첫 행 가격(R(F)), pn = 마지막 행 가격(R(E+1))
  - 첫 행과 마지막 행의 `price_source`가 모두 `ref_close`여야 한다. 아니면 STOP한다(기존 `_buy_and_hold`의 비교 조건과 같음).
- 비용 모형 `costs`는 A0 셀의 `CostModel`이다. 기존 `_bh_section`(`explore_1m.py:1172-1178`)은 A0와 B0의 costs가 같고 B0 rules가 있을 때만 BH를 계산한다. 이 조건이 깨지면 STOP한다.
- 매수: `buy = costs.buy(K0, p0)` (`costs.py:112-131`)
  - q = `buy.quantity` = (K0 − fee)·(1−κ−ι)/p0 (inclusive), fee = K0·f
  - 지급액 `buy.cash_out` = K0이므로 매수 뒤 현금은 0이다.
- 값
  - s_1 = q·p0
  - s_i = q·price_i (2 ≤ i ≤ n−1, 청산 비용 없이 기준가로 평가)
  - s_n = `costs.sell(q, pn).cash_in` = q·pn·(1−κ−ι)·(1−f) (`costs.py:133-148`)
- `costs.buy`와 `costs.sell`에는 거부 경로가 없다. 입력이 0 이하이면 `ValueError`이고, 그때는 STOP한다.
- 비용 귀속: 매수 비용(`buy.fee`, `buy.slippage_cost`, `buy.impact_cost`)은 k = 1, 매도 비용(`sell.fee`, `sell.slippage_cost`, `sell.impact_cost`)은 k = n이다. 합계는 기존 결과의 `fee_total`·`slippage_kappa_total`·`impact_iota_total`(`explore_1m.py:1194-1197`)과 같다.
- 노출: q > 0이면 모든 구간이 HELD, q = 0이면 CASH다.
- `non_ref_close_points`: `price_source`가 `ref_close`가 아닌 행(`last_close`, `carried`)의 수

9.9 BH-B 경로

- 매수: `bp = plan_buy(K0, p0, costs, rules)` (`order_rules.py:265-308`). costs는 §9.8과 같은 A0 비용 모형, rules는 B0의 `OrderRules`다. step s = `qty_step`, 최소 주문액 m = `min_order_krw`, E_b = p0/(1−κ−ι).
  - 제약 규칙(`rules.unconstrained`가 아님):
    - raw = K0·(1−f)/E_b (inclusive), Q = floor(raw/s)·s, S = Q·E_b/(1−f)
    - S > K0이면 Q를 한 step 줄인다(1회, `step_backoff = 1`). 그래도 S > K0이거나 Q ≤ 0이면 거부(`insufficient_cash_after_rounding`).
    - Q ≤ 0이면 거부(`below_min_order`). N = Q·E_b < m이면 거부(`below_min_order`, `bp.quantity`에는 계획 Q가 남는다).
    - 성공: `bp.leg` = LegCost(buy, quantity Q, cash_out S, fee S·f, slippage N·κ, impact N·ι), `bp.residual_cash` = K0 − S ≥ 0
  - `rules.unconstrained`이면 `costs.buy(K0, p0)`와 같고 `residual_cash` = 0이다(K0 ≤ 0이면 거부).
- 매수 거부(`bp.leg is None`)
  - 기존 결과처럼 `quantity` = 0, `final_cash` = K0, dust 0, 비용 0으로 둔다(`explore_1m.py:1200-1204`). 거부 시 `bp.quantity`의 계획 Q는 쓰지 않는다.
  - 모든 점의 값은 K0다. 모든 구간이 CASH이고 `NO_DRAWDOWN`이다.
  - `buy_refused` = `bp.refused`, `sell_refused` = null을 paths에 둔다.
- 매수 성공
  - q = `bp.quantity`, r = `bp.residual_cash`
  - s_1 = r + q·p0
  - s_i = r + q·price_i (2 ≤ i ≤ n−1)
  - 매도: `sp = plan_sell(q, pn, costs, rules)` (`order_rules.py:311-335`). E_s = pn·(1−κ−ι).
    - 제약 규칙: Q_s = floor(q/s)·s, N_s = Q_s·E_s.
      - Q_s < s 또는 N_s < m이면 거부: `sp.leg` = None, `sp.quantity` = Q_s(계획값), `sp.remainder` = q(전량), `sp.refused` = `below_min_order`.
      - 성공: `sp.leg` = `costs.sell(Q_s, pn)`, `sp.remainder` = q − Q_s ≥ 0, `sp.refused` = None.
    - `rules.unconstrained`이면 `costs.sell(q, pn)`, remainder 0이다(q ≤ 0이면 거부, remainder = q).
    - 현금 = r + (`sp.leg.cash_in`, `sp.leg`가 None이면 0)
    - dust_q = `sp.remainder`, dust_v = dust_q·pn (비용 없이 기준가로 평가)
    - s_n = 현금 + dust_v
  - dust_q > 0이면 라벨 `MODEL_VALUE_NOT_REALIZABLE`을 붙인다. 매도가 거부되면 dust_q = q이고 이 라벨이 붙는다.
  - `sell_refused` = `sp.refused`를 paths에 둔다.
  - 비용 귀속: `bp.leg`의 비용은 k = 1, `sp.leg`의 비용은 k = n이다(`sp.leg`가 있을 때만).
  - 노출: q > 0이면 모든 구간이 HELD다. 매도 dust는 마지막 점의 일이라 구간 분류에 쓰지 않는다.
- 위 수식은 기존 `_buy_and_hold`(`explore_1m.py:1181-1219`)의 계산과 같다. 끝점은 §18 RG3로 대조한다. 중간 점(s_1…s_{n−1})은 이 task에서 새로 정의한 값이고, RG3 대조 대상이 아니다. 근거는 §22.1 시험이다.

## 10. `paths.json`

- 형식: `canonical_json`(키 정렬, 구분자 `,` `:`, ASCII, Decimal은 `format(x, "f")`, 시각은 UTC ISO, float 없음)
- 최상위 키
  - `schema = "moneylab.diag_m20_dd_01.paths/1"`
  - `task_id`
  - `targets`
- `targets.A0`
  - `ledger`: `{trades, unfilled, cancelled, daily}`. `asdict` 필드 전체이며, 원장 해시 결속을 위해 네 목록이 모두 필요하다.
- `targets.B0`
  - `ledger`: A0과 같은 형식
  - `account`: AccountRow 필드 전체
  - `refused`: RefusedOrder 필드 전체
- `targets.C0`
  - `state_source = "B0"`
  - `points`: `{ref_time, days, opex, equity_b, equity_c}`
- `targets.BH-A`, `targets.BH-B`
  - `points`: `{phase, ref_time, value, price_source}`
  - `quantity`, `residual_cash`, `buy_refused`, `sell_refused`, `dust_quantity`, `dust_value`
  - `entry_costs`, `exit_costs`: `{fee, kappa, iota}`
  - `labels`
- paths 안에는 commit이나 실행 환경 값을 넣지 않는다. 출처는 예약 표식(§16)과 요약(§11)에 둔다.

## 11. `summary.json` 키 구조 (계산 전 고정)

- 형식: `canonical_json`
- 최상위 키
  - `schema = "moneylab.diag_m20_dd_01.summary/1"`
  - `task_id`, `targets`, `gates`, `labels`, `limit_texts`
  - `input_prepared_at`, `diag_executed_at`, `reuse_compat_commit_relation`, `result_sha256`
- `targets.<T>` (T ∈ A0, B0, C0, BH-A, BH-B). 상태와 관계없이 아래 키가 모두 있고, 해당하지 않으면 null이다.
  - `dd_status`, `points`, `mdd`
  - `peak_index`, `peak_time`, `peak_phase`
  - `trough_index`, `trough_time`, `trough_tie_count`
  - `recovery_status`, `recovery_time`
  - `days_peak_to_trough`, `days_trough_to_recovery`, `days_trough_to_recovery_lower_bound`, `days_peak_to_recovery`, `days_peak_to_recovery_lower_bound`
  - `intervals_total`, `intervals_held`, `intervals_cash`, `intervals_dust_only`, `intervals_mixed`
  - `exposure_ratio`, `exposure_ratio_peak_to_trough`
  - `cost_peak_to_trough`, `cost_trough_to_recovery`: 각각 `{fee, kappa, iota}` 또는 null
  - `cost_trough_to_recovery_censored`
  - `opex_peak_to_trough`, `opex_trough_to_recovery`: C0 외에는 null
  - `non_ref_close_points`, `state_source`, `target_labels`
- 열거값

| 키 | 가능한 값 |
|---|---|
| `dd_status` | `DRAWDOWN`, `NO_DRAWDOWN` |
| `recovery_status` | `RECOVERED`, `IMMEDIATE`, `RIGHT_CENSORED`, `NOT_APPLICABLE` (`NO_DRAWDOWN`일 때) |
| `peak_phase` | `PRE_TRADE_ANCHOR`, `POST_TRADE`, null |

- `gates`는 D1–D8, C1–C16, RG1, RG2a, RG2b, RG3의 PASS/FAIL이다. 요약 키 이름은 `RG2a`·`RG2b`이고, §17 표준출력 키 이름은 `RG2A`·`RG2B`다.
- 이 키 구조는 `diag_run.py`의 `SUMMARY_KEY_SCHEMA` 상수로 고정한다.
  - 계산이나 열람 뒤에 키를 추가하거나 바꾸지 않는다. 바꾸려면 새 ERRATA가 필요하다.
- 관문이 실패하면 `summary.json`을 만들지 않는다(§14).

## 12. 외부 스크립트 `diag_run.py`

12.1 하위 명령

| 하위 명령 | 일 | 쓰기 |
|---|---|---|
| `srcpin` | §7.3.3 매니페스트 계산과 표준출력 보고 (COMMIT 고정 단계, CLEAN_COMMIT_E2E L0) | 없음 |
| `precheck` | §13 D1–D8 | 없음 |
| `compute` | §14 C1–C16 | OUT_ROOT 상위·OUT_ROOT 생성(§15), COMPUTE_STAGE와 그 안 4개 파일 |
| `watchcheck` | §19.5 | 없음 |
| `view` | §21 표시, 또는 `--integrity-only`로 §20 RG2b와 소스 동일성 재확인(진단 값 출력 없음) | 없음 |

- 모든 승인값(§2의 해시, 경로, attempt_id, Ci, C1, `RUN_SRC_MANIFEST_SHA256`)은 명령 인자로 받는다. `srcpin`은 `RUN_SRC_MANIFEST_SHA256`을 받지 않는다(그 값을 만드는 명령이다).
- 인자 값은 §2·§4·§19의 고정값과 같아야 한다.

12.2 표준출력 형식

- 표준출력은 `KEY=VALUE` 줄로만 쓴다. ASCII, LF, 키 중복 없음, 빈 줄 없음, 마지막 줄 끝에 LF가 있다.
- `precheck` 키
  - `STATUS`, `STEP`, `REASON`
  - D1–D8 각각의 `D<n>`(PASS/FAIL/NOT_RUN)
  - `IMPORT_ROOT_OK`
  - `PRESERVED_LIST_SHA256`: 열거한 PRESERVED 목록의 정규화 문자열 해시
  - `OUT_ROOT_STATE`(`ABSENT`/`PRESENT`), `WOULD_CREATE`(`NONE`/`DATA`/`PROCESSED`/`DATA_AND_PROCESSED`/`OUT_ROOT`의 조합 표기)
  - `REUSE_COMPAT_COMMIT_RELATION`
  - 소스 동일성 키 (아래)
- `compute` 키: §17의 키 전체 (소스 동일성 키 포함)
- 소스 동일성 키 (`srcpin`, `precheck`, `compute`, `view --integrity-only` 공통, §7.3.2–§7.3.3)
  - `SRC_IDENTITY`: `PASS`, `FAIL`, `NOT_RUN`
  - `SRC_FILES`: SRC_SET 파일 수
  - `SRC_RAW_IDENTICAL_FILES`, `SRC_EOL_ONLY_DIFF_FILES`: 각 판정의 파일 수
  - `SRC_STOP_REASON`: `NONE`, `SRC_LONE_CR`, `SRC_MISMATCH`, `SRC_SET_MISMATCH`, `MANIFEST_MISMATCH`
  - `RUN_SRC_MANIFEST_SHA256`: 다시 계산한 값(HEX64) 또는 `NOT_COMPUTED`
  - `RUN_SRC_MANIFEST_MATCH`: 승인값과의 비교 `PASS`, `FAIL`, `NOT_RUN` (`srcpin`은 승인값이 없으므로 `NOT_RUN`)
  - `srcpin`만 매니페스트 줄을 `SRC.<n>=<매니페스트 한 줄>` 형식으로 함께 쓴다. 파일 내용은 쓰지 않는다.
- 가격, 행 값, 원장, 경로 값, 진단 수치는 어느 하위 명령의 표준출력에도 쓰지 않는다. 예외는 §21의 `view`가 승인 키를 표시하는 경우다.
- 예외가 나면 `STATUS=FAIL`, `STEP`, `REASON`(허용 목록 값)을 쓰고 종료 코드 1로 끝낸다.
  - 예외 메시지 원문은 표준오류에만 쓰고, 표준출력에는 쓰지 않는다.

## 13. PRECHECK 검증 순서 (D1–D8)

- 엔진 실행, stage 생성, 성과·지표 계산, 가격과 행 값 표시는 하지 않는다.
- D8은 실제 bars를 메모리로 로드한다. 이것은 해시·스키마·개수 대조를 위한 기계적 로드와 검증이며, 허용한다.

1. D1 경로
   - CWD = CODE_ROOT
   - §5의 P1–P7
   - PRESERVED 열거
2. D2 계보
   - HEAD = Ci, `parent(Ci)` = C1, `parent(C1)` = DIAG_BASE
   - `tree(DIAG_BASE)` = `tree(ORIGIN_COMMIT)` = REQUIRED_TREE
   - §6.1의 diff 규칙
   - `git status --porcelain=v1 -z --untracked-files=all` 결과가 비어 있어야 한다.
   - `classify_worktree`로 만든 code_state의 `code_state_problems`가 비어 있어야 한다.
   - 소스 동일성: §7.3.1 import 위치, §7.3.2 판정(SRC_SET 전체), §7.3.3 매니페스트 = 승인값 `RUN_SRC_MANIFEST_SHA256`. status 검사는 이 대조를 대신하지 않는다.
   - git 읽기 명령은 `rev-parse`, `cat-file -p`, `diff --name-only`, `status`, `ls-tree`만 쓴다.
3. D3 CODE_ROOT
   - 파일 목록이 정확히 §6.5의 4개다.
   - `SHA256SUMS.txt`의 SHA-256 = CODE_SUMS_SHA256이고, 줄마다 해시가 일치한다.
   - `__pycache__`가 없다.
4. D4 INPUT_STAGE
   - `SHA256SUMS.txt`의 SHA-256 = PREPARE_SUMS_SHA256
   - SUMS의 이름 집합 = 파일 집합 − {SUMS}
   - 파일 집합 = {`prepare_record.json`, `SHA256SUMS.txt`, `bars/<PULL_DAY>/SHA256SUMS.txt`, `bars/<PULL_DAY>/bars_day.jsonl`, `bars/<PULL_DAY>/bars_manifest.json`, `bars/<PULL_HOUR>/SHA256SUMS.txt`, `bars/<PULL_HOUR>/bars_hour.jsonl`, `bars/<PULL_HOUR>/bars_manifest.json`}
   - 파일별 해시가 일치하고, 추가 항목이 0개다.
5. D5 기록
   - 기록 바이트의 SHA-256 = PREPARE_RECORD_SHA256
   - 메모리에서 엄격하게 파싱한다.
   - `d0`, `first_signal_day`, `last_signal_day`가 §2와 같다.
   - `code_state.value.commit` = ORIGIN_COMMIT, `code_state.problems` = []
   - 출력은 PASS/FAIL뿐이다.
6. D6 grid
   - `grid_sha256()` = `EXPECTED_GRID_SHA256` = 기록의 `grid_sha256` = GRID_SHA256
   - LOCKED_SPEC의 해시는 기록에 없다. 대신 D2의 diff 규칙으로 `econ_screen.py`가 바뀌지 않았음을 보장한다.
7. D7 permit
   - `issue_compute_permit(PREPARE_RECORD_SHA256, 승인 pull, 승인 bars, GRID_SHA256, Ci, 기록 바이트, code_state)`
   - D8의 `load_bars`가 permit을 요구하므로 D8보다 먼저 한다.
   - `REUSE_COMPAT_COMMIT_RELATION = ORIGIN_COMMIT_DIFFERS_FROM_DIAG_COMMIT_EXPECTED_THIS_TASK_ONLY`를 출력한다.
8. D8 로드
   - interval마다 `load_bars(INPUT_STAGE/bars/<pull>, real_permit=permit)`
   - 로드한 계열의 bars 해시가 §2와 같다.

- 이 재사용 호환 규칙(D2·D5·D7)은 이 task와 `diag_run.py`에만 적용한다. `explore_1m`의 permit 로직이나 저장소의 일반 규칙으로 넣지 않는다.

## 14. COMPUTE 시도 순서 (C1–C16)

1. C1–C8: D1–D8을 다시 수행한다. 엔진은 호출하지 않는다.
   - 추가 조건 1: COMPUTE_STAGE가 없다.
   - 추가 조건 2: OUT_ROOT가 있으면 그 직속 자식 중 `compute-*` 디렉터리의 `ATTEMPT_RESERVED`에 같은 attempt_id가 없다. 읽을 수 없거나 스키마가 다른 표식은 사용된 것으로 본다.
   - 여기서 실패하면 시도는 미소비다.
2. C9: §15에 따라 OUT_ROOT를 준비한다. 실패하면 미소비다.
3. C10: COMPUTE_STAGE를 배타적 `mkdir`(`exist_ok=False`, 상위 생성 없음)로 만든다.
   - 이 시점부터 시도는 소비된다.
   - mkdir이 실패했어도 stage가 존재하거나 존재 여부를 판정할 수 없으면 소비로 본다.
4. C11: `ATTEMPT_RESERVED`(§16)를 §14.1의 새 파일 쓰기로 쓰고, 다시 읽어 바이트를 대조한다.
5. C12: `run_explore_paths`를 1회 호출한다.
6. C13: 메모리에서 RG1 → RG2a → RG3 순서로 확인한다(§18).
   - 하나라도 실패하면 paths와 summary를 쓰지 않고, 진단 값을 표시하지 않는다.
7. C14: `paths.json`을 C11과 같은 방식으로 쓴다.
   - 다시 읽은 바이트의 SHA-256이 메모리 paths 바이트의 SHA-256과 같아야 한다.
   - RG2b를 확인한다.
8. C15: 다시 읽은 paths 바이트로 `diagnostic_summary`를 호출한다.
   - `summary.json`을 같은 방식으로 쓰고, 다시 읽은 해시를 확인한다.
   - 요약의 키 구조가 `SUMMARY_KEY_SCHEMA`와 같아야 한다.
9. C16: `SHA256SUMS.txt`를 같은 방식으로 쓴다.
   - 대상은 `ATTEMPT_RESERVED`, `paths.json`, `summary.json`이고, 형식은 §6.5와 같다.
   - stage의 파일 집합이 정확히 이 4개인지 확인한다.

- 실패 처리
  - 어느 단계에서 실패해도 이미 만든 디렉터리와 파일을 지우거나 고치지 않는다.
  - 자동 재계산이나 재시도를 하지 않는다.
- 시도 소비가 불명확하면(stage가 있음, 예약 표식이 있음, 판정 불가) 소비로 처리한다.
- 감시 실행의 분류에 따른 소비는 §19.6이다.

14.1 새 파일 쓰기 (C11, C14, C15, C16)

- 함수는 `moneylab.storage.atomic.atomic_create_new_bytes(path, data)`(`atomic.py:122-152`)다. 정의된 동작:
  - 같은 디렉터리에 임시 파일 `.<name>.<무작위>.tmp`를 만들어 쓰고 fsync한 뒤 `os.link(tmp, path)`로 대상에 연결한다.
  - 대상이 이미 있으면 link가 `FileExistsError`로 실패한다. 기존 파일을 덮어쓰지 않는다. 존재 확인과 쓰기 사이의 경합도 이 실패로 막힌다.
  - 상위 디렉터리를 만들지 않는다.
  - 성공하면 자기 임시 파일을 지운다. 실패하면 자기 임시 파일만 지우려 시도한다.
  - 실패는 `CreateNewError(cause, final_created, tmp_leftover)`로 알린다. `final_created`는 완성된 대상 파일이 있는지, `tmp_leftover`는 지우지 못한 임시 파일 경로(없으면 None)다.
- `atomic_write_bytes`(`atomic.py:82-85`)는 쓰지 않는다. 이 함수는 `mkdir(parents=True, exist_ok=True)`로 상위를 만들고 `os.replace`로 기존 파일을 덮어쓴다(`atomic.py:61-79`).
- 실패 보고
  - `final_created = true`이면 `<F>_EXISTS=YES`, 해시를 계산하고 `<F>_VERIFIED=FAIL`이다.
  - `tmp_leftover`가 있으면 `TMP_LEFTOVER=YES`다. 임시 파일은 지우지 않고 보존한다. stage 파일 집합 검사(C16, §20)는 실패한다.
  - 어느 경우든 STOP한다. 시도는 이미 소비되었다(C10 이후).
- hard link는 NTFS에서 지원된다. 지원되지 않아 link가 실패하면 위 실패 처리와 같다.

## 15. OUT_ROOT와 상위 디렉터리 생성

- COMPUTE C9에서만 생성한다. PRECHECK는 생성할 예정인 항목을 `WOULD_CREATE`로 보고만 한다.
- 생성 전 조건
  - §5 P5의 이름과 직속 관계가 성립한다.
  - 각 경로가 있으면 디렉터리이고 reparse point가 아니다.
- 생성 순서
  1. WT/`data`가 없으면 `mkdir`
  2. WT/`data/processed`가 없으면 `mkdir`
  3. OUT_ROOT가 없으면 `mkdir`
- 모두 `exist_ok=False`이고 상위 생성 옵션을 쓰지 않는다.
- 각 mkdir 직후 `OUT_PARENTS_CREATED`와 `OUT_ROOT_CREATED`를 갱신한다.
- 실패 처리
  - 실패 직전까지 만든 디렉터리를 지우지 않는다.
  - §17의 관측값으로 실제 상태를 보고하고 STOP한다. 시도는 미소비다.

## 16. 예약 표식 `ATTEMPT_RESERVED`

- `canonical_json` 객체이고 키는 다음과 같다.

```text
schema                  "moneylab.diag_m20_dd_01.attempt/1"
task_id                 "DIAG-M20-DD-01"
attempt_id              "diag-m20-dd-01-compute-01"
diag_commit             Ci
diag_tree               CI_TREE
contract_commit         C1
diag_base               DIAG_BASE
origin_commit           ORIGIN_COMMIT
code_sums_sha256        CODE_SUMS_SHA256
input_stage_name        "prepare-g5-01"
prepare_record_sha256   PREPARE_RECORD_SHA256
prepare_sums_sha256     PREPARE_SUMS_SHA256
bars_sha256             {"day": BARS_SHA256_DAY, "hour": BARS_SHA256_HOUR}
grid_sha256             GRID_SHA256
expected_result_sha256  EXPECTED_RESULT_SHA256
run_src_manifest_sha256 RUN_SRC_MANIFEST_SHA256 (§7.3.3)
```

- 쓰기 방식은 §14.1이다. 대상이 이미 있으면 덮어쓰지 않고 실패한다.

## 17. COMPUTE 보고 상태

- 성공 출력, 고정 실패 출력, 내부 오류 출력이 모두 같은 키 집합을 쓴다.
- 값은 종료 직전에 정상 경로와 예외 경로 모두에서 실행되는 관측 단계가 파일 시스템을 직접 조회해 정한다. 기본값을 강제하지 않는다.

| 키 | 허용 값 |
|---|---|
| `STATUS` | `OK`, `FAIL` |
| `STEP` | `C1`–`C16`, `DONE` |
| `REASON` | 허용 목록 값, `NONE` |
| `ATTEMPT_CONSUMED` | `YES`, `NO` (판정 불가이면 `YES`) |
| `OUT_PARENTS_CREATED` | `NONE`, `DATA`, `PROCESSED`, `DATA_AND_PROCESSED`, `UNKNOWN` |
| `OUT_ROOT_CREATED`, `STAGE_CREATED` | `YES`, `NO`, `UNKNOWN` |
| `<F>_EXISTS` | `YES`, `NO`, `UNKNOWN` |
| `<F>_SHA256` | HEX64(계산함), `NOT_COMPUTED`(파일 없음), `UNKNOWN`(파일이 있거나 판정할 수 없지만 해시 계산 실패) |
| `<F>_VERIFIED` | `PASS`, `FAIL`, `NOT_RUN` |
| `FILES_PRESENT` | 정렬된 파일명을 `,`로 이은 값, `NONE`(조회 결과 비어 있음), `UNKNOWN`(조회 실패). 안전 이름 `[A-Za-z0-9._-]{1,100}`이 아닌 항목은 `UNSAFE_NAME`으로 쓴다 |
| `TMP_LEFTOVER` | `YES`, `NO`, `UNKNOWN` (§14.1) |
| `RG1`, `RG2A`, `RG2B`, `RG3` | `PASS`, `FAIL`, `NOT_RUN` |
| `INPUT_PREPARED_AT`, `DIAG_EXECUTED_AT` | HEX40 |
| `REUSE_COMPAT_COMMIT_RELATION` | §13 D7의 고정 문자열 |
| 소스 동일성 키 | §12.2의 값. C1–C8(D2)에서 계산한다 |

- `<F>`는 `ATTEMPT_RESERVED`, `PATHS`, `SUMMARY`, `STAGE_SUMS`다.
- 파일 상태
  - 파일이 이미 생긴 뒤 검증이 실패하면 `<F>_EXISTS=YES`, `<F>_SHA256=<실제 해시>`, `<F>_VERIFIED=FAIL`이다.
  - 이런 파일을 `NOT_WRITTEN`이나 `NOT_COMPUTED`로 덮어 보고하지 않는다.
- 관문이 실패하면 진단 수치는 어떤 키에도 쓰지 않는다. 부분 산출물은 보존한다.

## 18. 재현 관문

- 허용 오차는 없다. 기대값이나 허용 오차를 사후에 바꾸지 않는다.
- RG1: sha256(`run_explore_paths`의 결과 바이트) = EXPECTED_RESULT_SHA256
- RG2a
  - A0와 B0 각각에 대해 `paths_ledger_sha256(paths, T)` = 결과 바이트를 메모리에서 파싱한 `cells.T.ledger_sha256`
  - 결과 바이트는 화면에 쓰지 않는다.
- RG2b: 저장한 `paths.json`을 다시 읽은 바이트로 계산한 `paths_ledger_sha256` = RG2a 값
- RG3: `reproduction_values(paths)`의 각 값 = 부록 A의 문자열

| 대상 | 필드 |
|---|---|
| A0 | `final_equity`(s_n), `max_drawdown`(§9.6 MDD), `counts` |
| B0 | `final_equity`, `max_drawdown`, `counts`, `dust` |
| C0 | `final_equity_c`(s_n), `max_drawdown`, `opex_total`(마지막 점 opex), `status` |
| BH-A | `quantity`, `p0`, `pn`, `p0_time`, `pn_time`, `final_value`(s_n), `fee_total`, `slippage_kappa_total`, `impact_iota_total` |
| BH-B | `quantity`, `final_cash`, `final_value`(s_n), `dust_quantity`, `dust_value`, `fee_total`, `slippage_kappa_total`, `impact_iota_total` |

- 한계
  - 관문 통과는 바이트와 값이 일치한다는 뜻이다. 진단 지표의 정확성이나 독립 검증을 뜻하지 않는다.
  - 지표 정확성의 근거는 §22의 시험(CLAUDE_REPORTED)이다.
  - 부록 A의 기대값은 EXPLORE-1M-01-RUN G8에서 Claude가 옮긴 열람 출력(CLAUDE_REPORTED)이다.

## 19. 감시 실행 (runwatch)

19.1 승인값

PRECHECK와 COMPUTE 각 승인문에 다음 값을 적는다. 아래 값은 가정이며, 측정에 근거한 값이 아니다.

| 값 | 제안 |
|---|---|
| `WATCH_DIR` | `precheck-01` 또는 `compute-01` (WATCH_ROOT의 직속 자식, 미존재) |
| `MAX_SECONDS` | 3600 |
| `START_MIN_AVAILABLE_BYTES` | 4294967296 |
| `ABORT_BELOW_AVAILABLE_BYTES` | 2147483648 |
| `POLL_SECONDS` | 5 |
| `VERIFY_SECONDS` | 30 |

- 측정값은 EXPLORE-1M-01-RUN COMPUTE의 경과 시간 13.808 s(감시 기록) 하나뿐이다. 메모리와 출력 크기는 측정한 적이 없다.
- runwatch 인자 규칙: 시간 값은 양의 정수, 메모리 값은 0 이상의 정수다. 어기면 `ARGUMENT_REJECTED`(29)다.

19.2 WATCH_ROOT 생성

- PRECHECK 승인의 `WATCH_ROOT_CREATE: YES`일 때만 Claude가 `mkdir C:/mltmp/diag-m20-dd-01-watch`를 1회 실행한다(상위 생성 없음).
  - 그 전에 경로가 없는지 확인한다.
- `NO`인데 WATCH_ROOT가 없거나, `YES`인데 이미 있으면 STOP한다.
- WATCH_ROOT 안에는 이 task의 감시 디렉터리만 둔다.

19.3 명령 형식

```text
PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -P -B -m moneylab.runwatch
  --watch-dir <WATCH_DIR> --max-seconds <MAX_SECONDS>
  --start-min-available-bytes <START_MIN_AVAILABLE_BYTES>
  --abort-below-available-bytes <ABORT_BELOW_AVAILABLE_BYTES>
  --poll-seconds <POLL_SECONDS> --verify-seconds <VERIFY_SECONDS>
  --forbid-under <FORBID 각 경로> ...
  -- <PY> -P -B C:/mltmp/diag-m20-dd-01-script/diag_run.py <precheck|compute> <인자...>
```

- 작업 디렉터리는 CODE_ROOT다.
- FORBID 목록
  - INPUT_STAGE, OUT_ROOT, CODE_ROOT, TEST_RUNTMP_BASE, WT
  - `C:/MoneyLab-futval-v8-01-precheck`
  - §5.2 PRESERVED의 모든 원소(D1에서 열거한 것)
- 도구 시간 제한
  - 도구의 전경 실행 한도가 `MAX_SECONDS + VERIFY_SECONDS`보다 충분히 크지 않으면 배경 실행으로 보내고 종료 알림을 기다린다.
  - 진행 상황을 반복 조회하지 않는다.
  - 도구가 감시자를 중단시키면 `--interrupted YES`다.

19.4 분류 (위에서부터 처음 해당하는 하나)

- 감시 디렉터리 항목은 `child_stdout.bin`, `child_stderr.bin`, `watch_state.json`, `watch_final.json` 4개다.
- 감시자는 종료 시 화면에 `RUNWATCH <사유> <코드>` 한 줄을 출력한다.

| 순위 | 분류 | 조건 요약 |
|---|---|---|
| 1 | `TERMINATION_UNCONFIRMED` | 아래 중 하나 |
| 2 | `NOT_STARTED` | 화면 사유 `ARGUMENT_REJECTED`·`START_PATH_REJECTED`·`UNSUPPORTED_PLATFORM`·`JOB_SETUP_FAILED` 중 하나이고 감시 디렉터리가 없음 |
| 3 | `NOT_STARTED` | 화면 사유 `START_REFUSED`·`JOB_SETUP_FAILED`·`CHILD_START_FAILED` 중 하나, 공통 기록 조건, `termination = NOT_APPLICABLE`, `child_pid`·`child_exit_code`가 null |
| 4 | `KILLED_BEFORE_RESUME` | 화면 사유 `ASSIGN_FAILED`·`ASSIGN_UNCONFIRMED` 중 하나, 공통 기록 조건, `termination = VERIFIED` |
| 5 | `SCRIPT_FAILED` | `CHILD_EXIT_NONZERO`, 공통 기록 조건, `VERIFIED`, 자식 종료 코드가 0이 아닌 정수 |
| 6 | `ABORTED` | `ABORT_TIME`·`ABORT_MEMORY`·`ABORT_MONITOR_FAILURE`·`ABORT_STATE_WRITE_FAILURE`·`RESUME_FAILED` 중 하나, 공통 기록 조건, `VERIFIED` |
| 7 | `LEFTOVER` | `COMPLETED_WITH_LEFTOVER`, 공통 기록 조건, `VERIFIED` |
| 8 | `ENTRY_MISMATCH` | 완료 기록 조건이 성립하나 감시 디렉터리 항목이 정확히 4개가 아님 |
| 9 | `OUTPUT_MISMATCH` | 완료 기록·항목 조건이 성립하나 자식 표준출력이 §12.2에 맞지 않거나 `STATUS=OK`가 아니거나 표준오류가 0 B가 아님 |
| 10 | `SUCCESS` | 완료 기록 조건, 항목 4개, 자식 표준출력이 §12.2에 맞고 `STATUS=OK`, 표준오류 0 B |
| 11 | `TERMINATION_UNCONFIRMED` | 순위 1–10 어디에도 맞지 않는 모든 경우 |

- 순위 1의 조건
  - 감시자 중단
  - 종료 코드나 화면 줄이 없거나 형식 오류
  - 화면 코드 ≠ 종료 코드
  - 사유가 코드 이름과 다름
  - 사유가 허용 목록 밖
  - 코드가 50, 40, 70 중 하나
- 공통 기록 조건
  - `watch_final.json`이 `schema = moneylab.runwatch.final/1`인 JSON 객체다.
  - `reason`, `watcher_exit_code`, `child_exit_code`, `child_pid`, `termination`, `elapsed_seconds`가 있다.
  - `watcher_exit_code`와 `reason`이 화면 값과 같다.
- 완료 기록 조건
  - 종료 코드 0, 화면 줄 `RUNWATCH COMPLETED 0`
  - `reason = COMPLETED`, 자식 종료 코드 0, `termination = VERIFIED`
- 분류의 의미
  - `SUCCESS` 외의 모든 분류는 STOP이다.
  - `TERMINATION_UNCONFIRMED` 뒤에는 어떤 감시 실행도 승인 대상으로 올리지 않는다. 진행하려면 사용자의 독립 확인과 ACCEPTED ERRATA가 필요하다.

19.5 `watchcheck`

감시자가 끝나면 Claude가 아래 명령을 직접 1회 실행한다.

```text
PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -P -B
  C:/mltmp/diag-m20-dd-01-script/diag_run.py watchcheck --watch-dir <WATCH_DIR>
  --expect <precheck|compute> --exit-code <정수|ABSENT>
  --screen-reason <사유|ABSENT> --screen-code <정수|ABSENT> --interrupted <YES|NO>
```

- 하는 일
  1. 감시 디렉터리의 존재와 항목을 확인한다.
  2. 감시 기록 4개의 바이트 수와 SHA-256을 계산한다.
  3. `watch_final.json`의 필드를 검증한다.
  4. 자식 표준출력을 §12.2와 `--expect`로 검증한다.
  5. §19.4로 분류한다.
- 출력 키
  - `CLASSIFICATION`, `CLASSIFICATION_RANK`, `SCREEN_REASON`, `WATCH_REASON`, `TERMINATION`
  - `EXIT_CODE`, `SCREEN_CODE`, `WATCHER_EXIT_CODE`, `CHILD_EXIT_CODE`, `CHILD_PID_STATE`, `ELAPSED_SECONDS`, `INTERRUPTED`
  - `WATCH_DIR_STATE`, `WATCH_ENTRIES_OK`, `MISSING_ENTRY_COUNT`, `EXTRA_ENTRY_COUNT`, `EXTRA_ENTRY`(안전 이름 `[A-Za-z0-9._-]{1,100}` 또는 `UNSAFE_NAME`)
  - 감시 기록 4개의 `*_BYTES`, `*_SHA256`
  - `STDOUT_FORMAT`, `STDOUT_ERROR`
  - `STDOUT_FORMAT=OK`일 때만 `CHILD.<KEY>` 줄
- `argv`, `cwd`, 시각, 메모리 값, PID 값, 표준오류 원문은 출력하지 않는다.
- `watchcheck`가 실패하면 STOP하고 다시 실행하지 않는다.
- gate 보고에는 도구가 반환한 종료 코드, 화면 줄, `watchcheck` 인자를 함께 적는다(CLAUDE_REPORTED).

19.6 시도 소비 (COMPUTE)

| 분류 | 소비 |
|---|---|
| `SUCCESS`, `SCRIPT_FAILED`, `ABORTED`(시간 초과 포함), `LEFTOVER`, `ENTRY_MISMATCH`, `OUTPUT_MISMATCH` | 소비 |
| `TERMINATION_UNCONFIRMED` (순위 1·11) | 소비. 이후 감시 실행 금지(§19.4) |
| `NOT_STARTED`, `KILLED_BEFORE_RESUME` | COMPUTE_STAGE가 존재하지 않음을 Claude가 읽기 전용 목록 조회 1회로 확인한 경우에만 미소비. 확인할 수 없거나 stage가 있으면 소비 |

- 장시간 실행: `MAX_SECONDS`에 도달하면 runwatch가 `ABORT_TIME`으로 끝낸다. 소비이며 자동 연장은 없다.
- 강제 종료나 상태 불명확: 소비이며, 재실행하지 않는다.
- PRECHECK에는 소비할 계산 시도가 없다. `SUCCESS`가 아니면 STOP하고 새 승인을 받는다.

## 20. INTEGRITY (읽기 전용)

- stage의 파일 집합이 정확히 `ATTEMPT_RESERVED`, `paths.json`, `summary.json`, `SHA256SUMS.txt`다.
- 해시 대조
  - stage `SHA256SUMS.txt`의 SHA-256 = COMPUTE 보고의 `STAGE_SUMS_SHA256`
  - SUMS의 각 줄 = 각 파일의 SHA-256
  - `paths.json`, `summary.json`, `ATTEMPT_RESERVED`의 SHA-256 = COMPUTE 보고값
  - COMPUTE 보고값은 `watchcheck`의 `CHILD.` 줄에서 옮긴다.
- RG2b와 소스 동일성 재확인
  - `diag_run.py view --integrity-only --run-src-manifest-sha256 <승인값>`으로 1회 수행한다.
  - paths 바이트에서 A0·B0 `paths_ledger_sha256`을 계산해 COMPUTE 보고값과 대조한다. 값은 출력하지 않는다.
  - WT의 SRC_SET 매니페스트를 다시 계산해 승인값과 대조한다(§7.3.2–§7.3.3). 소스 동일성 키를 출력한다.
- `summary.json`의 키 구조가 `SUMMARY_KEY_SCHEMA`와 같다.
- 감시 기록 4개의 바이트 수와 SHA-256이 `watchcheck` 보고값과 같다.
- WATCH_ROOT에는 이 task의 감시 디렉터리만 있다.
- CODE_ROOT의 SUMS가 같다.
- WT의 HEAD는 Ci이고 tracked·untracked 변경이 없다.
  - ignored 변화는 WT/`data/` 아래로 한정된다.
  - 추가 항목은 §15에서 보고한 디렉터리와 OUT_ROOT뿐이다.
- 종결 RUN 경로와 INPUT_STAGE의 SUMS·파일 목록이 PRECHECK 기준과 같다.
- paths와 summary의 내용은 표시하지 않는다.

## 21. SUMMARY_VIEW (1회)

```text
PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -P -B
  C:/mltmp/diag-m20-dd-01-script/diag_run.py view --stage <COMPUTE_STAGE>
  --stage-sums-sha256 <값> --summary-sha256 <값> --paths-sha256 <값> --view-key <키> ...
```

- 표시 전 검증
  - stage SUMS의 해시
  - SUMS 각 줄
  - `summary.json`과 `paths.json`의 해시가 인자와 같음
  - 요약 키 구조 = `SUMMARY_KEY_SCHEMA`
  - 하나라도 다르면 값을 표시하지 않고 `VIEW_STATUS=REFUSED`로 STOP한다.
- `--view-key`
  - `targets.<T>.<키>` 또는 §11의 공통 키 중에서 SUMMARY_VIEW 승인문에 적은 것만 허용한다.
  - 스키마 밖의 키는 거부한다.
- 출력 순서
  - `VIEW_STATUS=OK`, `KEY_SCHEMA=MATCH`
  - `LABELS=<json>`
  - 고정 문구 1·2
  - `INPUT_PREPARED_AT`, `DIAG_EXECUTED_AT`
  - 승인 키마다 `VIEW.<키>=<json>`. 값이 null이면 `null`로 쓴다.
- paths, 원장, 일별 경로, 가격 행은 표시하지 않는다. 열람 후 키를 추가하지 않는다.

## 22. 시험

22.1 `tests/test_explore_1m.py` (단위 시험)

- 기존 관례의 시험 대역을 쓴다: 메모리에서만 만든 `real` 표시 계열 `real_pair`, 실제 `prepare_record`, `direct_permit`.
- `direct_permit`은 합성 단위 시험에서만 쓴다. 실제 데이터 실행에서는 쓰지 않는다.
- 항목
  - (a) 결과 바이트 일치: `run_explore` = `run_explore_paths()[0]`
  - (b) monitor로 셀 엔진이 셀마다 1회만 실행되는지 확인
  - (c) 기존·신규 진입점 각각의 T-P1 거부 사례 전체
  - (d) 원장 해시 결속(1바이트 변경 시 불일치)
  - (e) BH 경로 끝점 = 결과의 `buy_and_hold` 필드
  - (f) 격자 불일치와 daily·account 행 불일치 거부
  - (g) T-I 허용 목록 갱신
  - (h) `reproduction_values`와 결과 필드의 일치

22.2 `tests/test_metrics.py`

- 낙폭 에피소드: 낙폭 없음, 동률 저점, 반복 고점, s_0 고점, IMMEDIATE, RECOVERED, RIGHT_CENSORED
- 노출 분류
  - 내부 체결, 내부 거부 주문, 오른쪽 끝 이벤트
  - DUST_ONLY보다 MIXED가 우선, CASH보다 MIXED가 우선
  - 분류 합계 = n−1
- 비용 창의 k 경계: p = 0과 p = 1, 미회복 시 r = n
- 정밀도 50, float 입력 거부
- `relative_spread` 동작 보존 (§8.3). 기대값은 DIAG_BASE 정의의 식을 시험 안에서 같은 순서로 계산한 float이고, `==`로 비교한다. 근삿값 비교는 쓰지 않는다.
  - None 조합: `(None, None)`, `(None, 0.63)`, `(0.61, None)` → 각각 `None`
  - 정상 입력: `(0.61, 0.63)`의 결과 = `(0.63 - 0.61) / ((0.61 + 0.63) / 2)`. 대소가 바뀐 입력 `(0.63, 0.61)`(음의 spread)도 같은 식으로 확인한다.
  - `mid ≤ 0`: `(0.0, 0.0)`과 `(-1.0, 0.5)` → `None`. 예외가 나지 않는다.
  - 기존 시험 `tests/test_metrics.py:34-36`의 `relative_spread` 단언은 그대로 두고 통과해야 한다.
- `spread`를 포함한 다른 기존 float 함수의 기존 시험은 바꾸지 않는다.

22.3 `test_diag_run.py` (합성 통합 시험)

- 합성 입력 구성
  - EXPLORE-1M-01-RUN `test_explore_1m_run.py`의 `make_pull`과 `layout` 구성을 복사한다. 그 파일은 고정 파일이므로 import하지 않는다.
  - `pull_to_store`와 시험 대역 페이지 클라이언트로 합성 pull을 만든다. 시험 임시 경로 안의 메모리 생성 데이터이며 실제 데이터가 아니다.
  - 정식 export 경로가 요구하는 조건 (정의 근거를 함께 적는다):
    - pull.json의 `provenance`가 `"real"`, market과 요청 범위가 `LOCKED_SPEC`과 같다(`explore_1m.py:470-484`, `:435-443`). 이 표시는 정식 permit 경로를 시험하기 위한 시험 대역이며, 고정 RUN 시험(`test_explore_1m_run.py:151-162`)의 선례와 같다.
    - OUT_ROOT 이름이 `OUT_ROOT_NAME = "explore_1m_01"`이다(`explore_1m.py:71`, `:492-493`). 합성 배치는 `<라운드 basetemp>/…/explore_1m_01/<stage>/bars/<pull_id>/`다.
    - `export_bars`의 out_root는 이름이 `bars`이고 그 parent.parent가 permit의 out_root다(`explore_1m.py:445`).
  - 합성 prepare stage 절차 (고정 RUN 스크립트 `explore_1m_run.py:804-919`와 같은 공개 함수 순서):
    1. `econ_screen_pull_checks`로 checks, `issue_export_permit(approved_pulls, out_root, commit, checks, code_state)`
    2. interval마다 `export_bars(pull_dir, stage/"bars", real_permit=export_permit)`
    3. `bars_manifest.json`을 읽어 `register_exports(export_permit, manifests)`로 load permit
    4. `load_bars(stage/"bars"/<pull_id>, real_permit=load_permit)`
    5. `prepare_record(load_permit, checks, pull_stage(checks), exports, daily, hourly, code_state)` 바이트를 `prepare_record.json`으로 쓰기
    6. 나머지 7개 파일의 SHA256SUMS.txt를 stage 최상위에 쓰기
  - 산출 파일 집합은 §13 D4와 같다. 파일명 근거: `bars_<interval>.jsonl`(`bar_export.py:56-57`), `bars_manifest.json`·`SHA256SUMS.txt`(`bar_export.py:38-39`), `prepare_record.json`·최상위 `SHA256SUMS.txt`(`explore_1m_run.py:49-50`, `:794-801`).
  - 품질 조건 `quality_summary.required_all_pass = true`, `bar_quality.evaluation_period.status = PASS`, `pull_stage.passed = true`가 성립해야 정식 `issue_compute_permit`이 발급된다(`explore_1m.py:701-708`).
  - git은 고정 읽기 대역으로 바꾼다.
- 정식 경로: 정식 `issue_compute_permit` → `load_bars(real_permit)` → `run_explore`와 `run_explore_paths`
- 항목
  - 결과 바이트 일치, 셀별 엔진 1회 실행
  - D1–D8과 C1–C16 각 거부·실패 경로
  - 실패 시 부분 산출물 보존과 §17 보고 상태. `UNKNOWN`, 파일 생성 뒤 검증 실패를 포함한다.
  - §15 생성 규칙과 §5 경로 규칙(reparse point 거부 포함)
  - 예약 표식 스키마와 사용된 시도 검사
  - `SUMMARY_KEY_SCHEMA`, `view`의 거부·표시, `watchcheck` 분류 11행
- 한계: 기존 RUN 시험이 통과한 기록(CLAUDE_REPORTED)은 새 구성의 통과를 보장하지 않는다.

## 23. 검사 명령, 예산, 실패 처리

23.1 라운드 구성 (IMPLEMENTATION 라운드 `RUN-<n>`, CLEAN_COMMIT_E2E `E2E-1`)

라운드마다 새 TEST 디렉터리를 쓰고, 캐시와 산출물은 그 안에만 둔다.

- L0 (환경)
  - Python 버전
  - §7.3.1 import 위치 확인 출력
  - WT의 HEAD·tree·status
  - CLEAN_COMMIT_E2E(`E2E-1`)에서만: `diag_run.py srcpin`을 1회 실행해 다시 계산한 `RUN_SRC_MANIFEST_SHA256`이 COMMIT에서 고정한 값과 같은지 확인한다(§7.3.3). E2E는 WT에서 실행하므로 이 값은 실행 worktree의 값이다. IMPLEMENTATION 라운드에는 Ci가 없으므로 §7.3.2를 적용하지 않는다.
  - pytest, ruff, mypy 버전. `requirements-dev.txt`의 고정 버전과 비교해 보고만 하고, 자동 STOP 사유로 삼지 않는다.
- L1 (저장소 pytest): CWD는 WT, 대상은 저장소 시험 전체, 설정은 WT의 pyproject다.
  - DIAG_BASE의 `pyproject.toml` `[tool.pytest.ini_options]`: `testpaths = ["tests"]`, `pythonpath = ["src"]`, `addopts = "-m 'not network'"`, `markers`(network). `import-mode`는 지정되지 않아 pytest 기본값(prepend)이다.
  - `tests/`에 `__init__.py`가 없다(DIAG_BASE tree). 기본 prepend 모드에서 pytest는 시험 파일이 있는 `tests/`를 `sys.path` 앞에 넣는다. 그래서 `tests/test_explore_1m.py:19`의 `from backtest_helpers import …`가 해석된다. `-P`는 인터프리터가 스크립트·현재 디렉터리를 `sys.path`에 넣는 것만 막으므로 이 동작과 별개다.
  - `pythonpath = ["src"]`는 rootdir(WT) 기준이라 `PYTHONPATH`와 같은 WT/`src`를 가리킨다.
  - `addopts`로 network 표시 시험은 선택 해제된다. 선택 해제 수를 보고하고, 이를 실패로 보지 않는다.
  - 위 import 해석은 pytest 동작에 대한 설명이다. 실제 해석은 L0의 import 위치 확인과 L1 결과로 확인한다.

```text
PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -P -B -m pytest
  -p no:cacheprovider --basetemp=<TEST>/pytest-repo -q -rA
```

- L2 (외부 pytest)

```text
PYTHONPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -P -B -m pytest
  C:/mltmp/diag-m20-dd-01-script/test_diag_run.py --rootdir=C:/mltmp/diag-m20-dd-01-script
  -c C:/mltmp/diag-m20-dd-01-script/pytest.ini -p no:cacheprovider --basetemp=<TEST>/pytest-ext -q -rA
```

- L3 (ruff)

```text
<PY> -m ruff check --no-cache <WT>/src/moneylab/backtest/explore_1m.py <WT>/src/moneylab/analytics/metrics.py
  <WT>/tests/test_explore_1m.py <WT>/tests/test_metrics.py
<PY> -m ruff check --no-cache --isolated --select E4,E7,E9,F
  C:/mltmp/diag-m20-dd-01-script/diag_run.py C:/mltmp/diag-m20-dd-01-script/test_diag_run.py
```

  - 저장소 파일은 WT의 pyproject ruff 설정을 따른다(CWD = WT). DIAG_BASE의 `[tool.ruff.lint]`는 `select = ["E4", "E7", "E9", "F"]` 하나뿐이고, 외부 파일의 `--isolated --select E4,E7,E9,F`와 같은 규칙 집합이다.
  - L3은 ruff 실제 호출 2회다(저장소 파일 1회, 외부 파일 1회). 두 명령을 묶어 1회로 세지 않는다(§23.3).

- L4 (mypy). DIAG_BASE의 `[tool.mypy]`: `files` = `execution`, `pnl`, `scanner`, `sizing`, `taskctl` 패키지, `follow_imports = "silent"`. 주석에 따르면 이 목록은 기준 시점 오류 0인 패키지만 담은 필수 범위이고, 범위 밖 모듈의 자체 오류는 보고하지 않는다(부채). `backtest/explore_1m.py`와 `analytics/metrics.py`는 이 범위 밖이다.
  - L4a (저장소 필수 범위, 파일 인자 없음. CWD = WT):

```text
MYPYPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -B -m mypy
  --config-file C:/MoneyLab-diag-m20-dd-01/pyproject.toml --cache-dir <TEST>/mypy-a
```

  - L4b (변경 파일과 외부 스크립트, 명령줄 파일 인자가 설정의 `files`를 대신한다):

```text
MYPYPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -B -m mypy
  --config-file C:/MoneyLab-diag-m20-dd-01/pyproject.toml --cache-dir <TEST>/mypy-b
  <WT>/src/moneylab/backtest/explore_1m.py <WT>/src/moneylab/analytics/metrics.py
  C:/mltmp/diag-m20-dd-01-script/diag_run.py
```

  - 기준선 (구현 전 별도 검사, §28.3): `metrics.py:88`에 operator 오류 3건이 있고, `explore_1m.py`에서는 오류가 보고되지 않았다.
  - 판정 기준은 L4a와 L4b 모두 종료 코드 0, 오류 0이다. 기준선 오류를 허용 목록, `# type: ignore`, 설정 변경, `cast`로 숨기지 않는다. 기준선 오류는 §8.3의 수정으로만 해소한다.
  - L4b에서 오류가 하나라도 나오면 기준선에 있던 오류인지와 관계없이 라운드 실패로 STOP한다. 사후에 기준을 낮추지 않는다.

- L5 (사후)
  - CODE_ROOT 파일 목록, `__pycache__` 없음
  - WT의 status 변화가 CODE_ALLOWED와 시험 산출물 밖에 없음
  - 라운드 디렉터리 밖에 캐시가 없음
  - WATCH_ROOT와 OUT_ROOT에 변화가 없음
- 판정
  - L1·L2는 종료 코드 0이고, 실패·오류 0, `-rA` 요약에 xfail·skip 사유를 보고한다.
  - L3은 위반 0이다.
  - L4a와 L4b는 각각 종료 코드 0, `Success`, 오류 0이다.
  - 하나라도 어긋나면 라운드 실패다.

23.2 실패 처리와 재개

- 라운드가 실패하면 즉시 STOP하고 보고한다. 자동 수정은 하지 않는다.
- 수정 재개 순서
  1. 사용자의 "IMPLEMENTATION 수정 재개" 승인(FIX 1회 소비)
  2. CODE_ALLOWED와 CODE_ROOT 수정
  3. 새 라운드
- 같은 원인으로 2회 실패(`BUDGET_SAME_FAIL`)하면 IMPLEMENTATION을 종료하고 보고한다. 계속하려면 새 ERRATA가 필요하다.
- CLEAN_COMMIT_E2E가 실패하면 STOP한다. Ci를 고치지 않는다. 수정하려면 새 ERRATA와 새 커밋 예산이 필요하다.

23.3 예산

| 항목 | 상한 |
|---|---|
| pytest 실제 호출 (L1·L2, X3 편차) | IMPLEMENTATION 최대 6회 + CLEAN_COMMIT_E2E 2회 예약 = 최대 8회 |
| IMPLEMENTATION 라운드 | 최대 3 |
| ruff 실제 호출 (L3 명령 2개, 각 1회) | 라운드마다 최대 2, E2E 최대 2 |
| mypy 호출 (L4a, L4b 각 1) | 라운드마다 2, E2E 2 |
| `BUDGET_FIX` (수정 재개 승인) | 2 (최초 작성은 FIX가 아님) |
| `BUDGET_SAME_FAIL` | 2 |
| `BUDGET_TIME_SECONDS` | 14400 |
| C1, Ci | 각 1 |
| `srcpin` | COMMIT 1, CLEAN_COMMIT_E2E 1. 자동 재실행 없음 |
| PRECHECK 감시 실행 | 1 |
| COMPUTE 감시 실행 (시도) | 1, 자동 재시도 없음 |
| `watchcheck` | 감시 실행마다 1 |
| INTEGRITY `view --integrity-only` | 1 |
| SUMMARY_VIEW | 1 |

- 실패하거나 중단된 pytest 호출도 1회로 센다. 최대치는 의무 실행 횟수가 아니다.
- E2E 예약분 2회는 IMPLEMENTATION에서 쓸 수 없다.
- 시간
  - 측정 방법: IMPLEMENTATION부터 CLEAN_COMMIT_E2E까지 gate마다 첫 도구 호출과 마지막 도구 호출의 UTC 시각 차이를 합한다(CLAUDE_REPORTED). 사용자 승인을 기다리는 시간은 넣지 않는다.
  - 한도에 도달하면 즉시 중단하고, 자동 연장이나 예산 복구는 없다.
- 도구 호출 하나가 도구 시간 한도로 중단되면 그 호출은 소비하고 STOP한다.

## 24. Gate (각 gate는 별도 `GATE_AUTHORIZATION: DIAG-M20-DD-01 <GATE> WO@<C1>`)

| 순서 | Gate | 하는 일 | 허용 쓰기 |
|---|---|---|---|
| 1 | WORKSPACE_SETUP | REQUIRED_TREE 확인 → `git worktree add -b codex/diag-m20-dd-01 C:/MoneyLab-diag-m20-dd-01 dce0b864…` → WO를 승인된 문구 그대로 배치 → `git add <WO 경로>` → C1 커밋 → C1과 WO의 SHA-256 보고 | WT 생성, WO, C1 |
| 2 | IMPLEMENTATION | §6.2·§6.5 작성(SUMS 제외), §23 라운드 | CODE_ALLOWED, CODE_ROOT, TEST_RUNTMP_BASE |
| 3 | PRECOMMIT_AUDIT | 읽기 전용 감사: diff 범위, §8 계약(§8.3 예외가 한 줄 범위인지 포함), §9 정의, import 규칙 | 없음 |
| 4 | COMMIT | CODE_ALLOWED만 경로 명시 add → Ci 커밋 → CODE_ROOT `SHA256SUMS.txt` 작성 → `srcpin` 1회(§7.3.3) → Ci, CI_TREE, CODE_SUMS_SHA256, 매니페스트 전체, RUN_SRC_MANIFEST_SHA256 보고 | Ci, CODE_ROOT SUMS |
| 5 | CLEAN_COMMIT_E2E | Ci clean 상태 확인 → `E2E-1` 라운드(L0–L5, L0에 `srcpin` 대조 포함). WT에서 실행하고 별도 checkout을 쓰지 않는다 | TEST_RUNTMP_BASE/`E2E-1` |
| 6 | PRECHECK | WATCH_ROOT 생성(§19.2) → 감시 실행 `precheck` → `watchcheck` | WATCH_ROOT, WATCH_DIR |
| 7 | COMPUTE | 감시 실행 `compute` → `watchcheck` | OUT_ROOT 상위·OUT_ROOT, COMPUTE_STAGE, WATCH_DIR |
| 8 | INTEGRITY | §20 | 없음 |
| 9 | SUMMARY_VIEW | §21 | 없음 |
| 10 | COMPLETE | 채팅 종결 보고 | 없음 |

- 실제 진단 계산(COMPUTE) 전에 CLEAN_COMMIT_E2E와 PRECHECK가 `SUCCESS`여야 한다.
- 이전 gate의 승인은 다음 gate의 승인이 아니다.
- guard, hook, settings의 승인 창은 Gate Authorization이 대신하지 않는다.
  - 이 task에 적용될 규칙은 조사하지 않았다(§28).
  - 실제로 차단되면 우회나 변형 재시도 없이 STOP한다.

## 25. STOP 조건

- 식별값·tree·해시·SUMS 불일치, 계보·diff 규칙 위반, 예상 밖 untracked·tracked·보호 파일 변경
- §5 경로 규칙 위반, reparse point
- §7.3 위반: import 위치 불일치, `SRC_LONE_CR`, `SRC_MISMATCH`, `SRC_SET_MISMATCH`, `RUN_SRC_MANIFEST_SHA256` 불일치
- `GRID_MISMATCH`, `OBS_STATE_MISMATCH`, 노출 분류 합계 불일치
- RG1, RG2a, RG2b, RG3 중 하나라도 실패
- `watchcheck` 분류가 `SUCCESS`가 아님, `watchcheck` 실패
- 시험·ruff·mypy 실패, 예산 초과, 시간 한도 도달
- guard deny, 권한 거절, hook 오류
- 계약 모순, Work Order sha256 불일치

## 26. 보존

- 다음은 지우거나 고치지 않는다.
  - PRESERVED 전체, INPUT_STAGE
  - 이 task의 모든 산출물(실패한 stage 포함), 감시 기록, 시험 라운드 디렉터리, REVIEW
- 정리 명령(`clean`, `reset`, `stash`, `restore`, `checkout`)은 쓰지 않는다.

## 27. 증거 등급과 보고

| 등급 | 해당 값 |
|---|---|
| `GIT_VERIFIABLE` | 커밋, tree, diff |
| `CLAUDE_REPORTED` | Claude가 실행한 시험, 계산, 관문, 감시 분류, 옮긴 값 |
| `INDEPENDENT` | 사용자나 제3자의 재확인만 |

- Claude가 실행한 결과를 `INDEPENDENT`로 표시하지 않는다.
- gate 보고는 채팅으로만 한다.

## 28. 미결

28.1 실행 때 확인 (해당 gate의 STOP 조건)

- DIAG_BASE와 ORIGIN_COMMIT의 tree가 REQUIRED_TREE인지
- 기록의 `code_state.value.commit` 값(D5)
- 격자 일치, daily·account 행 일치
- 합성 통합 시험의 입력이 새 구성에서 품질 조건과 정식 permit 발급을 통과하는지, 그리고 그 실행 시간
- 저장소 전체 pytest의 실행 시간
- 실제 시간·메모리·출력 크기. 추정값은 무결성 기대값으로 쓰지 않는다.
- guard·hook·settings가 이 task의 경로와 명령에 적용되는지. 조사 범위 밖이며, 차단되면 STOP한다.
- `PY`의 도구 버전(pytest, ruff, mypy)과 실제 import 위치(L0). 이번 검토(이 문서의 작성·수정 검토 시점)에서는 인터프리터를 실행하지 않았다. 별도로 승인된 mypy 기준선 검사는 §28.3에 기록돼 있다.
- pytest prepend 모드에서 `tests/` 보조 모듈이 실제로 해석되는지(L1 결과)
- §8.3 수정 뒤 L4b가 실제로 오류 0이 되는지. 기준선은 §28.3에 기록했고, 수정 효과는 IMPLEMENTATION 라운드에서 처음 확인한다.
- 대상 볼륨이 hard link를 지원하는지(§14.1). NTFS는 지원한다.
- WT 작업 파일의 실제 줄바꿈 상태. 기준선 검사에서 기존 실행 worktree의 일부 파일이 CRLF였으므로(§28.3), WT에서도 SRC_SET에 `RAW_IDENTICAL`과 `EOL_ONLY_DIFF`가 섞일 수 있다. IMPLEMENTATION에서 새로 쓴 파일의 줄바꿈은 작성 도구에 따라 정해진다. 어느 쪽이든 §7.3.2 판정과 §7.3.3 고정값으로 다룬다.
- SRC_SET 크기와 `srcpin` 실행 시간

28.2 구현·감사 범위 (사용자 결정 아님)

- `tests/test_explore_1m.py`의 T-I 허용 목록에 승인된 새 이름(`moneylab.analytics.metrics`의 §8.2 함수)만 추가하는 것. PRECOMMIT_AUDIT에서 추가 이름이 이 범위인지 확인한다.
- `analytics/metrics.py`의 기존 float 함수를 바꾸지 않고 Decimal 전용 함수를 별도로 추가하는 것. 예외는 §8.3의 `relative_spread` None 검사 한 줄뿐이다. PRECOMMIT_AUDIT에서 기존 함수 영역의 diff가 그 한 줄뿐인지 확인한다.
- runwatch 자원 한도(§19.1)는 측정값이 아니라 가정이다. 승인문에 값을 적고, 보고에 가정임을 표시한다.

28.3 이번 확인으로 닫은 항목 (근거 위치는 DIAG_BASE `dce0b864…` 기준)

| 항목 | 확인한 정의 | 반영 |
|---|---|---|
| pytest 설정 | `pyproject.toml` `[tool.pytest.ini_options]`, `tests/`에 `__init__.py` 없음, `tests/test_explore_1m.py:19` | §23.1 L1 |
| ruff·mypy 설정 | `pyproject.toml` `[tool.ruff.lint]`, `[tool.mypy]` | §23.1 L3·L4, §23.3 |
| 원자 쓰기 | `storage/atomic.py:61-85`(덮어쓰기·상위 생성), `:111-152`(새 파일 전용) | §7.4, §14.1, §16, §17 |
| `canonical_json` | `explore_1m.py:132-157`과 `atomic.py:32-34`가 다름 | §7.4 |
| `LegCost`와 비용 | `costs.py:4-16`, `:63-74`, `:112-148`, `order_rules.py:8-14`, `:299-308`, `ledger.py:30-51` | §9.7, §9.8 |
| `plan_buy`·`plan_sell` | `order_rules.py:239-335` | §9.9 |
| BH 계산 | `explore_1m.py:1172-1219`, `:194-196` | §8.2, §9.8, §9.9 |
| 합성 prepare | `bar_export.py:38-39`, `:56-57`, `:69-146`, `explore_1m.py:71-72`, `:435-495`, `:678-725`, `explore_1m_run.py:32-50`, `:794-935` | §2, §7.5, §22.3 |
| mypy 기준선 | 아래 기록 | §8.3, §23.1 L4 |

mypy 기준선 기록 (CLAUDE_REPORTED):

- 사용자가 따로 승인한 계약 발행 전 검사이고, 1회 실행했다(2026-12-09T10:32:29Z–10:32:41Z).
- 이 검사는 IMPLEMENTATION의 라운드, L 단계, mypy 예산(§23.3)에 포함하지 않고 별도로 보존한다.
- 대상: 기존 실행 worktree `C:/MoneyLab-explore-1m-01`(HEAD `d78d1f872ec702761ff59a2e8b422851c5af0d19`, tree `7e4f2d655d1e286798be4b23349424301595c959`, tracked·untracked 변경 없음)의 `src/moneylab/backtest/explore_1m.py`, `src/moneylab/analytics/metrics.py`
- 동일성
  - `explore_1m.py`는 작업 파일의 blob이 DIAG_BASE blob과 같았다.
  - `pyproject.toml`과 `metrics.py`는 작업 파일이 CRLF(`core.autocrlf=true`)였고, Git 정규화 뒤의 blob이 DIAG_BASE blob과 같았다. 원바이트 동일성까지 확인한 것은 아니다.
- 명령: CWD `C:/MoneyLab-explore-1m-01`, `MYPYPATH=C:/MoneyLab-explore-1m-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -B -m mypy --config-file C:/MoneyLab-explore-1m-01/pyproject.toml --cache-dir C:/mltmp/diag-m20-dd-01-mypy-baseline <두 파일의 절대 경로>`
- 결과: 종료 코드 1. `metrics.py:88`에 `[operator]` 오류 3건(`"float" and "None"`, `"None" and "float"`, left operand `"None"`)과 note 1건. `explore_1m.py`에서는 오류가 보고되지 않았다.
- 실행 전후 worktree의 HEAD, tree, status, ignored 목록이 같았다.
- 캐시 `C:/mltmp/diag-m20-dd-01-mypy-baseline`은 보존한다. 이 task의 다른 gate에서 쓰거나 지우지 않는다.

28.4 사용자 결정

- 이 문서의 SHA-256·바이트 수에 대한 사용자 수락과 이후 각 gate 승인은 채팅에 별도로 기록한다.

28.5 검토 단계 절차 기록

- v2 작성 중 Claude가 v2 파일 편집 5건을 병렬로 실행했다. 사용자의 순차 실행 지시를 어긴 절차 위반으로 기록을 유지한다. 5건 모두 성공했고, 전체 읽기에서 손상은 발견되지 않았다.
- v2의 ruff 호출 수 표기("한 벌 = 1")는 실제 호출 수와 달랐다. v3에서 실제 호출 2회로 정정했다(§23.1 L3, §23.3).
- v4 작성 중 Claude가 v4 파일 편집 2건(§13 D2, §17)을 병렬로 실행했다. 같은 순차 실행 지시 위반으로 기록한다. 2건 모두 성공했고, 서로 다른 위치를 바꿨다.
- v3의 §7.3은 실행 gate에서 작업 파일 SHA-256 = Ci blob 내용 SHA-256을 요구했다. CRLF 작업 파일에서는 성립하지 않으므로, v4에서 §7.3.2(줄바꿈만 허용하는 대조)와 §7.3.3(실행 worktree 원바이트 고정)으로 바꿨다.

## 부록 A. RG3 기대값 (EXPLORE-1M-01-RUN G8 열람 출력, CLAUDE_REPORTED)

```text
A0.final_equity          19614103.125009972861646597314061908282003719955171
A0.max_drawdown          0.61340031219926936443137042425356126479612389787194
A0.counts                {"cancelled":0,"trades":188,"unfilled":0}
B0.final_equity          19614102.917969574812296824209814109016788519226825
B0.max_drawdown          0.61340030026362300224824087486372445927129658212573
B0.counts                {"cancelled":0,"orders":188,"refused":{},"refused_virtual":0,"trades":188,"unfilled":0}
B0.dust                  {"events":{},"quantity":"0","value":"0"}
C0.status                OK
C0.final_equity_c        19242924.835777793990379015990636026825007697309017
C0.max_drawdown          0.62739285328306038884434608708656012122451742177233
C0.opex_total            371178.08219178082191780821917808219178082191780822
BH-A.quantity            0.078360438610281402295236598019179374312215060525075
BH-A.p0                  12722000.00000000
BH-A.pn                  100005000.00000000
BH-A.p0_time             2018-01-24T01:00:00Z
BH-A.pn_time             2024-03-31T01:00:00Z
BH-A.final_value         7812154.4673187007742493318660587957868259707593146
BH-A.fee_total           22079.334504558147303883037258292721270240528218834
BH-A.slippage_kappa_total 4416.9678316105958182675679924540166640465335639050
BH-A.impact_iota_total   883.39356632211916365351359849080333280930671278101
BH-B.quantity            0.07836043
BH-B.final_cash          7812153.7187960028446239046686157057643107167558681
BH-B.final_value         7812153.7187960028446239046686157057643107167558681
BH-B.dust_quantity       0.00000000
BH-B.dust_value          0.0000000000000000
BH-B.fee_total           22079.332078470613450940238328460735589223208110330
BH-B.slippage_kappa_total 4416.9673462721182709625775465279167500500300180108
BH-B.impact_iota_total   883.39346925442365419251550930558335001000600360216
```

- `counts`와 `dust`는 키 정렬, 공백 없는 JSON으로 비교한다.
- 다른 값은 문자열 그대로 비교한다.
