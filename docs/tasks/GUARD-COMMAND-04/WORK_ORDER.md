# GUARD-COMMAND-04 Work Order

STATUS: ISSUED
VERSION: 1.1
WORK_ORDER_CONTRACT_VERSION: v1.4
TASK_ID: GUARD-COMMAND-04
WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_ID: GUARD-COMMAND-04
TITLE: guard 인자 경계 수정 완료 및 고정 계약의 홈 경로 검사 예외
PREDECESSOR: GUARD-COMMAND-03 TERMINAL/STOPPED
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959
TARGET_BRANCH: codex/guard-command-04
TARGET_WORKTREE: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab
BOOT_PY: C:/MoneyLab/.venv/Scripts/python.exe
REQUIRED_CI: pytest

## 0. 상태와 권한

이 파일은 바이트 수락용 발행 후보다. STATUS는 최종 수락 시 사용할 상태이며 파일 생성만으로 실행 권한이 생기지 않는다.
현재 세션 사용자의 별도 DELEGATE가 있어야 실행한다. 이 계약은 GUARD-03의 원장이나 계약을 바꾸지 않는다.
이 계약을 수락하면 원본을 고치지 않고 이 바이트 그대로 최초 배치한다.

## ALLOWED_FILES

- M .claude/hooks/guard.py
- M tests/test_agent_guard.py
- M docs/agent_workflow.md
- M tests/test_repo_hygiene.py

## DELEGATION

DELEGATION_SCHEMA: moneylab.delegation/1
LEDGER_TASK_ID: GUARD-COMMAND-04
BUDGET_TIME_SECONDS: 12668
BUDGET_FIX: 3
BUDGET_PYTEST: 2
BUDGET_SAME_FAIL: 2
REQUIRED_CI: pytest
PR_TITLE: fix(guard): separate command options from path arguments
SETUP_COMMAND_1: C:/MoneyLab/.venv/Scripts/python.exe -P -B -m venv C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv
SETUP_COMMAND_2: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir --no-deps --no-index C:/mltmp/guard-command-mypy-preflight-01/wheels/mypy-2.4.0-py3-none-any.whl
SETUP_COMMAND_3: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir -r C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/requirements-dev.txt
SETUP_COMMAND_4: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir --no-deps -e C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab
SETUP_COMMAND_5: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pip freeze --all
SETUP_COMMAND_6: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -c "import sys, moneylab, pytest, ruff, mypy, coverage; print(sys.version); [print(m.__name__, m.__file__) for m in (moneylab, pytest, ruff, mypy, coverage)]"
CHECK_COMMAND_1: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m ruff check --no-cache .claude/hooks/guard.py tests/test_agent_guard.py tests/test_repo_hygiene.py
CHECK_COMMAND_2: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m mypy --config-file C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/pyproject.toml --cache-dir C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/mypy-cache
CHECK_COMMAND_3: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/pytest-targeted-2 -q -rA
CHECK_COMMAND_4: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/pytest-full-1 -q -rA
CHECK_COMMAND_5: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/pytest-full-2 -q -rA
CHECK_COMMAND_6: C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab/.venv/pytest-e2e -q -rA

## 1. 역할·도구·금지

