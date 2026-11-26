# Work Order: AUTO-08-FIRST-USE — controlled_read 최초 실사용 1회

이 파일은 불변이다. 발행(C1) 후 수정하지 않는다. 계약 변경은 docs/tasks/AUTO-08-FIRST-USE/ERRATA-<NNN>.md(ACCEPTED)로만 한다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: AUTO-08-FIRST-USE
TASK_ID: AUTO-08-FIRST-USE
TITLE: 지정 세션 하나의 bounded prefix에 대한 controlled_read PRECHECK 1회와 RUN 1회
VERSION: 1.0
STATUS: ISSUED
CANONICAL_BASE_SHA: b88cb267ed993ddf55657518a37b03b924fcce27
CANONICAL_BASE_TREE: fe3de24c2394a894d16e62070827695a81cfa706 (AUTO-09 사후 감사에서 merge b88cb267…와 E2 326fc498…의 tree가 같다고 확인된 값)
FETCH_MAIN: NO
TARGET_BRANCH: codex/auto-08-first-use
TARGET_WORKTREE: C:/MoneyLab-auto-08-first-use (계약 보관 전용)
SESSION_ROOT: C:/MoneyLab-auto-09 (하네스 세션 루트. /status의 cwd)
EXECUTION_CWD: C:/MoneyLab-auto-09 (PRECHECK·RUN·STATUS를 실행할 때 셸의 작업 디렉터리)
EXECUTION_BRANCH: codex/auto-09-controlled-read-precheck
EXECUTION_HEAD: 326fc4985f1118b1a0a1c81d197babff5d2dce72
EXECUTION_TREE: fe3de24c2394a894d16e62070827695a81cfa706
GUARD_CONTENT_SHA256: 313f7fdd69e9407d2b536f346e5748474a20c314e06917a8848a30ea5635f53c (EXECUTION_HEAD:.claude/hooks/guard.py 내용)
CHECK_PYTHON: C:/MoneyLab-auto-09/.venv/Scripts/python.exe
PRESERVE_PROGRAM_PATH: C:/Users/USER/.codex/visualizations/2026/11/10/01a1c608-854b-77c3-9025-e5fba3a281a8/MoneyLab-approvals/AUTO-08-FIRST-USE/preserve_check.py
PRESERVE_PROGRAM_SHA256: c0a7a179998c755154be688ad82773d308a11b4de874dcd77ab48440b38f9468 (7704바이트, LF 238)
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: 해당 없음 (이 Work Order에는 PUSH·PR·MERGE가 없다)
REQUIRED_CI_CHECKS: NONE
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE

## GATE_SEQUENCE

GATE_SEQUENCE: WORKSPACE_SETUP -> HOOK_CHECK -> D17B_DECISION(사용자 단계) -> PRECHECK -> PRECHECK_RESULT_ACCEPTANCE(사용자 단계) -> RUN -> STATUS(선택) -> COMPLETE

## GATE_TRANSITION_RULES

- 한 번에 한 gate씩 전진한다. 각 gate에는 그 gate를 실행하는 세션에서 사용자가 보낸 승인 원문이 있어야 한다. 원문을 확인할 수 없으면 STOP한다.
- WORKSPACE_SETUP부터 RUN·STATUS까지는 같은 Claude 세션에서 한다. 세션이 바뀌면 이전 세션의 승인, 화면 확인, D17B_DECISION은 이어지지 않으며 HOOK_CHECK부터 다시 한다.
- 과거 세션(AUTO-08-CONTROLLED-READ, AUTO-09-CONTROLLED-READ-PRECHECK 포함)의 hook 증거는 이번 세션의 증거를 대신하지 않는다.
- 후퇴와 재실행은 없다. 다시 하려면 ACCEPTED ERRATA나 새 Work Order가 필요하다.
- 사용자 단계에서 Claude는 아무 도구도 호출하지 않는다.
- 자동 전진은 없다. 각 gate의 PASS 조건 중 하나라도 미확인이면 보고하고 멈춘다.

## AUTHORIZATION_MODEL

- 이 Work Order는 각 gate의 최대 범위만 정한다. 실행 승인이 아니다.
- 변경·실행에는 (1) 이 Work Order의 gate 범위 (2) 해당 gate의 사용자 승인 원문 (3) 도구 권한 창과 guard 판정이 모두 있어야 한다. 어느 하나가 다른 것을 대신하지 않는다.
- 승인 메시지 1건은 해당 호출 1회만 승인한다. PRECHECK 승인은 RUN을, RUN 승인은 STATUS를 승인하지 않는다.
- 프로그램은 승인을 보지 못하고 인증하지도 못한다. 대조는 Claude가 절차로 한다(docs/agent_workflow.md 제한 읽기 CLI 절).
- 판정 기준(EXIT_CRITERIA):
  - 출력 기반 확인은 계약에 적힌 기대 출력과 도구 오류 표시 없음으로 판정한다.
  - Git ref 부재 확인(WS-1 `show-ref --verify --quiet`, 기대 종료 코드 1)은 도구가 명시적으로 표시한 `Exit code 1`로만 판정한다. 표시가 없으면 부재라고 판정하지 않고 STOP한다.
  - 경로 부재 확인(WS-1, WS-3, RN)은 PATH_ABSENCE_PROGRAM 요건의 판정 기준으로만 판정한다. `test -e` 같은 종료 코드 기반 경로 확인은 쓰지 않는다.
  - 검사 프로그램(CHECK_PROGRAM, PRESERVE_PROGRAM, PATH_ABSENCE_PROGRAM)은 각 요건 절의 판정 기준으로 판정한다.
  - 프로세스 종료 코드가 표시되면 별도로 기록한다. Git ref 부재 확인 밖에서 0이 아닌 종료 코드가 표시되면 실패다.
  - 프로세스 종료 코드가 표시되지 않았다는 사실만으로 실패나 STOP을 만들지 않는다. 그렇다고 종료 코드 0이 입증됐다고 쓰지 않는다. 미표시는 검증 한계로 보고한다.
  - JSON exit_code는 프로그램이 보고한 값이며, OS 프로세스 종료 코드와 같다고 입증된 것이 아니다.

## INPUTS

이 문서와 Git에는 실제 PROJECT_KEY, SESSION, SELECTOR 값을 넣지 않는다. 자리표시자는 해당 gate 실행 전에 반드시 채워져 있어야 한다. 하나라도 비었거나 형식이 맞지 않으면 STOP한다.

- I-류(실행 입력, 현재 세션의 사용자 승인 메시지에만 고정):
  - <PROJECT_KEY>, <SESSION>: PRECHECK 승인과 RUN 승인에서 같은 값
  - <PROFILE>: ECON-FWD-M20-WO/1로 고정. ECON-FWD-M20-PREREG/1은 금지
  - <SELECTOR>: PRECHECK_RESULT_ACCEPTANCE에서 확정하고 RUN 승인에서 같은 값으로 쓴다
  - <ATTEMPT>, 각 <EXPIRES_UTC>: 해당 실행 직전에 사용자가 정한다
