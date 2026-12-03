# Work Order: CI-TIMEOUT-01 — Windows CI job 시간 제한 여유 확보

이 파일은 불변이다. 발행(C1) 후 수정하지 않는다. 계약 변경은 `docs/tasks/CI-TIMEOUT-01/ERRATA-<NNN>.md`(ACCEPTED)로만 한다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: CI-TIMEOUT-01
TASK_ID: CI-TIMEOUT-01
TITLE: Windows CI job 시간 제한 30분에서 45분으로
VERSION: 1.0
STATUS: ISSUED
REPOSITORY: swk3169/MoneyLab
CANONICAL_BASE_SHA: 5efaa57131f98410e1c4dbb23dce665b2dbe1dac
CANONICAL_BASE_TREE: c480052d687af088eb2831420eef708ef3656986
TARGET_BRANCH: codex/ci-timeout-01
TARGET_WORKTREE: C:/MoneyLab-ci-timeout-01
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
- WORKSPACE_SETUP은 SETUP-A(작업 공간 준비)와 SETUP-B(C1 검증·커밋) 두 단계다. SETUP-A가 끝나면 사용자 수동 복사를 위해 HANDOFF_PENDING으로 보고하고 멈춘다. 이 예정된 대기는 WORKSPACE_SETUP 실패나 STOP이 아니라 진행 중인 인계다. SETUP-B는 사용자 복사 완료 보고와 별도의 재개 승인(APPROVAL_FORMATS)이 있을 때만 시작하며, SETUP-A를 다시 실행하지 않는다.

## ABSOLUTE_RULES

ABSOLUTE_RULES: 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, 고정·사전등록 계약)을 참조한다. 복제하지 않고 바꾸지 않는다.

## GOAL

GOAL: 필수 Windows CI job(`ci-tests` / `pytest`)의 `timeout-minutes`를 30에서 45로 올려, 정상 검증이 시간 제한 근처에서 강제 종료되지 않도록 여유를 준다. 이것은 성능 개선이 아니라 시간 여유 조치이며 시험 범위·내용·속도는 바꾸지 않는다.

## BACKGROUND

