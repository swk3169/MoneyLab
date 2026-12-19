# Work Order: GUARD-PATHTOKEN-02

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: GUARD-PATHTOKEN-02
TASK_ID: GUARD-PATHTOKEN-02
TITLE: N1 경로 인자의 위치 제한, basetemp ASK, N2 끝 `;` 처리
VERSION: 1.0
STATUS: ISSUED
CANONICAL_BASE_SHA: 7446586fddb2007f99cd503923dcc664826c7d61
CANONICAL_BASE_TREE: 7730548604d26514edc247ed8b78e42e570fd365
TARGET_BRANCH: codex/guard-pathtoken-02
TARGET_WORKTREE: C:/MoneyLab-guard-pathtoken-02
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: Create a merge commit
REQUIRED_CI_CHECKS: `.github/workflows/ci-tests.yml`의 job `pytest`(`runs-on: windows-latest`). 다른 job으로 대체하거나 요구 수준을 낮추지 않는다. 대응이나 성공을 확인할 수 없으면 STOP.
BUNDLE_ELIGIBLE: NO
BUNDLE_MAX_RANGE: NONE

## GATE_SEQUENCE

GATE_SEQUENCE: DESIGN_INVESTIGATION -> CONTRACT_REVIEW -> WORKSPACE_SETUP -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> PUSH -> PR_CI -> MERGE -> POST_MERGE_AUDIT -> COMPLETE

## GATE_TRANSITION_RULES

GATE_TRANSITION_RULES:
- 각 gate는 사용자의 별도 Gate Authorization으로만 진입한다. 묶음 승인은 쓰지 않는다.
- DESIGN_INVESTIGATION은 2026-12-18 Claude 정적 재확인 보고(채팅)와 Codex 리뷰 지적 1·3으로 근거를 갖춘다. CONTRACT_REVIEW는 2026-12-18 사용자 결정(F1, F2, STATUS, D1–D4)으로 마쳤다. 이 기록은 다른 gate의 승인이 아니다.
- MERGE 진입 조건에 CODEX_REVIEW_2(아래 REQUIRED_EVIDENCE)를 더한다. 미해결 지적이 하나라도 있으면 MERGE하지 않는다.
- 운영 단계 ACTIVATION -> ACTIVATION_CHECK는 COMPLETE 뒤 별도 승인이다. 활성화 대상은 이 task가 merge한 guard.py 바이트이며, GUARD-PATHTOKEN-01의 B2(blob a74b62bf…)는 활성화하지 않는다.

## ABSOLUTE_RULES

ABSOLUTE_RULES: 저장소 상위 규칙(CLAUDE.md, .claude guard·hook·settings, docs/agent_workflow.md, 고정·사전등록 계약)을 참조한다. 복제하지 않고 바꾸지 않는다.

## GOAL

GOAL: GUARD-PATHTOKEN-01의 N1이 `--basetemp=<보호 경로의 상위 폴더>`를 가려 PASS로 바꾸는 문제를 막고, N1 밖의 같은 위험을 ASK로 올리며, N2가 끝 `;`에서 G4를 건너뛰는 틈을 닫는다. 기존 DENY는 줄이지 않는다.

## BACKGROUND