- U-류(미확정 사실, gate에서 고정하거나 측정한다. 이 문서에는 값이 없다):
  - <WO_SOURCE>, <WO_SHA256>, <CHECK_PROGRAM>과 그 sha256, <PATH_ABSENCE_PROGRAM>과 그 sha256: WORKSPACE_SETUP 승인. PRESERVE_PROGRAM은 Metadata의 PRESERVE_PROGRAM_PATH·PRESERVE_PROGRAM_SHA256으로 고정한다.
  - <BASELINE_SHA256>, <BASELINE_COUNT>: WS-2 보고
  - <C1>: WS-5 보고
  - PRECHECK 출력값: PC 보고
- 실행 전 사용자 확인(필수): 대상 세션이 지금 기록 중이 아니라는 사용자 확인. PRECHECK 승인 메시지에 `TARGET_NOT_ACTIVE=CONFIRMED`로 적는다.

## AUTHORIZATION_FORMS

- WORKSPACE_SETUP(아래 줄과 CHECK_PROGRAM·PATH_ABSENCE_PROGRAM 원문 블록):
  `GATE_AUTHORIZATION: AUTO-08-FIRST-USE WORKSPACE_SETUP WO_SHA256=<64hex> WO_SOURCE=<두 worktree 밖의 절대 경로> CHECK_PROGRAM_SHA256=<64hex> PRESERVE_PROGRAM_SHA256=c0a7a179998c755154be688ad82773d308a11b4de874dcd77ab48440b38f9468 PATH_ABSENCE_PROGRAM_SHA256=<64hex>`
  이어서 `CHECK_PROGRAM:`과 `PATH_ABSENCE_PROGRAM:` 블록에 각 프로그램 원문 전체를 적는다. PRESERVE_PROGRAM은 원문 블록 대신 PRESERVE_PROGRAM_PATH의 고정 파일을 쓴다. 이 승인은 WS-2·WS-6의 PRESERVE_PROGRAM 파일 실행, WS-4의 CHECK_PROGRAM 실행, WS-1·WS-3의 PATH_ABSENCE_PROGRAM 실행을 각 1회 승인한다.
- HOOK_CHECK:
  `GATE_AUTHORIZATION: AUTO-08-FIRST-USE HOOK_CHECK WO@<C1>`
  이 승인은 HC의 CHECK_PROGRAM GUARD 모드 실행 1회를 포함한다. 프로그램 원문은 WORKSPACE_SETUP 승인 원문과 같아야 하며(sha256 = CHECK_PROGRAM_SHA256), 그 원문을 현재 세션에서 확인할 수 없으면 STOP한다.
- D17B_DECISION(사용자 단계, 아직 내려지지 않음):
  `D17B_DECISION: AUTO-08-FIRST-USE WO@<C1> EVIDENCE=UI_STATUS_HOOKS+SETTINGS_DECL+GUARD_HASH DIRECT_PATH_OBSERVATION=NOT_VERIFIED DECISION=<ACCEPT_AS_OPERATIONAL_CHECK|REQUIRE_MORE_EVIDENCE>`
  Work Order 작성·발행·수락, HOOK_CHECK 통과, 그 밖의 어떤 메시지도 이 결정으로 취급하지 않는다.
- PRECHECK(두 줄 모두 필요):
  `GATE_AUTHORIZATION: AUTO-08-FIRST-USE PRECHECK WO@<C1> TARGET_NOT_ACTIVE=CONFIRMED EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
  `CONTROLLED_READ_PRECHECK_AUTHORIZATION: AUTO-09-CONTROLLED-READ-PRECHECK TASK=AUTO-08-FIRST-USE PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> PROFILE=ECON-FWD-M20-WO/1 EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
- PRECHECK_RESULT_ACCEPTANCE(사용자 단계):
  `PRECHECK_RESULT_ACCEPTANCE: AUTO-08-FIRST-USE WO@<C1> SELECTOR=<SELECTOR> PREFIX_SHA256=<64hex> VALUES_SHA256=<64hex> BYTES=<int> LF=<int>`
- RUN(두 줄 모두 필요):
  `GATE_AUTHORIZATION: AUTO-08-FIRST-USE RUN WO@<C1> ATTEMPT=<NNN> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
  `CONTROLLED_READ_AUTHORIZATION: AUTO-08-CONTROLLED-READ TASK=AUTO-08-FIRST-USE PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> SELECTOR=<SELECTOR> PROFILE=ECON-FWD-M20-WO/1 ATTEMPT=<NNN> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
  이 승인은 RN의 PATH_ABSENCE_PROGRAM 실행 1회를 포함한다. 프로그램 원문은 WORKSPACE_SETUP 승인 원문과 같아야 하며(sha256 = PATH_ABSENCE_PROGRAM_SHA256), 그 원문을 현재 세션에서 확인할 수 없으면 STOP한다.
