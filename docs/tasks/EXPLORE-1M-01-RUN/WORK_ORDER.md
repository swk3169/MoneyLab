# EXPLORE-1M-01-RUN Work Order

STATUS: ACCEPTED
CONTRACT_VERSION: v1.2 (docs/tasks/README.md, TEMPLATE.md). 표준 gate 순서 대신 이 계약 §2의 대체 절차를 쓴다.
TASK_ID: EXPLORE-1M-01-RUN
PARENT_TASK: EXPLORE-1M-01 (COMPLETE)
WORKSPACE_SETUP: REQUIRED (계약 전용 worktree, §2·§7 G0a–G0c)
INITIAL_GATE: G0a WORKSPACE_CREATE
ALLOWED_FILES: ∅
R1_STATUS: UNVERIFIED_ACCEPTED (§6.4, 이 RUN 한정)
LABELS: EXPLORATORY / NOT_CONFIRMATORY / COSTS_ASSUMED / FEE_UNCONFIRMED / NOT_LIVE_READY
  (모듈이 붙이는 MARKET_CAPACITY_NOT_VERIFIED, 주문 규칙 라벨, dust 라벨도 함께 유지한다)

## 1. 목적과 비목적

1.1 목적

고정된 계산 코드 `moneylab.backtest.explore_1m`을 승인된 원본 pull 두 개에 한 번 적용한다.

- 준비 기록과 결과 바이트는 무결성을 확인할 수 있는 형태로 저장한다.
- 결과는 별도 승인을 받아 한 번 열람한다.
- 실행은 시간·메모리 한도를 두는 감시자 `moneylab.runwatch` 아래에서 한다(§10).

1.2 비목적

이 task는 아래를 하지 않으며, 결과는 아래 어느 것의 근거도 아니다.

- 수익성 검증, 전략 채택, 사전등록 확증, 실거래 준비
- 계정·주문·지갑·키 연동, 새 데이터 수집, 네트워크 데이터 접근
- 계산 코드, CLI, 기존 소스·시험·설정, 동결 계약·사전등록의 변경
- GOLDEN 변경 제안
- 과거 디렉터리 해시의 계산 방식 조사나 재현(§6.4)

1.3 해석 제한

- 평가 기간은 M20을 선택한 표본과 같다. 따라서 결과는 탐색 기록일 뿐이다.
- 입력의 과거 디렉터리 해시는 검증하지 않고 수락했다(§6.4). 결과는 과거 해시 일치나 완전한 보존을 입증하지 않는다.

## 2. 대체 gate 절차 (이 task 한정)

2.1 채택 범위

이 task에 한해 docs/tasks/README.md의 표준 개발 gate 순서(IMPLEMENTATION 이후 PUSH, PR_CI, MERGE 등) 대신 §7의 G0a–G9를 쓴다.

- 이 채택은 사용자 결정이다. 일반 규칙을 바꾸지 않는다.
- 이 task에서 표준 구현, push, PR, merge가 수행됐다고 표시하지 않는다.

2.2 계약 C1

계약 C1은 별도 계약 branch·worktree에 로컬로만 고정한다.

- 이 task에는 계약 branch의 push, PR, merge가 없다.
- 이 task의 범위로 그런 작업을 하지 않는다.

2.3 승인 단위

- 각 gate는 별도의 사용자 Gate Authorization이 필요하다. 형식은 `GATE_AUTHORIZATION: EXPLORE-1M-01-RUN <GATE> WO@<C1>`과 §7의 gate별 필드다.
- 이전 gate의 승인은 다음 gate의 승인이 아니다.
- guard나 권한 규칙의 승인 창은 Gate Authorization과 별개다. 둘 중 하나가 다른 하나를 대신하지 않는다.

2.4 상위 규칙과의 관계

- 우선순위는 CLAUDE.md의 정의를 따른다.
- 이 계약은 안전·시스템·도구 제약, 저장소 절대 규칙, 동결 계약을 바꾸지 않는다.
- 충돌이 생기면 상위 규칙을 따르고 멈춰서 보고한다.

2.5 도구 상태 조건

- 모든 gate는 직전 도구 호출이 hook 오류 없이 끝난 상태에서만 시작한다.
- 어느 호출에서든 hook 오류(시간 초과, 프로세스 종료 포함)가 나면 STOP한다. 같은 호출을 다시 시도하려면 사용자의 별도 승인이 필요하다.
- guard·hook·settings를 조사하거나 바꾸지 않는다.

## 3. 작업 공간과 고정 식별값

| 이름 | 값 |
|---|---|
| MAIN_REFERENCE | `dce0b8645800d3b287dca7950dae8c8fd2ad9a1c` (EXPLORE-1M-01 merge) |
| EXEC_COMMIT | `d78d1f872ec702761ff59a2e8b422851c5af0d19` |
| EXEC_TREE | `7e4f2d655d1e286798be4b23349424301595c959` |
| EXEC_WORKTREE | `C:/MoneyLab-explore-1m-01` (branch `codex/explore-1m-01`) |
| EXPLORE_1M_SHA256 | `99451692af2f83ed94b2c79e50a055d55af41e605ba153059d3d277776c934b7` (`src/moneylab/backtest/explore_1m.py` 작업 파일 바이트) |
| EXPLORE_1M_BLOB | `fe94072988ac4727b62a1a8a663cc64422081764` |
| GRID_SHA256 | `f04d1f30ed32397e7e5d0230da678db95d92033f72324a325424a63727ee4874` |
| RUNWATCH | `moneylab.runwatch` (EXEC_TREE의 `src/moneylab/runwatch/__init__.py`, `__main__.py`, `watch.py`, `winjob.py`) |
| CONTRACT_BRANCH | `codex/explore-1m-01-run` |
| CONTRACT_WORKTREE | `C:/MoneyLab-explore-1m-01-run-contract` |
| CODE_ROOT | `C:/mltmp/explore-1m-01-run-script` |
| OUT_ROOT | `C:/MoneyLab-explore-1m-01/data/processed/explore_1m_01` |
| TEST_RUNTMP_BASE | `C:/mltmp/explore-1m-01-run` (그 아래에 라운드마다 새 `RUN-<n>`을 만든다) |
| WATCH_ROOT | `C:/mltmp/explore-1m-01-run-watch` (그 아래에 감시 실행마다 새 디렉터리를 둔다, §10) |

3.1 실행 worktree 조건

- EXEC_WORKTREE의 HEAD는 바꾸지 않는다. checkout, reset, commit, stash를 하지 않는다.
- 모든 실행 gate는 다음 세 가지를 확인한다.
  - HEAD = EXEC_COMMIT
  - `tree(HEAD) = tree(MAIN_REFERENCE) = EXEC_TREE`
  - `code_state_problems`가 빈 목록
- 준비 기록의 `code_state.commit`은 EXEC_COMMIT이다. 이것이 MAIN_REFERENCE와 tree가 같다는 사실은 gate 보고에 따로 적는다.

3.2 계약 작업 공간

- CONTRACT_WORKTREE는 G0a에서 MAIN_REFERENCE를 base로 새로 만든다.
- C1은 이 worktree에만 생기므로 EXEC_COMMIT과 EXEC_TREE에 영향을 주지 않는다.

## 4. 경로 허용 목록 (역할별)

| 역할 | 경로 | 허용 동작 |
|---|---|---|
| INPUT_DAY | `C:/MoneyLab-futval-v8-01-precheck/data/raw/upbit/candles_v06/day_KRW-BTC_20261119T190841411418Z` | 읽기만 |
| INPUT_HOUR | `C:/MoneyLab-futval-v8-01-precheck/data/raw/upbit/candles_v06/hour_KRW-BTC_20261120T120317568468Z` | 읽기만 |
| OUT | OUT_ROOT 바로 아래의 새 stage 디렉터리(`prepare-<STAMP>`, `compute-<STAMP>`) | G5·G6에서 승인된 stage만 새로 만들고 그 안에만 쓴다. OUT_ROOT와 그 상위 생성은 §12.3 |
| CODE | CODE_ROOT | G1에서만 쓰기. G3에서는 `SHA256SUMS.txt` 작성만. 실행 gate에서는 읽기만 |
| TEST | `TEST_RUNTMP_BASE/RUN-<n>` (해당 라운드 하나) | 시험 산출물·캐시 쓰기 |
| WATCH | WATCH_ROOT 바로 아래의 새 감시 디렉터리(`precheck-<STAMP>`, `prepare-<STAMP>`, `compute-<STAMP>`) | runwatch가 만들고 §5.4의 감시 기록만 쓴다. WATCH_ROOT 생성은 §10.2 |
| EXEC_GIT | EXEC_WORKTREE | git 읽기 명령만 (§9.5) |
| CONTRACT | CONTRACT_WORKTREE | G0a·G0c만 (§7) |

4.1 경로 관계 규칙

- 비교 방법
  - 경로는 `resolve()`한 절대 경로에 `os.path.normcase`를 적용한 뒤 경로 구성요소 단위로 비교한다. 문자열 접두어 비교는 쓰지 않는다.
  - "겹침"은 두 경로가 같거나 한쪽이 다른 쪽의 조상인 경우다.
- PRESERVED 집합
  - `C:/MoneyLab-futval-v8-01-precheck/data`
  - `C:/MoneyLab/data` (있을 때)
  - EXEC_WORKTREE의 `data/raw`
  - `C:/mltmp/order-constraint-01*`에 해당하는 각 디렉터리 (G4에서 이름을 열거해 고정한다)
  - `C:/mltmp/explore-1m-01-review`, `C:/mltmp/explore-1m-01-run-review`
  - TEST_RUNTMP_BASE의 기존 `LC-*` 디렉터리
- 규칙
  - P1. INPUT_DAY와 INPUT_HOUR는 서로 겹치지 않는다.
  - P2 (허용 예외). INPUT 두 경로는 PRESERVED 원소 안(`precheck/data/raw/...`)에 있을 수 있다. 이 예외는 승인된 두 경로를 읽기 전용으로 쓸 때만 적용된다.
  - P3. OUT_ROOT는 INPUT 두 경로, PRESERVED의 각 원소, 위치와 관계없는 모든 `data/raw` 경로, CODE_ROOT, TEST_RUNTMP_BASE, WATCH_ROOT와 겹치지 않는다. stage는 OUT_ROOT의 직속 자식이다.
  - P4. CODE_ROOT, 해당 TEST 라운드 디렉터리, WATCH_ROOT는 서로 겹치지 않는다. 또한 INPUT, OUT_ROOT, PRESERVED의 어느 원소와도 겹치지 않는다. 감시 디렉터리는 WATCH_ROOT의 직속 자식이다.
  - P5. TEST_RUNTMP_BASE는 PRESERVED의 `LC-*`를 포함한다. 쓰기 대상인 새 `RUN-<n>`은 그것들과 겹치지 않아야 한다.
  - P6. 각 역할 경로와 그 조상(드라이브 루트까지), INPUT 디렉터리 안의 모든 항목은 reparse point(junction, symlink)가 아니다.
  - P7. `C:/`나 둘 이상의 역할을 덮는 상위 경로를 허용 기준으로 쓰지 않는다.
- 검사 위치
  - 외부 스크립트는 `prepare`·`compute`·`precheck` 하위 명령의 시작에서 P1–P7을 검사한다. 감시 디렉터리 경로도 인자로 받아 함께 검사한다.
  - runwatch는 자체적으로 감시 디렉터리의 비존재, 조상 reparse point, `--forbid-under`와의 겹침만 검사한다(소스 확인). 그 밖의 관계는 외부 스크립트와 §10.3의 `--forbid-under` 목록이 맡는다.
- 합성 시험 배치
  - INPUT: `tmp_path/preserved/raw/<pull>` (PRESERVED 안 예외를 재현)
  - OUT: `tmp_path/out/explore_1m_01`
  - CODE: `tmp_path/code`
  - TEST: `tmp_path/test`
  - WATCH: `tmp_path/watch`
  - P1–P7 위반을 하나씩 만드는 거부 사례를 T-RUN-PATH에 둔다.

## 5. 파일 범위, 산출물, 열람 권한

5.1 ALLOWED_FILES = ∅

이 task는 저장소의 tracked 파일을 구현하거나 수정하지 않는다.

5.2 계약 파일 예외 (G0b·G0c에서만)

대상은 CONTRACT_WORKTREE의 `docs/tasks/EXPLORE-1M-01-RUN/WORK_ORDER.md`다.

- G0b: 사용자가 수락 메시지의 SHA-256·바이트 수와 같은 파일을 직접 최초 배치한다.
- G0c: Claude가 그 경로 하나만 stage하고 C1을 1회 만든다.

