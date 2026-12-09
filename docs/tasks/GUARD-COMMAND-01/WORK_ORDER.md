# Work Order: GUARD-COMMAND-01 — 경로 이름을 변경 명령으로 오인하는 guard 수정

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.4
WORK_ORDER_ID: GUARD-COMMAND-01
TASK_ID: GUARD-COMMAND-01
TITLE: 경로 토큰과 셸 실행 토큰을 구분하는 guard 오탐 수정
VERSION: 1.0
STATUS: ISSUED
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
CANONICAL_BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959
BASE_EVIDENCE: 로컬 origin/main 조회값. 현재 원격 main은 미확인. DELEGATE의 fetch 1회 후 같아야 한다.
TARGET_BRANCH: codex/guard-command-01
TARGET_WORKTREE: Codex 관리 worktree 루트 아래 guard-command-01/MoneyLab. 정확한 절대 경로는 생성 전에 사용자 승인 메시지와 setup 증거에 고정한다.
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: Create a merge commit
REQUIRED_CI_CHECKS: pytest (Windows)
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE
AUTHORIZATION_MODEL: docs/tasks/README.md §15의 v1.4 DELEGATE. v1.3 BUNDLE과 혼동하지 않는다.

이 문서의 적용과 실행은 사용자의 최종 바이트 수락과 DELEGATE 원문에 따른다. 파일 생성·STATUS 표기 자체는 실행 승인이 아니다. 발행 때 STATUS 줄만 ISSUED로 바꾸고 최종 바이트를 수락한다. 원본·발행본은 덮어쓰지 않는다.

## 목적

- `DIAG-M20-DD-01`처럼 변경 명령과 같은 문자열을 포함한 경로가 단순 읽기·정책상 허용된 경로 지정 stage를 오탐시키는 문제를 고친다.
- 보호 경로의 실제 변경 명령은 계속 거부한다. 자동 승인 범위나 기존 파일 불변 정책을 넓히지 않는다.
- 기존 taskctl을 사용해 setup 이후 구현·감사·커밋·E2E·READY_TO_PUBLISH를 개별 채팅 승인 없이 진행한다. guard/settings 권한 창과 명시적 DENY는 그대로 적용한다.

## ALLOWED_FILES

ALLOWED_FILES:
- M .claude/hooks/guard.py
- M tests/test_agent_guard.py
- M docs/agent_workflow.md

## PROTECTED_FILES

- 위 허용 파일 외 모든 tracked 파일
- taskctl, automation, controlled_read, runwatch의 소스·시험
- 기존 연구·DIAG worktree, venv, 입력·산출물·원장·계약
- .claude/settings.json 및 개인 settings
- 환경변수·비밀정보·잠긴 데이터

허용한 세 파일의 좁은 수정은 이번 작업의 명시적 범위다. 다른 보호 규칙을 무효화하지 않는다.

## DESIGN_CONTRACT

D1. 문제 정의
- 현재 문자열 전체의 `MUTATE` 정규식이 보호 경로 안의 `-DD-`를 셸 프로그램 `dd`로 판정한다.
- 명령·인자 역할을 보수적으로 구분한다. 경로 문자열에 포함된 단어라는 이유만으로 실행 명령으로 판정하지 않는다.
- 파싱이 모호한 셸 구조는 기존의 보수적 거부를 유지한다. 파서 구현을 위해 새 외부 의존성을 추가하지 않는다.

D2. 보존해야 할 차단
- 실제 dd, sed·perl 등의 보호 파일 변경, redirect, 체인·파이프·서브셸을 통한 실제 변경
- 절대 경로 실행 파일, 인용·이스케이프·줄 이어짐 등 기존 보안 시험이 다루는 표기
- rm·move·copy·Python write·PowerShell 쓰기 등 기존 거부 규칙
- locked·env·거래·시계·설정·자기 보호·사전등록 규칙과 기존 ask 판정
- 단순 읽기 명령이 앞에 있다는 이유로 뒤의 쓰기까지 무조건 허용하지 않는다.

