# Work Order: ECON-FWD-M20 — 시작 승인 이후 forward 관측 study 사전등록 최초 고정 (개정안 B′)

이 문서는 ECON-FWD-M20 Work Order 개정안 B′의 발행 정본이다.
- 발행은 실행 승인이 아니며, 사전등록 수락이나 동결의 승인도 아니다. 각 gate와 사전등록 수락은 GATE_TRANSITION_RULES에 따른 별도 승인이 필요하다.
- 출처는 후보 B(AUTO-19 export 002/body.txt, SHA-256 dc80779531ede98df9f23ba1867997698b3de4e52f41a91da652d62c375292cc, 19085바이트, LF 253)다. B는 과거에 승인된 정본이 아니며, B′는 B를 고쳐 쓴 새 개정안이다. 이 판은 1.1 발행본을 C1 전 CONTRACT_CHANGE로 대체하는 1.2 발행본이며, 이전 판들과의 차이는 REVISION_RECORD에 있다.
- 이 발행본의 SHA-256·바이트·LF는 문서 안에 적지 않고 발행 보고와 WORKSPACE_SETUP 승인문으로 고정한다.
- 발행본은 불변이다. 발행 후, 그리고 C1 후 수정하지 않는다. 이 계약에서 허용하는 프로젝트 저장소 커밋은 C1·C2뿐이다. ERRATA 파일과 추가 커밋은 허용 범위가 아니다. 계약 변경은 CONTRACT_CHANGE를 따른다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.3
WORK_ORDER_ID: ECON-FWD-M20
TASK_ID: ECON-FWD-M20
TITLE: ECON-FWD-M20 사전등록 최초 고정
VERSION: 1.2 (B′)
STATUS: ISSUED
REVISION_SOURCE: 후보 B(위 SHA-256). 승인된 정본이 아니다.
CANONICAL_BASE_SHA: bc1d102d0e5b5d038cbb4199603c6a1c047349e5 (branch codex/econ-screen-v06-03-run, 03 RUN C1)
CANONICAL_BASE_TREE: b73c0e6d752843eb80e7bf1fbbf074df4eb091be
ENTRY_HEAD: bc1d102d0e5b5d038cbb4199603c6a1c047349e5 (branch codex/econ-screen-v06-03-run)
ENTRY_TREE: b73c0e6d752843eb80e7bf1fbbf074df4eb091be
ENTRY_NOTE: 위 값과 아래 진입 조건은 기대값이다. 이전 확인 결과는 진입 판정에 쓰지 않으며, 현재 상태는 WORKSPACE_SETUP 진입 때 새로 실행하는 확인(V6)으로만 판정한다.
TARGET_BRANCH: codex/econ-fwd-m20
TARGET_WORKTREE: C:/MoneyLab-futval-v8-01-precheck (재사용)
WORKSPACE_METHOD_EXCEPTION: 이 task의 WORKSPACE_SETUP에 한해 TARGET_WORKTREE에서 CANONICAL_BASE_SHA를 기준으로 git switch -c codex/econ-fwd-m20을 1회 실행한다. 다른 task에 적용되지 않는다.
GIT_HOST_WORKTREE: C:/MoneyLab-gov-automation-03 (03 계열 계약과 같음)
PYTHON: C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe (재사용. 설치·갱신 없음. 이 계약에서는 실행하지 않는다)
PREREGISTRATION_PATH: docs/research_econ_fwd_m20_preregistration.md
PREREGISTRATION_SOURCE_FILE: C:/Users/USER/.codex/visualizations/2026/11/10/01a1c608-854b-77c3-9025-e5fba3a281a8/MoneyLab-approvals/ECON-FWD-M20-REVISION/PREREG.review-draft-r2.md
PREREGISTRATION_SHA256: 383fe2e46bd16bd828dc8ca851763c360cb94c5f7b907089822fc1dd198b24b1
PREREGISTRATION_BYTES: 33744
PREREGISTRATION_LF: 321
PREREGISTRATION_FORMAT: UTF-8, BOM 없음, CR 0, 끝 LF 정확히 1개
PREREGISTRATION_HISTORY(이력이다. 고정 대상이 아니며 출처로 쓰지 않는다):
- r0: SHA-256 7846b4ad9bebeb88255b5c1020133c98dbb0ffc3ffe8d6c14d5cc2e1405a1fc4, 21232바이트, LF 248 (B가 고정 대상으로 지정했던 값)
- r1: SHA-256 de3f270e76ef091d4624a29e62094084652a0c524709197f90d1bfeac8ed8f9c, 28271바이트, LF 289
- B가 기재한 수정 전 값: SHA-256 9a4f4b7dd14db6cca8c55ca99cc511deab821414f4b152adbe1862d2cd47dfbf, 21071바이트, LF 247 (이 개정에서 확인하지 않았다)
PREVIOUS_STUDIES:
- ECON-SCREEN-V06-03: 사전등록 docs/research_econ_screen_v06_03_preregistration.md(SHA-256 bf6abdcd8cf1f46f72399dd75b46927f308f79c0c09aaf0f569a0edd925fa737), IMPL C2 cf93e7431341700325cca93c06d36988326f7f72, RUN Work Order C1 bc1d102d0e5b5d038cbb4199603c6a1c047349e5, screen.json SHA-256 3277ed9c41c209edfd1bccd670ddb501c53b9e2d6724cace740570bb6b530b82
  - 이 중 IMPL C2와 screen.json SHA-256은 후보 B에 적힌 출처 주장이며, 이 개정과 발행에서 다시 검증하지 않았다. 파일 이름이나 기록만으로 실행 완료를 추정하지 않는다. 이 계약에서 다시 확인하는 값은 03 사전등록 blob의 SHA-256 하나다.