이 예외는 README §WORKSPACE_SETUP의 동작이며 ALLOWED_FILES 항목이 아니다. 따라서 ALLOWED_FILES ∩ PROTECTED_FILES = ∅이다. C1 이후 이 파일은 PROTECTED이고, 바꾸는 방법은 ACCEPTED ERRATA뿐이다.

5.3 PROTECTED_FILES

- `docs/tasks/EXPLORE-1M-01-RUN/**` (C1 이후), `docs/tasks/EXPLORE-1M-01/**`
- `src/**`, `tests/**`, `configs/**`, `pyproject.toml`, `requirements*.txt`
- `.claude/**`, `.github/**`, `.gitignore`, `CLAUDE.md`, `docs/agent_workflow.md`
- 사전등록 문서와 연구 설정
- INPUT_DAY, INPUT_HOUR, 그리고 `data/raw/**` 전체
- precheck worktree의 `data/processed/**`
- 기존 연구 출력과 GOLDEN 근거

5.4 실행 산출물 (이 계약이 쓰기를 허용하는 파일, 그 외 없음)

| 분류 | 산출물 | 위치 | 쓰는 주체 |
|---|---|---|---|
| 준비 산출물 | `bars_<iv>.jsonl`, `bars_manifest.json`, `SHA256SUMS.txt` | `<prepare stage>/bars/<pull_id>/` | `export_bars` |
| 준비 산출물 | `prepare_record.json`, `SHA256SUMS.txt` | `<prepare stage>/` | 외부 스크립트 (§12) |
| 계산 산출물 | `ATTEMPT_RESERVED`, `result.json`, `SHA256SUMS.txt` | `<compute stage>/` | 외부 스크립트 (§13) |
| 오류 기록 | `error.txt` | 이번 프로세스가 만든 stage(`owned_stage`) 안 | 외부 스크립트 (§12.4, §13.4) |
| 감시 기록 | `child_stdout.bin`, `child_stderr.bin`, `watch_state.json`, `watch_final.json` | 감시 디렉터리 | runwatch (§10.4) |
| 코드 | 외부 코드 3개 + `SHA256SUMS.txt` | CODE_ROOT | Claude (§9.1, §16) |
| 시험 산출물 | 시험 산출물·캐시 | TEST 라운드 디렉터리 | 시험 |
| 디렉터리 | OUT_ROOT와 없을 때의 `data`, `data/processed` | EXEC_WORKTREE | 외부 스크립트 (§12.3, 승인 시) |
| 디렉터리 | WATCH_ROOT | `C:/mltmp` | Claude `mkdir` 1회 (§10.2, 승인 시) |

- 위 표 밖의 파일을 만들지 않는다.
- 그런데도 stage나 감시 디렉터리에 표 밖의 항목(숨김 임시 디렉터리, 원자적 쓰기의 임시 파일 포함)이 남으면:
  - 삭제·이동·수정하지 않고 보존한다.
  - 성공 산출물 허용 집합 밖의 항목이므로 그 실행은 성공이 아니며 STOP으로 분류한다(§10.4, §12.5, §13.6, §20).
  - 이름은 §10.6의 안전 이름 규칙으로만 보고한다.
- B단계 실패처럼 이미 실패한 실행의 부분 산출물도 같은 방식으로 보존한다.
- gate 보고와 요약은 채팅에만 둔다. 파일로 남기지 않는다.

5.5 보존·해시·열람 권한

| 분류 | 보존 | 해시 고정 | Claude의 열람 |
|---|---|---|---|
| 계산 결과 `result.json` | 영구 보존 | COMPUTE SUMS, `RESULT_SHA256` 승인 고정 | G8에서 `view` 하위 명령으로 `VIEW_KEYS` 값만. 그 밖에는 열지 않는다 |
| 준비 산출물 | 영구 보존 | PREPARE SUMS, `PREPARE_SUMS_SHA256` 승인 고정 | 직접 열지 않는다. 스크립트가 §9.8 허용 키로만 보고한다 |
| `ATTEMPT_RESERVED` | 영구 보존 | COMPUTE SUMS | 존재 여부만 확인한다 |
| `error.txt` | 영구 보존 | SUMS에 넣지 않는다. 크기·SHA-256을 보고한다 | 별도 승인 전에는 열지 않는다 |
| `child_stdout.bin` | 영구 보존 | 크기·SHA-256을 보고한다 | `watchcheck`가 형식을 검증한 뒤 허용 키 줄만 표시한다(§10.6). 원문 열람은 별도 승인 |
| `child_stderr.bin` | 영구 보존 | 크기·SHA-256을 보고한다 | 별도 승인 전에는 열지 않는다 |
| `watch_final.json` | 영구 보존 | 크기·SHA-256을 보고한다 | `watchcheck`가 §10.6의 필드만 표시한다 |
| `watch_state.json` | 영구 보존 | 크기·SHA-256을 보고한다 | 별도 승인 전에는 열지 않는다 |

5.6 우회 금지

외부 스크립트는 직접 실행했다면 guard가 deny할 행위를 하지 않는다(docs/agent_workflow.md §3.5). 구체적으로:

- git 상태를 바꾸는 명령
- raw·보호 경로에 쓰기
- 네트워크·소켓 사용
- 환경변수 중 비밀값 읽기
- §9.5 밖의 프로세스 실행

## 6. 입력과 무결성 한계

6.1 승인 후보

| interval | pull_id | pull.json SHA-256 | 파일 수 |
|---|---|---|---|
| day | `day_KRW-BTC_20261119T190841411418Z` | `ec8c774506f9b6969eff8f3aa0e889d999c61f2dda5330073c4bbc06ee229a26` | 27 |
| hour | `hour_KRW-BTC_20261120T120317568468Z` | `b938f2b6bec6e11c83d4ea9b3e819269574a49b9c749aa122861217df1ecc162` | 575 |

- 이 값은 G4·G5 Gate Authorization에서 다시 명시해야 승인값이 된다.
- 측정값은 CLAUDE_REPORTED이고, 기록값(ECON-SCREEN-V06-03-RUN 계약)은 GIT_VERIFIABLE이다. 둘은 일치한다.

6.2 정확한 파일 목록 (부록 A)

pull 디렉터리 안의 모든 항목이 부록 A 목록과 정확히 같아야 한다. 추가 항목이나 누락이 있으면 STOP이다.

6.3 생략하지 않는 검사

R-1을 수락해도 아래 검사는 그대로 수행한다.

| 검사 | 범위 | 수행 위치 |
|---|---|---|
| 정확한 파일 목록 | 부록 A | G4 A4, G5 A4·B8, G6 C4, G7 |
| 승인 `pull.json` SHA-256 | §6.1 | G4 A4, G5 A4·B8, G6 C4, G7 |
| `verify_candle_pull` | 페이지 바이트 SHA-256(파일 = pull.json 기록 = meta 기록), `pages/` 파일 집합, meta의 index·file·params·status·bytes, 재생 보고서 = 저장 보고서 | G4 A6, G5 A6 (`econ_screen_pull_checks` 경유) |

`*.meta.json`의 바이트 전체는 어느 승인 해시로도 고정되어 있지 않다.

6.4 R-1 디렉터리 해시: UNVERIFIED_ACCEPTED (이 RUN 한정)

- 기록값: day `93771f84d66b375e7e779124c46b4e62a7932d976fbfcc67b67551db5893dae8`, hour `de2392008754f63a241f8387e8357fe766716a1cdd3496fc597cb069919e7047`.
- 확인된 사실(merge `dce0b86`, CLAUDE_REPORTED):
  - `docs/incidents/20261119-econ-screen-v06-01-hour-timestamp-null.md` 76행에 day 기록값이 같은 값으로 있다.
  - 그 문서의 계산 방식 설명은 "파일 해시 목록 다이제스트"뿐이다. 명령, 대상 파일 집합, 정렬, 구분자, 인코딩은 적혀 있지 않다.
  - hour 기록값은 그 문서에 없다. 그 문서의 hour 항목은 다른 pull이다.
- 결정: 계산 방식은 미확인으로 유지하고, 이 탐색 RUN에 한해 검증 없이 수락한다.
  - 이 수락은 과거 해시 일치나 완전한 보존을 입증하지 않는다. 다른 task나 과거 기록에 소급하지 않는다.
  - `dirhash` 구현과 과거 기록 추가 조회는 이 task 범위가 아니다.
  - 다른 해시로 기록값을 대체하지 않는다.
- 한계 문구 (PREPARE 보고, COMPUTE 보고, RESULT_VIEW, COMPLETE에 그대로 적는다):
  "디렉터리 해시 미검증(UNVERIFIED_ACCEPTED, 이 RUN 한정). 근거는 정확한 파일 목록, 승인 `pull.json` SHA-256, `verify_candle_pull` 페이지 해시와 재생 일치. meta 파일 전체의 과거 바이트 불변은 미검증."

## 7. Gate

| Gate | 최대 범위 | 쓰기 | 승인 필드 |
|---|---|---|---|
| G0a WORKSPACE_CREATE | 원격 main 읽기 1회(`git ls-remote origin refs/heads/main`). 값이 MAIN_REFERENCE와 같으면 `git -C C:/MoneyLab-explore-1m-01 worktree add -b codex/explore-1m-01-run C:/MoneyLab-explore-1m-01-run-contract dce0b8645800d3b287dca7950dae8c8fd2ad9a1c` 1회 | CONTRACT_WORKTREE 생성 | `REMOTE_MAIN_READ: YES`, `CONTRACT_BRANCH`, `CONTRACT_WORKTREE` |
| G0b CONTRACT_PLACEMENT | 사용자가 §5.2 파일을 직접 배치. Claude는 파일을 쓰지 않는다 | 사용자 | — |
| G0c CONTRACT_FREEZE | 파일 SHA-256·바이트 수·LF·끝 개행 대조. status가 그 untracked 파일 1개뿐인지 확인. `git add -- docs/tasks/EXPLORE-1M-01-RUN/WORK_ORDER.md`, C1 1회(메시지 `docs(task): add EXPLORE-1M-01-RUN work order` + 저장소 규정 attribution). push 없음 | C1 | `WO_SHA256`, `WO_BYTES` |
| G1 SCRIPT_IMPL | §9 외부 코드 작성. §15의 LC 라운드 | CODE_ROOT, TEST 라운드 | `IA`, `LC`, `RUNTMP` |
| G2 SCRIPT_AUDIT | 외부 코드 전문 정적 검토 보고. `RESULT_KEY_SCHEMA`를 이름만 보고(§17.1). 수정 없음 | 없음 | 파일별 SHA-256 |
| G3 SCRIPT_FREEZE | §16 | CODE_ROOT의 `SHA256SUMS.txt`, 새 TEST 라운드 | 파일별 SHA-256, `RUNTMP` |
| G4 PRECHECK | §11 1회 | WATCH_ROOT(승인 시), 감시 디렉터리 1개 | §11.1 값, `WATCH_ROOT_CREATE: YES/NO`, §10.1 감시 값 |
| G5 PREPARE | §12 1회 | OUT의 승인된 prepare stage(조건부로 OUT_ROOT와 상위), 감시 디렉터리 1개 | §12.1 값, `PREPARE_STAGE`, `OUT_ROOT_CREATE: YES/NO`, §10.1 감시 값 |
| G6 COMPUTE | §13 시도 1회 | OUT의 승인된 compute stage, 감시 디렉터리 1개 | §13.1 값, `COMPUTE_STAGE`, `ATTEMPT_ID`, §10.1 감시 값 |
| G7 INTEGRITY | §14 읽기 전용 | 없음 | 결과·SUMS·감시 기록 SHA-256 |
| G8 RESULT_VIEW | §17 1회 | 없음 | `RESULT_SHA256`, `COMPUTE_SUMS_SHA256`, `VIEW_KEYS` |
| G9 COMPLETE | §18 | 없음 | — |

모든 호출은 하나씩 순서대로 보낸다. pipe, 명령 연결, 병렬 호출을 쓰지 않는다.

## 8. 인터프리터와 import

8.1 인터프리터

- 인터프리터는 `C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe`(이하 `PY`)이다.
  - 이것은 사용자 결정이며, CLAUDE.md의 환경 기본값을 이 task에 한해 따로 지정하는 것이다(EXPLORE-1M-01 ERRATA-001 E1 선례).
  - 설치, venv 수정, 버전 변경은 금지한다.
- 감시자 프로세스와 그 자식(외부 스크립트) 모두 `PY`를 쓴다. 자식 명령의 첫 인자는 `PY`의 절대 경로다(runwatch는 PATH를 찾지 않는다, 소스 확인).

