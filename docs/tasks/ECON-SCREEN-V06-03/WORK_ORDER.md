# Work Order: ECON-SCREEN-V06-03 — 02 품질 STOP 후 사후 설계 study 사전등록 최초 고정

이 파일은 불변이다. 발행(C1) 후 수정하지 않는다. 계약 변경은 docs/tasks/ECON-SCREEN-V06-03/ERRATA-<NNN>.md(ACCEPTED)로만 한다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.3
WORK_ORDER_ID: ECON-SCREEN-V06-03
TASK_ID: ECON-SCREEN-V06-03
TITLE: ECON-SCREEN-V06-03 사전등록 최초 고정
VERSION: 1.0
STATUS: ISSUED
CANONICAL_BASE_SHA: 6959070ee66e48cc9052bcc3edcec4d4439b38f5 (branch codex/econ-screen-v06-02-run, 02 RUN C1. 02 RUN은 PREPARE 품질 STOP(Q7 INVALID)으로 중단 종결)
CANONICAL_BASE_TREE: 6da3b4e6a54f0b207ea4a4802e774079219dda49
ENTRY_HEAD: 6959070ee66e48cc9052bcc3edcec4d4439b38f5 (branch codex/econ-screen-v06-02-run)
ENTRY_TREE: 6da3b4e6a54f0b207ea4a4802e774079219dda49
TARGET_BRANCH: codex/econ-screen-v06-03
TARGET_WORKTREE: C:/MoneyLab-futval-v8-01-precheck (재사용)
WORKSPACE_METHOD_EXCEPTION: 이 task의 WORKSPACE_SETUP에 한해 TARGET_WORKTREE에서 CANONICAL_BASE_SHA를 기준으로 git switch -c codex/econ-screen-v06-03을 1회 실행한다. 다른 task에 적용되지 않는다.
GIT_HOST_WORKTREE: C:/MoneyLab-gov-automation-03
PYTHON: C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe (재사용. 설치·갱신 없음)
PREREGISTRATION_PATH: docs/research_econ_screen_v06_03_preregistration.md
PREREGISTRATION_SHA256: bf6abdcd8cf1f46f72399dd75b46927f308f79c0c09aaf0f569a0edd925fa737
PREREGISTRATION_BYTES: 25886
PREREGISTRATION_LF: 262
PREVIOUS_STUDIES:
- ECON-SCREEN-V06-01: 사전등록 SHA-256 2ff766fa8e60adbc107b1ffe9ae4df30c455b616cd5345154704ff928b74705d, RUN Work Order C1 bee1d2e3b3f0863c3a82a6bc2221914cf8a066ab, 수집 단계 중단 종결
- ECON-SCREEN-V06-02: 사전등록 SHA-256 c6bd5e7eb0bcd8d44e668a9289ea67dafc97462063003cc1f9d183c18f092f81(C2 01262a7570379c9845358ea0e0c1be6723dd33a1), IMPL C2 417227fa6d609ad9c546e053cd5ea3c309b440b3, RUN Work Order C1 6959070ee66e48cc9052bcc3edcec4d4439b38f5, PREPARE 품질 STOP(Q7 INVALID) 중단 종결
- 두 study의 사전등록, Work Order, STOP과 중단 종결 기록은 바꾸지 않는다.

WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: NOT_APPLICABLE
REQUIRED_CI_CHECKS: NOT_APPLICABLE
BUNDLE_ELIGIBLE: NO
EVIDENCE: 문서 고정 작업이다. 데이터·계산·결과가 없다.

## GATE_SEQUENCE

GATE_SEQUENCE: CONTRACT_REVIEW -> WORKSPACE_SETUP -> PREREGISTRATION_FREEZE -> CLOSEOUT_REPORT

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- gate마다 별도 승인이 필요하며 묶지 않는다. gate 보고 뒤 멈춘다.
- 승인 형식
  - WORKSPACE_SETUP: GATE_AUTHORIZATION: ECON-SCREEN-V06-03 WORKSPACE_SETUP WO_SHA256=<64 hex> WO_BYTES=<n> WO_LF=<n>
  - PREREGISTRATION_FREEZE: GATE_AUTHORIZATION: ECON-SCREEN-V06-03 PREREGISTRATION_FREEZE WO@<C1> PREREG_SHA256=bf6abdcd8cf1f46f72399dd75b46927f308f79c0c09aaf0f569a0edd925fa737 PREREG_BYTES=25886 PREREG_LF=262
  - 그 밖: GATE_AUTHORIZATION: ECON-SCREEN-V06-03 <GATE> WO@<C1>