실행 주체는 역할별로 나눈다. Codex는 bootstrap과 배포 전 guard.py 수정까지만 수행한다.
Claude Code가 나머지 구현·시험·원장·감사·로컬 커밋·E2E·최종 보고를 수행한다.
별도 Codex CLI가 최종 코드·증거를 읽기 전용으로 검토한다. 두 실행 주체는 동시에 작업하지 않는다.
Codex 담당: main ref 조회·fetch, 새 worktree·계약 C1, 독립 venv·고정 설치, taskctl init·SETUP_DONE,
첫 IMPLEMENT에서 .claude/hooks/guard.py 입력 바이트 복사·정적 대조·필요한 수정, 해당 step 종료와 인계 보고다.
Claude 담당: 인계 뒤 tests/test_agent_guard.py와 docs/agent_workflow.md 입력 복사 및 수정,
tests/test_repo_hygiene.py의 좁은 예외, 모든 CHECK, Codex CLI 검토 호출, 이후 로컬 완료 단계다.
Claude가 현재 세션 밖 .claude/hooks/ 파일을 쓰도록 시도하거나 다른 셸·인라인 코드로 쓰기를 대신하지 않는다.
guard.py 추가 수정이 필요하면 편집 전에 이유·남은 예산을 보고하고 Codex에 인계한다. 자동 CLI 쓰기 연결은 가정하지 않는다.
승인 형식은 DELEGATE: GUARD-COMMAND-04 WO_SHA256=<64hex> BASE=<40hex> EXPIRES_UTC=<UTC>다.
만료는 사용자가 승인문에 적되, 기존 승인 만료 2026-12-11T03:00:00Z보다 늦을 수 없다.
Codex는 실제 Codex 도구 권한을 따르며 Claude hook이 Codex에서 실행된다고 가정하지 않는다.
Claude는 자기 세션의 활성 guard·settings·권한 창을 그대로 따른다. 기존 세션의 활성 hook은 바꾸지 않는다.
정상 단계마다 채팅 승인을 다시 요구하지 않는다. 모든 도구 호출은 한 번에 하나씩 순차로 실행한다.
권한 거절·guard DENY·hook 오류는 우회·변형 재시도 없이 STOP한다.
ALLOWED_FILES 밖 tracked 파일, Git 설정·속성·활성 hook·settings·보안 정책은 변경하지 않는다.
push·PR·merge·활성 hook 배포·DIAG 재개·기존 원장 재개·예산 복구·만료 연장은 금지한다.
이 task의 guard와 자기보호 시험 변경은 위 네 파일 안에서만 허용하는 사용자 수락 대상의 좁은 예외다.
docs/tasks/GUARD-COMMAND-04/**는 항상 보호한다. 최초 계약 배치·C1 한 번만 SETUP 예외이며 이후 수정하지 않는다.
그 외 ALLOWED_FILES 밖 모든 tracked 경로는 보호한다.

## 2. 이전 작업과 보존

GUARD-03은 C1 1326803a264d2b794a70f793d6d1ce444f0c48ad에서 STOP했다.
부모는 CANONICAL_BASE_SHA, tree는 ee2275074808c5b645112edbab2d8cf7f7ecf990다.
고정 WO SHA-256은 73dd8335315b86a6454fcdc08cd5eefdbb81d5a3fcefc788770749c424d53068, 25636 B다.
원장은 이벤트 13개, TERMINAL/STOPPED, code IMMUTABLE_WO_HYGIENE_SCOPE_CONFLICT다.
기존 기록: 경과 1732 s, FIX 0, TEST_FULL 0, 같은 실패 1. targeted 1회와 CLI 검토 2회를 소비했다.
ruff 통과, mypy 14개 소스 통과. targeted는 2 failed, 993 passed, 32 skipped, 3 xfailed다.
실패는 새 시험의 add -A 기대 규칙명 오류 및 고정 WO 홈 경로 검출이다. 어떤 실패도 지우거나 통과로 고치지 않는다.
사용 가능한 남은 시간은 14400 - 1732 = 12668 s이며 시간 예산을 새로 14400 s로 복구하지 않는다.
GUARD-04 원장 시간과 위 1732 s를 함께 보고한다. 원장 init 전 작업은 별도 시간으로 보고한다.
후속 계약 준비·검토 시간은 별도 문서 작업 시간으로 기록하며 실행 예산과 구분한다. 이 구분도 새 수락 대상이다.

GUARD-03의 읽기 전용 구현 입력은 다음 세 파일이다.
기준 경로 C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/ 아래:
- .claude/hooks/guard.py SHA256 7fcbf4dd263f46d18fd437ef57fbb978da2164af2afbe2201a1d158c972268d7
- tests/test_agent_guard.py SHA256 cf78b6691664523a0182e9f6463833d4f646b1fa9a24c3adbb45bb5122e7f0a1
- docs/agent_workflow.md SHA256 f1ff537f65fa5a15e44b9b988b307166104da684a5c5cd3da467af4d5e3b8d57
새 WT의 IMPLEMENT에서만 위 바이트를 복사한 뒤 필요한 수정을 할 수 있다. 원본은 고치지 않는다.

GUARD-01·02·03 worktree, venv, 캐시, 계약·원장·실패 기록, preflight, DIAG 부분 구현,
연구 데이터와 기존 활성 hook·settings를 보존한다.
GUARD-03은 진입 및 LOCAL_DONE 전 HEAD·tree·tracked status·index·위 세 파일·WO·원장 13개 파일 해시를 대조한다.
GUARD-01·02는 같은 두 시점에 HEAD·tree·tracked status·index·세 소스·계약·원장 이벤트 파일 해시를 대조한다.
GUARD-01의 HEAD는 e64c6ca2b04f2dc80a0faa38bf53507c59b8aba1, tree 8b5b568031796c25e07cf23895b87709e7820287,
세 파일 M, index 비어 있음이다. diff --binary SHA256은 2fe5dd9e580ed93ea1f5b5b72ad22abd240ad2fa6c59690b051b70a52b0ece38다.
GUARD-02의 HEAD는 e25ddb1df5070924fc6a9f26317e3830f8ac94ae, tree d420dd8af3a01ffcdc20d3935a8fdab091924c24,
tracked·index clean, 이벤트 5개, TERMINAL/STOPPED다.
GUARD-01·02·03 원장이나 상태를 손으로 편집하지 않는다. 기존 출력도 삭제하지 않는다.

## 3. 환경과 설치

WT는 TARGET_WORKTREE, PY는 WT/.venv/Scripts/python.exe다.
공식 순수 Python mypy 휠을 읽기 전용 설치 입력으로 쓴다.
C:/mltmp/guard-command-mypy-preflight-01/wheels/mypy-2.4.0-py3-none-any.whl
SHA256 d01c5d26a352acc6d5cf3128225477e1e8465e8d3029d4c345807fbf7f3cf093, 2800734 B다.
누락·불일치이면 STOP하며 다른 배포본으로 바꾸지 않는다.
SETUP_COMMAND_1–6을 그대로 한 번씩 실행한다. 고정 requirements 24개 버전과 일치해야 하며
추가 배포는 moneylab editable 및 pip뿐이다. mypy는 2.4.0, Purelib true, py3-none-any,
import는 WT/.venv 아래 __init__.py여야 한다. 컴파일된 mypy로 바꾸거나 Windows 정책을 변경하지 않는다.
Python 3.14.8, moneylab import는 WT/src, pytest·ruff·mypy·coverage import는 WT/.venv 아래여야 한다.
검사·taskctl 실행은 PYTHONDONTWRITEBYTECODE=1을 자식에게 상속하고 -P -B를 쓴다.
설치 시 .venv 안 bytecode는 허용하되 그 밖 __pycache__ 생성은 STOP이다.
ruff --no-cache, mypy WT/.venv/mypy-cache, pytest 고정 basetemp와 no:cacheprovider만 사용한다.
TYPECHECK는 기존 pyproject 범위 14개 소스이며 guard·tests 타입 검증의 근거로 보고하지 않는다.

## 4. guard 구현 요구

단일 단순 Bash를 POSIX 토큰화하고 대소문자를 보존한다. 허용 형식에서 경로 위치로 확인한 토큰만
protected-path 변경 동사 오탐 검사에서 제외한다. 명령·옵션·REV, redirect·locked 및 모든 기존 deny·ask는 유지한다.
허용되는 판정 완화는 아래 형식의 기존 protected-path DENY가 최종 PASS로 바뀌는 경우뿐이다.
DENY→ASK, ASK→PASS 또는 표 밖 완화는 금지한다.
PowerShell·복합 셸·확장·미지원 형식은 경로 제외 없이 기존 판정을 그대로 낸다.
controlled_read와 taskctl 판정은 바꾸지 않는다.

허용 형식과 제외 위치:
- sha256sum [--] FILE: FILE 하나
- wc -c [--] FILE: FILE 하나
- cmp [--] FILE1 FILE2: 두 파일
- git [-C DIR] status: DIR
- git [-C DIR] diff/log -- PATH: DIR 및 PATH 하나
- git [-C DIR] show REV:PATH 또는 cat-file -p REV:PATH: DIR 및 PATH 부분, REV는 계속 검사
- git [-C DIR] ls-tree REV -- PATH: DIR 및 PATH 하나
- git [-C DIR] add -- FILE: DIR 및 실제 단일 일반 파일
git -C는 분리형 대문자만 경로이며 소문자 -c는 설정 옵션이다. 붙임형과 추가 옵션은 미지원이다.
add는 CWD와 -C 순서로 해석하며 없는 파일·디렉터리·링크·junction·pathspec magic·glob·다중 경로·
-A/-u/-p/-f/-N을 예외로 허용하지 않는다. 판정 시점과 실행 사이 경합은 보장하지 않는다.
stage PASS는 파일 수정 승인이나 settings 권한 창을 대신하지 않는다.
실제 /bin/dd, rm, mv, cp, sed -i, tee, redirect, checkout, restore, rm의 판정은 BASE와 같아야 한다.
git diff 출력 옵션에는 예외가 없으며 BASE에서 이미 PASS인 경로가 차단된다고 주장하지 않는다.
공백 task ID·ERRATA 파일명도 보호로 직접 인식하고 같은 경로 변경 명령의 거부를 시험한다.
문서에는 지원 형식·제외 위치·미지원 처리·위 한계를 실제 코드와 같게 적는다.

## 5. 좁은 개인정보 검사 예외

tests/test_repo_hygiene.py에서 HOME_PATH_ACCEPTED에
docs/tasks/GUARD-COMMAND-04/WORK_ORDER.md 한 경로와 최종 수락한 WO_SHA256 한 값만 추가한다.
해당 파일의 CRLF→LF 정규화 바이트 SHA256이 그 값과 같을 때 user home path 라벨만 허용한다.
다른 라벨·파일·한 바이트 변조·중복·기존 pin·기존 허용 목록은 그대로 검사한다.
SCAN_EXCLUDE 확대, SECRET_PATTERNS 변경, 검사의 생략·skip·xfail 추가는 금지한다.
기존 일반 예외 검증을 유지하고 GUARD-04의 정확한 계약·변조·다른 라벨 보존 사례를 추가한다.
test_neither_mechanism_removes_other_labels_or_the_mismatch의 HOME_PATH_ACCEPTED 길이 단언만 2에서 3으로 바꾼다.
기존 두 경로·해시와 신규 경로·최종 승인 해시의 정확한 세 항목 집합도 따로 단언하여 범위 확대를 막는다.
정확한 계약을 가져올 때 원본 바이트와 Git blob을 구분한다. 이 예외는 계약 경로 공개에 대한 사용자 수락 대상이다.
추가한 guard 시험의 add -A 기대 규칙명은 BASE의 기존 git DENY로 바로잡는다. 실제 거부 판정을 약화하지 않는다.

## 6. 시험과 검토

기존 skip·xfail·판정 단언은 변경하지 않는다. GUARD-03에서 새로 추가한 잘못된 기대 규칙명 하나만 정정한다.
검사 예외 개수 단언의 변경은 §5의 세 항목 고정 단언과 함께하는 경우에만 허용한다.
T1 허용 읽기와 같은 경로의 실제 변경 명령을 짝지어 검증한다.
T2 공백·인용 경로를 보호로 직접 인식하고 실제 변경 거부도 검증한다.
T3 출력 옵션은 DD가 있는 경로와 없는 보호 경로 양쪽에서 BASE 판정을 유지한다.
T4 인용 옵션, -C/-c, 경로 안 옵션 문자열, 붙임형·혼용을 구분한다.
T5 tmp_path 아래 session/outside 형제 경로를 실제 만들고 resolve와 비링크 조건을 단언한다.
기존 세 목적(내부 오류 exit 2, 조회 실패 ASK/DENY, 빈 목록 ASK)은 유지하고 lookup이 실제 호출됐는지 단언한다.
main의 기본 ROOT 동작을 유지하고 명시적 합성 root 주입 seam만 시험한다.

GUARD-03의 설계 검토 호출 두 건은 소비 이력으로 유지한다. 새 설계 CLI 호출은 하지 않는다.
기존 설계 검토 결과와 이번 예외를 실행 담당이 먼저 대조한다.
Codex bootstrap 인계 때 최종 검토 입력 요건과 이미 소비한 CLI 2회 기록도 Claude에 전달한다.
성공한 LINT·TYPECHECK·TEST_TARGETED·TEST_FULL 뒤 별도 Codex CLI 최종 코드·증거 검토는 한 번만 남는다.
형식은 codex.exe --cd WT --sandbox read-only --ask-for-approval never exec --ephemeral --json 이다.
이전 자식 명령 생성 실패를 피하기 위해 실행 담당이 읽은 실제 원문·BASE 원문·diff·해시·실행 증거를
stdin 데이터로 전달하며 reviewer는 도구 호출·편집·시험 없이 그 자료만 검토한다.
이는 별도 호출 검토이며 사람·CI 독립 검증이라고 부르지 않는다.
CLI 실행 전후 git diff --binary SHA256이 같아야 한다. 지적 후 재검토 예산이 없으므로 STOP한다.

## 7. 생성과 taskctl 순서

승인 후 origin URL https://github.com/swk3169/MoneyLab.git 및 저장소 common dir를 확인한다.
main ref fetch는 한 번만 git -C C:/MoneyLab fetch --no-tags --no-recurse-submodules origin refs/heads/main:refs/remotes/origin/main 으로 수행한다.
fetch 뒤 origin/main이 CANONICAL_BASE_SHA와 다르거나 충돌 경로·branch가 있으면 STOP한다.
BASE commit과 BASE_TREE를 확인한 뒤 아래 명령으로 새 공간을 한 번 만든다.
git -C C:/MoneyLab worktree add -b codex/guard-command-04 C:/Users/USER/.codex/worktrees/guard-command-04/MoneyLab dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
승인 바이트를 docs/tasks/GUARD-COMMAND-04/WORK_ORDER.md에 배치하고 C1 한 번만 만든다.
C1 부모는 BASE 하나, 변경은 WO 추가 하나, 커밋 blob SHA256은 승인값이어야 한다.
BOOT_PY 읽기 전용 bootstrap으로 PYTHONPATH=WT/src, -P -B, bytecode 환경을 적용하고 import 위치를 확인하여 taskctl init 한다.
SETUP_ENV 여섯 명령 완료·조건 확인 뒤 SETUP_DONE으로 전이한다.
Codex가 첫 IMPLEMENT에서 guard.py만 복사·정적 검토·수정한다. tests와 docs는 이 단계에서 편집하지 않는다.
Codex는 step end ok 뒤 열린 step이 없음을 확인하고 status가 만든 resume_draft, HEAD·tree·diff 해시,
파일 원바이트 해시와 잔여 예산을 보고하여 Claude로 인계한다. 정상 인계 때문에 TERMINAL로 전환하지 않는다.
사용자가 새 Claude 세션에 해당 RESUME 문장과 이 계약의 역할 승인을 전달해야 한다.
Claude는 상태·바이트·원장·만료·예산을 대조하고 record-message RESUME으로 새 nonce를 기록한다.
기존 nonce를 재사용하거나 원장 파일을 손으로 바꾸지 않는다. 인계 대기 시간도 원장 시간 예산에 포함된다.
그 뒤 Claude가 두 번째 IMPLEMENT에서 나머지 세 허용 파일을 작성·수정하고 step을 종료한다.
첫 IMPLEMENT 뒤 검사를 실행하지 않으므로 이 정상 인계를 실패 수정 회차로 세지 않는다. 실제 taskctl 집계도 보고한다.
LINT=CHECK_COMMAND_1, TYPECHECK=2, TEST_TARGETED=3, TEST_FULL 최초=4, 마지막=5다.
마지막 IMPLEMENT 뒤 네 종류 검사가 모두 성공해야 한다.
코드·증거 검토 통과 뒤 LOCAL_AUDIT, LOCAL_COMMIT(Ci 한 번), CLEAN_E2E=CHECK_COMMAND_6,
LOCAL_DONE, pr-text 등록, READY_TO_PUBLISH, publish-draft 보고 순서로 진행한다.
LOCAL_COMMIT 바로 앞 완료 step은 LOCAL_AUDIT여야 한다.
각 검사 전후 tracked 상태와 ignored 최상위 항목이 같아야 하며 검사 출력은 지정 .venv 경로에만 만든다.
C1 메시지는 docs(task): add GUARD-COMMAND-04 work order, Ci는 fix(guard): separate command options from path arguments.
C1 메시지에는 Co-Authored-By: Codex <noreply@openai.com>을 넣는다.
Ci에는 실제 참여자인 Codex <noreply@openai.com>과 Claude Code <noreply@anthropic.com>의 Co-Authored-By 줄을 넣는다.

## 8. 소비 유지와 상한

새 원장 수치는 새 원장이 직접 집계하는 범위이고, 아래 합계 제한을 별도로 함께 적용한다.
- 시간: GUARD-03 1732 s + GUARD-04 원장 최대 12668 s = 14400 s. init 전 시간은 별도 보고한다.
- FIX: 소비 0/3. 새 원장 한도 3, 별도 계약 수정 회차도 최대 3이다.
- TEST_FULL: 소비 0/2, 남은 2.
- TEST_TARGETED: GUARD-03 소비 1/2, 남은 1. CHECK_COMMAND_3 한 번뿐이다.
- CLEAN_E2E: 소비 0/1, 예약 1. Ci 뒤 실패하면 STOP.
- 실제 pytest: 소비 1/5, 남은 4(targeted 1 + full 최대 2 + E2E 1).
- CLI 검토: 소비 2/3, 남은 1. 실패한 첫 검토도 소비로 유지한다.
- 같은 실패: GUARD-03 1건을 유지한다. GUARD-04에서 같은 원인이 다시 발생하면 즉시 STOP한다.
  기존 실패 지문은 원장과 두 실패 ID·원인을 대조하며 task ID나 경로명만 바뀐 것을 새 원인으로 세지 않는다.
- 커밋: GUARD-03 C1은 보존한다. 후속 계약 C1 한 번을 추가로 수락 대상에 올리며 GUARD-04 Ci 한 번만 허용한다.
남은 targeted와 full이 각각 하나 이상일 때만 IMPLEMENT 수정을 시작한다.
따라서 targeted를 소비한 뒤에는 수정할 수 없다. 검사 실패를 무시하고 E2E 예산을 구현 시험에 전용하지 않는다.
같은 실패 집계·외부 소비량을 taskctl이 자동 이월한다고 주장하지 않는다.
모든 소비·실패 기록은 보존하며 예산 복구로 보고하지 않는다.

## 9. 감사와 바이트

네 허용 파일은 UTF-8 BOM 없이 LF로 저장한다. 원바이트 CR=0을 확인한다.
LOCAL_AUDIT에서 원바이트 SHA256 및 git hash-object --no-filters -- FILE과 필터 적용 hash-object 값을 비교한다.
stage 직전 감사 SHA256을 다시 확인한다. index는 비어 있어야 한다.
git add -- .claude/hooks/guard.py tests/test_agent_guard.py docs/agent_workflow.md tests/test_repo_hygiene.py 한 번만 쓴다.
staged 집합은 실제 변경한 허용 파일 네 개뿐이며 diff --cached --check 통과와 staged blob 동일성을 확인한다.
Ci 부모는 C1 하나, diff(C1,Ci)는 네 허용 파일의 수정뿐이어야 한다.
commit blob SHA256과 감사 원바이트 SHA256이 같고 tracked·untracked clean이어야 한다.
소스·설정·원본·출력·원장 보존 대조가 완료돼야 LOCAL_DONE으로 간다.

## 10. STOP와 최종 보고

BASE·계보·바이트·범위·보존 불일치, 실제 권한 거절·DENY·hook 오류, 시간·만료·횟수 초과,
필수 재검증 예산 부족, 판정 완화 위반, 병렬 호출, 검토 중 diff 변경, 커밋 뒤 실패는 STOP이다.
시험 실패는 step end fail로 기록하고 상태·잔여 예산·수정 가능 범위를 평가한다.
허용 범위와 재검증 예산 안에서 고칠 수 있는 실패까지 즉시 TERMINAL로 만들지 않는다.
고칠 수 없거나 명시적 종료 조건이면 phase-set TERMINAL/STOPPED로 기록하고 추가 구현을 하지 않는다.
TERMINAL 원장을 고치거나 되돌리지 않는다.
READY_TO_PUBLISH는 네 종류 검사·최종 검토·감사·Ci·E2E·보존 확인이 모두 통과해야 한다.
최종 보고에는 실제 소비 합계와 한계, taskctl publish-draft가 만든 다음 승인문을 넣고 멈춘다.
PUBLISH 권한은 별도 사용자 승인 전까지 없다.