8.2 프로세스 한정 import 경로

- 환경변수: `PYTHONPATH=C:/MoneyLab-explore-1m-01/src`, `PYTHONDONTWRITEBYTECODE=1`. 감시자를 실행하는 명령 한 건에만 지정한다.
- runwatch는 자식에게 별도 환경을 주지 않으므로, 자식은 감시자의 환경을 그대로 받는다(소스 확인).
- 플래그: 감시자와 자식 모두 `-P -B`. `-I`는 `PYTHONPATH`를 무시하므로 쓰지 않는다.
- 다른 프로세스나 사용자 환경은 바꾸지 않는다.

8.3 import 확인

외부 스크립트는 모든 하위 명령의 시작에서 아래를 확인하고, 하나라도 어기면 거부한다. 시험 라운드의 LC0도 같은 확인을 출력한다.

- `moneylab.__file__`이 `C:/MoneyLab-explore-1m-01/src/moneylab/__init__.py`이다.
- `explore_1m`, `econ_screen`, `bars_io`, `code_state`, `bar_export`, `runwatch.__main__`, `runwatch.watch`, `runwatch.winjob`의 `__file__`이 모두 같은 `src` 아래에 있다.
- `explore_1m.py` 파일 SHA-256이 EXPLORE_1M_SHA256과 같다.

8.4 감시자 import 위치의 한계

- 감시자 프로세스 자신의 import 위치는 직접 관측하지 않는다.
- 근거는 자식과 같은 `PY`, 같은 플래그, 같은 `PYTHONPATH`, 같은 작업 디렉터리를 쓴다는 것과, 자식의 §8.3 확인 결과다. 이 추론은 보고에 한계로 적는다.

## 9. 외부 스크립트 명세

9.1 파일

CODE_ROOT에는 아래 파일만 둔다.

- `explore_1m_run.py`
- `test_explore_1m_run.py`
- `pytest.ini` (`[pytest]` 한 줄. addopts 없음)
- `SHA256SUMS.txt` (G3)

9.2 `explore_1m_run.py`의 import

- 허용:
  - `moneylab.backtest.explore_1m`의 공개 이름
  - `moneylab.backtest.econ_screen`의 `LOCKED_SPEC`, `pull_stage`
  - `moneylab.backtest.bars_io.load_bars`
  - `moneylab.backtest.code_state`의 `classify_worktree`, `parse_porcelain_z`, `code_state_problems`
  - `moneylab.providers.upbit.bar_export`의 `export_bars`, `econ_screen_pull_checks`
  - `moneylab.storage.atomic`의 `atomic_write_bytes`, `sha256_file`
  - `moneylab.runwatch.__main__`, `moneylab.runwatch.watch`, `moneylab.runwatch.winjob`는 §8.3의 위치 확인을 위해서만 import한다. 그 함수는 호출하지 않는다.
  - 표준 라이브러리 중 `socket`, `urllib`, `http`, `ctypes`를 뺀 것
- 금지:
  - `moneylab.providers.polymarket`
  - `moneylab.core.http`, `candle_http_client`, `UpbitCandleClient`, `requests`, `urllib`, `http`, `socket`, `ctypes`
  - `explore_1m`의 private 이름(`_`로 시작하는 것)
- 판정은 이 파일의 직접 import만 대상으로 한다. 허용 모듈이 내부에서 import하는 모듈(예: `bar_export` → `candles` → `core.http`)은 금지 대상이 아니다. 그 경로의 네트워크 부재는 §23 R-6의 소스 확인에 근거한다.

9.3 `test_explore_1m_run.py`의 import

- 허용:
  - `explore_1m_run` (시험 대상)
  - 9.2의 허용 목록
  - `moneylab.providers.upbit.candle_store`의 `pull_to_store` (합성 pull 생성)
  - 표준 라이브러리 전체(`socket` 차단, `subprocess`로 감시자 실행, `ctypes`로 프로세스 생존 확인 포함)
  - `pytest`
- 금지:
  - `moneylab.providers.polymarket`, `moneylab.core.http`, `candle_http_client`, `UpbitCandleClient`, `requests`
  - 저장소 `tests/` 아래의 모듈과 conftest
- 시험의 `subprocess` 사용은 `PY`로 `moneylab.runwatch`와 `tmp_path` 안의 시험 대역 스크립트를 실행하는 것에 한정한다.

9.4 하는 일과 하지 않는 일

- 하는 일:
  - §4.1 경로 검사
  - §8.3 import 확인
  - §9.5 git 읽기
  - §11–§13의 공개 함수 호출을 정해진 순서로 수행
  - 반환 바이트의 atomic 저장과 해시
  - 감시 기록 검증(`watchcheck`)과 결과 열람(`view`)
- 하지 않는 일:
  - permit 판정, 품질 판정, 재무 계산 로직
  - bar 값의 읽기·출력
  - 재계산·재시도 경로를 두는 것
  - 시각을 산출물 내용에 넣는 것. stage와 감시 디렉터리 이름의 STAMP는 승인문이 준다.
  - 이번 프로세스가 만들지 않은 디렉터리에 쓰는 것

9.5 git 읽기

다음 명령만 `subprocess`로 실행한다. 대상은 EXEC_WORKTREE다.

- `git -C <EXEC_WORKTREE> rev-parse HEAD`
- `git -C <EXEC_WORKTREE> rev-parse <EXEC_COMMIT>^{tree}`
- `git -C <EXEC_WORKTREE> rev-parse <MAIN_REFERENCE>^{tree}`
- `git -C <EXEC_WORKTREE> status --porcelain=v1 -z --untracked-files=all`
- `git -C <EXEC_WORKTREE> check-ignore -q -- <OUT_ROOT 상대 경로>`

시험에서는 이 호출을 주입 가능한 읽기 함수로 바꾼다. 그 대역은 고정된 출력을 돌려준다.

9.6 하위 명령과 인자

- 실제 경로와 승인값은 명령행 인자로만 받는다. 기본값이 없다.
- 하위 명령:

| 하위 명령 | 실행 방식 | 내용 |
|---|---|---|
| `precheck` | runwatch 아래 (§10) | §11 |
| `prepare` | runwatch 아래 (§10) | §12 |
| `compute` | runwatch 아래 (§10) | §13 |
| `watchcheck` | `PY`로 직접 실행 | 감시 디렉터리 하나를 읽기만 하고 §10.6을 수행한다. 쓰기 없음 |
| `view` | `PY`로 직접 실행 | §17.3. 쓰기 없음 |

- `precheck`·`prepare`·`compute`는 감시 디렉터리 경로를 인자로 받아 §4.1 검사에만 쓴다. 그 디렉터리에 쓰지 않는다.

9.7 자식 표준출력 형식 (`precheck`·`prepare`·`compute`)

- ASCII, 줄바꿈은 LF만, 파일 끝은 LF 1개, 빈 줄 없음, 크기 16384 B 이하.
- 각 줄은 `KEY=VALUE`이다. 키는 §9.8 목록에 있어야 하고 한 번씩만 나온다. 값은 키별 형식과 전체가 일치해야 한다.
- 성공(`STATUS=OK`)이면 표준오류는 0 B여야 한다.
- 예외 메시지 본문, 경로, bar 값, 가격·수익률 값은 출력하지 않는다.

값 형식:

| 이름 | 정규식 (전체 일치) |
|---|---|
| HEX64 | `[0-9a-f]{64}` |
| INT | `0\|[1-9][0-9]{0,11}` |
| BOOL | `true\|false` |
| DATE | `[0-9]{4}-[0-9]{2}-[0-9]{2}` |
| CODE | `[A-Z][A-Z0-9_]{0,47}` |
| STEP | `A[1-9]\|A10\|B[1-8]\|C[1-9]\|C1[0-4]` |
| CLASS | `[A-Za-z_][A-Za-z0-9_.]{0,99}` |

9.8 허용 키

| 키 | 형식 | 출력 조건 |
|---|---|---|
| `SUBCOMMAND` | `precheck\|prepare\|compute` | 항상 |
| `STATUS` | `OK\|FAILED` | 항상 |
| `R1_STATUS` | `UNVERIFIED_ACCEPTED` | 항상 |
| `FAILED_STEP` | STEP | FAILED |
| `REASON_CODE` | CODE | FAILED |
| `EXCEPTION_CLASS` | CLASS 또는 `NONE` | FAILED |
| `OWNED_STAGE` | `YES\|NO` | prepare·compute |
| `OUT_ROOT_CREATED` | `YES\|NO` | prepare |
| `OUT_PARENTS_CREATED` | `NONE\|PROCESSED\|DATA_AND_PROCESSED` | prepare |
| `ERROR_FILE` | `WRITTEN\|NOT_WRITTEN\|WRITE_FAILED` | prepare·compute의 FAILED |
| `ERROR_FILE_BYTES`, `ERROR_FILE_SHA256` | INT, HEX64 | `ERROR_FILE=WRITTEN` |
| `PULL_VERIFY_OK_DAY`, `PULL_VERIFY_OK_HOUR` | BOOL | precheck·prepare의 A6 이후 |
| `PULL_STAGE_PASSED` | BOOL | precheck·prepare의 A7 이후 |
| `OUT_ROOT_STATE` | `PRESENT\|ABSENT` | precheck·prepare의 A5 이후 |
| `OUT_ROOT_ENTRY_COUNT` | INT | `OUT_ROOT_STATE=PRESENT` |
| `OUT_ROOT_ENTRIES_TASK_ONLY` | BOOL (모든 항목이 이름 `prepare-*`·`compute-*`인 디렉터리이면 `true`) | `OUT_ROOT_STATE=PRESENT` |
| `PREPARE_RECORD_SHA256`, `PREPARE_SUMS_SHA256` | HEX64 | prepare OK |
| `BARS_SHA256_DAY`, `BARS_SHA256_HOUR` | HEX64 | prepare OK |
| `BARS_COUNT_DAY`, `BARS_COUNT_HOUR` | INT | prepare OK |
| `REQUIRED_ALL_PASS` | BOOL | prepare OK |
| `EVALUATION_PERIOD_STATUS` | CODE | prepare OK |
| `D0`, `F`, `E` | DATE | prepare OK |
| `TIMESTAMP_NULL_COUNT` | INT 또는 `NOT_IN_RECORD` | prepare OK (U-9) |
| `ATTEMPT_RESERVED` | `YES\|NO` | compute |
| `RESULT_FILE` | `result.json` | compute OK |
| `RESULT_BYTES` | INT | compute OK |
| `RESULT_SHA256`, `COMPUTE_SUMS_SHA256` | HEX64 | compute OK |

## 10. 감시 실행 (runwatch)

10.1 실행 승인 값

G4·G5·G6 각 승인문에 아래 값을 적는다. 이 계약은 측정에 근거한 값을 두지 않으며, 사용자가 승인 전에 정한다.

- `WATCH_DIR`: `WATCH_ROOT/<precheck|prepare|compute>-<STAMP>`. 아직 없어야 한다.
- `MAX_SECONDS`
- `START_MIN_AVAILABLE_BYTES`, `ABORT_BELOW_AVAILABLE_BYTES` (앞의 값 ≥ 뒤의 값)
- `POLL_SECONDS`, `VERIFY_SECONDS`

runwatch의 인자 규칙(소스 확인): 시간 값 세 개는 양의 정수, 메모리 값 두 개는 0 이상의 정수다. 어기면 `ARGUMENT_REJECTED`(29)이고 아무것도 만들지 않는다.

10.2 WATCH_ROOT 생성

- runwatch는 감시 디렉터리를 `os.mkdir`로 만들므로 WATCH_ROOT가 미리 있어야 한다(소스 확인).
- G4 승인의 `WATCH_ROOT_CREATE: YES`일 때만 Claude가 `mkdir C:/mltmp/explore-1m-01-run-watch` 1회(상위 생성 옵션 없음)로 만든다. 그 전에 그 경로가 없는지 확인한다.
- `NO`인데 WATCH_ROOT가 없거나, `YES`인데 이미 있으면 STOP한다.
- WATCH_ROOT 안에는 이 task의 감시 디렉터리만 둔다. 다른 항목이 있으면 STOP한다.

10.3 명령 형식

감시자를 실행하는 명령은 아래 한 건이다. 각 `<...>`는 승인값으로 바꾼다.

