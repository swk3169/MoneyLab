# Work Order: TEST-CLOCK-02 — 오프라인 scanner fixture 시험의 시계 고정을 main에 반영

이 파일은 불변이다. 발행(C1) 후 수정하지 않는다. 계약 변경은 `docs/tasks/TEST-CLOCK-02/ERRATA-<NNN>.md`(ACCEPTED)로만 한다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: TEST-CLOCK-02
TASK_ID: TEST-CLOCK-02
TITLE: 7be8f4c 중 날짜·CLI 관련 3개 파일만 main에 반영해 2026-12-10 이후 실패하는 test_cli_scan_fixture_offline을 고친다
VERSION: 1.0
STATUS: ACCEPTED
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
CANONICAL_BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959
TARGET_BRANCH: codex/test-clock-02
TARGET_WORKTREE: C:/MoneyLab-test-clock-02
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: Create a merge commit
REQUIRED_CI_CHECKS: `.github/workflows/ci-tests.yml`의 job `pytest`(windows-latest, coverage, timeout 45분)
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE
SUPERSEDES_TASK: TEST-CLOCK-01 (C1 a1207242f91ab4b3e5a461c5fca33416614c0b46, IMPLEMENTATION STOP. branch codex/test-clock-01과 그 worktree는 보존하고 이 task에서 사용하지 않는다)

## GATE_SEQUENCE

GATE_SEQUENCE: DESIGN_INVESTIGATION -> CONTRACT_REVIEW -> WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> PUSH -> PR_CI -> MERGE -> POST_MERGE_AUDIT -> COMPLETE

- DESIGN_INVESTIGATION과 CONTRACT_REVIEW는 2026-12-18 채팅(TEST-CLOCK-01 사전 조사·초안 검토·결정 D1–D3, TEST-CLOCK-01 STOP 원인 분석, 이 초안 검토)으로 완료했다.

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- forward only one gate with explicit Gate Authorization (`GATE_AUTHORIZATION: TEST-CLOCK-02 <GATE> WO@<C1>`)
- rollback only to IMPLEMENTATION with explicit authorization
- after COMMIT, fixes use a new commit; never amend
- no skipping

## ABSOLUTE_RULES

ABSOLUTE_RULES: 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, 고정·사전등록 계약)을 참조한다. 복제하지 않고 바꾸지 않는다.

## GOAL

GOAL: `tests/test_redaction_and_cli.py::test_cli_scan_fixture_offline`은 scanner 시계를 고정하지 않아, fixture 시장 500001의 endDate(2026-12-10T00:00:00Z) 이후 실패한다. 커밋 7be8f4c의 시계 고정과 같은 커밋의 CLI 한 줄 출력 수정만 main에 반영해, main과 이후 PR의 CI가 이 시험 때문에 실패하지 않게 한다.

## BACKGROUND

BACKGROUND:
- SOURCE_COMMIT: 7be8f4c1c334eca7822da28b087ab51ef33fdf39 (origin/codex/guard-sanitizer-arg-01, parent dce0b864). main에 포함되지 않는다.
- 7be8f4c는 6개 파일을 바꾼다. 이 task는 그중 src/moneylab/cli.py, tests/test_redaction_and_cli.py, tests/test_econ_fwd_collection.py만 가져온다. .claude/hooks/guard.py, docs/agent_workflow.md, tests/test_agent_guard.py는 가져오지 않는다.
- 세 파일의 7be8f4c 부모 blob은 main blob과 같다(아래 DESIGN_CONTRACT.D2).
- GUARD-PATHTOKEN-01 ERRATA-001 E1·E2가 이 실패를 기존 실패로 분류했고, 해결은 별도 task라고 정했다.
- TEST-CLOCK-01은 같은 범위의 task였으나 Work Order의 TARGET_WORKTREE 줄이 사용자 홈 경로를 담아 `tests/test_repo_hygiene.py::test_no_secrets_or_personal_data_in_addable_files`에 걸렸다. Work Order는 불변이라 이 task로 다시 시작한다. 이 Work Order는 사용자 홈 경로를 담지 않는다.
- 참고 증거(CLAUDE_REPORTED, TEST-CLOCK-01, 같은 3개 blob 9ceaaabb·3d706121·6d4020d6을 dce0b864 위에 얹은 상태):
  - T1 `tests/test_redaction_and_cli.py tests/test_econ_fwd_collection.py`: 80 passed, failed 0. stdout SHA-256 0f1c0b74354886eeb3008b6deb2c51460a658378cfc49a38859c3fda2a8f2c42
  - T2 전체 pytest: 1 failed, 5133 passed, 49 skipped, 1 deselected, 3 xfailed (5381.85 s). 실패 1건은 위 Work Order 홈 경로 검사이고 test_cli_scan_fixture_offline은 통과. stdout SHA-256 97f783cfaa4b34bfc06c310b53bd85c01efcd396ff284a05f32796b9ac3605b7
  - 이 증거는 판정 근거가 아니라 참고다. 이 task의 판정은 TEST_GATES와 PR_CI다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- WORKSPACE_SETUP: origin/main = CANONICAL_BASE_SHA 재확인, `git worktree add -b codex/test-clock-02 C:/MoneyLab-test-clock-02 dce0b8645800d3b287dca7950dae8c8fd2ad9a1c`, WORK_ORDER.md 최초 생성, 그 파일만 stage, 커밋 전 HYGIENE_PRECHECK(아래), C1 커밋 1회