- ECON-SCREEN-V06-01·02: 각 사전등록·Work Order·중단 종결 기록(B의 기재, 다시 확인하지 않음)
- 위 study의 사전등록, Work Order, 코드, 산출물, 종결 기록은 바꾸지 않는다.

WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: NOT_APPLICABLE
REQUIRED_CI_CHECKS: NOT_APPLICABLE
BUNDLE_ELIGIBLE: NO
EVIDENCE: 문서 고정 작업이다. 데이터 열람·계산·결과가 없다.

## GATE_SEQUENCE

GATE_SEQUENCE: CONTRACT_REVIEW -> WORKSPACE_SETUP -> PREREGISTRATION_FREEZE -> CLOSEOUT_REPORT

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- gate마다 별도 승인이 필요하며 묶지 않는다. gate 보고 뒤 멈춘다.
- 승인 형식
  - C1 전 gate(CONTRACT_REVIEW, WORKSPACE_SETUP)는 C1이 아직 없으므로 외부 발행본 식별값을 쓴다. WO@<C1>은 C1 이후 gate(PREREGISTRATION_FREEZE, CLOSEOUT_REPORT)에만 쓴다.
  - CONTRACT_REVIEW: GATE_AUTHORIZATION: ECON-FWD-M20 CONTRACT_REVIEW WO_SHA256=<64 hex> WO_BYTES=<n> WO_LF=<n> WO_SOURCE=<발행본 절대 경로>
  - WORKSPACE_SETUP: GATE_AUTHORIZATION: ECON-FWD-M20 WORKSPACE_SETUP WO_SHA256=<64 hex> WO_BYTES=<n> WO_LF=<n> WO_SOURCE=<발행본 절대 경로>
  - 사전등록 수락(사전등록 14절 1단계): PREREG_ACCEPTANCE: ECON-FWD-M20 PREREG_SHA256=383fe2e46bd16bd828dc8ca851763c360cb94c5f7b907089822fc1dd198b24b1 PREREG_BYTES=33744 PREREG_LF=321
  - PREREGISTRATION_FREEZE: GATE_AUTHORIZATION: ECON-FWD-M20 PREREGISTRATION_FREEZE WO@<C1> PREREG_SHA256=383fe2e46bd16bd828dc8ca851763c360cb94c5f7b907089822fc1dd198b24b1 PREREG_BYTES=33744 PREREG_LF=321
  - CLOSEOUT_REPORT: GATE_AUTHORIZATION: ECON-FWD-M20 CLOSEOUT_REPORT WO@<C1>
- C1 전 gate의 WO_* 값은 승인 대상 발행본 파일의 V1 값과 같아야 한다. 다르면 STOP한다.
- PREREG_ACCEPTANCE는 별도 메시지로, C1 전에 받는다. 어떤 GATE_AUTHORIZATION과도 같은 메시지로 묶지 않는다. 특히 동결 승인과 묶지 않는다.
  - WORKSPACE_SETUP은 그보다 앞선 별도 메시지의 PREREG_ACCEPTANCE가 있고 그 값이 Metadata의 PREREGISTRATION_* 값과 같을 때만 C1까지 진행한다. 없거나 다르면 C1 전에 STOP한다.
  - PREREGISTRATION_FREEZE 승인의 SHA-256·바이트·LF도 PREREG_ACCEPTANCE·Metadata 값과 같아야 한다.
- 수락은 사전등록 바이트에 대한 결정이다. C2가 완료되기 전에는 동결이 아니다. 수락은 어떤 gate의 승인도 대신하지 않는다.
- 프로젝트 저장소의 커밋은 C1(WORKSPACE_SETUP)과 C2(PREREGISTRATION_FREEZE) 각 1회만 허용한다.
- 이 Work Order는 TASK_COMPLETE를 선언하지 않는다.

## STAGE_MAPPING

STAGE_MAPPING(사전등록 14절과의 대응):
- CONTRACT_REVIEW, WORKSPACE_SETUP(C1): 14절 단계가 아니다. 계약 준비다.
- 14절 1단계(사전등록 수락): C1 전에 별도 메시지로 받은 사용자의 PREREG_ACCEPTANCE. 수락은 바이트에 대한 결정이며, 바이트를 저장소에 고정하지 않는다.
- 14절 2단계(사전등록 동결): PREREGISTRATION_FREEZE gate의 C2 완료.
- 14절 3–12단계: 이 계약의 범위가 아니다(FOLLOW_UP_PLAN).

## ACCEPTANCE_AND_FREEZE

ACCEPTANCE_AND_FREEZE:
- 사전등록은 수락한 정확한 바이트(PREREGISTRATION_SHA256)가 C2로 PREREGISTRATION_PATH에 고정되는 시점에 효력이 생긴다. 수락만 있고 C2가 완료되지 않으면 동결이 아니다.
- 동결본의 식별은 C2 커밋 안 PREREGISTRATION_PATH blob 내용의 SHA-256·바이트·LF로 한다.
  - 작업 트리 파일은 Git 줄바꿈 변환 설정에 따라 checkout 때 바이트가 달라질 수 있으므로, 그 자체로는 동결본 식별에 쓰지 않는다.
  - blob 내용의 SHA-256은 VERIFICATION_COMMANDS의 V3 방법으로 확인한다. 필터 없이 계산한 작업 파일의 blob ID가 커밋 blob ID와 같으면, 두 바이트열이 같으므로 작업 파일의 SHA-256·바이트·LF가 blob 내용의 값이다.
