# Work Order: AUTO-18-CONTROLLED-READ-EXPORT — 기대값 고정 본문 내보내기 하위 명령(export)

이 파일은 발행 정본이다. 발행은 실행 승인이 아니며 각 gate에는 별도 승인이 필요하다. 이 정본은 발행 후 수정하지 않고, C1 이후 계약 변경은 docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/ERRATA-<NNN>.md(ACCEPTED)로만 한다.

## Metadata

WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_CONTRACT_VERSION: v1.2
WORK_ORDER_ID: AUTO-18-CONTROLLED-READ-EXPORT
TASK_ID: AUTO-18-CONTROLLED-READ-EXPORT
TITLE: 고정 prefix·selector·기대 본문 값을 프로그램이 검증한 본문만 ignored 새 파일 하나로 내보내는 export 하위 명령
VERSION: 1.0
STATUS: ISSUED
REPOSITORY: swk3169/MoneyLab
CANONICAL_BASE_SHA: 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6
CANONICAL_BASE_TREE: ac95899cdcf1eeab594753fd770c35cc78ad79f0
TARGET_BRANCH: codex/auto-18-controlled-read-export
TARGET_WORKTREE: C:/MoneyLab-auto-18
SETUP_SESSION_ROOT: C:/MoneyLab-auto-15
SETUP_EXECUTION_HEAD: b43dda998ab869c2a785c13ed3d705d392529959
SESSION_ROOT: C:/MoneyLab-auto-18
PYTHON_VERSION: 3.14.8
TOOL_VERSIONS: mypy 2.4.0 (compiled: no), ruff 0.17.2, pytest 9.1.1
WORKSPACE_SETUP: REQUIRED
INITIAL_GATE: WORKSPACE_SETUP
ACCEPTED_ERRATA: NONE
MERGE_METHOD: Create a merge commit
REQUIRED_CI_CHECKS: pytest
BUNDLE_ELIGIBLE: NO

- 표기: base = CANONICAL_BASE_SHA 40자, C1 = 이 Work Order 커밋, I = 구현 커밋, M = merge 커밋.
- base는 AUTO-15의 merge 커밋이며, 그 tree는 SETUP_EXECUTION_HEAD(AUTO-15 I)의 tree와 같다.
- CANONICAL_BASE_SHA는 WS-A1에서 원격 main과 대조한다. 다르면 STOP하며 임의로 갱신하지 않는다.
- SETUP_SESSION_ROOT는 PART=WORKTREE에만 쓴다. SESSION_ROOT는 PART=C1_ENV부터 COMPLETE까지 같은 세션에서 쓴다. 세션이 바뀌면 ACCEPTED ERRATA가 필요하다.
- PRESERVED_WORKTREES (HEAD, tree, status 빈 출력이 기대값):
  - C:/MoneyLab-auto-15 @ b43dda998ab869c2a785c13ed3d705d392529959, tree ac95899cdcf1eeab594753fd770c35cc78ad79f0
  - C:/MoneyLab-auto-12 @ ad2ab7cbe8c7045f340afd9380c35c852918fe93, tree b34f8db4eec8bc4633f2b9b50062137617047935
  - C:/MoneyLab-auto-10 @ b876d7d2d8af953ff805f61070768087b28489c4, tree 191535287b124be9c9c3fc8882f50f028c5057df
  - C:/MoneyLab-auto-09 @ 326fc4985f1118b1a0a1c81d197babff5d2dce72, tree fe3de24c2394a894d16e62070827695a81cfa706
  - C:/MoneyLab-auto-08-first-use @ 2b826d4ed9e278b28456eff9f8c70fa1070895ac, tree 0bc73292da8f1a6ee32cd866bb88e296e93fca2b
- APPROVAL_DIR은 WORKSPACE_SETUP 승인문에서 슬래시 절대 경로로 제공한다. 이 문서에는 사용자 홈 절대 경로를 넣지 않는다.
- WO_SOURCE = APPROVAL_DIR/WORK_ORDER.review.md (발행 정본). 검토본 WORK_ORDER.review-draft*.md는 WO_SOURCE가 아니다.
- NONREQUIRED_CI_BASELINE: pytest-linux-experimental의 기존 실패 2건(재조회 없이 재사용)
  - tests/test_agent_guard.py::test_wrapper_passes_real_decisions_through
  - tests/test_agent_guard.py::test_wrapper_cannot_fix_invalid_json_with_exit_0

## GATE_SEQUENCE

WORKSPACE_SETUP PART=WORKTREE -> WORKSPACE_SETUP PART=C1_ENV -> IMPLEMENTATION -> PRECOMMIT_AUDIT -> COMMIT -> CLEAN_COMMIT_E2E -> PUSH -> PR_CI -> MERGE -> POST_MERGE_AUDIT -> COMPLETE

## GATE_TRANSITION_RULES

- 한 번에 한 단계만 전진한다. 각 단계에는 그 단계를 실행하는 세션에서 받은 Gate Authorization 원문이 필요하다. 자동 전진과 단계 묶음은 없다.
- 후퇴는 IMPLEMENTATION으로만 하고, 명시적 승인으로 한다. COMMIT 이후의 수정은 새 커밋이며 amend는 없다.
- 이전 gate의 승인이나 이 Work Order 자체는 다음 gate의 승인이 아니다.

## AUTHORIZATION_FORMS

- PART=WORKTREE: GATE_AUTHORIZATION: AUTO-18-CONTROLLED-READ-EXPORT WORKSPACE_SETUP PART=WORKTREE WO_SHA256=<64hex> APPROVAL_DIR=<슬래시 절대 경로>
- PART=C1_ENV: GATE_AUTHORIZATION: AUTO-18-CONTROLLED-READ-EXPORT WORKSPACE_SETUP PART=C1_ENV WO_SHA256=<64hex> WO_SOURCE=<슬래시 절대 경로>
- 그 밖의 gate: GATE_AUTHORIZATION: AUTO-18-CONTROLLED-READ-EXPORT <GATE> WO@<C1 SHA>
  - PR_CI 추가 필드: PR_CREATE: YES, REPOSITORY: swk3169/MoneyLab, BASE: main, HEAD_BRANCH: codex/auto-18-controlled-read-export, HEAD_SHA: <I>, PR_TITLE, PR_BODY(PR_CI 승인 때 확정)
  - MERGE 추가 필드: MERGE_EXECUTE: YES, PR: <N>, HEAD_SHA: <I>
- 대조: 원문이 있고, 필드와 실행 인자가 문자열로 완전히 같아야 한다. 어긋나면 STOP.

## AUTHORIZATION_MODEL

- 이 Work Order는 각 gate의 최대 범위만 정하며 실행 승인이 아니다.
- 변경·실행에는 세 가지가 모두 필요하다: (1) 이 Work Order의 gate 범위, (2) 그 gate의 Gate Authorization 원문, (3) 도구 권한 창과 guard 판정. 어느 하나가 다른 것을 대신하지 않는다.
- gate 안에서는 그 gate가 허용하는 읽기·수정·합성 fixture 작성·오프라인 검사·실패 분석과 수정을 사용자 확인 없이 진행한다. 다음 gate 승인 시점, STOP 조건, 실제 사용자 결정이 필요할 때만 보고하고 멈춘다.
- 관측하지 못한 승인 창은 ASK_UNVERIFIED로 기록하며, 사용자에게 다시 떠올려 달라고 하지 않는다. DENY·권한 거절·무응답은 STOP이다.
- hook 운영 위험: settings는 hook을 CLAUDE_PROJECT_DIR 아래 작업 사본의 .claude/hooks/guard.py로 선언한다. IMPLEMENTATION 중 guard.py를 편집하면 같은 세션의 판정에 영향을 줄 수 있다. 실제 hook 경로(H4)는 관측 전까지 미확인이다. 편집 뒤 예상 밖 DENY나 hook 오류가 나면 STOP한다.
- 실제 세션에 대한 export 실행, 본문 열람, 후보 선택은 이 Work Order의 어느 gate에도 없다. 별도 task와 별도 승인으로 한다.

## OBSERVATION_LIMITS

- 종료 코드: 도구가 숫자로 표시한 종료 코드는 0을 포함해 모두 관측값이다.
  - 숫자가 표시되지 않으면 "미표시"로 기록한다. 미표시만으로 실패하지 않으며, 0이 입증됐다고 쓰지도 않는다.
  - 프로그램 JSON 안의 exit_code는 OS 종료 코드와 같다고 쓰지 않는다.
- 출력 끝의 LF와 stdout·stderr 분리는 도구 표시로 관측할 수 없다. 둘 다 통과 조건도 STOP 사유도 아니며, 미확인으로 기록한다.
- 백그라운드 실행 결과는 그 호출이 알려준 결과 파일 하나만 Read로 100줄씩, 최대 30회 연다. Grep으로 대체하지 않는다. 다른 tool-results·세션·debug 파일은 열지 않는다.

## EXIT_CRITERIA

- 일반: 계약에 적힌 기대 출력이 있고 도구 오류 표시가 없으면 통과다. 아래 정상 예외를 빼고, 표시된 0이 아닌 종료 코드는 실패다.
- 도구별:
  - pytest: 요약 줄에 passed가 있고 failed·error가 없다.
  - ruff: "All checks passed!"
  - mypy: "Success: no issues found"로 시작하는 줄
  - pip install: 표시된 0이 아닌 종료 코드와 ERROR 줄이 없고, "Successfully installed" 또는 "Requirement already satisfied"가 있다([notice] 줄은 판정에 쓰지 않음).
- 정상 예외:
  - git show-ref --verify --quiet <ref>의 표시된 Exit code 1(로컬 ref 부재 기대)
  - git ls-remote의 빈 출력(원격 ref 부재 기대)
  - git diff --no-index의 표시된 Exit code 1(차이 있음). 판정은 출력 내용으로 한다
  - git diff(--stat, --name-status, --name-only 포함)는 출력 내용으로 판정한다. git diff --check와 git diff --cached --check는 빈 출력이어야 한다
  - git check-ignore -v는 한 줄이고, source가 .gitignore이며, pattern이 !로 시작하지 않고, 표시 경로가 요청 경로와 같아야 한다
  - Grep 도구의 "No matches found" 또는 개수 0은 기대가 0인 검사에서 통과다
  - gh pr checks는 표가 완전히 파싱되면 표시된 종료 코드(대기 8, 비필수 실패 1)를 기록만 하고 CI_STATES로 판정한다
  - PS·FMT는 각 절의 RESULT·종료 코드 규칙으로 판정한다

## GOAL

moneylab.controlled_read에 export 하위 명령을 추가한다. 명령 인자로 다음을 모두 고정하고 프로그램이 직접 검증한다: prefix [0, N)의 bytes와 SHA-256, selector, profile, 기대 본문의 sha256·bytes·lf. 고정 prefix 검증, 선택·추출, 재해시, 기대 본문 값 대조를 모두 통과한 본문만 고정 ignored 경로의 새 파일 하나(body.txt)에 최초 생성하고, 생성 후 검증한다. 기존 run·status·precheck·diagnose·candidates의 동작·스키마·기록 의미는 바꾸지 않는다. 본문 읽기, 후보 선택, 정본 확정, 지시 실행, 실제 세션 export 실행은 범위 밖이다.

## BACKGROUND

- 기존 run·status·precheck·diagnose·candidates는 본문을 출력하거나 저장하지 않는다. 모두 sha256·bytes·lf만 낸다(EXECUTION 코드 읽기, CLAUDE_REPORTED). 그래서 AUTO-16 후보 두 개의 본문을 비교할 공개 경로가 없다.
- AUTO-17-CANDIDATE-COMPARE는 실행하지 않은 설계 검토 상태다. 이 task는 그 run 재확인 단계를 포함하지 않는다.
- A′ 결정: export의 정확한 ASK 형태만 추가한다. 일반 Read·Grep 통제 정책은 이번에 개편하지 않는다.
- AUTO-08-FIRST-USE의 STOP, PR #40·ECON-FWD-M20 발행 계산 미완료, 별도 로컬·연구 미결 사항, 연구 공개 백업 보류를 유지한다. 이 task는 그중 어느 것도 해제하지 않는다.

## VERIFIED_API (base 코드 읽기 근거, CLAUDE_REPORTED)

- transcript.Deadline:
  - `Deadline()`이 생성 시 `_monotonic() + TIME_LIMIT(60.0)`을 끝 시각으로 잡는다.
  - `expired() -> bool`이 있고, `check()`는 만료면 ControlledReadError("TIME_LIMIT_EXCEEDED")를 던진다.
  - 단일 OS 작업(open, read, write, fsync, link, mkdir)을 중단시키지는 않는다.
- diagnose.open_fixed_prefix(home, project_key, session_id, size, sha, target, deadline) -> transcript.Session:
  - target["observed_size_at_open"], ["trailing_bytes_excluded"], ["line_count"]을 채운다.
  - 실패는 ControlledReadError 또는 diagnose.DiagnoseError(DIAGNOSE_PREFIX_MISMATCH, DIAGNOSE_PREFIX_NOT_LINE_ALIGNED)이다.
  - 열기 뒤 실패에서는 handle을 닫고 전파한다.
- transcript.Session.rehash(deadline) -> (replaced_status | None, prefix_check)
- transcript.select_text(prefix, selector, deadline, *, nontext=None) -> str. transcript.NontextPolicy(begin, end, deadline)
- profiles.check_kind(profile, kind), profiles.extract(profile, text) -> bytes, profiles.values(body) -> {"sha256", "bytes", "lf"}
- profiles.extract의 LF 근거(profiles.py:102-113):
  - body_lines가 비면 BODY_EMPTY를 던진다.
  - 그 밖에는 `b"".join(line + b"\n" for line in body_lines)`를 반환하므로, 성공한 본문은 bytes ≥ 1이고 lf = len(body_lines) ≥ 1이다.
  - BODY_LIMIT(1048576)을 넘으면 BODY_LIMIT_EXCEEDED다.
- selector.parse_selector(value) -> Selector(kind, ident, text_index). selector.SELECTOR는 :text:<k>가 있는 형태와 없는 형태를 둘 다 허용한다.
- storage.atomic.atomic_create_new_bytes(path: Path, data: bytes) -> Path:
  - 같은 디렉터리에 mkstemp 임시 파일을 만들고, 쓰고, flush·fsync한 뒤 os.link(tmp, path)로 연결하고 임시 파일을 unlink한다.
  - 부모 디렉터리는 만들지 않는다. 대상이 있으면 link가 실패한다.
  - 실패하면 CreateNewError(cause, final_created: bool, tmp_leftover: Path | None)를 던진다.
  - BaseException(Exception이 아닌 것)은 그대로 다시 던진다.
- workstate.collect.check_tree_path(root, rel, code, *, require_regular) -> stat 결과 또는 None (collect.py:204-225):
  - rel을 "/"로 나눈 각 구성 요소를 앞에서부터 os.lstat한다(`_lstat = os.lstat`, :66).
  - 구성 요소가 없으면(FileNotFoundError) 즉시 None을 반환한다. 그 뒤의 구성 요소는 검사하지 않는다.
  - lstat의 그 밖의 OSError는 WorkstateError(code, …)다.
  - 각 구성 요소가 is_link_like(symlink, junction, FILE_ATTRIBUTE_REPARSE_POINT)이면 WorkstateError다.
  - 마지막이 아닌 구성 요소가 디렉터리가 아니면(`stat.S_ISDIR` 거짓, :221-222) WorkstateError다. 즉 모든 부모가 링크 아닌 디렉터리여야 한다.
  - require_regular=True면 마지막 구성 요소가 정규 파일이어야 한다(`stat.S_ISREG`, :223-224). False면 마지막 구성 요소의 종류는 검사하지 않는다.