- STATUS(선택):
  `GATE_AUTHORIZATION: AUTO-08-FIRST-USE STATUS WO@<C1> ATTEMPT=<NNN> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
- COMPLETE:
  `GATE_AUTHORIZATION: AUTO-08-FIRST-USE COMPLETE WO@<C1>`
- 대조 규칙:
  - 원문이 현재 세션에 있는지와 고정 토큰을 확인한다.
  - 필드를 CLI 인자와 문자열 완전 일치로 대조한다. PRECHECK는 4개, RUN은 6개다.
  - 모든 EXPIRES_UTC가 호출 직전 UTC보다 늦어야 한다.
  - PRECHECK와 RUN의 PROJECT_KEY·SESSION·PROFILE이 서로 같아야 한다.
  - RUN의 SELECTOR는 수락된 SELECTOR와 같아야 한다.
  - 두 RUN 줄의 ATTEMPT가 같아야 한다.
  - 실행할 CHECK_PROGRAM·PATH_ABSENCE_PROGRAM 원문의 UTF-8 바이트 sha256이 각 승인 값과 같아야 한다. PRESERVE_PROGRAM_PATH 파일의 sha256은 실행 직전마다 PRESERVE_PROGRAM_SHA256과 같아야 한다.
  - 하나라도 어긋나면 STOP한다.

## ABSOLUTE_RULES

ABSOLUTE_RULES: 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, 고정·사전등록 계약)을 참조한다. 복제하지 않는다.

## GOAL

GOAL: AUTO-08 D17의 최초 실사용 조건을 절차로 거쳐, 지정 세션 하나의 bounded prefix에서 ECON-FWD-M20-WO/1 후보의 발행값(sha256, bytes, lf)을 1회 계산한다. 본문은 출력하거나 저장하지 않는다.

## BACKGROUND

BACKGROUND:
- AUTO-08-CONTROLLED-READ(PR #56)는 run·status와 D17(최초 실사용 조건: (a) 실제 형식 호환성, (b) 활성 hook 경로와 적용 guard 코드 확인, (c) D3 형식의 별도 승인)을 정했다.
- AUTO-09-CONTROLLED-READ-PRECHECK(PR #57, merge b88cb267ed993ddf55657518a37b03b924fcce27, E2 326fc4985f1118b1a0a1c81d197babff5d2dce72)는 precheck를 추가했다.
- AUTO-09의 종결 한계와 위반 기록, 모든 과거 기록은 그대로 유지한다. 연구 공개 백업 보류도 유지한다. 이 task는 그것들을 바꾸거나 재평가하지 않는다.

## DIRECTORIES

- 하네스 세션 루트는 SESSION_ROOT이며 이 task 동안 바뀌지 않는다. 이 task는 디렉터리 접근 설정을 바꾸지 않는다.
- 셸의 작업 디렉터리(셸 cwd)는 `pwd -W`로 확인하는 별개의 값이다. 세션 루트를 근거로 셸 cwd를 추정하지 않는다.
- 모든 명령은 셸 cwd가 C:/MoneyLab-auto-09인 상태에서 독립 호출로 실행한다.
- 예외는 두 가지다. (1) WS-5c의 단일 호출 `cd C:/MoneyLab-auto-08-first-use && git commit …`: 이 호출 안에서만 cd가 성공했을 때 git commit이 계약 worktree에서 실행된다. (2) WS-5b·WS-5e에 적힌 `git cat-file blob … | sha256sum` 호출: blob 내용 SHA-256 확인에만 쓴다.
- 그 호출 뒤 셸 cwd가 C:/MoneyLab-auto-09가 아니면 허용되는 것은 복귀 절차(WS-5d)뿐이다.
- PC·RN·ST 직전에는 `pwd -W` → `C:/MoneyLab-auto-09`를 확인한다. 다르면 STOP한다.

## EVIDENCE_CLASSES (hook)

- H1 사용자 화면 확인(INDEPENDENT):
  - 현재 세션 /status의 cwd C:/MoneyLab-auto-09
  - /hooks의 1 hook on 1 event, PreToolUse, 출처 Project settings (.claude/settings.json), 상태 메시지 MoneyLab guard
  - matcher Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit|Read|Grep
  - command `timeout -k 1 8 "${CLAUDE_PROJECT_DIR}/.venv/Scripts/python.exe" "${CLAUDE_PROJECT_DIR}/.claude/hooks/guard.py" || exit 2`
  - 등록된 hook의 화면 확인이다. 변수 전개값과 실제 호출 경로의 관측이 아니다.
- H2 settings 선언(GIT_VERIFIABLE): SESSION_ROOT의 .claude/settings.json 내용이 EXECUTION_HEAD와 같고, PreToolUse 선언이 H1과 같다.
- H3 guard 파일 해시(CLAUDE_REPORTED, 기준값 GIT_VERIFIABLE): SESSION_ROOT의 .claude/hooks/guard.py를 CRLF만 LF로 바꾼 뒤 CR이 0이고, 그 sha256이 GUARD_CONTENT_SHA256과 같다.
- H4 실제 호출 경로 직접 관측: 미확인. 이 Work Order는 H4를 얻는 실험, 로그·debug·세션 기록 검색을 허용하지 않는다.
- H1–H3의 결합을 D17(b)의 운영상 확인으로 받아들일지는 D17B_DECISION으로 사용자가 정한다. 이 Work Order는 그 결합이나 위험 수락만으로 D17(b)가 충족됐다고 판정하지 않는다.

## CHECK_PROGRAM 요건 (원문·입력·기준값은 실행 승인에서 고정)

- 실행 형태(독립 호출, 승인된 원문을 표준 입력으로 전달, 프로그램 파일 없음):
  - 계약 모드: `C:/MoneyLab-auto-09/.venv/Scripts/python.exe -I -B - CONTRACT <WO_SOURCE> <저장 경로> <WO_SHA256>`
  - guard 모드: `C:/MoneyLab-auto-09/.venv/Scripts/python.exe -I -B - GUARD C:/MoneyLab-auto-09/.claude/hooks/guard.py 313f7fdd69e9407d2b536f346e5748474a20c314e06917a8848a30ea5635f53c`
- 공통:
  - 표준 라이브러리만 쓴다. 입력 파일을 바이너리로 읽기만 한다.
  - 파일 쓰기·이동·삭제·자동 정정, 네트워크, 하위 프로세스가 없다.
  - 파일 원문·본문·줄 내용을 출력하지 않는다. 출력은 아래 항목의 짧은 key=value 줄뿐이다.
- 계산(파일별):
  - W = 원바이트의 sha256
  - S = 원바이트에서 CRLF(0x0D 0x0A)만 LF(0x0A)로 바꾼 바이트의 sha256
  - CR_RAW = 원바이트의 CR 수, CR_REMAIN = 치환 뒤 남은 CR 수. CR_REMAIN > 0이면 모든 모드에서 위반이다.
- 계약 모드 판정(WO_SOURCE와 저장 파일 모두):
  - 저장 파일의 W = S = WO_SHA256, WO_SOURCE의 S = WO_SHA256
  - UTF-8 strict 디코딩 성공, BOM(EF BB BF) 없음, 탭 0, U+00A0 0, 줄 끝 공백(공백·탭이 LF 바로 앞에 있는 줄) 0
  - 파일이 LF로 끝나고, 끝의 연속 LF가 정확히 1개
  - 출력 항목: 파일별 W, S, CR_RAW, CR_REMAIN, UTF8_STRICT, BOM, TAB, NBSP, TRAILING_WS_LINES, FINAL_LF, 그리고 RESULT
- guard 모드 판정:
  - CRLF 작업 사본을 허용한다. S = GUARD_CONTENT_SHA256이고 CR_REMAIN = 0(단독 CR 없음)이어야 한다.
  - 탭·공백·인코딩 검사는 하지 않는다.
  - 출력 항목: W, S, CR_RAW, CR_REMAIN, RESULT
- 종료 코드(프로그램 설계값): 통과 0, 위반 3, 사용 오류 2.
- 통과 판정(EXIT_CRITERIA): 해당 모드의 출력 항목이 모두 있고, 모든 검사 항목이 충족되고(…_EQ_… 및 …_ZERO·…_OK 항목 YES), RESULT=PASS이며, 도구 오류·실패 종료 보고·예외·stderr 오류가 없을 때 통과다. 표시된 프로세스 종료 코드는 별도로 기록하고, 미표시는 검증 한계로 보고한다.

## PRESERVE_PROGRAM 요건 (고정 파일 PRESERVE_PROGRAM_PATH, sha256 PRESERVE_PROGRAM_SHA256)

- 실행 형태(독립 호출, 고정 파일 실행, 표준 입력 전달 없음):
  - BEFORE: `C:/MoneyLab-auto-09/.venv/Scripts/python.exe -I -B C:/Users/USER/.codex/visualizations/2026/11/10/01a1c608-854b-77c3-9025-e5fba3a281a8/MoneyLab-approvals/AUTO-08-FIRST-USE/preserve_check.py BEFORE`
  - AFTER: `C:/MoneyLab-auto-09/.venv/Scripts/python.exe -I -B C:/Users/USER/.codex/visualizations/2026/11/10/01a1c608-854b-77c3-9025-e5fba3a281a8/MoneyLab-approvals/AUTO-08-FIRST-USE/preserve_check.py AFTER <WT_SHA256> <WT_COUNT> <REF_SHA256> <REF_COUNT> <EXEC_HEAD> <EXEC_TREE> <STATUS_LINES> <DIRECT_URL_SHA256> <PTH_SHA256> <C1>`
- 실행 전 확인: 각 실행 직전에 독립 호출 `sha256sum C:/Users/USER/.codex/visualizations/2026/11/10/01a1c608-854b-77c3-9025-e5fba3a281a8/MoneyLab-approvals/AUTO-08-FIRST-USE/preserve_check.py`의 출력 해시가 PRESERVE_PROGRAM_SHA256과 같아야 한다. 다르거나 확인할 수 없으면 실행하지 않고 STOP한다.
- PRESERVE_PROGRAM_FILE 한정 예외:
  - PRESERVE_PROGRAM_PATH는 C1 이전에 사용자 승인으로 최초 생성된 외부 파일이다. 이 Work Order는 그 최초 생성 1회, 읽기, 해시 확인, WS-2 BEFORE 1회와 WS-6 AFTER 1회 실행만 허용한다.
  - 이 파일의 수정·교체·삭제·이동, 같은 경로의 재작성, 다른 스크립트 실행은 금지한다.
- 읽는 대상(읽기 전용, 출력은 메모리에서만 다룬다):
  - `git -C C:/MoneyLab-auto-09 worktree list --porcelain`
  - `git -C C:/MoneyLab-auto-09 for-each-ref "--format=%(objectname) %(refname) %(symref)" refs/heads refs/remotes refs/tags`
  - C:/MoneyLab-auto-09의 HEAD, tree, `status --porcelain=v1 --untracked-files=all` 줄 수
  - C:/MoneyLab-auto-09/.venv/Lib/site-packages/moneylab-0.3.0.dist-info/direct_url.json과 __editable__.moneylab-0.3.0.pth의 원바이트 sha256
- 정규화:
  - worktree 목록은 빈 줄로 나눈 항목 단위로, ref 목록은 줄 단위로 정렬한다.
  - 각 항목을 LF로 이어 붙이고 끝에 LF 1개를 붙인 바이트의 sha256(WT_SHA256, REF_SHA256)과 항목 수(WT_COUNT, REF_COUNT)를 계산한다.
  - origin/HEAD는 해석값(objectname)과 심볼릭 대상(symref)이 한 줄에 함께 들어가므로 둘 다 비교 대상이다.
- BEFORE 출력: WT_SHA256, WT_COUNT, REF_SHA256, REF_COUNT, EXEC_HEAD, EXEC_TREE, STATUS_LINES, DIRECT_URL_SHA256, PTH_SHA256 전체 값.
- AFTER 입력의 출처:
  - BEFORE 9개 값은 현재 세션의 WS-2 도구 출력에 그대로 나온 전체 값만 쓴다.
  - C1은 현재 세션의 WS-5e `git -C C:/MoneyLab-auto-08-first-use rev-parse HEAD` 출력에 그대로 나온 40자리 값만 쓴다.
  - 기억, 요약, 보고 문장, 축약형으로 값을 채우지 않는다. 현재 세션의 원출력에서 전체 값을 확인할 수 없으면 AFTER를 실행하지 않고 STOP한다.
- AFTER 판정:
  - 현재 worktree 목록에서 다음 항목을 정확히 1개 찾아 제거한다: worktree C:/MoneyLab-auto-08-first-use, HEAD <C1>, branch refs/heads/codex/auto-08-first-use.
  - 현재 ref 목록에서 다음 줄을 정확히 1개 찾아 제거한다: `<C1> refs/heads/codex/auto-08-first-use `(symref 빈 값).
  - 제거한 뒤의 목록 sha256·항목 수가 입력의 WT_SHA256·WT_COUNT, REF_SHA256·REF_COUNT와 같아야 한다.
  - EXEC_HEAD, EXEC_TREE, STATUS_LINES, 두 메타데이터 sha256이 입력과 같아야 한다.
  - origin/main과 origin/HEAD의 변화는 허용하지 않는다(FETCH_MAIN: NO).
- AFTER 출력:
  - 허용 두 항목의 발견 여부와 내용
  - 제거한 뒤의 sha256·항목 수, 항목별 일치 여부, RESULT
  - BEFORE 목록을 보관하지 않으므로 설명되지 않는 차이는 "UNEXPLAINED_DIFF=<목록 이름>"으로만 보고한다. 차이를 추정으로 통과시키지 않는다.
- 종료 코드(프로그램 설계값): 일치 0, 불일치 3, 사용 오류 2.
- 통과 판정(EXIT_CRITERIA): 출력이 완전하고 도구 오류·실패 종료 보고·예외·stderr 오류가 없을 때, 다음을 만족하면 통과다. 표시된 프로세스 종료 코드는 별도로 기록하고, 미표시는 검증 한계로 보고한다.
  - BEFORE: 9개 값이 모두 전체 형식(64자리 hex, 정수, 40자리 hex)으로 있고 RESULT=RECORDED
  - AFTER: ALLOWED_WORKTREE_FOUND=1, ALLOWED_REF_FOUND=1, 모든 …_MATCH 항목 YES, UNEXPLAINED_DIFF 없음, RESULT=MATCH

## PATH_ABSENCE_PROGRAM 요건 (원문은 WORKSPACE_SETUP 승인에서 고정)

- 실행 형태(독립 호출, 승인된 원문을 인용 heredoc으로 표준 입력에 전달, 프로그램 파일 없음):
  `C:/MoneyLab-auto-09/.venv/Scripts/python.exe -I -B - <정확한 경로 1개>`
- 허용 인자(해당 gate에 명시된 정확한 경로 하나만):
  - WS-1: `C:/MoneyLab-auto-08-first-use`
  - WS-3: `C:/MoneyLab-auto-08-first-use/docs/tasks/AUTO-08-FIRST-USE`
  - RN: `data/processed/controlled_read/AUTO-08-FIRST-USE/<NNN>` (셸 cwd C:/MoneyLab-auto-09 확인 뒤, <NNN>은 RUN 승인의 ATTEMPT)
- 동작:
  - 인자 경로에 os.lstat을 1회 적용한다. 링크 대상이나 디렉터리 내용은 읽지 않는다.
  - lstat이 성공하면(파일·디렉터리·끊긴 링크 포함) `PATH_STATE=PRESENT`를 출력하고 종료 코드 3으로 끝난다.
  - FileNotFoundError만 `PATH_STATE=ABSENT`로 출력한다.
  - 그 밖의 OSError(권한 등)는 `PATH_STATE=QUERY_ERROR`와 `ERROR_TYPE=<예외 이름>`을 출력하고 종료 코드 2로 끝난다. 부재로 바꾸지 않는다.
  - 파일 생성·쓰기, 네트워크, 하위 프로세스가 없다.
- 통과 판정(EXIT_CRITERIA): 출력이 `PATH_STATE=ABSENT` 한 줄로 완전하고, 도구 오류·실패 종료 보고·예외·stderr 오류가 없을 때만 부재 조건을 충족한다. `PATH_STATE=PRESENT`, `PATH_STATE=QUERY_ERROR`, 출력 불명은 STOP이다. 표시된 프로세스 종료 코드는 별도로 기록하고, 미표시는 검증 한계로 보고한다.

## ALLOWED_ACTIONS

- WORKSPACE_SETUP: WS 절의 명령, CONTRACT_CREATION_EXCEPTION, PRESERVE_PROGRAM_FILE 한정 예외
- HOOK_CHECK: HC 절의 읽기만
- PRECHECK: PC 절의 확인과 precheck 명령 1회
- RUN: RN 절의 확인과 run 명령 1회
- STATUS: ST 절의 status 명령 1회(선택)
- COMPLETE: 최종 보고

## WS (WORKSPACE_SETUP, SESSION_ROOT 세션)

각 명령은 독립 호출로 실행한다. 예외는 WS-5c의 단일 호출과 WS-5b·WS-5e의 `git cat-file blob … | sha256sum` 호출뿐이다. 판정은 AUTHORIZATION_MODEL의 EXIT_CRITERIA를 따른다.

WS-1 사전 조건. 하나라도 다르거나 확인할 수 없으면 STOP한다.
- `pwd -W` → C:/MoneyLab-auto-09
- `git -C C:/MoneyLab-auto-09 rev-parse --show-toplevel` → C:/MoneyLab-auto-09
- `git -C C:/MoneyLab-auto-09 rev-parse HEAD` → EXECUTION_HEAD, `git -C C:/MoneyLab-auto-09 rev-parse "HEAD^{tree}"` → EXECUTION_TREE
- `git -C C:/MoneyLab-auto-09 status --porcelain=v1 --untracked-files=all` → 빈 출력
- N1 `git -C C:/MoneyLab-auto-09 ls-remote origin refs/heads/main` → b88cb267ed993ddf55657518a37b03b924fcce27
- N2 `git -C C:/MoneyLab-auto-09 ls-remote origin refs/heads/codex/auto-08-first-use` → 빈 출력
- `git -C C:/MoneyLab-auto-09 cat-file -t b88cb267ed993ddf55657518a37b03b924fcce27` → 출력 `commit`. 다른 출력이나 오류면 STOP한다(FETCH_MAIN: NO).
- `git -C C:/MoneyLab-auto-09 rev-parse "b88cb267ed993ddf55657518a37b03b924fcce27^{tree}"` → CANONICAL_BASE_TREE
- `git -C C:/MoneyLab-auto-09 merge-base 326fc4985f1118b1a0a1c81d197babff5d2dce72 b88cb267ed993ddf55657518a37b03b924fcce27` → 출력 `326fc4985f1118b1a0a1c81d197babff5d2dce72`
- `git -C C:/MoneyLab-auto-09 show-ref --verify --quiet refs/heads/codex/auto-08-first-use` → 명시적으로 표시된 `Exit code 1`. 표시가 없으면 부재로 판정하지 않고 STOP한다.
- PATH_ABSENCE_PROGRAM(인자 `C:/MoneyLab-auto-08-first-use`) → PATH_ABSENCE_PROGRAM 요건의 통과 판정(`PATH_STATE=ABSENT`).
- WO_SOURCE: WO_SOURCE가 두 worktree 밖의 절대 경로임을 문자열로 확인하고, 독립 호출 `sha256sum <WO_SOURCE>`의 출력 해시가 WO_SHA256과 같아야 한다. 파일 유형은 ChatGPT의 일반 파일 확인(INDEPENDENT)으로 구분하며, 도구의 빈 출력을 test -f 성공으로 추정하지 않는다.

WS-2 PRESERVE_PROGRAM 파일 해시 확인 뒤 BEFORE → PRESERVE_PROGRAM 요건의 BEFORE 통과 판정. 출력된 9개 값 전체가 AFTER의 입력이다.

WS-3 `git -C C:/MoneyLab-auto-09 worktree add -b codex/auto-08-first-use C:/MoneyLab-auto-08-first-use b88cb267ed993ddf55657518a37b03b924fcce27`
- 확인: `git -C C:/MoneyLab-auto-08-first-use rev-parse HEAD` → BASE, `git -C C:/MoneyLab-auto-08-first-use status --porcelain=v1 --untracked-files=all` → 빈 출력, PATH_ABSENCE_PROGRAM(인자 `C:/MoneyLab-auto-08-first-use/docs/tasks/AUTO-08-FIRST-USE`) → PATH_ABSENCE_PROGRAM 요건의 통과 판정(`PATH_STATE=ABSENT`)

WS-4 계약 최초 작성(CONTRACT_CREATION_EXCEPTION):
- Read로 WO_SOURCE를 읽고, Write 1회로 C:/MoneyLab-auto-08-first-use/docs/tasks/AUTO-08-FIRST-USE/WORK_ORDER.md에 같은 문구를 쓴다. 덮어쓰기와 두 번째 Write는 금지한다.
- CHECK_PROGRAM 계약 모드(WO_SOURCE, 저장 경로, WO_SHA256) → CHECK_PROGRAM 요건의 통과 판정. 위반이면 고치지 않고 STOP한다.

WS-5 C1:
- 5a `git -C C:/MoneyLab-auto-08-first-use add -- docs/tasks/AUTO-08-FIRST-USE/WORK_ORDER.md`
- 5b `git -C C:/MoneyLab-auto-08-first-use diff --cached --name-status` → 출력은 상태 A와 경로 docs/tasks/AUTO-08-FIRST-USE/WORK_ORDER.md로 이루어진 한 줄이어야 한다. `git -C C:/MoneyLab-auto-08-first-use cat-file blob :docs/tasks/AUTO-08-FIRST-USE/WORK_ORDER.md | sha256sum` → WO_SHA256
- 5c commit(독립 명령 원칙의 명시적 예외, 정확히 이 단일 호출):
  `cd C:/MoneyLab-auto-08-first-use && git commit -m "docs(task): add AUTO-08-FIRST-USE work order" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"`
  - cd가 성공했을 때만 git commit이 계약 worktree에서 실행된다. 명령에 git commit이 그대로 드러나며, ASK 판정을 숨기는 다른 표기는 쓰지 않는다.
  - ASK 상태는 셋 중 하나로 보고한다.
    - ASK_OBSERVED: 승인 창이 나타났고 사용자가 승인했다는 관측이 있다.
    - ASK_ABSENT_OBSERVED: 사용자가 창이 나타나지 않았다고 확인했다.
    - ASK_UNVERIFIED: 에이전트가 창을 볼 수 없고 사용자 확인도 없다.
  - ASK_OBSERVED가 아니면 WS-5d의 cwd 복귀만 하고 멈춰 사용자 확인을 기다린다. commit을 다시 실행하지 않는다. ASK_UNVERIFIED를 승인 누락으로 확정하지 않는다. ASK_ABSENT_OBSERVED는 세 겹 승인 이탈 후보로 보고한다.