BACKGROUND:
- CANONICAL_BASE의 .github/workflows/ci-tests.yml: job `pytest`(windows-latest) `timeout-minutes: 30`(21행), job `pytest-linux-experimental`(ubuntu-latest) `timeout-minutes: 20`(62행), `continue-on-error: true`(63행). 저장소의 workflow는 이 파일 하나다.
- 관측(GitHub Actions job API): PR #63 Windows job 144087443344(head bf8f793) 전체 28m33s, 시험 단계 27m07s. PR #64 Windows job 144241405433(head d512b2f) 전체 29m34s, 시험 단계 27m57s. 30분 제한까지 여유는 각각 1m27s, 26s였다. 관측은 두 건뿐이며 추세는 확인하지 않았다. coverage 측정이 시험 시간에서 차지하는 비중은 측정하지 않았다.
- `timeout-minutes`는 job 단위 설정이므로 job `pytest`의 값만 바꿀 수 있다. CANONICAL_BASE에서 이 값을 고정하는 시험이나 문서는 없다(README.md는 파일을 링크만 한다).
- 검토 시점 GitHub 설정: main branch protection 없음, 적용 ruleset 없음, 설정상 필수 검사 없음. REQUIRED_CI_CHECKS는 이 Work Order가 요구하는 검사다. GitHub 보호 규칙 설정은 이 task 밖의 후속 범위다.
- 저장소 설정 `core.autocrlf`는 true이고 이 파일에 적용되는 .gitattributes 속성은 없다. 따라서 작업 파일은 CRLF일 수 있고 저장된 Git blob은 LF다(CANONICAL_BASE blob의 CR 0, 3277 bytes).

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- WORKSPACE_SETUP SETUP-A (Claude): 승인문의 정본(WO_SOURCE)의 `sha256sum`·`wc -c`가 WO_SHA256·WO_BYTES와 같은지 확인, 원격 main 확인(`git ls-remote origin refs/heads/main`) 1회, 로컬에 CANONICAL_BASE 객체가 있는지 확인, TARGET_BRANCH·TARGET_WORKTREE 부재 확인, `git worktree add -b codex/ci-timeout-01 C:/MoneyLab-ci-timeout-01 <CANONICAL_BASE_SHA>`, 계약 폴더 `C:/MoneyLab-ci-timeout-01/docs/tasks/CI-TIMEOUT-01` 생성(`mkdir`, 파일 없음), HANDOFF 확인(HEAD = CANONICAL_BASE_SHA, `git status --porcelain=v1 --untracked-files=all` 출력 없음, 계약 폴더가 비어 있음, 대상 파일 부재) 뒤 HANDOFF_PENDING 보고. Claude는 계약 파일을 쓰거나 복사하지 않고, 보호 경로에 cp·Write·Edit 등을 시험하지 않는다. CANONICAL_BASE 객체가 로컬에 없으면 fetch하지 않고 STOP한다.
- WORKSPACE_SETUP 사용자 복사(Claude 밖): 사용자가 별도 PowerShell에서 승인된 발행본을 덮어쓰기 없이 원바이트로 `C:/MoneyLab-ci-timeout-01/docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md`에 복사하고 완료를 보고한다.
- WORKSPACE_SETUP SETUP-B (Claude, 재개 승인 뒤): RESUME_ENTRY 확인, 원본·대상 동일성 확인(`sha256sum`·`wc -c` 두 파일, `cmp <WO_SOURCE> <대상>`), C1_CHECKS, 그 경로만 `git add -- docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md`, STAGED_CHECKS, C1 커밋 1회. 네트워크를 쓰지 않는다.
- IMPLEMENTATION: IMPLEMENTATION_ORDER대로 BASELINE 기록, .github/workflows/ci-tests.yml의 21행 한 줄 수정 1회, TEST_GATES T0–T3
- PRECOMMIT_AUDIT: 읽기와 감사만
- COMMIT: `git add -- .github/workflows/ci-tests.yml`, STAGED_CHECKS, 구현 커밋 1회
- CLEAN_COMMIT_E2E: E2E_GATES의 읽기 전용 확인만
- PUSH: `git push -u origin codex/ci-timeout-01` 1회
- PR_CI: Gate Authorization이 APPROVAL_FORMATS의 PR_CI 값을 모두 명시하면 `gh pr create -R swk3169/MoneyLab --draft --base main --head codex/ci-timeout-01` 1회(docs/tasks/README.md §13). 그 뒤 CI_CHECKS의 읽기 전용 조회
- MERGE: Gate Authorization이 APPROVAL_FORMATS의 MERGE 값(DRAFT_READY 포함)을 모두 명시하고 docs/tasks/README.md §13 사전 검증 1–7을 모두 통과하면, `gh pr ready <N> -R swk3169/MoneyLab` 1회로 draft를 해제하고 head·base·검사 상태를 다시 확인한 뒤 `gh pr merge <N> -R swk3169/MoneyLab --merge --match-head-commit <SHA>` 1회. draft 해제 뒤 조건이 달라지면 merge하지 않고 그 상태를 보고하고 STOP
- POST_MERGE_AUDIT: `git fetch origin refs/heads/main:refs/remotes/origin/main` 1회(--all·--prune·강제 갱신 금지), 구조 감사
- COMPLETE: 최종 보고

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 승인된 gate 밖의 행위
- ALLOWED_FILES 밖 tracked 변경, PROTECTED_FILES 변경(WORKSPACE_SETUP의 사용자 수동 복사 1회와 그 파일의 C1 커밋은 예외)
- Claude의 계약 파일 작성·복사, 보호 경로에 대한 cp·Write·Edit 등의 시험, 사용자 복사의 반복 요청, SETUP-A 재실행(branch·worktree·계약 폴더 재생성)
- PR_CI 밖이나 draft가 아닌 PR 생성, MERGE 승인에 DRAFT_READY가 없을 때의 draft 해제
- ci-tests.yml에서 21행 밖의 변경: trigger, permissions, runner, Python 버전, 설치 단계, ruff·mypy·coverage·pytest 명령과 옵션, 주석, Linux job 전체
- Work Order·ERRATA 수정
- `git add .`, `git add -A`, `--no-verify`, amend, force push, reset, restore, stash, clean, rebase, cherry-pick, fetch --all, fetch --prune
- hooks·settings·.claude 변경 또는 guard 우회, guard deny·hook 오류 뒤 같은 목적의 변형 재시도나 다른 도구로의 대체
- 다른 branch·worktree·untracked·ignored·reference 산출물 정리
- 로컬 pytest 실행, Python 인터프리터·ruff·mypy·YAML 검사기 실행, 패키지 설치·venv 생성·환경 변경
- 시험 코드·시험 명령·coverage 설정·의존성 정의 변경
- WORKSPACE_SETUP의 fetch, POST_MERGE_AUDIT 밖의 fetch
- CI 수동 실행·재실행, GitHub 보호 규칙·ruleset 변경
- 기존 로컬 작업 디렉터리(C:/MoneyLab)와 그 venv·미커밋·미추적 파일, 완료된 branch `codex/agents-md-01`과 그 worktree의 변경
- 연구 코드·사전등록·성과 판정에 관한 작업, 연구·수집 실행