- 사전등록 r2는 본문에 수락·동결 상태를 적지 않고 문서 밖 기록으로 판정한다(r2 상태 표기). 동결 뒤 상태 표기를 맞추려고 바이트를 바꾸지 않는다.
- 고정 완료가 승인하지 않는 것: 구현 계약, 구현·시험, 실행 코드 식별값 확정, 시작 승인(T_go), 수집, 품질 확인, 실행, 결과 열람. 각각 사전등록 14절 순서에 따른 별도 계약과 승인이 필요하다.
- C2 전에 이 study의 관측 기간은 시작되지 않는다. F는 시작 승인 뒤에만 정해진다(사전등록 3.1절).

## ABSOLUTE_RULES

ABSOLUTE_RULES:
- 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, docs/tasks/README.md)이 우선한다. 충돌하면 STOP한다.
- ECON-FWD-M20은 별도 study다. 03의 상수·정의·판정·산출물·사전등록·Work Order는 바꾸지 않으며, 이 작업은 03의 재계산·재선별을 승인하지 않는다.
- M20·M120 후보 선택이 03 결과를 본 뒤의 선택이라는 사실(사전등록 2절)을 이 Work Order는 바꾸거나 줄이지 않는다.
- 사전등록의 증거 라벨 FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY와 0절의 데이터 사용 범위를 이 Work Order는 바꾸지 않는다.
- 실거래·주문·지갑·키·자금은 범위 밖이다.
- 공개 백업은 보류 상태를 유지한다. 백업 열람·검사·push는 이 Work Order의 범위가 아니다.

## GOAL

GOAL: 사용자가 수락한 ECON-FWD-M20 사전등록 바이트(PREREGISTRATION_SHA256)를 PREREGISTRATION_PATH에 최초 1회 고정한다. 기존 코드, 연구 문서, ref, 다른 worktree, 데이터는 보존한다.

## SOURCE_FILES

SOURCE_FILES(승인 바이트의 출처):
- 세션 기록은 열지 않는다. 세션 항목 ID로 본문을 재현하지 않는다.
- Work Order 출처: WORKSPACE_SETUP 승인의 WO_SOURCE 경로에 있는 외부 발행 파일 1개.
- 사전등록 출처: PREREGISTRATION_SOURCE_FILE 1개.
- 출처 검증: 쓰기 전에 출처 파일의 SHA-256·바이트·LF·CR 0·끝 LF 1개를 승인값과 대조한다. 하나라도 다르거나 파일이 없으면 STOP한다.
- 바이트 보존: 출처 바이트를 바꾸지 않는다. 줄바꿈 변환, 앞뒤 공백·빈 줄 정리, 끝 LF 조정, 재조립을 하지 않는다.
- 작성 방법: 저장소 안 보호 문서 두 개(CONTRACT_FILE_EXCEPTION)의 최초 작성은 Write 도구 1회로만 한다(VERIFICATION_COMMANDS V5).
  - 작성 전: 출처 파일의 SHA-256·바이트·LF·CR 0·끝 LF 1개를 V1로 승인값과 대조하고, 출처 내용을 끝까지 읽는다.
  - 전달: 읽은 출처 내용을 변환, 공백·빈 줄 정리, 재구성 없이 그대로 Write의 내용으로 전달한다. 읽기 도구가 붙이는 줄 번호 같은 표시는 내용이 아니다.
  - 작성 직후: V1·V3으로 출처 파일과 작업 파일의 바이트 동일성을 확인한다.
  - 불일치하면 재작성·편집·삭제하지 않고 STOP한다.
  - Write가 거절, DENY, hook 오류로 막히면 cp, 다른 셸 명령, 다른 도구로 바꾸지 않고 STOP한다.
  - 이 작성 방법은 guard 해제나 우회 승인이 아니다. 실제 도구 승인과 guard 판정을 따른다.
- 외부 출처 파일은 수정·삭제·이동하지 않는다.

## VERIFICATION_COMMANDS

VERIFICATION_COMMANDS:
- 공통 규칙
  - 각 명령은 독립 호출이다. 셸 체인(&&, ;, ||), 파이프, 리디렉션, 명령 치환, 임시 스크립트, Python·프로젝트 프로그램 실행을 쓰지 않는다. 여기 적힌 git과 기본 셸 명령만 쓴다.
  - 출력이나 종료 코드가 기대와 다르거나 판정할 수 없으면 STOP한다.
  - 표기: WT = C:/MoneyLab-futval-v8-01-precheck, HOST = C:/MoneyLab-gov-automation-03, F = 검사할 파일의 절대 경로, P = 저장소 안 상대 경로, C = 커밋 ID, N = wc -c로 얻은 바이트 수
- V1 파일 바이트
  - sha256sum -- F
  - wc -c -- F
  - wc -l -- F (LF 수)
  - grep -c $'\r' -- F (기대 출력 0. 일치가 없을 때의 exit code 1은 정상이다)
  - od -An -tx1 -j <N−2> -N 2 -- F (기대: 둘째 바이트 0a, 첫째 바이트 0a 아님. 끝 LF가 정확히 1개)