- 5d 셸 cwd 복귀: `pwd -W`
  - C:/MoneyLab-auto-09가 아니면 `cd C:/MoneyLab-auto-09`를 1회 실행하고 `pwd -W`를 다시 확인한다.
  - 그래도 다르면 STOP한다. 복귀 외의 작업은 하지 않는다.
- 5e 확인:
  - `git -C C:/MoneyLab-auto-08-first-use rev-parse HEAD` → C1(전체 값 보고), `git -C C:/MoneyLab-auto-08-first-use rev-parse "HEAD^"` → BASE
  - `git -C C:/MoneyLab-auto-08-first-use show --name-status --format= HEAD` → A 한 줄
  - `git -C C:/MoneyLab-auto-08-first-use cat-file blob HEAD:docs/tasks/AUTO-08-FIRST-USE/WORK_ORDER.md | sha256sum` → WO_SHA256
  - `git -C C:/MoneyLab-auto-08-first-use status --porcelain=v1 --untracked-files=all` → 빈 출력
- cat-file 파이프 한계: 파이프의 종료 상태는 sha256sum의 것이므로 git cat-file의 성공을 나타내지 않는다. 출력이 WO_SHA256과 같은 64자리 해시일 때만 통과로 본다. 빈 입력의 해시(e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855), 오류 출력, 불일치는 STOP이다.

