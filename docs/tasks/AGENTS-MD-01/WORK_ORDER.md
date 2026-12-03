# Work Order: AGENTS-MD-01 — Codex용 AGENTS.md 도입

이 파일은 불변이다. 발행(C1) 후 수정하지 않는다. 계약 변경은 `docs/tasks/AGENTS-MD-01/ERRATA-<NNN>.md`(ACCEPTED)로만 한다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: AGENTS-MD-01
TASK_ID: AGENTS-MD-01
TITLE: Codex용 AGENTS.md 도입
VERSION: 1.0
STATUS: ISSUED
REPOSITORY: swk3169/MoneyLab
CANONICAL_BASE_SHA: 418db7d10132336ad8d36334ce0a85bd54a7a133
CANONICAL_BASE_TREE: f1f86450acd7776cadd0ef6a26424567cf51c708
TARGET_BRANCH: codex/agents-md-01
TARGET_WORKTREE: C:/MoneyLab-agents-md
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: Create a merge commit
REQUIRED_CI_CHECKS: ci-tests / pytest (workflow `ci-tests` = .github/workflows/ci-tests.yml, job id `pytest`, runs-on windows-latest, GitHub check-run 이름 `pytest`, app github-actions)
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE
EXECUTOR: Claude Code (이 task의 모든 저장소 변경 gate)

## GATE_SEQUENCE

GATE_SEQUENCE: DESIGN_INVESTIGATION -> CONTRACT_REVIEW -> WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> PUSH -> PR_CI -> MERGE -> POST_MERGE_AUDIT -> COMPLETE

DESIGN_INVESTIGATION과 CONTRACT_REVIEW는 docs/tasks/README.md §3·§12대로 읽기 전용·채팅 보고로 진행하며, 이 Work Order가 그 결과로 발행된다.

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- forward only one gate with explicit Gate Authorization (APPROVAL_FORMATS 형식)
- rollback only to IMPLEMENTATION with explicit authorization
- after COMMIT, fixes use a new commit; never amend
- no skipping
- 재시도도 새 승인이다 (docs/tasks/README.md §8). 같은 gate를 다시 실행하려면 새 Gate Authorization이 필요하다. 새 승인은 CHECK_BUDGET의 task 전체 상한을 초기화하지 않는다.

## ABSOLUTE_RULES

ABSOLUTE_RULES: 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, 고정·사전등록 계약)을 참조한다. 복제하지 않고 바꾸지 않는다.

## GOAL

GOAL: Codex가 이 저장소에서 작업할 때 읽을 AGENTS.md를 도입한다. AGENTS.md는 저장소 문서의 우선순위와 안전 핵심을 가리키고, Claude Code 전용 장치(hook·guard·권한 창)가 Codex에 적용된다고 가정하지 않는다는 점과 Codex가 변경 작업을 맡을 때의 조건을 명시한다.

## BACKGROUND