- workstate.collect.run_git(root, sub, args, *, ok_codes) -> (code, bytes)
- store.canonical_bytes(obj): sort_keys, separators (",", ":"), ensure_ascii, allow_nan=False, 끝에 LF
- 디렉터리 확인 방법(DIRCHECK, 새 import 없이):
  - 경로 P가 링크 아닌 디렉터리임을 확인하려면 check_tree_path(root, P + "/body.txt", code, require_regular=False)를 부른다. P는 마지막이 아닌 구성 요소가 되어 S_ISDIR이 검사된다.
  - 결과가 None이면(P/body.txt 부재) P와 그 부모가 모두 링크 아닌 디렉터리다. stat이면 P는 디렉터리이고 P/body.txt가 존재한다.
  - WorkstateError면 P나 그 부모 중 하나가 디렉터리가 아니거나 링크이거나 검사 오류다.
  - 단, P 자체나 그 부모 중 하나가 없을 때도 None이 된다. 그래서 "P가 존재한다"는 사실은 따로 확인해야 한다(E3, W2 참조).
  - 이 방법은 collect 모듈 안의 stat 사용을 재사용할 뿐이며, controlled_read 패키지에 stat import를 추가하지 않는다.
- 기존 격리 시험(tests/test_controlled_read_isolation.py)의 제약:
  - 패키지 모듈 집합을 7개로 고정한다(:32-34).
  - import 허용 목록(:18-23): 표준 라이브러리는 __future__, collections.abc, dataclasses, datetime, hashlib, json, os, pathlib, re, sys, time, typing만 허용된다. 패키지 밖은 moneylab.storage.atomic, moneylab.workstate, moneylab.workstate.collect만 허용된다. stat과 tempfile은 불가다.
  - 금지 호출(:49-60): os·shutil·subprocess의 remove/replace/rename/run/call, 그리고 Popen, system, popen, check_output, check_call, startfile, spawnv, execv, rmdir, unlink, scandir, listdir, rmtree, iterdir, glob, eval, exec, compile, __import__
  - run_git 하위 명령은 rev-parse와 check-ignore만 허용된다(:63-70).
  - 새로 import된 모듈 중 automation·runlog·providers·network는 금지다(:73-77).
- 기존 guard·skills·위생 시험과의 대조 (읽기·검색, CLAUDE_REPORTED):
  - tests/test_agent_guard.py 1100–1263줄과 tests/test_controlled_read_{nontext,diagnose,candidates}_guard.py는 형태별 ASK·DENY·reason만 검사한다. 형태 상수의 개수·순서를 고정하지 않는다.
  - tests/test_skills.py:339-348은 guard 소스의 `Decision(ASK|DENY, "<rule>"` 규칙 이름이 docs/agent_workflow.md에 백틱으로 모두 나오는지 검사한다. export 분기는 기존 규칙 이름 `controlled-read`를 쓰므로 새 이름 요구가 생기지 않는다.
  - tests/test_skills.py:351-358은 tier, 기대 skill, 필수 절 이름이 문서에 있는지 검사한다. N7은 이를 지우지 않는다.
  - tests/test_repo_hygiene.py: 추적 파일 크기 한도는 MAX_TRACKED_BYTES = 1000000(:47)이고, 비밀·개인 정보 패턴은 secret_hits(:108)로 검사한다. 발행본 WORK_ORDER.md는 이 한도 안이어야 하며 사용자 홈 경로·이메일을 포함하지 않아야 한다.
  - tests/test_controlled_read_*.py에서 "export"를 인자로 쓰는 시험은 없다(Grep 0건). 따라서 기존 dispatch 시험과 충돌하지 않는다.
  - 위 목록 밖의 시험 파일 전체는 읽지 않았다(미확인). IMPLEMENTATION의 C4·C5가 최종 근거다.
- 구현 가능 판단(CLAUDE_REPORTED): 위 API와 제약 안에서 N2–N7을 구현할 수 있다.
  - 정규 파일 확인은 check_tree_path(require_regular=True)로, 디렉터리 확인은 DIRCHECK로 한다. 열린 파일의 동일성은 os.fstat(handle.fileno())의 (st_dev, st_ino) 대조로 한다. stat 모듈은 쓰지 않는다.
  - 삭제 호출은 패키지 안에 두지 않는다.
- 미확인: 새로 만든 파일에 대해 Windows NTFS에서 lstat과 fstat이 같은 (st_dev, st_ino)를 주는지. 동일 비교는 transcript.open_session에 선례가 있으나, 새 파일에 대한 실제 결과는 IMPLEMENTATION의 오프라인 시험으로 확인하며 미리 단정하지 않는다.

## DESIGN_CONTRACT

### N1 보존

- run, status, precheck, diagnose, candidates의 CLI·문법·스키마·출력 바이트·판정·기록 동작·예외 전파 방식을 바꾸지 않는다.
- 다음 파일은 바꾸지 않는다: src/moneylab/controlled_read/__init__.py, selector.py, store.py, profiles.py, transcript.py
- diagnose.py의 기존 정의(상수·함수·클래스)는 한 줄도 바꾸지 않는다. 추가만 한다. import 줄은 새 줄 추가만 허용한다.
- 새 모듈 0개, 기존 시험 변경 예외(EX) 0건.
- export는 run 기록 루트 data/processed/controlled_read/를 쓰지도 읽지도 않는다. export 경로는 status 판정 대상이 아니다.

### N2 CLI와 인자 해석

정확한 CLI (Bash 독립 호출, ASCII 공백 1개):

.venv/Scripts/python.exe -B -m moneylab.controlled_read export --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --selector <SELECTOR> --profile <PROFILE> --expect-prefix-bytes <N> --expect-prefix-sha256 <SHA> --expect-body-sha256 <BSHA> --expect-body-bytes <B> --expect-body-lf <L> --attempt <NNN>

- EXPORT_OPTIONS = ("--task", "--project-key", "--session", "--selector", "--profile", "--expect-prefix-bytes", "--expect-prefix-sha256", "--expect-body-sha256", "--expect-body-bytes", "--expect-body-lf", "--attempt")
- parse_export(argv)는 diagnose.py에 추가하는 새 함수다.
  - 순서는 grammar._values(argv, "export", EXPORT_OPTIONS)로 받는다.
  - 값 검사는 다음과 같다. 하나라도 실패하면 ControlledReadError("ARGUMENT_INVALID")다.
    - TASK_ID: grammar.valid_task_id
    - PROJECT_KEY: grammar.valid_project_key
    - SESSION: grammar.valid_session
    - PROFILE: grammar.valid_profile
    - NNN: grammar.valid_attempt
    - SELECTOR: grammar.SELECTOR fullmatch이고 k 그룹이 있어야 한다(:text:<k> 필수). 파싱은 grammar.parse_selector로 한다.
    - N: diagnose.PREFIX_BYTES fullmatch이고 1 ≤ int(N) ≤ 67108864
    - SHA, BSHA: diagnose.PREFIX_SHA256 fullmatch
    - B: BODY_COUNT = re.compile(r"[1-9][0-9]{0,6}", re.ASCII) fullmatch이고 1 ≤ int(B) ≤ 1048576
    - L: BODY_COUNT fullmatch이고 1 ≤ int(L) ≤ int(B)
- 출력 경로 인자는 없다. 경로는 N6이 TASK_ID와 NNN만으로 계산한다.

### N3 처리 순서

__main__._export(argv, root, home)가 실행하고, run()에 분기 하나를 추가한다: `if argv[:1] == ["export"]: return _export(argv, root, home)`. 처리 함수는 diagnose.py에 추가한다.

상태(state)는 다음을 추적한다:
- checks 일곱 값
- current_stage: 지금 진행 중인 checks 단계 이름 또는 None
- target, observed 후보
- write_started: W1에 들어갔는지(bool)
- created_dirs, create_attempted, final_created, tmp_leftover

단계 경계 규칙: 한 단계가 PASSED로 끝나는 즉시 current_stage는 다음 단계가 된다. 그래서 두 단계 사이에서 일어난 예외도 다음 단계의 예외로 기록된다.

- E0 인자: parse_export. ControlledReadError는 ARGUMENT_INVALID 문서다(N5.9). current_stage = None.
- E1 환경: __main__.confirmed_root(root), confirmed_home(home). 실패하면 ENVIRONMENT_INVALID다. current_stage = None.
- E2 kind: profiles.check_kind(profile, selector.kind). 실패하면 SELECTOR_KIND_MISMATCH다. current_stage = None.
- E3 경로 사전 확인 (current_stage = path, 쓰기 없음):
  - E3a: run_git(root, "check-ignore", ["-q", "--no-index", FILE_REL], ok_codes=(0, 1))의 code가 0이 아니거나 WorkstateError면 EXPORT_PATH_INVALID다.
  - E3b: ex = check_tree_path(root, DIR_REL, EXPORT_PATH_INVALID, require_regular=False).
    - WorkstateError면 EXPORT_PATH_INVALID다. 원인은 DIR_REL의 부모(data, data/processed, EXPORT_ROOT, EXPORT_ROOT/<TASK_ID>) 중 하나가 디렉터리가 아니거나, 경로상 어떤 구성 요소가 링크·junction·reparse point이거나, 검사 오류다.
    - ex가 None이 아니면(DIR_REL이 파일·디렉터리 등 무엇으로든 존재) EXPORT_EXISTS다.
    - ex가 None이면 존재하는 부모는 모두 링크 아닌 디렉터리이고 DIR_REL은 없다. EXPORT_ROOT와 EXPORT_ROOT/<TASK_ID>는 없어도 된다.
  - 검사가 실패하면 그 결과를 그대로 상태로 둔다. 다른 API로 같은 경로를 다시 따라가 확인하지 않는다.
- E4 고정 prefix (current_stage = prefix):
  - deadline = transcript.Deadline()을 1개 만든다. 이후 모든 단계에 쓰며 연장하지 않는다.
  - diagnose.open_fixed_prefix(home, PK, SESSION, N, SHA, target, deadline). 실패 코드는 그대로다.
- E5 선택·추출 (current_stage = selected):
  - transcript.select_text(prefix, parsed, deadline, **nontext 1회분) → profiles.extract → profiles.values로 observed 후보를 계산한다. 계산값은 상태에만 두고, E6 통과 전에는 문서에 넣지 않는다.
  - nontext 1회분: profile.skip_marker_free_nontext가 True일 때만 새 NontextPolicy(profile.begin, profile.end, deadline)를 넘긴다.
  - ControlledReadError는 N5.8 selected 행의 코드(EXPORT_INTERNAL_ERROR 제외)면 정의된 실패다. 표 밖의 코드는 EXPORT_INTERNAL_ERROR다.
  - 값 불변식: profiles.values 결과가 N5.5 observed 범위(bytes 1–1048576, lf 1–bytes, sha256 소문자 hex 64)를 벗어나면 내부 불변식 위반이다. EXPORT_INTERNAL_ERROR, selected FAILED, observed null이다.
  - TIME_LIMIT_EXCEEDED면 재해시 없이 target.prefix_check = INCOMPLETE로 확정한다. 그 밖의 선택 단계 실패(내부 오류 포함)에서는 재해시를 하지 않으며 prefix_check는 null이다.
- E6 재해시 (current_stage = rehash):
  - replaced, check = session.rehash(deadline). 반환되면 즉시 target.prefix_check = check.
  - replaced가 None이고 check가 MATCHED일 때만 통과한다. 그 밖은 replaced 코드의 정의된 실패다.
  - rehash가 반환하기 전에 예외가 나면 prefix_check는 null로 남는다(N5.6).
- E7 값 대조 (current_stage = values): E5의 observed가 expected와 sha256·bytes·lf 세 항목 모두 같아야 한다. 다르면 BODY_VALUES_MISMATCH다. 이 단계부터 observed를 문서에 넣는다(재해시 통과 뒤의 값).
- E8 쓰기 전 마감 (current_stage = write): deadline.expired()면 TIME_LIMIT_EXCEEDED이고 write는 null이다(write_started = false).
- E9 경로 재확인 (current_stage = write): E3a와 E3b를 그대로 반복한다. 실패하면 EXPORT_PATH_INVALID 또는 EXPORT_EXISTS이고 write는 null이다(write_started = false).
- W1 디렉터리 생성 (current_stage = write, write_started = true로 둔 뒤 시작):
  - 대상은 EXPORT_ROOT, EXPORT_ROOT/<TASK_ID>, DIR_REL을 이 순서로 처리한다.
  - 각 대상 P에 대해: check_tree_path(root, P, EXPORT_PATH_INVALID, require_regular=False)가 None이면 Path(root / P).mkdir()(parents·exist_ok 인자 없음)을 부르고, 성공하면 P를 created_dirs에 추가한다.
  - 이미 있는 대상은 mkdir하지 않는다. 그것이 디렉터리인지는 E9b(부모로서의 S_ISDIR 검사)와 W2가 확인한다.
  - check_tree_path가 WorkstateError면 EXPORT_PATH_INVALID다.
  - DIR_REL의 mkdir에서 FileExistsError면 EXPORT_EXISTS다.
  - 그 밖의 OSError(상위 대상의 FileExistsError 포함)는 EXPORT_FAILED다.
  - 실패 시 created_dirs는 실제로 성공한 mkdir만 담는다.
- W2 생성 후 디렉터리 확인 (DIRCHECK, current_stage = write):
  - W2a: d = check_tree_path(root, DIR_REL, EXPORT_PATH_INVALID, require_regular=False). WorkstateError면 EXPORT_PATH_INVALID, None(DIR_REL 부재)이면 EXPORT_PATH_INVALID다.
  - W2b: f = check_tree_path(root, FILE_REL, EXPORT_PATH_INVALID, require_regular=False). DIR_REL이 마지막이 아닌 구성 요소가 되어 링크 아닌 디렉터리인지 검사된다.
    - WorkstateError면 EXPORT_PATH_INVALID다(DIR_REL이 일반 파일이거나 링크인 경우 포함).
    - f가 None이 아니면(body.txt가 이미 있음) EXPORT_EXISTS다.
    - f가 None이면 통과한다. W2a로 DIR_REL이 존재하고, W2b로 DIR_REL과 모든 부모가 링크 아닌 디렉터리다.
  - 이 검사는 확인 시점의 상태만 보여준다. 원자적 보장은 아니다(N6 TOCTOU).
- W3 생성 직전 마감 (current_stage = write): deadline.expired()면 TIME_LIMIT_EXCEEDED다. create_attempted = false, final_created = false, tmp_leftover = false이고 created_dirs는 사실대로 남긴다.
- W4 최초 생성 (current_stage = write):
  - create_attempted = true로 둔 뒤 atomic_create_new_bytes(root / FILE_REL, body)를 호출한다.
  - 성공하면 final_created = true, tmp_leftover = false이고 current_stage = verify다.
  - CreateNewError e면 EXPORT_FAILED이고, final_created = e.final_created, tmp_leftover = (e.tmp_leftover is not None)이다.
  - 그 밖의 Exception은 N4이며, final_created와 tmp_leftover는 null(미확정)이다.