WS-6 PRESERVE_PROGRAM 파일 해시 확인 뒤 AFTER(입력은 PRESERVE_PROGRAM 요건의 "AFTER 입력의 출처"를 따른다) → PRESERVE_PROGRAM 요건의 AFTER 통과 판정. 허용 차이는 새 계약 worktree 항목과 task branch ref 두 개뿐이다.

WS 공통:
- C:/MoneyLab-auto-08-first-use에는 venv를 만들지 않고, Claude 세션을 시작하지 않고, controlled_read를 실행하지 않는다.
- push·PR은 없다. AUTO-09 branch·worktree·설치·코드는 바꾸지 않는다. 디렉터리 접근 설정은 바꾸지 않는다.

## CONTRACT_CREATION_EXCEPTION

- 대상: TARGET_WORKTREE의 docs/tasks/AUTO-08-FIRST-USE/WORK_ORDER.md 한 파일
- 허용 행위: WORKSPACE_SETUP 안에서, 파일이 없을 때 1회만 생성(WS-4), 그 경로만 stage(WS-5a), C1 커밋 1회(WS-5c)
- 이 예외는 ALLOWED_FILES가 아니다. 구현 변경 허용이 아니며, 그 밖의 gate에는 적용되지 않는다.
- C1 이후 이 파일은 PROTECTED_FILES의 불변 보호 대상이다. 수정·재작성·삭제는 어떤 gate에서도 금지하고, 계약 변경은 ACCEPTED ERRATA로만 한다.