D3. 필수 회귀 사례
- 기존 차단 기록의 정확한 문자열: sha256sum, wc -c, cmp, 경로 지정 git add와 DIAG-M20-DD-01 계약 경로
- 파일명·디렉터리명의 dd, sed, rm 등 명령 단어가 데이터 인자일 때의 판정
- 동일 문자열을 실제 실행 명령으로 사용한 경우 계속 deny
- /bin/dd 등 절대 경로 실행 파일을 경로 인자로 잘못 제외하지 않음
- 실제 쓰기가 붙은 체인·redirect는 계속 deny
- 실제 명령은 실행하지 않고 문자열 판정과 임시 저장소 시험으로 검증
- 경로 이름 변경, 변수로 숨김, 인코딩, wrapper로 guard를 우회하는 해법은 금지

D4. 문서 정합성
- 정책 의도와 실제 허용·거부 조건을 docs/agent_workflow.md에 일치시킨다.
- guard 수정은 병렬 도구 호출을 자동으로 막는 기능이 아니다. 도구 호출은 끝까지 순차로 보낸다.
- 기존 controlled_read와 taskctl의 권한을 넓히거나 기존 DIAG를 새 위임으로 소급 등록하지 않는다.

## 실행과 권한

- 사용자 DELEGATE 원문이 있어야 시작한다. 이 문서 자체는 권한이 아니다.
- fresh worktree에서 main ref fetch 1회 후 BASE를 대조한다. 다르면 STOP하고 새로운 BASE로 몰래 진행하지 않는다.
- C1은 이 WO 한 파일만 추가하고 부모는 BASE다. 그 뒤 taskctl init 조건을 모두 확인한다.
- 새 venv 생성 전 taskctl bootstrap은 기존 precheck 인터프리터를 읽기 전용으로 쓰고, 해당 프로세스에만 PYTHONPATH를 새 WT/src로 지정하며 -P -B와 PYTHONDONTWRITEBYTECODE=1을 적용한다. 그 뒤 setup에서 독립 venv를 만든다. 기존 venv에 설치하지 않는다.
- 기존 다른 worktree에 setup·cache·코드·설정 쓰기를 하지 않는다.
- 새 worktree에 독립 .venv를 만든다. 기존 venv를 연결하거나 수정하지 않는다.
- setup의 pip 네트워크·설치와 .claude/hooks 수정·커밋은 예상 ASK로 명시한다. 권한 창이 거부되면 STOP한다.
- 실시간 시장·계정 API, 실제 데이터·성과·원장·세션 transcript는 열지 않는다.
- root의 기존 미커밋 변경은 건드리지 않는다.
- 한 번에 도구 호출 하나만 보내고, 결과 후 다음 호출을 결정한다.

## GATE_SEQUENCE

GATE_SEQUENCE: WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> READY_TO_PUBLISH

- 실제 실행·상태 기록은 기존 taskctl LOCAL_STEPS와 §15를 따른다. 새 원장 규격이나 실행기를 만들지 않는다.
- targeted pytest 1회, full pytest 최대 2회를 전체 pytest 3회 한도에 넣는다. E2E full 1회는 예약하며 구현 중 사용하지 않는다.
- ruff와 typecheck는 아래 명령을 사용한다. guard 전용 신규 mypy 오류 0을 사전 보장하지 않으며 결과는 기존 필수 범위 기준으로 판정한다.
- 수정 반복은 v1.4 한도 안에서 taskctl에 기록한다. 같은 실패 2회·예산 초과·권한 거부·guard deny·계약 불일치면 종료한다.
- 사용자에게 묻는 시점은 필요한 도구 권한, 규정상 STOP, READY_TO_PUBLISH다. 정상적인 다음 로컬 gate 진입마다 새 채팅 승인을 요구하지 않는다.
- 로컬 구현 커밋은 C1 다음 1개이며 amend하지 않는다. 제출 뒤 실패하면 STOP한다.
- PUBLISH·push·PR·merge와 활성 Claude hook 배포는 이번 DELEGATE에 포함되지 않는다.