## ALLOWED_FILES

ALLOWED_FILES:
- M .github/workflows/ci-tests.yml

## PROTECTED_FILES

PROTECTED_FILES:
- docs/tasks/CI-TIMEOUT-01/** (WORKSPACE_SETUP의 예외만 허용: SETUP-A의 빈 계약 폴더 생성, 사용자의 WORK_ORDER.md 수동 복사 1회, SETUP-B의 그 파일 C1 커밋. docs/tasks/README.md §3)
- ALLOWED_FILES 밖의 모든 tracked 경로. 명시적으로 다음을 포함한다:
- CLAUDE.md, AGENTS.md, .claude/**, docs/agent_workflow.md, docs/tasks/**(위 WORKSPACE_SETUP 예외만 제외)
- README.md, .gitignore, .gitattributes, pyproject.toml, requirements*.txt
- src/**, tests/**, configs/**, data/**, 모든 사전등록 문서

INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅ (교집합이 있으면 INVALID, IMPLEMENTATION 진입 불가)

LINE_SCOPE: .github/workflows/ci-tests.yml 안에서는 CANONICAL_BASE 21행 `    timeout-minutes: 30`(공백 4칸)만 바꿀 수 있다. 나머지 모든 줄은 바이트 단위로 유지한다(TEST_GATES T1·T2가 확인).

FILE_SCOPE_BY_GATE:
- WORKSPACE_SETUP: SETUP-A가 만드는 것은 빈 폴더 docs/tasks/CI-TIMEOUT-01 하나(파일 0, Git status에 나타나지 않음). 사용자 복사로 생기는 파일은 docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md 하나. C1 커밋 파일 집합 = {A docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md}
- IMPLEMENTATION: 작업 트리 변경 = { M .github/workflows/ci-tests.yml}. 미추적 0
- PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E, PUSH, PR_CI, MERGE, POST_MERGE_AUDIT, COMPLETE: 저장소 파일 변경 0
- COMMIT: 구현 커밋 파일 집합 = {M .github/workflows/ci-tests.yml}
- 감사 범위(docs/tasks/README.md §6): 구현 커밋 = {.github/workflows/ci-tests.yml}, PR 전체 = {.github/workflows/ci-tests.yml} ∪ docs/tasks/CI-TIMEOUT-01/**

## COMMITS

COMMITS:
- C1: parent = CANONICAL_BASE_SHA. 파일 = {A docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md}. 메시지 제목 `docs(task): add CI-TIMEOUT-01 work order`
- Ci: parent = C1. 파일 = {M .github/workflows/ci-tests.yml}. 메시지 제목 `ci: raise Windows pytest job timeout to 45 minutes`
- 두 커밋 모두 메시지 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` 줄을 둔다.
- 다른 커밋은 만들지 않는다. ERRATA가 필요하면 docs/tasks/README.md §5·§6의 Ce 절차를 별도 승인으로 따른다.

## DESIGN_CONTRACT

DESIGN_CONTRACT:
- D1 변경: job `pytest`의 `timeout-minutes` 값을 30에서 45로 바꾼다. 결과 줄은 정확히 `    timeout-minutes: 45`(공백 4칸)이고 위치는 CANONICAL_BASE와 같은 21행이다. 줄 길이가 같으므로 저장된 blob 크기는 3277 bytes로 유지된다.
- D2 성격: 시간 여유 조치다. 성능 개선이나 시험 축소가 아니다. 45분은 관측 최대 29m34s 대비 약 15분 여유이며, 멈춘 job은 최대 15분 더 실행된 뒤 종료될 수 있다.
- D3 불변: Linux job(`timeout-minutes: 20`, `continue-on-error: true`, 단계 전체), trigger, permissions, runner, Python 버전, 설치 단계, ruff·mypy·coverage·pytest 명령과 옵션, 주석은 바꾸지 않는다. 시험 코드와 실행 명령도 바꾸지 않는다.
- D4 줄바꿈: 저장된 Git blob은 LF이며 CR 0이어야 한다. 작업 파일은 `core.autocrlf=true` 때문에 CRLF일 수 있다. 작업 파일 검사(BASELINE·T3)와 blob 검사(STAGED_CHECKS·E2E)를 따로 하고, 작업 파일의 줄바꿈 형식은 수정 전후에 같아야 한다.
- D5 검증 의미: 로컬 pytest는 0회다. 기존 PR #64 CI(run 47103022536)는 변경 전 코드의 검증 근거로만 쓴다. 새 PR의 CI 결과는 따로 확인한다. 새 PR의 Windows job 성공은 GitHub이 변경된 YAML을 받아들였고 job이 정상 실행됐다는 확인이다. 45분 강제 종료 동작 자체를 시험한 것은 아니며 그렇게 보고하지 않는다.
- D6 도구 권한(docs/tasks/README.md §8의 3층): .claude/settings.json에 `Edit(/.github/**)` ask 규칙이 있다. 이 규칙이 TARGET_WORKTREE의 파일 수정에 승인 창을 띄우는지는 미확인이다. 승인 창이 뜨면 그 창에서 별도로 응답받는다. 뜨지 않으면 실제로 적용된 권한 조건과 관측 한계를 기록한다. 사용자의 Gate Authorization은 도구 권한·guard 승인을 대신하지 않는다. guard deny·hook 오류는 우회하지 않고 STOP한다.

## TEST_GATES

TEST_GATES (IMPLEMENTATION에서 실행. 모든 git 명령은 `git -C C:/MoneyLab-ci-timeout-01`, 파일 경로는 C:/MoneyLab-ci-timeout-01/.github/workflows/ci-tests.yml):

CR_MEASUREMENT (작업 파일 CR 검사의 공통 정의. 텍스트 모드 grep에 의존하지 않고 바이너리 모드 `-U`(CR 제거 없음)와 `-a`(바이너리 파일도 텍스트처럼 읽음)를 명시한다. 줄은 LF로 나눈다):
- CR_LINES = `grep -U -a -c -P "\r" <파일>`의 출력: CR 바이트가 하나 이상 있는 줄 수(CR 바이트 수가 아니다).
- CR_INNER = `grep -U -a -c -P "\r." <파일>`의 출력: CR 바로 뒤에 같은 줄의 다른 바이트(CR 포함)가 오는 줄 수. 0이어야 한다.
- CR_BYTES: CR_INNER가 0이면 모든 CR은 그 줄의 마지막 바이트이고 줄마다 CR이 최대 하나이므로 CR 바이트 수 = CR_LINES다. CR_INNER가 0이 아니면 CR_BYTES는 이 방법으로 정하지 않고 STOP한다.
- LF_COUNT = `wc -l <파일>`(LF 바이트 수), SIZE = `wc -c <파일>`(바이트 수).
- 반환값: grep 종료 코드 0(일치 있음)과 1(일치 없음, `-c`이면 출력 `0`, `-n`이면 출력 없음)은 정상 결과다. 종료 코드 2 이상이나 표준 오류 출력은 명령 오류이며 결과로 쓰지 않고 STOP한다. `git grep`도 같다(일치가 없으면 종료 코드 1이고 `-c`여도 출력이 없다).

- BASELINE(수정 전 1회 기록): HEAD = C1, `git status --porcelain=v1 --untracked-files=all` 출력 없음, `git rev-parse HEAD:.github/workflows/ci-tests.yml` = 87da254a9704f3804d0faa32770b5b3c1a82c62a, `grep -U -a -c -F "    timeout-minutes: 30" <파일>` = 1, 작업 파일의 SIZE, LF_COUNT, CR_LINES, CR_INNER(0), CR_BYTES, `sha256sum`.
- T0 작업 트리 집합: `git status --porcelain=v1 --untracked-files=all` 출력이 정확히 ` M .github/workflows/ci-tests.yml` 한 줄이다.
- T1 파일 전체 diff: `git diff --numstat` 출력이 정확히 `1	1	.github/workflows/ci-tests.yml` 한 줄이고, `git diff -U0 -- .github/workflows/ci-tests.yml`의 hunk가 `@@ -21 +21 @@` 하나이며 삭제 줄이 정확히 `    timeout-minutes: 30`, 추가 줄이 정확히 `    timeout-minutes: 45`다(diff는 정규화된 LF 기준으로 비교된다). `git diff --check` 출력 없음.
- T2 job 범위: 작업 파일에 `grep -n -e "^  pytest:" -e "^  pytest-linux-experimental:" -e "timeout-minutes" -e "continue-on-error"`를 실행해 정확히 다음 다섯 줄이 나온다(줄 끝 CR은 무시): `19:  pytest:`, `21:    timeout-minutes: 45`, `60:  pytest-linux-experimental:`, `62:    timeout-minutes: 20`, `63:    continue-on-error: true`. 바뀐 21행은 Windows job 범위(19–59행) 안에 있고 Linux job 범위(60행–끝)는 바뀌지 않는다.
- T3 작업 파일 형식: SIZE, LF_COUNT, CR_LINES, CR_BYTES가 BASELINE과 같고 CR_INNER가 0이다(줄바꿈 형식 불변). 끝 공백: `grep -U -a -n -P "[ \t]+\r?$" <파일>` 출력 없음(종료 코드 1).

IMPLEMENTATION_ORDER (순서 고정):
1. BASELINE을 기록한다.
2. 21행 `    timeout-minutes: 30`을 `    timeout-minutes: 45`로 한 번 바꾼다(그 문자열이 정확히 한 번임은 BASELINE에서 확인했다).
3. T0, T1, T2, T3을 실행한다. 하나라도 FAIL이면 변형 수정 없이 STOP하고 보고한다.
4. EDIT_BINDING을 기록한다: HEAD SHA, 작업 파일 `sha256sum`, `git hash-object --path=.github/workflows/ci-tests.yml .github/workflows/ci-tests.yml`(Git 필터 적용 blob ID), `sha256sum docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md`.

RESUME_ENTRY (SETUP-B 시작 때, 읽기 전용):
- worktree = C:/MoneyLab-ci-timeout-01, branch = codex/ci-timeout-01, HEAD = CANONICAL_BASE_SHA, staged 0
- `git status --porcelain=v1 --untracked-files=all` 출력이 정확히 `?? docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md` 한 줄이고, 계약 폴더에 다른 파일이 없다.

C1_CHECKS (WORKSPACE_SETUP SETUP-B, stage 전, 미추적 상태에서 docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md를 직접 검사):
- 원본·대상 동일성: WO_SOURCE와 대상의 `sha256sum`·`wc -c`가 서로 같고 승인문의 WO_SHA256·WO_BYTES와 같으며, `cmp <WO_SOURCE> <대상>` 출력이 없다.
- 개인정보 패턴: `grep -n -i -E "[a-z]:[\/]+users[\/]+" <파일>`, `grep -n -E "@(gmail|naver|daum|hanmail|kakao|outlook|hotmail|yahoo)\." <파일>` 모두 출력이 없다.
- CR_MEASUREMENT의 CR_LINES가 0(출력 `0`, 종료 코드 1, 따라서 CR 바이트도 0), 끝 공백 `grep -U -a -n -P "[ \t]+\r?$" <파일>` 출력 없음(종료 코드 1), `od -A d -c -j <크기-2> <파일>`로 마지막 두 바이트가 "개행 아닌 문자 + 개행 1개"다.
- `git status --porcelain=v1 --untracked-files=all` 출력이 정확히 `?? docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md` 한 줄이다.

STAGED_CHECKS (WORKSPACE_SETUP SETUP-B와 COMMIT에서 stage 직후, 커밋 전):
- `git diff --cached --name-status` 출력이 정확히 그 gate의 커밋 파일 한 줄이다(WORKSPACE_SETUP: `A	docs/tasks/CI-TIMEOUT-01/WORK_ORDER.md`, COMMIT: `M	.github/workflows/ci-tests.yml`).
- `git diff --cached --check` 출력 없음
- `git rev-parse :<경로>` = `git hash-object --path=<경로> <경로>` (stage된 blob = Git 필터를 적용한 작업 파일)
- `git status --porcelain=v1 --untracked-files=all` 출력이 정확히 `A  <경로>`(WORKSPACE_SETUP) 또는 `M  <경로>`(COMMIT) 한 줄이다.
- COMMIT에서는 추가로: `git diff --cached --numstat`이 `1	1	.github/workflows/ci-tests.yml`, `git cat-file -s :.github/workflows/ci-tests.yml`이 3277, `git grep --cached -c -P "\r" -- .github/workflows/ci-tests.yml` 출력 없음·종료 코드 1(stage된 blob에 CR이 있는 줄 0, 따라서 blob CR 바이트 0), stage된 blob ID와 작업 파일 sha256이 EDIT_BINDING 값과 같다. 다르면 STOP.

PRECOMMIT_AUDIT 추가 확인:
- T0·T1·T2·T3 각 1회, HEAD와 작업 파일 sha256·필터 blob ID·계약 파일 sha256이 EDIT_BINDING 값과 같다. 다르면 STOP.

## E2E_GATES

E2E_GATES:
- NOT_REQUIRED: 실행 코드·시험 변경이 없다. 대체 확인(CLEAN_COMMIT_E2E, 읽기 전용): HEAD = Ci, tree = tree(Ci), `git status --porcelain=v1 --untracked-files=all` 출력 없음, `git show --name-status --format= HEAD` 출력이 정확히 `M	.github/workflows/ci-tests.yml` 한 줄, `git diff --numstat <C1> HEAD`가 `1	1	.github/workflows/ci-tests.yml`, `git diff --check <C1> HEAD` 출력 없음, `git rev-parse HEAD:.github/workflows/ci-tests.yml`이 COMMIT 보고 blob ID와 같고 `git cat-file -s HEAD:.github/workflows/ci-tests.yml`이 3277, `git grep -n "timeout-minutes" HEAD -- .github/workflows/ci-tests.yml` 출력이 21행 45와 62행 20 두 줄, 계약 파일 blob이 C1과 같다. pytest와 다른 프로그램은 실행하지 않는다.

## CI_CHECKS

CI_CHECKS (PR_CI, 읽기 전용, 새 PR이 자동으로 시작한 실행만):
- 관측 한도: 첫 조회부터 최대 5400초, 총 조회 60회 이하, 반복 조회 간격 최소 90초. 한도 안에 끝나지 않으면 그 상태를 보고하고 STOP한다. 수동 실행·재실행은 하지 않는다.
- 프로젝트 요구 검사: PR head SHA(= Ci)에 대한 workflow `ci-tests`의 check-run `pytest`(job id `pytest`, windows-latest, app github-actions)가 conclusion success여야 한다. 진행 중으로 한도 초과·실패·취소·timed out·없음·조회 불가이면 STOP.
- 시간 기록: 그 Windows job의 전체 시간과 `Run tests (under coverage)` 단계 시간을 job API에서 읽어 BACKGROUND의 관측(28m33s, 29m34s)과 나란히 보고한다. job이 30분을 넘기고 성공했으면 새 제한이 적용된 관측으로, 30분 안에 끝났으면 새 제한의 적용 여부는 이 실행으로 드러나지 않았다고 보고한다. 어느 경우도 45분 강제 종료 동작의 시험으로 보고하지 않는다.
- GitHub 설정 필수 검사: swk3169/MoneyLab main의 branch protection(`repos/swk3169/MoneyLab/branches/main`)과 적용 규칙(`repos/swk3169/MoneyLab/rules/branches/main`)을 다시 읽기 전용으로 조회해 프로젝트 요구 검사와 따로 보고한다. 조회할 수 없으면 "없음"으로 해석하지 않고 "미확인"으로 보고한다. 새로 설정된 필수 검사가 있으면 그것도 PR head SHA에서 success여야 하며 아니면 STOP. 보호 규칙·ruleset은 바꾸지 않는다. MERGE 사전 검증은 docs/tasks/README.md §13 1–7을 따른다.
- Linux job `pytest-linux-experimental`(같은 workflow, ubuntu-latest, `continue-on-error: true`, 필수 아님): 이번 PR 실행의 실패 시험 ID, 실패 위치, 실패 내용을 로그에서 직접 확인한다. 기존 기록은 PR #63 조사 댓글 https://github.com/swk3169/MoneyLab/pull/63#issuecomment-7373126521 과 PR #64 run 47103022536의 Linux job 144241404990이다. 다음 세 건과 시험 ID·실패 위치·내용이 같은 항목만 "기존 기록과 일치"로 표시한다: tests/test_agent_guard.py::test_wrapper_passes_real_decisions_through(642행), tests/test_agent_guard.py::test_wrapper_cannot_fix_invalid_json_with_exit_0(686행), tests/test_econ_screen.py::test_v03_t7_economic_results_equal_the_pre_change_golden(1317행, 기대값 2ad46540d49e5709e4fc9a0a0b9e2ca780184e6e9c2f0dcb730059e88b82f60c, 실제값 4cd038254d36ec86a15ce85b630b4b172cd9751cda3774939467647c36884554). 다른 실패가 있거나, 같은 시험이라도 값이 다르거나, 실패 목록을 확인할 수 없으면 STOP한다. 기존 기록과 GOLDEN 기대값은 바꾸지 않는다.

## CHECK_BUDGET

CHECK_BUDGET (v1.2이므로 DELEGATION 절은 없다):
- pytest: task 전체 0회. 다른 프로그램(ruff·mypy·YAML 검사기·Python)도 실행하지 않는다.
- 파일 수정: IMPLEMENTATION에서 21행 수정 1회. 실패 뒤 재수정은 새 IMPLEMENTATION 승인이 필요하다.
- BASELINE·T0–T3: IMPLEMENTATION 승인 1건당 각 1회. PRECOMMIT_AUDIT에서 T0–T3 각 1회와 EDIT_BINDING 대조 1회.
- SETUP-A 1회(branch·worktree·계약 폴더 생성 각 1회). 사용자 복사 1회. RESUME_ENTRY·C1_CHECKS: SETUP-B 1회. STAGED_CHECKS: SETUP-B 1회, COMMIT 1회.
- 커밋: C1 1회, Ci 1회. push 1회, draft PR 생성 1회, draft 해제 1회(MERGE), merge 1회, main fetch 1회(POST_MERGE_AUDIT).
- CI 관측: PR_CI에서 최대 5400초, 총 조회 60회, 반복 간격 최소 90초. MERGE 사전 검증의 읽기 조회는 별도로 그 gate 안에서만 한다.
- 네트워크: SETUP-A의 ls-remote 1회, PUSH, PR_CI·MERGE의 gh 명령과 읽기 조회, POST_MERGE_AUDIT fetch 1회 밖에서는 쓰지 않는다. WORKSPACE_SETUP에서는 fetch하지 않는다.

## APPROVAL_FORMATS

APPROVAL_FORMATS:
- WORKSPACE_SETUP SETUP-A:
  `GATE_AUTHORIZATION: CI-TIMEOUT-01 WORKSPACE_SETUP`
  `WO_SOURCE: <저장소 밖 정본 위치, 승인문에서만 전달>`
  `WO_SHA256: <64hex>`
  `WO_BYTES: <정수>`
  `BASE: <CANONICAL_BASE_SHA>`
- WORKSPACE_SETUP SETUP-B(재개): 위 다섯 줄과 같은 값에 더해
  `SETUP_PHASE: SETUP-B`
  `USER_COPY_DONE: YES`
  사용자 진술(복사 사실과 사용자가 측정한 바이트 수·SHA-256)을 함께 적는다. SETUP-A 승인이나 HANDOFF_PENDING 보고는 SETUP-B 승인이 아니다.
- IMPLEMENTATION, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E, PUSH, POST_MERGE_AUDIT, COMPLETE:
  `GATE_AUTHORIZATION: CI-TIMEOUT-01 <GATE> WO@<C1 SHA>`
- PR_CI: `GATE_AUTHORIZATION: CI-TIMEOUT-01 PR_CI WO@<C1 SHA>`에 더해 `PR_CREATE: YES`, `REPO: swk3169/MoneyLab`, `BASE_BRANCH: main`, `HEAD_BRANCH: codex/ci-timeout-01`, `HEAD_SHA: <Ci SHA>`, `PR_TITLE: ci: raise Windows pytest job timeout to 45 minutes (CI-TIMEOUT-01)`, PR 본문 전문(끝 줄 `🤖 Generated with [Claude Code](https://claude.com/claude-code)`)
- MERGE: `GATE_AUTHORIZATION: CI-TIMEOUT-01 MERGE WO@<C1 SHA>`에 더해 `MERGE_EXECUTE: YES`, `REPO: swk3169/MoneyLab`, `PR: <번호>`, `HEAD_SHA: <Ci SHA>`, `DRAFT_READY: YES`. DRAFT_READY가 없으면 draft를 해제하지 않고 merge하지 않는다.
- REPO 값이 swk3169/MoneyLab가 아니면 그 승인은 INVALID다.
- 승인 메시지는 현재 세션의 사용자 메시지여야 한다. 요약·메모리·이전 보고로 승인을 구성하지 않는다. settings·guard 승인 창은 Gate Authorization과 별개로 그 창에서 응답받는다. Gate Authorization은 승인 창이나 guard 판정을 대신하지 않는다.

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- GIT_VERIFIABLE: base·C1·Ci SHA·parent·tree, 커밋 파일 집합, stage된 blob ID와 크기, Work Order sha256(C1 전후), diff numstat·hunk, merge commit parent 순서·tree
- CLAUDE_REPORTED: SETUP-A의 HANDOFF 확인, RESUME_ENTRY, 원본·대상 동일성(실행 주체 Claude Code, 방법 `sha256sum`·`wc -c`·`cmp`), C1_CHECKS, BASELINE, T0–T3 결과, EDIT_BINDING 값과 대조, 작업 파일 SIZE·LF_COUNT·CR_LINES·CR_INNER·CR_BYTES, 승인 창 관측 여부와 권한 조건 기록, Linux 실패 대조
- INDEPENDENT: PR CI 결과(check-run `pytest`, job·단계 시간), GitHub 화면(사용자 확인)
- 사용자 진술(증거 등급이 아니다): 수동 복사 사실과 사용자가 보고한 측정값(바이트 수·SHA-256). 사용자 진술은 Claude가 복사 행위를 직접 관측했다는 증거가 아니다. 복사된 파일의 내용은 Claude의 원본·대상 동일성 검사(CLAUDE_REPORTED, 위 방법)와 C1 커밋 뒤의 blob·sha256(GIT_VERIFIABLE)으로만 보고한다. 이 Work Order는 docs/tasks/README.md §11의 증거 등급을 늘리지 않는다.
- 보고 값마다 실제 실행 주체와 확인 방법을 적는다. 작업 파일 값과 Git blob 값을 구분해 적는다.

## REQUIRED_REPORT

REQUIRED_REPORT:
- TASK_ID, GATE, WORK_ORDER_COMMIT, WORK_ORDER_SHA256
- HEAD·parent·tree, 변경 파일 집합(미추적 포함), PROTECTED diff, worktree clean, diff --check
- 그 gate에서 실행한 검사 이름과 횟수(CHECK_BUDGET 대비, pytest 0회 유지 포함)
- SETUP-A 끝: `WORKSPACE_SETUP: HANDOFF_PENDING`(실패 아님), worktree·branch·HEAD, status, 빈 계약 폴더, 사용자가 복사할 대상 경로와 복사 조건(덮어쓰기 없음, 원바이트), SETUP-B 승인 형식. 이때 WORKSPACE_SETUP_PASS는 아직 보고하지 않는다.
- SETUP-B 끝: 사용자 진술(수동 복사 사실과 사용자가 보고한 측정값, 증거 등급 아님, Claude가 복사를 관측하지 않음)과 Claude의 원본·대상 동일성·C1 검사(CLAUDE_REPORTED, 실행 명령 명시)를 구분하고, C1 SHA·parent·tree·파일 집합과 커밋된 blob·sha256(GIT_VERIFIABLE)을 보고한다.
- IMPLEMENTATION 이후: EDIT_BINDING 값과 현재 값의 일치 여부, 작업 파일 줄바꿈과 blob 줄바꿈 구분
- 도구 권한: 승인 창이 떴는지, 응답, 적용된 권한 조건, 관측 한계
- PR_CI: CI 관측 조회 횟수·경과 시간, Windows job·시험 단계 시간, D5에 따른 해석
- 증거 등급, PROPOSED_ERRATA, DEVIATIONS, ISSUES
- <GATE>_PASS = YES / NO
- READY_FOR_<NEXT_GATE> = YES / NO

## STOP_CONDITIONS

STOP_CONDITIONS:
- docs/tasks/README.md §9 전부
- 원격 main ≠ CANONICAL_BASE_SHA, 로컬에 CANONICAL_BASE 객체 없음(fetch하지 않음), SETUP-A 시작 때 TARGET_BRANCH나 TARGET_WORKTREE나 계약 폴더가 이미 있음
- CANONICAL_BASE의 ci-tests.yml blob이 87da254a9704f3804d0faa32770b5b3c1a82c62a가 아니거나 21행이 `    timeout-minutes: 30`이 아님, 그 문자열이 파일에 정확히 한 번이 아님
- 승인문의 WO_SHA256·WO_BYTES와 실제 정본 바이트 불일치, 원본·대상 동일성 불일치
- SETUP-A의 HANDOFF 확인 실패, SETUP-B의 RESUME_ENTRY 불일치(branch·worktree·HEAD 다름, staged 있음, 계약 파일 외 변경·파일, 대상 파일 없음). 예정된 HANDOFF_PENDING 대기 자체는 STOP이 아니다.
- RESUME_ENTRY, C1_CHECKS, BASELINE, T0–T3, STAGED_CHECKS, E2E 대체 확인 중 하나라도 실패
- EDIT_BINDING 불일치
- CR_INNER ≠ 0, 검사 명령 오류(grep·git grep 종료 코드 2 이상이나 표준 오류 출력). 기대한 "일치 없음"(종료 코드 1)은 오류가 아니다.
- CHECK_BUDGET 초과(CI 관측 한도 초과 포함)
- 프로젝트 요구 검사 미성공·취소·timed out·한도 안 미완료·없음·조회 불가, 새로 설정된 GitHub 필수 검사 미성공, Linux job에 기존 기록과 다른 실패 또는 실패 목록 확인 불가
- 승인문 REPO 값이 swk3169/MoneyLab가 아님
- guard deny, hook 오류, 권한 창 거절