BACKGROUND:
- docs/tasks/WO-V1/WORK_ORDER.md의 범위 밖 목록이 "AGENTS.md / .agents/** 도입"을 후속으로 미뤘다.
- CANONICAL_BASE에 AGENTS.md와 .agents/는 없다(git ls-tree, 검토 시점 bf8f793 기준. CANONICAL_BASE의 tree가 bf8f793의 tree와 같다).
- 사용자 결정: Codex를 이 저장소의 작업 에이전트로 쓴다. incident skill과 CLAUDE.md 상호 참조는 이 task에서 제외한다.
- 기존 로컬 작업 디렉터리에 있는 미추적 AGENTS.md는 이 task의 입력이 아니다. 읽어 복사하지 않고 변경·이동·삭제하지 않는다.
- 검토 시점 GitHub 설정: main branch protection 없음, 적용 ruleset 없음, 설정상 필수 검사 없음. REQUIRED_CI_CHECKS는 이 Work Order가 요구하는 검사다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- WORKSPACE_SETUP: 원격 main 확인(`git ls-remote origin refs/heads/main`), `git worktree add -b codex/agents-md-01 C:/MoneyLab-agents-md <CANONICAL_BASE_SHA>`, 승인된 정본 바이트로 `docs/tasks/AGENTS-MD-01/WORK_ORDER.md` 최초 생성, C1_CHECKS, 그 경로만 `git add -- docs/tasks/AGENTS-MD-01/WORK_ORDER.md`, STAGED_CHECKS, C1 커밋 1회
- IMPLEMENTATION: `AGENTS.md` 생성·수정, TEST_GATES T0–T5를 IMPLEMENTATION_ORDER 순서로 실행(pytest는 T5의 task 전체 1회만)
- PRECOMMIT_AUDIT: 읽기와 감사만
- COMMIT: `git add -- AGENTS.md`, STAGED_CHECKS, 구현 커밋 1회
- CLEAN_COMMIT_E2E: E2E_GATES의 읽기 전용 확인만(pytest 없음)
- PUSH: `git push -u origin codex/agents-md-01` 1회
- PR_CI: Gate Authorization이 APPROVAL_FORMATS의 PR_CI 값을 모두 명시하면 `gh pr create -R swk3169/MoneyLab --base main --head codex/agents-md-01` 1회(docs/tasks/README.md §13). 그 뒤 CI_CHECKS의 읽기 전용 조회
- MERGE: Gate Authorization이 APPROVAL_FORMATS의 MERGE 값을 모두 명시하고 docs/tasks/README.md §13 사전 검증 1–7을 모두 통과하면 `gh pr merge <N> -R swk3169/MoneyLab --merge --match-head-commit <SHA>` 1회
- POST_MERGE_AUDIT: `git fetch origin main` 1회(--all·--prune 금지), 구조 감사
- COMPLETE: 최종 보고

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 승인된 gate 밖의 행위
- ALLOWED_FILES 밖 tracked 변경, PROTECTED_FILES 변경(WORKSPACE_SETUP의 C1 최초 생성 1회는 예외)
- Work Order·ERRATA 수정
- `git add .`, `git add -A`, `--no-verify`, amend, force push, reset, restore, stash, clean, rebase, cherry-pick, fetch --all, fetch --prune
- hooks·settings·.claude 변경 또는 guard 우회, guard deny 뒤 같은 목적의 변형 재시도
- 다른 branch·worktree·untracked·ignored·reference 산출물 정리
- 전체 pytest 실행, T5 밖의 pytest 실행, T5 두 번째 실행
- 패키지 설치·venv 생성·환경 변경, T5에 C:/MoneyLab/.venv/Scripts/python.exe 밖의 인터프리터 사용
- 시험 코드·시험의 예외 목록(APPROVED_LINE_EXCEPTIONS, HOME_PATH_ACCEPTED 등) 변경
- T5 결과를 T5 실행 뒤 바뀐 AGENTS.md나 계약 파일 바이트의 검증으로 재사용하는 것, T3a·T4 재검사를 T5의 대체로 보고하는 것
- CLAUDE.md 상호 참조 추가, incident skill·.agents/** 도입
- 기존 로컬 작업 디렉터리의 미추적 AGENTS.md와 미커밋·미추적 파일 읽어 복사·변경·이동·삭제
- CI·.github·GitHub 보호 규칙·ruleset 변경, CI 수동 실행·재실행
- 연구 코드·사전등록·성과 판정에 관한 작업, 연구·수집 실행

## ALLOWED_FILES

ALLOWED_FILES:
- A AGENTS.md

## PROTECTED_FILES

PROTECTED_FILES:
- docs/tasks/AGENTS-MD-01/** (WORKSPACE_SETUP의 WORK_ORDER.md 최초 생성 1회만 예외, docs/tasks/README.md §3)
- ALLOWED_FILES 밖의 모든 tracked 경로. 명시적으로 다음을 포함한다:
- CLAUDE.md, .claude/**, .agents/**, docs/agent_workflow.md, docs/tasks/**
- README.md, ARCHITECTURE.md, .github/**, .gitignore, .gitattributes, .env.example
- src/**, tests/**, configs/**, data/**, 모든 사전등록 문서

INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅ (교집합이 있으면 INVALID, IMPLEMENTATION 진입 불가)

FILE_SCOPE_BY_GATE:
- WORKSPACE_SETUP: 새로 생기는 경로는 docs/tasks/AGENTS-MD-01/WORK_ORDER.md 하나. C1 커밋 파일 집합 = {A docs/tasks/AGENTS-MD-01/WORK_ORDER.md}
- IMPLEMENTATION: 작업 트리 변경 = {?? AGENTS.md}. tracked 변경 0
- PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E, PUSH, PR_CI, MERGE, POST_MERGE_AUDIT, COMPLETE: 저장소 파일 변경 0
- COMMIT: 구현 커밋 파일 집합 = {A AGENTS.md}
- 감사 범위(docs/tasks/README.md §6): 구현 커밋 = {AGENTS.md}, PR 전체 = {AGENTS.md} ∪ docs/tasks/AGENTS-MD-01/**

## COMMITS

COMMITS:
- C1: parent = CANONICAL_BASE_SHA. 파일 = {A docs/tasks/AGENTS-MD-01/WORK_ORDER.md}. 메시지 제목 `docs(task): add AGENTS-MD-01 work order`
- Ci: parent = C1. 파일 = {A AGENTS.md}. 메시지 제목 `docs(agents): add Codex AGENTS.md`
- 두 커밋 모두 메시지 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` 줄을 둔다.
- 다른 커밋은 만들지 않는다. ERRATA가 필요하면 docs/tasks/README.md §5·§6의 Ce 절차를 별도 승인으로 따른다.

## DESIGN_CONTRACT

DESIGN_CONTRACT:
- D1 지위: AGENTS.md는 저장소 문서 사이의 관계만 정하고 새 권한을 만들지 않는다. 저장소 문서의 우선순위는 docs/tasks/README.md §2를 따른다. AGENTS.md는 상위 시스템·개발자 지시나 사용자의 명시적 지시를 무효화한다고 쓰지 않는다. 문서 사이 충돌은 해석으로 메우지 않고 멈춰 보고한다.
- D2 원문 읽기: 작업 시작 때 CLAUDE.md, docs/tasks/README.md, docs/agent_workflow.md, 해당 task의 Work Order와 ACCEPTED ERRATA를 직접 열어 읽고, 읽은 파일의 경로와 기준(commit 또는 blob)을 보고하게 한다. "참조한다"와 "읽고 적용했음을 확인했다"를 구분해 쓰고, 읽지 못한 문서는 그 사실을 보고하게 한다.
- D3 안전 핵심 요약: 원문을 대체하지 않는 한 줄 요약을 두고 줄마다 원문 위치(CLAUDE.md 절 이름 또는 docs/tasks/README.md §번호)를 붙인다. 범위: CLAUDE.md "절대 규칙" 1–7, "아키텍처 규칙"의 사전등록·test split 줄, docs/tasks/README.md §5(Work Order·ERRATA 불변), §7(파일 범위), §8(세 겹 승인과 금지 git 명령), §9(멈춤 조건), §10(보존).
- D4 Codex가 변경 작업을 맡는 경우: 그 작업의 Work Order나 사용자의 명시적 지시에 실행 주체(Codex), 승인 형식, 도구 권한 조건(docs/tasks/README.md §8의 3층을 무엇으로 충족하는지)이 있어야 한다. 없으면 변경하지 않고 멈춰 보고한다. Codex를 영구적으로 읽기 전용으로 제한하는 규칙은 쓰지 않는다.
- D5 hook 비가정: .claude/의 guard·hook·settings 승인 창은 Claude Code 장치이며 Codex 세션에 적용된다고 가정하지 않는다. Codex의 해당 동작은 미확인이라고만 쓰고 기능을 추정해 쓰지 않는다. .claude/**는 고치거나 우회하지 않는다.
- D6 증거 표기: 보고 값마다 실제 실행 주체(Codex, Claude Code, 사용자, CI)와 확인 방법(실행 명령, 조회 대상)을 적는다. Codex 실행 결과는 독립 검증이 아니며 Claude가 실행했다고 쓰지 않는다. docs/tasks/README.md §11 등급과의 대응이 필요하면 해당 Work Order가 정한다. AGENTS.md는 새 등급을 만들지 않는다.
- D7 복제 금지: 프로젝트 단계 설명, CLI 명령 목록, v0.6 캔들 절, 환경 세부를 옮겨 쓰지 않는다. 대신 README.md, src/moneylab/cli.py의 argparse 정의, CLAUDE.md "환경" 절을 가리킨다. 원문에 없는 명령·경로·기능을 쓰지 않는다.
- D8 불일치 관리: 머리글에 CANONICAL_BASE 기준 CLAUDE.md와 docs/tasks/README.md의 Git blob ID(`git rev-parse <CANONICAL_BASE_SHA>:<path>`)를 적고, 그 blob이 달라지면 D3 요약을 다시 대조해야 한다고 쓴다.
- D9 금지 내용: 개인 홈 경로, 개인 이메일, 비밀값, 존재하지 않는 경로(예: 대문자 C의 .Codex 디렉터리), incident skill 언급 외의 skill 지침.

## TEST_GATES

TEST_GATES (IMPLEMENTATION에서 실행, cwd = C:/MoneyLab-agents-md. AGENTS.md는 아직 미추적이다. 일반 git grep·git diff는 미추적 파일을 검사하지 않으므로 AGENTS.md 내용 검사는 파일 경로를 직접 읽는다):
- T0 작업 트리 집합: `git status --porcelain=v1 --untracked-files=all` 출력이 정확히 `?? AGENTS.md` 한 줄이고, `git diff --name-only HEAD` 출력이 비어 있다.
- T1 경로·절 참조: AGENTS.md를 직접 읽어 인용한 모든 저장소 경로를 목록으로 보고하고 `git ls-tree -r --name-only HEAD -- <경로들>`로 모두 존재함을 확인한다. 인용한 절 이름과 §번호는 `git grep -n -F "<제목>" HEAD -- CLAUDE.md docs/tasks/README.md docs/agent_workflow.md`로 모두 존재함을 확인한다.
- T2 안전 규칙 누락·충돌: D3 범위의 원문 항목과 AGENTS.md 요약 줄을 1:1로 대조한 표를 보고한다. 누락·의미 변경·충돌이 있으면 FAIL이다. 이 대조는 Claude의 판단이므로 독립 검토 대상으로 표시한다.
- T3 금지 문자열(AGENTS.md 직접 검사):
  - T3a 개인정보 패턴: `grep -n -i -E "[a-z]:[\/]+users[\/]+" AGENTS.md`, `grep -n -E "@(gmail|naver|daum|hanmail|kakao|outlook|hotmail|yahoo)\." AGENTS.md` 모두 출력이 없다.
  - T3b AGENTS.md 전용: `grep -n -F ".Codex/" AGENTS.md`, `grep -n -F "v0.3" AGENTS.md` 모두 출력이 없다. T3b는 AGENTS.md에만 적용하고 계약 파일에는 적용하지 않는다.
- T4 바이트 형식(파일 직접 검사): `sha256sum <파일>`, `wc -c <파일>`, `grep -c $'\r' <파일>`(0이어야 함), `grep -n -E "[[:blank:]]+$" <파일>`(출력 없음), `od -A d -c -j <크기-2> <파일>`로 마지막 두 바이트가 "개행 아닌 문자 + 개행 1개"임을 확인한다. IMPLEMENTATION에서 <파일> = AGENTS.md.
- T5-PRE 인터프리터 확인(pytest 실행 횟수에 포함하지 않음): `pwd` 출력이 TARGET_WORKTREE이고, `test -f C:/MoneyLab/.venv/Scripts/python.exe` 가 성공하고, `C:/MoneyLab/.venv/Scripts/python.exe -I -c "import sys, pytest, requests; print(sys.version); print(pytest.__version__); print(requests.__version__)"` 가 성공한다(requests는 tests/conftest.py가 import한다). 하나라도 실패하면 STOP하며 설치·환경 변경·다른 인터프리터 대체를 하지 않는다.
- T5 위생 시험(task 전체 1회): cwd = C:/MoneyLab-agents-md에서 `C:/MoneyLab/.venv/Scripts/python.exe -m pytest -q C:/MoneyLab-agents-md/tests/test_repo_hygiene.py::test_no_secrets_or_personal_data_in_addable_files C:/MoneyLab-agents-md/tests/test_repo_hygiene.py::test_no_forbidden_untracked_files_that_git_add_would_pick_up` 를 실행한다. 이 시험은 tracked 파일과 ignore되지 않은 미추적 파일(addable_files)을 모두 읽으므로 C1과 미추적 AGENTS.md를 함께 검사한다. 실패하면 STOP하며 시험·예외 목록을 고치지 않는다.

IMPLEMENTATION_ORDER (순서 고정):
1. AGENTS.md 작성을 끝낸다.
2. T0, T1, T2(수동 대조 완료), T3, T4를 실행하고 모두 PASS여야 한다. 이 단계에서 FAIL이면 AGENTS.md를 고치고 1부터 다시 한다(pytest 없음).
3. T5 직전에 T5_BINDING 값을 기록한다: HEAD SHA, `sha256sum AGENTS.md`, `sha256sum docs/tasks/AGENTS-MD-01/WORK_ORDER.md`.
4. T5-PRE, 그다음 T5를 1회 실행한다.
5. T5 직후 T5_BINDING의 세 값을 다시 계산해 같음을 확인한다. 다르면 STOP.
- T5 실행 뒤에는 AGENTS.md를 바꾸지 않는다. T5 뒤에 AGENTS.md나 계약 파일 바이트가 바뀌면 T5 결과는 현재 바이트의 검증이 아니며 재사용하지 않는다. 그 바이트로 진행하려면 ACCEPTED ERRATA로 pytest 상한을 바꾼 뒤 T5를 다시 실행해야 한다. T3a·T4 재검사는 T5 전체를 대체하지 않으며, 대체했다고 보고하지 않는다.

C1_CHECKS (WORKSPACE_SETUP, stage 전, 미추적 상태에서 docs/tasks/AGENTS-MD-01/WORK_ORDER.md를 직접 검사):
- `sha256sum`과 `wc -c` 값이 승인문의 WO_SHA256·WO_BYTES와 같다.
- T3a의 두 패턴을 그 경로에 실행해 출력이 없다. T3b는 적용하지 않는다(계약 본문이 검사 문자열 자체를 담기 때문이다).
- T4를 그 경로에 실행한다.
- `git status --porcelain=v1 --untracked-files=all` 출력이 정확히 `?? docs/tasks/AGENTS-MD-01/WORK_ORDER.md` 한 줄이다.

STAGED_CHECKS (WORKSPACE_SETUP과 COMMIT에서 stage 직후, 커밋 전):
- `git diff --cached --name-status` 출력이 정확히 그 gate의 커밋 파일 한 줄이다(WORKSPACE_SETUP: `A	docs/tasks/AGENTS-MD-01/WORK_ORDER.md`, COMMIT: `A	AGENTS.md`).
- `git diff --cached --check` 출력 없음
- `git rev-parse :<경로>` = `git hash-object <경로>` (stage된 blob = 검사한 작업 파일의 저장 내용)
- `git status --porcelain=v1 --untracked-files=all` 출력이 정확히 `A  <경로>` 한 줄이다(미추적 0, stage 밖 변경 0).
- COMMIT에서는 추가로 `sha256sum AGENTS.md`가 T5_BINDING 값과 같다. 다르면 STOP.

PRECOMMIT_AUDIT 추가 확인:
- HEAD = T5_BINDING의 HEAD, `sha256sum AGENTS.md`와 `sha256sum docs/tasks/AGENTS-MD-01/WORK_ORDER.md`가 T5_BINDING 값과 같다. 다르면 STOP.

## E2E_GATES

E2E_GATES:
- NOT_REQUIRED: 실행 코드 변경이 없다. 대체 확인(CLEAN_COMMIT_E2E): HEAD = Ci, tree = tree(Ci), `git status --porcelain=v1 --untracked-files=all` 출력 없음, `git diff --check <C1> HEAD` 출력 없음, `git show --name-status --format= HEAD` 출력이 정확히 `A	AGENTS.md` 한 줄, `git rev-parse HEAD:AGENTS.md`가 COMMIT 보고 값과 같다. pytest는 실행하지 않는다.

## CI_CHECKS

CI_CHECKS (PR_CI, 읽기 전용):
- 프로젝트 요구 검사: PR head SHA(= Ci)에 대한 workflow `ci-tests`의 check-run `pytest`(job id `pytest`, windows-latest, app github-actions)가 conclusion success여야 한다. 진행 중·실패·없음·조회 불가이면 STOP.
- GitHub 설정 필수 검사: swk3169/MoneyLab main의 branch protection(`repos/swk3169/MoneyLab/branches/main`)과 적용 규칙(`repos/swk3169/MoneyLab/rules/branches/main`)을 다시 읽기 전용으로 조회해 프로젝트 요구 검사와 따로 보고한다. 검토 시점 값은 protection 없음·규칙 없음이다. 조회할 수 없으면 "없음"으로 해석하지 않고 "미확인"으로 보고한다. 새로 설정된 필수 검사가 있으면 그것도 PR head SHA에서 success여야 하며 아니면 STOP. 보호 규칙·ruleset은 바꾸지 않는다. MERGE 사전 검증은 docs/tasks/README.md §13 1–7을 따른다.
- Linux job `pytest-linux-experimental`(같은 workflow, ubuntu-latest, `continue-on-error: true`, 필수 아님): 이번 PR 실행의 실패 시험 ID와 실패 내용을 로그에서 직접 확인한다. 기존 기록은 PR #63 조사 댓글 https://github.com/swk3169/MoneyLab/pull/63#issuecomment-7373126521 이다. 그 기록과 시험 ID·실패 내용이 같은 항목만 "기존 기록과 일치"로 표시한다: tests/test_agent_guard.py 래퍼 시험 2건, tests/test_econ_screen.py::test_v03_t7_economic_results_equal_the_pre_change_golden(기대값 2ad46540d49e5709e4fc9a0a0b9e2ca780184e6e9c2f0dcb730059e88b82f60c, 실제값 4cd038254d36ec86a15ce85b630b4b172cd9751cda3774939467647c36884554). 다른 실패가 있거나, 같은 시험이라도 값이 다르거나, 실패 목록을 확인할 수 없으면 STOP한다. 기존 기록은 바꾸지 않는다.

## CHECK_BUDGET

CHECK_BUDGET (v1.2이므로 DELEGATION 절은 없다):
- pytest: task 전체에서 총 1회(T5). 새 IMPLEMENTATION 승인이나 IMPLEMENTATION으로의 후퇴로 횟수가 초기화되지 않는다. 추가 실행은 ACCEPTED ERRATA로 이 상한을 바꿔야만 할 수 있다. T5-PRE는 pytest 실행으로 세지 않는다.
- T0–T4: IMPLEMENTATION_ORDER 2단계에서 AGENTS.md 수정 뒤마다 다시 실행할 수 있다(pytest 아님). T5-PRE: IMPLEMENTATION 승인 1건당 1회. PRECOMMIT_AUDIT에서 T0·T3·T4 각 1회와 T5_BINDING 대조 1회.
- C1_CHECKS: WORKSPACE_SETUP 1회. STAGED_CHECKS: WORKSPACE_SETUP 1회, COMMIT 1회.
- 커밋: C1 1회, Ci 1회. push 1회, PR 생성 1회, merge 1회, main fetch 1회.
- 네트워크: WORKSPACE_SETUP의 ls-remote 1회, PUSH, PR_CI·MERGE의 gh 명령과 읽기 조회, POST_MERGE_AUDIT fetch 1회 밖에서는 쓰지 않는다.

## APPROVAL_FORMATS

APPROVAL_FORMATS:
- WORKSPACE_SETUP:
  `GATE_AUTHORIZATION: AGENTS-MD-01 WORKSPACE_SETUP`
  `WO_SOURCE: <저장소 밖 정본 위치, 승인문에서만 전달>`
  `WO_SHA256: <64hex>`
  `WO_BYTES: <정수>`
  `BASE: <CANONICAL_BASE_SHA>`
- IMPLEMENTATION, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E, PUSH, POST_MERGE_AUDIT, COMPLETE:
  `GATE_AUTHORIZATION: AGENTS-MD-01 <GATE> WO@<C1 SHA>`
- PR_CI: `GATE_AUTHORIZATION: AGENTS-MD-01 PR_CI WO@<C1 SHA>`에 더해 `PR_CREATE: YES`, `REPO: swk3169/MoneyLab`, `BASE_BRANCH: main`, `HEAD_BRANCH: codex/agents-md-01`, `HEAD_SHA: <Ci SHA>`, `PR_TITLE: docs(agents): add Codex AGENTS.md (AGENTS-MD-01)`, PR 본문 전문(끝 줄 `🤖 Generated with [Claude Code](https://claude.com/claude-code)`)
- MERGE: `GATE_AUTHORIZATION: AGENTS-MD-01 MERGE WO@<C1 SHA>`에 더해 `MERGE_EXECUTE: YES`, `REPO: swk3169/MoneyLab`, `PR: <번호>`, `HEAD_SHA: <Ci SHA>`
- REPO 값이 swk3169/MoneyLab가 아니면 그 승인은 INVALID다.
- 승인 메시지는 현재 세션의 사용자 메시지여야 한다. 요약·메모리·이전 보고로 승인을 구성하지 않는다. settings·guard 승인 창은 Gate Authorization과 별개로 그 창에서 다시 승인받는다.

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- GIT_VERIFIABLE: base·C1·Ci SHA·parent·tree, 커밋 파일 집합, stage된 blob ID, Work Order sha256(C1 전후), merge commit parent 순서·tree
- CLAUDE_REPORTED: C1_CHECKS, T0–T5 결과, T5-PRE 출력, T5_BINDING 값과 전후 대조, T2 대조표, 파일 바이트·CR 수
- INDEPENDENT: PR CI 결과(check-run `pytest`), GitHub 화면(사용자 확인)
- 보고 값마다 실제 실행 주체와 확인 방법을 적는다.

## REQUIRED_REPORT

REQUIRED_REPORT:
- TASK_ID, GATE, WORK_ORDER_COMMIT, WORK_ORDER_SHA256
- HEAD·parent·tree, 변경 파일 집합(미추적 포함), PROTECTED diff, worktree clean, diff --check
- 그 gate에서 실행한 검사 이름과 횟수(CHECK_BUDGET 대비, pytest 누적 횟수 포함)
- IMPLEMENTATION 이후: T5_BINDING 값과 현재 바이트의 일치 여부
- 증거 등급, PROPOSED_ERRATA, DEVIATIONS, ISSUES
- <GATE>_PASS = YES / NO
- READY_FOR_<NEXT_GATE> = YES / NO

## STOP_CONDITIONS

STOP_CONDITIONS:
- docs/tasks/README.md §9 전부
- 원격 main ≠ CANONICAL_BASE_SHA, base에 AGENTS.md가 이미 있음, TARGET_BRANCH나 TARGET_WORKTREE가 이미 있음
- 승인문의 WO_SHA256·WO_BYTES와 실제 정본 바이트 불일치
- C1_CHECKS, T0–T5, T5-PRE, STAGED_CHECKS, E2E 대체 확인 중 하나라도 실패
- T5_BINDING 불일치(T5 뒤 AGENTS.md·계약 파일·HEAD 변경)
- CHECK_BUDGET 초과(pytest 두 번째 실행이 필요해진 경우 포함)
- 프로젝트 요구 검사 미성공·진행 중·없음·조회 불가, 새로 설정된 GitHub 필수 검사 미성공, Linux job에 기존 기록과 다른 실패 또는 실패 목록 확인 불가
- 승인문 REPO 값이 swk3169/MoneyLab가 아님
- guard deny, 권한 창 거절, 예상 밖 승인 창