- 프로젝트 저장소의 커밋은 C1(WORKSPACE_SETUP)과 C2(PREREGISTRATION_FREEZE) 각 1회만 허용한다.
- 사전등록의 효력은 C2가 완료되는 시점에 생긴다. 이 Work Order는 구현, 데이터 재사용 검증, prepare, 계산의 권한을 만들지 않는다.
- 이 Work Order는 TASK_COMPLETE를 선언하지 않는다.

## ABSOLUTE_RULES

ABSOLUTE_RULES:
- 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, docs/tasks/README.md)이 우선한다. 충돌하면 STOP한다.
- 01·02 사전등록은 각 study의 수행·중단·기록에 적용하며, 이 작업에서 변경하지 않는다.
- 03은 별도 study다. C2 고정 이후에는 수락한 03 사전등록이 03에 적용된다.
- 이 문서 고정 작업은 01·02의 재시도, 재개, 02 Q7 판정의 변경을 승인하지 않는다. 02의 Q7 INVALID는 02에서 그대로 유효하다. 01·02 사전등록의 재시도·기준 변경 금지 조항은 03 문서 고정 자체를 막는 근거로 적용하지 않는다.
- 03은 품질 결과를 안 뒤의 사후 설계다(03 사전등록 0.2절). 이 Work Order는 그 지위를 바꾸거나 줄이지 않는다.
- 실거래·주문·지갑·키·자금은 범위 밖이다.

## GOAL

GOAL: 사용자가 수락한 ECON-SCREEN-V06-03 사전등록 바이트(PREREGISTRATION_SHA256)를 PREREGISTRATION_PATH에 최초 1회 고정한다. 01·02의 중단 기록과 원본 pull, 02 prepare 산출물, 감시 기록은 보존한다.

## PREREGISTRATION_SOURCE

PREREGISTRATION_SOURCE(승인 바이트 재현 규칙):
- 출처: 이 세션 기록의 도구 결과(tool_result) 중 내용에 "AFTER_SHA256 bf6abdcd8cf1f46f72399dd75b46927f308f79c0c09aaf0f569a0edd925fa737"과 정확히 같은 줄이 있는 결과 1개. 이것은 사용자가 승인한 두 정정을 적용한 최종 계산 출력이다. 그런 도구 결과가 하나가 아니면 STOP한다.
- 그 도구 결과 안에서 "=====BODY_BEGIN"과 "=====BODY_END" 표식을 줄 단위로 식별한다. 줄 끝 CR 하나를 무시한 내용이 표식 문자열과 정확히 같은 줄만 표식이다. 그 결과 안에서 각 표식이 정확히 1개가 아니면 STOP한다.
- 다른 도구 결과(정정 전 계산 출력 등)의 같은 표식은 출처로 쓰지 않는다.
- 본문은 BEGIN 표식 줄의 줄바꿈 바로 뒤부터 END 표식 줄의 시작 바로 앞까지의 문자열이다. 마지막 본문 줄의 줄바꿈도 본문에 포함한다(2026-11-20 확인: 저장된 도구 결과의 줄바꿈은 CRLF다).
- CRLF만 LF로 정규화한다. 정규화 뒤 단독 CR이 있으면 STOP한다.
- 본문의 문자·공백은 바꾸지 않고 끝 LF를 정확히 1개로 한다. 이전 후보에 치환을 다시 적용하지 않는다.
- 재현 결과의 SHA-256·바이트 수·LF 수가 PREREGISTRATION_SHA256·BYTES·LF와 모두 같을 때만 작성한다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- WORKSPACE_SETUP
  - F0 출력(PRESERVATION_CHECK, 상태 변경 전 첫 호출)
  - 진입 확인
    - HEAD·tree·branch = ENTRY, clean
    - TARGET_BRANCH의 로컬 branch(refs/heads/codex/econ-screen-v06-03)와 로컬 원격추적 ref(refs/remotes/origin/codex/econ-screen-v06-03), docs/tasks/ECON-SCREEN-V06-03, PREREGISTRATION_PATH, data/processed/econ_screen_v06_03 부재
    - 원격 서버는 조회하지 않는다. 원격 서버에 TARGET_BRANCH가 없음을 확인했다고 보고하지 않는다.
    - 01 사전등록 blob 내용 SHA-256 = 2ff766fa8e60adbc107b1ffe9ae4df30c455b616cd5345154704ff928b74705d
    - 02 사전등록 blob 내용 SHA-256 = c6bd5e7eb0bcd8d44e668a9289ea67dafc97462063003cc1f9d183c18f092f81
    - data/ 파일의 이름·크기·SHA-256 목록(내용은 열지 않음)
  - git -C C:/MoneyLab-futval-v8-01-precheck switch -c codex/econ-screen-v06-03 6959070ee66e48cc9052bcc3edcec4d4439b38f5 1회
  - Work Order를 승인 바이트로 Write 1회, 작성 파일의 SHA-256·바이트·LF 대조
  - git -C C:/MoneyLab-futval-v8-01-precheck add -- docs/tasks/ECON-SCREEN-V06-03/WORK_ORDER.md 1회
  - 커밋 전 확인: staged 경로 = Work Order 하나, staged 내용 SHA-256 = WO_SHA256, git diff --cached --check exit 0
  - C1 커밋 1회
  - C1 확인: parent = CANONICAL_BASE_SHA 하나, 변경 = A docs/tasks/ECON-SCREEN-V06-03/WORK_ORDER.md 하나, C1 blob = 승인 바이트, clean
  - 종료 시 PRESERVATION_CHECK