- HYGIENE_PRECHECK(WORKSPACE_SETUP, 읽기만): stage된 `docs/tasks/TEST-CLOCK-02/WORK_ORDER.md`를 Grep 도구로 읽어 `tests/test_repo_hygiene.py`의 SECRET_PATTERNS 9개 정규식(private key block, aws access key, github token, slack token, anthropic/openai key, jwt, assigned secret, personal email, user home path) 각각의 일치 수를 보고한다. 하나라도 1 이상이면 C1 커밋 전에 STOP한다. pytest 실행은 README §3의 WORKSPACE_SETUP 허용 변경에 없으므로 하지 않는다.
- IMPLEMENTATION: (1) TARGET_WORKTREE에 repo-root `.venv`를 만들고 `requirements-dev.txt` 고정 버전과 `pip install -e . --no-deps`로 설치(ci-tests.yml과 같은 방식) (2) `git -C C:/MoneyLab-test-clock-02 checkout 7be8f4c1c334eca7822da28b087ab51ef33fdf39 -- src/moneylab/cli.py tests/test_redaction_and_cli.py tests/test_econ_fwd_collection.py` 1회 (3) TEST_GATES 실행, ignored 경로 로그
- PRECOMMIT_AUDIT: 읽기와 감사만
- COMMIT: ALLOWED_FILES만 경로를 명시해 stage, 커밋 하나
- CLEAN_COMMIT_E2E: E2E_GATES 실행, ignored·임시 경로 출력만
- PUSH: `git push -u origin codex/test-clock-02` 1회
- PR_CI: Gate Authorization이 PR_CREATE: YES와 저장소·base·head branch·head SHA·PR 제목·본문을 명시하면 `gh pr create` 1회(README §13). 아니면 compare URL·PR 본문 제공만
- MERGE: Gate Authorization이 MERGE_EXECUTE: YES와 PR 번호·head SHA를 명시하고 README §13 사전 검증을 모두 통과하면 `gh pr merge <N> -R <repo> --merge --match-head-commit <SHA>` 1회
- POST_MERGE_AUDIT: main ref만 fetch, 구조 감사
- COMPLETE: 최종 보고

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 승인된 gate 밖의 행위
- ALLOWED_FILES 밖 tracked 변경, PROTECTED_FILES 변경
- Work Order·ERRATA 수정
- `git add .`, `git add -A`, `--no-verify`, amend, force push, reset, restore, stash, clean, rebase, cherry-pick, fetch --all, fetch --prune
- ALLOWED_ACTIONS.IMPLEMENTATION (2) 외의 `git checkout -- <path>`
- 7be8f4c 전체 적용(cherry-pick, merge), guard 3개 파일 반영
- fixture 날짜·`tests/conftest.py`의 NOW 변경, skip·xfail·deselect 추가로 실패를 피하는 것
- hooks·settings·.claude 변경 또는 guard 우회
- GUARD-PATHTOKEN-01 branch의 rebase·merge (D3)
- TEST-CLOCK-01 branch·worktree·staged 상태·로그의 변경·정리
- 다른 branch·worktree·untracked·ignored·reference 산출물 정리

## ALLOWED_FILES

ALLOWED_FILES:
- M src/moneylab/cli.py
- M tests/test_redaction_and_cli.py
- M tests/test_econ_fwd_collection.py

## PROTECTED_FILES