- V2 staged·커밋 구조
  - git -C WT diff --cached --name-status (기대: A P 한 줄)
  - git -C WT diff --cached --check (기대: 출력 없음, exit 0)
  - git -C WT ls-files -s -- P (기대: mode 100644, blob ID = V3의 기대 blob ID)
  - git -C WT log -1 --format=%H%n%P%n%T C (커밋, parent 하나, tree)
  - git -C WT diff-tree --no-commit-id -r --name-status C (기대: A P 한 줄)
  - git -C WT diff --name-status bc1d102d0e5b5d038cbb4199603c6a1c047349e5 C (C2에서의 기대: CONTRACT_FILE_EXCEPTION의 두 경로가 A로만 나옴)
  - git -C WT status --porcelain=v1 --untracked-files=all (clean: 출력 없음)
- V3 blob 내용 동일성
  - git -C WT hash-object --no-filters -- <출처 파일> (기대 blob ID. -w를 쓰지 않으므로 저장소에 쓰지 않는다)
  - git -C WT rev-parse C:P (커밋 blob ID)
  - git -C WT cat-file -s C:P (blob 바이트 수)
  - git -C WT hash-object --no-filters -- WT/P (작업 파일의 blob ID)
  - 판정: 출처·staged·커밋·작업 파일의 blob ID가 모두 같고, 출처 파일과 작업 파일의 V1 값이 승인값과 같으면, blob 내용의 SHA-256·바이트·LF가 승인값이다. blob ID가 하나라도 다르면 STOP한다.
  - blob ID는 Git 객체 ID다. blob 내용의 SHA-256을 직접 계산하려면 파이프나 파일 출력이 필요하므로 이 계약에서는 그렇게 계산하지 않는다.
  - 03 사전등록(진입 확인): git -C WT rev-parse HEAD:docs/research_econ_screen_v06_03_preregistration.md와 git -C WT hash-object --no-filters -- WT/docs/research_econ_screen_v06_03_preregistration.md가 같을 때 sha256sum -- 그 파일의 값을 blob SHA-256으로 본다. 두 blob ID가 다르면(작업 트리 줄바꿈 변환 등) 판정 불가로 STOP한다.
- V4 폴더 최초 생성
  - ls -ld -- WT/docs/tasks (기대: 디렉터리)
  - ls -ld -- WT/docs/tasks/ECON-FWD-M20 (기대: exit 2, No such file or directory)
  - mkdir -- WT/docs/tasks/ECON-FWD-M20 (1회. -p를 쓰지 않는다)
  - ls -la -- WT/docs/tasks/ECON-FWD-M20 (기대: .과 ..만)
- V5 Write 작성
  - 작성 전: 출처 파일에 V1, 출처 내용을 끝까지 읽기
  - Write 도구로 WT/P 작성 (1회. 내용 = 출처 내용 그대로)
  - 직후: 작업 파일에 V1, V3(작업 파일 blob ID = 출처 파일 blob ID)
  - 불일치 → 재작성·편집·삭제 없이 STOP. 거절·DENY·hook 오류 → cp·다른 셸·다른 도구로 바꾸지 않고 STOP
- V6 진입·보존
  - git -C WT rev-parse HEAD HEAD^{tree}
  - git -C WT branch --show-current
  - git -C WT rev-parse --verify --quiet refs/heads/codex/econ-fwd-m20 (기대: 출력 없음, exit 1)
  - git -C WT rev-parse --verify --quiet refs/remotes/origin/codex/econ-fwd-m20 (기대: 출력 없음, exit 1)
  - ls -ld -- WT/docs/tasks/ECON-FWD-M20 (진입 때 기대: exit 2)
  - ls -ld -- WT/docs/research_econ_fwd_m20_preregistration.md (기대: exit 2)
  - find WT/data -type f -printf "%s %p\n" (이름·크기 목록)
  - find WT/data -type f -exec sha256sum -- {} + (SHA-256 목록. 내용을 표시하지 않는다)
  - ls -ld -- WT/data/processed/econ_screen_v06_03/run-lock (기대: 디렉터리)
  - ls -A -- WT/data/processed/econ_screen_v06_03/run-lock (기대: 출력 없음)
- V7 add·commit
  - git -C WT add -- P (1회)
  - git -C WT commit -m "<COMMIT_PLAN의 메시지>" (1회. 본문·trailer 없음. --no-verify·--amend를 쓰지 않는다)
  - 줄바꿈 안내 경고(예: "LF will be replaced by CRLF")는 보고 항목이며 그 자체로 STOP이 아니다. 실제 바이트·blob ID·diff 불일치는 STOP이다.