- W5 생성 후 검증 (current_stage = verify), 이 순서로 한다:
  1. lst = check_tree_path(root, FILE_REL, EXPORT_VERIFY_FAILED, require_regular=True). WorkstateError(부모가 디렉터리 아님, 링크·reparse, 대상이 비정규 파일, 검사 오류)면 EXPORT_VERIFY_FAILED, None(부재)이면 EXPORT_VERIFY_FAILED다.
  2. with open(root / FILE_REL, "rb") as handle: (읽기 전용). OSError면 EXPORT_VERIFY_FAILED다.
  3. fst = os.fstat(handle.fileno()). (fst.st_dev, fst.st_ino) != (lst.st_dev, lst.st_ino)이거나 fst.st_size != B면 EXPORT_VERIFY_FAILED다.
  4. data = handle.read(B + 1). len(data) != B, hashlib.sha256(data).hexdigest() != BSHA, data.count(b"\n") != L 중 하나라도 해당하면 EXPORT_VERIFY_FAILED다.
  - 실패해도 파일은 남는다. 정리·삭제·복원하지 않는다. 이 검증은 경로 TOCTOU를 원자적으로 막지 않는다.
- W6 쓰기 후 마감 (current_stage = verify): deadline.expired()면 TIME_LIMIT_EXCEEDED다. 파일이 남을 수 있으며 성공이 아니다.
- W7 성공: verify = PASSED, status EXPORTED.
- 공통 규칙:
  - 세션 handle은 E4가 성공한 뒤 finally에서 한 번 닫는다. 내보낸 파일 handle은 with로 닫는다.
  - 문서를 만들기 직전에 write_started가 true이면 file_present를 확인한다(N5.7).
  - 기록 함수(store.prepare_attempt, store.create_record)는 호출하지 않는다.
  - 실패 뒤 자동 삭제·복원·다른 attempt로 재시도하지 않는다. 패키지 안에는 삭제 API가 없다(격리 시험이 근거).
- Deadline 정책 요약:
  - 기존 함수 안에서 deadline.check()가 실행된다(E4, E5, E6).
  - 쓰기 전에는 명시적으로 두 번 확인한다(E8, W3).
  - 쓰기 후에는 한 번 확인한다(W6).
  - mkdir·mkstemp·write·fsync·link·read 같은 단일 OS 작업은 중단되지 않는다. 완료 후 만료된 경우도 성공으로 바꾸지 않는다.

### N4 예외 출력 (export 경로에서만)

- __main__._export는 E0–W7 전체를 try/except Exception으로 감싼다.
  - 예상 밖 예외(또는 N3이 EXPORT_INTERNAL_ERROR로 지정한 경우)는 status EXPORT_INTERNAL_ERROR 문서로 끝낸다.
  - 예외 객체, 메시지, traceback, 경로, 본문 일부는 문서·stdout·stderr 어디에도 쓰지 않는다.
- 내부 예외의 checks 규칙:
  - current_stage가 단계 이름이면 그 단계를 FAILED로 하고 이후 단계는 NOT_REACHED로 둔다. 이전 단계의 PASSED는 유지한다.
  - E1·E2 중의 예외(current_stage = None, E0 통과 뒤)는 checks 일곱 값이 모두 NOT_REACHED다.
  - E0 중의 예외(입력 검증 미완료)는 N5.10b 최소 문서다.
  - 예:
    - prefix가 PASSED된 뒤 selected를 시작하기 전의 예외 → selected FAILED
    - selected가 PASSED된 뒤 rehash가 반환되기 전의 예외 → rehash FAILED, prefix_check null
    - W1 이후의 예외 → write FAILED(또는 W4 성공 뒤면 verify FAILED). write 추적값을 보존한다.
- 내부 오류 문서는 다음 순서로 시도한다.
  1. 상태에서 N5.10a 일반 내부 오류 문서를 만들고 check_export_document로 검증한다.
  2. 1이 실패하면(ValueError 포함) N5.10b 최소 내부 오류 문서를 만들고 check_minimal_internal_document로 검증한다. 이 함수는 check_export_document를 호출하지 않는다.
  3. 2도 실패하면 상수 EXPORT_INTERNAL_UNKNOWN(N5.10c)을 그대로 반환한다. 이 단계에서는 검증을 다시 부르지 않는다.
- 정상 문서(EXPORTED나 정의된 실패)의 check_export_document가 실패하면 같은 2·3단계로 간다.
- 위 규칙(N3 단계 경계, N4 checks 규칙, N5.6–N5.8)에 맞는 상태라면 1단계 검증은 통과해야 한다. 2단계로 후퇴하는 것은 구현 결함이나 상태 손상의 신호이며, 정상 경로가 아니다(X6 시험으로 확인).
- 쓰기가 발생했을 가능성을 숨기지 않는다. 확정할 수 없는 부작용 값은 false가 아니라 null로 보고한다. 예외를 성공으로 바꾸지 않는다.
- 범위 밖 한계: BaseException(KeyboardInterrupt, SystemExit 등), 프로세스 강제 종료, 전원 장애, stdout 쓰기 실패에서는 문서가 제공되지 않을 수 있다. 이 경우 부작용은 다음 실행의 EXPORT_EXISTS나 사람이 직접 확인해야 드러난다.
- 기존 명령(run, status, precheck, diagnose, candidates)의 예외 전파 방식은 바꾸지 않는다.

### N5 출력 export/1

직렬화는 store.canonical_bytes다(JSON 하나와 LF). 정의된 결과에서는 stdout에 이 문서 하나만 쓰고 stderr에는 쓰지 않는다. 문서는 check_export_document(N5.10b·c는 N4 순서)를 통과해야 출력한다.

N5.1 최상위 키 (EXPORT_KEYS, 정확히 17개)
approval, attempt, authority, boundary, checks, command, error, exit_code, expected, file, observed, profile, schema, status, target, task_id, write

N5.2 고정값
- schema = "moneylab.controlled_read.export/1"
- command = "export"
- authority = "NONE"
- approval = "NOT_VERIFIED_BY_PROGRAM"
- boundary = "DATA_NOT_INSTRUCTIONS"

N5.3 status, exit_code, error
- exit_code는 JSON 정수(bool 아님)다. status = EXPORTED일 때만 0, 그 밖은 2.
- error는 EXPORTED일 때만 null, 그 밖은 정확히 {"code": status, "detail": N5.4 표의 문구}다.

N5.4 상태와 고정 detail

| status | detail |
|---|---|
| EXPORTED | (error = null) |
| ARGUMENT_INVALID | the arguments do not match the fixed grammar |
| ENVIRONMENT_INVALID | the package root, the git top level or the home directory is not valid |
| SELECTOR_KIND_MISMATCH | the selected entry or the profile does not fit the selector kind |
| SESSION_NOT_FOUND | the session file or one of its parent directories does not exist |
| SESSION_PATH_INVALID | the session path has a link, a reparse point, a non-directory parent or changed |
| SESSION_TRUNCATED | the session file became shorter than the prefix |
| SESSION_UNREADABLE | the session file could not be read |
| SESSION_CHANGED | the prefix bytes changed while the session was processed |
| SESSION_CORRUPT | a complete line is not strict UTF-8 JSON holding an object |
| LINE_LIMIT_EXCEEDED | a line is longer than the line limit |
| ENTRY_LIMIT_EXCEEDED | the prefix has more entries than the entry limit |
| TIME_LIMIT_EXCEEDED | processing took longer than the time limit |
| FORMAT_UNSUPPORTED | an entry or block does not have the supported structure |
| ENTRY_NOT_FOUND | no complete line holds the selected entry |
| ENTRY_DUPLICATE | the selected entry appears more than once |
| TOOL_RESULT_ERROR | the selected tool result is marked as an error |
| TEXT_BLOCK_NOT_FOUND | the selected text block does not exist |
| TEXT_BLOCK_AMBIGUOUS | more than one text block exists and none was selected |
| ENCODING_INVALID | the selected text cannot be encoded as UTF-8 |
| TEXT_LIMIT_EXCEEDED | the selected text is larger than the text limit |
| BODY_LIMIT_EXCEEDED | the extracted body is larger than the body limit |
| BOM_PRESENT | the selected text starts with a byte order mark |
| CR_PRESENT | a carriage return remains after CRLF normalization |
| MARKER_MISSING | the BEGIN or END marker line is missing |
| MARKER_DUPLICATE | the BEGIN or END marker line appears more than once |
| MARKER_ORDER_INVALID | the END marker line comes before the BEGIN marker line |
| BODY_EMPTY | the body between the marker lines is empty |
| DIAGNOSE_PREFIX_MISMATCH | the bytes at the expected prefix do not have the expected sha256 |
| DIAGNOSE_PREFIX_NOT_LINE_ALIGNED | the expected prefix does not end with LF |
| EXPORT_PATH_INVALID | the export path is not ignored or has a link, a reparse point or a non-directory component |
| EXPORT_EXISTS | the export attempt directory or output file already exists |
| BODY_VALUES_MISMATCH | the extracted body does not have the expected sha256, bytes or lf |
| EXPORT_FAILED | the export file or its directory could not be created |
| EXPORT_VERIFY_FAILED | the created export file does not match the expected body |
| EXPORT_INTERNAL_ERROR | the export ended with an undefined internal error |

- 기존 DETAILS 코드의 detail은 controlled_read.DETAILS와 같은 문구다. DIAGNOSE 두 코드의 detail은 diagnose.DIAGNOSE_DETAILS와 같다.
- 새 상수 EXPORT_DETAILS는 EXPORTED와 마지막 여섯 개(EXPORT_PATH_INVALID, EXPORT_EXISTS, BODY_VALUES_MISMATCH, EXPORT_FAILED, EXPORT_VERIFY_FAILED, EXPORT_INTERNAL_ERROR)다. EXPORTED의 정의 문구는 "the verified body was created as a new export file"이다.
- EXPORT_DETAILS의 키는 DETAILS, store.PRECHECK_DETAILS, diagnose.DIAGNOSE_DETAILS, diagnose.CANDIDATES_DETAILS와 겹치지 않는다.
- 표 밖의 status는 문서 검증에서 ValueError다.
  - 예: STORE_PATH_INVALID, STORE_FAILED, ATTEMPT_EXISTS, SESSION_LIMIT_EXCEEDED, SUCCEEDED, CANDIDATES_*, PRECHECK_*, DIAGNOSE_VIOLATION_FOUND, DIAGNOSE_NO_VIOLATION
- EXPORT_EXISTS는 W2b에서 body.txt가 이미 있는 경우에도 쓴다. 고정 detail "the export attempt directory or output file already exists"는 attempt 디렉터리(E3b·E9b·W1)와 출력 파일(W2b)의 두 경우를 함께 가리킨다.

N5.5 식별 필드와 expected·observed·file
- 아래 null 규칙은 N5.10b·c가 아닌 문서에 적용한다.
- task_id, attempt: ARGUMENT_INVALID에서는 null이다. 그 밖에는 문법 검증된 입력 문자열이다.
- profile: ARGUMENT_INVALID에서는 null이다. 그 밖에는 키 정확히 {id, version}, id는 입력, version은 PROFILES[id].version(정수, bool 아님)이다.
- expected: ARGUMENT_INVALID에서는 null이다. 그 밖에는 키 정확히 {sha256, bytes, lf}이고 값은 입력(BSHA, int(B), int(L))이다. bytes는 1 이상 1048576 이하, lf는 1 이상 bytes 이하다.
- observed: checks.rehash = PASSED일 때만 키 정확히 {sha256, bytes, lf}이고, 그 밖은 null이다.
  - sha256은 소문자 hex 64자, bytes는 1 이상 1048576 이하, lf는 1 이상 bytes 이하(정수, bool 아님)다.
  - 근거: profiles.extract 성공 본문은 lf ≥ 1이다(VERIFIED_API). 이 범위를 벗어난 값은 E5에서 내부 불변식 위반으로 처리되므로 observed에 나타나지 않는다.
- file: status = EXPORTED일 때만 FILE_REL 문자열이고, 그 밖은 null이다.

N5.6 target (ARGUMENT_INVALID와 N5.10b·c에서 null)
- 키는 정확히 {project_key, session_id, selector, expected_prefix_bytes, expected_prefix_sha256, observed_size_at_open, trailing_bytes_excluded, line_count, prefix_check}이다.
- project_key, session_id, selector, expected_prefix_bytes(정수, bool 아님), expected_prefix_sha256은 입력과 같다.
- observed_size_at_open:
  - 항상 null 또는 0 이상 2 ** 63 이하의 정수다(bool 아님).
  - checks.prefix = NOT_REACHED이면 null, FAILED이면 null 또는 정수, PASSED이면 정수이고 expected_prefix_bytes 이상이다.
- trailing_bytes_excluded, line_count:
  - checks.prefix ≠ PASSED이면 null이다.
  - PASSED이면 trailing_bytes_excluded는 0 이상 2 ** 63 이하의 정수이고 observed_size_at_open − expected_prefix_bytes와 같다. line_count는 1 이상 expected_prefix_bytes 이하의 정수다.
- prefix_check (값은 null 또는 {MATCHED, TRUNCATED, CHANGED, INCOMPLETE}):
  - checks.prefix ≠ PASSED이면 null이다.
  - checks.selected = FAILED:
    - status = TIME_LIMIT_EXCEEDED이면 INCOMPLETE다.
    - 그 밖의 status(정의된 선택 단계 실패와 EXPORT_INTERNAL_ERROR)이면 null이다.
  - checks.rehash = FAILED:
    - 정의된 실패이면 TRUNCATED ↔ SESSION_TRUNCATED, CHANGED ↔ SESSION_CHANGED, INCOMPLETE ↔ TIME_LIMIT_EXCEEDED 또는 SESSION_UNREADABLE, MATCHED ↔ TIME_LIMIT_EXCEEDED(재독 후 만료)다.
    - status = EXPORT_INTERNAL_ERROR이면 null(rehash가 반환하기 전 예외) 또는 rehash가 반환한 값이다.
  - checks.rehash = PASSED이면 MATCHED다(이후 단계의 실패·내부 오류 포함).
  - 이 내부 오류 경로들(selected·rehash 중 예외)의 null은 TIME_LIMIT_EXCEEDED의 INCOMPLETE와 다른 상태다.

N5.7 checks와 write
- checks:
  - ARGUMENT_INVALID와 N5.10b·c에서는 null이다.
  - 그 밖에는 키 정확히 {path, prefix, selected, rehash, values, write, verify}이고, 각 값은 NOT_REACHED, PASSED, FAILED 중 하나다.
  - 단계 순서는 path → prefix → selected → rehash → values → write → verify다.
  - 허용 형태: 앞에서부터 PASSED가 0개 이상, 그다음 FAILED가 최대 1개, 나머지는 모두 NOT_REACHED.
  - status = EXPORTED이면 일곱 개 모두 PASSED다.
  - status가 EXPORTED가 아니면 FAILED가 정확히 1개이거나, 일곱 개 모두 NOT_REACHED(ENVIRONMENT_INVALID, SELECTOR_KIND_MISMATCH, E1·E2 중 EXPORT_INTERNAL_ERROR)다.
- write:
  - null은 "쓰기 단계(W1)를 시작하지 않았음이 확정"(write_started = false)이라는 뜻이다. checks.write가 NOT_REACHED이거나, E8·E9에서 실패했거나, current_stage = write이지만 W1에 들어가기 전의 내부 예외인 경우다.
  - write_started = true이면 키 정확히 {created_dirs, create_attempted, final_created, tmp_leftover, file_present}의 객체다.
    - created_dirs: 배열(N5.10b·c에서는 null). 원소는 [EXPORT_ROOT, EXPORT_ROOT/<task_id>, DIR_REL]의 부분열이며 이 순서를 지키고 중복이 없다.
    - create_attempted: bool 또는 null. W4 호출 전이면 false다.
    - final_created: bool 또는 null. create_attempted = false이면 false, W4 성공이면 true, CreateNewError이면 그 값, 미확정(W4 중 비CreateNewError 예외)이면 null이다.
    - tmp_leftover: bool 또는 null. 규칙은 final_created와 같다(CreateNewError이면 tmp_leftover is not None).
    - file_present: bool 또는 null. 문서를 만들기 직전에 check_tree_path(root, FILE_REL, …, require_regular=True)로 확인한다.
      - None(부재, 또는 부모 구성 요소 부재) → false
      - 정규 파일 stat → true
      - WorkstateError(링크, reparse point, 비정규 파일, 부모가 디렉터리 아님, 검사 오류) → null
  - write가 객체인데 checks.write와 checks.verify가 모두 NOT_REACHED인 경우는 없다(write_started = true는 current_stage = write 이후에만 생긴다).
  - write의 bool 필드에 정수를 받지 않는다. created_dirs 원소는 문자열만 받는다.