```text
PYTHONPATH=C:/MoneyLab-explore-1m-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -P -B -m moneylab.runwatch
  --watch-dir <WATCH_DIR> --max-seconds <MAX_SECONDS>
  --start-min-available-bytes <START_MIN_AVAILABLE_BYTES>
  --abort-below-available-bytes <ABORT_BELOW_AVAILABLE_BYTES>
  --poll-seconds <POLL_SECONDS> --verify-seconds <VERIFY_SECONDS>
  --forbid-under <각 FORBID 경로> ...
  -- <PY> -P -B C:/mltmp/explore-1m-01-run-script/explore_1m_run.py <하위 명령> <인자...>
```

- `--forbid-under` 목록: INPUT_DAY, INPUT_HOUR, OUT_ROOT, CODE_ROOT, TEST_RUNTMP_BASE, EXEC_WORKTREE, CONTRACT_WORKTREE, `C:/MoneyLab-futval-v8-01-precheck`, `C:/MoneyLab/data`(있을 때), `C:/mltmp/explore-1m-01-review`, `C:/mltmp/explore-1m-01-run-review`, 그리고 G4에서 열거한 `C:/mltmp/order-constraint-01*` 각 디렉터리
- 작업 디렉터리는 승인 시 적는다. 그 경로는 OUT_ROOT, WATCH_ROOT, INPUT과 겹치지 않아야 한다.
- 도구 호출 시간 제한
  - 도구의 전경 실행 한도가 `MAX_SECONDS + VERIFY_SECONDS`보다 충분히 크지 않으면 배경 실행으로 보내고 종료 알림을 기다린다. 진행 상황을 반복 조회하지 않는다.
  - 도구가 감시자 프로세스를 중단시키면 `WATCHER_INTERRUPTED`로 분류한다(§10.5).

10.4 감시 디렉터리 내용 (소스 확인)

| 파일 | 내용 |
|---|---|
| `child_stdout.bin`, `child_stderr.bin` | 자식의 표준출력·표준오류. 화면으로 나오지 않는다 |
| `watch_state.json` | 확인 주기마다 덮어쓴다. UTC 시각, 경과 시간, 메모리, 작업 객체 안 실행 중 프로세스 수, 자식 PID |
| `watch_final.json` | 1회 쓴다. 사유, 감시자·자식 종료 코드, `termination`, 시작·종료 UTC, 경과 시간, 메모리 관측값, 가린 argv, cwd, 한도 값 |

- 감시자는 끝날 때 화면에 `RUNWATCH <사유> <코드>` 한 줄을 출력한다.
- 위 4개 외의 항목(임시 파일 포함)이 있으면 삭제하지 않고 보존한다. `watchcheck`는 그 실행을 `SUCCESS`로 분류하지 않으며(§10.5 순위 8), 항목 이름은 안전 이름 규칙(§10.6)으로만 보고한다. `atomic` 모듈이 임시 파일을 남기는지는 미확인이다(U-15).
- 감시자가 감시 디렉터리를 만들기 전에 끝나는 결과(§10.5 순위 2)에서는 감시 디렉터리와 위 파일이 없을 수 있다.

10.5 분류와 우선순위

입력:

- 도구가 보고한 감시자 종료 코드와 화면 줄 `RUNWATCH <사유> <코드>`. Claude가 `watchcheck` 인자로 그대로 옮긴다(§10.6).
- 감시 디렉터리의 존재 여부와 항목
- `watch_final.json`의 필드
- 자식 표준출력·표준오류

소스 확인 사실 (merge `dce0b86`, CLAUDE_REPORTED):

- `ARGUMENT_REJECTED`(29), `START_PATH_REJECTED`(31), `UNSUPPORTED_PLATFORM`(60), 그리고 `WinPlatform()` 생성 실패로 인한 `JOB_SETUP_FAILED`(32)는 자식 프로세스를 만들기 전에 끝나고 `watch_final.json`을 쓰지 않는다. 이 경우 이번 실행은 감시 디렉터리를 만들지 않는다.
- `START_REFUSED`(30), 작업 객체 생성 실패로 인한 `JOB_SETUP_FAILED`(32), `CHILD_START_FAILED`(33)는 감시 디렉터리를 만든 뒤 자식 프로세스 없이 끝난다. `watch_final.json`에는 `termination = NOT_APPLICABLE`, `child_pid = null`, `child_exit_code = null`이 남는다. `CHILD_START_FAILED`에서는 `child_stdout.bin`·`child_stderr.bin`이 생겼을 수 있다.
- `ASSIGN_FAILED`(34)·`ASSIGN_UNCONFIRMED`(35)는 정지 상태로 만든 자식을 재개하지 않고 종료시킨 뒤 종료를 확인한다.
- 종료 확인에 실패하면 감시자 종료 코드와 화면 줄은 `TERMINATION_UNVERIFIED`(50)가 되지만, `watch_final.json`의 `reason`에는 원래 사유가 남는다.
- `FINAL_WRITE_FAILURE`(40)이면 `watch_final.json`이 없다.

공통 기록 조건 (순위 3–10에서 요구한다):

- `watch_final.json`이 JSON 객체이고 `schema = moneylab.runwatch.final/1`이다.
- 기록 필드 `schema`, `reason`, `watcher_exit_code`, `child_exit_code`, `child_pid`, `termination`, `elapsed_seconds`가 모두 있다. 각 값은 §10.6에서 그 필드에 대응하는 출력 키(`WATCH_REASON`, `WATCHER_EXIT_CODE`, `CHILD_EXIT_CODE`, `CHILD_PID_STATE`, `TERMINATION`, `ELAPSED_SECONDS`)의 형식에서 `ABSENT`·`MISSING`·`INVALID`가 아닌 값이다. `child_exit_code`·`child_pid`가 null이어도 되는지는 순위별 조건을 따른다.
- `EXTRA_ENTRY`, `CLASSIFICATION` 등 `watchcheck`가 만드는 출력 키는 `watch_final.json`의 필드가 아니며, 공통 기록 조건에서 요구하지 않는다.
- `watcher_exit_code`가 화면 코드와 같고, `reason`이 화면 사유와 같다.

분류 절차: 위 순위부터 처음 해당하는 행 하나만 적용한다. 한 실행에 두 분류를 붙이지 않는다.

| 순위 | 분류 | 조건 | 자식 시작 | 다음 실행 |
|---|---|---|---|---|
| 1 | `TERMINATION_UNCONFIRMED` | 다음 중 하나: 도구가 감시자를 중단시킴(`WATCHER_INTERRUPTED`), 종료 코드나 화면 줄이 없거나 형식이 다름, 화면 코드 ≠ 종료 코드, 화면 사유가 그 코드의 이름이 아님, 화면 사유가 허용 목록 밖, 코드가 50·40·70 | 불명확 | 진행하지 않는다 |
| 2 | `NOT_STARTED` | 화면 사유가 `ARGUMENT_REJECTED`·`START_PATH_REJECTED`·`UNSUPPORTED_PLATFORM`·`JOB_SETUP_FAILED` 중 하나이고, 감시 디렉터리가 없다 | 아니오 (소스 확인) | 원인 보고와 새 승인 |
| 3 | `NOT_STARTED` | 화면 사유가 `START_REFUSED`·`JOB_SETUP_FAILED`·`CHILD_START_FAILED` 중 하나이고, 공통 기록 조건이 성립하며, `termination = NOT_APPLICABLE`, `child_pid`·`child_exit_code`가 null이다 | 아니오 (소스 확인) | 원인 보고와 새 승인 |
| 4 | `KILLED_BEFORE_RESUME` | 화면 사유가 `ASSIGN_FAILED`·`ASSIGN_UNCONFIRMED` 중 하나이고, 공통 기록 조건이 성립하며, `termination = VERIFIED` | 프로세스는 만들어졌으나 재개되지 않음 (소스 확인) | 원인 보고와 새 승인 |
| 5 | `SCRIPT_FAILED` | 화면 사유 `CHILD_EXIT_NONZERO`, 공통 기록 조건, `termination = VERIFIED`, `child_exit_code`가 0이 아닌 정수 | 예 | §12.6·§13.5 |
| 6 | `ABORTED` | 화면 사유가 `ABORT_TIME`·`ABORT_MEMORY`·`ABORT_MONITOR_FAILURE`·`ABORT_STATE_WRITE_FAILURE`·`RESUME_FAILED` 중 하나, 공통 기록 조건, `termination = VERIFIED` | 예로 본다 | §12.6·§13.5 |
| 7 | `LEFTOVER` | 화면 사유 `COMPLETED_WITH_LEFTOVER`, 공통 기록 조건, `termination = VERIFIED` | 예 | §12.6·§13.5 |
| 8 | `ENTRY_MISMATCH` | 아래 완료 기록 조건이 성립하나, 감시 디렉터리에 §10.4의 4개 외 항목(임시 파일 포함)이 있거나 4개 중 하나가 없다 | 예 | §12.6·§13.5 |
| 9 | `OUTPUT_MISMATCH` | 완료 기록 조건과 항목 조건이 성립하나, 자식 표준출력이 §9.7·§9.8에 맞지 않거나 `STATUS=OK`가 아니거나 표준오류가 0 B가 아니다 | 예 | §12.6·§13.5 |
| 10 | `SUCCESS` | 아래 성공 조건이 모두 성립한다 | 예 | 다음 gate 요청 가능 |
| 11 | `TERMINATION_UNCONFIRMED` | 순위 1–10 어디에도 맞지 않는 모든 경우. 예: 순위 2 사유인데 감시 디렉터리가 있음, 순위 3 사유인데 `child_pid`가 있거나 `termination`이 `NOT_APPLICABLE`이 아님, 순위 3–10 사유인데 `watch_final.json`이 없거나 공통 기록 조건이 깨짐, 순위 4–10 사유인데 `termination ≠ VERIFIED` | 불명확 | 진행하지 않는다 |

완료 기록 조건 (순위 8–10):

- 종료 코드 0, 화면 줄 `RUNWATCH COMPLETED 0`
- 공통 기록 조건, `reason = COMPLETED`, `watcher_exit_code = 0`, `child_exit_code = 0`, `termination = VERIFIED`

성공 조건 (순위 10):

- 완료 기록 조건
- 감시 디렉터리 항목이 §10.4의 4개뿐
- 자식 표준출력이 §9.7·§9.8 형식에 맞고 `STATUS=OK`, 표준오류 0 B
- 이 조건이 모두 성립할 때만 분류는 `SUCCESS`다.

분류의 의미:

- `SUCCESS` 외의 모든 분류는 STOP이다.
- 자식 미시작이 소스로 확인된 분류는 `NOT_STARTED`(순위 2·3)와 `KILLED_BEFORE_RESUME`(순위 4, 프로세스는 있었으나 스크립트 코드는 실행되지 않음)이다. 이 결과는 `termination` 필드가 없거나 `NOT_APPLICABLE`이라는 이유만으로 종료 실패로 보지 않는다.
- 자식이 시작된 분류는 순위 5–10이다.
- 한계: 소스상 잔여 프로세스가 있었고 자식 종료 코드가 0이 아니면 사유는 `CHILD_EXIT_NONZERO`로 기록된다. 따라서 순위 5만으로는 잔여 프로세스가 있었는지 구분할 수 없다. 이 경우에도 `termination = VERIFIED` 확인과 STOP 규칙은 그대로 적용한다.
- 시작 여부나 종료를 입증할 수 없는 결과는 순위 1·11의 `TERMINATION_UNCONFIRMED`이다. 보수적으로 STOP하고 다음 실행을 허용하지 않는다.
- 순위와 각 분류는 T-RUN-CLASSIFY로 고정한다(§15.6).
- `TERMINATION_UNCONFIRMED`이면 그 뒤의 어떤 감시 실행도 승인 대상으로 올리지 않는다. 진행하려면 사용자가 독립적으로 프로세스 부재를 확인하고, 그 사실을 적은 ACCEPTED ERRATA가 있어야 한다.
- 모든 감시 실행은 직전 감시 실행의 분류가 `TERMINATION_UNCONFIRMED`이 아님을 시작 조건으로 둔다.
- 손자 프로세스(예: §9.5의 git)가 작업 객체 안에 머무는지는 Windows 동작에 달려 있다. runwatch에는 작업 객체 이탈을 허용하는 설정이 없다(소스 확인). 실제 동작은 G1의 T-RUN-WATCH-LIVE에서 합성으로만 확인한다.

10.6 `watchcheck` 절차

감시자가 끝나면 Claude는 아래 명령을 `PYTHONPATH`를 지정해 직접 1회 실행한다.

```text
<PY> -P -B C:/mltmp/explore-1m-01-run-script/explore_1m_run.py watchcheck --watch-dir <WATCH_DIR>
  --expect <precheck|prepare|compute> --exit-code <정수|ABSENT>
  --screen-reason <사유|ABSENT> --screen-code <정수|ABSENT> --interrupted <YES|NO>
```