## HC (HOOK_CHECK, 읽기 전용)

- `pwd -W` → C:/MoneyLab-auto-09. show-toplevel, branch = EXECUTION_BRANCH, HEAD = EXECUTION_HEAD, tree = EXECUTION_TREE, 변경 0.
- 계약: `git -C C:/MoneyLab-auto-08-first-use rev-parse HEAD` = C1, 그 worktree가 clean, C1:WORK_ORDER.md 내용 sha256 = WO_SHA256.
- H2: Read로 .claude/settings.json의 PreToolUse 선언을 확인하고, `git -C C:/MoneyLab-auto-09 diff --name-only HEAD -- .claude` → 빈 출력이고 도구 오류 표시가 없어야 한다.
- H3: CHECK_PROGRAM guard 모드 1회 → CHECK_PROGRAM 요건의 통과 판정, S = GUARD_CONTENT_SHA256, CR_REMAIN = 0.
- H1: 사용자 화면 내용이 H2 선언과 같은지 대조한다.
- C:/MoneyLab-auto-09/.venv/Scripts/python.exe의 존재(Glob), 설치 메타데이터 두 파일이 C:/MoneyLab-auto-09를 가리키는지(Read).
- 보고: H1–H4를 구분해 적는다(H4 미확인). D17B_DECISION 전에는 READY_FOR_PRECHECK = NO로 보고한다.

## D17B_DECISION (사용자 단계)

- ACCEPT_AS_OPERATIONAL_CHECK: H1–H3을 D17(b)의 운영상 확인으로 받아들인다는 사용자 결정이다. H4가 관측됐다는 뜻이 아니며, 보고에서도 H4는 미확인으로 남긴다.
- REQUIRE_MORE_EVIDENCE: STOP. 추가 증거의 방법은 새 Work Order나 ACCEPTED ERRATA로만 정한다.
- 결정이 없으면 PRECHECK를 실행 가능 상태로 판정하지 않는다.

## PC (PRECHECK, 1회)

- 진입:
  - 같은 세션에서 DECISION=ACCEPT_AS_OPERATIONAL_CHECK가 있다.
  - 두 승인 줄(TARGET_NOT_ACTIVE=CONFIRMED 포함)이 대조를 통과했다.
  - HC의 SESSION_ROOT 확인과 `pwd -W` → C:/MoneyLab-auto-09를 다시 통과했다.
- 명령(정확히 이 형태, Bash 독립 호출, 앞뒤에 echo·파이프·wrapper 없음):
  `.venv/Scripts/python.exe -B -m moneylab.controlled_read precheck --task AUTO-08-FIRST-USE --project-key <PROJECT_KEY> --session <SESSION> --profile ECON-FWD-M20-WO/1`
- 읽기: 프로그램이 ~/.claude/projects/<PROJECT_KEY>/<SESSION>.jsonl 하나의 bounded prefix 전체를 읽는다(AUTO-08 D4·D5, ERRATA-001 E2).
- 쓰기: 없다. 본문 파일도 기록 파일도 만들지 않는다(AUTO-09 D3). 실행 직후 `git status --porcelain=v1 --untracked-files=all`이 빈 출력이어야 한다.
- 보고:
  - stdout의 precheck/1 JSON 전체를 그대로 적는다.
  - JSON의 exit_code(프로그램이 보고한 값)와 도구가 표시한 프로세스 종료 코드를 따로 적는다. 후자가 표시되지 않으면 "미표시"로 적는다.
  - stderr와 도구 오류·실패 종료 보고 유무를 적는다. 본문은 출력·저장하지 않는다.
- 진행 조건(모두 충족해야 PRECHECK_RESULT_ACCEPTANCE로 간다):
  - 잘리지 않은 stdout JSON 문서 전체
  - schema = moneylab.controlled_read.precheck/1, command = precheck, 고정 입력 필드(task_id, target.project_key, target.session_id, profile.id)가 승인값과 일치
  - status=PRECHECK_OK
  - JSON exit_code가 bool이 아닌 정수 0
  - stderr와 도구 오류·실패 종료 보고 없음
  - 이 절의 쓰기 없음 확인을 포함한 나머지 성공 조건 충족
  - 그 밖의 경우는 STOP한다. 프로세스 종료 코드 미표시만으로는 STOP하지 않으며, 미표시는 검증 한계로 보고한다.
- 의미 한계(AUTO-09 D10):
  - PRECHECK_OK는 정본 수락, RUN 승인, 이후 RUN 성공, prefix 동일성을 보장하지 않는다.
  - checks.scan에는 run이 요구하지 않는 추가 탐색 검사도 들어 있다.
  - prefix_sha256은 관측값이고 run 인자가 아니다.

## PRECHECK_RESULT_ACCEPTANCE (사용자 단계)

- 사용자가 D17(a) 형식 호환성에 대한 판단과 SELECTOR를 이 메시지로 확정한다. 정본 수락이나 RUN 승인이 아니다.
- PREFIX_SHA256, VALUES_SHA256, BYTES, LF는 PRECHECK 보고값과 같아야 한다.

## RN (RUN, 1회)

- 진입:
  - 수락 메시지와 RUN 두 승인 줄이 대조를 통과했다.
  - HC의 SESSION_ROOT 확인과 `pwd -W` → C:/MoneyLab-auto-09를 다시 통과했다.
  - PATH_ABSENCE_PROGRAM(인자 `data/processed/controlled_read/AUTO-08-FIRST-USE/<NNN>`) → PATH_ABSENCE_PROGRAM 요건의 통과 판정(`PATH_STATE=ABSENT`). 존재만 확인하고 내용은 열지 않는다.
- 명령(정확히 이 형태, Bash 독립 호출, 앞뒤에 echo·파이프·wrapper 없음):
  `.venv/Scripts/python.exe -B -m moneylab.controlled_read run --task AUTO-08-FIRST-USE --project-key <PROJECT_KEY> --session <SESSION> --selector <SELECTOR> --profile ECON-FWD-M20-WO/1 --attempt <NNN>`