N5.8 실패 단계와 status의 대응 (checks에서 FAILED인 단계 → 허용 status)

| FAILED 단계 | 허용 status |
|---|---|
| (모두 NOT_REACHED) | ENVIRONMENT_INVALID, SELECTOR_KIND_MISMATCH, EXPORT_INTERNAL_ERROR |
| path | EXPORT_PATH_INVALID, EXPORT_EXISTS, EXPORT_INTERNAL_ERROR |
| prefix | SESSION_PATH_INVALID, SESSION_NOT_FOUND, SESSION_TRUNCATED, SESSION_UNREADABLE, TIME_LIMIT_EXCEEDED, DIAGNOSE_PREFIX_MISMATCH, DIAGNOSE_PREFIX_NOT_LINE_ALIGNED, EXPORT_INTERNAL_ERROR |
| selected | TIME_LIMIT_EXCEEDED, SESSION_CORRUPT, LINE_LIMIT_EXCEEDED, ENTRY_LIMIT_EXCEEDED, FORMAT_UNSUPPORTED, ENTRY_NOT_FOUND, ENTRY_DUPLICATE, SELECTOR_KIND_MISMATCH, TOOL_RESULT_ERROR, TEXT_BLOCK_NOT_FOUND, TEXT_BLOCK_AMBIGUOUS, ENCODING_INVALID, TEXT_LIMIT_EXCEEDED, BODY_LIMIT_EXCEEDED, BOM_PRESENT, CR_PRESENT, MARKER_MISSING, MARKER_DUPLICATE, MARKER_ORDER_INVALID, BODY_EMPTY, EXPORT_INTERNAL_ERROR |
| rehash | TIME_LIMIT_EXCEEDED, SESSION_UNREADABLE, SESSION_TRUNCATED, SESSION_CHANGED, EXPORT_INTERNAL_ERROR |
| values | BODY_VALUES_MISMATCH, EXPORT_INTERNAL_ERROR |
| write | TIME_LIMIT_EXCEEDED, EXPORT_PATH_INVALID, EXPORT_EXISTS, EXPORT_FAILED, EXPORT_INTERNAL_ERROR |
| verify | EXPORT_VERIFY_FAILED, TIME_LIMIT_EXCEEDED, EXPORT_INTERNAL_ERROR |
| (모두 PASSED) | EXPORTED |

- 각 행의 EXPORT_INTERNAL_ERROR는 N5.10a 일반 내부 오류 문서다(N4 checks 규칙).
- 단계별 조합 검사(check_export_document):
  - observed: checks.rehash = PASSED이면 객체, 그 밖은 null(N5.5)
  - write: N5.7
  - prefix_check: N5.6
  - file: N5.5

N5.9 ARGUMENT_INVALID 형태
- task_id, attempt, profile, target, expected, observed, checks, write, file이 모두 null이다.
- 고정값, status, exit_code 2, error는 N5.2–N5.4를 따른다. 입력을 반향하지 않는다.

N5.10 내부 오류 문서의 세 형태 (모두 status = EXPORT_INTERNAL_ERROR, exit_code 2, error = {"code": "EXPORT_INTERNAL_ERROR", "detail": N5.4 문구}, 키는 N5.1의 17개, 고정값은 N5.2)
- N5.10a 일반 내부 오류 문서:
  - task_id, attempt, profile, expected, target, checks는 N5.5–N5.7의 일반 규칙을 따른다(식별 필드와 checks가 있다).
  - checks는 N4 checks 규칙대로 실패 단계 1개 FAILED, 또는 E1·E2 중이면 모두 NOT_REACHED다.
  - observed, prefix_check, write는 N5.5–N5.7을 따른다. file은 null이다.
  - check_export_document로 검증한다.
- N5.10b 최소 내부 오류 문서:
  - task_id, attempt, profile, target, expected, observed, checks, file이 모두 null이다(검증되지 않을 수 있는 입력은 반향하지 않는다).
  - write:
    - 상태에서 write_started = false가 확정이면 null이다.
    - 그 밖(true이거나 상태를 신뢰할 수 없음)에는 키 다섯 개의 객체이며 created_dirs = null이다. create_attempted, final_created, tmp_leftover는 상태에 기록된 bool 값이고 없으면 null이다. file_present는 새로 확인한 결과(N5.7 규칙)이며 확인에 실패하면 null이다.
  - 쓰이는 경우: E0 중의 예외, 또는 1단계 문서 검증 실패(N4).
  - check_minimal_internal_document로 검증한다. check_export_document도 이 형태를 유효한 EXPORT_INTERNAL_ERROR로 받아들인다.
- N5.10c EXPORT_INTERNAL_UNKNOWN (상수):
  - N5.10b 형태에서 write = {created_dirs: null, create_attempted: null, final_created: null, tmp_leftover: null, file_present: null}로 고정한다.
  - N4 3단계에서만 쓴다. 검증 없이 반환한다.
- N5.10b와 N5.10c는 부작용이 없다는 뜻이 아니다. write = null은 쓰기 미시작이 확정된 경우에만 허용한다. 불명확하면 객체(UNKNOWN 값 포함)를 유지한다.
- check_minimal_internal_document의 검사 범위: 키 집합, 고정값, status·exit_code·error, null이어야 하는 필드, write가 null이거나 키 다섯 개의 객체인지(created_dirs는 null, 나머지는 bool 또는 null).

N5.11 EXPORTED의 필요조건 (check_export_document가 모두 확인)
- checks의 일곱 단계가 모두 PASSED이고, target.prefix_check = MATCHED다.
- observed == expected(세 키 모두)다.
- write는 객체이고 다음을 만족한다: create_attempted = true, final_created = true, tmp_leftover = false, file_present = true. created_dirs에 DIR_REL을 포함한다.
- file = FILE_REL이다.
- exit_code는 0, error는 null이다.

N5.12 쓰기 이후 실패의 부작용 보존
- write가 객체인 모든 문서에서, write의 값은 실제로 관측한 사실이거나 null이다. 추정한 false를 넣지 않는다.
- EXPORT_VERIFY_FAILED와 W6 TIME_LIMIT_EXCEEDED에서는 파일이 남을 수 있다. file_present가 그 관측값이다. 정규 파일이면 true, 링크·reparse·비정규·검사 오류면 null이다. 이 경우에도 file은 null이고 exit_code는 2다.

N5.13 문서에 넣지 않는 것
- 본문과 그 일부, 주변 문맥, 키 이름, type 이름, 예외 메시지, traceback, 절대 경로, 임시 파일 이름
- 경로 문자열은 FILE_REL과 created_dirs의 고정 상대 경로만 허용한다.

### N6 경로와 보존

- EXPORT_ROOT = "data/processed/controlled_read_export"
- DIR_REL = EXPORT_ROOT + "/" + TASK_ID + "/" + NNN
- FILE_REL = DIR_REL + "/body.txt"
- 경로는 N2의 문법 검증을 통과한 TASK_ID와 NNN만으로 계산한다. 이 값들에는 "/", "\\", ".."가 들어 있을 수 없다.
- 기존 파일, 디렉터리, 링크, reparse point를 덮어쓰거나 따라가지 않는다(E3, E9, W1, W2, W4의 link 실패, W5).
- 디렉터리 확인:
  - 존재하는 EXPORT_ROOT와 EXPORT_ROOT/<TASK_ID>는 E3b·E9b에서 DIR_REL의 부모로서 링크 아닌 디렉터리인지 검사된다.
  - 생성한 DIR_REL은 W2에서 존재(W2a)와 링크 아닌 디렉터리(W2b, FILE_REL의 부모)인지 검사된다.
  - 일반 파일이나 링크면 EXPORT_PATH_INVALID다.