PROTECTED_FILES:
- docs/tasks/TEST-CLOCK-02/**
- docs/tasks/TEST-CLOCK-01/**
- .claude/**
- .github/**
- docs/agent_workflow.md
- tests/test_agent_guard.py
- tests/test_skills.py
- tests/test_repo_hygiene.py
- tests/conftest.py
- tests/fixtures/**
- CLAUDE.md
- pyproject.toml

INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅ (교집합이 있으면 INVALID, IMPLEMENTATION 진입 불가)

## DESIGN_CONTRACT

DESIGN_CONTRACT:
- D1 범위: 7be8f4c의 세 파일(cli.py, test_redaction_and_cli.py, test_econ_fwd_collection.py)을 모두 포함한다. guard 3개 파일은 제외한다.
- D2 바이트: IMPLEMENTATION 뒤 세 파일의 Git blob은 정확히 다음과 같다. 다르면 STOP.
  - src/moneylab/cli.py: 7d58904fa8bcd85c582fd1eb37993feab138c408 -> 9ceaaabbf4d35da7fd2d46470f5655a7f273336a (+2/-1)
  - tests/test_redaction_and_cli.py: 21b1ffd599c4e31229d4decfb43628b0ed11759c -> 3d706121d82126be1b73339292500b590c50bc7b (+24/-1)
  - tests/test_econ_fwd_collection.py: aa22051c14593a9beabe03720813eba2dcd58463 -> 6d4020d6b12c772034913c6ad3572cd19554246e (+17/-0)
- D3 GUARD-PATHTOKEN-01 branch는 rebase·merge하지 않는다. pull_request CI는 merge ref를 시험하므로 이 task가 main에 들어가면 그 PR의 CI에 반영된다.
- D4 시험 변경은 assert·시험 추가뿐이고 skip·xfail·deselect를 더하지 않는다.
- D5 Work Order와 이 task가 만드는 모든 tracked 파일은 사용자 홈 경로, 개인 이메일, 비밀값 형태를 담지 않는다.

## TEST_GATES

TEST_GATES:
- T1 표적: `python -m pytest -p no:cacheprovider -rA tests/test_redaction_and_cli.py tests/test_econ_fwd_collection.py`. failed 0, error 0. `test_cli_scan_fixture_offline`과 `test_output_policy_reserve_command_stays_on_one_line`은 PASSED.
- T2 확장 표적: `python -m pytest -p no:cacheprovider -rA tests/test_redaction_and_cli.py tests/test_econ_fwd_collection.py tests/test_repo_hygiene.py tests/test_skills.py`, 1회. failed 0, error 0. `test_no_secrets_or_personal_data_in_addable_files`는 PASSED. passed·skipped·xfailed 수는 기록만 한다.
- 전체 pytest는 로컬에서 실행하지 않는다. 근거는 BACKGROUND의 TEST-CLOCK-01 T2 참고 증거이고, 전체 시험 판정은 PR_CI의 REQUIRED_CI_CHECKS success로 한다.
- `git diff --check` 깨끗함, 변경 파일 집합 = ALLOWED_FILES

## E2E_GATES

E2E_GATES:
- 구현 커밋을 `git -c core.autocrlf=false archive`로 임시 경로에 풀고, 세 파일 blob이 D2 after와 같은지 확인한다.
- 그 트리에 TARGET_WORKTREE `.venv`를 가리키는 junction 1개를 만들고, `moneylab.__file__`와 `sys.path[0]`이 풀어 둔 트리의 src인지 확인한다. 아니면 STOP.
- 그 트리에서 T1과 같은 표적 시험 1회. failed 0, error 0.

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- GIT_VERIFIABLE: base·C1·구현 커밋 SHA·tree, Work Order sha256, 세 파일 blob, 커밋 파일 집합, merge parent·tree
- CLAUDE_REPORTED: HYGIENE_PRECHECK 일치 수, T1·T2·E2E 결과와 로그 sha256
- INDEPENDENT: PR CI `pytest` 결과, GitHub 화면(사용자 확인)

## REQUIRED_REPORT

REQUIRED_REPORT:
- TASK_ID, GATE, WORK_ORDER_COMMIT, WORK_ORDER_SHA256
- HEAD·parent·tree, 변경 파일 집합, PROTECTED diff, worktree clean, diff --check
- 활성 guard SHA-256(gate 전후)
- 증거 등급, PROPOSED_ERRATA, DEVIATIONS, ISSUES
- <GATE>_PASS = YES / NO
- READY_FOR_<NEXT_GATE> = YES / NO

## STOP_CONDITIONS

STOP_CONDITIONS:
- base·HEAD·tree 불일치, Work Order sha256 불일치
- HYGIENE_PRECHECK 일치 1건 이상
- ALLOWED_FILES 밖 tracked 변경, PROTECTED_FILES 변경, ALLOWED_FILES ∩ PROTECTED_FILES ≠ ∅
- ALLOWED_FILES의 A/M 표기와 base 상태 불일치, D2 blob 불일치
- guard deny, 권한 창 거절
- 테스트 실패·에러, PR CI 실패 또는 45분 초과
- 계약 모순, 상위 규칙과 충돌
- 예상하지 못한 untracked 파일
- venv 생성·설치 실패 또는 sys.executable이 TARGET_WORKTREE `.venv`가 아님