- 읽기: PC와 같은 세션 파일 하나의 bounded prefix 전체.
- 쓰기 허용 집합 W_RUN(C:/MoneyLab-auto-09 아래 ignored 경로, 이 run 프로세스만 만든다):
  - 없을 때만 디렉터리 생성(store.prepare_attempt): data/, data/processed/, data/processed/controlled_read/, data/processed/controlled_read/AUTO-08-FIRST-USE/
  - 새 디렉터리 data/processed/controlled_read/AUTO-08-FIRST-USE/<NNN>/
  - <NNN>/intent.json, <NNN>/result.json: 각각 create-new 1회(storage.atomic.atomic_create_new_bytes)
  - <NNN>/ 안의 일시 파일 `.intent.json.<임의>.tmp`, `.result.json.<임의>.tmp`(tempfile.mkstemp, 같은 디렉터리). 실패해서 남아도 지우지 않고 보고만 한다.
- 실행 직후 tracked·untracked 변경 0.
- 보고:
  - stdout의 result/1 JSON 전체를 적는다.
  - JSON exit_code와 도구가 표시한 프로세스 종료 코드를 따로 적는다(표시되지 않으면 "미표시").
  - stderr와 도구 오류·실패 종료 보고 유무와, values를 수락값과 비교한 결과를 적는다. 기록 파일과 본문은 열지 않는다.
- 진행 조건(모두 충족해야 RUN_PASS다):
  - 잘리지 않은 stdout JSON 문서 전체
  - schema = moneylab.controlled_read.result/1, command = run, 고정 입력 필드(task_id, attempt, target.project_key, target.session_id, target.selector, profile.id)가 승인값과 일치
  - status=SUCCEEDED
  - JSON exit_code가 bool이 아닌 정수 0
  - values가 PRECHECK_RESULT_ACCEPTANCE의 수락값과 일치
  - stderr와 도구 오류·실패 종료 보고 없음
  - 이 절의 변경 0 확인을 포함한 나머지 성공 조건 충족
  - 그 밖의 경우는 STOP한다. 프로세스 종료 코드 미표시만으로는 STOP하지 않으며, 미표시는 검증 한계로 보고한다.
- SUCCEEDED는 계산값이 나왔다는 사실일 뿐이다. 정본 수락, 파일 고정, 사전등록 근거가 아니다.

## ST (STATUS, 선택, 1회)

- 진입: 사용자의 명시적 요청과 STATUS 승인 줄, HC의 SESSION_ROOT 확인, `pwd -W` → C:/MoneyLab-auto-09. ATTEMPT는 RUN과 같은 값이다.
- 명령(정확히 이 형태, 독립 호출): `.venv/Scripts/python.exe -B -m moneylab.controlled_read status --task AUTO-08-FIRST-USE --attempt <NNN>`
- 읽기: 그 ATTEMPT의 감사 기록 두 파일만 읽는다. 세션 파일은 읽지 않는다. 쓰기는 없다.
- 보고: 잘리지 않은 stdout JSON 전체, 도구가 표시한 프로세스 종료 코드(표시되지 않으면 "미표시"), stderr와 도구 오류·실패 종료 보고 유무를 구분해 적는다. OUTCOME_UNKNOWN을 성공이나 미실행으로, NOT_FOUND를 미실행으로 바꾸지 않는다.

## COMPLETE

- 최종 보고만 한다.
- 발행값을 계산한 뒤에도 파일 고정, 사전등록 고정, 관측 시작, 공개·백업으로 자동 진행하지 않는다. 그런 단계는 각각 새 Work Order가 있어야 한다.

## EXPECTED_ASK

아래 ASK는 나타날 수 있다. 사용자가 그 창에서 판단한다. 목록 밖의 ASK, 거절, 무응답은 STOP이다.
- WS-4·HC의 CHECK_PROGRAM, WS-1·WS-3·RN의 PATH_ABSENCE_PROGRAM `python -I -B -` 실행(guard `inline-code`)
- WS-2·WS-6의 PRESERVE_PROGRAM_PATH 파일 실행(guard `untracked-script` 등 스크립트 실행 판정, 또는 세션 작업 디렉터리 밖 경로에 대한 도구 권한 창)
- WS-3 `git worktree add`(guard·settings가 ask를 내는 경우)
- WS-4 Read·Write: 세션 작업 디렉터리 밖 경로에 대한 도구 권한 창, WORK_ORDER.md Write(guard `task-contract`)
- WS-5c `cd C:/MoneyLab-auto-08-first-use && git commit …`(settings `Bash(git commit *)`, guard `git-commit`). 이 ASK는 나타나야 한다. 나타났는지는 WS-5c의 세 상태로 보고한다.
- WS-5d `cd C:/MoneyLab-auto-09`(도구 권한 창이 뜨는 경우)
- PC·RN·ST 명령(guard `controlled-read`, 각 1회)

## NETWORK

- N1, N2: WS-1 ls-remote 각 1회. 그 밖의 네트워크(fetch 포함)는 금지한다. 실패하면 STOP하고 재시도하지 않는다.

## ALLOWED_FILES

ALLOWED_FILES: 없음 (구현 변경 없음)
- 계약 파일의 최초 생성은 CONTRACT_CREATION_EXCEPTION으로만 다룬다.
- W_RUN은 ignored 경로의 실행 출력이며 tracked 파일 범위가 아니다.

## PROTECTED_FILES