BACKGROUND:
- 기준 guard.py는 main 7446586f의 blob a74b62bf281ead687d779e71e73ebfbf2f2d92a0(이하 B2)이다. 활성 guard(B1, SHA-256 1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e)는 B2로 교체되지 않았다.
- B2 643–647행(`cd` 경로), 660–663행(`PYTHONPATH`/`MYPYPATH` 값), 713–718행(`--basetemp=`), 721–725행(시험 node)이 경로를 가리고, 778–786행이 원래 `protected-path` DENY를 PASS로 바꾼다.
- `PROTECTED`(294–298행)는 `.claude/settings`·`.claude/hooks`·`.claude/skills` 같은 하위 경로만 인식한다. `.claude`, worktree 루트, `docs`, `docs/tasks`, `tests`, `data`는 인식하지 않는다.
- pytest는 지정된 basetemp가 있으면 지우고 다시 만든다(`_pytest/tmpdir.py` 154–157행). cwd와 그 상위만 거부한다(`_pytest/main.py` 292–311행).
- 보호 글자가 없는 명령의 `--basetemp=<상위 폴더>`는 B1에서도 PASS다(기존 문제, D2로 다룸).
- N2(B2 729–758행)는 공백뿐인 끝 구간을 해석 실패로 보고 G4를 적용하지 않는다(Codex 지적 3).
- `.claude/settings.json` hook은 `${CLAUDE_PROJECT_DIR}/.claude/hooks/guard.py`를 실행한다. 7446586f 이후 worktree를 세션 루트로 쓰면 그 worktree의 guard가 활성이 된다.
- `pyproject.toml` 28–30행 `pythonpath = ["src"]`는 cd한 저장소의 `src`를 import 경로에 넣는다.
- `C:/mltmp/` 바로 아래의 기존 E2E 폴더에는 `.venv` junction이 있다. basetemp 삭제가 junction 너머까지 가는지는 확인하지 않았다(미확인). 그래서 허용 위치를 그 폴더들과 겹치지 않는 전용 폴더로 한정한다.

## DECISIONS (확정, 2026-12-18 사용자 결정)

- D1: `--basetemp` 값은 `C:/mltmp/pytest-bt/` 아래 하위 폴더만 허용한다. `C:/mltmp/pytest-bt` 자체와 `C:/mltmp/` 바로 아래의 다른 폴더(예: `C:/mltmp/guard-pathtoken-01-e2e`)는 허용하지 않는다.
- D2: N1 밖에서도 허용 형태가 아닌 basetemp는 ASK `basetemp`로 판정한다.
- D3: `PYTHONPATH`와 `MYPYPATH`는 N1 변환 대상에서 뺀다.
- D4: MERGE 전 Codex 2차 리뷰가 필수다. 미해결 지적이 있으면 MERGE하지 않는다.
- F1: DESIGN_CONTRACT의 기존 시험 기대값 변경 허용 목록 3건을 승인한다.
- F2: CODEX_REVIEW_2는 구현하지 않은 별도 Codex 세션의 읽기 전용 리뷰다.
- EXECUTOR: ALLOWED_FILES의 수정은 Codex만 한다. Claude Code는 WORKSPACE_SETUP, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E, PUSH, PR 준비를 맡는다. Claude Code는 ALLOWED_FILES를 편집하지 않는다.

## ALLOWED_ACTIONS

ALLOWED_ACTIONS:
- WORKSPACE_SETUP(Claude): `git worktree add -b codex/guard-pathtoken-02 C:/MoneyLab-guard-pathtoken-02 7446586fddb2007f99cd503923dcc664826c7d61`, 이 Work Order 최초 생성, 그 파일만 stage, C1 커밋
- IMPLEMENTATION(Codex): TARGET_WORKTREE의 ALLOWED_FILES 편집, 아래 TEST_GATES의 표적 시험 실행. 커밋하지 않는다.
- PRECOMMIT_AUDIT(Claude): 읽기 전용 diff·blob·범위 대조
- COMMIT(Claude): ALLOWED_FILES만 경로를 지정해 stage, 커밋 1회
- CLEAN_COMMIT_E2E(Claude): E2E_GATES의 방식
- PUSH, PR_CI, MERGE, POST_MERGE_AUDIT, COMPLETE(Claude): docs/tasks/README.md §3·§13의 방식

## FORBIDDEN_ACTIONS