- 인자
  - `--exit-code`, `--screen-reason`, `--screen-code`에는 도구가 보고한 감시자 종료 코드와 화면 줄의 값을 그대로 옮긴다. 없으면 `ABSENT`다.
  - `--interrupted YES`는 도구가 감시자를 중단시킨 경우다.
  - 인자 값도 아래 표의 형식으로 검증한다. 허용 밖이면 `INVALID`로 다루고 §10.5 순위 1을 적용한다.
  - gate 채팅 보고에는 도구가 반환한 감시자 종료 코드, `RUNWATCH` 화면 줄, `watchcheck`에 전달한 인자 값을 함께 적는다. 이 값은 Claude가 옮긴 것(CLAUDE_REPORTED)이며 독립 관측이나 자동 인증이 아니다.
- 하는 일
  1. 감시 디렉터리의 존재 여부와 항목 목록을 §10.4와 대조한다.
  2. 각 감시 기록 파일의 바이트 수와 SHA-256을 계산한다.
  3. `watch_final.json`이 있으면 읽고 필드를 아래 형식으로 검증한다.
  4. 자식 표준출력이 있으면 §9.7·§9.8과 `--expect`에 맞춰 검증한다.
  5. §10.5 순위로 분류한다.
  - §10.5 순위 2에 해당하면 감시 디렉터리 안의 파일을 읽지 않는다.
- 출력은 직접 화면으로 나간다. 형식은 §9.7과 같은 `KEY=VALUE` 줄, ASCII, LF다. 키는 아래 표의 것뿐이며, `EXTRA_ENTRY`와 `CHILD.` 줄을 빼면 한 번씩만 나온다.

| 키 | 허용 값 |
|---|---|
| `CLASSIFICATION` | `SUCCESS`, `NOT_STARTED`, `KILLED_BEFORE_RESUME`, `SCRIPT_FAILED`, `ABORTED`, `LEFTOVER`, `ENTRY_MISMATCH`, `OUTPUT_MISMATCH`, `TERMINATION_UNCONFIRMED` |
| `CLASSIFICATION_RANK` | `1`–`11` (§10.5) |
| `SCREEN_REASON`, `WATCH_REASON` | runwatch `EXIT_CODES`의 이름 19개(`COMPLETED`, `CHILD_EXIT_NONZERO`, `COMPLETED_WITH_LEFTOVER`, `ABORT_TIME`, `ABORT_MEMORY`, `ABORT_MONITOR_FAILURE`, `ABORT_STATE_WRITE_FAILURE`, `ARGUMENT_REJECTED`, `START_REFUSED`, `START_PATH_REJECTED`, `JOB_SETUP_FAILED`, `CHILD_START_FAILED`, `ASSIGN_FAILED`, `ASSIGN_UNCONFIRMED`, `RESUME_FAILED`, `FINAL_WRITE_FAILURE`, `TERMINATION_UNVERIFIED`, `UNSUPPORTED_PLATFORM`, `INTERNAL_ERROR`), 또는 `ABSENT`, `MISSING`, `INVALID` |
| `TERMINATION` | `VERIFIED`, `UNVERIFIED`, `NOT_APPLICABLE`, `ABSENT`, `MISSING`, `INVALID` |
| `EXIT_CODE`, `SCREEN_CODE` | INT, `ABSENT`, `INVALID` |
| `WATCHER_EXIT_CODE` | INT, `ABSENT`, `MISSING`, `INVALID` |
| `CHILD_EXIT_CODE` | INT, `NULL`(기록값이 null), `ABSENT`, `MISSING`, `INVALID` |
| `CHILD_PID_STATE` | `PRESENT`(양의 정수), `NULL`, `ABSENT`, `MISSING`, `INVALID`. PID 값 자체는 출력하지 않는다 |
| `ELAPSED_SECONDS` | 아래 규칙의 수, 또는 `ABSENT`, `MISSING`, `INVALID` |
| `INTERRUPTED` | `YES`, `NO`, `INVALID` |
| `WATCH_DIR_STATE` | `PRESENT`, `ABSENT` |
| `WATCH_ENTRIES_OK` | BOOL |
| `MISSING_ENTRY_COUNT`, `EXTRA_ENTRY_COUNT` | INT |
| `EXTRA_ENTRY` | 안전 이름(`[A-Za-z0-9._-]{1,100}` 전체 일치) 또는 `UNSAFE_NAME`. 추가 항목마다 1줄 |
| `WATCH_FINAL_BYTES`, `WATCH_STATE_BYTES`, `CHILD_STDOUT_BYTES`, `CHILD_STDERR_BYTES` | INT 또는 `ABSENT` |
| `WATCH_FINAL_SHA256`, `WATCH_STATE_SHA256`, `CHILD_STDOUT_SHA256`, `CHILD_STDERR_SHA256` | HEX64 또는 `ABSENT` |
| `STDOUT_FORMAT` | `OK`, `MISMATCH`, `NOT_CHECKED`(자식 표준출력 파일이 없거나 순위 2) |
| `STDOUT_ERROR` | `EMPTY`, `TOO_LARGE`, `NON_ASCII`, `CR_PRESENT`, `NO_FINAL_LF`, `BLANK_LINE`, `UNKNOWN_KEY`, `DUPLICATE_KEY`, `BAD_VALUE`, `MISSING_KEY`, `STDERR_NONEMPTY` 중 하나. `STDOUT_FORMAT=MISMATCH`일 때만 |
| `CHILD.<KEY>` | `STDOUT_FORMAT=OK`일 때만. 검증된 자식 줄을 그대로 |

- 값 형식
  - INT와 HEX64는 §9.7의 정의를 따른다. 종료 코드와 파일 크기는 INT이고, 해시는 소문자 64자리 hex다.
  - 상태값의 의미: `ABSENT`는 파일이나 인자가 없음, `MISSING`은 파일은 형식에 맞으나 필드가 없음, `NULL`은 필드 값이 null, `INVALID`는 값이 있으나 허용 형식 밖이다. `watch_final.json`이 JSON 객체가 아니면 그 파일에서 오는 키는 모두 `INVALID`다.
- `ELAPSED_SECONDS` 규칙
  - `watch_final.json`의 값이 JSON 수(정수 또는 실수)이고, bool이 아니며, 유한하고 0 이상일 때만 유효하다.
  - 소수 자릿수는 제한하지 않는다.
  - 출력은 원문 문자열이 아니라 파싱한 수를 Python `repr(float(값))`으로 다시 쓴 문자열이다. 그 문자열이 정규식 `(0|[1-9][0-9]*)(\.[0-9]+)?(e[+-][0-9]+)?`과 전체 일치하지 않으면 `INVALID`로 출력한다.
- 원문 전달 금지
  - 기록·인자의 문자열과 알 수 없는 값은 허용 목록과 비교만 한다. 일치하지 않으면 `INVALID`로 바꿔 출력한다.
  - `argv`, `cwd`, 시각 필드, 메모리 값, PID 값은 출력하지 않는다.
  - 안전 이름 규칙에 맞지 않는 항목 이름은 `UNSAFE_NAME`으로만 출력한다.
- `child_stdout.bin`·`child_stderr.bin`·`watch_state.json`의 원문은 이 절차로 표시하지 않는다. 원문 열람은 별도 승인을 받는다.
- `watchcheck` 자체가 실패하면 STOP하고 다시 실행하지 않는다.

10.7 결정성과 감시 기록

- 감시 기록은 UTC 시각, 경과 시간, 메모리 관측값, PID를 담으므로 결정성 비교 대상이 아니다.
- 결정성(§15.5)은 준비 기록과 계산 결과 바이트에만 적용한다.
- 자식 표준출력의 해시 값 줄은 준비·계산 산출물에서 나오므로 결정적이어야 하지만, 감시 기록 파일 전체의 해시는 실행마다 다를 수 있다.

## 11. PRECHECK (G4, 1회, 감시 실행)

11.1 승인 값

- EXEC_COMMIT, EXEC_TREE, MAIN_REFERENCE, `CODE_SUMS_SHA256`
- `APPROVED_PULLS` (§6.1)
- `WATCH_ROOT_CREATE`, §10.1 감시 값
- G4는 `OUT_ROOT_CREATE`와 `PREPARE_STAGE`를 받지 않는다. 두 값은 G5 승인에서만 정한다(§12.1).

11.2 Claude의 사전 읽기 (스크립트 실행 전)

- WATCH_ROOT와 OUT_ROOT의 존재 여부
- `C:/mltmp/order-constraint-01*`에 해당하는 디렉터리 이름 목록(§4.1 PRESERVED, §10.3 `--forbid-under`)
- EXEC_WORKTREE의 기준 상태: `git -C <EXEC_WORKTREE> status --porcelain=v1 --ignored --untracked-files=all` 출력, 그리고 `data/`와 `data/processed/`가 있으면 그 직속 항목 이름 목록. G7에서 비교 기준으로 쓴다.

11.3 스크립트 `precheck` (쓰기 없음)

- §12.2의 G4·G5 공통 검사 A1–A7만 수행한다. G5 전용 검사 A8–A10(승인 대조, permit 발급, 디렉터리 생성)은 하지 않는다.
- A5에서 OUT_ROOT의 존재 여부와 항목을 `OUT_ROOT_STATE`, `OUT_ROOT_ENTRY_COUNT`, `OUT_ROOT_ENTRIES_TASK_ONLY`로 보고만 한다. 이 값은 G4의 STOP 사유가 아니며, 사용자가 G5의 `OUT_ROOT_CREATE`를 정하는 근거다.
- 출력은 §9.8 허용 키뿐이다.

## 12. PREPARE (G5, 1회 + 조건부 재시도 1회, 감시 실행)

12.1 승인 값

- §11.1의 값, G4 결과(`PULL_VERIFY_OK_*`, `PULL_STAGE_PASSED`)
- `PREPARE_STAGE`, `OUT_ROOT_CREATE: YES/NO`, §10.1 감시 값

12.2 A단계: 사전 검사 (쓰기 없음)

A1–A10을 이 순서로 수행한다. A1–A7은 G4·G5 공통이고, A8–A10은 G5 전용이다.

G4·G5 공통:

- A1. HEAD = EXEC_COMMIT, `tree(EXEC_COMMIT) = tree(MAIN_REFERENCE) = EXEC_TREE`, `code_state_problems = []`
- A2. §8.3 import 확인
- A3. CODE_ROOT의 파일 집합과 각 SHA-256이 G3 `SHA256SUMS.txt`와 같고, `SHA256SUMS.txt` 자신의 SHA-256이 `CODE_SUMS_SHA256`과 같다.
- A4. INPUT_DAY·INPUT_HOUR가 부록 A 목록과 정확히 같고, `pull.json` SHA-256이 §6.1과 같다.
- A5. §4.1 경로 관계 검사(감시 디렉터리 포함). OUT_ROOT가 git ignored이다(`check-ignore`). OUT_ROOT의 존재 여부와 항목을 §9.8 `OUT_ROOT_*` 키로 보고한다. 이 단계는 OUT_ROOT의 존재 여부나 항목을 이유로 거부하지 않는다.
- A6. interval마다 `econ_screen_pull_checks(INPUT_<IV>, LOCKED_SPEC.requested_end)`를 실행하고 `verify_ok`가 True여야 한다.
- A7. `pull_stage(checks)["passed"]`가 True여야 한다.

G5 전용:

- A8. G5 승인값과 대조한다.
  - OUT_ROOT 존재 여부가 `OUT_ROOT_CREATE`와 맞다(`YES`이면 없어야 하고, `NO`이면 있어야 한다).
  - OUT_ROOT가 있으면 그 안에 이 task의 `prepare-*`·`compute-*` 디렉터리 외의 항목이 없다.
  - `PREPARE_STAGE`가 아직 없다.
- A9. `issue_export_permit(APPROVED_PULLS, OUT_ROOT, EXEC_COMMIT, checks, code_state)`
- A10. 디렉터리 생성(§12.3). 여기서부터 B단계다.

A단계에서 실패하면 디렉터리와 `error.txt`를 만들지 않는다. 출력은 §9.8 허용 키뿐이고, 라이브러리 예외 메시지는 출력하지도 저장하지도 않는다. 원인을 진단하려면 별도 승인이 필요하다.

12.3 디렉터리 생성과 `owned_stage`