PROTECTED_FILES (두 worktree 모두):
- docs/tasks/AUTO-08-FIRST-USE/** (WORK_ORDER.md는 CONTRACT_CREATION_EXCEPTION의 최초 생성 1회 뒤 불변 보호 대상)
- docs/tasks/** 전체, .claude/**, src/**, tests/**, CLAUDE.md, docs/agent_workflow.md, pyproject.toml, requirements*.txt, 사전등록 파일

INVARIANT: ALLOWED_FILES(빈 집합) ∩ PROTECTED_FILES = ∅. CONTRACT_CREATION_EXCEPTION은 ALLOWED_FILES를 넓히지 않으며 C1 뒤에는 효력이 없다.

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 대상 세션 본문이나 다른 항목 내용의 출력, 저장, 요약, 인용
- 세션 JSONL, debug 로그, tool-results, 하네스가 저장한 출력 파일을 Read·Grep·Bash로 직접 열람. 이 계약은 하네스 저장 파일 열람 예외를 포함하지 않는다.
- 사용자 전역 설정, 다른 worktree의 guard·settings 열람이나 변경, 디렉터리 접근 설정 변경
- 명령 체인(`&&`, `;`, `|`). 예외는 WS-5c의 단일 호출과 WS-5b·WS-5e의 `git cat-file blob … | sha256sum` 호출(blob 내용 SHA-256 확인 전용)뿐이다. WS-5c 명령의 변형, WS-5d 밖의 cd, 그 밖의 파이프·필터·출력 폐기는 금지한다.
- PC·RN·ST에 적힌 형태 밖의 controlled_read 실행, 종료 코드를 얻으려고 echo·파이프·wrapper를 붙이는 것, PowerShell 실행, ECON-FWD-M20-PREREG/1, 승인 밖의 PROJECT_KEY·SESSION·SELECTOR·ATTEMPT
- 재실행, 재시도, 변형 재시도, DENY 뒤 다른 표기 시도, hook 경로 관측 실험, 로그 검색, ASK 확인용 시험 commit, 사전 실험
- 승인되지 않은 프로그램 원문 실행, PRESERVE_PROGRAM_PATH 밖의 검사 프로그램 파일 생성, PRESERVE_PROGRAM_PATH 파일의 수정·교체·삭제·이동, PRESERVE_PROGRAM_PATH 밖의 스크립트 실행, 파일 자동 정정, 기억·요약에서 프로그램 입력값 구성
- PRESERVE_PROGRAM_PATH 실행이 DENY나 권한 거절을 받은 뒤 표준 입력·다른 경로·다른 인터프리터 등 다른 방식으로 다시 실행하는 것
- C:/MoneyLab-auto-09에서의 Git 변경(branch·checkout·commit·stash·reset·restore·clean·fetch 등), 설치, venv 변경, 시험 실행, 런타임 import 확인. 예외는 WS-3의 승인된 `git -C C:/MoneyLab-auto-09 worktree add -b …` 명령 하나다. 이 예외도 실행 worktree의 HEAD·branch·tracked 내용 변경을 허용하지 않는다.
- C:/MoneyLab-auto-08-first-use에서 WS 절 밖의 Git 변경, venv 생성, Claude 세션 시작
- push, PR, merge, branch·worktree 삭제
- W_RUN 밖의 data/** 쓰기. W_RUN 안이라도 run 프로세스 밖의 쓰기, 기존 파일 덮어쓰기·삭제(남은 일시 파일 정리 포함)
- STATUS 밖의 감사 기록 열람
- AUTO-09 종결 기록·한계·위반 기록과 모든 과거 기록의 변경, 연구 공개 백업 진행

## STOP_CONDITIONS

STOP_CONDITIONS:
- 셸 cwd(`pwd -W`), 세션 루트, branch, HEAD, tree가 기대와 다름(WS-5d 복귀 1회 뒤에도 다르면 포함)
- tracked·untracked·staged 변경, 예상 밖 untracked. 예외는 C:/MoneyLab-auto-08-first-use의 두 상태뿐이다: WS-4 뒤 C1 전까지 untracked docs/tasks/AUTO-08-FIRST-USE/WORK_ORDER.md 1개, WS-5a 뒤 C1 전까지 그 경로의 staged A 1개. C1 이후에는 두 worktree 모두 clean이어야 한다.
- WS-1 불일치나 확인 불가, `cat-file -t` 출력이 commit이 아님, `merge-base` 출력이 EXECUTION_HEAD가 아님, WO_SOURCE의 sha256 ≠ WO_SHA256, Git ref 부재 확인에서 `Exit code 1`이 명시적으로 표시되지 않음, 경로 부재 확인에서 `PATH_STATE=ABSENT`가 아님(`PRESENT`, `QUERY_ERROR`, 출력 불명)
- CHECK_PROGRAM 통과 판정 미충족, C1 blob sha256 ≠ WO_SHA256, cat-file 파이프 출력이 WO_SHA256이 아님, C1 파일 집합 ≠ 1
- PRESERVE_PROGRAM 통과 판정 미충족, UNEXPLAINED_DIFF, AFTER 입력값을 현재 세션 원출력에서 전체로 확인할 수 없음
- WS-5c의 ASK 상태가 ASK_OBSERVED가 아님(WS-5d 복귀만 하고 사용자 확인을 기다린다. commit 재실행 없음. ASK_UNVERIFIED는 승인 누락으로 확정하지 않고 보고), cd 실패로 commit이 실행되지 않음
- CHECK_PROGRAM·PATH_ABSENCE_PROGRAM 원문 sha256 불일치, PRESERVE_PROGRAM_PATH 파일 sha256 ≠ PRESERVE_PROGRAM_SHA256 또는 확인 불가
- PRESERVE_PROGRAM_PATH 실행의 DENY·권한 거절(다른 방식으로 재시도하지 않는다)
- I-류·U-류 자리표시자 미충족, TARGET_NOT_ACTIVE 확인 없음, 승인 원문 확인 불가, 필드 불일치, 만료
- D17B_DECISION이 없거나 REQUIRE_MORE_EVIDENCE, 세션 변경
- guard DENY, hook 오류, EXPECTED_ASK 밖의 ASK, ASK 거절·무응답, 도구 오류
- 결과 불명: stdout 없음, 출력 잘림, 하네스가 출력을 파일로 돌림, JSON 파싱 불가, timeout, 예외, 실패 상태
- Git ref 부재 확인 밖에서 0이 아닌 프로세스 종료 코드가 표시됨. 프로세스 종료 코드 미표시만으로는 STOP하지 않는다(EXIT_CRITERIA).
- PRECHECK가 진행 조건을 만족하지 않음, RUN이 진행 조건을 만족하지 않음, W_RUN 밖 파일 생성
- 계약 모순, 상위 규칙과 충돌
- 공통: 재실행, 되돌리기, 정리, 본문·세션·하네스 출력 파일 열람으로 보완하는 일 없이 분류, 마지막 PASS gate, 실제 HEAD·tree를 보고하고 별도 승인을 기다린다.

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- GIT_VERIFIABLE: BASE·CANONICAL_BASE_TREE, C1 SHA·parent·tree, C1 파일 집합, WORK_ORDER.md 내용 sha256, EXECUTION_HEAD·TREE, EXECUTION_HEAD 기준 guard·settings 내용
- CLAUDE_REPORTED: WS·HC 명령 출력, PRESERVE_PROGRAM_PATH 파일 sha256, WO_SOURCE 파일 sha256, CHECK_PROGRAM·PRESERVE_PROGRAM·PATH_ABSENCE_PROGRAM 출력, `pwd -W`, git status, precheck/1·result/1·status/1 stdout, JSON exit_code, 표시된 프로세스 종료 코드 또는 미표시, stderr·도구 오류 유무
- INDEPENDENT: 사용자 /status·/hooks 화면 확인(H1), ChatGPT의 guard.py 열람 결과, ChatGPT의 WO_SOURCE 일반 파일 확인, ASK 창 관측, D17B_DECISION, PRECHECK_RESULT_ACCEPTANCE, TARGET_NOT_ACTIVE 확인
- 기록 출처: CANONICAL_BASE_TREE는 AUTO-09 사후 감사 결과이며 WS-1에서 다시 대조한다.
- 검증 한계: OS 프로세스 종료 코드 0은 이 도구에서 표시되지 않으며 입증되지 않는다. JSON exit_code는 프로그램 보고값이다.

## REQUIRED_REPORT

REQUIRED_REPORT:
- TASK_ID, GATE, WORK_ORDER_COMMIT, WORK_ORDER_SHA256
- 셸 cwd, SESSION_ROOT HEAD·tree·clean, TARGET_WORKTREE HEAD·clean
- H1–H4 구분(H4 미확인 표기)
- WS-5c ASK 상태(ASK_OBSERVED / ASK_ABSENT_OBSERVED / ASK_UNVERIFIED)
- 검사 프로그램과 PC·RN·ST의 출력(stdout JSON 또는 key=value 전체), JSON exit_code, 표시된 프로세스 종료 코드 또는 "미표시", stderr·도구 오류 유무
- 증거 등급, PROPOSED_ERRATA, DEVIATIONS, ISSUES
- <GATE>_PASS = YES / NO, READY_FOR_<NEXT_GATE> = YES / NO