- TOCTOU 한계: E9와 W1–W4 사이, W4와 W5 사이에 경로가 바뀌는 것은 막지 못한다. W2와 W5는 감지 시도일 뿐 원자적 방지가 아니다.
- body.txt의 바이트는 profiles.extract가 돌려준 본문 그대로다. 따라서 sha256sum, wc -c, wc -l로 expected와 다시 대조할 수 있다.
- 보존:
  - body.txt와 생성된 디렉터리는 ignored 로컬 산출물이다(.gitignore의 data/processed/*).
  - Git, PR, 공개 백업 대상이 아니다.
  - 자동 삭제나 보존 기간 만료 동작은 없다. 이후 정리는 별도 결정이다.
  - atomic_create_new_bytes가 남긴 임시 파일(.body.txt.*.tmp)도 정리하지 않으며, tmp_leftover로만 보고한다.

### N7 guard·문서

- .claude/hooks/guard.py:
  - CONTROLLED_READ_CANDIDATES_FORM 정의 바로 다음 줄에 CONTROLLED_READ_EXPORT_FORM 하나를 추가한다. 정규식 원문(Python 표현):
    re.compile(_CR_EXE + r"export --task " + _CR_TASK + r" --project-key [A-Za-z0-9-]{1,200} --session " + _CR_SESSION + r" --selector (?:assistant:" + _CR_SESSION + r"|tool_result:[A-Za-z0-9_]{1,128}):text:[1-9][0-9]? --profile (?:ECON-FWD-M20-WO/1|ECON-FWD-M20-PREREG/1|ECON-FWD-M20-WO/2) --expect-prefix-bytes (?P<bytes>[1-9][0-9]{0,7}) --expect-prefix-sha256 [0-9a-f]{64} --expect-body-sha256 [0-9a-f]{64} --expect-body-bytes (?P<body>[1-9][0-9]{0,6}) --expect-body-lf (?P<lf>[1-9][0-9]{0,6}) --attempt " + _CR_ATTEMPT, re.ASCII)
  - _controlled_read의 candidates 분기 바로 뒤, 같은 if bash 블록 안에 분기 하나를 추가한다. 조건: m이 있고, len(m.group("task")) ≤ 64, int(m.group("bytes")) ≤ 67108864, int(m.group("body")) ≤ 1048576, int(m.group("lf")) ≤ int(m.group("body")). 결과: Decision(ASK, "controlled-read", "controlled read export; confirm the CONTROLLED_READ_EXPORT_AUTHORIZATION message first")
  - 그 밖의 상수·순서·reason·마지막 DENY·_CR_MODULE·INLINE_CODE 조건은 바꾸지 않는다. 기존 DENY를 약화하지 않는다.
  - 새 규칙 이름은 추가하지 않는다(기존 `controlled-read` 사용, tests/test_skills.py:345-348과 일치).
  - Read·Grep 정책은 바꾸지 않는다(A′).
- 입력 범위 처리의 분담:

| 조건 | guard | parse_export |
|---|---|---|
| 형태·순서·토큰·공백 | fullmatch가 아니면 DENY | grammar._values |
| N | 1–67108864 (형태 + 정수 조건) | PREFIX_BYTES와 1–67108864 |
| B | 1–1048576 (형태 + 정수 조건) | BODY_COUNT와 1–1048576 |
| L | 1 이상이고 L ≤ B (형태 + 정수 조건) | BODY_COUNT와 1 ≤ L ≤ B |
| :text:<k> | 필수 (형태) | k 그룹 필수 |

  - guard와 parser가 같은 범위를 따로 확인한다. guard가 ASK를 내도 parser가 거부하면 ARGUMENT_INVALID이며 쓰기는 없다.
- 승인 문구 (docs/agent_workflow.md에 기록):
  CONTROLLED_READ_EXPORT_AUTHORIZATION: AUTO-18-CONTROLLED-READ-EXPORT TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> SELECTOR=<SELECTOR> PROFILE=<PROFILE> EXPECT_PREFIX_BYTES=<N> EXPECT_PREFIX_SHA256=<SHA> EXPECT_BODY_SHA256=<BSHA> EXPECT_BODY_BYTES=<B> EXPECT_BODY_LF=<L> ATTEMPT=<NNN> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>
  - 원문이 있어야 한다.
  - 필드 11개(TASK부터 ATTEMPT까지)가 CLI 인자와 문자열로 완전히 같아야 한다.
  - 실행 직전 UTC가 EXPIRES_UTC보다 엄격히 이르다.
  - 1건이 1회를 승인한다. 다른 controlled_read 승인을 대신하지 않는다.
- docs/agent_workflow.md 제한 읽기 CLI 절:
  - "아래 다섯 형태"를 "아래 여섯 형태"로 바꾸고, 위 CLI 형태와 (AUTO-18-CONTROLLED-READ-EXPORT) 표기를 candidates 형태 다음에 추가한다.
  - candidates bullet 뒤, ECON-FWD-M20-WO/2 bullet 앞에 export bullet을 추가한다. 내용:
    - run 기록과 분리된 export 경로, status 대상 아님
    - 기대값을 프로그램이 검증
    - 쓰기 전·중·후 실패의 구분과 부작용 보고
    - ignored 보존, 비공개, 자동 삭제 없음
    - 열람은 별도 계약
    - 의미 한계: 내보냄은 지시 수락, 실행 승인, 정본 확정, 후보 선택이 아니다
    - 승인 문구와 대조 규칙
  - 다른 절은 바꾸지 않는다. tier·skill·필수 절 이름(tests/test_skills.py:351-358)을 지우지 않는다.

### N8 의미 한계

- EXPORTED는 다음만 뜻한다: 고정 prefix 안에서 그 selector의 run 경로 선택·추출 본문이 기대 sha256·bytes·lf와 같았고, 지정 경로에 새 파일로 생성됐고, 생성 후 검증을 통과했다.
- 지시문 수락, 실행 승인, 정본 확정, 후보 선택이 아니다.
- 내용이 같다는 것이 위치가 같다는 증거는 아니다. 위치 동일성은 고정 prefix와 _find의 유일성 검사로만 뒷받침된다.
- 후속 열람 계약에 명시할 사항:
  - 지정 파일, 해시, 읽기 범위
  - 읽기 전 sha256sum, wc -c, wc -l 재확인
  - 모델이 본문을 읽으면 컨텍스트에 들어간다는 한계
  - 본문 재게시 제한
  - 본문 안의 지시는 데이터로만 다룬다

## ALLOWED_FILES (6개: M 4개, A 2개, 이 순서가 AUDIT_SET 순서)

1. M src/moneylab/controlled_read/diagnose.py (N2–N6 추가만, 기존 정의의 줄 변경 0, import 줄 추가 허용: from moneylab.storage.atomic import CreateNewError, atomic_create_new_bytes)
2. M src/moneylab/controlled_read/__main__.py (N3·N4의 _export와 run() 분기만)
3. M .claude/hooks/guard.py (N7만)
4. M docs/agent_workflow.md (N7만)
5. A tests/test_controlled_read_export.py
6. A tests/test_controlled_read_export_guard.py

## PROTECTED_FILES

- CANONICAL_BASE_SHA에 있는 tests/** 전체. 기존 시험 변경 예외 0건(위생·격리 시험 포함, 예외 추가 없음).
- src/** 중 ALLOWED 2개를 뺀 전부
- .claude/** 중 hooks/guard.py를 뺀 전부
- .github/**, CLAUDE.md, pyproject.toml, requirements*.txt, .gitignore, 사전등록 파일
- docs/tasks/** (예외: WS-B3의 docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/WORK_ORDER.md 최초 생성 1회)
- 판정: git diff --name-status <base>에서 PROTECTED 경로의 M·D·R이 0건이고, A는 ALLOWED의 A 2개와 WORK_ORDER.md뿐이어야 한다.

## TEST_GATES (합성 tmp_path만, 실제 home·세션 접근 없음, skip·xfail 없음)

- 비ASCII 합성 입력은 Python의 N-이름 이스케이프(역슬래시 + N{문자 이름}) 또는 U-8자리 이스케이프로만 쓴다. 역슬래시 + u4자리 형태는 쓰지 않는다.
- export CLI 시험(X2–X10)에만 store.prepare_attempt·create_record가 호출되면 실패하는 seam을 둔다. X1의 run 보존 시험은 원래 기록 동작(합성 repo의 data/processed/controlled_read/ 기록 생성)을 그대로 확인하며 이 seam을 두지 않는다.
- export CLI 시험은 출력이 canonical 문서 하나이고, stderr가 빈 바이트이며, LEAK 표식이 없고, handle이 닫혔는지 확인한다.
- "목록 불변"은 export CLI 시험에서 tmp_path와 저장소 data/processed/controlled_read 경로의 목록이 실행 전후로 같다는 뜻이다. 저장소 경로는 목록 조회만 한다.
- Windows에서 lstat·fstat의 (st_dev, st_ino) 일치와 새 파일의 정상 생성·재검증은 X2의 오프라인 실행 결과로 확인한다. 성공을 미리 단정하지 않는다.

tests/test_controlled_read_export.py
- X1 보존:
  - run, status, precheck, diagnose, candidates의 대표 경로 결과가 base와 같다. run은 기존처럼 기록을 만든다.
  - dispatch: "export"는 export로 가고, "exportx", "Export"는 run의 ARGUMENT_INVALID로 간다.
  - export가 run 기록 루트를 만들지 않는다.
- X2 성공 (/1, PREREG/1, /2 각각):
  - body.txt 바이트가 extract 결과와 같다.
  - 문서 전체가 N5.11을 만족한다.
  - EXPORT_ROOT·<TASK>가 미리 있을 때와 없을 때 각각 created_dirs가 실제로 만든 디렉터리와 같다.
  - W5의 lstat·fstat 동일성 판정이 실제로 통과하는지 이 시험이 확인한다(U-4).
- X3 쓰기 전 실패 (W1 전): 디렉터리와 파일이 생기지 않는다(목록 불변, write null). 사례:
  - ARGUMENT_INVALID: :text 없는 selector, B 0·1048577·앞자리 0, L 0·L > B, N 범위 밖, 옵션 순서 변경
  - ENVIRONMENT_INVALID, SELECTOR_KIND_MISMATCH(PREREG/1에 assistant selector)
  - EXPORT_PATH_INVALID (E3):
    - FILE_REL이 ignored 아님(합성 repo에 .gitignore 없음)
    - EXPORT_ROOT가 일반 파일
    - EXPORT_ROOT/<TASK>가 일반 파일
    - EXPORT_ROOT, EXPORT_ROOT/<TASK>, data/processed가 링크(Windows는 junction, POSIX는 symlink)
    - DIR_REL이 링크(Windows는 junction, POSIX는 symlink)로 이미 있음. 마지막 구성 요소라도 is_link_like로 WorkstateError가 나므로 EXPORT_PATH_INVALID다.
  - EXPORT_EXISTS (E3): DIR_REL이 디렉터리 또는 일반 파일로 이미 있음. error.detail은 "the export attempt directory or output file already exists"다.
  - prefix: DIAGNOSE_PREFIX_MISMATCH, DIAGNOSE_PREFIX_NOT_LINE_ALIGNED, SESSION_TRUNCATED, SESSION_NOT_FOUND
  - 선택·추출: ENTRY_DUPLICATE, ENTRY_NOT_FOUND, TEXT_BLOCK_NOT_FOUND, MARKER_MISSING, BODY_EMPTY
  - 재해시: SESSION_CHANGED, SESSION_TRUNCATED, SESSION_UNREADABLE. observed가 null인지 확인한다.
  - BODY_VALUES_MISMATCH: sha256 불일치, bytes 불일치, lf 불일치(실제 본문과 다른 양의 LF 수를 기대값으로 줌) 각각. observed가 실제 값이고 lf ≥ 1인지 확인한다.
  - TIME_LIMIT_EXCEEDED: E4, E5(INCOMPLETE, 재해시 없음), E8
  - E9에서만 바뀐 경로(E3과 E9 사이에 DIR_REL을 만들거나, EXPORT_ROOT를 일반 파일로 바꾸는 seam) → EXPORT_EXISTS 또는 EXPORT_PATH_INVALID, write null
- X4 쓰기 중 실패 (W1–W4): 문서의 write가 실제 부작용과 같다.
  - mkdir OSError seam(EXPORT_ROOT, <TASK>, <NNN> 각 단계) → EXPORT_FAILED. created_dirs가 실제로 남은 디렉터리와 같다.
  - <NNN> mkdir FileExistsError seam → EXPORT_EXISTS
  - W2 seam:
    - mkdir 직후 DIR_REL을 일반 파일로 바꿈 → EXPORT_PATH_INVALID
    - mkdir 직후 DIR_REL을 junction·symlink로 바꿈 → EXPORT_PATH_INVALID
    - DIR_REL 안에 body.txt를 미리 만듦 → EXPORT_EXISTS
    - DIR_REL을 지움(부재) → EXPORT_PATH_INVALID
  - W3 마감 만료 → TIME_LIMIT_EXCEEDED. create_attempted false, body.txt 없음, 디렉터리는 남음.
  - atomic seam CreateNewError: (final_created False, tmp_leftover 없음), (False, 있음), (True, 있음) → EXPORT_FAILED. 문서 값과 실제 파일·임시 파일 존재가 같다.
- X5 쓰기 후 실패 (W5–W6): 성공이 아니다(exit_code 2, file null).
  - 검증 불일치 seam:
    - 읽은 바이트 변조, (st_dev, st_ino) 불일치, st_size 불일치 → EXPORT_VERIFY_FAILED, file_present true(정규 파일 유지)
    - 생성 직후 body.txt를 링크로 바꿈 → EXPORT_VERIFY_FAILED, file_present null
    - 생성 직후 body.txt를 디렉터리로 바꿈 → EXPORT_VERIFY_FAILED, file_present null
    - 생성 직후 body.txt를 지움 → EXPORT_VERIFY_FAILED, file_present false
  - W6 마감 만료 → TIME_LIMIT_EXCEEDED, file_present true
  - file_present는 각 사례의 실제 상태와 N5.7 규칙으로 정한다. 모든 실패에서 true를 강제하지 않는다.
- X6 내부 예외 (N5.10a):
  - 각 단계의 seam RuntimeError(메시지에 LEAK 표식 포함) → EXPORT_INTERNAL_ERROR, 그리고 그 단계 FAILED와 이후 단계 NOT_REACHED. 대상 단계:
    - E1, E2 (모두 NOT_REACHED)
    - E3 (path)
    - prefix 통과 직후 selected 시작 전 (selected)
    - E5 중 (selected, prefix_check null)
    - selected 통과 직후·rehash 반환 전 (rehash, prefix_check null)
    - rehash 반환 뒤 (rehash, prefix_check는 반환값)
    - E7 (values, prefix_check MATCHED, observed 있음)
    - E8 (write, write null)
    - W1·W2·W3 (write, write 객체)
    - W4 중 비CreateNewError (write, final_created·tmp_leftover null)
    - W5 (verify)
  - 위 모든 사례가 N5.10a이고, N4 1단계 검증을 통과하는지(최소 문서로 후퇴하지 않는지) 확인한다.
  - 공통 확인: stdout은 canonical 문서 하나, stderr는 빈 바이트, LEAK 표식 없음. write가 있으면 실제와 같다.
  - 값 불변식 seam(profiles.values가 lf 0 또는 bytes 0을 반환) → EXPORT_INTERNAL_ERROR, selected FAILED, observed null. 실제 extract 결과가 아니라 내부 불변식 위반으로 분류한다.
- X6b 최소 내부 오류 (N5.10b·c):
  - E0 중 예외 seam → N5.10b, write null
  - W1 이후 check_export_document 실패 seam → N5.10b, write 객체(created_dirs null, 나머지는 상태값)
  - E3 이전 check_export_document 실패 seam → N5.10b, write null
  - check_minimal_internal_document 실패 seam → N5.10c, write의 다섯 값 null
  - 기존 명령은 RuntimeError seam에서 기존처럼 예외를 전파한다(대표 1건).
- X7 문서 검증 (check_export_document): 아래 각각이 ValueError다.
  - 키 추가·누락, 고정값, 표 밖 status, detail 불일치, exit_code·error 불일치
  - checks 형태 위반(FAILED 뒤 PASSED, FAILED 2개 등), 단계와 status 불일치(N5.8)
  - target 규칙(N5.6 prefix_check 조합 포함), observed 조건(rehash 미통과인데 값 있음, lf 0, lf > bytes), expected 범위
  - write 조건(null이어야 할 때 객체, 객체여야 할 때 null, 키·타입), created_dirs 부분열 위반
  - file 조건, EXPORTED 필요조건 각각(created_dirs에 DIR_REL 없음 포함)
  - bool이 정수 자리에 있음, 정수가 bool 자리에 있음
  - 반대로 N5.9, N5.10a(각 단계 사례), N5.10b 형태는 통과한다.
- X8 누출: 모든 상태에서 본문 LEAK 표식, 비ASCII 합성 값, 절대 경로, 예외 텍스트가 stdout·stderr에 없다.
- X9 재시도·삭제 없음:
  - 실패 뒤 같은 인자로 다시 호출하면, 쓰기 중 디렉터리가 생겼던 경우 EXPORT_EXISTS다.
  - 남은 파일의 바이트가 바뀌지 않는다.
  - 성공 뒤 같은 인자로 다시 호출하면 EXPORT_EXISTS이고 body.txt 바이트가 불변이다.
- X10 handle: 세션 handle과 내보낸 파일 handle이 모든 경로(내부 오류 포함)에서 닫힌다(diagnose.open 추적 seam).
- X11 상수:
  - EXPORT_OPTIONS, EXPORT_SCHEMA, EXPORT_ROOT, 파일명 body.txt
  - EXPORT_DETAILS 키가 DETAILS, PRECHECK_DETAILS, DIAGNOSE_DETAILS, CANDIDATES_DETAILS와 서로소
  - N5.4 표 전체와 detail 문구

tests/test_controlled_read_export_guard.py
- X12 판정:
  - ASK: 정확한 형태(세 profile, N 1·67108864, B 1·1048576, L 1·L = B, task 64자, attempt 001·999, tool_result selector) → ask, rule controlled-read, reason 고정 문구
  - DENY(controlled-read-form): 옵션 순서 변경, 누락, 중복, 추가 토큰, --output 같은 경로 인자 추가, :text 없는 selector, :text:100, B 1048577·0·앞자리 0, L > B, L 0, N 0·67108865, 대문자 SHA, 63·65자 SHA, 따옴표, 탭, = 형태, 끝 공백, 다른 실행 파일 경로, -mmoneylab, -Bm, .__main__, 대문자 EXPORT, PowerShell 도구
  - 기존 run, status, precheck, diagnose, candidates 형태의 판정과 reason은 그대로다.
- X13 hook 프로세스: ASK는 exit 0과 JSON(permissionDecision ask, reason 고정 문구), DENY는 exit 2와 stderr의 controlled-read-form, stdout 빈 바이트다.

## FILE_FORMAT

- A 2개(파일 전체):
  - UTF-8 strict, BOM 없음, CR 없음, 탭·U+00A0·U+FEFF 없음, 줄 끝 공백 없음
  - 파일 끝 LF 정확히 1개, 비ASCII 바이트 0개
- M 4개:
  - 추가·변경 줄은 UTF-8 strict이고, 탭·U+00A0·U+FEFF·CR이 없고, 줄 끝 공백이 없다.
  - 파일 전체는 BOM이 없고, CRLF를 LF로 바꾼 뒤 남는 CR이 0이며, 끝이 LF다.
- 비ASCII 바이트 검사는 Grep 도구(내용 모드, 패턴 [^ -~])로 A 2개에 한다. 기대값은 0건이다. 이 패턴은 탭도 잡으며, 탭도 금지 대상이다.

## INLINE_CHECKS (읽기 전용 확인문, 고정 원문, 파일로 저장하지 않음)

공통:
- Bash 독립 호출 1회. 셸 명령의 <SOURCE> 자리에 아래 Python 소스 블록 내용을 글자 그대로(첫 줄부터 마지막 줄까지, 앞뒤 공백 줄 없이) 넣는다. 소스에는 작은따옴표와 역슬래시가 없다.
- <PY>: WS-A에서는 C:/MoneyLab-auto-15/.venv/Scripts/python.exe, WS-B부터는 C:/MoneyLab-auto-18/.venv/Scripts/python.exe
- 이 확인문은 읽기 전용이다. 디렉터리 생성은 MKD 절의 mkdir로만 한다.
- 발행 전 검증 범위: 이 소스들은 AUTO-15 C1(73223fc53b4dcaf33e1e13263a9382eab68d406e)의 INLINE_CHECKS 원문을 옮긴 것이다. 0.1 검토본의 두 소스는 사용자가 구문 분석 통과를 확인했다(실행 검증 아님). 0.2의 소스 텍스트는 0.1과 같다(작성 후 diff로 대조).

### PS (경로 상태)

셸 명령:

<PY> -I -B -c '<SOURCE>' <경로1> [<경로2> …]

Python 소스:

```python
import os, stat, sys
for p in sys.argv[1:]:
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        print(p, "PATH_STATE=ABSENT")
        continue
    except OSError as exc:
        print(p, "PATH_STATE=QUERY_ERROR", type(exc).__name__)
        raise SystemExit(2)
    attrs = getattr(st, "st_file_attributes", 0)
    if stat.S_ISLNK(st.st_mode):
        kind = "LINK"
    elif attrs & 1024:
        kind = "REPARSE"
    elif stat.S_ISDIR(st.st_mode):
        kind = "DIRECTORY"
    elif stat.S_ISREG(st.st_mode):
        kind = "FILE"
    else:
        kind = "OTHER"
    print(p, "PATH_STATE=" + kind)
```

- 출력: 인자마다 "<경로> PATH_STATE=<ABSENT|DIRECTORY|FILE|LINK|REPARSE|OTHER>"이다. lstat 오류는 "<경로> PATH_STATE=QUERY_ERROR <예외 이름>"과 종료 코드 2다.
- 허용 인자(슬래시 절대 경로, 이 목록만):
  - C:/MoneyLab-auto-18
  - C:/MoneyLab-auto-18/.venv (WS-A3 한정)
  - C:/MoneyLab-auto-18/docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT
  - C:/MoneyLab-auto-18/docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/WORK_ORDER.md
  - C:/MoneyLab-auto-18/data, C:/MoneyLab-auto-18/data/processed, C:/MoneyLab-auto-18/data/processed/auto18, C:/MoneyLab-auto-18/data/processed/auto18/preserve
  - RECORDS의 각 기록 파일(C:/MoneyLab-auto-18/ 접두 절대 경로)
- 판정:
  - 기대 ABSENT는 ABSENT, 기대 DIRECTORY는 DIRECTORY여야 한다.
  - LINK, REPARSE, OTHER, 기대와 다른 FILE·DIRECTORY, QUERY_ERROR, 종료 코드 2, 예외 출력은 STOP이다.
  - 재시도하거나 다른 방법으로 확인하지 않는다.

### MKD

- 생성 허용 경로(이 순서): C:/MoneyLab-auto-18/data -> C:/MoneyLab-auto-18/data/processed -> C:/MoneyLab-auto-18/data/processed/auto18 -> C:/MoneyLab-auto-18/data/processed/auto18/preserve
- 각 경로: PS가 DIRECTORY면 그대로 쓴다. ABSENT면 독립 호출 mkdir <경로>(-p 없음) 1회 뒤 PS로 DIRECTORY를 확인한다. 그 밖은 STOP이다.

### FMT (형식, 모드 new, changed, added)

셸 명령:

<PY> -I -B -c '<SOURCE>' <new|changed|added> <파일1> [<파일2> …]

Python 소스:

```python
import sys
LF, CR, TAB, SP = bytes([10]), bytes([13]), bytes([9]), bytes([32])
NBSP, FEFF = bytes([194, 160]), bytes([239, 187, 191])
NOEOL = bytes([92]) + b" No newline at end of file"
def bad_utf8(data):
    try:
        data.decode("utf-8", "strict")
        return 0
    except UnicodeDecodeError:
        return 1
def line_report(lines):
    return (sum(bad_utf8(x) for x in lines), sum(x.count(TAB) for x in lines), sum(x.count(NBSP) for x in lines),
            sum(x.count(FEFF) for x in lines), sum(x.count(CR) for x in lines),
            sum(1 for x in lines if x.endswith(SP) or x.endswith(TAB)))
def hunk_count(token):
    return int(token.split(b",")[1]) if b"," in token else 1
if len(sys.argv) < 3 or sys.argv[1] not in ("new", "changed", "added"):
    print("USAGE_ERROR")
    raise SystemExit(2)
mode, names = sys.argv[1], sys.argv[2:]
failed = 0
for name in names:
    with open(name, "rb") as handle:
        raw = handle.read()
    if mode == "new":
        body = raw[:-1] if raw.endswith(LF) else raw
        values = line_report(body.split(LF))
        final_ok = raw.endswith(LF) and not raw.endswith(LF + LF)
        ok = values == (0, 0, 0, 0, 0, 0) and final_ok
        print(name, "UTF8_BAD_LINES=%d TAB=%d NBSP=%d FEFF=%d CR=%d TRAILING=%d" % values,
              "FINAL_LF=" + ("YES" if final_ok else "NO"))
    elif mode == "changed":
        norm = raw.replace(CR + LF, LF)
        bom = raw.startswith(FEFF)
        lone_cr = norm.count(CR)
        final_ok = norm.endswith(LF)
        ok = not bom and lone_cr == 0 and final_ok
        print(name, "BOM=" + ("YES" if bom else "NO"), "LONE_CR=%d" % lone_cr,
              "FINAL_LF=" + ("YES" if final_ok else "NO"))
    else:
        lines = raw.split(LF)
        added = []
        hunks = 0
        noeol = 0
        malformed = 0
        i = 0
        while i < len(lines):
            line = lines[i]
            i += 1
            if not line.startswith(b"@@ -"):
                continue
            parts = line.split(SP)
            if len(parts) < 4 or not parts[1].startswith(b"-") or not parts[2].startswith(b"+") or parts[3] != b"@@":
                malformed += 1
                break
            hunks += 1
            old_left, new_left = hunk_count(parts[1]), hunk_count(parts[2])
            while old_left or new_left:
                if i >= len(lines):
                    malformed += 1
                    break
                body = lines[i]
                i += 1
                if body == NOEOL:
                    noeol += 1
                elif body.startswith(b"-") and old_left:
                    old_left -= 1
                elif body.startswith(b"+") and new_left:
                    new_left -= 1
                    added.append(body[1:])
                else:
                    malformed += 1
                    break
            while i < len(lines) and lines[i] == NOEOL:
                noeol += 1
                i += 1
        values = line_report(added)
        ok = values == (0, 0, 0, 0, 0, 0) and noeol == 0 and malformed == 0 and hunks > 0
        print(name, "HUNKS=%d ADDED_LINES=%d" % (hunks, len(added)),
              "UTF8_BAD_LINES=%d TAB=%d NBSP=%d FEFF=%d CR=%d TRAILING=%d" % values,
              "NO_EOL_MARKERS=%d MALFORMED=%d" % (noeol, malformed))
    failed += not ok
print("RESULT=" + ("PASS" if failed == 0 else "FAIL"))
raise SystemExit(3 if failed else 0)
```

- 판정:
  - RESULT=PASS이고 표시된 종료 코드가 없거나 0이면 통과다.
  - RESULT=FAIL·종료 코드 3은 위반이며 STOP이다(자동 수정 없음).
  - 종료 코드 1·2, traceback, RESULT 누락, USAGE_ERROR는 STOP이다.
  - added 모드에서 HUNKS=0이면 FAIL이다.
- 허용 인자(SESSION_ROOT 기준 상대 경로): new = A 2개, changed = M 4개, added = data/processed/auto18/added.diff
- FMT는 ASCII 여부를 검사하지 않는다. ASCII는 FILE_FORMAT의 Grep으로 따로 확인한다.

## AUDIT_METHOD

- W(원바이트): sha256sum <path>. 작업 파일 그대로의 바이트다.
- O(Git blob OID): git -C C:/MoneyLab-auto-18 hash-object -- <path>(-w 금지).
  - index는 git -C C:/MoneyLab-auto-18 rev-parse :<path>, 커밋은 git -C C:/MoneyLab-auto-18 rev-parse HEAD:<path>와 대조한다.
  - W와 O는 서로 대조하지 않는다.
- AUDIT_SET: PRECOMMIT_AUDIT에서 확정한 6개의 (경로, W, O)다. COMMIT·CLEAN_COMMIT_E2E는 O로, 작업 파일 불변은 W로 대조한다.
- 모든 Bash 호출은 독립 명령 하나다. 체인·파이프·리디렉션은 금지이며, 예외는 RECORDS 원문뿐이다.
- 큰 출력과 백그라운드 결과는 OBSERVATION_LIMITS의 Read 절차를 따른다.

## RECORDS (TARGET_WORKTREE 아래 ignored, create-new)

- ignore 확인: git -C C:/MoneyLab-auto-18 check-ignore -v -- data/processed/auto18/x -> 한 줄, source .gitignore, pattern이 !로 시작하지 않음. 아니면 STOP이다.
- 각 파일은 쓰기 직전에 PS로 ABSENT를 확인한다. 아래 원문만 허용한다.
  - R1–R5와 P3–P6은 작업 위치 C:/MoneyLab-auto-18에서 실행한다.
  - P1·P2는 WS-A4에서 절대 경로로 실행한다.
  - R1: set -C && .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider --collect-only -q > data/processed/auto18/collect_base.txt
  - R2: set -C && .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider --collect-only -q > data/processed/auto18/collect_precommit.txt
  - R3: set -C && git diff --no-index -U0 -- data/processed/auto18/collect_base.txt data/processed/auto18/collect_precommit.txt > data/processed/auto18/collect_diff.txt
  - R4: set -C && git diff --stat 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 > data/processed/auto18/diff_stat.txt
  - R5: set -C && git diff -U0 --no-color --no-ext-diff --no-renames 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 -- src/moneylab/controlled_read/diagnose.py src/moneylab/controlled_read/__main__.py .claude/hooks/guard.py docs/agent_workflow.md > data/processed/auto18/added.diff
  - P1: set -C && git -C C:/MoneyLab-auto-18 worktree list --porcelain > C:/MoneyLab-auto-18/data/processed/auto18/preserve/worktrees_s1.txt
  - P2: set -C && git -C C:/MoneyLab-auto-18 for-each-ref "--format=%(objectname) %(refname) %(symref)" refs/heads refs/remotes refs/tags > C:/MoneyLab-auto-18/data/processed/auto18/preserve/refs_s1.txt
  - P3: set -C && git -C C:/MoneyLab-auto-18 worktree list --porcelain > data/processed/auto18/preserve/worktrees_s2.txt
  - P4: set -C && git -C C:/MoneyLab-auto-18 for-each-ref "--format=%(objectname) %(refname) %(symref)" refs/heads refs/remotes refs/tags > data/processed/auto18/preserve/refs_s2.txt
  - P5: set -C && git -C C:/MoneyLab-auto-18 worktree list --porcelain > data/processed/auto18/preserve/worktrees_s3.txt
  - P6: set -C && git -C C:/MoneyLab-auto-18 for-each-ref "--format=%(objectname) %(refname) %(symref)" refs/heads refs/remotes refs/tags > data/processed/auto18/preserve/refs_s3.txt
- 기록 내용 전체는 채팅에 내지 않는다. sha256, 줄 수, 판정만 보고한다.
- 기존 기록은 덮어쓰기·삭제·재생성하지 않는다. 위 목록 밖의 기록·로그 파일은 만들지 않는다.
- REUSE (감사 뒤 수정에 따른 기록 재사용):
  - IMPLEMENTATION 후퇴로 ALLOWED 파일이 바뀐 뒤 PRECOMMIT_AUDIT를 다시 할 때, 기존 R2–R5는 다시 만들 수 없다(create-new).
  - 재사용 조건(모두 충족):
    - 각 기록의 sha256이 생성 때와 같다.
    - 바뀐 파일과 줄이 보고된다.
    - 그 변경이 R2·R3에서는 시험 정의·매개변수·수집 구조를, R4·R5에서는 M 4개를 바꾸지 않는다는 근거가 보고된다.
    - 관리자의 명시적 수락이 있다.
  - 하나라도 충족하지 못하면 해당 감사 항목은 STOP하고 ERRATA(새 기록 이름 허용)를 기다린다.

## PRESERVE_RULES

- 직접 확인(WS-A1, WS-A4, PUSH, POST_MERGE_AUDIT): PRESERVED_WORKTREES 다섯 곳 각각에 독립 호출로 다음 두 명령을 실행한다. HEAD·tree가 Metadata와 같고 status가 빈 출력이어야 한다.
  - git -C <wt> rev-parse HEAD HEAD^{tree}
  - git -C <wt> status --porcelain=v1 --untracked-files=all
- 기준 s1: WS-A4에서 새 worktree를 만든 뒤 기록한 P1·P2
- 비교(독립 호출, 출력 원문으로 판정):
  - s2: git -C C:/MoneyLab-auto-18 diff --no-index -- data/processed/auto18/preserve/worktrees_s1.txt data/processed/auto18/preserve/worktrees_s2.txt
  - s2: git -C C:/MoneyLab-auto-18 diff --no-index -- data/processed/auto18/preserve/refs_s1.txt data/processed/auto18/preserve/refs_s2.txt
  - s3: 같은 형태로 s1과 s3을 2회 비교
- s2(PUSH 뒤) 허용 차이(이것뿐):
  - worktree 목록: worktree C:/MoneyLab-auto-18 블록의 "HEAD 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6"이 "HEAD <I>"로 바뀜
  - refs: refs/heads/codex/auto-18-controlled-read-export 줄의 objectname이 base에서 I로 바뀜
  - refs: "<I> refs/remotes/origin/codex/auto-18-controlled-read-export " 한 줄 추가
- s3(fetch 뒤) 허용 차이: s2의 차이 전부와 다음뿐
  - refs/remotes/origin/main 줄의 objectname이 base에서 M으로 바뀜
  - refs/remotes/origin/HEAD 줄: s1에 있었다면 symref 열 refs/remotes/origin/main은 그대로이고 objectname만 base에서 M으로 바뀜. s1에 없었다면 s3에도 없어야 함
- 그 밖의 worktree·ref 추가·삭제·변경은 STOP이다. git diff 출력의 줄바꿈 변환 경고(LF→CRLF)는 판정에 쓰지 않고 보고만 한다.

## COLLECT_RULES

- WS-B7(R1 뒤):
  - Grep 도구(개수 모드)로 R1의 ID 줄 수(:: 포함 줄)를 센다.
  - Grep 도구(내용 모드, 패턴 collected)로 요약 줄을 읽어 selected·total·deselected를 기록한다.
  - ID 줄 수 = selected, total = selected + deselected여야 한다. 어긋나면 STOP이다.
- PRECOMMIT(R2·R3 뒤), 모두 만족해야 통과:
  - R2에서도 ID 줄 수 = selected, total = selected + deselected (요약 줄은 같은 패턴 collected로 읽는다)
  - R3에서 -로 시작하는 ID 줄(:: 포함)은 0개(기존 ID 제거·변경 없음)
  - R3에서 +로 시작하는 ID 줄은 모두 tests/test_controlled_read_export.py:: 또는 tests/test_controlled_read_export_guard.py::로 시작한다
  - precommit selected = base selected + |추가 ID|이고, deselected는 base와 같다. 요약 줄의 실행 시간 변화는 ID 변화로 세지 않는다
  - 추가 ID 안에 중복이 없다
- 위반은 STOP이며, 허용 범위를 넓혀 해석하지 않는다.

## WS_A (PART=WORKTREE, SETUP_SESSION_ROOT 세션, 모두 독립 호출)

- WS-A1:
  - pwd -W -> C:/MoneyLab-auto-15
  - git -C C:/MoneyLab-auto-15 rev-parse HEAD -> b43dda998ab869c2a785c13ed3d705d392529959
  - git -C C:/MoneyLab-auto-15 status --porcelain=v1 --untracked-files=all -> 빈 출력
  - N1 git -C C:/MoneyLab-auto-15 ls-remote origin refs/heads/main -> 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 와 refs/heads/main
  - N2 git -C C:/MoneyLab-auto-15 ls-remote origin refs/heads/codex/auto-18-controlled-read-export -> 빈 출력
  - git -C C:/MoneyLab-auto-15 cat-file -t 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 -> commit
  - git -C C:/MoneyLab-auto-15 rev-parse 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6^{tree} -> ac95899cdcf1eeab594753fd770c35cc78ad79f0
  - git -C C:/MoneyLab-auto-15 show-ref --verify --quiet refs/heads/codex/auto-18-controlled-read-export -> 표시된 Exit code 1
  - PS C:/MoneyLab-auto-18 -> ABSENT
  - PRESERVE 직접 확인(다섯 곳)
- WS-A2: git -C C:/MoneyLab-auto-15 worktree add -b codex/auto-18-controlled-read-export C:/MoneyLab-auto-18 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 (1회)
  - 확인:
    - git -C C:/MoneyLab-auto-18 rev-parse HEAD HEAD^{tree} -> base, CANONICAL_BASE_TREE
    - git -C C:/MoneyLab-auto-18 status --porcelain=v1 --untracked-files=all -> 빈 출력
    - PS C:/MoneyLab-auto-18/docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT -> ABSENT
- WS-A3:
  - git -C C:/MoneyLab-auto-18 check-ignore -v -- .venv/x -> source .gitignore, pattern이 !로 시작하지 않는 한 줄
  - PS C:/MoneyLab-auto-18/.venv -> ABSENT
  - C:/MoneyLab-auto-15/.venv/Scripts/python.exe -m venv C:/MoneyLab-auto-18/.venv (1회)
  - C:/MoneyLab-auto-18/.venv/Scripts/python.exe --version -> Python 3.14.8
- WS-A4:
  - git -C C:/MoneyLab-auto-18 check-ignore -v -- data/processed/auto18/x -> 통과
  - MKD(PS의 <PY>는 WS-A 값)
  - P1, P2 생성(각 쓰기 직전 PS ABSENT) 후 각 sha256sum과 줄 수 보고
  - PRESERVE 직접 확인(다섯 곳)
- 보고 후 멈춘다. 사용자가 C:/MoneyLab-auto-18에서 새 세션을 시작한다.

## WS_B (PART=C1_ENV, SESSION_ROOT 새 세션, 모두 독립 호출)

- WS-B1:
  - pwd -W -> C:/MoneyLab-auto-18
  - git -C C:/MoneyLab-auto-18 rev-parse HEAD HEAD^{tree} -> base, CANONICAL_BASE_TREE
  - git -C C:/MoneyLab-auto-18 branch --show-current -> codex/auto-18-controlled-read-export
  - git -C C:/MoneyLab-auto-18 status --porcelain=v1 --untracked-files=all -> 빈 출력
  - git -C C:/MoneyLab-auto-18 diff --cached --name-status -> 빈 출력
  - .venv/Scripts/python.exe --version -> Python 3.14.8
  - RECORDS의 ignore 확인
- WS-B2:
  - H1: 사용자 /status·/hooks 화면은 실제로 전달받은 범위만 기록하고, 없으면 미확인이다.
  - H2: Read C:/MoneyLab-auto-18/.claude/settings.json으로 hook 선언을 확인한다.
  - H4는 미확인으로 기록한다.
- WS-B3 (계약 파일 최초 작성):
  - sha256sum <WO_SOURCE> = WO_SHA256
  - PS C:/MoneyLab-auto-18/docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/WORK_ORDER.md -> ABSENT
  - Read로 WO_SOURCE를 끝까지 읽고(필요하면 offset으로 나눠), Write 1회로 docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/WORK_ORDER.md를 쓴다.
  - sha256sum docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/WORK_ORDER.md = WO_SHA256
  - WS-B3-FAIL (최초 작성 실패 처리):
    - 해시가 다르면 STOP한다. 작성한 파일을 다시 쓰거나 고치거나 지우지 않는다(Write 재시도 금지).
    - 복구는 사용자가 Claude 밖(일반 셸 등)에서 WO_SOURCE를 대상 경로 C:/MoneyLab-auto-18/docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/WORK_ORDER.md로 복사해 덮어쓰는 절차다.
    - 사용자가 재진입 승인을 주면 다음을 확인한 뒤 WS-B4부터 진행하고, 이탈로 기록한다: HEAD·tree, staged 0, untracked가 그 파일 하나뿐, WO_SOURCE와 작업 파일의 sha256 일치
- WS-B4 C1:
  - git -C C:/MoneyLab-auto-18 add -- docs/tasks/AUTO-18-CONTROLLED-READ-EXPORT/WORK_ORDER.md
  - git -C C:/MoneyLab-auto-18 diff --cached --name-status -> A와 그 경로 한 줄
  - git -C C:/MoneyLab-auto-18 diff --cached --check -> 빈 출력
  - git -C C:/MoneyLab-auto-18 hash-object -- <그 경로> = git -C C:/MoneyLab-auto-18 rev-parse :<그 경로>
  - git -C C:/MoneyLab-auto-18 commit -m "docs(task): add AUTO-18-CONTROLLED-READ-EXPORT work order" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (1회)
  - 확인:
    - git -C C:/MoneyLab-auto-18 rev-list --parents -n 1 HEAD -> <C1> <base>
    - git -C C:/MoneyLab-auto-18 rev-parse HEAD^{tree}
    - git -C C:/MoneyLab-auto-18 show --name-status --format= HEAD -> A 1개
    - git -C C:/MoneyLab-auto-18 rev-parse HEAD:<그 경로> = 위 OID
    - status 빈 출력
  - 승인 창은 ASK_UNVERIFIED일 수 있다.
- WS-B5 설치(N3, N4, 각 1회):
  - .venv/Scripts/python.exe -m pip install --no-binary=mypy --no-cache-dir -r requirements-dev.txt
  - .venv/Scripts/python.exe -m pip install -e . --no-deps
- WS-B6 (하나라도 다르면 STOP):
  - .venv/Scripts/python.exe -m pip check -> No broken requirements found.
  - .venv/Scripts/python.exe -m mypy --version -> mypy 2.4.0 (compiled: no)
  - .venv/Scripts/python.exe -m ruff --version -> ruff 0.17.2
  - .venv/Scripts/python.exe -m pytest --version -> pytest 9.1.1
  - Read C:/MoneyLab-auto-18/.venv/Lib/site-packages/moneylab-0.3.0.dist-info/direct_url.json -> "editable": true, "url": "file:///C:/MoneyLab-auto-18"
- WS-B7:
  - MKD 재확인(네 경로 모두 PS DIRECTORY)
  - PS C:/MoneyLab-auto-18/data/processed/auto18/collect_base.txt -> ABSENT
  - R1 생성, sha256sum과 줄 수 보고
  - COLLECT_RULES의 WS-B7 항목 수행

## IMPLEMENTATION

- 쓰기: Edit·Write는 ALLOWED_FILES에만 한다. guard.py 편집 뒤에는 git -C C:/MoneyLab-auto-18 status --porcelain=v1로 hook 오류가 없는지 확인한다. 예상 밖 DENY나 hook 오류는 STOP이다.
- A 2개 작성 직후 Grep 도구(패턴 [^ -~])로 0건을 확인한다. 0건이 아니면 그 파일만 Edit로 고친다(FIX 1회로 집계).
- CHECK_COMMANDS (SESSION_ROOT, 각 독립 호출):
  - C1 .venv/Scripts/python.exe -m ruff check --no-cache --select E4,E7,E9,F src tests -> All checks passed!
  - C2 .venv/Scripts/python.exe -m ruff check --no-cache --select E4,E7,E9,F .claude/hooks/guard.py -> All checks passed!
  - C3a .venv/Scripts/python.exe -m mypy --cache-dir .venv/.mypy_cache -> Success: no issues found로 시작
  - C3b .venv/Scripts/python.exe -m mypy --cache-dir .venv/.mypy_cache src/moneylab/controlled_read -> Success: no issues found로 시작
  - C4 .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q tests/test_controlled_read_export.py tests/test_controlled_read_export_guard.py tests/test_controlled_read_candidates.py tests/test_controlled_read_candidates_guard.py tests/test_controlled_read_nontext.py tests/test_controlled_read_nontext_guard.py tests/test_controlled_read_diagnose.py tests/test_controlled_read_diagnose_guard.py tests/test_controlled_read_precheck.py tests/test_controlled_read_cli.py tests/test_controlled_read_selector.py tests/test_controlled_read_transcript.py tests/test_controlled_read_profiles.py tests/test_controlled_read_store.py tests/test_controlled_read_isolation.py tests/test_agent_guard.py tests/test_skills.py tests/test_repo_hygiene.py
  - C5 .venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q (백그라운드 실행 허용, 결과는 OBSERVATION_LIMITS의 Read 절차)
- 순서: C1–C3b -> C4 -> C5. C4 통과 전에는 C5를 실행하지 않는다. C5 통과가 IMPLEMENTATION_PASS 조건이다.
- 고치는 규칙:
  - 신규 시험·ALLOWED 안의 실패는 ALLOWED만 고친다.
  - 기존 시험(EX 0건)의 실패는 회귀이며 즉시 STOP한다. 원인 분석은 보고만 하고, 승인 없이 소스를 고쳐 계속하지 않는다.
  - 기대값을 구현 결과에 맞춰 완화하지 않는다.
  - X2의 lstat·fstat 동일성이 Windows에서 실패하면(U-4) 구현 판단으로 다른 동일성 방법을 고르지 않는다. 보고하고 STOP한다(계약 문제, ERRATA 필요).
- 예산:
  - 수행 시간 21600초(시험 시간 포함)
  - FIX 4회, C4 6회, C5 3회
  - 같은 실패 2회 연속이면 STOP. 수정 없이 같은 C5 실패를 반복하지 않는다.

## PRECOMMIT_AUDIT (읽기와 감사, 생성 기록은 R2–R5만)

1. 변경 집합:
   - git -C C:/MoneyLab-auto-18 diff --name-status 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6와 git -C C:/MoneyLab-auto-18 ls-files --others --exclude-standard로 PROTECTED를 판정한다.
   - tracked는 ALLOWED M 4개와 C1의 WORK_ORDER.md(A)뿐, untracked는 ALLOWED A 2개뿐이어야 한다.
   - git -C C:/MoneyLab-auto-18 diff --cached --name-status -> 빈 출력
2. git -C C:/MoneyLab-auto-18 diff --check -> 빈 출력. PS로 R4 대상 ABSENT를 확인한 뒤 R4를 만들고 sha256·줄 수를 보고한다.
3. DIFF_SHAPE: M 4개마다 git -C C:/MoneyLab-auto-18 diff 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 -- <path>를 단독 호출로 읽는다. 위반은 STOP이다.
   - diagnose.py: 추가 줄만(- 줄 0개)
   - __main__.py: _export와 run() 분기만
   - guard: N7의 상수 1개와 분기 1개만
   - 문서: N7만
4. CODE_READ (Read로 해당 함수를 끝까지 읽고, 줄 위치와 함께 판정):
   - E3·E9가 쓰기 전이고 W1 이전에 디렉터리를 만들지 않는다.
   - E3b·E9b가 DIR_REL의 부모를 디렉터리로 검사하고, W2a·W2b가 DIR_REL의 존재와 디렉터리 여부를 검사한다(DIRCHECK).
   - 검사 실패를 다른 API로 다시 따라가지 않는다.
   - E5 계산값이 E6 통과 전에는 문서에 들어가지 않는다. E7이 E6 뒤에 있다.
   - 값 불변식(lf·bytes 범위) 위반이 내부 오류로 분류된다.
   - current_stage 경계 규칙과 내부 예외의 checks 기록이 N4와 같다.
   - E8과 W3의 마감 확인이 쓰기 직전에 있다.
   - W4 실패에서 final_created·tmp_leftover를 CreateNewError 값 그대로 쓴다.
   - W5의 순서가 lstat(require_regular=True) → open "rb" → fstat(handle.fileno()) 대조 → 크기·해시·LF다.
   - W6 만료가 성공이 아니다.
   - file_present 판정이 N5.7과 같다.
   - N4의 세 단계 내부 오류 처리에 재귀 검증이 없다.
   - 기록 함수 호출과 삭제 호출이 없다. handle이 닫힌다.
   - check_export_document가 N5 전체 규칙을 검사하고 출력 전에 호출된다.
   - 근거는 이 읽기와 X2–X10 결과를 함께 쓴다.
5. SIGNATURE: Grep 도구로 src 아래에서 다음을 확인한다.
   - parse_export, check_export_document, check_minimal_internal_document, EXPORT_ROOT, EXPORT_INTERNAL_UNKNOWN 정의가 diagnose.py에 하나씩 있다.
   - __main__.py의 run()에 export 분기가 정확히 한 줄 있다.
6. skip·xfail: Grep 도구로 A 2개에서 pytest.mark.skip, skipif, xfail, pytest.skip(, pytest.xfail( -> 0건
7. collect: PS로 R2 대상 ABSENT -> R2. PS로 R3 대상 ABSENT -> R3. R3를 Read(100줄씩, 최대 30회)로 열고 COLLECT_RULES PRECOMMIT을 판정한다.
8. FMT: PS로 R5 대상 ABSENT -> R5. 다음 셋을 각각 독립 호출하며, 셋 다 RESULT=PASS여야 한다.
   - FMT added data/processed/auto18/added.diff
   - FMT changed <M 4개>
   - FMT new <A 2개>
9. SYNTHETIC_ESCAPE_AUDIT: Grep 도구(내용 모드, 패턴 [^ -~])로 A 2개가 0건인지 확인한다. A 2개를 Read로 끝까지 읽어, 비ASCII 합성 입력이 N-이름 또는 U-8자리 이스케이프로만 쓰였는지 줄 위치와 함께 판정한다. 위반·누락·모호함은 STOP이다.
10. AUDIT_SET 확정: 6개 각각 sha256sum <path>와 git -C C:/MoneyLab-auto-18 hash-object -- <path>를 독립 호출하고, 경로와 전체 값으로 보고한다.
11. 감사 끝에 6개의 W를 다시 계산해 10번과 같은지 확인한다.

## COMMIT

- git -C C:/MoneyLab-auto-18 add -- src/moneylab/controlled_read/diagnose.py src/moneylab/controlled_read/__main__.py .claude/hooks/guard.py docs/agent_workflow.md tests/test_controlled_read_export.py tests/test_controlled_read_export_guard.py (1회, 줄바꿈 변환 경고는 보고만)
- git -C C:/MoneyLab-auto-18 diff --cached --name-status -> M 4, A 2이고 경로가 ALLOWED와 같음
- git -C C:/MoneyLab-auto-18 rev-parse :src/moneylab/controlled_read/diagnose.py :src/moneylab/controlled_read/__main__.py :.claude/hooks/guard.py :docs/agent_workflow.md :tests/test_controlled_read_export.py :tests/test_controlled_read_export_guard.py -> AUDIT_SET의 O와 순서대로 같음
- git -C C:/MoneyLab-auto-18 diff --cached --check -> 빈 출력
- git -C C:/MoneyLab-auto-18 commit -m "feat(automation): add controlled_read export subcommand" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" (1회)
- 확인:
  - git -C C:/MoneyLab-auto-18 rev-list --parents -n 1 HEAD -> <I> <C1>
  - git -C C:/MoneyLab-auto-18 rev-parse HEAD^{tree}
  - git -C C:/MoneyLab-auto-18 show --name-status --format= HEAD -> 6개
  - git -C C:/MoneyLab-auto-18 rev-parse HEAD:<경로1> … HEAD:<경로6> -> O
  - status·cached 빈 출력
- 승인 창은 ASK_UNVERIFIED일 수 있다.

## CLEAN_COMMIT_E2E

- git -C C:/MoneyLab-auto-18 rev-parse HEAD -> I, status·cached 빈 출력
- git -C C:/MoneyLab-auto-18 rev-parse HEAD:<경로1> … HEAD:<경로6> -> O
- C4를 1회 실행한다. 구현 예산과 따로 기록한다. 600초 도구 한도를 넘으면 백그라운드로 이어지며, 결과는 그 호출의 결과 파일 하나를 Read로 연다.
- 실행 뒤 rev-parse HEAD HEAD^{tree}, branch --show-current, status가 그대로여야 한다.
- 이것은 새 checkout 재현성 검증이 아니다.

## PUSH

- N5 git -C C:/MoneyLab-auto-18 ls-remote origin refs/heads/main -> base
- N6 git -C C:/MoneyLab-auto-18 ls-remote origin refs/heads/codex/auto-18-controlled-read-export -> 빈 출력
- N7 git -C C:/MoneyLab-auto-18 push -u origin codex/auto-18-controlled-read-export (1회, force 없음. 결과가 불명확하면 재실행하지 않음)
- N8 git -C C:/MoneyLab-auto-18 ls-remote origin refs/heads/codex/auto-18-controlled-read-export -> I
- PS로 P3·P4 대상 ABSENT -> P3, P4 생성 -> PRESERVE s2 판정 -> PRESERVE 직접 확인(다섯 곳)

## PR_CI

- N9 git -C C:/MoneyLab-auto-18 ls-remote origin refs/heads/main -> base
- N10 git -C C:/MoneyLab-auto-18 ls-remote origin refs/heads/codex/auto-18-controlled-read-export -> I
- N11 gh pr list -R swk3169/MoneyLab --head codex/auto-18-controlled-read-export --base main --state open --json number,headRefOid -> []
- N12 gh pr create -R swk3169/MoneyLab --base main --head codex/auto-18-controlled-read-export --title "<승인 제목>" --body "<승인 본문>" (1회, 임시 파일 없음, 본문 구분자 제외)
- N13 gh pr view <N> -R swk3169/MoneyLab --json number,state,isDraft,baseRefName,headRefName,headRefOid,commits,files,mergeable -> OPEN, 비초안, base main, head 일치, headRefOid I, 커밋 2개(C1, I), 파일 7개(ALLOWED 6개와 WORK_ORDER.md)
- 조회 한도:
  - N14 gh pr checks <N> -R swk3169/MoneyLab 최대 40회
  - N15 gh run list -R swk3169/MoneyLab --branch codex/auto-18-controlled-read-export --json databaseId,headSha,name,status,conclusion 최대 10회
  - N16 gh run view <run> -R swk3169/MoneyLab --json jobs 최대 2회
  - N17 gh run view <run> -R swk3169/MoneyLab --job <linux job id> --log-failed 최대 1회(N15에서 run status completed와 headSha = I를 확인한 뒤에만)
- 같은 종류 조회의 간격은 60초 이상이다. 조회 없는 대기는 독립 sleep 60(백그라운드)만 허용하며, CI 시간에 포함한다.
- CI_STATES:
  - pytest pass -> REQUIRED_PASS
  - pytest fail·cancel -> STOP
  - pending -> 대기
  - Linux fail -> Linux 판정 대상
  - 표가 없거나 알 수 없는 응답 -> UNPARSED(최대 5줄 보고, 사용자 재개 대기)
  - 인증·통신·구문 오류 -> STOP
- Linux 판정:
  - N17 로그의 FAILURES 절 실패 ID 집합이 NONREQUIRED_CI_BASELINE의 부분집합이면 NO_NEW_LINUX_REGRESSION이다. 그 밖이거나 로그를 확보하지 못하면 STOP이다.
  - Linux pass면 N17을 생략한다.
  - N17 출력이 크면 그 호출이 알려준 결과 파일 하나만 Read로 연다.
- CI 시간: N12 직후부터 두 job의 최종 상태와 Linux 판정 끝까지 3600초 이하. 시작 시각은 N12 직후의 date -u로 측정하며, 측정 지연 가능성을 보고한다.

## MERGE

- N18 gh pr view <N> -R swk3169/MoneyLab --json state,isDraft,baseRefName,headRefName,headRefOid,commits,files,mergeable -> OPEN, 비초안, 일치, I, 커밋 2, 파일 7, MERGEABLE
- N19 gh pr checks <N> -R swk3169/MoneyLab 1회 -> REQUIRED_PASS, PR_CI와 같은 run·job, Linux 판정 유지
- N20 git -C C:/MoneyLab-auto-18 ls-remote origin refs/heads/main -> base
- N21 git -C C:/MoneyLab-auto-18 ls-remote origin refs/heads/codex/auto-18-controlled-read-export -> I
- N22 gh pr merge <N> -R swk3169/MoneyLab --merge --match-head-commit <I> (1회, --admin·--auto·--squash·--rebase·--delete-branch 금지). 출력이 없거나 종료 코드가 미표시여도 재실행하지 않는다.
- N23 gh pr view <N> -R swk3169/MoneyLab --json state,mergeCommit,mergedAt -> MERGED, M. 명령 출력과 사후 조회 증거를 구분해 보고한다.

## POST_MERGE_AUDIT

- N24 git -C C:/MoneyLab-auto-18 fetch origin main (1회)
- E-1 git -C C:/MoneyLab-auto-18 rev-parse origin/main -> M
- E-2 git -C C:/MoneyLab-auto-18 rev-list --parents -n 1 <M> -> 정확히 "<M> 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 <I>"
- E-3 git -C C:/MoneyLab-auto-18 merge-base 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 <I> -> base
- E-4 git -C C:/MoneyLab-auto-18 rev-parse <M>^{tree} <I>^{tree} -> 두 줄이 같음
- E-5 git -C C:/MoneyLab-auto-18 diff --name-only <I> <M> -> 빈 출력
- E-6 git -C C:/MoneyLab-auto-18 merge-tree --trivial-merge 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 <I> 3b1bfebf1f8e87d032d47c652e97fdaed301bdf6 -> 빈 출력이고 표시된 0이 아닌 종료 코드 없음(미표시는 그대로 기록)
  - E-2·E-3 중 하나라도 실패하면 E-6을 실행하지 않고 FAIL이다. --write-tree는 금지다.
- PS로 P5·P6 대상 ABSENT -> P5, P6 생성 -> PRESERVE s3 판정 -> PRESERVE 직접 확인(다섯 곳) -> TARGET_WORKTREE clean
- branch·worktree를 보존한다.

## COMPLETE

- 채팅 보고만 한다. 보고 항목:
  - base·C1·I·M의 SHA·parent·tree
  - E-1–E-6, preserve s2·s3
  - 시험·CI·Linux 판정, 예산
  - ASK 상태, 관측 한계, DEVIATIONS·ISSUES·PROPOSED_ERRATA
- 검증 한계:
  - 실제 세션 export는 수행하지 않았다.
  - 본문 열람·비교·후보 선택은 하지 않았다.
  - TOCTOU를 원자적으로 방지하지 않는다.
  - BaseException·강제 종료·stdout 실패에서는 문서가 없다.
  - Read·Grep 통제는 바꾸지 않았다(A′).
  - H1·H4
- 실제 후보 export(예: AUTO-19-FIRST-USE-EXPORT)와 본문 열람·비교는 별도 계약과 승인으로 한다. AUTO-08-FIRST-USE의 STOP을 유지한다.

## TIME_ACCOUNTING

- 수행 시간 = 측정 구간 합계 − 제외 구간 합계. 시각은 독립 호출 date -u +%Y-%m-%dT%H:%M:%SZ의 출력이다.
- 제외: 보고 직후부터 재개 메시지 뒤 첫 명령 직전까지의 사용자 재개 대기. 권한 창 대기는 실제로 따로 측정할 수 있을 때만 빼며, 못하면 포함하고 "보수적 상한"으로 기록한다.
- IMPLEMENTATION 21600초(후퇴 뒤 재개 시 이어서 집계), CI 3600초(PR_CI)

## NETWORK

- 이 문서의 N1–N24만, 해당 gate 승인으로, 적힌 횟수 안에서 쓴다.
- N3·N4(WS-B5)는 PyPI와 빌드 의존성 다운로드다. 실패하면 STOP하고 재시도하지 않는다.

## EXPECTED_ASK

- WS-A2 worktree add, WS-A3 venv 생성(나타나는 경우)
- PS·FMT 인라인 실행(나타나는 경우)
- WS-B3 WORK_ORDER.md Write(task-contract)
- .claude/hooks/guard.py·docs/agent_workflow.md Edit
- MKD의 mkdir(나타나는 경우)
- git commit 2회, git push, gh pr create, gh pr merge, pip install
- 목록 밖 ASK, 거절, 무응답은 STOP이다. DENY는 즉시 STOP이며 재시도·변형하지 않는다.

## FORBIDDEN_ACTIONS

- 실제 세션·debug·메모리·세션 JSONL·tool-results 열람(OBSERVATION_LIMITS의 결과 파일 1개 절차 제외)
- 실제 세션에서 export·candidates·diagnose·precheck·run·status 실행
- 실제 export 산출물 경로(저장소의 data/processed/controlled_read_export/)의 생성·열람·탐색 (합성 tmp_path 시험 제외)
- ALLOWED 밖·PROTECTED 변경, 기존 시험 변경, 시험 삭제, skip·xfail 추가
- guard N7 밖 변경, settings·hook 등록 변경, 명령 은닉·문자열 분할·설정 완화, guard가 검사하지 않는 경로로 옮겨 실행
- controlled_read를 import하는 인라인 코드, INLINE_CHECKS 밖의 인라인 코드, 스크립트 파일 작성·실행, 새 검사 프로그램, 시험만을 위한 상태 노출 API
- 명령 체인·파이프·리디렉션(RECORDS 원문 예외만)
- git add .·-A, --no-verify, amend, force push, reset·restore·stash·clean·rebase·cherry-pick·checkout, fetch --all·--prune, branch·worktree 삭제
- PRESERVED_WORKTREES의 변경과 그 파일 내용·기록·data 열람(PRESERVE_RULES의 git 조회와 WS-A3의 venv 생성용 인터프리터 실행만 예외)
- AUTO-08–AUTO-17 기록 변경, 연구 공개 백업 진행, 후보 선택·정본 판단

## STOP_CONDITIONS

- base·HEAD·tree·cwd·SETUP_EXECUTION_HEAD 불일치, WO 해시 불일치(WS-B3-FAIL 포함)
- 단계별 허용 상태 밖의 변경:
  - WS 완료부터 IMPLEMENTATION 시작 전까지: 0(ignored 기록·venv 제외)
  - IMPLEMENTATION: staged 0, tracked M 4개 안, untracked A 2개 안
  - PRECOMMIT_AUDIT: W 불변
  - COMMIT: add 뒤 commit 전 staged = 6개, commit 뒤 0
- EXIT_CRITERIA 미충족, 결과 불명, 허용 절차 밖으로 출력 잘림을 우회
- 기존 시험 실패(회귀), DIFF_SHAPE·CODE_READ·SIGNATURE 위반, PROTECTED diff, COLLECT_RULES 위반, FMT FAIL·오류, ASCII 검사 위반, PS 비기대 상태, REUSE 조건 불충족
- U-4 동일성 판정 실패(IMPLEMENTATION 절)
- 예산 초과(21600초, CI 3600초, 조회 횟수, FIX, 같은 실패 2회 연속)
- guard DENY, hook 오류, 목록 밖 ASK, 거절·무응답
- REQUIRED_FAIL, Linux 신규 실패·판정 불가, merge 사전 검증 실패, preserve 허용 밖 차이
- 계약 모순, 상위 규칙과의 충돌
- 관측 한계(OBSERVATION_LIMITS)는 STOP 조건이 아니다.
- 공통: 재시도·되돌리기·정리 없이 분류하고, 마지막 PASS 단계와 실제 HEAD·tree를 보고한 뒤 별도 승인을 기다린다.

## REQUIRED_EVIDENCE

- GIT_VERIFIABLE: SHA·parent·tree, 파일 집합, blob OID, merge parent 순서
- CLAUDE_REPORTED: 검사 판정 줄, W, PS·FMT·Grep 출력, collect·preserve 판정, CODE_READ·SIGNATURE 근거, pwd -W·date -u, 표시된 종료 코드 또는 미표시
- INDEPENDENT: 사용자 /status·/hooks 확인, GitHub CI 결과
- 관측하지 못한 승인 창은 ASK_UNVERIFIED다.

## REQUIRED_REPORT

- TASK_ID, GATE, WORK_ORDER_COMMIT, WORK_ORDER_SHA256
- cwd, HEAD·parent·tree, 변경 파일 집합, PROTECTED diff, clean, diff --check
- 판정 줄과 종료 코드 또는 미표시, ASK 상태, 예산, 관측 한계
- 증거 등급, PROPOSED_ERRATA, DEVIATIONS, ISSUES
- <GATE>_PASS = YES/NO, READY_FOR_<NEXT> = YES/NO

## UNRESOLVED (검토본 0.2 기준)

- U-1 TOCTOU (유지): E9와 W1–W4 사이, W4와 W5 사이의 경로 교체는 원자적으로 막지 못한다(감지 시도만 한다).
- U-2 범위 밖 종료 (유지): BaseException, 강제 종료, stdout 쓰기 실패에서는 문서가 없을 수 있다.
- U-3 읽기 통제 (유지, A′): 내보낸 파일의 Read·Grep·Bash 열람은 guard가 통제하지 않는다. 후속 열람 계약의 규율에 의존한다.
- U-4 st_ino 동일성 (유지): 새 파일에 대한 Windows의 lstat·fstat (st_dev, st_ino) 일치는 IMPLEMENTATION의 X2 오프라인 시험으로 확인한다. 실패하면 STOP이며 ERRATA가 필요하다.
- U-5 INLINE_CHECKS 소스 (부분 해소): 0.1의 두 소스는 사용자가 구문 분석 통과를 확인했다(실행 검증 아님). 0.2 텍스트는 0.1과 같다(diff 대조). 실행 검증은 WS-A1의 첫 PS 사용 때 이루어진다.
- U-6 기존 시험 범위 (부분 해소): guard·skills·위생·controlled_read 시험의 고정 조건을 읽기·검색으로 확인했다(VERIFIED_API). 그 밖의 시험 파일 전체는 읽지 않았으며 IMPLEMENTATION의 C4·C5가 최종 근거다.
- U-7 observed.lf (해소): profiles.extract 성공 본문은 lf ≥ 1이다(profiles.py:108-110). observed.lf 범위를 1–bytes로 맞추고, lf 0은 내부 불변식 위반으로 분류했다.

## REVISION_NOTES

- 0.1 (PROPOSED): 채팅 후보와 사용자 결정(EXPORT_ROOT, body.txt, A′, 새 모듈 0, EX 0, 기존 의미 보존, 실제 export·열람은 후속 승인)을 반영한 최초 검토본이다. 다음을 base 코드로 확인했다:
  - Deadline.expired·check
  - atomic_create_new_bytes(path, data)와 CreateNewError(cause, final_created, tmp_leftover)
  - os.fstat(handle.fileno())
  - 격리·guard 시험 제약
  - 재해시 → 값 대조 순서, 최소 내부 오류 문서, 쓰기 직전·직후 마감, 생성 후 검증 순서
- 0.2 (PROPOSED): 0.1(sha256 a74039f32bc21f7bc3faec2b7b6d69ad50228afb19402e7f314749c6072ea820)에 다음 보완을 적용했다. PS·FMT 소스는 변경하지 않았다.
  - 디렉터리 확인 강화(DIRCHECK): check_tree_path의 부모 S_ISDIR 검사를 근거로 E3b·E9b·W1·W2a·W2b를 정했고, 일반 파일·링크·reparse 부모·대상 시험을 추가했다.
  - 내부 오류와 checks 규칙의 일치: current_stage 경계, 단계 FAILED 규칙, prefix_check null 경로(N5.6), 일반 내부 오류 문서(N5.10a)가 최소 문서로 후퇴하지 않는 조건을 정했다.
  - 내부 오류 문서의 세 형태(N5.10a·b·c)를 구분했다. write null은 미시작 확정일 때만 쓴다.
  - N5.11 표현을 "created_dirs에 DIR_REL을 포함한다"로 정리했다.
  - observed.lf를 1–bytes로 맞추고 lf 0을 내부 불변식 위반으로 분류했다(U-7 해소).
  - 시험 조건 수정: 기록 금지 seam은 export CLI 시험에만 둔다. file_present 기대값은 실제 상태에 따른다. U-4는 오프라인 시험으로 확인한다.
  - 기존 guard·skills·위생 시험의 고정 조건 확인 결과를 VERIFIED_API에 넣었다(U-6 부분 해소).
- 1.0 (ISSUED): 0.2(WORK_ORDER.review-draft-v2.md, sha256 48a8151e15bb333f19392c95f71c00f0c23ae0c630e3929a37b761ff5941d0de)에 승인된 다음 두 보완과 발행 표기 변경만 적용했다.
  - X3 링크 사례 정리: DIR_REL이 링크·junction·symlink인 사례를 EXPORT_PATH_INVALID 항목으로 옮겼다. EXPORT_EXISTS 항목에는 기존 일반 파일·디렉터리 사례만 남겼다.
  - EXPORT_EXISTS 고정 detail을 "the export attempt directory or output file already exists"로 바꾸고, 상태표·설명·시험 기대값에서 같은 문구를 쓰도록 했다. 상태 코드와 판정 범위는 그대로다.
  - 발행 표기: STATUS PROPOSED → ISSUED, VERSION 0.2 → 1.0, 첫 설명 문단 교체.