- PREREGISTRATION_FREEZE(진입: HEAD = C1, clean, PREREGISTRATION_PATH 부재)
  - PREREGISTRATION_SOURCE 규칙으로 재현하고 해시·바이트·LF 대조(읽기 전용 1회)
  - 일치할 때만 사전등록을 승인 바이트로 Write 1회, 작성 파일의 SHA-256·바이트·LF·CR 0 대조
  - git -C C:/MoneyLab-futval-v8-01-precheck add -- docs/research_econ_screen_v06_03_preregistration.md 1회
  - 커밋 전 확인: staged 경로 = 사전등록 하나, staged 내용 SHA-256 = PREREGISTRATION_SHA256, git diff --cached --check exit 0
  - C2 커밋 1회
  - C2 확인: parent = C1 하나, 변경 = A docs/research_econ_screen_v06_03_preregistration.md 하나, C2 blob SHA-256·바이트 = 승인값, clean
  - 01·02 사전등록, docs/tasks/ECON-SCREEN-V06-01*/**, docs/tasks/ECON-SCREEN-V06-02*/** 파일이 C2 tree에서 CANONICAL_BASE_SHA와 같음
  - 종료 시 PRESERVATION_CHECK
- CLOSEOUT_REPORT: 읽기 전용 보존 확인과 보고

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 범위 밖 작업: Q7 분리·거래량 진단·결측 Bar 사용 보고·study 식별 연결·CLI 표시 등 코드 변경, incident·문서 작성, 두 pull 재사용 검증, candles-verify, 수집, prepare·run, 경제성·전략·B1 계산, 테스트·측정
- 데이터: 원본 pull(정상 일봉, 실패 1시간봉, 02 1시간봉), 02 prepare 산출물, 감시 기록, 그 밖의 기존 산출물의 열람·수정·삭제·이름 변경
- 계약: 01·02 사전등록, 01·02 계열 Work Order, 이 Work Order의 수정, 수락 문안의 재작성·치환
- 네트워크: 전부. fetch, push, PR, merge
- Git: git add의 전체 지정, amend, no-verify, reset, restore, stash, rebase, cherry-pick, 지정 외 checkout·switch·커밋
- 셸: 출력 폐기·리디렉션·분기, 임시 스크립트 파일, guard·hook·settings·권한 규칙·메모리 변경과 우회

## ALLOWED_FILES

ALLOWED_FILES: NONE(아래 예외의 최초 생성만)

## CONTRACT_FILE_EXCEPTION

CONTRACT_FILE_EXCEPTION:
- A docs/tasks/ECON-SCREEN-V06-03/WORK_ORDER.md(WORKSPACE_SETUP, 승인 바이트로 최초 1회)
- A docs/research_econ_screen_v06_03_preregistration.md(PREREGISTRATION_FREEZE, 승인 바이트로 최초 1회)

