# GUARD-COMMAND-06 Work Order

STATUS: ISSUED
VERSION: 1.0
WORK_ORDER_CONTRACT_VERSION: v1.4
TASK_ID: GUARD-COMMAND-06
WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_ID: GUARD-COMMAND-06
TITLE: 검토된 입력으로 guard 인자 경계 수정과 시험 보정 완료
PREDECESSOR: GUARD-COMMAND-05 미발행(계약 미배치·DELEGATE 없음), PRECHECK R1 FAIL, PRECHECK R2 FAIL
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959
TARGET_BRANCH: codex/guard-command-06
TARGET_WORKTREE: %USERPROFILE%/.codex/worktrees/guard-command-06/MoneyLab
BOOT_PY: C:/MoneyLab/.venv/Scripts/python.exe
TASK_TEMP_ROOT: C:/mltmp/guard-command-06
REQUIRED_CI: pytest

## 0. 상태와 권한

이 문서는 발행 본문이다. 파일 존재나 STATUS 표기만으로 실행 권한이 생기지 않는다.
이 계약에는 PRECHECK 단계가 없다. 실행은 현재 세션 사용자의 DELEGATE 승인 하나로 시작한다.
승인 형식: DELEGATE: GUARD-COMMAND-06 WO_SHA256=<64hex> BASE=<40hex> EXPIRES_UTC=<UTC>
GUARD-01~05의 승인·원장·예산·PRECHECK 판정은 이 계약의 승인이나 예산이 아니다.
수락하면 원본을 고치지 않고 승인 바이트 그대로 C1에 배치한다.

GUARD-05 PRECHECK 판정의 취급:
- R1(BASE 그대로)과 R2(BASE 운영 코드 + 승인된 시험 시각 보정)는 둘 다 FAIL로 유지한다. 이 계약은 두 판정을 바꾸거나 통과로 해석하지 않는다.
- R2 기록은 환경 관측(Python·고정 버전·bash·timeout)과 시간 추정(§8.1)의 근거로만 쓴다. 승인 조건이나 통과 증거로 쓰지 않는다.
- 이 계약은 새 PRECHECK와 그 전체 시험을 요구하지 않는다.

경로 표기:
- 계약 바이트에는 사용자 홈 절대 경로를 넣지 않는다.
- 홈 아래 경로는 %USERPROFILE%·%LOCALAPPDATA%로 적는다. 그 밖에는 드라이브 루트 고정 경로나 저장소 상대 경로만 쓴다.
- 셸별 확장 방법:
  - Git Bash: "$(cygpath -m "$USERPROFILE")", "$(cygpath -m "$LOCALAPPDATA")"
  - PowerShell: $env:USERPROFILE, $env:LOCALAPPDATA
  - Python: os.path.expandvars('%USERPROFILE%')
- 확장한 실제 절대 경로는 실행 시 출력으로 확인한다. 기록할 곳은 저장소 밖 기록 파일과 채팅 보고뿐이며, 저장소 tracked 파일에는 쓰지 않는다.
기존 위생 검사(tests/test_repo_hygiene.py의 SECRET_PATTERNS·HOME_PATH_ACCEPTED·APPROVED_LINE_EXCEPTIONS)는 바꾸지 않는다.
C1 전에 그 패턴으로 이 바이트를 검사해 검출이 0건이어야 한다.

## ALLOWED_FILES

- M .claude/hooks/guard.py
- M tests/test_agent_guard.py
- M docs/agent_workflow.md
- M tests/test_redaction_and_cli.py
- M src/moneylab/cli.py
- M tests/test_econ_fwd_collection.py

## DELEGATION

DELEGATION_SCHEMA: moneylab.delegation/1
LEDGER_TASK_ID: GUARD-COMMAND-06
BUDGET_TIME_SECONDS: 14400
BUDGET_FIX: 2
BUDGET_PYTEST: 1
BUDGET_SAME_FAIL: 2
REQUIRED_CI: pytest
PR_TITLE: fix(guard): separate command options from path arguments
SETUP_COMMAND_1: C:/MoneyLab/.venv/Scripts/python.exe -P -B -m venv .venv
SETUP_COMMAND_2: ./.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir --no-deps --no-index C:/mltmp/guard-command-mypy-preflight-01/wheels/mypy-2.4.0-py3-none-any.whl
SETUP_COMMAND_3: ./.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir -r requirements-dev.txt
SETUP_COMMAND_4: ./.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir --no-deps -e .
SETUP_COMMAND_5: ./.venv/Scripts/python.exe -P -B -m pip freeze --all
SETUP_COMMAND_6: ./.venv/Scripts/python.exe -P -B -c "import importlib.metadata as md, sys, moneylab, pytest, ruff, mypy, coverage; print(sys.version); [print(m.__name__, m.__file__) for m in (moneylab, pytest, ruff, mypy, coverage)]; print('mypy', md.version('mypy')); print(md.distribution('mypy').read_text('WHEEL'))"
CHECK_COMMAND_1: ./.venv/Scripts/python.exe -P -B -m ruff check --no-cache .claude/hooks/guard.py tests/test_agent_guard.py tests/test_redaction_and_cli.py src/moneylab/cli.py tests/test_econ_fwd_collection.py
CHECK_COMMAND_2: ./.venv/Scripts/python.exe -P -B -m mypy --config-file pyproject.toml --cache-dir C:/mltmp/guard-command-06/mypy-cache
CHECK_COMMAND_3: ./.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py tests/test_controlled_read_diagnose.py tests/test_redaction_and_cli.py tests/test_scanner.py tests/test_econ_fwd_collection.py -p no:cacheprovider --basetemp=C:/mltmp/guard-command-06/pt/targeted-1 --junitxml=C:/mltmp/guard-command-06/junit/targeted-1.xml --durations=25 -q -rA
CHECK_COMMAND_4: ./.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py tests/test_controlled_read_diagnose.py tests/test_redaction_and_cli.py tests/test_scanner.py tests/test_econ_fwd_collection.py -p no:cacheprovider --basetemp=C:/mltmp/guard-command-06/pt/targeted-2 --junitxml=C:/mltmp/guard-command-06/junit/targeted-2.xml --durations=25 -q -rA
CHECK_COMMAND_5: ./.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/mltmp/guard-command-06/pt/full-1 --junitxml=C:/mltmp/guard-command-06/junit/full-1.xml --durations=25 -q -rA
CHECK_COMMAND_6: ./.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py tests/test_controlled_read_diagnose.py tests/test_redaction_and_cli.py tests/test_scanner.py tests/test_econ_fwd_collection.py -p no:cacheprovider --basetemp=C:/mltmp/guard-command-06/pt/e2e-focused --junitxml=C:/mltmp/guard-command-06/junit/e2e-focused.xml --durations=25 -q -rA

## 1. 역할·도구·금지