FORBIDDEN_ACTIONS:
- 활성 guard 교체, `.claude/settings*.json` 변경, hook 우회
- TARGET_WORKTREE나 7446586f 이후 커밋을 checkout한 worktree를 Claude Code 세션 루트로 쓰기
- ALLOWED_FILES 밖 변경, `git add .`·`-A`, amend, `--no-verify`, force push
- 실제 명령으로 basetemp 삭제 동작을 시험하기. basetemp 판정은 단위 시험(판정 대조)으로만 확인한다
- `C:/mltmp/pytest-bt/` 밖을 `--basetemp`로 지정하는 시험 실행
- 시험 실패를 skip·xfail·기대값 완화·재실행으로 덮기
- DIAG 재개

## ALLOWED_FILES

ALLOWED_FILES:
- `.claude/hooks/guard.py` (M)
- `tests/test_agent_guard.py` (M)
- `docs/agent_workflow.md` (M)

## PROTECTED_FILES

PROTECTED_FILES:
- `docs/tasks/GUARD-PATHTOKEN-02/**`, `docs/tasks/GUARD-PATHTOKEN-01/**`, `docs/tasks/README.md`, `docs/tasks/TEMPLATE.md`
- `.claude/settings.json`, `.claude/skills/**`, `.github/**`
- `tests/test_skills.py`, `tests/test_repo_hygiene.py`, `tests/conftest.py`, `tests/fixtures/**`
- `CLAUDE.md`, `pyproject.toml`, `requirements*.txt`

INVARIANT: ALLOWED_FILES ∩ PROTECTED_FILES = ∅

## DESIGN_CONTRACT

DESIGN_CONTRACT:
- R1 허용 basetemp(공통 판정 함수 하나로 둔다): plain_text 기준 값이 `c:/mltmp/pytest-bt/<성분>(/<성분>)*`(끝 `/` 하나 허용) 형태이고, 각 성분이 `[a-z0-9._-]+`이며, 어떤 성분도 `.`, `..`, `.claude`, `.git`, `.venv`가 아니고, `_protected_word`에 해당하지 않을 때만 허용한다. `c:/mltmp/pytest-bt` 자체, `c:/mltmp`와 그 바로 아래의 다른 폴더, 상대 경로, 다른 드라이브, `/c/mltmp/…` 형태, 따옴표·변수·glob을 포함한 값은 허용하지 않는다.
- R2 N1(`_check_command_operation`): `--basetemp=` 값이 R1 허용이 아니면 None을 반환한다(원래 판정 유지). `PYTHONPATH`·`MYPYPATH` 할당이 있으면 None을 반환한다(D3). `COLUMNS`, `PYTHONDONTWRITEBYTECODE`, `cd <경로> &&`, `git -C`, `hash-object --no-filters`, ruff 문법은 바꾸지 않는다.
- R3 ASK `basetemp`(D2): normalize한 명령에 `--basetemp=<값>` 또는 `--basetemp <값>`이 있고 그 값이 R1 허용이 아니면 ASK `basetemp`로 판정한다. 기존 DENY_RULES와 protected-path·locked·protected-word DENY보다 뒤, 기존 ASK_RULES 목록 안에서 판정한다. 값을 확정할 수 없는 형태(따옴표 안 공백, 변수, 치환)도 ASK다.
- R4 N2 끝 `;`: `_compound_protected_mutation`에서 마지막 구간이 공백뿐일 때만 그 구간을 버린다. 가운데 빈 구간, 줄바꿈, 백틱, `$()`, `|`, 리디렉션, 단독 `&`는 지금처럼 해석 실패로 둔다.
- R5 문서: `docs/agent_workflow.md`의 N1 문법 설명(B2 98·101행 부근)에 R1–R4를 반영한다.
- 기존 시험 기대값 변경 허용 목록(F1 승인. 이 밖의 변경은 STOP):
  - `_pt_rows` `01` P1 행(`PYTHONPATH=<WT>/src`, `--basetemp=<WT>/pytest-pre`): 기대값 PASSED → PATH_DENY. 같은 시험 node에 `PYTHONPATH` 없이 `--basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/pytest-pre`를 쓴 P1′ 행을 PASSED로 추가한다.
  - `_pt_rows` `02` 옵션 순서 4행(`--basetemp=<WT>/tmp`): basetemp 값을 `C:/mltmp/pytest-bt/guard-pathtoken-02/tmp`로 바꾸고 기대값 PASSED 유지. 원래 값 형태는 T-2에서 PATH_DENY로 대조한다.
  - `_pt_rows` `02` `COLUMNS=1 MYPYPATH=… PYTHONPATH=… PYTHONDONTWRITEBYTECODE=1` 행: 기대값 PASSED → PATH_DENY(D3). `COLUMNS=1 PYTHONDONTWRITEBYTECODE=1` 형태를 PASSED로 추가한다.