## TEST_GATES

- targeted: guard·repo hygiene·skills 시험을 실제로 실행해 기존 기대값과 신규 경계 사례를 확인한다.
- full: 프로젝트 전체 오프라인 pytest, 원래 network 마커 제외 설정 유지
- skip·xfail의 기존 정책을 숨기거나 전부 실패로 재정의하지 않는다. 신규 guard 사례는 skip·xfail로 통과 처리하지 않는다.
- diff --check와 허용 파일 범위, 활성 guard·다른 worktree 불변을 확인한다.
- 별도 도구가 실행한 것처럼 보고하지 않는다. taskctl은 상태 검사·기록 도구이며 실제 실행을 대신하지 않는다.

## DELEGATION

DELEGATION_SCHEMA: moneylab.delegation/1
LEDGER_TASK_ID: GUARD-COMMAND-01
BUDGET_TIME_SECONDS: 14400
BUDGET_FIX: 3
BUDGET_PYTEST: 3
BUDGET_SAME_FAIL: 2
REQUIRED_CI: pytest
PR_TITLE: fix(guard): distinguish path words from mutation commands
SETUP_COMMAND_1: powershell.exe -NoProfile -NonInteractive -Command "& C:/MoneyLab/.venv/Scripts/python.exe -B -m venv .venv; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & ./.venv/Scripts/python.exe -B -m pip install -r requirements-dev.txt; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & ./.venv/Scripts/python.exe -B -m pip install -e . --no-deps; exit $LASTEXITCODE"
CHECK_COMMAND_1: .venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --basetemp=.venv/pytest-targeted tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py
CHECK_COMMAND_2: .venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --basetemp=.venv/pytest-full
CHECK_COMMAND_3: .venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --basetemp=.venv/pytest-e2e
CHECK_COMMAND_4: .venv/Scripts/python.exe -B -m ruff check .claude/hooks/guard.py tests/test_agent_guard.py
CHECK_COMMAND_5: .venv/Scripts/python.exe -B -m mypy --cache-dir .venv/.mypy_cache

## 실행 시 확인과 한계

- 작업 공간의 정확한 절대 경로는 DELEGATE 메시지의 부가 명세와 setup 증거에 고정한다. 해당 경로가 이미 있으면 재사용·삭제하지 않고 STOP한다.
- setup 명령은 requirements-dev.txt가 requirements.txt를 포함하는 구성을 사용한다. 실행 성공과 실제 import 경로는 setup 결과에서 확인하며 사전 성공을 주장하지 않는다.
- taskctl의 허용 파일 검사는 허용 목록 밖의 보호 변경을 거부한다. 위 세 파일의 좁은 수정은 이번 계약의 허용 목록으로 명시하며, 파일 도구의 실제 ASK·DENY는 대체하지 않는다.
- 위 setup은 새 환경·패키지 설치를 제안하므로 실행 전 사용자에게 그 범위를 명시한다. 기존 환경 재사용으로 임의 변경하지 않는다.
- 현재 원격 main은 미조회이므로 BASE가 바뀌었는지 아직 모른다. 발행 전 기준을 확정하거나 setup 중 불일치 시 STOP하는 조건을 사용자 승인문에 포함한다.
- 실행 시 확인이 실패하면 STOP한다. BASE·명령·예산·허용 범위를 사후에 고쳐 계속하지 않는다.

## 완료 보고

- taskctl 원장 상태·위임 ID·소비, C1·구현 커밋·tree·diff, 모든 실제 검사 결과와 한계를 보고한다.
- READY_TO_PUBLISH에서 taskctl publish-draft가 생성한 문장을 제공한다. 임의 PUBLISH를 구성하지 않는다.
- 위반은 지우지 않고 필요하면 CLOSED_WITH_VIOLATION으로 보고한다.
- 성공은 새 worktree의 패치·로컬 검증 완료일 뿐이다. 기존 Claude 세션이 새 guard를 사용한다고 주장하지 않는다.