Codex 담당:
- §5.1 준비: M_GATE, 출력 루트, R2 임시 호출 기록 보관 복사, fetch, worktree, 계약 C1, nonce, import 확인, taskctl init
- SETUP_ENV(SETUP_COMMAND_1–6), SETUP_DONE
- 첫 IMPLEMENT: .claude/hooks/guard.py 입력 복사·검토·수정과 인계 보고
Claude 담당:
- RESUME
- 두 번째 IMPLEMENT: 나머지 다섯 허용 파일의 입력 복사·검토·수정
- 모든 CHECK step(LINT·TYPECHECK·TEST_TARGETED·TEST_FULL)
- §7 CLI 검토 호출
- LOCAL_AUDIT, LOCAL_COMMIT(로컬 커밋 Ci 한 번), CLEAN_E2E(집중 E2E), LOCAL_DONE 이후 로컬 완료 단계, 최종 보고
별도 Codex CLI 담당: §7 최종 읽기 전용 검토 1회. 호출은 Claude가 한다.
세 실행 주체는 동시에 작업하지 않는다. 모든 도구 호출은 하나씩 순차로 실행한다.
Codex와 Claude의 PATH·셸이 같다고 가정하지 않는다. 각 주체는 첫 명령 전에 자기 셸 종류와 실행 파일 경로를 기록한다.
Claude는 자기 세션의 활성 guard·settings·권한 창을 그대로 따른다. 권한 거절·guard DENY·hook 오류는 우회·변형 재시도 없이 STOP한다.
보호 소스 내용은 Read 도구로만 읽는다. 보호 경로가 들어간 셸 명령에는 sed·쓰기·redirect를 섞지 않는다.
변경하지 않는 것:
- ALLOWED_FILES 밖 tracked 파일
- Git 설정·속성, 활성 hook·settings, 보안 정책, 위생 검사
- 전역·사용자 환경변수(PATH 설정은 해당 셸 프로세스에만 적용)
- 시간 단언·skip·xfail·fixture 날짜·시스템 시계
금지: push·PR·merge·활성 guard·hook 배포·DIAG 재개·기존 원장 재개·GUARD-01~05 재개·예산 복구·만료 연장.
docs/tasks/GUARD-COMMAND-06/**는 항상 보호한다. C1의 최초 배치 한 번만 예외다.

## 2. 이전 작업과 보존

### 2.1 GUARD-01~04

GUARD-04 종료 상태:
- TERMINAL/STOPPED, code FULL_SUITE_SCOPE_AND_BUDGET_BLOCKED, 원장 이벤트 18개
- worktree %USERPROFILE%/.codex/worktrees/guard-command-04/MoneyLab
- HEAD 1ef9fe70f1c34be9461b9bfe3d41472f5164742b, tree 4d40d74d92ba27f4d1654837298898049eaafb18
- 네 파일 M, index 비어 있음, git diff --binary SHA256 016c0fab0b23e8c3b0a89dcdb18f07a81c143ba704ce0ba586b6635af213e574
- 고정 WO SHA256 9dc67fac8e539f5b9d797809f4b5dfd6931920b0d3d37321cf61c45dca258f98
- .venv/GUARD04_HANDOFF.json SHA256 7f266faba6ccad634b69ee51e426809274e88f95b55ed832cfd1cfc9882ae517
GUARD-04 실패 기록:
- C3: test_wrapper_kills_a_hanging_hook_before_the_hook_timeout, took 13.0s(기준 10), failure-sig b979b4c092531da675ac5ffdbc6ba844f1067f10d7e0e2ab02c8ebbb5d822462
- C5: 10 failed, 5206 passed, 49 skipped, 1 deselected, 3 xfailed, 5381.39 s, failure-sig f503c649082735670a731bc25f7c1cf71430695100a5b8340be5a892bf1e4286
- C5의 test_hygiene_real_table_and_contract_files 실패 원인은 GUARD-04의 HOME_PATH_ACCEPTED 세 번째 항목이다. 나머지 9건의 원인은 검증하지 않았다.
보존 대조 기대값:
- GUARD-01: HEAD e64c6ca2b04f2dc80a0faa38bf53507c59b8aba1, tree 8b5b568031796c25e07cf23895b87709e7820287, 세 파일 M, diff --binary SHA256 2fe5dd9e580ed93ea1f5b5b72ad22abd240ad2fa6c59690b051b70a52b0ece38
- GUARD-02: HEAD e25ddb1df5070924fc6a9f26317e3830f8ac94ae, tree d420dd8af3a01ffcdc20d3935a8fdab091924c24, clean, 원장 이벤트 5개
- GUARD-03: HEAD 1326803a264d2b794a70f793d6d1ce444f0c48ad, tree ee2275074808c5b645112edbab2d8cf7f7ecf990, 원장 이벤트 13개. tracked status와 diff SHA256은 M_GATE 출력을 기준값으로 삼는다.
- GUARD-04: 위 값, 원장 이벤트 18개
- 원장 대조 필드: phase, events, open_step, lease_id, 그리고 EXPIRED를 뺀 blockers. budget.elapsed_seconds와 EXPIRED는 대조하지 않는다.
verify-ledger는 BASE 소스상 읽기 경로만 호출하는 명령으로 취급한다. 이 판단의 근거는 소스 확인이며, 실행 전후 원장 파일 해시로 확인한 것은 아니다.

### 2.2 GUARD-05(미발행)와 PRECHECK R1·R2

GUARD-05 계약은 저장소에 배치되지 않았고 DELEGATE도 없었다. 원장이 없다.
보존 후보 파일(C:/mltmp/guard-command-05-review/):
- WORK_ORDER.PROPOSED.md 9583cf46d1db7c19879ed100aed06f34afc927d1ac9d9baf34635b4cf556bee7, 25788 B
- WORK_ORDER.PROPOSED-v2.md e9c350249451f063f70fb5697fb98f92200f46da970912cf11cce396df473a08, 39569 B
- WORK_ORDER.PROPOSED-v3.md 651f8500def62c6793792a70f021583a2655aa7884726470538c912c8c33194c, 47599 B
- WORK_ORDER.ISSUE-CANDIDATE.md 80910d68be7a0178a00f5e83a77d59da8012db0281ccc04577c4f2059b4fbc4e, 47610 B
PRECHECK R1: FAIL / STOP.
- 기록 C:/mltmp/guard-command-05-pre/record/PRECHECK_RECORD.md SHA256 7673206cda3240699074cdb3f769087cf9b4b5948fda1d7dd5fba5e801541328, 13085 B
- PRE_TEST_1 13 passed 1 failed(tests/test_redaction_and_cli.py::test_cli_scan_fixture_offline). 전체 시험은 실행하지 않았다.
- 작업 공간 %USERPROFILE%/.codex/worktrees/guard-command-05-base/MoneyLab
PRECHECK R2(BASE 운영 코드 + 승인된 시험 시각 보정): FAIL / STOP.
- 기록 C:/mltmp/guard-command-05-pre-r2/record/PRECHECK_RECORD.md SHA256 f313cd76db515689b9b78ac15ad0a1d7fe19f1af49078db7361cd6f17411ac55, 6597 B
- 필수 시험 14 passed. 전체 시험 1 failed, 5132 passed, 49 skipped, 1 deselected, 3 xfailed in 4976.44s. 호출 전후 UTC 차이 4985 s.
- 실패: tests/test_econ_fwd_collection.py::test_output_policy_reserve_prints_command_and_runs_nothing. 예약 명령 출력이 콘솔 폭에서 줄바꿈되었다(CLI-COMMAND-WRAP-01의 수정 대상).
- 작업 공간 %USERPROFILE%/.codex/worktrees/guard-command-05-base-r2/MoneyLab
- 보존 복사본(R1·R2 preserve/ 각각): g4_targeted.log 47f6ca36fa71aacc341713d6d921502e28d4c5681fca83d870d509ab51693282, 97584 B; g4_full2.log f5a58f35449c84fbb121608f4e0b5af0708ba86ce4fe23858aea9c9b70dd96c7, 842772 B
R2의 미완료 사실(이 계약은 이 사실을 바꾸지 않는다):
- U1: R2 전체 시험 뒤 마지막 보존 대조(PRE_GATE_2 본문 재실행)는 실행하지 않았다. 이 계약의 M_GATE 보존 대조는 새 시점의 관측이며, R2의 미실행 단계를 대신했다고 기록하지 않는다.
- U2: R2의 실행 호출 기록 3개가 출력 루트가 아닌 임시 위치에만 있다. 위치: %LOCALAPPDATA%/Temp/claude/d67f2305d8ebaf4c/4c501025-078d-4dab-b03b-54815dc4535f/scratchpad/r2inv/
  - 00a-PRE_GATE_1.inv.sh 26e6963fa1da6ac228b187277e24b4ef48c30c79a22640d901f45b18e60b0ad3, 624 B
  - 00b-PRE_GATE_2.inv.sh 39768b3cd066059bdaa18c9ca8fbf107df080deaa8db7431cb3ff43106247ee1, 782 B
  - 00c-PRE_COMMAND_0.inv.sh 98f6e78540de65a25e4ca85ef75c8f5b0bbdcb4ffe02f2dfd176496b52be0bca, 502 B
  이 검토본 작성 중에는 옮기지 않았다. 확인·보관 범위는 M_COMMAND_1이 정한다. R2 출력 루트에는 쓰지 않는다.

### 2.3 검토를 마친 시험·CLI 수정

SCAN-FIXTURE-CLOCK-01:
- worktree %USERPROFILE%/.codex/worktrees/scan-fixture-clock-01/MoneyLab, branch codex/scan-fixture-clock-01, HEAD BASE, 커밋 없음
- tracked 변경 M tests/test_redaction_and_cli.py 하나, git diff --binary SHA256 1d2dc8269d17c2e93c09bd60282024e53baa980f398aeace709ff4f535680920
- 출력 C:/mltmp/scan-fixture-clock-01
CLI-COMMAND-WRAP-01:
- worktree %USERPROFILE%/.codex/worktrees/cli-command-wrap-01/MoneyLab, branch codex/cli-command-wrap-01, HEAD BASE, 커밋 없음
- tracked 변경 M src/moneylab/cli.py, M tests/test_econ_fwd_collection.py, git diff --binary SHA256 912a0363a02cec60c2d19248efc2526a2e71589f954c21174d34b04466c8104b
- 출력 C:/mltmp/cli-command-wrap-01. logs/01-ruff.log는 사용법 오류(exit 2)로 lint가 실행되지 않은 호출의 기록이다. 통과 기록은 logs/02-ruff-retry.log와 logs/03-pytest.log(75 passed)다.

### 2.4 보존 규칙

보존 대상: 위 2.1–2.3의 worktree·branch·venv·계약·원장·실패 기록·출력·기록 파일, GUARD-04의 .venv/pytest-targeted-2와 .venv/pytest-full-2, mypy preflight 휠, DIAG 부분 구현, 연구 데이터, 기존 활성 hook·settings.
손으로 편집하거나 삭제하지 않는다. 입력 파일은 읽기와 복사만 한다. 기존 소비량은 이 계약의 예산으로 복구되지 않으며 이력으로만 따로 보고한다.
보존 대조 시점: M_GATE, RESUME, LOCAL_DONE 직전.
보존 대조 항목:
- 2.1의 GUARD-01~04 기대값과 원장 대조 필드
- 2.2의 후보 4개, R1·R2 기록, 보존 복사본 4개의 SHA256
- 2.3의 두 worktree HEAD·tree·tracked status·index 비어 있음·diff SHA256
- §3의 입력 파일 원바이트 SHA256·크기
- U2 원본 세 파일. 원본이 사라진 경우는 M_COMMAND_1 규칙을 따른다.
§3 GUARD-04 입력 세 파일의 파일별 원바이트 해시는 M_GATE에서 Codex가 직접 대조한다.
RESUME과 LOCAL_DONE 직전에 Claude는 보호 경로 이름을 명령에 넣지 않는 GUARD-04 worktree의 git diff --binary SHA256(016c0fab…) 대조로 이를 대신한다.
두 번째 IMPLEMENT의 복사 직전 해시 확인은 §3 규칙대로 한다. 이때 guard DENY가 나면 우회하지 않고 STOP한다.

## 3. 고정 입력

입력은 아래 여섯 파일뿐이다. 각 값은 입력 worktree의 작업 파일 원바이트 기준이다.
GUARD-04 입력(%USERPROFILE%/.codex/worktrees/guard-command-04/MoneyLab/ 아래, 원바이트 CR 0개여야 한다):
| 파일 | 원바이트 SHA256 | 크기 |
| --- | --- | --- |
| .claude/hooks/guard.py | 7fcbf4dd263f46d18fd437ef57fbb978da2164af2afbe2201a1d158c972268d7 | 34483 B |
| tests/test_agent_guard.py | f32b5bc2d6f07f1365bf1960972f0188e64ff7faf7e63ee2ba2ec42890d7ea69 | 75616 B |
| docs/agent_workflow.md | f1ff537f65fa5a15e44b9b988b307166104da684a5c5cd3da467af4d5e3b8d57 | 35494 B |

검토된 수정 입력(작업 파일은 autocrlf 체크아웃이라 CRLF다. 모든 줄이 CRLF이고 단독 CR은 없으며 BOM이 없다):
| 파일 | 입력 worktree | 원바이트 SHA256(CRLF) | 크기 | LF 정규화 SHA256 | LF 크기 | git blob |
| --- | --- | --- | --- | --- | --- | --- |
| tests/test_redaction_and_cli.py | scan-fixture-clock-01 | 95a857d10dea42f54b0fb0ad5151affe801573ab8a86639e86e7b49c506a33bb | 2697 B | b83c39e444e509bf50fa7621263537b3d30e7cde454466fd9df42ed896c9d5cc | 2622 B | 3d706121d82126be1b73339292500b590c50bc7b |
| src/moneylab/cli.py | cli-command-wrap-01 | cceb102bd46f01a855e1e5d7639f4c0f87aecbdb54e6817233e16901bc2f67b5 | 97269 B | aaa65a35b7c00a647c45069d261fe62e4740fa71d75bcf942cc733a5ebe8603e | 95591 B | 9ceaaabbf4d35da7fd2d46470f5655a7f273336a |
| tests/test_econ_fwd_collection.py | cli-command-wrap-01 | bfc9d0578ba005b7881dcaf059c9ad9cabf829eca0d357ab515107af15812dfe | 86110 B | 8d94352f7690a7e07eb85763a0b1341c19a4ec4a3b644ae74a3810a76fe6d6fe | 84624 B | 6d4020d6b12c772034913c6ad3572cd19554246e |
입력 worktree 경로는 %USERPROFILE%/.codex/worktrees/<입력 worktree>/MoneyLab/이다. git blob은 입력 worktree에서 git hash-object -- FILE(필터 적용)로 얻은 값이다.

복사 규칙:
- 복사는 IMPLEMENT 안에서만 한다. 원본은 고치지 않는다.
- 복사 전에 원본의 원바이트 SHA256과 크기가 위 값과 같아야 한다. 다르면 STOP한다.
- GUARD-04 입력은 원바이트 그대로 쓴다.
- 수정 입력은 CRLF를 LF로 바꾼 바이트만 쓴다. 바꾼 뒤 SHA256·크기가 LF 정규화 값과 같고 CR이 0개여야 한다. 다른 변환은 하지 않는다.
- 이유: taskctl의 상태 기록은 작업 파일 원바이트로 해시를 내고, LOCAL_COMMIT 검사는 커밋 blob 바이트의 해시와 비교한다. CRLF 작업 파일은 이 비교에서 HASH_MISMATCH가 된다.
- 복사 뒤 WT에서 git hash-object -- FILE이 위 git blob과 같아야 한다.
가져오지 않는 것:
- GUARD-04 tests/test_repo_hygiene.py(SHA256 3c8e701b7ee06dc0971213a13530d48ee5c08397ff9db10dc893e9c481a465a8)의 홈 경로 예외 패치
- tests/test_repo_hygiene.py와 tests/test_controlled_read_diagnose.py는 BASE 그대로 둔다.
- GUARD-04의 네 번째 변경 파일과 그 밖의 어떤 패치도 가져오지 않는다.

## 4. 환경·출력·기록 방식

WT는 TARGET_WORKTREE, PY는 WT/.venv/Scripts/python.exe, T는 TASK_TEMP_ROOT다.
SETUP·CHECK 명령의 CWD는 모두 WT 루트로 고정한다.
명령은 저장소 상대 경로를 쓴다. 예외로 BOOT_PY, T, 휠 경로는 고정 절대 경로를 쓴다.
설치 조건:
- 휠 SHA256 d01c5d26a352acc6d5cf3128225477e1e8465e8d3029d4c345807fbf7f3cf093, 2800734 B. 없거나 다르면 STOP하며 다른 배포본으로 바꾸지 않는다.
- SETUP_COMMAND_6: Python 3.14.8, mypy 2.4.0, WHEEL에 Root-Is-Purelib: true와 Tag: py3-none-any. moneylab은 WT/src, mypy·pytest·ruff·coverage는 WT/.venv 아래에서 import될 것.
- SETUP_COMMAND_5: 고정 requirements 24개 버전과 일치하고, 추가 배포는 moneylab editable과 pip뿐일 것.
- 참고 관측(R2, 실행 증거가 아님): freeze 26줄, Git Bash 5.3.15(2), GNU coreutils timeout 8.32, 둘 다 C:\Program Files\Git\usr\bin 아래.
Python 실행 규칙:
- 모든 Python·taskctl 실행은 Python 시작 전에 PYTHONDONTWRITEBYTECODE=1과 COLUMNS=240을 적용하고 -P -B를 쓴다.
- Git Bash: 호출 첫머리 export. PowerShell: 같은 명령 줄에서 $env:PYTHONDONTWRITEBYTECODE='1'; $env:COLUMNS='240'
- 설치 시 .venv 안 bytecode는 허용한다. 그 밖에 __pycache__가 생기면 STOP이다.
출력 위치:
- mypy 캐시: T/mypy-cache. 재검사에서 재사용을 허용한다. 처음에는 비어 있어야 한다.
- pytest basetemp: T/pt/<실행 키>, JUnit: T/junit/<실행 키>.xml. CHECK_COMMAND_3–6에 하나씩 고정한다.
- 로그: T/logs/<NN>-<담당>-<KEY>.log. NN은 호출 순서 두 자리다.
- 호출 기록: T/logs/<NN>-<담당>-<KEY>.inv.sh(아래 기록 방식)
- 상태 표지: T/logs/<NN>-<담당>-<KEY>.status(장시간 실행만)
- 소스 매니페스트: T/manifest/<NN>-<시점>.txt(§9.4)
- ruff: --no-cache. 저장소 안에는 검사 출력을 만들지 않는다.
basetemp·JUnit·로그·호출 기록·상태 표지·매니페스트 경로가 이미 있으면 STOP한다(틀의 코드 91). mypy 캐시는 예외다.

### 4.1 실행 틀

Claude 실행 틀(Git Bash):
RUN_ENV_MAIN: set -o noclobber -o pipefail; export PYTHONDONTWRITEBYTECODE=1 COLUMNS=240 PATH="/usr/bin:$PATH"; WT="$(cygpath -m "$USERPROFILE")/.codex/worktrees/guard-command-06/MoneyLab"; T=C:/mltmp/guard-command-06
FRAME_MAIN_CMD: <RUN_ENV_MAIN>; cd "$WT" || exit 90; test ! -e "<LOG>" || exit 91; ( set -e; <BODY> ) > "<LOG>" 2>&1; rc=$?; echo "body_exit=$rc"; exit "$rc"
FRAME_MAIN_TEST: <RUN_ENV_MAIN>; cd "$WT" || exit 90; for f in "<PROBE_LOG>" "<TEST_LOG>" "<BASETEMP>" "<JUNIT>"; do test ! -e "$f" || exit 91; done; <ENV_PROBE> > "<PROBE_LOG>" 2>&1; probe_rc=$?; if [ "$probe_rc" -ne 0 ]; then echo "probe_exit=$probe_rc"; exit "$probe_rc"; fi; <TEST> > "<TEST_LOG>" 2>&1; test_rc=$?; echo "probe_exit=0 test_exit=$test_rc"; exit "$test_rc"
ENV_PROBE: ./.venv/Scripts/python.exe -P -B -c "import os, shutil, subprocess, sys; n = os.path.normcase; b = shutil.which('bash'); t = shutil.which('timeout'); bv = subprocess.run([b, '--version'], capture_output=True, text=True).stdout.splitlines()[0]; tv = subprocess.run([t, '--version'], capture_output=True, text=True).stdout.splitlines()[0]; rc = subprocess.run([b, '-c', 'timeout 1 sleep 5'], capture_output=True).returncode; e = (os.environ.get('PYTHONDONTWRITEBYTECODE'), os.environ.get('COLUMNS')); print(sys.version, b, t, bv, tv, rc, e, sep=chr(10)); ok = sys.version.startswith('3.14.8 ') and n(b) == n('C:/Program Files/Git/usr/bin/bash.exe') and n(t) == n('C:/Program Files/Git/usr/bin/timeout.exe') and bv.startswith('GNU bash') and tv.startswith('timeout (GNU coreutils)') and rc == 124 and e == ('1', '240'); print('ENV_PROBE', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 3)"
틀 사용:
- LINT·TYPECHECK는 FRAME_MAIN_CMD, CHECK_COMMAND_3–6은 FRAME_MAIN_TEST를 쓴다.
- step start의 --input-sha256은 틀이 아니라 CHECK_COMMAND 본문의 SHA256이다.
종료 코드 규칙:
- 90: cd 실패. 91: 출력 경로가 이미 있음. 둘 다 본문은 실행되지 않는다.
- 본문은 set -e 서브셸에서 실행되며 첫 실패 명령의 코드가 그대로 반환된다. pipefail을 쓴다.
- FRAME_MAIN_TEST: ENV_PROBE가 0이 아니면 그 코드로 끝나고 pytest는 시작되지 않는다. ENV_PROBE가 0이면 pytest 코드를 그대로 반환한다.
- 출력의 probe_exit·test_exit·body_exit 라벨로 어느 단계의 코드인지 구분해 기록한다.
- step end의 ok/fail은 틀이 반환한 코드로 정한다. 0만 ok다. 0이 아닌 코드를 성공으로 바꾸어 기록하지 않는다.
TYPECHECK 범위는 pyproject의 기존 mypy files(execution·pnl·scanner·sizing·taskctl)다. guard.py·cli.py·tests의 타입 검증 근거로 보고하지 않는다.

### 4.2 실행 시점 기록

실제 호출 텍스트와 시각은 실행할 때 기록한다. 사후 재구성값이나 파일 시각으로 대신하지 않는다.
Claude의 각 호출은 한 번의 도구 호출 안에서 다음을 순서대로 한다:
1. 틀을 채운 실제 호출 텍스트를 quoted heredoc(<<'__INV__')으로 .inv.sh 파일에 새로 쓴다(noclobber).
2. 그 파일의 SHA256·바이트와 시작 UTC(date -u, 밀리초)를 출력한다.
3. bash --noprofile --norc <inv 파일>로 실행한다.
4. 종료 UTC와 invocation_exit를 출력한다.
Codex는 각 명령의 실제 텍스트·시작·종료 UTC·종료 코드를 실행하는 같은 셸에서 출력하고, 그 출력을 T/logs의 Codex 로그에 남긴다.
M_COMMAND_0 전에는 T가 없으므로 M_GATE의 호출 기록은 도구 출력으로 받아 M_COMMAND_0 직후 T/logs/00-codex-M_GATE.txt에 새 파일로 옮긴다.
inv 파일 밖에서 표시용 필터(예: git CRLF 경고 제거)를 쓰면 필터 텍스트와 이유를 기록한다.

### 4.3 장시간 실행 감시

대상: 60 s를 넘을 수 있는 호출. 최소한 SETUP_COMMAND_2–4, CHECK_COMMAND_3–6, §7 CLI 검토 호출.
- 실행 담당은 그 호출을 자기 실행 세션에서 상태를 확인할 수 있는 방식(백그라운드 실행 등)으로 한 번 시작하고, 새 세션이나 두 번째 실행을 만들지 않는다.
- 호출의 마지막 동작으로 상태 표지 파일에 end_utc와 invocation_exit 한 줄을 쓴다.
- 실행 담당은 실행 세션의 상태(작업 상태와 상태 표지)를 60 s 이내 간격으로 확인한다. 예: Claude는 현재 세션의 Monitor 도구로 상태 표지가 생기는지 60 s 이내 간격으로 확인한다.
- 종료를 확인하면 즉시 "종료 확인 UTC"를 기록하고, 다른 일보다 먼저 결과 읽기와 step end를 한다.
- end_utc와 종료 확인 UTC의 차이를 기록한다. 60 s를 넘으면 감시 지연으로 보고한다. 시간 조건은 실제 경과로 판단한다.
- 실행 중 출력 파일의 크기나 수정 시각만으로 종료를 판단하지 않는다. 실행 중인 호출을 중단하거나 다시 시작하지 않는다.
- 감시 확인 자체는 읽기 동작이며 pytest·명령 호출 수에 넣지 않는다.

## 5. 순서

### 5.1 Codex 준비(원장 init 전)

Codex의 셸을 첫 출력에 기록한다. 명령마다 종료 코드를 확인하고, 0이 아니면 다음 명령으로 가지 않고 STOP한다.
이 계약의 작업 시계 W는 M_GATE 시작 UTC부터 잰다(§8).
M_GATE(읽기 전용) 조건:
- T와 WT 상위 폴더(%USERPROFILE%/.codex/worktrees/guard-command-06)가 없고, codex/guard-command-06 branch가 없을 것
- origin URL이 https://github.com/swk3169/MoneyLab.git일 것. 저장소 common dir를 확인한다.
- 휠 해시·크기가 §4 값과 같을 것
- §2.4 보존 대조 항목이 모두 기대값과 같을 것
M_COMMAND_0(출력 루트 준비, 모든 셸 동일): C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "from pathlib import Path; r = Path('C:/mltmp/guard-command-06'); r.mkdir(); [(r / d).mkdir() for d in ('logs', 'junit', 'pt', 'mypy-cache', 'preserve', 'manifest')]"
M_COMMAND_1(U2 보관 복사, 모든 셸 동일): C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "import hashlib, os, pathlib, sys; s = pathlib.Path(os.path.expandvars('%LOCALAPPDATA%/Temp/claude/d67f2305d8ebaf4c/4c501025-078d-4dab-b03b-54815dc4535f/scratchpad/r2inv')); d = pathlib.Path('C:/mltmp/guard-command-06/preserve/r2-scratch-inv'); w = [('00a-PRE_GATE_1.inv.sh', '26e6963fa1da6ac228b187277e24b4ef48c30c79a22640d901f45b18e60b0ad3', 624), ('00b-PRE_GATE_2.inv.sh', '39768b3cd066059bdaa18c9ca8fbf107df080deaa8db7431cb3ff43106247ee1', 782), ('00c-PRE_COMMAND_0.inv.sh', '98f6e78540de65a25e4ca85ef75c8f5b0bbdcb4ffe02f2dfd176496b52be0bca', 502)]; miss = [k for k, h, z in w if not (s / k).is_file()]; print('missing', miss); miss and sys.exit(print('R2_INV_SOURCE_MISSING') or 0); src = {k: (s / k).read_bytes() for k, h, z in w}; ok = all(len(src[k]) == z and hashlib.sha256(src[k]).hexdigest() == h for k, h, z in w); print('source', ok); ok or sys.exit(4); d.mkdir(); [(lambda f: (f.write(src[k]), f.close()))((d / k).open('xb')) for k, h, z in w]; ok = all((d / k).read_bytes() == src[k] for k, h, z in w); print('copy', ok); sys.exit(0 if ok else 5)"
M_COMMAND_1 규칙:
- 범위는 §2.2 U2의 세 파일뿐이다. R2 출력 루트와 그 밖의 임시 파일은 읽거나 옮기지 않는다.
- 세 원본이 모두 있고 크기·SHA256이 같을 때만 T/preserve/r2-scratch-inv/에 새 파일로 복사한다. 원본은 지우거나 옮기지 않는다.
- 하나라도 없으면 아무것도 복사하지 않고 R2_INV_SOURCE_MISSING을 출력하며 코드 0으로 끝난다. 이 경우 진행하되, U2를 "원본 소실, 보관 실패"로 보고한다.
- 크기나 해시가 다르면 4, 복사본 불일치면 5로 끝나며 STOP한다. 부분 복사본이 생겨도 지우지 않고 다시 시도하지 않는다.
- 복사가 끝나도 R2 기록의 판정과 U1·U2의 미완료 사실은 바뀌지 않는다. 보관 결과는 이 계약의 기록으로만 남긴다.
M_COMMAND_2(fetch 한 번): git -C C:/MoneyLab fetch --no-tags --no-recurse-submodules origin refs/heads/main:refs/remotes/origin/main
fetch 뒤 origin/main이 CANONICAL_BASE_SHA와 다르거나, 충돌하는 경로나 branch가 있으면 STOP한다.
M_COMMAND_3_BASH(worktree 생성, Git Bash): git -C C:/MoneyLab worktree add -b codex/guard-command-06 "$(cygpath -m "$USERPROFILE")/.codex/worktrees/guard-command-06/MoneyLab" dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
M_COMMAND_3_PS(worktree 생성, PowerShell): git -C C:/MoneyLab worktree add -b codex/guard-command-06 "$env:USERPROFILE/.codex/worktrees/guard-command-06/MoneyLab" dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
M_COMMAND_4(실제 절대 경로 확인, CWD WT): git rev-parse --show-toplevel HEAD 'HEAD^{tree}'; git status --porcelain=v1 -uall --ignored
M_COMMAND_4 조건: toplevel = 확장한 USERPROFILE + /.codex/worktrees/guard-command-06/MoneyLab, HEAD = BASE, tree = BASE_TREE, git status 출력이 비어 있을 것(이 조건은 git status 줄에만 적용한다).
M_COMMAND_5: 승인 바이트를 docs/tasks/GUARD-COMMAND-06/WORK_ORDER.md에 배치하고 C1을 한 번만 만든다.
C1 조건:
- 배치 전 §0 위생 패턴 검사 검출 0건
- 부모는 BASE 하나, 변경은 WO 추가 하나, blob SHA256은 승인값
- 메시지: docs(task): add GUARD-COMMAND-06 work order
- 트레일러: Co-Authored-By: Codex <noreply@openai.com>
M_COMMAND_6(nonce 생성, 모든 셸 동일): C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "import secrets; print(secrets.token_hex(16))"
새로 생성한 32자리 16진 값을 이 원장의 첫 nonce로 쓴다. 다른 task나 이전 세션의 nonce를 재사용하지 않는다.
M_COMMAND_7_BASH(import 위치 확인, CWD WT): PYTHONPATH="$WT/src" C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "import moneylab.taskctl; print(moneylab.taskctl.__file__)"
M_COMMAND_7_PS(import 위치 확인, CWD WT): $env:PYTHONPATH="$WT/src"; C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "import moneylab.taskctl; print(moneylab.taskctl.__file__)"
M_COMMAND_7 조건: 출력 경로가 WT/src/moneylab/taskctl/__init__.py여야 한다. 다르면 STOP한다.
M_COMMAND_8_BASH(taskctl init, CWD WT): PYTHONPATH="$WT/src" C:/MoneyLab/.venv/Scripts/python.exe -P -B -m moneylab.taskctl init --task-id GUARD-COMMAND-06 --repo "$WT" --wo-sha256 "$WO_SHA256" --base dce0b8645800d3b287dca7950dae8c8fd2ad9a1c --expires-utc "$EXPIRES_UTC" --session-nonce "$NONCE"
M_COMMAND_8_PS(taskctl init, CWD WT): $env:PYTHONPATH="$WT/src"; C:/MoneyLab/.venv/Scripts/python.exe -P -B -m moneylab.taskctl init --task-id GUARD-COMMAND-06 --repo "$WT" --wo-sha256 "$WO_SHA256" --base dce0b8645800d3b287dca7950dae8c8fd2ad9a1c --expires-utc "$EXPIRES_UTC" --session-nonce "$NONCE"
값의 출처: WT는 M_COMMAND_4에서 확인한 실제 절대 경로, WO_SHA256·EXPIRES_UTC는 DELEGATE 승인문 값(WO_SHA256은 C1 blob 해시와 같아야 한다), NONCE는 M_COMMAND_6 출력. PYTHONPATH는 그 명령 프로세스에만 적용한다.
init이 OK가 아니면 STOP한다. M_GATE 시작부터 init 완료까지를 "init 전 시간"으로 따로 집계한다.

### 5.2 원장 단계

1. Codex SETUP_ENV: SETUP_COMMAND_1–6을 한 번씩 실행하고 §4 설치 조건을 확인한 뒤 SETUP_DONE으로 전이한다.
2. Codex 첫 IMPLEMENT: §3 규칙으로 guard.py 입력만 복사한다. BASE 대비 diff를 §6.1 기준으로 정적 검토하고 필요한 수정을 한다.
   step end ok 뒤 열린 step이 없음을 확인하고 인계 보고를 한다. 보고 내용: resume_draft, HEAD·tree·diff 해시, 원바이트 해시, W 경과, 원장 잔여 예산, M_COMMAND_1 결과.
3. 사용자가 새 Claude 세션에 RESUME 문장과 역할 승인을 전달한다.
   Claude는 상태·바이트·원장·만료·예산과 §2.4 보존 대조를 확인하고, record-message RESUME으로 새 nonce를 기록한다(M_COMMAND_6과 같은 방법으로 새로 생성).
   Claude는 ENV_PROBE를 FRAME_MAIN_CMD로 한 번 실행해 기록한다(원장 밖 확인).
4. Claude 두 번째 IMPLEMENT: §3 규칙으로 나머지 다섯 입력을 복사하고 diff를 §6 기준으로 검토·수정한다.
   첫 IMPLEMENT 뒤에는 검사를 하지 않았으므로 이 정상 인계는 수정 회차로 세지 않는다. 실제 taskctl 집계도 함께 보고한다.
5. LINT(CHECK_COMMAND_1) → TYPECHECK(CHECK_COMMAND_2) → TEST_TARGETED(CHECK_COMMAND_3). 실패 시 §8.3.
6. TEST_FULL(CHECK_COMMAND_5). 시작 직전과 종료 직후에 §9.1 S_FULL과 §9.4 매니페스트 MF0·MF1을 기록한다.
7. §7 CLI 검토(직전 MF2, 직후 MF3).
8. LOCAL_AUDIT(MF4) → LOCAL_COMMIT(Ci 한 번) → §9.3 커밋 뒤 확인(MF5) → CLEAN_E2E 직전 MF6 → CLEAN_E2E(CHECK_COMMAND_6, 집중 E2E) → §2.4 보존 대조 → LOCAL_DONE → pr-text 등록 → READY_TO_PUBLISH → publish-draft 보고.
9. 각 검사 전후 tracked 상태와 ignored 최상위 항목이 같아야 한다. LOCAL_COMMIT 바로 앞 완료 step은 LOCAL_AUDIT여야 한다.
10. Ci 메시지는 fix(guard): separate command options from path arguments다. 본문에 시험 시각 보정과 예약 명령 줄바꿈 수정을 함께 적는다.
    트레일러는 Co-Authored-By: Codex <noreply@openai.com>과 Co-Authored-By: Claude Code <noreply@anthropic.com>이다.

### 5.3 step·명령·pytest 호출 대응

taskctl은 CHECK step 입력 해시가 CHECK_COMMAND 중 하나인지만 검사한다. 아래 대응은 실행 담당이 지킨다.
| taskctl step | 명령 | 실제 pytest 호출 | 시험 범위 | 보고 표기 |
| --- | --- | --- | --- | --- |
| LINT | CHECK_COMMAND_1 | 0 | ruff 다섯 파일 | lint |
| TYPECHECK | CHECK_COMMAND_2 | 0 | pyproject mypy files | typecheck |
| TEST_TARGETED 첫 회 | CHECK_COMMAND_3 | 1 | 관련 7개 파일 | 관련 시험 1차 |
| TEST_TARGETED 수정 뒤 | CHECK_COMMAND_4 | 1 | 관련 7개 파일 | 관련 시험 2차 |
| TEST_FULL | CHECK_COMMAND_5 | 1 | 저장소 전체 | 전체 시험 |
| CLEAN_E2E | CHECK_COMMAND_6 | 1 | 관련 7개 파일 | 집중 E2E(7개 파일) |
관련 7개 파일: guard 관련 tests/test_agent_guard.py, tests/test_repo_hygiene.py, tests/test_skills.py, tests/test_controlled_read_diagnose.py와 tests/test_redaction_and_cli.py, tests/test_scanner.py, tests/test_econ_fwd_collection.py.
규칙:
- CHECK_COMMAND_3–6은 각각 최대 한 번 실행한다. CHECK_COMMAND_1·2는 수정 IMPLEMENT 뒤 다시 실행할 수 있다(각각 최대 1 + BUDGET_FIX회).
- 다른 step에 CHECK_COMMAND_5·6을 쓰지 않는다. TEST_TARGETED에 전체 시험을 쓰지 않는다.
- 집중 E2E를 전체 시험으로 표현하지 않는다. CLEAN_E2E 결과는 커밋된 소스에서 관련 7개 파일이 통과했다는 뜻으로만 보고한다.
- taskctl의 full_pytest_runs는 TEST_FULL step 수만 센다. 실제 pytest 호출 수는 실행 담당이 원장 밖에서 따로 세어 step마다 보고한다. 계획 3회(CHECK_COMMAND_3·5·6), 최대 4회.

## 6. 구현 범위

### 6.1 guard 요구

단일 단순 Bash를 POSIX 토큰화하고 대소문자를 보존한다.
허용 형식에서 경로 위치로 확인한 토큰만 protected-path 변경 동사 오탐 검사에서 제외한다.
명령·옵션·REV, redirect·locked와 기존의 모든 deny·ask는 그대로 유지한다.
허용되는 판정 완화는 아래 형식에서 기존 protected-path DENY가 최종 PASS로 바뀌는 경우뿐이다.
DENY→ASK, ASK→PASS, 표 밖 완화는 금지한다.
PowerShell·복합 셸·확장·미지원 형식은 경로를 제외하지 않고 기존 판정을 그대로 낸다.
controlled_read와 taskctl 판정은 바꾸지 않는다.

허용 형식과 제외 위치:
| 형식 | 제외 위치 |
| --- | --- |
| sha256sum [--] FILE | FILE 하나 |
| wc -c [--] FILE | FILE 하나 |
| cmp [--] FILE1 FILE2 | 두 파일 |
| git [-C DIR] status | DIR |
| git [-C DIR] diff -- PATH, git [-C DIR] log -- PATH | DIR와 PATH 하나 |
| git [-C DIR] show REV:PATH, git [-C DIR] cat-file -p REV:PATH | DIR와 PATH 부분. REV는 계속 검사 |
| git [-C DIR] ls-tree REV -- PATH | DIR와 PATH 하나 |
| git [-C DIR] add -- FILE | DIR와 실제 단일 일반 파일 |

세부 규칙:
- git -C는 분리형 대문자만 경로로 본다. 소문자 -c는 설정 옵션이다. 붙임형과 추가 옵션은 지원하지 않는다.
- add는 CWD와 -C 순서로 해석한다. 다음은 예외로 허용하지 않는다: 없는 파일, 디렉터리, 링크, junction, pathspec magic, glob, 다중 경로, -A/-u/-p/-f/-N.
- 판정 시점과 실행 사이의 경합은 보장하지 않는다.
- stage PASS는 파일 수정 승인이나 settings 권한 창을 대신하지 않는다.
- 실제 /bin/dd, rm, mv, cp, sed -i, tee, redirect, checkout, restore의 판정은 BASE와 같아야 한다.
- git diff 출력 옵션에는 예외가 없다. BASE에서 이미 PASS인 경로가 차단된다고 주장하지 않는다.
- 공백 task ID와 ERRATA 파일명도 보호 경로로 직접 인식하고, 같은 경로를 바꾸는 명령이 거부되는지 시험한다.
- docs/agent_workflow.md에는 지원 형식, 제외 위치, 미지원 처리, 위 한계를 실제 코드와 같게 적는다.

### 6.2 guard 시험 요구

기존 skip·xfail·시간 단언·판정 단언·보안 정책은 변경하지 않는다.
GUARD-03에서 새로 추가한 시험 중 git add -A의 기대 규칙명만 BASE의 git DENY로 바로잡는다. 실제 거부 판정은 약화하지 않는다.
- T1: 허용된 읽기와, 같은 경로를 실제로 바꾸는 명령을 짝지어 검증한다.
- T2: 공백·인용 경로를 보호 경로로 직접 인식하고, 실제 변경이 거부되는지도 검증한다.
- T3: 출력 옵션은 DD가 있는 경로와 없는 보호 경로 양쪽에서 BASE 판정을 유지한다.
- T4: 인용 옵션, -C/-c, 경로 안의 옵션 문자열, 붙임형·혼용을 구분한다.
- T5: tmp_path 아래에 session/outside 형제 경로를 실제로 만들고, resolve 결과와 비링크 조건을 단언한다.
기존 세 목적은 유지하고, lookup이 실제로 호출됐는지 단언한다.
- 내부 오류 exit 2
- 조회 실패 시 ASK/DENY
- 빈 목록 시 ASK
main의 기본 ROOT 동작은 유지하고, 명시적 합성 root 주입 seam만 시험한다.

### 6.3 시험 시각 보정과 예약 명령 출력

- tests/test_redaction_and_cli.py: SCAN-FIXTURE-CLOCK-01 입력 그대로. conftest.NOW 고정 시각으로 scanned_at과 선택 시각을 맞추고 기존 출력 단언을 유지한다.
- src/moneylab/cli.py: CLI-COMMAND-WRAP-01 입력 그대로. 변경은 cmd_econ_fwd_attempt_reserve의 예약 명령 출력에 soft_wrap=True와 주석을 더한 것뿐이다.
- tests/test_econ_fwd_collection.py: CLI-COMMAND-WRAP-01 입력 그대로. 회귀 시험 test_output_policy_reserve_command_stays_on_one_line을 더하고 기존 "명령을 실행하지 않음" 단언을 유지한다.
- 세 파일은 입력과 다르게 바꾸지 않는 것이 원칙이다. CHECK 실패 뒤 수정이 필요하면 §8.3 조건 안에서 그 실패의 직접 원인만 고치고, §7 자료에 입력 대비 차이를 따로 적는다.
- 운영 코드 변경은 cli.py의 위 한 줄로 한정한다. 시간 단언·skip·xfail·fixture 날짜·시스템 시계는 바꾸지 않는다.

## 7. Codex CLI 최종 검토

성공한 LINT·TYPECHECK·TEST_TARGETED·TEST_FULL 뒤 별도 Codex CLI 검토를 한 번만 한다.
Claude가 Git Bash에서 다음 형식으로 호출하며, 입력은 stdin이다:
"$(cygpath -m "$LOCALAPPDATA")/Programs/OpenAI/Codex/bin/codex.exe" --cd "$WT" --sandbox read-only --ask-for-approval never exec --ephemeral --json
실행 직전에 실제 실행 파일 경로와 버전을 기록한다. 호출의 종료 코드도 기록하며, 0이 아니면 STOP한다. 호출은 §4.3 감시 대상이다.
stdin 자료: 실행 담당이 읽은 여섯 파일의 실제 원문, BASE 원문, diff, 입력 대비 차이(§6.3), 해시, S_FULL, 실행 증거.
reviewer는 도구 호출·편집·시험 없이 그 자료만 검토한다.
이 검토는 별도 호출 검토이며, 사람·CI의 독립 검증이라고 부르지 않는다.
CLI 실행 전후 git diff --binary SHA256과 여섯 파일 원바이트 SHA256이 S_FULL과 같아야 하고, §9.4 매니페스트 MF2·MF3이 MF0과 바이트 단위로 같아야 한다. 지적이 나오면 재검토 예산이 없으므로 STOP한다.

## 8. 예산과 시간

taskctl 원장 한도: 시간 14400 s, FIX 2, TEST_FULL 1, 같은 실패 2. 원장 시간은 init(DELEGATE 이벤트) 시점부터 센다.
작업 시계 W: M_GATE 시작 UTC부터 잰다. W ≥ 원장 경과이므로 아래 조건은 W로 판단한다.
W = 14400 s는 성공 완료와 후속 단계 진입의 기한이다(§8.2). 실행 시간의 강제 상한이 아니다.
원장 밖 별도 집계(실행 담당이 step마다 함께 보고한다):
- init 전 시간, W 경과
- 실제 pytest 호출: 관련 시험 최대 2회(CHECK_COMMAND_3·4), 전체 1회(CHECK_COMMAND_5), 집중 E2E 1회(CHECK_COMMAND_6). 계획 3회, 최대 4회.
- 커밋 전 전체 pytest 최대 1회. 커밋 후 pytest는 집중 E2E 1회뿐이다.
- CLI 검토 1회
- 커밋: C1 한 번, Ci 한 번
GUARD-01~05(R1·R2 포함)의 시간·pytest 소비량은 이 예산에 합치지 않고 따로 보고한다. taskctl이 외부 소비량을 자동 이월한다고 주장하지 않는다.

### 8.1 단계 계획과 시작 조건

| 단계 | 범위 | 계획값 | 시작 조건(W 경과) |
| --- | --- | --- | --- |
| S1 준비·관련 검사 | M_GATE부터 TEST_TARGETED ok까지(SETUP_ENV, 두 IMPLEMENT와 인계, LINT, TYPECHECK, 수정 회차 포함) | 3600 s | W = 0(M_GATE 시작) |
| S2 전체 시험 | TEST_FULL step start부터 step end까지 | 6000 s | ≤ 5100 s |
| S3 CLI 검토 | 자료 준비부터 호출 종료 기록까지 | 900 s | ≤ 11100 s |
| S4 감사·커밋 | LOCAL_AUDIT부터 §9.3 확인까지 | 600 s | ≤ 12000 s |
| S5 집중 E2E | CLEAN_E2E step start부터 step end까지 | 1200 s | ≤ 12600 s |
| S6 마무리 | 보존 대조부터 publish-draft 보고까지 | 600 s | ≤ 13800 s |
계획값 합계 12900 s, 남는 여유 1500 s.
S2–S6의 시작 조건 = 14400 − (그 단계와 뒤 단계 계획값의 합). 여유 1500 s는 앞 단계 초과분만 흡수한다.
S1 안의 추가 조건: TEST_TARGETED 시작 시 W + ⌈1.10 × E⌉ ≤ 5100이어야 한다. E는 CHECK_COMMAND_3에서는 700 s(⌈1.10 × 700⌉ = 770, 즉 W ≤ 4330), CHECK_COMMAND_4에서는 CHECK_COMMAND_3의 호출 전후 UTC 차이다.
근거값(추정용, 보장 아님):
- R2 전체 시험 F = max(4976.44, 4985) = 4985 s. ⌈1.10 × 4985⌉ = 5484 ≤ 6000. GUARD-04 C5 실측 5381.39 s.
- R2 JUnit의 관련 7개 파일 testcase 시간 합 621.4 s(수집 시간 제외). ⌈1.10 × 621.4⌉ = 684 ≤ 700 ≤ 1200.
- R2는 FAIL 기록이며 basetemp 경로 길이가 이 계약과 다르다. 이 값들은 계획값 산정에만 쓴다.

### 8.2 기한과 실행 시간 초과 처리

기한:
- W = 14400 s는 성공 완료와 후속 단계 진입의 기한이다.
- 성공 완료는 LOCAL_DONE까지의 모든 성공 step, pr-text 등록, READY_TO_PUBLISH, publish-draft 보고가 W ≤ 14400 s 안에 끝난 경우뿐이다.
- 어떤 단계·step·호출도 W > 14400 s에서 새로 시작하지 않는다(아래 종료 결과 기록과 STOP 기록은 제외). 호출 사이에 W가 14400 s를 넘은 경우도 같으며, STOP 기록만 한다. §8.1의 시작 조건은 이 기한 안에서 계획값을 확보하기 위한 더 이른 조건이다.
계획값 초과(기한 안):
- 계획값은 실행 중 강제 중단 한도가 아니다. 실행 중인 pytest·CLI 검토는 중단하지 않는다.
- 한 단계가 계획값을 넘으면 끝난 뒤 실측을 기록하고, 다음 단계의 시작 조건을 실제 W로 판단한다. 충족하지 못하면 시작하지 않고 STOP한다.
- S2 실측이 6000 s를 넘었으면 초과분은 여유에서 빠진다. S3 시작 조건은 표 값 그대로 적용한다.
기한 초과(실행 중 W가 14400 s를 넘은 경우):
- 실행 중인 호출은 중단하지 않고 종료를 기다린다.
- 종료 뒤에는 그 호출의 종료 결과만 기록한다: 종료 코드, 결과 줄, 종료 UTC, 로그·JUnit SHA256, 원장 step end(결과 그대로). 이어서 §10에 따라 STOP을 기록한다.
- 그 밖의 step·검사·보존 대조·매니페스트·CLI 검토·감사·stage·커밋·E2E를 시작하지 않는다.
- 초과 결과는 결과가 성공이어도 참고값이다. 다음 단계 진입, LOCAL_DONE, READY_TO_PUBLISH의 통과 근거가 될 수 없다.
- 실행 중 호출을 기다리는 정책은 실제 실행 시간을 14400 s 이내로 강제한다는 뜻이 아니다. 기다린 결과 W가 14400 s를 넘을 수 있으며, 그 경우는 성공 완료가 아니다.
금지: 예산 복구, 예산·기한·만료 연장, 기한 초과 뒤 새 호출 시작(위 종료 결과 기록과 STOP 기록은 제외).

### 8.3 수정 조건

- 남은 관련 시험(CHECK_COMMAND_4)이 있고 TEST_FULL을 아직 쓰지 않았을 때만 IMPLEMENT 수정을 시작한다.
- TEST_FULL이 실패하면 재실행 예산이 없으므로 수정하지 않는다. step end fail을 기록하고 STOP한다.
- 집중 E2E 예산을 구현 시험에 쓰지 않는다. Ci 뒤 실패하면 STOP한다.

## 9. 감사와 바이트

여섯 허용 파일은 UTF-8 BOM 없이 LF로 저장한다. 원바이트 CR=0을 확인한다.

### 9.1 시험한 소스 S_FULL

TEST_FULL step start 직전과 step end 직후에 같은 명령으로 다음을 기록한다:
- HEAD, tree, git status --porcelain=v1 -uall, index 비어 있음
- 여섯 파일 각각의 원바이트 SHA256·크기와 git hash-object -- FILE 값
- git diff --binary SHA256
두 기록이 같아야 한다. 이 값을 S_FULL로 고정한다. 다르면 STOP한다.
같은 두 시점에 §9.4 매니페스트 MF0(직전)·MF1(직후)을 만든다. MF1은 MF0과 같아야 한다.
TEST_FULL 이후 커밋까지 여섯 파일과 diff는 바뀌지 않아야 한다. 수정 IMPLEMENT는 TEST_FULL 뒤에 열 수 없다(§8.3).

### 9.2 LOCAL_AUDIT와 stage

- 원바이트 SHA256, git hash-object --no-filters -- FILE, 필터 적용 hash-object 값을 비교한다.
- 원바이트 SHA256·hash-object·diff SHA256이 S_FULL과 같아야 한다.
- LOCAL_AUDIT 안에서 stage 전에 §9.4 매니페스트 MF4를 만든다. MF4는 MF0과 같아야 한다.
- stage 직전에 감사 SHA256을 다시 확인한다. index는 비어 있어야 한다.
- stage 명령은 git add -- .claude/hooks/guard.py tests/test_agent_guard.py docs/agent_workflow.md tests/test_redaction_and_cli.py src/moneylab/cli.py tests/test_econ_fwd_collection.py 한 번뿐이다.
- stage 뒤 확인: staged 집합은 여섯 파일뿐, diff --cached --check 통과, staged blob = 감사 바이트.

### 9.3 커밋 뒤 확인

- Ci 부모는 C1 하나
- diff(C1,Ci)는 여섯 허용 파일의 수정뿐
- 여섯 파일 각각 커밋 blob 바이트의 SHA256 = S_FULL 원바이트 SHA256 = 감사 원바이트 SHA256
- git diff --binary C1 Ci의 SHA256을 기록하고 S_FULL diff SHA256과 비교한 결과를 보고한다
- tracked·untracked clean
- 위 확인 뒤 §9.4 매니페스트 MF5를 만든다. MF5는 MF0과 같아야 한다.
- CLEAN_E2E step start 직전에 HEAD = Ci이고 여섯 파일 원바이트 SHA256이 S_FULL과 같을 것. 이어서 매니페스트 MF6을 만든다. MF6은 MF0과 같아야 한다. 따라서 집중 E2E는 커밋된 소스이자 전체 시험에서 시험한 소스에서 실행된다.
§2.4 보존 대조를 마쳐야 LOCAL_DONE으로 간다.

### 9.4 소스 매니페스트

목적: 여섯 허용 파일 밖의 소스·설정이 전체 시험 뒤 바뀌지 않았음을 확인한다. 여섯 파일의 S_FULL·감사·staged blob·commit blob 대조(§9.1–9.3)는 그대로 유지하며, 매니페스트는 그 대조를 대신하지 않는다.
대상: CWD WT에서 git ls-files -z가 내는 추적 파일 중 다음에 해당하는 것 전부.
- 경로가 .py로 끝나는 파일
- 파일 이름이 pyproject.toml인 파일
- 파일 이름이 requirements로 시작하고 .txt로 끝나는 파일
위치(디렉터리)는 따지지 않는다. 추적되지 않은 파일은 대상이 아니다. 추적 파일 밖의 변화는 기존 status·범위 검사가 맡는다.
형식:
- 한 줄에 한 파일: <원바이트 SHA256 64hex> <바이트 크기 10진> <저장소 상대 경로>. 경로는 git ls-files가 낸 그대로('/' 구분)다.
- 경로의 Python 문자열 정렬 순서로 정렬한다. 줄 끝은 LF이고 마지막 줄 뒤에도 LF가 있다. UTF-8로 쓴다.
- 해시와 크기는 작업 파일 원바이트로 계산한다. 줄 끝 정규화·필터·인코딩 변환을 하지 않는다. CRLF와 LF는 서로 다른 바이트로 취급한다.
- 참고: WT의 다른 추적 파일은 autocrlf 체크아웃으로 CRLF일 수 있고, 여섯 허용 파일은 LF다. 매니페스트는 이 차이를 그대로 기록한다.
저장 위치: T/manifest/ 아래에만 새 파일로 쓴다. 저장소 안에는 쓰지 않으며, 소스 파일과 ALLOWED_FILES는 늘리지 않는다. 매니페스트는 커밋하지 않는다.
MANIFEST_BODY(FRAME_MAIN_CMD 본문, <MF>는 이번 매니페스트 경로): ./.venv/Scripts/python.exe -P -B -c "import hashlib, pathlib, subprocess, sys; out = pathlib.Path(sys.argv[1]); names = subprocess.run(['git', 'ls-files', '-z'], capture_output=True, check=True).stdout.decode('utf-8').split(chr(0)); sel = sorted(p for p in names if p and (p.endswith('.py') or p.rsplit('/', 1)[-1] == 'pyproject.toml' or (p.rsplit('/', 1)[-1].startswith('requirements') and p.endswith('.txt')))); rows = ['%s %d %s' % (hashlib.sha256(b).hexdigest(), len(b), p) for p in sel for b in [pathlib.Path(p).read_bytes()]]; data = (chr(10).join(rows) + chr(10)).encode('utf-8'); f = out.open('xb'); f.write(data); f.close(); print('manifest', len(sel), hashlib.sha256(data).hexdigest())" "<MF>"
비교 본문(MF1–MF6): MANIFEST_BODY에 이어 cmp "$T/manifest/<MF0 파일>" "<MF>"를 같은 본문에서 실행한다. cmp가 0이 아니면 본문이 실패하고 STOP한다.
시점과 이름(NN은 §4 로그와 같은 호출 순서 번호):
| 이름 | 시점 | 기준 |
| --- | --- | --- |
| MF0 | TEST_FULL step start 직전(S_FULL 첫 기록과 같은 때) | 기준값 |
| MF1 | TEST_FULL step end 직후 | MF0 |
| MF2 | §7 CLI 검토 호출 직전 | MF0 |
| MF3 | §7 CLI 검토 호출 종료 직후 | MF0 |
| MF4 | LOCAL_AUDIT 안, stage 전 | MF0 |
| MF5 | 커밋 뒤 §9.3 확인 중 | MF0 |
| MF6 | CLEAN_E2E step start 직전 | MF0 |
MF0 추가 조건: 여섯 허용 파일 중 .py 다섯 개의 줄이 S_FULL 원바이트 SHA256·크기와 같을 것.
판정:
- 경로 누락, 경로 추가, 원바이트 SHA256·크기 차이는 모두 STOP이다. 차이 수정·재생성·재비교로 맞추지 않는다.
- 대상 파일을 읽지 못하면(없는 파일 등) 본문이 0이 아닌 코드로 끝나며 STOP이다.
- 매니페스트 생성과 비교는 읽기 동작이며 pytest·명령 호출 예산에 넣지 않는다. 각 매니페스트는 한 번만 만든다.
기록: 각 매니페스트의 파일 수, 파일 SHA256·바이트, cmp 결과를 실행 기록과 최종 보고에 남긴다.

## 10. STOP와 최종 보고

STOP 사유:
- BASE·계보·바이트·범위·보존 불일치, 입력 해시 불일치
- 실제 권한 거절·DENY·hook 오류
- 시간·만료·횟수 초과, §8.1 시작 조건 불충족
- 판정 완화 위반, 병렬 호출, 검토 중 diff 변경, S_FULL 불일치, 커밋 뒤 실패
- 매니페스트 불일치(경로 누락·추가·원바이트 차이)나 생성 실패
- 기한 초과(§8.2). 실행 중이던 호출의 종료 결과만 기록한 뒤 STOP한다.
- 출력 경로 존재(mypy 캐시 제외)
- 0이 아닌 틀 코드(90·91)·ENV_PROBE 코드
- M_COMMAND_1의 코드 4·5
시험 실패는 step end fail로 기록하고 상태·잔여 예산·수정 가능 범위를 평가한다.
허용 범위와 §8 조건 안에서 고칠 수 있으면 즉시 TERMINAL로 만들지 않는다.
고칠 수 없거나 명시적 종료 조건이면 phase-set TERMINAL/STOPPED로 기록하고 추가 구현을 하지 않는다.
TERMINAL 원장은 고치거나 되돌리지 않는다.
최종 보고에 넣을 것(각각 구분):
- init 전 시간, W 경과, 단계별 계획값과 실측, 감시 지연
- 본 작업 원장 집계와 원장 밖 별도 집계(실제 pytest 호출 수: 관련·전체·집중 E2E 각각)
- 전체 시험 결과와 집중 E2E 결과. 집중 E2E는 "집중 E2E(7개 파일)"로만 표기한다.
- S_FULL, 커밋 blob 대조, 매니페스트 MF0–MF6(파일 수·SHA256·cmp 결과), 보존 대조 결과
- 성공 완료 여부(§8.2 기한 안 완료인지). 기한을 넘긴 결과는 참고값으로 따로 표기한다.
- M_COMMAND_1 결과와 U1·U2 상태
- GUARD-01~04 이력, GUARD-05 R1·R2 FAIL 이력
- taskctl publish-draft가 만든 다음 승인문
PUBLISH 권한은 별도 사용자 승인 전까지 없다.