- F0와 보존 비교 명령은 PRESERVATION_CHECK에 있다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- 모든 확인 명령은 VERIFICATION_COMMANDS의 독립 호출로 실행한다.
- WORKSPACE_SETUP
  - F0 확인 묶음(PRESERVATION_CHECK). 상태를 바꾸는 어떤 동작보다 먼저 끝낸다.
  - 진입 확인
    - C1 전에 별도 메시지로 받은 PREREG_ACCEPTANCE가 있고 Metadata 값과 같음
    - HEAD·tree·branch = ENTRY, clean
    - 다음이 모두 없음: TARGET_BRANCH의 로컬 branch(refs/heads/codex/econ-fwd-m20), 로컬 원격추적 ref(refs/remotes/origin/codex/econ-fwd-m20), docs/tasks/ECON-FWD-M20, PREREGISTRATION_PATH
    - 원격 서버는 조회하지 않는다. 원격 서버에 TARGET_BRANCH가 없음을 확인했다고 보고하지 않는다.
    - 03 사전등록 blob 내용의 SHA-256 = bf6abdcd8cf1f46f72399dd75b46927f308f79c0c09aaf0f569a0edd925fa737
    - data/ 파일의 이름·크기·SHA-256 목록(내용은 열지 않음)
    - data/processed/econ_screen_v06_03/run-lock의 경로·존재·디렉터리 여부·비어 있음(항목 0개), 읽기 전용
  - Work Order 출처 검증(SOURCE_FILES)
  - git -C C:/MoneyLab-futval-v8-01-precheck switch -c codex/econ-fwd-m20 bc1d102d0e5b5d038cbb4199603c6a1c047349e5 1회
  - 폴더 최초 생성(V4): 부모 docs/tasks가 디렉터리로 있고 docs/tasks/ECON-FWD-M20이 없음을 확인한 뒤, 그 폴더 하나만 mkdir(-p 없음) 1회로 만든다. 부모가 없거나 대상이 이미 있으면 다른 경로를 만들지 않고 STOP한다.
  - Work Order 출처 내용을 끝까지 읽고 docs/tasks/ECON-FWD-M20/WORK_ORDER.md에 Write 1회(V5). 작성 파일의 SHA-256·바이트·LF·CR 0·끝 LF 대조(V1)와 blob ID 대조(V3)
  - git -C C:/MoneyLab-futval-v8-01-precheck add -- docs/tasks/ECON-FWD-M20/WORK_ORDER.md 1회
  - 커밋 전 확인(V2, V3): staged 경로 = Work Order 하나, staged blob ID = 출처 파일의 blob ID, git diff --cached --check exit 0
  - C1 커밋 1회
  - C1 확인(V2, V3): parent = CANONICAL_BASE_SHA 하나, 변경 = A docs/tasks/ECON-FWD-M20/WORK_ORDER.md 하나, C1 blob 내용의 SHA-256·바이트·LF = 승인값, clean
  - 종료 시 PRESERVATION_CHECK