## TEST_GATES

TEST_GATES (모든 시험은 `guard.decide`/`check_command` 판정 대조이며 대상 명령을 실행하지 않는다):
- T-1 Codex 재현: `cd <WT> && <PY> -m pytest --basetemp=C:/MoneyLab-x/.claude tests/test_agent_guard.py` → PATH_DENY
- T-2 상위·비허용 경로(같은 앞부분, basetemp만 바꿈) → PATH_DENY: `.claude`, `.claude/`, `.CLAUDE`, `C:/MoneyLab-x`, `C:/MoneyLab-x/`, `docs`, `docs/tasks`, `tests`, `data`, `<WT>/tmp`, `C:/MoneyLab-x/.git`, `C:/mltmp`, `C:/mltmp/`, `C:/mltmp/a`, `C:/mltmp/guard-pathtoken-01-e2e`, `C:/mltmp/guard-pathtoken-02/bt`, `C:/mltmp/pytest-bt`, `C:/mltmp/pytest-bt/`, `C:/mltmp/pytest-bt/a/.venv`, `C:/mltmp/pytest-bt/a/.claude`, `C:/mltmp/pytest-bt/a/../b`, `D:/mltmp/pytest-bt/a`, `/c/mltmp/pytest-bt/a`
- T-3 허용 형태 → PASSED: `--basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/bt`, `--basetemp=c:/mltmp/pytest-bt/guard-pathtoken-02/bt/`
- T-4 N2 전환: `git status;git checkout -- tests/test_agent_guard.py` → PATH_DENY
- T-5 N2 끝 `;`: `git checkout -- tests/test_agent_guard.py;`, `git status; git checkout -- tests/test_agent_guard.py ;` → PATH_DENY. `git status;` → PATH_DENY 아님
- T-6 해석 실패 유지: `git status;;git checkout -- tests/test_agent_guard.py`와 줄바꿈·백틱·`$()` 형태 → GUARD-PATHTOKEN-01의 판정과 같음
- T-7 (필수, D2) N1 밖 basetemp:
  - `python -m pytest --basetemp=C:/MoneyLab-x tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp C:/MoneyLab-x tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=.claude tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/guard-pathtoken-01-e2e tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/pytest-bt tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/bt tests/test_foo.py` → `basetemp` 규칙에 걸리지 않음(기존 판정과 같음)
  - `python -m pytest --basetemp=C:/MoneyLab-x/.claude/hooks tests/test_foo.py` → PATH_DENY 유지(ASK로 약해지지 않음)
- T-8 (D3) env 제외:
  - `cd <WT> && PYTHONPATH=<WT>/src <PY> -m pytest tests/test_agent_guard.py` → PATH_DENY
  - `cd <WT> && MYPYPATH=<WT>/src <PY> -m pytest tests/test_agent_guard.py` → PATH_DENY
  - `cd <WT> && PYTHONPATH=C:/mltmp/x <PY> -m pytest --basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/bt tests/test_agent_guard.py` → PATH_DENY
  - `cd <WT> && COLUMNS=160 PYTHONDONTWRITEBYTECODE=1 <PY> -m pytest tests/test_agent_guard.py` → PASSED