- `OUT_ROOT_CREATE: YES`이면:
  - EXEC_WORKTREE 아래 `data`, `data/processed` 중 없는 것을 이 순서로 `exist_ok=False`로 만든다. 다른 이름의 상위는 만들지 않는다.
  - OUT_ROOT를 `exist_ok=False`로 만든다.
  - 만든 것을 `OUT_PARENTS_CREATED`, `OUT_ROOT_CREATED`로 보고한다.
- `mkdir(PREPARE_STAGE, exist_ok=False)`가 이번 프로세스에서 성공했을 때만 메모리 상의 `owned_stage`를 설정한다. 별도 표식 파일은 만들지 않는다.
- stage 생성이 `FileExistsError`면 `REASON_CODE=STAGE_EXISTS`, 그 밖의 `OSError`면 `STAGE_CREATE_FAILED`로 보고한다. 이때 그 경로에는 `error.txt`를 포함해 아무것도 쓰지 않는다.
- OUT_ROOT(와 상위)는 만들었는데 stage 생성이 실패하면 `REASON_CODE=OUT_ROOT_CREATED_STAGE_FAILED`, `OUT_ROOT_CREATED=YES`, `OWNED_STAGE=NO`로 보고한다. 만든 디렉터리는 지우지 않는다. 재시도는 `OUT_ROOT_CREATE: NO`로 승인한다.

12.4 B단계: stage 이후

- B1. interval마다 `export_bars(INPUT_<IV>, PREPARE_STAGE/bars, real_permit=export_permit)`
  - 기본값 `allowed_provenance=("fixture",)`는 바꾸지 않는다.
- B2. 각 export의 `bars_manifest.json`을 다시 읽어 `register_exports(export_permit, manifests)`를 호출한다.
- B3. interval마다 `load_bars(PREPARE_STAGE/bars/<pull_id>, real_permit=load_permit)`
- B4. `prepare_record(load_permit, checks, pull_stage(checks), exports, daily, hourly, code_state)`를 호출한다.
  - `exports[iv]`는 `{"dir_name": <pull_id>, "bars_file_sha256": sha256_file(bars 파일)}`이다.
- B5. `PREPARE_STAGE/prepare_record.json`을 atomic하게 쓴다.
- B6. 대조. 아래가 모두 같아야 한다.
  - 기록 `bars_sha256[iv]` = manifest `bars_sha256` = 내부 SUMS의 bars 행 = `sha256_file(bars 파일)` = 기록 `exports[iv].bars_file_sha256.value`
  - 기록 `exports[iv].bars` = manifest `bars` = `len(series.bars)`
  - 기록 `exports[iv].dir_name.value` = 실제 디렉터리 이름 = pull_id
  - 기록 `pulls` = 승인값
- B7. `PREPARE_STAGE/SHA256SUMS.txt`를 atomic하게 쓴다(§12.5).
- B8. B7 파일을 다시 읽어 7개 행을 모두 대조한다. 이어서 A4를 다시 실행한다(원본 불변 확인).

B단계에서 실패하면:

- 그때까지 생긴 부분 산출물을 보존한다. 부분 내보내기 디렉터리, `export_bars`의 숨김 임시 디렉터리, `prepare_record.json`이 여기에 해당할 수 있다.
- `owned_stage`에만 전체 메시지를 `error.txt`로 atomic하게 쓴다. 쓰기에 실패하면 `ERROR_FILE=WRITE_FAILED`로 보고한다.
- 출력은 §9.8 허용 키뿐이다. `error.txt` 내용은 별도 승인 전에는 열지 않는다.

12.5 PREPARE SUMS

대상은 정확히 아래 7개 파일이다. 형식은 상대 POSIX 경로, 이름순, `"<sha256>  <path>\n"`, LF다.

```text
bars/<day_pull_id>/SHA256SUMS.txt
bars/<day_pull_id>/bars_day.jsonl
bars/<day_pull_id>/bars_manifest.json
bars/<hour_pull_id>/SHA256SUMS.txt
bars/<hour_pull_id>/bars_hour.jsonl
bars/<hour_pull_id>/bars_manifest.json
prepare_record.json
```

- 이 SUMS 자신과 `error.txt`는 대상에서 뺀다.
- 성공한 stage에는 위 7개와 SUMS 외의 항목이 없어야 한다. 임시 파일을 포함해 다른 항목이 있으면 삭제하지 않고 보존하며 STOP이다(§5.4).
- SUMS 자신의 SHA-256(`PREPARE_SUMS_SHA256`)은 stage 안에 쓰지 않는다. 화면 보고에만 남기고 G6 승인에 고정한다.
- 판정 플래그(`REQUIRED_ALL_PASS`, `PULL_STAGE_PASSED`, `PULL_VERIFY_OK_*`, `EVALUATION_PERIOD_STATUS`의 통과 여부) 중 하나라도 거짓이면 STOP이다. G6를 요청하지 않는다.

12.6 실패, 시간 초과, 재시도

- 감시 분류가 `SUCCESS`가 아닌 PREPARE 실행은 PREPARE 실행 1회를 소비한다. 단 `NOT_STARTED`·`KILLED_BEFORE_RESUME`은 소비하지 않는다.
- 시간 초과(`ABORT_TIME`) 등으로 강제 종료되면 `error.txt`가 없을 수 있다. Claude는 사후에 stage나 감시 디렉터리에 기록을 추가하지 않는다. 사실은 채팅 보고에만 적는다.
- 재시도는 최대 1회다. 조건:
  - 직전 분류가 `TERMINATION_UNCONFIRMED`이 아님
  - 원인 보고와 새 Gate Authorization
  - 새 `PREPARE_STAGE`와 새 `WATCH_DIR`
- 실패한 stage와 감시 디렉터리는 보존한다.

## 13. COMPUTE (G6, 시도 1회 + 조건부 재시도 1회, 감시 실행)

13.1 승인 고정값

- EXEC_COMMIT, EXEC_TREE, MAIN_REFERENCE, `CODE_SUMS_SHA256`
- `APPROVED_PULLS`
- `PREPARE_STAGE`, `PREPARE_RECORD_SHA256`, `PREPARE_SUMS_SHA256`
- `APPROVED_BARS` (day·hour)
- `APPROVED_GRID_SHA256` = GRID_SHA256
- d0, F, E
- R1_STATUS = UNVERIFIED_ACCEPTED
- `COMPUTE_STAGE`, `ATTEMPT_ID`, §10.1 감시 값

13.2 사전 검사 (PREPARE A단계를 재사용하지 않음)

`econ_screen_pull_checks`, `issue_export_permit`, `export_bars`, `register_exports`를 실행하지 않는다. `verify_candle_pull` 검사는 G4·G5에서 수행했다.

- C1. HEAD = EXEC_COMMIT, tree 동일, `code_state_problems = []`
- C2. §8.3 import 확인
- C3. CODE_ROOT SUMS 확인 (A3와 같은 기준)
- C4. INPUT_DAY·INPUT_HOUR가 부록 A 목록과 같고 `pull.json` SHA-256이 같다. 읽기만 한다.
- C5. §4.1 경로 관계 검사(감시 디렉터리 포함). `COMPUTE_STAGE`가 아직 없다. OUT_ROOT의 모든 `compute-*` 디렉터리 어디에도 이 `ATTEMPT_ID`를 담은 `ATTEMPT_RESERVED`가 없다.
- C6. `PREPARE_STAGE/SHA256SUMS.txt` 자신의 SHA-256 = `PREPARE_SUMS_SHA256`. 7개 항목을 모두 대조한다. stage 안에 7개와 SUMS 외의 항목이 없다.
- C7. `prepare_record.json`의 바이트 SHA-256 = `PREPARE_RECORD_SHA256`
- C8. `issue_compute_permit(PREPARE_RECORD_SHA256, APPROVED_PULLS, APPROVED_BARS, APPROVED_GRID_SHA256, EXEC_COMMIT, record_bytes, code_state)`
- C9. interval마다 `load_bars(PREPARE_STAGE/bars/<pull_id>, real_permit=compute_permit)`
- C10. `mkdir(COMPUTE_STAGE, exist_ok=False)`. 이번 프로세스에서 성공했을 때만 `owned_stage`를 설정한다. 실패하면 §12.3과 같이 그 경로에 아무것도 쓰지 않는다.

13.3 실행 시도 예약 표식

- C11. `COMPUTE_STAGE/ATTEMPT_RESERVED`를 atomic하게 쓴다.
  - 내용: `ATTEMPT_ID`, `PREPARE_RECORD_SHA256`, bars 해시 2개, GRID_SHA256. 시각은 넣지 않는다.
- C12. `run_explore(daily, hourly, compute_permit, record_bytes)`를 호출한다.
- `ATTEMPT_RESERVED`는 호출 직전에 남기는 실행 시도 예약 표식이다. 호출에 진입했다는 증명이 아니다.
- 이 절차는 정확히 한 번 실행을 보장하지 않는다. 보장하는 것은 승인 없는 재계산을 하지 않는다는 것뿐이다.

13.4 이후 단계와 오류 기록

- C13. `result.json`을 atomic하게 쓰고, 다시 읽어 바이트 SHA-256을 대조한다.
- C14. `COMPUTE_STAGE/SHA256SUMS.txt`를 쓴다(§13.6). 다시 읽어 대조한다.
- C11 이후 실패하면 `owned_stage`에만 `error.txt`를 atomic하게 쓴다. 부분 산출물을 보존한다.
- 저장 실패를 이유로 자동 재계산하지 않는다.

13.5 시도 소비 규칙 (보수적)

아래가 모두 성립할 때만 미소비다. 그 밖의 모든 경우는 소비다.

- 감시 분류가 `NOT_STARTED`·`KILLED_BEFORE_RESUME`이거나, 감시 분류가 `SCRIPT_FAILED`이고 검증된 자식 출력이 `FAILED_STEP`을 C1–C10 중 하나로 보고한다.
- 검증된 자식 출력이 `ATTEMPT_RESERVED=NO`를 보고하거나 자식이 시작되지 않았다.
- Claude의 존재 확인에서 `COMPUTE_STAGE/ATTEMPT_RESERVED`가 없다.

따라서 C11 실패, 시간 초과·강제 종료(`ABORTED`), `LEFTOVER`, `OUTPUT_MISMATCH`, `TERMINATION_UNCONFIRMED`, 상태를 확인할 수 없는 경우는 모두 소비다.

재시도:

- 미소비 실패에 한해 최대 1회 허용한다.
- 직전 분류가 `TERMINATION_UNCONFIRMED`이 아니어야 한다.
- 원인 보고, 새 Gate Authorization, 새 `COMPUTE_STAGE`·`ATTEMPT_ID`·`WATCH_DIR`가 필요하다.
- 소비된 뒤 다시 실행하려면 ACCEPTED ERRATA로 새 예산을 정해야 한다.

13.6 COMPUTE SUMS

- 대상은 `ATTEMPT_RESERVED`와 `result.json` 2개다. 형식은 §12.5와 같다.
- 성공한 stage에는 이 2개와 SUMS 외의 항목이 없어야 한다. 임시 파일을 포함해 다른 항목이 있으면 삭제하지 않고 보존하며 STOP이다(§5.4).
- SUMS 자신의 SHA-256(`COMPUTE_SUMS_SHA256`)은 화면 보고에만 쓴다.
- 결과 내용과 라벨 본문은 출력하지 않는다.

## 14. INTEGRITY (G7, 읽기 전용)

- PREPARE·COMPUTE SUMS 자신의 해시가 승인·보고값과 같고, 그 안의 항목이 모두 일치한다. 각 stage에 다른 항목이 없다.
- INPUT 두 경로가 부록 A 목록과 같고 `pull.json` SHA-256이 같다.
- EXEC_WORKTREE의 HEAD·tree가 같다. `status --porcelain=v1 --untracked-files=all`이 비어 있다.
- ignored 상태 비교
  - git은 내용이 모두 ignored인 디렉터리를 `!! data/`처럼 묶어 보여 줄 수 있다. 그래서 status만으로 변화 위치를 판정하지 않는다.
  - G4 기준과 비교해 status의 ignored 행 변화는 `data/` 아래로 한정되어야 한다.
  - `data/`와 `data/processed/`의 직속 항목 이름 목록을 G4 기준과 비교해, 추가 항목이 §12.3에서 보고한 디렉터리와 OUT_ROOT뿐이어야 한다.
- CODE_ROOT SUMS가 같다.
- 각 감시 디렉터리의 항목과 감시 기록 4개의 바이트 수·SHA-256이 `watchcheck` 보고값과 같다. 내용은 다시 열지 않는다.
- WATCH_ROOT에 이 task의 감시 디렉터리 외 항목이 없다.
- 결과 내용은 열지 않는다.