- PREREGISTRATION_FREEZE(진입: HEAD = C1, clean, PREREGISTRATION_PATH 부재, C1 전에 받은 PREREG_ACCEPTANCE와 이 gate 승인의 값이 일치)
  - 사전등록 출처 검증(SOURCE_FILES, V1)
  - 사전등록 출처 내용을 끝까지 읽고 docs/research_econ_fwd_m20_preregistration.md에 Write 1회(V5). 작성 파일의 SHA-256·바이트·LF·CR 0·끝 LF 대조(V1)와 blob ID 대조(V3)
  - git -C C:/MoneyLab-futval-v8-01-precheck add -- docs/research_econ_fwd_m20_preregistration.md 1회
  - 커밋 전 확인(V2, V3): staged 경로 = 사전등록 하나, staged blob ID = 출처 파일의 blob ID, git diff --cached --check exit 0
  - C2 커밋 1회
  - C2 확인(V2, V3): parent = C1 하나, 변경 = A docs/research_econ_fwd_m20_preregistration.md 하나, C2 blob 내용의 SHA-256·바이트·LF = 승인값, clean
  - CANONICAL_BASE_SHA와 C2 사이의 변경이 두 계약 파일의 추가뿐임(V2). 따라서 01·02·03 사전등록, docs/tasks/ECON-SCREEN-V06-0*/**, src/**, tests/**는 CANONICAL_BASE_SHA와 같다
  - 종료 시 PRESERVATION_CHECK
- CLOSEOUT_REPORT: 읽기 전용 보존 확인과 보고

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 범위 밖 작업: 코드·시험·설정 변경, 구현, 시험·측정 실행, candles-pull(dry-run 포함), candles-verify, 수집, prepare·run, 경제성·전략·매수보유 계산, 시작 승인 처리, T_go·F·L 산정, 실제 수수료 확인, 공개 백업 열람·검사
- 데이터: data/** 내용 열람·수정·삭제·이름 변경(진입·보존 확인의 이름·크기·SHA-256 목록과 run-lock 디렉터리 확인만 허용)
- 계약: 01·02·03 사전등록과 Work Order, 이 Work Order의 수정, ERRATA 파일 작성, 수락 문안의 재작성·치환, 승인값과 다른 사전등록 판의 고정
- 출처: 외부 출처 파일의 수정·삭제·이동, 출처 바이트의 변환·재조립
- 네트워크: 전부. fetch, push, PR, merge 포함
- Git: git add의 전체 지정, amend, no-verify, reset, restore, stash, rebase, cherry-pick, 지정 외 checkout·switch·커밋, 다른 branch·worktree 정리
- 셸: 출력 폐기·리디렉션·파이프·분기, 명령 체인, 실패를 숨기는 연결, 임시 스크립트 파일, Python·프로젝트 프로그램 실행, guard·hook·settings·권한 규칙·메모리 변경과 우회
- 파일 시스템: V4 밖의 폴더 생성, mkdir -p, Write 도구 1회(V5) 밖의 방법(cp, 셸 쓰기, 편집 도구 포함)으로 계약 파일 작성, 작성된 계약 파일의 재작성·편집·삭제
- 환경: venv·패키지 설치·갱신, 환경 변수·설정 변경
- 세션 기록: 탐색·열람·수정·복사 전부

## ALLOWED_FILES

ALLOWED_FILES: NONE(아래 예외의 최초 생성만)

## CONTRACT_FILE_EXCEPTION

CONTRACT_FILE_EXCEPTION:
- A docs/tasks/ECON-FWD-M20/WORK_ORDER.md(WORKSPACE_SETUP, 승인 바이트로 최초 1회)
- A docs/research_econ_fwd_m20_preregistration.md(PREREGISTRATION_FREEZE, 승인 바이트로 최초 1회)

## PROTECTED_FILES

PROTECTED_FILES: 저장소의 tracked 파일 전부(위 예외의 최초 생성 제외), data/** 전부

## CONTRACT_CHANGE

CONTRACT_CHANGE:
- 이 계약 안에서 허용하는 변경은 CONTRACT_FILE_EXCEPTION의 두 최초 생성뿐이다. 그 밖의 변경이 필요하면 STOP하고 PROPOSED_ERRATA로 채팅에 보고한다. 파일을 고치지 않는다.
- C1 전: 계약 문제는 새 B′ 판(새 파일, 새 해시)의 발행과 새 WORKSPACE_SETUP 승인으로만 고친다.
- C1 뒤: 커밋된 Work Order는 고치지 않는다. 계약 변경이 필요하면 STOP하며, 이 TASK_ID 안에서는 계속하지 않는다. 다음 조치는 별도 결정이다.
- 사전등록 변경: C2 전이면 새 사전등록 판(새 파일, 새 해시)과 그 값을 담은 새 Work Order가 필요하다. 이 계약의 PREREGISTRATION_* 값은 바꿀 수 없다. C2 뒤의 변경은 새 study다.
- 그러므로 사전등록 판과 이 Work Order의 정합 검토는 Work Order 발행(C1 전)보다 먼저 끝낸다.

## COMMIT_PLAN

COMMIT_PLAN:
- C1(WORKSPACE_SETUP): parent = CANONICAL_BASE_SHA, A docs/tasks/ECON-FWD-M20/WORK_ORDER.md, 메시지 docs(task): add ECON-FWD-M20 work order
- C2(PREREGISTRATION_FREEZE): parent = C1, A docs/research_econ_fwd_m20_preregistration.md, 메시지 docs(research): add ECON-FWD-M20 preregistration
- 본문·trailer 없음. 이것은 사용자 계약에 따른 명시적 결정이며, 도구나 하네스가 안내하는 attribution trailer보다 우선한다. CANONICAL_BASE_SHA..C2의 변경 경로는 위 두 파일뿐이다.
- 커밋 이후 수정·실패는 STOP이며 후퇴하지 않는다.

## UNTRACKED_AND_IGNORED

UNTRACKED_AND_IGNORED:
- 예상 untracked: 각 gate에서 Write 작성 뒤 add 전까지의 해당 파일 1개. 그 밖은 STOP이다.
- 저장소 안 새 ignored 항목은 금지한다. venv와 환경의 변경도 허용하지 않는다.
- V4로 만든 빈 폴더는 Git이 추적하지 않으므로 untracked로 나타나지 않는다. Write 작성 전 그 폴더에 다른 항목이 있으면 STOP이다.

## PRESERVATION_CHECK

PRESERVATION_CHECK:
- **F0**: WORKSPACE_SETUP에서 상태를 바꾸는 어떤 동작보다 먼저 끝내는 읽기 전용 확인 묶음이다. 다음 명령을 각각 독립 호출로 실행하고 원문 전체를 기록한다. 보고에서는 이 묶음을 F0FWDM20이라고 부른다. 표지를 붙이려고 셸 체인·리디렉션·echo를 추가하지 않는다.
  - git -C C:/MoneyLab-gov-automation-03 for-each-ref --sort=refname --format="%(refname) %(objectname)"
  - git -C C:/MoneyLab-gov-automation-03 worktree list --porcelain
  - git -C C:/MoneyLab-gov-automation-03 rev-parse HEAD HEAD^{tree}
  - git -C C:/MoneyLab-gov-automation-03 status --porcelain=v1 --untracked-files=all --ignored=matching
  - 같은 명령을 비교 시점마다 다시 실행해 F0와 대조한다.
- **ref 분류**
  - TASK: refs/heads/codex/econ-fwd-m20(생성 -> C1 -> C2)
  - OBSERVED: refs/codex/turn-diffs/checkpoints/**(기록만)
  - PRESERVE: 그 밖 전부이며, F0 값과 같아야 한다. 하나라도 변하면 STOP한다. 다음을 포함한다.
    - refs/heads/codex/econ-screen-v06-03-run = bc1d102d0e5b5d038cbb4199603c6a1c047349e5
    - refs/heads/codex/econ-screen-v06-03-impl, refs/heads/codex/econ-screen-v06-03, 01·02 계열 branch와 그 원격추적 ref(F0 기록값)
- **worktree:** TARGET_WORKTREE를 제외하고 항목 단위로 비교한다. TARGET_WORKTREE의 기대 변화는 branch가 codex/econ-screen-v06-03-run에서 codex/econ-fwd-m20으로 바뀌고 HEAD가 C1, C2로 가는 것뿐이다. codex/econ-screen-v06-03-run branch 자체는 PRESERVE다.
- **host:** HEAD·tree·status = F0
- **data 파일:** WORKSPACE_SETUP 진입 목록(V6)의 파일 이름·크기·SHA-256이 항목마다 같고 새 파일이 없다. 03 원본 pull, 03 prepare·run 산출물, 감시 기록을 포함한다.
  - 해시 목록 다이제스트는 독립 명령만으로 계산할 수 없으므로 쓰지 않는다. 판정은 파일명·크기·SHA-256 목록 전체의 항목별 대조로 한다. 데이터 본문은 출력하지 않는다.
  - 목록 누락, 출력 잘림, 대조 불가는 PASS가 아니다.
- **빈 디렉터리:** data/processed/econ_screen_v06_03/run-lock이 그 경로에 존재하고, 디렉터리이며, 비어 있음(항목 0개)을 읽기 전용으로 확인한다. 파일 목록만으로 빈 디렉터리 보존을 확인했다고 보고하지 않는다.
- **외부 출처 파일:** 각 gate 종료 때 사용한 출처 파일의 SHA-256이 승인값과 같다.
- **비교 시점:** WORKSPACE_SETUP 종료, PREREGISTRATION_FREEZE 종료, CLOSEOUT_REPORT

## EXPECTED_ASK

EXPECTED_ASK(실제로 발생한다는 보장은 없음. 이 발행본 작성 때 guard 규칙과 settings를 다시 읽지 않았다):
- 승인 창이 뜰 수 있는 동작은 아래와 같고, 동작마다 최대 1회다. 승인 창이 실제로 떴는지는 관측하지 못할 수 있다.
  - WORKSPACE_SETUP
    - 외부 출처 파일의 해시 확인(V1)과 내용 읽기
    - 폴더 최초 생성(V4 mkdir)
    - Work Order 작성(V5 Write)
    - 작성 파일 확인(V1·V3)
    - git add
    - git commit(C1)
  - PREREGISTRATION_FREEZE
    - 외부 출처 파일의 해시 확인(V1)과 내용 읽기
    - 사전등록 작성(V5 Write)
    - 작성 파일 확인(V1·V3)
    - git add
    - git commit(C2)
  - CLOSEOUT_REPORT: 없음
- 승인 창을 관측할 수 없으면 "ASK 관측 불가"로 보고한다. 이것은 거절이 아니다. 거절은 도구 결과에 나타난 명시적 거절, DENY, hook 오류로만 판정한다.
- 거절, DENY, hook 오류, 무응답, 목록 밖 동작의 승인 요구는 STOP이다. 다른 작성 방식, 다른 명령, 다른 도구로 바꾸지 않는다.
- guard 설정, settings, 권한 규칙은 바꾸지 않는다.

## REQUIRED_REPORT

REQUIRED_REPORT:
- gate별 HEAD·parent·tree·branch, 변경 경로, staged·commit blob 대조, status(ignored 포함)
- Work Order와 사전등록 각각의 출처 파일 경로, 출처와 작성 파일의 SHA-256·바이트·LF·CR 수·끝 LF, 승인값 일치 여부
- PREREG_ACCEPTANCE 메시지(C1 전, 별도 메시지)와 PREREGISTRATION_FREEZE 승인의 값 대조
- 실행한 명령별 출력과 종료 코드(표시되지 않았으면 "미표시"), 승인 창 동작별 관측 결과(관측 불가와 거절을 구분)
- 줄바꿈 안내 경고가 나왔으면 그 원문(보고 항목, STOP 아님)
- PRESERVATION_CHECK 분류별 결과. run-lock 디렉터리 확인은 파일 목록 대조와 따로 보고한다.
- ACCEPTANCE_AND_FREEZE 확인: C2 완료 시각, C2 blob 식별값, 고정이 구현·수집·시작을 승인하지 않는다는 기재
- 증거 등급(GIT_VERIFIABLE, CLAUDE_REPORTED, INDEPENDENT), GUARD_EVENTS, DEVIATIONS, PROPOSED_ERRATA(채팅 보고), <GATE>_PASS = YES / NO, READY_FOR_<NEXT_GATE> = YES / NO

## STOP_CONDITIONS

STOP_CONDITIONS:
- 진입 상태: ENTRY·base·tree·branch 불일치, clean 아님, 대상이 미리 있음, 03 사전등록 해시 불일치
- 승인: C1 전에 별도 메시지로 받은 PREREG_ACCEPTANCE 없음, PREREG_ACCEPTANCE가 gate 승인과 같은 메시지에 있음, PREREG_ACCEPTANCE·PREREGISTRATION_FREEZE·Metadata 값 불일치, WO_SOURCE 누락, C1 전 gate의 WO_* 값과 발행본 V1 값 불일치
- 바이트: 출처·작성·staged·commit 중 하나라도 승인값이나 blob ID와 불일치, 출처 파일 없음, 출처 내용을 끝까지 읽지 못함, CR 있음, 끝 LF가 정확히 1개가 아님, 03 사전등록 blob 판정 불가(V3). 줄바꿈 안내 경고만 있고 바이트·blob이 일치하면 STOP이 아니다
- 작성: Write 거절·DENY·hook 오류, 작성 뒤 불일치(재작성·편집·삭제하지 않음)
- 폴더: docs/tasks 부재, docs/tasks/ECON-FWD-M20이 이미 있음, 생성 뒤 그 폴더에 다른 항목이 있음
- 범위: 예외 밖 변경, 보호 경로 변경, 예상 밖 untracked, 저장소 안 새 ignored 항목, 계약 변경 필요
- 보존: PRESERVE ref·worktree·host·data 파일 변화, run-lock 부재·디렉터리 아님·비어 있지 않음, 외부 출처 파일 변화
- 도구: guard deny, hook 오류, 예상 밖 ASK, 권한 거절·무응답, 셸·도구 오류, 결과 불명. ASK 관측 불가는 그 자체로 STOP 사유가 아니다
- 기타: 상위 규칙과 충돌
- STOP 뒤 변형 재시도는 하지 않는다.

## FOLLOW_UP_PLAN

FOLLOW_UP_PLAN(이 Work Order의 승인 범위가 아니다. 각각 별도 계약·승인):
- **구현 계약** (사전등록 14절 3·4단계)
  - 03을 바꾸지 않는 별도 study 식별값·spec·real permit
  - F·L 입력, 요청 종료 L+3, 3.2절의 G 표기(G_start는 기록용)
  - R(F) 평가 가격 사전 검사, 필수 신호 계산 가능성 판정
  - 품질 범위 분리, B1 없는 조합 기술, 매수보유 비교, 라벨(COLLECTION_STOP 포함)
  - 10절 수집 규칙(기한, interval별 호출 시도 3회, 실패 분류, pull 고정, 고정 pull 무결성 재확인)의 상태 기록 방식
  - 사전등록 12절 시험(T-COL 포함), 15절 R1–R7 검증, 03 GOLDEN 불변
- **실행 코드 식별값 확정과 시작 승인:** 사전등록 14절 5·6단계
- **종료 후 운영:** 수집, 품질, 실행, 무결성, 결과 열람, 종료 보고(사전등록 14절 7–12단계)
- **별도 결정:** 실제 수수료 확인(별도 후속 사항), 공개 백업 여부

## REVISION_RECORD

REVISION_RECORD:
- 출처 후보 B: SHA-256 dc80779531ede98df9f23ba1867997698b3de4e52f41a91da652d62c375292cc, 19085바이트, LF 253. 승인된 정본이 아니다.
- 기준 검토본: WORK_ORDER.review-draft.md, SHA-256 b965d532c370853c86f30d162f200a32f8d9f88e2fd51f8deaa70abc49524818, 20240바이트, LF 254
- 1.1 발행본에서 기준 검토본과 달라진 것(이력)
  - 발행 표기: STATUS: ISSUED. VERSION은 1.1 (B′) 유지. 머리말을 발행 정본으로 바꾸고, 발행이 실행·사전등록 수락·동결 승인이 아님을 명시
  - 작성 방식: cp -n 독립 호출. 거절·DENY·hook 오류는 다른 방법으로 바꾸지 않고 STOP. docs/tasks/ECON-FWD-M20 폴더 하나의 최초 생성(V4)을 WORKSPACE_SETUP 허용 범위에 추가
  - venv: UNTRACKED_AND_IGNORED의 .venv 예외 삭제. venv·환경 변경 금지
  - 수락 순서: PREREG_ACCEPTANCE는 C1 전 별도 메시지. 동결 승인과 묶는 문구 삭제. 수락은 바이트에 대한 결정이며 C2 전에는 동결이 아님
  - F0와 명령: F0를 독립 호출 묶음으로 정리. VERIFICATION_COMMANDS(V1–V7) 추가. 해시 목록 다이제스트 대조 삭제(항목별 대조)
  - 승인 창: 동작별 구분. 관측 불가와 거절을 구분
  - 이전 연구 값: IMPL C2·screen.json 해시는 재검증하지 않은 출처 주장으로 표시
- ENTRY, base, 사전등록 식별값, 보존 대상, 커밋 수(C1·C2), 공개 백업 보류는 기준 검토본과 같다.
- 1.2 개정(C1 전 CONTRACT_CHANGE)
  - 이전 발행본: WORK_ORDER.review.md, VERSION 1.1 (B′), SHA-256 51c868643852760abe1b099e0453ab21a99ad6b32fd1a38987a15d40c6018b33, 29715바이트, LF 352. 보존하며 이 판으로 대체한다.
  - 사유: 1.1의 CONTRACT_REVIEW에서 저장소 보호 경로에 대한 cp가 guard에 막힐 가능성이 높다고 판단했다(cp는 실행하지 않았으므로 가설). 1.1의 CONTRACT_REVIEW_PASS는 NO였다.
  - 작성 방법: cp -n을 Write 도구 1회로 바꿈. 작성 전 V1과 내용 전체 읽기, 변환 없는 전달, 직후 V1·V3, 불일치·거절 시 STOP(재작성·편집·삭제와 다른 방법 전환 금지). SOURCE_FILES, V5, ALLOWED_ACTIONS, FORBIDDEN_ACTIONS, UNTRACKED_AND_IGNORED, EXPECTED_ASK, STOP_CONDITIONS를 맞춤
  - 승인 형식: CONTRACT_REVIEW의 C1 전 형식(WO_SHA256·WO_BYTES·WO_LF·WO_SOURCE) 추가. WO@<C1>은 C1 이후 gate에만
  - 문구: VERSION 1.2, ENTRY_NOTE 정리, 줄바꿈 안내 경고는 보고 항목이고 실제 불일치는 STOP, data 보존은 항목 전체 대조이며 누락·잘림·대조 불가는 PASS 아님, commit trailer 없음은 사용자 계약의 명시적 결정
  - r2 경로·SHA-256·바이트·LF, ENTRY, base, 허용 커밋 수, 보존, 네트워크 금지는 1.1과 같다.