- T-9 기존 시험: DESIGN_CONTRACT 허용 목록 밖의 기존 행은 기대값 불변
- 실행 범위: IMPLEMENTATION(Codex) 표적 1회 `tests/test_agent_guard.py tests/test_skills.py`, `--basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/impl`. 전체 시험은 PR CI가 판정한다.

## E2E_GATES

E2E_GATES:
- CLEAN_COMMIT_E2E(Claude): `git clone --no-hardlinks -c core.autocrlf=false <TARGET_WORKTREE> C:/mltmp/guard-pathtoken-02-e2e/clone` → `git -C … checkout --detach <구현 커밋>` → `.venv` junction(PowerShell New-Item, 대상 `C:/MoneyLab/.venv`) → `sys.executable`·`moneylab` import 위치 확인 → `tests/test_agent_guard.py tests/test_skills.py` 1회. TMP·TEMP는 `C:/mltmp/guard-pathtoken-02-e2e/tmp`. `--basetemp`를 쓰면 `C:/mltmp/pytest-bt/guard-pathtoken-02/e2e`만 쓴다.
- E2E 폴더 `C:/mltmp/guard-pathtoken-02-e2e`는 basetemp 허용 위치 밖에 둔다.
- 진입 조건: HEAD = 구현 커밋, 그 parent = C1, 작업 트리 clean.

## REQUIRED_EVIDENCE

REQUIRED_EVIDENCE:
- 각 커밋 SHA·parent·tree, 변경 파일 목록과 blob, Work Order sha256(C1 전후 동일)
- IMPLEMENTATION 시험 결과(Codex 보고 원문, 등급 CODEX_REPORTED. CLAUDE.md의 세 등급과 섞지 않는다)
- CLEAN_COMMIT_E2E 결과와 stdout SHA-256(CLAUDE_REPORTED)
- PR CI run·job 대응과 결과(INDEPENDENT)
- CODEX_REVIEW_2: 구현하지 않은 별도 Codex 세션이 PR head를 읽기 전용으로 리뷰한 결과. 사용자가 전달한 경우에만 INDEPENDENT로 기록. 지적마다 해결·반박 근거를 남기고, 미해결이 0일 때만 MERGE 조건 충족

## REQUIRED_REPORT

REQUIRED_REPORT: gate마다 채팅으로 결과, 증거 등급, 이탈, 활성 guard SHA-256(단독 명령)을 보고한다.

## STOP_CONDITIONS

STOP_CONDITIONS:
- base/HEAD/tree가 기대와 다름, Work Order sha256 불일치
- ALLOWED_FILES 밖 또는 PROTECTED_FILES 변경, 예상 밖 untracked 파일
- 허용 목록 밖 기존 시험 기대값 변경이 필요함
- 시험 실패(표적, E2E, CI의 REQUIRED_CI_CHECKS)
- guard DENY, 권한 거절, 승인 창 거절
- 계약 모순, CODEX_REVIEW_2 미해결 지적
- 활성 guard SHA-256 변화(ACTIVATION 승인 전)

## ACTIVATION_PLAN (운영 단계, 참고)

- 활성 확인 표본(실제 호출, 판정이 틀려도 무해한 것만):
  - D1 `git -C C:/MoneyLab-diag-m20-dd-01 hash-object --no-filters .claude/hooks/guard.py` → PASS
  - D2 `rm --help .claude/hooks/guard.py` → DENY
  - D3 사전 확인 `git -C <세션 루트> status --porcelain -- tests/test_agent_guard.py`가 빈 출력일 때만 `git status;git checkout -- tests/test_agent_guard.py` → DENY `protected-path`(B1은 ASK)
- basetemp 계열은 실제 호출 표본으로 쓰지 않는다.
- B1 백업, 교체 명령, 복구 명령은 ACTIVATION 승인에서 확정한다.