## 15. 합성 오프라인 시험 (G1·G3)

15.1 환경과 명령

- 인터프리터와 import는 §8을 따른다.
- 라운드마다 새 `RUN-<n>`을 쓴다. 캐시와 산출물은 그 안에만 둔다.
- LC0 (환경)
  - Python 버전
  - §8.3 import 확인 출력
  - EXEC_WORKTREE의 HEAD·tree·clean
  - pytest, ruff, mypy 버전. 비교 기준은 `requirements-dev.txt`의 고정 버전이며, 차이는 보고하되 자동 STOP 사유가 아니다.
- LC1 (시험)
  - `-m pytest <CODE_ROOT>/test_explore_1m_run.py --rootdir=<CODE_ROOT> -c <CODE_ROOT>/pytest.ini -p no:cacheprovider --basetemp=<RUN-n>/pytest -q -rA`
  - 저장소의 conftest는 로드되지 않는다.
- LC2 (ruff)
  - `-m ruff check --no-cache --isolated --select E4,E7,E9,F <CODE_ROOT>/explore_1m_run.py <CODE_ROOT>/test_explore_1m_run.py`
- LC3 (mypy)
  - `MYPYPATH=C:/MoneyLab-explore-1m-01/src`, `-m mypy --config-file C:/MoneyLab-explore-1m-01/pyproject.toml --cache-dir <RUN-n>/mypy <CODE_ROOT>/explore_1m_run.py`
- LC4 (사후)
  - CODE_ROOT 파일 목록. `__pycache__`가 없어야 한다.
  - EXEC_WORKTREE의 `status --porcelain=v1 --ignored --untracked-files=all`이 라운드 전과 같다.
  - 라운드 밖에 캐시가 없다. WATCH_ROOT와 OUT_ROOT에 변화가 없다.

15.2 예산과 실패 후 수정

| 예산 | 값 |
|---|---|
| IA (CODE_ROOT 파일 작성·수정 시도) | 최대 3 |
| LC 라운드 (LC0–LC4 한 벌) | G1과 G3 합계 최대 4 |

- LC 실패 시 즉시 STOP하고 보고한다. 자동 수정은 하지 않는다.
- 수정 순서: 새 IA 승인 → CODE_ROOT 수정 → 새 LC 라운드.
- G3 이후에 수정이 필요하면 ACCEPTED ERRATA를 받고 G1부터 다시 한다. 고정된 코드에 기능을 덧붙이는 경로는 없다.

15.3 실제 입력과의 분리

- 시험은 실제 INPUT, OUT, WATCH, EXEC 경로를 받지 않는다.
- 각 역할의 루트는 `tmp_path` 아래 별도 하위 디렉터리다(§4.1).
- 시험 파일에 실제 경로 문자열이 없어야 한다. 정적 시험(T-RUN-STATIC)으로 확인한다.
  - 대상 문자열: `MoneyLab-futval`, `data/raw`, `MoneyLab-explore-1m-01`, `explore-1m-01-run-script`, `explore-1m-01-run-watch`
- 시험 프로세스 안에서는 시작 시 `socket.socket`을 막는다. 시험이 끝나면 쓰기가 `tmp_path` 밖에 생기지 않았는지 확인한다.
- 실제 데이터 실행(G4–G6)과 시험(G1·G3)은 다른 gate이고 다른 승인이다.

15.4 합성 입력

- `candle_store.pull_to_store`에 `fetch_page`만 구현한 시험 대역 클라이언트를 넘겨 `tmp_path`의 INPUT 역할 루트에 pull을 만든다.
  - `utcnow`를 고정해 pull_id를 결정적으로 만든다.
- provenance `"real"`은 permit 경로를 실행하기 위한 시험 대역이다.
- 기간과 페이지 조건:
  - LOCKED_SPEC 범위(2017-01-01Z~2024-04-01Z), d0는 2018-11-01
  - 마지막에 빈 페이지를 둬 `reached_earliest`가 성립한다.
  - 일봉·시간봉의 첫 날짜가 같다.
  - 페이지의 `received_utc`와 `Date`가 settle 규칙을 만족한다.
- 원본 데이터와 기존 결과는 쓰지 않는다.

15.5 결정성 정의

- 조건: 아래가 같으면 준비 기록과 결과 바이트가 같아야 한다.
  - 입력 바이트
  - 승인값
  - 논리적 메타데이터: pull_id, interval, code_state 대역, stage 이름
- 확인된 사실: `CHECK_SUMMARY_KEYS`에는 절대 경로 키가 없다. `exports.dir_name`은 pull_id다(merge `dce0b86`, CLAUDE_REPORTED).
- 시험 방법: INPUT·OUT 역할 루트를 서로 다른 `tmp` 절대 경로에 둔 두 번의 실행에서 기록과 결과 바이트가 같은지 확인한다.
- 감시 기록은 비교 대상이 아니다(§10.7).
- 다르면 STOP하고 보고한다. 차이 나는 필드를 사후에 지우거나 바꿔 맞추지 않는다.

15.6 시험 항목

| ID | 내용 |
|---|---|
| T-RUN-OK | precheck→prepare→compute 완주(감시자 없이 함수 호출). §15.5 결정성. SUMS 구성(7개와 2개). §12.4 B6 대조. 출력이 §9.7·§9.8에 맞음. 합성 결과의 키 구조가 `RESULT_KEY_SCHEMA`와 같음(§17.1) |
| T-RUN-REFUSE | A1–A9, C1–C9의 각 승인값 불일치를 거부한다. 디렉터리가 생기지 않고 출력은 허용 키뿐이다 |
| T-RUN-EXISTS | (a) `prepare`: stage, bars 대상이 이미 있으면 거부하고 그 경로에 아무것도 쓰지 않는다. `OUT_ROOT_CREATE`와 OUT_ROOT 존재 여부가 맞지 않거나 OUT_ROOT에 허용 밖 항목이 있으면 A8에서 거부한다 (b) `precheck`: `OUT_ROOT_CREATE`·`PREPARE_STAGE` 인자를 받지 않는다(주면 인자 거부). OUT_ROOT가 없을 때, 비어 있을 때, task 항목만 있을 때, 허용 밖 항목이 있을 때 모두 거부하지 않고 `OUT_ROOT_*` 키만 해당 값으로 보고한다. A8–A10에 해당하는 호출이 일어나지 않는다 |
| T-RUN-EXTRA | (a) 성공한 prepare stage에 임시 파일 대역을 넣으면 C6가 거부한다 (b) C14 직전에 compute stage에 임시 파일 대역을 넣는 주입에서 C14가 거부한다 (c) 두 경우 모두 그 항목이 삭제되지 않고 남아 있으며 출력은 허용 키뿐이다 |
| T-RUN-OWNED | (a) stage `mkdir` 실패(`STAGE_EXISTS`, `STAGE_CREATE_FAILED`) 시 그 경로에 `error.txt`가 없다 (b) OUT_ROOT만 만들어지고 stage 생성이 실패한 경우 `OUT_ROOT_CREATED_STAGE_FAILED`를 보고하고 만든 디렉터리가 남아 있다 (c) `owned_stage`가 설정된 뒤의 실패에서만 `error.txt`가 생긴다 |
| T-RUN-PATH | §4.1 P1–P7 위반 각각, 역할 밖 경로, `C:/`와 같은 상위 기준, reparse point(Windows junction), OUT_ROOT 이름 불일치, 감시 디렉터리 겹침을 거부한다 |
| T-RUN-QUALITY | 품질 실패를 기록에 반영한다. 판정 플래그가 거짓이면 COMPUTE를 요청하지 않는다. `issue_compute_permit`이 거부한다 |
| T-RUN-PARTIAL | B단계 실패 주입(두 번째 `export_bars` 실패 등) 후 (a) 이전 부분 산출물이 그대로 있다 (b) `owned_stage`에 `error.txt`가 생기고 전체 메시지를 담는다 (c) 표준출력은 허용 키뿐이고 메시지 본문이 없다를 따로 단언한다 |
| T-RUN-RESERVE | (a) C1–C9 실패: stage와 표식이 없고 `FAILED_STEP`이 C1–C9다 (b) C10 실패: 그 경로에 쓰기가 없다 (c) C11 직후 중단 주입: 표식이 있고 소비로 분류된다. 같은 `ATTEMPT_ID`나 stage로는 재실행을 거부한다 (d) C12 이후 실패: 소비. 부분 산출물과 `error.txt`를 보존한다 (e) 스크립트에 재계산·재시도 경로가 없다(정적). 이 시험은 정확히 한 번 실행을 단언하지 않는다 |
| T-RUN-WATCHCHECK | 합성 감시 디렉터리와 인자로 (a) 성공 조건 전부 성립 시 `SUCCESS`와 `CHILD.` 줄 표시 (b) 감시 디렉터리 항목 추가(임시 파일 대역 포함)·누락 시 `ENTRY_MISMATCH`. 추가 항목은 안전 이름 규칙으로만 표시되고 파일은 남아 있다 (c) 각 `STDOUT_ERROR` 코드를 만드는 표준출력, 비어 있지 않은 표준오류에서 내용이 표시되지 않고 크기·SHA-256과 코드만 나온다 (d) 기록·인자의 알 수 없는 문자열, 허용 밖 사유·`termination`, 음수·NaN·Infinity·bool·문자열 경과 시간이 `INVALID`로만 표시되고 원문이 출력되지 않는다 (e) 소수 자릿수가 많은 정상 경과 시간을 거부하지 않는다 (f) 파일 없음·필드 없음·null이 각각 `ABSENT`·`MISSING`·`NULL`로 표시된다 (g) `argv`·`cwd`·시각·메모리·PID 값이 출력되지 않는다 (h) 출력의 모든 줄이 §10.6 표의 키와 허용 값에 맞는다 (i) 감시 기록 파일을 쓰거나 바꾸지 않는다 |
| T-RUN-CLASSIFY | §10.5 순위표를 합성 감시 디렉터리와 인자로 고정한다. (a) runwatch 사유 19개 각각이 기대 분류와 순위를 낸다 (b) 순위 2: 감시 디렉터리 없음 + `ARGUMENT_REJECTED`·`START_PATH_REJECTED`·`UNSUPPORTED_PLATFORM`·`JOB_SETUP_FAILED` → `NOT_STARTED`이고 `TERMINATION_UNCONFIRMED`이 아니다 (c) 순위 3: `termination = NOT_APPLICABLE`, `child_pid`·`child_exit_code` null → `NOT_STARTED`. 같은 사유인데 `child_pid`가 있거나 `termination`이 다르면 순위 11 (d) 순위 2 사유인데 감시 디렉터리가 있으면 순위 11 (e) 종료 코드 50이고 `reason = ASSIGN_FAILED`이면 순위 1 (f) 화면 코드 ≠ 종료 코드, 화면 사유 ≠ 코드 이름, 중단 표시, 인자 `INVALID`이면 순위 1 (g) 순위 3–10 사유인데 `watch_final.json` 없음·손상·`reason` 불일치·`watcher_exit_code` 불일치이면 순위 11. 순위 4–10 사유인데 `termination ≠ VERIFIED`이면 순위 11 (h) 항목 불일치와 출력 불일치가 함께 있으면 `ENTRY_MISMATCH`(순위 8)이다 (i) 어떤 입력에서도 분류가 정확히 하나만 나온다 |
| T-RUN-WATCH-LIVE | `PY`로 실제 `moneylab.runwatch`를 `tmp_path/watch` 아래에서 실행한다. 자식은 `tmp_path`의 시험 대역 스크립트다. 시험 전용 값(짧은 한도, 메모리 기준 0)을 쓴다. (a) 정상 종료 대역: `COMPLETED`, `termination = VERIFIED`, `watchcheck`가 `SUCCESS` (b) 한도를 넘겨 잠자며 손자 프로세스를 띄우는 대역: `ABORT_TIME`, `termination = VERIFIED`, 손자 프로세스가 남아 있지 않음(`ctypes`로 생존 확인) (c) 0이 아닌 종료 대역: `CHILD_EXIT_NONZERO`, `SCRIPT_FAILED` 분류. Windows가 아니면 이 시험은 실패로 처리한다 |
| T-RUN-NOVALUE | 합성 가격 리터럴과 수익률 값이 표준출력·표준오류·`watchcheck` 출력에 나오지 않는다. 값이 메시지에 들어가는 예외(손상 페이지로 인한 `CandleParseError` 등)를 유도해도 같다 |
| T-RUN-VIEW | `view`가 해시 불일치·키 구조 불일치에서 값을 표시하지 않고 거부한다. `VIEW_KEYS` 밖의 값을 표시하지 않는다 |
| T-RUN-STATIC | §9.2 금지 import가 `explore_1m_run.py`에 없다. §9.3 금지 import가 시험 파일에 없다. `explore_1m_run.py`의 `subprocess` 사용이 §9.5 명령뿐이다. §15.3 실제 경로 문자열이 두 파일에 없다 |