## PROTECTED_FILES

PROTECTED_FILES: 저장소의 tracked 파일 전부(위 예외의 최초 생성 제외), data/** 전부

## COMMIT_PLAN

COMMIT_PLAN:
- C1(WORKSPACE_SETUP): parent = CANONICAL_BASE_SHA, A docs/tasks/ECON-SCREEN-V06-03/WORK_ORDER.md, 메시지 docs(task): add ECON-SCREEN-V06-03 work order
- C2(PREREGISTRATION_FREEZE): parent = C1, A docs/research_econ_screen_v06_03_preregistration.md, 메시지 docs(research): add ECON-SCREEN-V06-03 preregistration
- 본문·trailer 없음. CANONICAL_BASE_SHA..C2 변경 경로는 위 두 파일뿐이다.
- 커밋 이후 수정·실패는 STOP이며 후퇴하지 않는다.

## UNTRACKED_AND_IGNORED

UNTRACKED_AND_IGNORED:
- 예상 untracked: 각 gate에서 Write 뒤 add 전까지의 해당 파일 1개. 그 밖은 STOP이다.
- 저장소 안 새 ignored 항목은 금지한다(.venv 내부 갱신만 허용).

## PRESERVATION_CHECK

PRESERVATION_CHECK:
- F0(WORKSPACE_SETUP 첫 호출, 상태 변경 전): GIT_HOST_WORKTREE의 for-each-ref --sort=refname --format="%(refname) %(objectname)", worktree list --porcelain, rev-parse HEAD HEAD^{tree}, status --porcelain=v1 --untracked-files=all --ignored=matching 원문 전체(표지 F0V0603)
- ref 분류
  - TASK: refs/heads/codex/econ-screen-v06-03(생성 -> C1 -> C2)
  - OBSERVED: refs/codex/turn-diffs/checkpoints/**(기록만)
  - PRESERVE: 그 밖 전부. 하나라도 변하면 STOP한다. 다음을 포함한다.
    - refs/heads/codex/econ-screen-v06-02-run = 6959070ee66e48cc9052bcc3edcec4d4439b38f5
    - refs/heads/codex/econ-screen-v06-02-impl와 refs/remotes/origin/codex/econ-screen-v06-02-impl = 417227fa6d609ad9c546e053cd5ea3c309b440b3
    - refs/heads/codex/econ-screen-v06-02 = 01262a7570379c9845358ea0e0c1be6723dd33a1
    - refs/heads/codex/econ-screen-v06-01-run = bee1d2e3b3f0863c3a82a6bc2221914cf8a066ab
    - refs/heads/codex/econ-screen-v06-01-impl-03와 refs/remotes/origin/codex/econ-screen-v06-01-impl-03 = 3b34ece3da58dd0cc4099da92238da9d17e83590
    - refs/heads/codex/econ-screen-v06-01-impl-02 = 281e0948d24db3d264c80807af56b252748b5ae8
    - refs/heads/codex/econ-screen-v06-01-impl = bd6e7400ed79ff426aa19c4b8d45e474ae7e1ee2
    - refs/heads/codex/econ-screen-v06-01 = de22c19d97afa7cb9312e3bf294e7fc29242ad5c
    - refs/heads/codex/runwatch-01 = a3197059f0c1bc41e41ba0d2c7700836cb795645
    - refs/heads/codex/futval-v8-01-run와 그 원격 ref = c3d98eda9b969875f8eb7b05eb24ce3301e2dbd4
- worktree: TARGET_WORKTREE를 제외하고 항목 단위로 비교한다. TARGET_WORKTREE의 기대 변화는 branch 전환과 HEAD가 C1·C2로 가는 것뿐이다.
- host: HEAD·tree·status = F0
- data: 진입 목록의 파일 이름·크기·SHA-256이 같고 새 파일이 없다. 진입 목록에는 다음이 포함되며, 이름·파일 수·해시 목록 다이제스트로도 함께 대조한다.
  - data/raw/upbit/candles_v06/day_KRW-BTC_20261119T190841411418Z/: 27개, 93771f84d66b375e7e779124c46b4e62a7932d976fbfcc67b67551db5893dae8
  - data/raw/upbit/candles_v06/hour_KRW-BTC_20261119T190858838984Z/: 445개, da643a341087b6e9de0bfe959988117714a492a97b1dde3ff2d6d7d8f5187e51
  - data/raw/upbit/candles_v06/hour_KRW-BTC_20261120T120317568468Z/: 575개, de2392008754f63a241f8387e8357fe766716a1cdd3496fc597cb069919e7047
  - data/processed/econ_screen_v06_02/prepare-20261120T121021739944Z/: 9개, da488fc396e038b0cc9214b5e2f844d4944bcc1513c26ce205511a89675474d9
  - data/processed/runwatch_econ_screen_v06_02_prepare-a1/: 4개, a84b50424f5769b9f59e11e6fef09e138da85000ed8774e6ce440eaea14f870b
- 비교 시점: WORKSPACE_SETUP 종료, PREREGISTRATION_FREEZE 종료, CLOSEOUT_REPORT

## EXPECTED_ASK

EXPECTED_ASK(guard 규칙 기준. 실제 발생은 보장하지 않음):
- WORKSPACE_SETUP: task-contract(Work Order 최초 Write) 최대 1회, git-commit 1회
- PREREGISTRATION_FREEZE: 사전등록 경로 최초 Write에 대한 guard·settings 확인 최대 1회, git-commit 1회
- CLOSEOUT_REPORT: 0
- 그 밖의 ASK·거절·무응답·DENY는 STOP

## REQUIRED_REPORT

REQUIRED_REPORT:
- gate별 HEAD·parent·tree·branch, 변경 경로, staged·commit blob 대조, status(ignored 포함)
- 재현 출처(도구 결과 위치), 출처 식별 줄과 표식 줄 위치, CRLF·단독 CR 수, 해시·바이트·LF 일치 여부
- PRESERVATION_CHECK 분류별 결과
- 증거 등급(GIT_VERIFIABLE, CLAUDE_REPORTED, INDEPENDENT), GUARD_EVENTS, DEVIATIONS, PROPOSED_ERRATA, <GATE>_PASS = YES / NO, READY_FOR_<NEXT_GATE> = YES / NO

## STOP_CONDITIONS

STOP_CONDITIONS:
- 진입 상태: ENTRY·base·tree·branch 불일치, clean 아님, 대상이 미리 있음, 01·02 사전등록 해시 불일치
- 바이트: 재현·작성·staged·commit 중 하나라도 승인값과 불일치, 출처 도구 결과가 하나가 아님, 그 안의 표식이 각각 하나가 아님, 단독 CR
- 범위: 예외 밖 변경, 보호 경로 변경, 예상 밖 untracked, 저장소 안 새 ignored 항목
- 보존: PRESERVE ref·worktree·host·data 변화
- 도구: guard deny, 예상 밖 ASK, 권한 거절·무응답, 셸·도구 오류, 결과 불명
- 기타: 상위 규칙과 충돌
- STOP 뒤 변형 재시도는 하지 않는다.

## FOLLOW_UP_PLAN

FOLLOW_UP_PLAN(이 Work Order의 승인 범위가 아니다. 각각 별도 계약·승인):
- 구현 계약(03 사전등록 13절 2단계)
  - bar_quality: Q7 필수 판정을 시가·고가·저가·종가 정확 일치로 한정(비교 가능일 정의·1/200 기준·민감도 유지), 거래량 집계 진단 volume_aggregation을 보고 전용으로 추가
  - 조합 보고: 결측 Bar 사용(체결·평가의 uses, unique_bars, 합집합, COUNTED·NOT_COUNTED)을 계산이 끝난 원장과 Bar 시리즈로 사후 집계. 평가 Bar는 엔진과 같은 조회 규칙으로 식별. simulate·체결·평가·비용 계산 불변
  - study 식별 연결: STUDY_ID, PREREGISTRATION_PATH, PREREGISTRATION_SHA256 = C2의 사전등록 해시, REAL_ROOT_NAME = econ_screen_v06_03
  - CLI: 동작 변경 없이 03 도움말·기본 경로 표시만 맞춤
  - 합성 회귀 시험(엔진 조회 일치, 계산값 불변 포함). 새 합성 자원 측정은 하지 않음
- 실행 계약: 두 pull 재사용 검증(오프라인, 수집 없음), 품질 확인(prepare), 예산, 선별 1회, 무결성 확인, 별도 결과 열람
- 공개 백업 여부는 따로 결정한다.