T-RUN-OWNED, T-RUN-PARTIAL, T-RUN-RESERVE, T-RUN-EXTRA의 실패 주입에는 스크립트 내부 호출 지점을 바꾸는 시험 대역을 쓴다. `explore_1m`, provider 모듈, runwatch의 코드는 바꾸지 않는다. 이 시험 대역이 검증 경로를 우회하는지는 G2에서 따로 검토한다.

## 16. SCRIPT_FREEZE (G3)

- 고정 대상: `explore_1m_run.py`, `test_explore_1m_run.py`, `pytest.ini`
- 시작 시 세 파일의 SHA-256이 G2에서 보고한 값과 같아야 한다.
- 새 TEST 라운드 `RUN-<n>`에서 LC0–LC4를 1회 실행한다. 이 라운드 디렉터리 안에는 시험 산출물과 캐시 쓰기를 허용한다.
- 고정 대상 파일은 freeze 검사 중 바꾸지 않는다. 검사 뒤 세 파일의 SHA-256을 다시 확인한다.
- 통과하면 CODE_ROOT에 `SHA256SUMS.txt`를 쓴다.
  - 세 파일, 이름순, LF.
  - SUMS 자신의 SHA-256(`CODE_SUMS_SHA256`)은 보고에만 쓴다.
- CODE_ROOT에 네 파일 외의 항목이 없어야 한다.

## 17. RESULT_VIEW (G8, 1회)

17.1 결과 키 구조의 고정

- `explore_1m_run.py`는 리터럴 상수 `RESULT_KEY_SCHEMA`를 가진다. 내용은 결과 JSON의 최상위 키, `cells`·`overlays`의 하위 이름, 셀과 overlay의 필드 키다.
- G1의 T-RUN-OK가 합성 결과의 키 구조와 `RESULT_KEY_SCHEMA`가 같음을 단언한다.
- G2 SCRIPT_AUDIT이 `RESULT_KEY_SCHEMA`를 키 이름만, 값 없이 보고한다.

17.2 G8 승인문

- `VIEW_KEYS`는 `RESULT_KEY_SCHEMA`의 키 경로 중에서 승인 전에 열거해 고정한다.
- 실제 결과를 연 뒤 같은 gate에서 범위를 바꾸거나 넓히지 않는다.
- 허용 후보:
  - 셀별 `comparable_to_A0`, 최종 자산, 기간 수익률, 연환산 값 또는 INVALID와 그 사유, MDD, 기준 도달 시각, 거래 수, 주문 거부·dust 라벨
  - 매수보유 비교와 비교 불가 사유
  - overlay C 요약
- 비허용:
  - 일별 행과 원장 전체 덤프(별도 승인이 필요하다)
  - 가공 통계, 그래프, 순위, 외삽
  - 해석적 결론과 채택 판단

17.3 G8 절차 (`view` 하위 명령, 직접 실행 1회)

1. `result.json`의 SHA-256 = `RESULT_SHA256`, COMPUTE SUMS의 SHA-256 = `COMPUTE_SUMS_SHA256`인지 다시 대조한다. 다르면 값을 표시하지 않고 STOP이다.
2. 실제 결과의 키 구조를 `RESULT_KEY_SCHEMA`와 기계적으로 비교한다. 출력은 일치 여부와, 불일치 시 빠지거나 더해진 키 이름뿐이다. 불일치면 값을 표시하지 않고 STOP이다.
3. 라벨 전체(결과의 `labels`), §6.4 한계 문구, 고정 문구 "평가 기간 = M20 선택 표본. 수익성·채택·실거래 근거 아님"을 표시한다.
4. `VIEW_KEYS` 값만 JSON 그대로 표시한다. 없는 키는 "없음"으로 보고하고 다른 키로 대체하지 않는다.

17.4 열람 전 출력 제한

G7까지는 식별값, 건수, 품질 판정, 날짜만 출력한다. 가격·수익률·성과는 출력하지 않는다.

## 18. COMPLETE (G9)

종결 보고에 넣을 내용:

- 식별값: EXEC_COMMIT, EXEC_TREE, MAIN_REFERENCE, C1, `CODE_SUMS_SHA256`, 입력 `pull.json` SHA-256, `PREPARE_RECORD_SHA256`, `PREPARE_SUMS_SHA256`, `bars_sha256`, `RESULT_SHA256`, `COMPUTE_SUMS_SHA256`, 감시 디렉터리별 감시 기록 SHA-256과 분류
- §6.4 한계 문구
- §8.4 감시자 import 위치의 한계
- 실패·STOP·정정·절차 이탈 전부
- 예산 소비: IA, LC, PRECHECK, PREPARE, COMPUTE 시도와 소비 여부, RESULT_VIEW
- 보존 상태와 미확인 항목

추가로:

- 새 계산이나 결과 재열람은 하지 않는다.
- 계약 branch의 push·PR·merge는 이 task 범위가 아니다(§2.2).

## 19. 예산

| 항목 | 한도 |
|---|---|
| IA | 3 |
| LC 라운드 | 4 (G1과 G3 합계) |
| G0a 원격 main 읽기 | 1 |
| WATCH_ROOT `mkdir` | 1 (G4, 승인 시) |
| PRECHECK 감시 실행 | 1. `NOT_STARTED`·`KILLED_BEFORE_RESUME`이면 새 승인으로 재시도 1 |
| PREPARE 감시 실행 | 1 + 재시도 1 (§12.6) |
| COMPUTE 시도 | 1 + 미소비 실패 시 재시도 1 (§13.5) |
| `watchcheck` | 감시 실행마다 1. 재실행 없음 |
| RESULT_VIEW (`view`) | 1 |

## 20. STOP 조건

아래 중 하나라도 생기면 즉시 STOP한다.

- 식별값 불일치: HEAD, tree, MAIN_REFERENCE tree, import 위치, `explore_1m.py` 해시, CODE SUMS, 입력 목록·해시, 기록·SUMS·bars·GRID·결과 해시, 감시 기록 해시
- 역할 경로 위반, reparse point, 역할 간 겹침, 출력 대상이 이미 있음, OUT_ROOT·WATCH_ROOT 존재 여부가 승인과 다름
- 품질 판정 거짓
- 감시 분류가 `SUCCESS`가 아님(§10.5), `watchcheck` 실패
- LC 실패, 예산 초과
- guard deny, 승인 창 거절, 예상하지 못한 승인 창, hook 오류, 도구 실패
- EXEC_WORKTREE나 CONTRACT_WORKTREE에 예상 밖의 tracked·untracked 변경
- stage, 감시 디렉터리, WATCH_ROOT 안에 허용 목록 밖 항목(임시 파일 포함). 그 항목은 삭제하지 않고 보존한다
- 허용 목록 밖 값의 화면 출력

STOP 뒤에는 추가 호출 없이, 이미 확보한 근거로만 보고한다. 되돌리기·정리 명령은 쓰지 않는다.

## 21. 보존

정리·삭제·변경하지 않는 대상:

- 다른 branch·worktree
- `C:/MoneyLab`의 미커밋 파일과 venv
- precheck worktree와 그 venv. venv는 실행에만 쓰고 수정하지 않는다.
- `C:/mltmp/order-constraint-01*`, `C:/mltmp/explore-1m-01-review/*`, `C:/mltmp/explore-1m-01-run-review/*`
- EXPLORE-1M-01의 RUNTMP `LC-1`, `LC-3`, `LC-4`, `LC-5`
- 실패 stage, 부분 산출물, `error.txt`, 숨김 임시 디렉터리
- 이번 프로세스가 만든 `data`, `data/processed`, OUT_ROOT, WATCH_ROOT
- 모든 감시 디렉터리와 그 감시 기록
- GOLDEN과 동결 연구, precheck `data/**`

## 22. 증거 등급과 보고

- 보고 값마다 등급을 붙인다.
  - `GIT_VERIFIABLE`: SHA, tree, blob, 커밋된 문서의 문구
  - `CLAUDE_REPORTED`: Claude가 실행한 확인·시험·해시
  - `INDEPENDENT`: 사용자 등 제3자의 재확인
- Claude가 실행한 결과를 `INDEPENDENT`로 쓰지 않는다.
- gate 보고는 채팅으로만 한다.

## 23. 미결과 해소 항목

| ID | 상태 |
|---|---|
| R-1 | 본문 고정: UNVERIFIED_ACCEPTED (§6.4, 이 RUN 한정). 계산 방식은 미확인으로 남는다 |
| U-8 | 관측 한계로 유지한다. 외부 스크립트나 감시자 실행 시 `untracked-script`·`inline-code` 등 승인 창이 뜰 수 있다. guard 동작을 알아보려고 시험 호출을 하지 않는다. 예상하지 못한 승인 창이 뜨면 STOP한다 |
| U-9 | 미결. hour pull의 `timestamp` null 행 존재 여부. 품질 함수가 정한 대로 처리하고 건수만 보고한다 |
| U-10 | 해소(CLAUDE_REPORTED, merge `dce0b86`). `endpoints.validate_market`은 `re` 정규식 `^[A-Z]{2,10}-[A-Z0-9]{1,20}$` 검사만 한다. `storage.atomic.sha256_file`은 `open(path, "rb")`로 읽기만 한다. 둘 다 쓰기·네트워크가 없다 |
| U-11 | 해소(CLAUDE_REPORTED, merge `dce0b86`). `CHECK_SUMMARY_KEYS`는 `pull_id`, `pull_json_sha256`, `interval`, `provenance`, `market`, `requested_start`, `requested_end`, `status`, `verify_ok`, `reached_earliest`, `first_start`, `duplicates_conflicting`, `duplicates_identical`, `invalid`, `excluded_out_of_range`, `at_or_after_requested_end`이다. `pull_dir`(절대 경로)는 없다 |
| U-12 | 해소(CLAUDE_REPORTED, merge `dce0b86` 소스 읽기). 감시자는 runwatch로 정했다. CLI 인자, 감시 기록, 작업 객체 종료, `termination` 의미는 §10에 적었다. 실행으로 관측하지는 않았다 |
| U-14 | 감시자 프로세스의 import 위치는 직접 관측하지 않는다(§8.4) |
| U-15 | `storage.atomic`이 감시 디렉터리에 임시 파일을 남기는지 소스를 읽지 않았다. 남으면 삭제하지 않고 보존하며 그 실행을 STOP으로 분류한다(§5.4, §10.4, §20) |
| U-16 | 손자 프로세스의 작업 객체 귀속과 강제 종료는 Windows 동작에 근거한다. G1의 T-RUN-WATCH-LIVE에서 합성으로만 확인한다 |
| U-17 | hook 시간 초과 2건(검토 단계)의 원인은 미확인이다. §2.5를 적용한다 |
| R-6 | 소스상 해소(CLAUDE_REPORTED). 재생 경로(`pull_candles` + `StoredPageClient`, sink 없음)와 `verify_candle_pull`에는 쓰기·네트워크가 없다. U-10으로 남은 부분도 해소됐다. 실행으로 관측하지는 않았다 |
| OUT_ROOT | 존재 여부를 확인하지 않았다. G4에서 확인하고, G5 승인의 `OUT_ROOT_CREATE`로 처리한다 |
| WATCH_ROOT | 존재 여부를 확인하지 않았다. G4에서 확인하고 `WATCH_ROOT_CREATE`로 처리한다 |
| 결과 키 구조 | G1 시험과 G2 보고로 `RESULT_KEY_SCHEMA`를 고정한다(§17.1) |

## 부록 A. 입력 디렉터리의 정확한 항목

A.1 day `day_KRW-BTC_20261119T190841411418Z`

- 디렉터리: `pages`
- 파일 27개:
  - `pull.json`
  - `pages/NNNN.json`, `pages/NNNN.meta.json` (NNNN = 0000부터 0012까지 13개 각각)

A.2 hour `hour_KRW-BTC_20261120T120317568468Z`

- 디렉터리: `pages`
- 파일 575개:
  - `pull.json`
  - `pages/NNNN.json`, `pages/NNNN.meta.json` (NNNN = 0000부터 0286까지 287개 각각)

A.3 형식

NNNN은 0으로 채운 4자리 10진수다. 위 목록 외의 파일·디렉터리·링크가 있으면 불일치다.
