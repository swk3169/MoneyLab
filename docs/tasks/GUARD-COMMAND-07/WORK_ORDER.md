# GUARD-COMMAND-07 Work Order

STATUS: ISSUED
VERSION: 1.0
WORK_ORDER_CONTRACT_VERSION: v1.4
TASK_ID: GUARD-COMMAND-07
WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_ID: GUARD-COMMAND-07
TITLE: guard 인자 경계 규칙 보완과 검토 지적 반영 후 완료
PREDECESSOR: GUARD-COMMAND-06 TERMINAL/STOPPED(CLI_REVIEW_FINDINGS)
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959
TARGET_BRANCH: codex/guard-command-07
TARGET_WORKTREE: %USERPROFILE%/.codex/worktrees/guard-command-07/MoneyLab
BOOT_PY: C:/MoneyLab/.venv/Scripts/python.exe
TASK_TEMP_ROOT: C:/mltmp/guard-command-07
REQUIRED_CI: pytest

## 0. 상태와 권한

이 문서는 발행 본문이다. 파일이 있거나 STATUS가 적혀 있어도 실행 권한은 생기지 않는다.
발행본으로 확정된 뒤에만 현재 세션 사용자의 DELEGATE 승인 하나로 실행을 시작한다.
승인 형식: DELEGATE: GUARD-COMMAND-07 WO_SHA256=<64hex> BASE=<40hex> EXPIRES_UTC=<UTC>
EXPIRES_UTC는 init 예정 시각 + 14400 s 이후여야 한다. 만료 연장은 하지 않는다.
GUARD-01~06의 승인·원장·예산·판정은 이 계약의 승인이나 예산이 아니다.
수락하면 원본을 고치지 않고 승인 바이트 그대로 C1에 배치한다.
이전 검토본은 보존한다. 이 문서는 그 파일들을 고치지 않은 새 파일이다.
- v0.1: C:/mltmp/guard-command-07-review/WORK_ORDER.PROPOSED.md, SHA256 86230638ac97a5e8c565ddc490e79f4e67467befb560a44a7c412bf334ad37f1, 68147 B
- v0.2: C:/mltmp/guard-command-07-review/WORK_ORDER.PROPOSED-v2.md, SHA256 130b1cca1315b24e185d0dcf5b6f70245b8c7f75f45d8d637358b249fe73c890, 83664 B

경로 표기:
- 계약 바이트에 사용자 홈 절대 경로를 넣지 않는다.
- 홈 아래 경로는 %USERPROFILE%·%LOCALAPPDATA%로 적는다. 그 밖에는 드라이브 루트 고정 경로나 저장소 상대 경로만 쓴다.
- 셸별 확장 방법:
  - Git Bash: "$(cygpath -m "$USERPROFILE")", "$(cygpath -m "$LOCALAPPDATA")"
  - PowerShell: $env:USERPROFILE, $env:LOCALAPPDATA
  - Python: os.path.expandvars('%USERPROFILE%')
- 확장한 실제 절대 경로는 실행 시 출력으로 확인한다. 기록은 저장소 밖 기록 파일과 채팅 보고에만 남긴다.
기존 위생 검사(tests/test_repo_hygiene.py의 SECRET_PATTERNS·HOME_PATH_ACCEPTED·APPROVED_LINE_EXCEPTIONS)는 바꾸지 않는다.
C1 전에 그 패턴으로 이 바이트를 검사한다. 검출은 0건이어야 한다.

## ALLOWED_FILES

- M .claude/hooks/guard.py
- M tests/test_agent_guard.py
- M docs/agent_workflow.md
- M tests/test_redaction_and_cli.py
- M src/moneylab/cli.py
- M tests/test_econ_fwd_collection.py

## DELEGATION

DELEGATION_SCHEMA: moneylab.delegation/1
LEDGER_TASK_ID: GUARD-COMMAND-07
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
CHECK_COMMAND_2: ./.venv/Scripts/python.exe -P -B -m mypy --config-file pyproject.toml --cache-dir C:/mltmp/guard-command-07/mypy-cache
CHECK_COMMAND_3: ./.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py tests/test_controlled_read_diagnose.py tests/test_redaction_and_cli.py tests/test_scanner.py tests/test_econ_fwd_collection.py -p no:cacheprovider --basetemp=C:/mltmp/guard-command-07/pt/targeted-1 --junitxml=C:/mltmp/guard-command-07/junit/targeted-1.xml --durations=25 -q -rA
CHECK_COMMAND_4: ./.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py tests/test_controlled_read_diagnose.py tests/test_redaction_and_cli.py tests/test_scanner.py tests/test_econ_fwd_collection.py -p no:cacheprovider --basetemp=C:/mltmp/guard-command-07/pt/targeted-2 --junitxml=C:/mltmp/guard-command-07/junit/targeted-2.xml --durations=25 -q -rA
CHECK_COMMAND_5: ./.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py tests/test_controlled_read_diagnose.py tests/test_redaction_and_cli.py tests/test_scanner.py tests/test_econ_fwd_collection.py -p no:cacheprovider --basetemp=C:/mltmp/guard-command-07/pt/targeted-3 --junitxml=C:/mltmp/guard-command-07/junit/targeted-3.xml --durations=25 -q -rA
CHECK_COMMAND_6: ./.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/mltmp/guard-command-07/pt/full-1 --junitxml=C:/mltmp/guard-command-07/junit/full-1.xml --durations=25 -q -rA
CHECK_COMMAND_7: ./.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py tests/test_controlled_read_diagnose.py tests/test_redaction_and_cli.py tests/test_scanner.py tests/test_econ_fwd_collection.py -p no:cacheprovider --basetemp=C:/mltmp/guard-command-07/pt/e2e-focused --junitxml=C:/mltmp/guard-command-07/junit/e2e-focused.xml --durations=25 -q -rA

## taskctl 구현 참고

taskctl 사실(GUARD-06 worktree의 BASE 소스 src/moneylab/taskctl/check.py, 정적 확인):
- BUDGET_TIME_SECONDS는 14400을 넘을 수 없다(61·204–206줄). taskctl은 원장 시간(init 기준)이 이 값에 닿으면 새 step 시작을 거부한다.
- SETUP·CHECK 명령 번호는 1–9이고 1부터 빈 번호가 없어야 하며, 각 명령은 500자 이하다(70·193·212줄).
- 수정 회차(fixes)는 실패한 CHECK step 바로 뒤의 IMPLEMENT만 센다(436–437줄). 실패 하나 뒤의 IMPLEMENT 두 개는 두 회차로 센다.
- 검토 지적 뒤의 IMPLEMENT는 앞 CHECK가 ok이므로 원장이 세지 않는다. §8.4의 원장 밖 집계로 센다.

## 1. 역할·도구·금지

Codex 담당:
- §5.1 준비: M_GATE, 출력 루트, fetch, worktree, 계약 C1, nonce, import 확인, taskctl init
- SETUP_ENV(SETUP_COMMAND_1–6), SETUP_DONE
- 첫 IMPLEMENT:
  - §3 입력 여섯 파일의 원바이트 복사
  - guard.py의 §6.1 G1–G4 구현
  - §6.4 BASE_PROBE
  - 인계 보고
- 수정 회차에서 guard.py 변경이 필요할 때의 IMPLEMENT(§8.4 인계 규칙)와 그 안의 BASE_PROBE
Claude 담당:
- RESUME
- 두 번째 IMPLEMENT: tests/test_agent_guard.py의 §6.2 시험, docs/agent_workflow.md의 §6.3 문서
- 모든 검사 step(LINT·TYPECHECK·TEST_TARGETED·TEST_FULL·CLEAN_E2E)
- §7 검토 호출, 지적 대조·분류 기록(§7.3)
- 수정 회차에서 guard.py 밖 파일의 IMPLEMENT
- LOCAL_AUDIT, stage, LOCAL_COMMIT(로컬 커밋 Ci 한 번), LOCAL_DONE 이후 로컬 완료 단계, 최종 보고
별도 Codex CLI 담당: §7 읽기 전용 소스 검토. 최대 2회이며 호출은 Claude가 한다.

실행 원칙:
- 세 실행 주체는 동시에 작업하지 않는다. 모든 도구 호출은 하나씩 순차로 실행한다.
- Codex와 Claude의 PATH·셸이 같다고 가정하지 않는다. 각 주체는 첫 명령 전에 자기 셸 종류와 실행 파일 경로를 기록한다.
- Claude는 자기 세션의 활성 guard·settings·권한 창을 그대로 따른다.
- 권한 거절·guard DENY·hook 오류가 나면 STOP한다. 다른 방식·변형 명령·다른 도구로 자동 재시도하지 않는다.

Claude의 보호 경로 취급(세 가지를 구분한다):
1. 보호 소스 원문 읽기: Read·Grep 도구로만 한다. 셸 명령(cat·grep·sed·head 등)으로 보호 소스 원문을 읽지 않는다.
2. 승인된 보호 파일 수정: ALLOWED_FILES 안의 보호 파일(tests/test_agent_guard.py, docs/agent_workflow.md)은 IMPLEMENT step 안에서 Edit·Write 도구로 직접 수정한다. 실제 권한 창과 guard 판정을 따른다.
   - 저장소 밖 stage 파일이나 복사 스크립트로 보호 파일을 반영하지 않는다.
3. 승인된 검사·기록·stage 명령 실행: 이 계약이 정확한 텍스트로 정한 명령은 계약의 경로를 그대로 드러낸 채 실행한다. 실제 권한·guard 판정을 따른다.
   - 대상: CHECK_COMMAND, ENV_PROBE, S_BODY, MANIFEST_BODY, §9.2 stage와 감사 명령, §9.3 확인 명령, taskctl 명령
   - 경로를 숨기기 위한 변형(스크립트 파일로 옮기기, 변수·문자열 분할, 다른 셸)을 하지 않는다.
관측 한계: 위 2·3에 대한 현재 Claude 세션 guard의 실제 판정(PASS·ASK·DENY)은 이 검토본 작성 시점에 확인하지 않았다.
- 판정은 실행할 때의 실제 결과를 따른다.
- ASK면 권한 창의 사용자 결정을 따른다.
- DENY·거절이면 STOP한다.

변경하지 않는 것:
- ALLOWED_FILES 밖 tracked 파일
- Git 설정·속성, 활성 hook·settings, 보안 정책, 위생 검사
- 전역·사용자 환경변수(PATH 설정은 해당 셸 프로세스에만 적용)
- 시간 단언·skip·xfail·fixture 날짜·시스템 시계
금지: push·PR·merge, 활성 guard·hook·settings 배포, DIAG 재개, 기존 원장 재개(GUARD-01~06), 예산 복구, 만료 연장.
docs/tasks/GUARD-COMMAND-07/**는 항상 보호한다. C1의 최초 배치 한 번만 예외다.

## 2. 이전 작업과 보존

### 2.1 GUARD-01~05와 PRECHECK

GUARD-06 계약 §2.1–2.3의 기록과 기대값을 그대로 이어받는다. 이전 작업의 시간·소비량·판정은 바꾸지 않고 이력으로만 보고한다.
- 계약: docs/tasks/GUARD-COMMAND-06/WORK_ORDER.md(SHA256 a7bdb7592928d2c482ed8fce5ea0eaf2f74bce7fd01421e81294b168a86b62b7)
- 기준값: GUARD-06 M_GATE 기준값 C:/mltmp/guard-command-06/logs/00-codex-M_GATE.txt
요약:
- GUARD-01: 세 파일 M, diff --binary SHA256 2fe5dd9e580ed93ea1f5b5b72ad22abd240ad2fa6c59690b051b70a52b0ece38
- GUARD-02: clean, 원장 이벤트 5개
- GUARD-03: 원장 이벤트 13개, TERMINAL
- GUARD-04: TERMINAL/STOPPED(FULL_SUITE_SCOPE_AND_BUDGET_BLOCKED), 원장 이벤트 18개, 네 파일 M, diff SHA256 016c0fab0b23e8c3b0a89dcdb18f07a81c143ba704ce0ba586b6635af213e574
- GUARD-05: 미발행. PRECHECK R1·R2는 둘 다 FAIL로 유지한다.
- SCAN-FIXTURE-CLOCK-01: diff 1d2dc8269d17c2e93c09bd60282024e53baa980f398aeace709ff4f535680920
- CLI-COMMAND-WRAP-01: diff 912a0363a02cec60c2d19248efc2526a2e71589f954c21174d34b04466c8104b. logs/01-ruff.log는 lint가 실행되지 않은 사용법 오류 기록이다.
- U1: R2 전체 시험 뒤 마지막 보존 대조는 미실행이다. 사실로 유지한다.
- U2: GUARD-06 M_COMMAND_1이 세 파일을 C:/mltmp/guard-command-06/preserve/r2-scratch-inv/에 보관 복사했다. 원본은 지우거나 옮기지 않았다.

### 2.2 GUARD-06 종료 상태

판정: TERMINAL/STOPPED, code CLI_REVIEW_FINDINGS. Codex CLI 검토의 지적 8건으로 STOP했다. 이 계약은 그 판정을 바꾸지 않는다.
작업 공간:
- worktree %USERPROFILE%/.codex/worktrees/guard-command-06/MoneyLab, branch codex/guard-command-06
- HEAD C1 6f91c571a790f26dfbb83e08c1eed975bd603d4a, tree e5178aab5c8efa6040dec96d142851148a21bb06
- 여섯 파일 M(미커밋), index 비어 있음, git diff --binary SHA256 dff45f4fcdb66061edcb9b3fe9c572ca0759504e9112b4da79961197b4863412
원장(마지막 verify-ledger):
- phase TERMINAL, events 20, open_step null, lease_id null, blockers [TERMINAL]
- budget: fixes 0, full_pytest_runs 1, same_failures 0
시간(GUARD-06 기록 그대로):
- W 기준 시작 2026-12-10T11:07:53.4694734Z
- TEST_TARGETED 시작 W 2423 s
- TEST_FULL 시작 W 3184 s
- 검토 시작 W 8579 s
- STOP 기록 시 원장 elapsed 7679 s
시험 결과(CLAUDE_REPORTED):
- 관련 시험 1차(7개 파일): 1348 passed, 6 skipped, 3 xfailed in 646.75s. 호출 UTC 차이 655 s.
- 전체 시험: 5214 passed, 49 skipped, 1 deselected, 3 xfailed in 5255.16s. 호출 UTC 차이 5258 s.
- S_FULL 직전·직후·검토 전·검토 후가 모두 같았다(기록 SHA256 c51f12b5009b57c191968dde7afb2dc038e6cac2d24fa93bf0919f52e4d6489c).
- 매니페스트 MF0–MF3 293개 파일, SHA256 48802865ad8ddbcb6e84ebef68a9594077db9044b0ac020af3e030401fd5377c, cmp 모두 0.
- 검토 호출: codex-cli 0.175.0, 입력 678661 B(SHA256 061c49dbfdf0b0dbe9a0b6cb8edc3f7ccab2a58357cdf0f947616d68cb3c3585), 호출 31 s, exit 0, REVIEW_RESULT: FINDINGS 8
보존 파일(C:/mltmp/guard-command-06 아래):
- logs/33-codex-HANDOFF.json 0e0cfdec5724e6e610a15e9700c61b866e596edec7455c8e7ba438d23197b040, 7201 B
- review/57-claude-codex.jsonl 80064e432ed49a37c12fc28bed0b8595c1b2f9fd5dda74e8644a0ce157e6d004, 4300 B(지적 원문)
- review/57-claude-codex.stderr fb55543e4f8332fbf0d7b1ac16468080b0add5a7e0950d4f3e793d6d769dd754, 482 B
- logs/46-claude-targeted-1.log f888d8a956cc901d4821a8181acd7153c834190568c3df6d606d5473e2536b64
- logs/51-claude-full-1.log 9ddb4f691cfe4b58eb9f5c58cb37cc4a904b4e04ceedfe200839321fc1282915
- junit/targeted-1.xml 3f9d5832715ebfd28b7f607ec6936bbdbbea1800fadabecc59af0907c9630407
- junit/full-1.xml e1bc5ce77a4d4e924846ff556e49aa07a47972041505d58db9b9a1a902dd41fa
- 위 목록 밖의 logs·manifest·review·preserve·pt·junit 파일 전부. 크기와 나머지 해시는 M_GATE에서 기준값으로 기록한다.

### 2.3 오류·정정·DENY 기록

아래는 사실로만 유지한다. 삭제하거나 다시 쓰지 않는다.
GUARD-06 Codex 기록: logs/33-codex-HANDOFF.json에 적힌 오류와 정정을 그대로 둔다(R2 잘못된 조회, Windows 오류 206, 정적 helper TypeError 뒤 IMPLEMENT fail 종료와 재승인).
GUARD-06 Claude 기록:
- 로그 39: IMPLEMENT step start에서 --input-sha256을 빠뜨려 taskctl INVALID가 났다. 원장 기록과 파일 변경은 없었다. 로그 40에서 다시 실행했다.
- 로그 48: MF0 행 대조 helper의 awk 필드 번호 오류($6, 올바른 값 $5)로 본문이 exit 1로 끝났다. S_FULL-pre와 MF0 파일은 생성됐다. 로그 49에서 같은 조건을 읽기 전용으로 다시 확인했다(일치).
- 로그 54: 검토 입력 helper가 비-UTF-8 pytest 로그에서 멈췄다. 입력 파일은 생성되지 않았다. 로그 55·56에서 해당 읽기만 고친 helper로 만들었다.
GUARD-07 검토본 작성 세션(2026-12-10, 시각 미기록):
- Claude가 읽기 전용 확인 명령 하나를 Git Bash로 실행하려 했다. 내용은 Git 메타데이터 확인과, 보호 경로 tests/test_agent_guard.py에 대한 grep이었다.
- guard가 PreToolUse에서 protected-path DENY로 막았다("command would change a protected path"). 명령은 실행되지 않았고 변경은 없었다.
- 절차 위반: 보호 소스 원문을 셸 grep으로 읽으려 했다. 원문 읽기는 Read·Grep 도구로만 해야 했다.
- 어떤 문자열이 변경 동사로 판정됐는지는 확인하지 않았다(원인 문자열 미확인).
- 사용자 승인 뒤 같은 명령은 다시 실행하지 않았다. 보호 소스는 Read·Grep 도구로만 확인했고, 셸은 보호 경로가 없는 Git 메타데이터와 부재 확인에만 썼다.
- v0.2 작성 중 BASE guard blob의 SHA256·크기를 blob ID로 계산했다(git cat-file blob <blob ID>, 저장소 쓰기 없음). BASE 트리 목록은 저장소 밖 임시 파일에 받아 Grep 도구로 찾았다.
- BASE_PROBE 스크립트는 구문 검사(ast.parse)만 했고 실행하지 않았다.
- v0.3 작성 중 Codex 정적 대조 기록(§2.4)을 Read 도구로 읽었다. BASE MUTATE 패턴은 저장소 밖에 받은 BASE blob 사본을 Grep 도구로 확인했다.
- v0.3의 BASE_PROBE 스크립트도 구문 검사만 했고 실행하지 않았다.

### 2.4 GUARD-06 검토 지적의 대조

지적 원문: review/57-claude-codex.jsonl. 원문은 삭제·수정하지 않는다. 분류는 이 계약의 기록이다.
근거 원문은 GUARD-06 worktree의 작업 파일이다. 이 파일들은 §3 입력과 바이트가 같다.
Claude 정적 대조(검토본 작성 중, CLAUDE_REPORTED, 실행으로 확인한 값이 아니다):
- 지적 1(시험 모순): MISREAD. 검토 입력과 실제 시험 목록을 잘못 읽었다.
  - 근거: tests/test_agent_guard.py 1316줄의 지원 형식 목록에는 'sha256sum "{p}"'가 있다.
  - 거부 유지 목록(1383–1390줄, test_gc_unsupported_syntax_and_mutations_keep_denial)에는 'sha256sum "{p}" > x', '| cat', '; ls', '&& ls', '|| ls', '$(echo "{p}")', '\nls', 끝 역슬래시, 닫히지 않은 따옴표 같은 변형만 있다. 같은 입력은 없다.
  - 두 시험은 같은 입력에 다른 판정을 요구하지 않는다. 회귀 예방은 §6.2 T13.
- 지적 2(실행 파일 표기): CONFIRMED. guard.py 496줄이 실행 파일 이름을 소문자로 바꾸고 .exe를 뗀다. 대응 §6.1 G1, §6.2 T6.
- 지적 3(따옴표 없는 확장): CONFIRMED. guard.py 462줄의 문자 필터에 ~가 없다. 대응 G2, T7.
- 지적 4(-- 뒤 파일명): CONFIRMED(보수 방향 오탐). guard.py 477–478줄이 -- 뒤에서도 -로 시작하는 이름을 거부한다. 판정 완화 위반은 아니다. 대응 G3, T8.
- 지적 5(문장 인자): CONFIRMED.
  - 근거: guard.py 474줄의 단어 패턴 docs/tasks/[^/]+/가 공백을 허용한다. 574줄이 그 패턴을 모든 단순 명령의 모든 단어에 적용한다.
  - 결과: printf의 문장 인자가 BASE의 PASS에서 DENY로 바뀐다.
  - 대응 G4, T9.
- 지적 6(T2 명령 구성): CONFIRMED.
  - 근거: 1332–1333줄의 cp·sed -i 행이 유효한 명령 구성이 아니다. rm 행은 만들지 않은 파일을 가리킨다.
  - 대응 T10.
- 지적 7(T4 경로): CONFIRMED.
  - 근거: 1354줄 시험의 경로 docs/tasks/<ID>/-c/WORK_ORDER.md는 두 보호 패턴 모두에 맞지 않는다. 예외 없이도 PASS다.
  - 대응 T11.
- 지적 8(lookup 단언): CONFIRMED. 1098줄 시험이 lookup 호출과 순서를 단언하지 않는다. 대응 T12.
Codex 정적 대조 기록(참조만 한다. 내용은 이 계약에 복사하지 않는다):
- 파일: C:/mltmp/guard-command-07-review/CODEX_GUARD06_STATIC_REVIEW-01.json
- SHA256 1794387be3fa8dc311a303292d7db71adf186f57cf46dc682338e63e04f6ce81, 12689 B
- 성격: Codex의 정적 대조다. 실행 재현이나 독립 시험이 아니다.
  - 기록 자체의 표시: authority NONE, execution_reproduction false, independent_test false, probe_executed false
- 대조 대상(기록에 적힌 SHA256):
  - GUARD-06 검토 입력(061c49db…)과 지적 원문(80064e43…)
  - GUARD-06 worktree의 guard.py(7fcbf4dd…)와 tests/test_agent_guard.py(f32b5bc2…)
  - 이 검토본 v0.2(130b1cca…)
- 지적 분류:
  - 지적 1: MISREAD
  - 지적 2·3: CONFIRMED_STATIC
  - 지적 4: CONFIRMED_STATIC_CONSERVATIVE_FALSE_POSITIVE
  - 지적 5: CONFIRMED_STATIC_WITH_CONTRACT_CLARIFICATION
  - 지적 6–8: CONFIRMED_STATIC_TEST_GAP
- Claude 정적 대조와의 관계: 지적 1은 둘 다 MISREAD, 지적 2–8은 둘 다 CONFIRMED 계열이다. 분류가 서로 어긋나는 지적은 없다. Codex 기록의 근거 줄 범위는 지적마다 위 Claude 기록의 근거 줄을 포함한다.
- v0.2 부록에 대한 지적(BLOCKS_ISSUANCE):
  - 내용: load()가 exec_module 전에 sys.modules에 모듈을 등록하지 않는다.
  - 기록의 근거(정적): Python 3.14 dataclasses가 문자열 주석을 풀 때 sys.modules에서 정의 모듈을 찾는다. guard.py는 future annotations와 @dataclass를 쓴다.
  - 이 판은 부록 A load()에 그 등록 한 줄을 넣었다. 실행으로 확인한 것은 아니다.
- 그 밖의 경로·해시 외 내용은 이 계약에 옮기지 않는다. 기록 파일은 고치거나 지우지 않는다.

### 2.5 보존 규칙

보존 대상:
- 위 2.1–2.3의 worktree·branch·venv·계약·원장·실패 기록·출력·기록 파일
- GUARD-06 worktree의 미커밋 구현과 data/processed/taskctl 원장
- 이 검토본의 이전 판(v0.1, v0.2)과 Codex 정적 대조 기록(§2.4)
- mypy preflight 휠, DIAG 부분 구현, 연구 데이터, 기존 활성 hook·settings
처리 원칙:
- 손으로 편집하거나 삭제하지 않는다. 입력 파일은 읽기와 복사만 한다.
- 기존 소비량은 이 계약의 예산으로 복구되지 않는다. 이력으로만 따로 보고한다.
- GUARD-06 원장은 TERMINAL이다. 재개·phase-set·record-message를 하지 않는다. verify-ledger만 쓴다.
보존 대조 시점: M_GATE, 각 RESUME, LOCAL_DONE 직전.
보존 대조 항목:
- GUARD-06 M_GATE 기준값(파일 72개와 worktree 상태)
- 위 2.2의 GUARD-06 HEAD·tree·status·index·diff SHA256과 원장 대조 필드(phase, events, open_step, lease_id, EXPIRED를 뺀 blockers)
- 위 2.2 보존 파일의 SHA256
- §3 입력의 원바이트 SHA256·크기
대조 방법:
- 이번 M_GATE 기준값 JSON(T/logs/00-codex-M_GATE.txt 첫 줄)을 읽어 같은 항목을 다시 계산하는 저장소 밖 읽기 전용 대조 스크립트로 한다.
- 이 스크립트는 경로를 숨기기 위한 것이 아니다. 실행 명령과 스크립트 원문 해시를 기록한다.
- 해시·상태만 출력하고, 보호 소스 원문 내용은 출력하지 않는다.

## 3. 고정 입력

### 3.1 입력 파일

입력은 GUARD-06 worktree(%USERPROFILE%/.codex/worktrees/guard-command-06/MoneyLab/)의 작업 파일 여섯 개뿐이다.
모두 LF, CR 0개, BOM 없음이다. 값은 GUARD-06 S_FULL 기록과 같다.
| 파일 | 원바이트 SHA256 | 크기 | git blob |
| --- | --- | --- | --- |
| .claude/hooks/guard.py | 7fcbf4dd263f46d18fd437ef57fbb978da2164af2afbe2201a1d158c972268d7 | 34483 B | 07a71adac0c4bc443b48ae6608f6062e61105712 |
| tests/test_agent_guard.py | f32b5bc2d6f07f1365bf1960972f0188e64ff7faf7e63ee2ba2ec42890d7ea69 | 75616 B | 02b19b4bd7a40fea837bae9061580de590d83e69 |
| docs/agent_workflow.md | f1ff537f65fa5a15e44b9b988b307166104da684a5c5cd3da467af4d5e3b8d57 | 35494 B | 607bed49bc2782dcf259dd67e2922076116f965f |
| tests/test_redaction_and_cli.py | b83c39e444e509bf50fa7621263537b3d30e7cde454466fd9df42ed896c9d5cc | 2622 B | 3d706121d82126be1b73339292500b590c50bc7b |
| src/moneylab/cli.py | aaa65a35b7c00a647c45069d261fe62e4740fa71d75bcf942cc733a5ebe8603e | 95591 B | 9ceaaabbf4d35da7fd2d46470f5655a7f273336a |
| tests/test_econ_fwd_collection.py | 8d94352f7690a7e07eb85763a0b1341c19a4ec4a3b644ae74a3810a76fe6d6fe | 84624 B | 6d4020d6b12c772034913c6ad3572cd19554246e |
앞의 세 파일은 GUARD-04 입력과 바이트가 같다. 뒤의 세 파일은 SCAN-FIXTURE-CLOCK-01과 CLI-COMMAND-WRAP-01 입력을 LF로 바꾼 값이다.
가져오지 않는 것: GUARD-04 tests/test_repo_hygiene.py의 홈 경로 예외 패치와 그 밖의 패치. tests/test_repo_hygiene.py와 tests/test_controlled_read_diagnose.py는 BASE 그대로 둔다.

### 3.2 복사와 변경 규칙

입력 복사(Codex, 첫 IMPLEMENT 안):
- 여섯 파일 모두 원바이트 그대로 복사한다. 복사는 IMPLEMENT 안에서만 한다.
- 복사 전에 원본 SHA256·크기를 확인하고, 다르면 STOP한다.
- 복사 뒤 WT에서 git hash-object -- FILE이 위 blob과 같아야 한다.
변경 규칙:
- 이후 guard.py 변경은 Codex가 한다.
- tests/test_agent_guard.py·docs/agent_workflow.md 변경은 Claude가 Edit·Write 도구로 직접 한다(§1).
- 수정 입력 세 파일(test_redaction_and_cli.py, cli.py, test_econ_fwd_collection.py)은 입력과 다르게 바꾸지 않는 것이 원칙이다.
  - CHECK 실패나 CONFIRMED 지적의 직접 원인일 때만 §8.4 수정 회차 안에서 Claude가 Edit 도구로 고친다.
  - 고친 경우 §7 자료에 입력 대비 차이를 적는다.
- 모든 허용 파일은 UTF-8 BOM 없이 LF로 저장한다. 원바이트 CR=0이어야 한다.
- Edit·Write 뒤의 줄 끝·BOM은 S-기록(§9.1)의 CR 줄로 확인한다.

## 4. 환경·출력·기록 방식

WT는 TARGET_WORKTREE, PY는 WT/.venv/Scripts/python.exe, T는 TASK_TEMP_ROOT다.
SETUP·CHECK 명령의 CWD는 모두 WT 루트로 고정한다. 명령은 저장소 상대 경로를 쓴다. 예외로 BOOT_PY, T, 휠 경로는 고정 절대 경로를 쓴다.
설치 조건(GUARD-06과 같다):
- 휠 SHA256 d01c5d26a352acc6d5cf3128225477e1e8465e8d3029d4c345807fbf7f3cf093, 2800734 B. 없거나 다르면 STOP하고, 다른 배포본으로 바꾸지 않는다.
- SETUP_COMMAND_6: Python 3.14.8, mypy 2.4.0, WHEEL에 Root-Is-Purelib: true와 Tag: py3-none-any.
  moneylab은 WT/src에서, mypy·pytest·ruff·coverage는 WT/.venv 아래에서 import될 것.
- SETUP_COMMAND_5: 고정 requirements 24개 버전과 일치하고, 추가 배포는 moneylab editable과 pip뿐일 것.
Python 실행 규칙:
- 모든 Python·taskctl 실행은 PYTHONDONTWRITEBYTECODE=1, COLUMNS=240을 적용하고 -P -B를 쓴다.
- 설치 시 .venv 안 bytecode는 허용한다. 그 밖에 __pycache__가 생기면 STOP이다.
출력 위치:
- mypy 캐시: T/mypy-cache. 재검사에서 재사용한다.
- pytest basetemp T/pt/<키>, JUnit T/junit/<키>.xml. CHECK_COMMAND_3–7마다 하나씩이다.
- 로그 T/logs/<NN>-<담당>-<KEY>.log, 호출 기록 T/logs/<NN>-<담당>-<KEY>.inv.sh, 상태 표지 T/logs/<NN>-<담당>-<KEY>.status
- 소스 기록 T/srec/<NN>-<시점>.txt(§9.1), 매니페스트 T/manifest/<NN>-<시점>.txt(§9.4)
- 검토 입력·출력·분류 T/review/, BASE_PROBE T/base-probe/(§6.4)
위 경로가 이미 있으면 STOP한다(틀의 코드 91). mypy 캐시와 §6.4의 probe.py 재사용은 예외다.
ruff는 --no-cache로 실행한다. 저장소 안에는 검사 출력을 만들지 않는다.

### 4.1 실행 틀

RUN_ENV_MAIN: set -o noclobber -o pipefail; export PYTHONDONTWRITEBYTECODE=1 COLUMNS=240 PATH="/usr/bin:$PATH"; WT="$(cygpath -m "$USERPROFILE")/.codex/worktrees/guard-command-07/MoneyLab"; T=C:/mltmp/guard-command-07
FRAME_MAIN_CMD: <RUN_ENV_MAIN>; cd "$WT" || exit 90; test ! -e "<LOG>" || exit 91; ( set -e; <BODY> ) > "<LOG>" 2>&1; rc=$?; echo "body_exit=$rc"; exit "$rc"
FRAME_MAIN_TEST: <RUN_ENV_MAIN>; cd "$WT" || exit 90; for f in "<PROBE_LOG>" "<TEST_LOG>" "<BASETEMP>" "<JUNIT>"; do test ! -e "$f" || exit 91; done; <ENV_PROBE> > "<PROBE_LOG>" 2>&1; probe_rc=$?; if [ "$probe_rc" -ne 0 ]; then echo "probe_exit=$probe_rc"; exit "$probe_rc"; fi; <TEST> > "<TEST_LOG>" 2>&1; test_rc=$?; echo "probe_exit=0 test_exit=$test_rc"; exit "$test_rc"
ENV_PROBE: ./.venv/Scripts/python.exe -P -B -c "import os, shutil, subprocess, sys; n = os.path.normcase; b = shutil.which('bash'); t = shutil.which('timeout'); bv = subprocess.run([b, '--version'], capture_output=True, text=True).stdout.splitlines()[0]; tv = subprocess.run([t, '--version'], capture_output=True, text=True).stdout.splitlines()[0]; rc = subprocess.run([b, '-c', 'timeout 1 sleep 5'], capture_output=True).returncode; e = (os.environ.get('PYTHONDONTWRITEBYTECODE'), os.environ.get('COLUMNS')); print(sys.version, b, t, bv, tv, rc, e, sep=chr(10)); ok = sys.version.startswith('3.14.8 ') and n(b) == n('C:/Program Files/Git/usr/bin/bash.exe') and n(t) == n('C:/Program Files/Git/usr/bin/timeout.exe') and bv.startswith('GNU bash') and tv.startswith('timeout (GNU coreutils)') and rc == 124 and e == ('1', '240'); print('ENV_PROBE', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 3)"
틀 사용:
- LINT·TYPECHECK는 FRAME_MAIN_CMD를 쓴다. CHECK_COMMAND_3–7은 FRAME_MAIN_TEST를 쓴다.
- step start의 --input-sha256은 CHECK step에서는 CHECK_COMMAND 본문의 SHA256, IMPLEMENT에서는 이 계약의 WO_SHA256이다.
종료 코드 규칙:
- 90: cd 실패. 91: 출력 경로가 이미 있음. 둘 다 본문은 실행되지 않는다.
- 본문은 set -e 서브셸에서 실행하고 pipefail을 쓴다.
- FRAME_MAIN_TEST는 ENV_PROBE가 0이 아니면 그 코드로 끝난다. 0이면 pytest 코드를 그대로 반환한다.
- step end의 ok/fail은 틀이 반환한 코드로 정한다. 0만 ok다.
TYPECHECK 범위는 pyproject의 기존 mypy files다. guard.py·cli.py·tests의 타입 검증 근거로 보고하지 않는다.

### 4.2 실행 시점 기록

실제 호출 텍스트와 시각은 실행할 때 기록한다. 사후 재구성값이나 파일 시각으로 대신하지 않는다.
Claude의 각 셸 호출은 한 번의 도구 호출 안에서 다음을 순서대로 한다:
1. 틀을 채운 실제 호출 텍스트를 quoted heredoc(<<'__INV__')으로 .inv.sh 파일에 새로 쓴다(noclobber).
2. 그 파일의 SHA256·바이트와 시작 UTC(date -u, 밀리초)를 출력한다.
3. bash --noprofile --norc <inv 파일>로 실행한다.
4. 종료 UTC와 invocation_exit를 출력한다.
Claude의 Edit·Write 호출은 IMPLEMENT step start와 step end 사이에서만 한다. 각 호출의 대상 경로와 결과를 그 IMPLEMENT 보고에 적는다.
Codex는 각 명령의 실제 텍스트·시작·종료 UTC·종료 코드를 실행하는 같은 셸에서 출력하고, T/logs의 Codex 로그에 남긴다.
inv 파일 밖에서 표시용 필터(git CRLF 경고 제거 등)를 쓰면 필터 텍스트와 이유를 기록한다.
helper 스크립트 오류로 본문이 실패하면 그 로그를 보존한다. 같은 조건의 읽기 전용 재확인은 새 번호의 호출로 한다.
WT·원장·출력 대상 파일을 바꾸는 본문은 재실행하지 않는다.

### 4.3 장시간 실행 감시

대상: 60 s를 넘을 수 있는 호출. 최소한 SETUP_COMMAND_2–4, CHECK_COMMAND_3–7, §7 검토 호출이다.
- 그 호출은 백그라운드로 한 번만 시작한다. 마지막 동작으로 상태 표지에 end_utc와 invocation_exit 한 줄을 쓴다.
- 실행 담당은 60 s 이내 간격으로 상태를 확인한다(Claude는 Monitor 도구). 감시가 만료되면 같은 조건으로 다시 건다.
- 종료를 확인하면 "종료 확인 UTC"를 즉시 기록하고, 다른 일보다 먼저 결과를 읽고 step end를 한다.
- end_utc와의 차이가 60 s를 넘으면 감시 지연으로 보고한다. 실행 중인 호출은 중단하거나 다시 시작하지 않는다.

## 5. 순서

### 5.1 Codex 준비(원장 init 전)

Codex의 셸을 첫 출력에 기록한다. 명령마다 종료 코드를 확인하고, 0이 아니면 다음 명령으로 가지 않고 STOP한다.
작업 시계 W는 M_GATE 시작 UTC부터 잰다. 원장 시간 L은 init(DELEGATE 이벤트) 시각부터 잰다(§8).
M_GATE(읽기 전용) 조건:
- T와 WT 상위 폴더(%USERPROFILE%/.codex/worktrees/guard-command-07)가 없고, codex/guard-command-07 branch가 없을 것
- origin URL이 https://github.com/swk3169/MoneyLab.git일 것. 저장소 common dir를 확인한다.
- 휠 해시·크기가 §4 값과 같을 것
- §2.5 보존 대조 항목이 모두 기대값과 같을 것. GUARD-06 원장은 verify-ledger로만 읽는다.
- §3 입력 여섯 파일의 원바이트 SHA256·크기·blob이 표와 같을 것
- BASE guard blob이 §6.4 값과 같을 것
M_GATE 출력은 M_COMMAND_0 직후 T/logs/00-codex-M_GATE.txt에 새 파일로 옮긴다. 첫 줄은 기준값 JSON이다(GUARD-06과 같은 형식, GUARD-06 항목 추가).
M_COMMAND_0(출력 루트, 모든 셸 동일): C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "from pathlib import Path; r = Path('C:/mltmp/guard-command-07'); r.mkdir(); [(r / d).mkdir() for d in ('logs', 'junit', 'pt', 'mypy-cache', 'manifest', 'srec', 'review', 'base-probe')]"
M_COMMAND_1(fetch 한 번): git -C C:/MoneyLab fetch --no-tags --no-recurse-submodules origin refs/heads/main:refs/remotes/origin/main
fetch 뒤 origin/main이 CANONICAL_BASE_SHA와 다르거나, 충돌하는 경로·branch가 있으면 STOP한다.
로컬 main 참조(검토본 작성 시 388f33f662a3dc01147169298bbdd68107f827ef, origin/main의 조상)는 쓰지 않는다.
M_COMMAND_2_BASH(worktree 생성): git -C C:/MoneyLab worktree add -b codex/guard-command-07 "$(cygpath -m "$USERPROFILE")/.codex/worktrees/guard-command-07/MoneyLab" dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
M_COMMAND_2_PS(worktree 생성): git -C C:/MoneyLab worktree add -b codex/guard-command-07 "$env:USERPROFILE/.codex/worktrees/guard-command-07/MoneyLab" dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
M_COMMAND_3(CWD WT): git rev-parse --show-toplevel HEAD 'HEAD^{tree}'; git status --porcelain=v1 -uall --ignored
M_COMMAND_3 조건: toplevel이 확장한 USERPROFILE + /.codex/worktrees/guard-command-07/MoneyLab, HEAD = BASE, tree = BASE_TREE, git status 출력이 비어 있을 것.
M_COMMAND_4: 승인 바이트를 docs/tasks/GUARD-COMMAND-07/WORK_ORDER.md에 배치하고 C1을 한 번만 만든다.
- 배치 전 §0 위생 패턴 검사 검출 0건
- 부모는 BASE 하나, 변경은 WO 추가 하나, blob SHA256은 승인값
- 메시지 docs(task): add GUARD-COMMAND-07 work order, 트레일러 Co-Authored-By: Codex <noreply@openai.com>
M_COMMAND_5(nonce, 모든 셸 동일): C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "import secrets; print(secrets.token_hex(16))"
M_COMMAND_6_BASH(import 위치, CWD WT): PYTHONPATH="$WT/src" C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "import moneylab.taskctl; print(moneylab.taskctl.__file__)"
M_COMMAND_6_PS(import 위치, CWD WT): $env:PYTHONPATH="$WT/src"; C:/MoneyLab/.venv/Scripts/python.exe -P -B -c "import moneylab.taskctl; print(moneylab.taskctl.__file__)"
M_COMMAND_6 조건: 출력이 WT/src/moneylab/taskctl/__init__.py여야 한다.
M_COMMAND_7_BASH(init, CWD WT): PYTHONPATH="$WT/src" C:/MoneyLab/.venv/Scripts/python.exe -P -B -m moneylab.taskctl init --task-id GUARD-COMMAND-07 --repo "$WT" --wo-sha256 "$WO_SHA256" --base dce0b8645800d3b287dca7950dae8c8fd2ad9a1c --expires-utc "$EXPIRES_UTC" --session-nonce "$NONCE"
M_COMMAND_7_PS(init, CWD WT): $env:PYTHONPATH="$WT/src"; C:/MoneyLab/.venv/Scripts/python.exe -P -B -m moneylab.taskctl init --task-id GUARD-COMMAND-07 --repo "$WT" --wo-sha256 "$WO_SHA256" --base dce0b8645800d3b287dca7950dae8c8fd2ad9a1c --expires-utc "$EXPIRES_UTC" --session-nonce "$NONCE"
init이 OK가 아니면 STOP한다. init 출력의 DELEGATE UTC를 L의 기준 시각으로 기록한다. M_GATE부터 init까지를 "init 전 시간"으로 따로 집계한다.

### 5.2 원장 단계

1. Codex SETUP_ENV(SETUP_COMMAND_1–6) → §4 설치 조건 확인 → SETUP_DONE.
2. Codex 첫 IMPLEMENT:
   - §3 여섯 입력을 복사한다.
   - §6.1 G1–G4를 guard.py에 구현한다.
   - §6.4 BASE_PROBE를 실행한다. 결과가 0이 아니면 IMPLEMENT를 fail로 끝내고 STOP한다.
   - step end ok 뒤 인계 보고를 한다: resume_draft, HEAD·tree·diff 해시, 원바이트 해시, W·L, 원장 잔여 예산, BASE_PROBE 결과 파일 SHA256과 summary.
3. 사용자가 Claude 세션에 RESUME 문장과 역할 승인을 전달한다. Claude는 다음을 순서대로 한다.
   - 상태·바이트·원장·만료·예산·§2.5 보존을 대조한다.
   - record-message RESUME을 새 nonce로 기록한다.
   - ENV_PROBE를 한 번 실행한다.
4. Claude 두 번째 IMPLEMENT: §6.2 시험과 §6.3 문서를 Edit·Write 도구로 반영한다. 이 정상 인계는 수정 회차가 아니다.
5. LINT(CHECK_COMMAND_1) → TYPECHECK(CHECK_COMMAND_2) → TEST_TARGETED(CHECK_COMMAND_3). 실패하면 §8.4 검사 수정 회차를 따른다(재시험 명령은 §8.4 표).
6. 검토 1(§7). 직전에 S-기록 R1a와 매니페스트 MR1a, 직후에 R1b와 MR1b를 만든다. 지적은 §7.3으로 대조·분류한다.
7. 검토 1의 결과에 따라 분기한다.
   - 통과(§7.4)하면 9로 간다.
   - CONFIRMED가 있고 §8.2의 분기 진입 조건을 모두 만족하면: §8.4 검토 수정 회차 → LINT → TYPECHECK → TEST_TARGETED(CHECK_COMMAND_5) → 검토 2(직전 R2a·MR2a, 직후 R2b·MR2b).
   - CONFIRMED가 있고 진입 조건을 하나라도 못 맞추면 STOP한다.
8. 검토 2가 통과하지 않으면 STOP한다.
9. 통과한 검토의 직전 기록을 S_REV, 직전 매니페스트를 MF_REV로 고정한다(§9.1). 이후 소스는 바꾸지 않는다.
10. TEST_FULL(CHECK_COMMAND_6). 직전·직후 S-기록과 매니페스트가 S_REV·MF_REV와 같아야 한다.
11. LOCAL_AUDIT(매니페스트 포함) → stage → LOCAL_COMMIT(Ci 한 번) → §9.3 커밋 뒤 확인 → CLEAN_E2E 직전 기록 → CLEAN_E2E(CHECK_COMMAND_7, 집중 E2E).
12. §2.5 보존 대조 → LOCAL_DONE → pr-text 등록 → READY_TO_PUBLISH → publish-draft 보고. 여기서 멈춘다.
공통 조건:
- 각 검사 전후 tracked 상태와 ignored 최상위 항목이 같아야 한다.
- LOCAL_COMMIT 바로 앞 완료 step은 LOCAL_AUDIT여야 한다.
Ci:
- 메시지: fix(guard): separate command options from path arguments
- 본문: guard 인자 경계 규칙(G1–G4), 시험 시각 보정, 예약 명령 줄바꿈 수정을 함께 적는다.
- 트레일러: Co-Authored-By: Codex <noreply@openai.com>, Co-Authored-By: Claude Code <noreply@anthropic.com>

### 5.3 step·명령·pytest 호출 대응

| taskctl step | 명령 | 실제 pytest 호출 | 범위 | 보고 표기 |
| --- | --- | --- | --- | --- |
| LINT | CHECK_COMMAND_1 | 0 | ruff 다섯 파일 | lint |
| TYPECHECK | CHECK_COMMAND_2 | 0 | pyproject mypy files | typecheck |
| TEST_TARGETED 첫 회 | CHECK_COMMAND_3 | 1 | 관련 7개 파일 | 관련 시험 1차 |
| TEST_TARGETED 검사 수정 뒤 | CHECK_COMMAND_4 | 1 | 관련 7개 파일 | 관련 시험 2차 |
| TEST_TARGETED 검토 수정 뒤 | CHECK_COMMAND_5 | 1 | 관련 7개 파일 | 관련 시험 3차 |
| TEST_FULL | CHECK_COMMAND_6 | 1 | 저장소 전체 | 전체 시험 |
| CLEAN_E2E | CHECK_COMMAND_7 | 1 | 관련 7개 파일 | 집중 E2E(7개 파일) |
관련 7개 파일: tests/test_agent_guard.py, tests/test_repo_hygiene.py, tests/test_skills.py, tests/test_controlled_read_diagnose.py, tests/test_redaction_and_cli.py, tests/test_scanner.py, tests/test_econ_fwd_collection.py
규칙:
- CHECK_COMMAND_3–7은 각각 최대 한 번이다. 3은 첫 관련 시험, 4는 검사 수정 회차 뒤, 5는 검토 수정 회차 뒤에만 쓴다.
  예외: CHECK_COMMAND_3을 쓰기 전에 LINT·TYPECHECK가 실패해 검사 수정 회차를 쓰면, 그 뒤 첫 관련 시험은 CHECK_COMMAND_3이다. 이 경우 4는 쓰지 않는다.
- CHECK_COMMAND_1·2는 수정 회차 뒤 다시 실행할 수 있다(각각 최대 1 + 수정 회차 수).
- 다른 step에 CHECK_COMMAND_6·7을 쓰지 않는다. 집중 E2E를 전체 시험으로 표현하지 않는다.
- 실제 pytest 호출: 계획 3회(3·6·7), 최대 5회.
  - taskctl의 full_pytest_runs는 TEST_FULL step 수만 센다. 실제 호출 수는 원장 밖에서 step마다 보고한다.
  - BASE_PROBE는 pytest 호출이 아니며 시험 결과로 보고하지 않는다(§6.4).

## 6. 구현 범위

### 6.1 guard 요구

기본 원칙:
- BASE의 전체 문자열 판정(PROTECTED·MUTATE·redirect·locked·deny·ask 규칙)은 그대로 유지한다.
- controlled_read와 taskctl 판정은 바꾸지 않는다.
- 판정은 아래 표의 두 경우만 BASE와 달라질 수 있다. 그 밖의 모든 입력은 BASE와 같은 (action, rule)을 내야 한다.
| 변경 | 조건 | 규칙 |
| --- | --- | --- |
| 완화: BASE protected-path DENY → PASS | 아래 예외 허용 형식이고 G1–G3을 모두 만족하며, 뒤의 다른 규칙이 ASK·DENY를 내지 않을 때 | 기존 GUARD-06 예외 |
| 강화: BASE의 PASS·ASK → protected-path DENY | G4의 변경 명령에서 피연산자 단어가 단어 단위 보호 경로이고 BASE 판정이 DENY가 아닐 때 | G4 |
DENY→ASK, ASK→PASS, 표 밖의 완화·강화는 금지한다.

예외를 허용하는 명령 형식과 제외 위치(GUARD-06과 같다):
| 명령 형식 | 제외 위치 |
| --- | --- |
| sha256sum [--] FILE | FILE 하나 |
| wc -c [--] FILE | FILE 하나 |
| cmp [--] FILE1 FILE2 | 두 파일 |
| git [-C DIR] status | DIR |
| git [-C DIR] diff -- PATH, git [-C DIR] log -- PATH | DIR와 PATH 하나 |
| git [-C DIR] show REV:PATH, git [-C DIR] cat-file -p REV:PATH | DIR와 PATH 부분. REV는 계속 검사 |
| git [-C DIR] ls-tree REV -- PATH | DIR와 PATH 하나 |
| git [-C DIR] add -- FILE | DIR와 실제 단일 일반 파일 |
GUARD-06의 세부 규칙은 유지한다:
- -C는 분리형 대문자만 받는다.
- add는 CWD와 -C를 순서대로 적용해 해석한다. 없는 파일·디렉터리·링크·junction·pathspec magic·glob·다중 경로·-A/-u/-p/-f/-N은 예외에서 뺀다.
- 판정 시점과 실행 사이의 경합은 보장하지 않는다.
- stage PASS는 파일 수정 승인을 대신하지 않는다.
- git diff 출력 옵션에는 예외가 없다.

G1 실행 파일 이름(지적 2):
- 실행 파일 이름은 첫 단어의 따옴표를 처리한 결과다. 그 결과가 정확히 다음 소문자 이름 중 하나일 때만 인정한다.
  - 예외 허용 형식: sha256sum, wc, cmp, git
  - G4 변경 명령: rm, rmdir, unlink, mv, cp, ln, tee, touch, truncate, shred, chmod, chown, dd, sed, perl, git
- 디렉터리 접두를 떼거나 .exe 접미를 떼지 않는다. 대소문자를 바꾸지 않는다.
  - 예: "sha256sum"은 따옴표 처리 뒤 sha256sum이므로 인정한다.
  - SHA256SUM, Sha256sum, sha256sum.exe, /usr/bin/sha256sum, GIT, git.exe, /usr/bin/rm, RM, rm.exe는 인정하지 않는다.
- 인정하지 않은 이름의 명령은 완화도 강화도 하지 않고 BASE 판정을 낸다. BASE의 전체 문자열 판정이 이런 표기를 어떻게 처리하는지는 바꾸지 않는다.
G2 따옴표 없는 확장 구문(지적 3):
- 완화는 원문 전체가 다음 조건을 모두 만족할 때만 적용한다.
  - BASE·GUARD-06의 문자 필터를 통과한다. 원문(따옴표 안 포함)에 \ ; & | < > ( ) ` $ * ? [ ] { } CR LF가 없다.
  - 따옴표 밖에 ~, !, # 문자가 하나도 없다. 위치를 따지지 않는 보수 규칙이다.
- 작은따옴표·큰따옴표 안의 ~, !, #은 문자로 취급하며 완화를 막지 않는다.
- 따옴표 밖 판정은 원문의 셸 단어 구간을 따옴표 상태와 함께 읽어 정한다. shlex 결과(따옴표 제거 뒤)만으로 정하지 않는다.
- 이 조건을 만족하지 못하면 BASE 판정을 낸다.
G3 -- 뒤 파일명(지적 4):
- sha256sum·wc -c·cmp:
  - --가 있으면 그 뒤의 비어 있지 않은 단어는 -로 시작해도 파일명이다.
  - --가 없으면 -로 시작하는 피연산자가 있을 때 완화하지 않는다.
  - :로 시작하는 단어는 파일명으로 본다.
- git diff·log·ls-tree·add의 -- 뒤 PATH:
  - -로 시작해도 경로로 본다.
  - :로 시작하면 pathspec magic이므로 완화하지 않는다.
- git show·cat-file의 REV:PATH:
  - REV는 비어 있지 않고 -로 시작하지 않아야 한다.
  - PATH 부분은 비어 있지 않고 :로 시작하지 않아야 한다.
- 빈 단어는 어느 형식에서도 완화하지 않는다.
- add의 일반 파일 조건은 그대로 적용한다.
G4 단어 단위 보호 판정의 적용 범위(지적 5):
- 단어 단위 보호 패턴: 따옴표를 제거한 단어 하나 안에서, 공백을 포함한 task ID나 ERRATA 파일명까지 보호 경로로 인식하는 패턴(GUARD-06의 _protected_word와 같은 대상)
- 이 패턴은 아래 변경 명령의 피연산자 위치에만 적용한다. 문자열이 경로처럼 보이는지 문장처럼 보이는지는 따지지 않고, 명령과 인자 위치로만 정한다.
- 적용 대상(단일 단순 Bash 명령으로 G2의 문자 필터를 통과할 때. 따옴표 밖 ~·!·#은 이 강화 판정을 막지 않는다):
  - G1의 변경 명령 이름(git 제외): 피연산자 위치는 프로그램 다음의 모든 단어다.
    - dd의 of=·if= 값, sed·perl의 스크립트 인자처럼 옵션·값이 섞인 단어도 패턴 검색 대상이다. 단어 안에서 패턴이 발견되면 해당한다.
  - git [-C DIR] rm|mv|checkout|restore: 피연산자 위치는 하위 명령 다음의 모든 단어다.
- 적용 대상이 아닌 경우: 이때는 단어 단위 패턴을 쓰지 않고 BASE 판정을 그대로 낸다.
  - G1에서 인정하지 않은 이름
  - 그 밖의 명령(printf, echo, cat, 알 수 없는 명령, python, 다른 git 하위 명령 등)
  - 복합 셸 구문(파이프, ;, &&, ||, redirect, 치환, 역슬래시, 줄바꿈)
  - PowerShell, 미지원 구문
- 공백 경로 변경 거부 요구와의 관계:
  - 단일 단순 Bash의 위 변경 명령은 공백 task ID·ERRATA 경로를 거부한다.
  - 복합 구문·PowerShell·인정하지 않은 실행 파일 표기 안의 공백 경로 변경은 BASE 판정이 그대로 나온다. 이는 BASE의 기존 한계이며 이 계약이 고친다고 주장하지 않는다. 문서(§6.3)와 시험(T9)에 그 판정을 고정한다.
- G4는 완화 규칙의 일부가 아니다. 예외 허용 형식(sha256sum·wc·cmp·git 읽기 하위 명령)에는 단어 단위 패턴을 쓰지 않는다. 그 결과는 BASE 판정이나 완화 판정 중 하나다.
- BASE 판정이 이미 DENY이면 그 (action, rule)을 그대로 낸다. 규칙 이름을 protected-path로 바꾸지 않는다.
- 그 밖에 G4가 적용되면 DENY protected-path를 낸다. 뒤의 규칙이 그 DENY를 ASK·PASS로 바꾸지 않는다.

### 6.2 guard 시험 요구

공통:
- 기존 BASE 시험의 skip·xfail·시간 단언·판정 단언·보안 정책은 바꾸지 않는다.
- GUARD-03~06이 추가한 gc_ 시험과 GUARD-06이 고친 gp_ 시험은 아래 요구대로 고칠 수 있다. BASE 시험은 T5·T12 범위 안에서만 고친다. 실제 거부 판정을 약화하지 않는다.
- 시험은 guard.decide·check_command 같은 판정 함수만 호출한다. 판정 대상 명령을 셸이나 subprocess로 실행하지 않는다. 보호 파일을 수정하는 시험을 만들지 않는다.
- BASE_PROBE 사례와의 대응:
  - T6–T11은 부록 A의 사례 ID별 명령 형식과 분류를 시험한다. 각 시험 이름이나 parametrize id에 사례 ID를 넣는다.
  - 기대값은 시험에 리터럴로 적는다. 그 값은 BASE_PROBE 결과 파일의 해당 사례 new 판정과 같아야 한다.
  - 시험의 합성 경로 구조는 부록 A의 FILES와 같은 상대 구조를 tmp_path 아래에 만든다.
- 완화 PASS를 단언하는 시험의 경로는 BASE 판정이 protected-path DENY인 경로여야 한다(BASE_PROBE의 RELAX 사례). 예외 없이도 PASS인 경로로 완화를 단언하지 않는다.
유지할 GUARD-06 요구:
- T1: 허용 읽기와, 같은 경로를 실제로 바꾸는 명령의 짝
- T2: 공백·인용 경로 인식과 변경 거부
- T3: 출력 옵션의 BASE 판정 유지
- T4: 인용 옵션, -C/-c, 붙임형·혼용 구분
- T5: session/outside 형제 경로의 실제 생성과 lookup 호출 단언, main의 기본 ROOT 유지와 합성 root 주입 seam
- GUARD-03 시험의 git add -A 기대 규칙명은 BASE의 git DENY로 유지한다.
새 요구(사례 ID는 부록 A):
- T6(G1): G1-01–G1-09
- T7(G2): G2-01–G2-07
- T8(G3): G3-01–G3-11. 각 경로가 보호 경로로 인식되는지도 함께 단언한다.
- T9(G4): G4-01–G4-17. 문장 인자의 BASE 판정, 같은 인자의 변경 위치 강화, 인정하지 않은 실행 파일 표기, 복합 구문, PowerShell, git 하위 명령
- T10(지적 6): T10-01–T10-18
  - tmp_path 아래에 실제 합성 파일을 만든다.
  - 다음을 단언한다.
    - 대상 경로가 단어 단위 보호 경로로 인식되고, 각 판정이 사례 분류대로다.
    - 판정 뒤 합성 파일들의 원바이트 SHA256과 tmp_path 아래 파일 목록이 판정 전과 같다.
- T11(지적 7): T11-01–T11-06
  - 보호 패턴에 실제로 맞는 경로 안에 옵션 같은 문자열을 둔다.
  - 각 경로의 rm 판정이 BASE와 같은 DENY protected-path임을 먼저 단언한다.
  - 그다음 git -C 형식의 PASS를 단언한다.
- T12(지적 8):
  - 내부 오류 시험은 lookup(_worktree_roots)과 그 뒤 처리(_check_relative)의 호출을 순서대로 기록한다.
  - 다음을 단언한다.
    - lookup이 session root로 먼저 호출된다.
    - 뒤 처리가 그다음에 호출된다.
    - 종료 코드는 2다.
  - lookup 안 오류 시험은 뒤 처리가 호출되지 않았음도 단언한다.
- T13(지적 1 예방): 예외 허용 형식 PASS 목록과 거부 유지 목록의 템플릿이 서로 겹치지 않음을 단언한다.

### 6.3 문서 요구(docs/agent_workflow.md)

GUARD-COMMAND-03 예외 절을 실제 코드와 같게 고친다:
- 판정 변경 표(완화·강화 두 경우)
- 예외를 허용하는 명령 형식 표
- G1–G4 규칙과 예
- 미지원 처리
- 한계:
  - 판정과 실행 사이의 경합
  - 출력 옵션
  - 복합 구문·PowerShell·인정하지 않은 실행 파일 표기 안의 공백 경로 변경은 BASE 판정을 유지한다는 점
  - 완전한 셸 보안 경계가 아니라는 점
- 활성 hook에 자동 배포하지 않는다는 문장은 유지한다.

### 6.4 BASE_PROBE

목적: BASE guard와 새 guard의 판정을 고정 사례로 비교해 §6.1 표 밖의 차이가 없음을 IMPLEMENT 안에서 확인한다. 시험의 기대 리터럴과 검토 자료의 근거로 쓴다.
성격:
- 판정 함수(decide)만 호출한다. 사례의 명령은 실행하지 않는다.
- pytest가 아니며 시험 결과로 보고하지 않는다.
- 원장 밖의 별도 시험 단계가 아니다. Codex IMPLEMENT step 안에서만 실행하고, 그 IMPLEMENT의 시간과 회차에 포함한다(§8).
- 실행 횟수 한도: 첫 IMPLEMENT 1회 + guard.py를 바꾸는 Codex 수정 IMPLEMENT마다 1회. 원장 밖 집계 PROBE_RUNS로 센다.
고정값:
- BASE commit dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
- BASE guard blob 64730e02ed4e93cbbd3a19f28eb174ea84287a38(.claude/hooks/guard.py), 29724 B, SHA256 ef66135c867eaf37005fa9782e70debaee25496999d4f69775adeebb3a41df87, CR 0
- 스크립트 T/base-probe/probe.py: 부록 A 코드 블록, 7904 B, SHA256 9e1112d2b9ab36867a7c33e2fc1af5e8bd9e5010d9a345995847351cedc13de8, LF, 마지막 줄 뒤 LF 하나
스크립트 생성(Codex, 첫 IMPLEMENT 안, 한 번):
- 부록 A의 코드 블록 사이 줄을 UTF-8·LF로 T/base-probe/probe.py에 새 파일로 쓴다.
- SHA256·크기가 위 값과 다르면 IMPLEMENT를 fail로 끝내고 STOP한다.
- 이후 실행은 같은 파일을 재사용하며, 실행 전에 SHA256을 다시 확인한다.
실행 명령(FRAME_MAIN_CMD 본문 형식, CWD WT, <NN>은 호출 번호):
./.venv/Scripts/python.exe -P -B C:/mltmp/guard-command-07/base-probe/probe.py --run-dir C:/mltmp/guard-command-07/base-probe/<NN>-run --out C:/mltmp/guard-command-07/base-probe/<NN>-codex-BASE_DECISIONS.json
동작(부록 A 스크립트):
1. --run-dir나 --out이 이미 있으면 출력 후 코드 5로 끝난다.
2. git cat-file blob <BASE blob>으로 BASE guard 바이트를 읽는다. SHA256·크기가 다르면 코드 4로 끝난다.
3. run-dir를 만들고 BASE 바이트를 run-dir/base_guard.py에 새 파일로 쓴다.
4. run-dir/work 아래에 FILES의 합성 파일을 만든다. 각 파일 내용은 "probe\n"이다.
5. 모듈을 import한다.
   - BASE: importlib.util.spec_from_file_location("g07_base_guard", run-dir/base_guard.py)
   - 새 guard: importlib.util.spec_from_file_location("g07_new_guard", WT/.claude/hooks/guard.py)
   - 각 모듈은 module_from_spec 다음, exec_module 전에 sys.modules[<모듈 이름>]에 등록한다.
   - sys.dont_write_bytecode = True. 모듈의 ROOT 기본값은 쓰지 않는다.
6. 사례마다 같은 입력으로 두 모듈의 decide를 호출한다.
   - payload: {"tool_name": <tool>, "tool_input": {"command": <명령>}, "cwd": <work>}
   - root 인자: <work>
7. 각 사례의 (action, rule)을 기록하고 분류 판정을 한다.
분류와 허용 차이 판정:
| 분류 | 통과 조건 |
| --- | --- |
| BASE | 새 판정 = BASE 판정 |
| RELAX | BASE 판정 = (deny, protected-path)이고 새 action = pass |
| TIGHTEN | BASE action이 deny이면 새 판정 = BASE 판정, 아니면 새 판정 = (deny, protected-path) |
| BASE_DENY | BASE 판정 = 새 판정 = (deny, protected-path) |
- RELAX는 §6.1 완화, TIGHTEN은 §6.1 강화에 대응한다. 그 밖의 분류에서 BASE와 다르면 표 밖 차이다.
출력 JSON:
- schema moneylab.guard07.base_probe/1
- 필드: base_commit, base_blob, base_sha256, new_sha256, new_bytes, run_dir, work
- cases[]: id, tool, template, command, class, base, new, ok
- summary: total, ok, failed_ids
- 들여쓰기 1, 키 정렬, UTF-8, LF
종료 코드:
- 0: 모든 사례 통과
- 3: 통과하지 못한 사례가 있음
- 4: BASE blob 불일치
- 5: 출력 경로가 이미 있음
- 6: 그 밖의 예외
- 0이 아니면 IMPLEMENT를 fail로 끝내고 STOP한다. 첫 IMPLEMENT 실패는 검사 실패가 아니므로 검사 수정 회차를 쓰지 않는다.
BASE 판정 전제(실행 미확인):
- RELAX 사례는 BASE 판정이 (deny, protected-path)라고 전제한다. BASE_DENY 사례도 같은 전제를 쓴다.
- 이 전제는 실행으로 확인하지 않았다. 정적 근거만 있다.
  - 합성 경로에 T-DD·-dd처럼 dd 단어를 넣었다.
  - BASE guard blob의 MUTATE 패턴(299줄)에 dd가 있다. 그래서 BASE 전체 문자열 판정이 protected-path DENY를 낼 것으로 판단했다.
- 전제가 맞지 않으면 probe는 코드 3으로 끝난다. 처리:
  - IMPLEMENT를 fail로 끝내고 STOP한다.
  - 결과 JSON과 run-dir를 보존한다.
  - 사례 기대값·분류·스크립트를 실행 중에 고쳐 다시 실행하지 않는다.
  - BASE 전제 불일치를 새 guard 결함으로 단정하지 않는다. 사례별 base·new 판정을 그대로 보고한다. 새 guard 결함인지 전제 불일치인지는 사용자가 정한다.
관측 한계:
- 사례의 절대 경로는 T 아래이고, pytest 시험의 경로는 tmp_path 아래다. 두 경로에 MUTATE·보호 패턴 단어가 없다는 가정에서 판정이 같다고 본다.
- 시험 리터럴과 probe 결과가 다르면 관련 시험 실패나 §7 지적으로 드러난다.
- 사례는 스크립트 실행 형식(SCRIPT_RUN)을 포함하지 않는다.
Claude는 결과 파일을 Read 도구로 읽는다. 파일 SHA256을 §7 자료에 넣는다.

## 7. Codex CLI 소스 검토

### 7.1 호출

검토는 LINT·TYPECHECK·TEST_TARGETED가 성공한 뒤, TEST_FULL 전에 한다. 최대 2회다.
호출 형식(Claude, Git Bash, 입력은 stdin):
"$(cygpath -m "$LOCALAPPDATA")/Programs/OpenAI/Codex/bin/codex.exe" --cd "$WT" --sandbox read-only --ask-for-approval never exec --ephemeral --json
호출 규칙:
- 실행 직전에 실제 실행 파일 경로, SHA256, 버전을 기록한다.
- 종료 코드가 0이 아니면 STOP한다. 호출은 §4.3 감시 대상이다.
- 출력 JSON과 stderr는 T/review/에 새 파일로 쓴다. reviewer는 도구 호출·편집·시험 없이 stdin 자료만 검토한다.
- 이 검토는 별도 호출 검토다. 사람·CI의 독립 검증이라고 부르지 않는다.
- 호출 직전·직후의 S-기록과 매니페스트가 서로 같아야 한다. 다르면 STOP한다.

### 7.2 자료

stdin 자료는 저장소 밖 기록된 생성 스크립트로 T/review/<NN>-claude-REVIEW_INPUT-R<n>.md에 새로 만든다.
생성 스크립트:
- 로그는 바이트로 읽고 UTF-8 errors='replace'로 해독한다.
- 생성물의 SHA256·크기를 기록한다.
- 이 스크립트는 검토 자료를 만들기 위한 것이다. 출력은 저장소 밖에만 쓰고, 보호 소스 원문을 Claude에게 출력하지 않는다.
자료 구성:
- A. 지시
  - 검토 범위: §6 요구 위반, 정확성 결함, 시험이 요구를 실제로 검증하는지, 문서와 코드의 일치
  - 지적 형식:
    - 각 지적에는 근거 원문 줄을 "파일:줄번호" 형식으로 한 줄 이상 그대로 인용한다.
    - 판정 지적에는 구체적 입력과, 기대 판정·실제 판정을 적는다.
  - 마지막 줄은 정확히 REVIEW_RESULT: NO_FINDINGS 또는 REVIEW_RESULT: FINDINGS <수>다.
  - 바이트 대조·S-기록·매니페스트 검증은 reviewer의 일이 아니라고 적는다.
- B. 이 계약의 §6 전문, 부록 A 사례 목록, §2.4 GUARD-06 지적 대조
- C. S-기록, 입력 대비 차이(§3.2), BASE_PROBE 결과 파일 SHA256과 그 내용
- D. 실행 증거: LINT·TYPECHECK 출력, 관련 시험 결과 줄
- E. BASE 대비 diff
- F. 여섯 파일의 BASE 원문
- G. 여섯 파일의 작업 원문. 각 줄 앞에 줄번호를 붙인다.
- 검토 2에서는 추가로 넣는다: 검토 1 지적 원문, §7.3 분류 기록, 검토 1 이후 diff
참고 관측(GUARD-06): 입력 678661 B, 입력 토큰 211530, 호출 31 s.

### 7.3 지적 대조와 분류

검토 출력을 받으면 Claude는 다음 단계를 다른 일보다 먼저 한다:
1. 지적마다 인용된 원문 줄을 실제 작업 파일에서 Read·Grep 도구로 찾는다.
2. 분류를 정한다.
   - MISREAD: 인용이 실제 원문과 다르거나, 지적의 사실 전제가 실제 원문과 모순된다.
     - 그 모순을 보여 주는 원문 줄을 "파일:줄번호"로 그대로 인용할 수 있을 때만 쓴다.
     - 판단만 다르고 사실 모순이 없으면 MISREAD가 아니다.
   - CONFIRMED: MISREAD가 아닌 모든 지적. 원문만으로 판단할 수 없는 지적도 CONFIRMED로 취급한다.
   - CONFIRMED_OUT_OF_SCOPE: 고치려면 ALLOWED_FILES 밖 변경이나 계약 변경이 필요한 CONFIRMED. 즉시 STOP 사유다.
3. 분류 기록을 T/review/<NN>-claude-CLASSIFY-R<n>.md에 새 파일로 쓴다.
   - 지적별 내용: 지적 번호, 원문 요약, 분류, 근거 인용, 대응 요구(§6 항목)
   - 번호 없는 부가 문장은 지적으로 세지 않고 기록만 한다.
4. 분류 기록의 SHA256을 보고에 넣는다. 지적 원문 파일은 고치지 않는다.
분류는 Claude의 판단(CLAUDE_REPORTED)이다. 최종 보고에 원문과 분류를 함께 낸다.

### 7.4 통과와 STOP

검토 통과:
- 종료 코드 0이고 마지막 줄 형식이 맞아야 한다.
- 결과가 NO_FINDINGS이거나, 모든 지적이 MISREAD여야 한다.
검토 1 결과 처리:
- 통과하면 검토 2를 쓰지 않고 TEST_FULL 단계로 간다.
- CONFIRMED가 하나라도 있으면 §8.2의 분기 진입 조건을 확인한다.
  - 모두 만족하면 §8.4 검토 수정 회차를 한 번 쓴 뒤 검토 2를 한다.
  - 하나라도 못 맞추면 STOP한다.
- 검토 수정 기회는 보장되지 않는다. 조건부 분기다.
검토 2 결과 처리:
- 통과하지 않으면 STOP한다. 미해결 CONFIRMED, 새 CONFIRMED, CONFIRMED_OUT_OF_SCOPE가 모두 해당한다.
- 세 번째 검토는 없다.
공통:
- 형식 오류(마지막 줄 없음·불일치)는 재호출하지 않고 STOP한다.
- 검토 1의 CONFIRMED가 검토 1 이후 수정에서 다뤄지지 않은 채 남아 있으면, 검토 2가 다시 지적하지 않아도 STOP한다. Claude가 분류 기록과 diff로 대응 여부를 확인한다.

## 8. 예산과 시간

### 8.1 시계와 한도

- 원장 시간 L: init(DELEGATE 이벤트) 시각부터 잰다.
- 작업 시계 W: M_GATE 시작부터 잰다.
- 기한 기준(GUARD-07 설계 변경):
  - 이 계약은 기한과 단계 시작 조건을 L로 판단할 것을 제안한다. GUARD-06은 W로 판단했다. 이 변경은 GUARD-07에서 새로 제안하는 설계다.
  - 이유: taskctl의 BUDGET_TIME_SECONDS는 L로 집행된다. 계약 기한을 같은 시계에 맞춰 두 기준이 어긋나지 않게 한다.
  - W 기준을 쓰는 설계도 가능하다. 그 경우 init 전 시간만큼 이 계약의 모든 시작 조건이 앞당겨진다.
  - W와 init 전 시간(W − L)은 계속 기록하고 보고한다.
- L은 실행 시점에 taskctl status의 elapsed_seconds나 (현재 UTC − init의 DELEGATE UTC)로 얻는다.
- 원장 한도: 시간 14400 s, FIX 2(실패한 CHECK 뒤 IMPLEMENT 수), TEST_FULL 1, 같은 실패 2
- 이전 작업(GUARD-01~06)의 시간·소비량·판정은 이 계약의 예산에 넣지 않고 바꾸지 않는다.

### 8.2 단계 계획과 시작 조건(L 기준)

단계 계획값(인계 대기 시간 포함):
| 단계 | 범위 | 계획값 | 근거 |
| --- | --- | --- | --- |
| S1 구현·관련 검사 | init부터 TEST_TARGETED ok까지(SETUP_ENV, Codex IMPLEMENT·BASE_PROBE, 인계, Claude IMPLEMENT, LINT, TYPECHECK, 검사 수정 회차) | 4000 s | 아래 S1 근거 |
| S2 검토 1 | 자료 생성부터 분류 기록까지 | 600 s | GUARD-06 검토 호출 31 s + 자료 생성·분류(판단 추정) |
| S3 검토 수정 회차(분기) | 인계 2회, Codex·Claude IMPLEMENT, BASE_PROBE, LINT, TYPECHECK, CHECK_COMMAND_5 | 2700 s | 아래 S3 근거 |
| S4 검토 2(분기) | 자료 생성부터 분류 기록까지 | 600 s | S2와 같음 |
| S5 전체 시험 | TEST_FULL step start부터 step end까지 | 5900 s | GUARD-06 호출 UTC 차이 5258 s × 1.10 = 5784 |
| S6 감사·커밋 | LOCAL_AUDIT부터 §9.3 확인까지 | 400 s | 판단 추정 |
| S7 집중 E2E | CLEAN_E2E step start부터 step end까지 | 900 s | GUARD-06 관련 시험 655 s × 1.10 = 721 |
| S8 마무리 | 보존 대조부터 publish-draft 보고까지 | 300 s | 판단 추정 |
S1 근거:
- GUARD-06의 init부터 관련 시험 1차 종료까지 L은 약 2081 s였다(원장 elapsed 1355 s 시점 2026-12-10T11:47:07.9Z에서 역산, 관련 시험 종료 11:59:13.6Z). 그때 구현은 입력 복사뿐이었다.
- GUARD-07은 guard.py 구현, BASE_PROBE, 시험·문서 작성이 더해진다. 그 추가분을 약 1900 s로 본 판단 추정이다. 관측 근거는 없다.
S3 근거:
- 인계 2회(Claude→Codex, Codex→Claude): 1회 600 s씩 1200 s. 판단 추정이며 GUARD-06에서 인계 대기 실측값은 기록되지 않았다.
- Codex 수정·BASE_PROBE 360 s, Claude 수정 300 s: 판단 추정
- LINT·TYPECHECK 60 s: GUARD-06 실측 약 21 s(3 s + 18 s)에 여유를 더했다.
- CHECK_COMMAND_5 721 s: 655 s × 1.10
- 합계 2641 s를 2700 s로 올렸다.
- guard.py 변경이 필요 없는 회차라도 계획값은 줄이지 않는다.
두 계획(계획 B는 조건부 분기다):
| 계획 | 단계 | 합계 | 14400 대비 |
| --- | --- | --- | --- |
| A(분기 없음) | S1, S2, S5, S6, S7, S8 | 12100 s | 여유 2300 s |
| B(검토 수정·재검토 포함) | S1–S8 | 15400 s | 1000 s 초과 |
- 계획 B는 계획값 그대로는 기한 안에 들어가지 않는다. 기본 경로는 계획 A다.
- 검토 수정 분기 진입 조건(모두 만족해야 한다):
  - 검토 1의 분류 기록을 마친 시점의 L ≤ 3600 s(S3 시작 조건). S1·S2 실측 합이 계획값 합 4600 s보다 1000 s 이상 짧아야 만족할 수 있다.
  - 검토 1에 CONFIRMED_OUT_OF_SCOPE가 없다.
  - §8.4 수정 시작 조건: REVIEW_FIX_ROUNDS 0, CHECK_COMMAND_5 미사용, TEST_FULL 미시작, taskctl 예산·만료 안
- 하나라도 못 맞추면 수정하지 않고 STOP한다.
- 진입 뒤 CHECK_COMMAND_5와 S4도 아래 시작 조건을 따로 만족해야 한다. 못 맞추면 STOP한다.
- 모든 실행에 수정 기회가 있다는 뜻이 아니다. 예산과 시작 조건은 바꾸지 않는다.
- 시간 추정치를 근거 없이 줄여 계획 B를 맞추지 않는다.
시작 조건(L, 그 단계와 뒤에 반드시 올 단계의 계획값으로 계산):
| 단계 | 시작 조건 | 계산 |
| --- | --- | --- |
| S2 | ≤ 6300 s | 14400 − (600 + 5900 + 400 + 900 + 300) |
| S3 | ≤ 3600 s | 14400 − (2700 + 600 + 5900 + 400 + 900 + 300) |
| S4 | ≤ 6300 s | 14400 − (600 + 5900 + 400 + 900 + 300) |
| S5 | ≤ 6900 s | 14400 − (5900 + 400 + 900 + 300) |
| S6 | ≤ 12800 s | 14400 − (400 + 900 + 300) |
| S7 | ≤ 13200 s | 14400 − (900 + 300) |
| S8 | ≤ 14100 s | 14400 − 300 |
TEST_TARGETED 추가 시작 조건: L + ⌈1.10 × E⌉ ≤ 한도. 한도는 그 TEST_TARGETED가 속한 단계 바로 다음 단계의 시작 조건이다.
- CHECK_COMMAND_3·4: E는 CHECK_COMMAND_3에서는 655 s(GUARD-06 실측), 4에서는 CHECK_COMMAND_3의 호출 UTC 차이다. 한도 6300(S2). CHECK_COMMAND_3은 L ≤ 6300 − 721 = 5579
- CHECK_COMMAND_5: E는 직전 TEST_TARGETED의 호출 UTC 차이, 한도 6300(S4)
- G1–G4 시험 추가로 관련 시험 시간이 늘 수 있다. 실측이 E를 넘으면 다음 조건을 실측으로 다시 판단한다.

### 8.3 기한과 초과 처리

기한:
- L = 14400 s는 성공 완료와 후속 단계 진입의 기한이다.
- 성공 완료는 LOCAL_DONE까지의 모든 성공 step, pr-text 등록, READY_TO_PUBLISH, publish-draft 보고가 L ≤ 14400 s 안에 끝난 경우뿐이다.
- 어떤 단계·step·호출도 L > 14400 s에서 새로 시작하지 않는다. 예외는 종료 결과 기록과 STOP 기록이다.
- taskctl도 L ≥ 14400에서 새 step 시작을 BUDGET_TIME으로 거부한다.
계획값 초과(기한 안):
- 실행 중인 pytest·검토는 중단하지 않는다.
- 끝난 뒤 실측을 기록하고, 다음 단계의 시작 조건을 실제 L로 판단한다. 충족하지 못하면 STOP한다.
기한 초과(실행 중 L이 14400 s를 넘은 경우):
- 실행 중인 호출은 종료까지 기다린다.
- 그 호출의 종료 결과만 기록한다: 종료 코드, 결과 줄, 종료 UTC, 로그·JUnit SHA256, step end. 결과가 성공이어도 참고값이다.
- 이어서 STOP을 기록한다. 그 밖의 step·검사·검토·감사·stage·커밋·E2E는 시작하지 않는다.
금지: 예산 복구, 예산·기한·만료 연장, 기한 초과 뒤 새 호출 시작.

### 8.4 수정 회차와 원장 밖 집계

수정 회차의 정의:
- 하나의 원인(CHECK 실패 하나, 또는 검토 1의 CONFIRMED 묶음)에 대해 다음 LINT 전까지 연 IMPLEMENT step들의 묶음이다.
- 한 회차는 guard.py 변경을 위한 Codex IMPLEMENT 하나와 그 밖의 파일을 위한 Claude IMPLEMENT 하나까지 가질 수 있다. 두 IMPLEMENT는 순차로 한다.
종류와 한도:
| 종류 | 원인 | 한도 | 원장 집계 | 재시험 |
| --- | --- | --- | --- | --- |
| 검사 수정 회차(검토 1 전에만) | 실패한 LINT·TYPECHECK·TEST_TARGETED | 1회 | IMPLEMENT마다 fixes +1(최대 2) | LINT, TYPECHECK, CHECK_COMMAND_4(3을 아직 쓰지 않았으면 3) |
| 검토 수정 회차 | 검토 1의 CONFIRMED | 1회 | 집계되지 않음(앞 CHECK가 ok) | LINT, TYPECHECK, CHECK_COMMAND_5, 검토 2 |
원장 밖 집계 기준(Claude가 기록하고 step마다 보고. Codex 담당 항목은 인계 보고 값을 옮긴다):
- REVIEW_CALLS: 검토 호출 수. 한도 2. 호출 시작 시 센다. 종료 코드와 무관하다.
- REVIEW_FIX_ROUNDS: 검토 수정 회차 수. 한도 1. 그 회차의 첫 IMPLEMENT step start 시 센다.
- CHECK_FIX_ROUNDS: 검사 수정 회차 수. 한도 1. 원장 fixes와 함께 보고한다.
- REVIEW_FIX_IMPLEMENTS: 검토 수정 회차 안의 IMPLEMENT step 수. 한도 2.
- PROBE_RUNS: BASE_PROBE 실행 수. 한도 1 + guard.py를 바꾼 Codex 수정 IMPLEMENT 수(최대 3).
- PYTEST_CALLS: 실제 pytest 호출 수(관련·전체·집중 E2E 각각)
- 집계 기록: T/logs/<NN>-claude-COUNTERS.txt. 매 수정·검토·pytest 호출 직후 새 번호의 파일로 쓴다. 이전 파일은 고치지 않는다.
수정 시작 조건:
- 그 회차 뒤에 쓸 TEST_TARGETED 명령(위 표의 재시험 명령)이 아직 쓰이지 않았고, TEST_FULL을 아직 시작하지 않았다.
- 검토 수정 회차 뒤의 LINT·TYPECHECK·CHECK_COMMAND_5 실패는 고치지 않고 STOP한다. 검사 수정 회차는 검토 1 뒤에 쓸 수 없다.
- 해당 종류의 한도가 남아 있고, 그 회차의 시작 조건을 L이 만족한다(검토 수정은 §8.2 분기 진입 조건 전부).
- 하나라도 어기면 STOP한다.
수정 범위:
- 검토 수정 회차는 CONFIRMED 지적의 직접 원인만 고친다. 고친 내용과 지적 번호를 분류 기록과 같은 형식으로 T/review/에 기록한다.
- 검사 수정 회차는 실패의 직접 원인만 고친다.
인계 규칙(guard.py 변경이 필요한 회차):
- Claude는 IMPLEMENT를 열지 않고 인계 보고를 한다: 원인, 고칠 항목, 현재 해시, L, 잔여 예산.
- 사용자가 Codex 세션에 RESUME을 전달하면 Codex가 새 nonce로 RESUME을 기록하고 guard.py IMPLEMENT와 BASE_PROBE를 한 뒤 인계 보고를 한다.
- 이어서 사용자가 Claude 세션에 RESUME을 전달한다.
- 인계 대기 시간도 L과 S3 계획값에 포함된다. 예산에서 빼지 않는다.
금지:
- TEST_FULL 실패 뒤 수정. TEST_FULL은 재실행 예산이 없으므로 step end fail을 기록하고 STOP한다.
- Ci 뒤 수정. 실패하면 STOP한다.
- 집중 E2E 예산을 구현 시험에 쓰는 것.

## 9. 감사와 바이트

여섯 허용 파일은 UTF-8 BOM 없이 LF로 저장한다. 원바이트 CR=0이어야 한다.

### 9.1 소스 기록(S-기록)과 S_REV

S_BODY(FRAME_MAIN_CMD 본문, <SR>는 이번 기록 경로. 기록 대상은 git diff --name-only가 내는 변경 파일이다):
./.venv/Scripts/python.exe -P -B -c "import hashlib, pathlib, subprocess, sys; g = lambda *a: subprocess.run(['git', *a], capture_output=True, check=True).stdout; out = pathlib.Path(sys.argv[1]); names = sorted(p for p in g('diff', '--name-only', '-z').decode('utf-8').split(chr(0)) if p); body = {p: pathlib.Path(p).read_bytes() for p in names}; rows = ['HEAD ' + g('rev-parse', 'HEAD').decode().strip(), 'TREE ' + g('rev-parse', 'HEAD^{tree}').decode().strip(), 'INDEX_BYTES %d' % len(g('diff', '--cached', '--name-only'))] + ['STATUS ' + s for s in g('status', '--porcelain=v1', '-uall').decode('utf-8').splitlines()] + ['FILE %s %d %s %s' % (hashlib.sha256(body[p]).hexdigest(), len(body[p]), g('hash-object', '--', p).decode().strip(), p) for p in names] + ['CR %d' % sum(b.count(13) for b in body.values()), 'DIFF ' + hashlib.sha256(g('diff', '--binary')).hexdigest()]; data = (chr(10).join(rows) + chr(10)).encode('utf-8'); f = out.open('xb'); f.write(data); f.close(); print(data.decode('utf-8'), end=''); print('s_record', len(names), hashlib.sha256(data).hexdigest())" "<SR>"
S-기록 조건:
- INDEX_BYTES 0, CR 0
- FILE 줄은 여섯 허용 파일과 같은 집합이고, STATUS 줄은 그 여섯 파일의 " M"뿐이어야 한다.
비교 본문: S_BODY에 이어 cmp "<기준 S-기록>" "<SR>"를 같은 본문에서 실행한다. 0이 아니면 STOP한다.
S-기록 시점:
| 이름 | 시점 | 기준 |
| --- | --- | --- |
| R1a / R1b | 검토 1 직전 / 직후 | R1b = R1a |
| R2a / R2b | 검토 2 직전 / 직후 | R2b = R2a |
| F0 / F1 | TEST_FULL step start 직전 / step end 직후 | S_REV |
| A0 | LOCAL_AUDIT 안, stage 전 | S_REV |
S_REV는 통과한 검토의 직전 기록이다. 검토 1이 통과하면 R1a, 검토 2가 통과하면 R2a다.
검토를 통과한 소스는 TEST_FULL과 커밋까지 바이트가 같아야 한다. 통과 뒤 IMPLEMENT는 열 수 없다.

### 9.2 LOCAL_AUDIT와 stage

- 원바이트 SHA256, git hash-object --no-filters -- FILE, 필터 적용 hash-object 값을 비교한다. 원바이트 SHA256·hash-object·diff SHA256이 S_REV와 같아야 한다.
- stage 전에 A0과 매니페스트 MA를 만든다. MA는 MF_REV와 같아야 한다.
- stage 직전에 감사 SHA256을 다시 확인한다. index는 비어 있어야 한다.
- stage(Claude)는 다음 명령 한 번뿐이다. 경로를 그대로 드러내어 실행한다:
  git add -- .claude/hooks/guard.py tests/test_agent_guard.py docs/agent_workflow.md tests/test_redaction_and_cli.py src/moneylab/cli.py tests/test_econ_fwd_collection.py
- 이 명령에 대한 현재 Claude 세션 guard의 판정은 확인하지 않았다(관측 한계).
  - 실제 판정을 따른다. ASK면 권한 창의 사용자 결정을 따른다.
  - DENY·거절이면 STOP한다. 경로 분할·스크립트·다른 도구로 바꿔 재시도하지 않는다.
- stage 뒤 확인: staged 집합은 여섯 파일뿐, diff --cached --check 통과, staged blob = 감사 바이트.

### 9.3 커밋 뒤 확인

- Ci 부모는 C1 하나다. diff(C1, Ci)는 여섯 허용 파일의 수정뿐이다.
- 여섯 파일 각각의 커밋 blob 바이트 SHA256이 S_REV 원바이트 SHA256과 같다.
- git diff --binary C1 Ci의 SHA256을 기록하고 S_REV diff SHA256과 비교한 결과를 보고한다.
- tracked·untracked가 clean이다.
- 위 확인 뒤 매니페스트 MC를 만든다. MC는 MF_REV와 같아야 한다.
- CLEAN_E2E step start 직전에 HEAD = Ci이고 여섯 파일 원바이트 SHA256이 S_REV와 같아야 한다. 이어서 매니페스트 ME를 만들고, ME는 MF_REV와 같아야 한다.
§2.5 보존 대조를 마쳐야 LOCAL_DONE으로 간다.

### 9.4 소스 매니페스트

목적: 여섯 허용 파일 밖의 소스·설정이 통과한 검토 뒤 바뀌지 않았음을 확인한다. S-기록·감사·blob 대조를 대신하지 않는다.
대상: CWD WT에서 git ls-files -z가 내는 추적 파일 중 다음에 해당하는 것 전부.
- 경로가 .py로 끝나는 파일
- 파일 이름이 pyproject.toml인 파일
- 파일 이름이 requirements로 시작하고 .txt로 끝나는 파일
형식:
- 한 줄에 한 파일: <원바이트 SHA256> <바이트 크기> <저장소 상대 경로>. 경로의 Python 문자열 정렬 순서로 쓴다.
- LF로 끝나고 UTF-8이다. CRLF와 LF는 서로 다른 바이트로 취급한다.
MANIFEST_BODY(GUARD-06과 같다): ./.venv/Scripts/python.exe -P -B -c "import hashlib, pathlib, subprocess, sys; out = pathlib.Path(sys.argv[1]); names = subprocess.run(['git', 'ls-files', '-z'], capture_output=True, check=True).stdout.decode('utf-8').split(chr(0)); sel = sorted(p for p in names if p and (p.endswith('.py') or p.rsplit('/', 1)[-1] == 'pyproject.toml' or (p.rsplit('/', 1)[-1].startswith('requirements') and p.endswith('.txt')))); rows = ['%s %d %s' % (hashlib.sha256(b).hexdigest(), len(b), p) for p in sel for b in [pathlib.Path(p).read_bytes()]]; data = (chr(10).join(rows) + chr(10)).encode('utf-8'); f = out.open('xb'); f.write(data); f.close(); print('manifest', len(sel), hashlib.sha256(data).hexdigest())" "<MF>"
비교 본문: MANIFEST_BODY에 이어 cmp "<기준 매니페스트>" "<MF>"를 같은 본문에서 실행한다.
시점:
| 이름 | 시점 | 기준 |
| --- | --- | --- |
| MR1a / MR1b | 검토 1 직전 / 직후 | MR1b = MR1a |
| MR2a / MR2b | 검토 2 직전 / 직후 | MR2b = MR2a |
| MF0 / MF1 | TEST_FULL 직전 / 직후 | MF_REV |
| MA | LOCAL_AUDIT 안, stage 전 | MF_REV |
| MC | 커밋 뒤 §9.3 확인 중 | MF_REV |
| ME | CLEAN_E2E step start 직전 | MF_REV |
MF_REV는 통과한 검토의 직전 매니페스트(MR1a 또는 MR2a)다.
MF_REV 추가 조건: 여섯 허용 파일 중 .py 다섯 개의 줄이 S_REV의 FILE 줄(원바이트 SHA256·크기)과 같아야 한다.
- 이 대조는 FILE 줄의 2·3·5번째 필드(SHA256, 크기, 경로)를 정렬해 비교한다.
판정:
- 경로 누락·추가, 원바이트 SHA256·크기 차이는 모두 STOP이다. 생성 실패도 STOP이다.
- 차이를 수정·재생성·재비교로 맞추지 않는다. 각 매니페스트는 한 번만 만든다.
- 생성과 비교는 읽기 동작이며 pytest·명령 호출 예산에 넣지 않는다.

## 10. STOP와 최종 보고

STOP 사유:
- 상태·바이트·범위
  - BASE·계보·바이트·범위·보존 불일치, 입력 해시 불일치
  - S-기록·매니페스트 불일치나 생성 실패
  - 출력 경로 존재(mypy 캐시·probe.py 재사용 제외), 0이 아닌 틀 코드(90·91), ENV_PROBE 코드
- 권한·도구
  - 실제 권한 거절, guard DENY, hook 오류
  - 병렬 호출
- 판정 규칙
  - §6.1 표 밖의 판정 차이, BASE_PROBE 0이 아닌 종료 코드
- 시간·예산
  - 시간·만료·횟수 초과, §8.2 시작 조건 불충족, 기한 초과(§8.3)
- 검토
  - §7.4 검토 미통과
  - CONFIRMED_OUT_OF_SCOPE
  - 검토 형식 오류
  - 검토 중 소스 변경
- 시험·커밋
  - TEST_FULL 실패
  - 커밋 뒤 실패
시험 실패와 CONFIRMED 처리:
- 둘 다 §8.4 수정 회차 조건 안이면 즉시 TERMINAL로 만들지 않는다.
- 고칠 수 없거나 명시적 종료 조건이면 phase-set TERMINAL/STOPPED로 기록하고 추가 구현을 하지 않는다. TERMINAL 원장은 고치거나 되돌리지 않는다.
최종 보고에 넣을 것(각각 구분):
- 시간: init 전 시간, W·L 경과, 계획 A·B 중 실제 경로, 단계별 계획값과 실측, 감시 지연
- 집계: 원장 집계와 원장 밖 집계(REVIEW_CALLS, REVIEW_FIX_ROUNDS, CHECK_FIX_ROUNDS, REVIEW_FIX_IMPLEMENTS, PROBE_RUNS, PYTEST_CALLS 각각)
- 시험: 전체 시험 결과와 집중 E2E 결과. 집중 E2E는 "집중 E2E(7개 파일)"로만 표기한다.
- BASE_PROBE: 결과 파일 SHA256과 summary. 시험 결과로 표기하지 않는다.
- 검토: 지적 원문, 분류 기록, MISREAD 근거
- 바이트: S_REV와 모든 S-기록, 커밋 blob 대조, 매니페스트 전부(파일 수·SHA256·cmp 결과), 보존 대조 결과
- 성공 완료 여부(§8.3 기한 안 완료인지). 기한을 넘긴 결과는 참고값으로 따로 표기한다.
- 이력: GUARD-01~06 이력, GUARD-05 R1·R2 FAIL, U1·U2 상태, §2.3 오류·DENY 기록
- 승인문: taskctl publish-draft가 만든 다음 승인문
PUBLISH 권한은 별도 사용자 승인 전까지 없다.

## 11. 미결 사항과 한계

정한 것:
- v0.2: U-A·U-B·U-D·U-F(§1, §3.2, §6.4, §9.2)
- v0.3 U-C: 검토 수정은 조건부 분기로 정했다(§8.2). L ≤ 3600 s와 나머지 진입 조건을 모두 만족할 때만 허용하고, 못 맞추면 STOP이다. 예산·시작 조건은 바꾸지 않았다.
- v0.3 U-E: Codex 정적 대조 기록을 참조했다(§2.4). 정적 대조이며 실행 재현·독립 시험이 아니다.
- v0.3: Codex 기록의 부록 지적(sys.modules 등록)을 부록 A에 반영했다.
유지하는 한계:
- U-G: 관측 한계. Claude 세션 guard가 다음에 내는 실제 판정은 확인하지 않았다. 실행 때 실제 판정을 따르며, DENY·거절이면 STOP이다.
  - Edit·Write의 보호 파일 수정
  - S_BODY
  - stage 명령
- U-H: 시간 추정의 한계. S1 4000 s와 S3의 인계·수정 시간은 관측 근거가 없는 판단 추정이다.
- U-I: BASE 판정 전제의 한계. RELAX·BASE_DENY 사례의 BASE protected-path DENY 전제는 실행으로 확인하지 않았다. 불일치 처리는 §6.4를 따른다.
- U-J: sys.modules 등록이 필요하다는 근거와 그 수정의 효과는 정적 판단이다. 실행으로 확인하지 않았다.

## 부록 A. BASE_PROBE 스크립트(T/base-probe/probe.py)

아래 코드 블록 사이의 줄이 스크립트 전부다. 사례 목록(CASES)과 합성 파일(FILES)이 스크립트 안에 있다.

```python
"""GUARD-COMMAND-07 BASE_PROBE: BASE guard vs new guard decisions for fixed cases. Commands are never run."""
import argparse
import hashlib
import importlib.util
import json
import pathlib
import subprocess
import sys

BASE_COMMIT = "dce0b8645800d3b287dca7950dae8c8fd2ad9a1c"
BASE_BLOB = "64730e02ed4e93cbbd3a19f28eb174ea84287a38"
BASE_SHA256 = "ef66135c867eaf37005fa9782e70debaee25496999d4f69775adeebb3a41df87"
BASE_BYTES = 29724
NEW_GUARD = ".claude/hooks/guard.py"
FILES = ["docs/tasks/T-DD/WORK_ORDER.md", "docs/tasks/TASK ID/WORK_ORDER.md",
         "docs/tasks/TASK ID/ERRATA-01 notes.md", "o.txt", "-c/docs/tasks/T-DD/WORK_ORDER.md",
         "has-C-text/docs/tasks/T-DD/WORK_ORDER.md", "docs/tasks/T--c-DD/WORK_ORDER.md",
         "~/docs/tasks/T-DD/WORK_ORDER.md"]
P = "'docs/tasks/T-1 was checked by rm and /WORK_ORDER.md'"
B, R, TI, BD = "BASE", "RELAX", "TIGHTEN", "BASE_DENY"
CASES = [
    ("R-01", "Bash", 'rm "{dd}"', BD),
    ("G1-01", "Bash", 'sha256sum "{dd}"', R),
    ("G1-02", "Bash", 'SHA256SUM "{dd}"', B),
    ("G1-03", "Bash", 'Sha256sum "{dd}"', B),
    ("G1-04", "Bash", 'sha256sum.exe "{dd}"', B),
    ("G1-05", "Bash", '/usr/bin/sha256sum "{dd}"', B),
    ("G1-06", "Bash", 'git -C "{w}" diff -- "{dd}"', R),
    ("G1-07", "Bash", 'GIT -C "{w}" diff -- "{dd}"', B),
    ("G1-08", "Bash", 'git.exe -C "{w}" add -- "{dd}"', B),
    ("G1-09", "Bash", '"sha256sum" "{dd}"', R),
    ("G2-01", "Bash", "sha256sum ~/docs/tasks/T-DD/WORK_ORDER.md", B),
    ("G2-02", "Bash", 'cmp -- ~/a "{dd}"', B),
    ("G2-03", "Bash", 'git -C ~ diff -- "{dd}"', B),
    ("G2-04", "Bash", 'sha256sum "{dd}" #note', B),
    ("G2-05", "Bash", 'cmp "{dd}" a!b', B),
    ("G2-06", "Bash", 'sha256sum "{tl}"', R),
    ("G2-07", "Bash", "sha256sum '{tl}'", R),
    ("G3-01", "Bash", 'wc -c -- "-dd/docs/tasks/T-1/WORK_ORDER.md"', R),
    ("G3-02", "Bash", 'wc -c "-dd/docs/tasks/T-1/WORK_ORDER.md"', B),
    ("G3-03", "Bash", 'sha256sum -- "-x/docs/tasks/T-DD/WORK_ORDER.md"', R),
    ("G3-04", "Bash", 'sha256sum "-x/docs/tasks/T-DD/WORK_ORDER.md"', B),
    ("G3-05", "Bash", 'git diff -- ":(literal)docs/tasks/T-DD/WORK_ORDER.md"', B),
    ("G3-06", "Bash", 'git diff -- ":/docs/tasks/T-DD/WORK_ORDER.md"', B),
    ("G3-07", "Bash", 'git diff -- "-x/docs/tasks/T-DD/WORK_ORDER.md"', R),
    ("G3-08", "Bash", 'git show "HEAD::docs/tasks/T-DD/WORK_ORDER.md"', B),
    ("G3-09", "Bash", 'git show "HEAD:"', B),
    ("G3-10", "Bash", 'cmp -- ":x" "{dd}"', R),
    ("G3-11", "Bash", 'git -C "{w}" ls-tree HEAD -- "-x/docs/tasks/T-DD/WORK_ORDER.md"', R),
    ("G4-01", "Bash", "printf '%s' " + P, B),
    ("G4-02", "Bash", "echo " + P, B),
    ("G4-03", "Bash", "unknown-tool " + P, B),
    ("G4-04", "Bash", "rm " + P, TI),
    ("G4-05", "Bash", 'cp "{o}" ' + P, TI),
    ("G4-06", "Bash", 'sha256sum "{sp}"', B),
    ("G4-07", "Bash", '/usr/bin/rm "{sp}"', B),
    ("G4-08", "Bash", 'RM "{sp}"', B),
    ("G4-09", "Bash", 'rm.exe "{sp}"', B),
    ("G4-10", "Bash", 'rm "{sp}"; ls', B),
    ("G4-11", "Bash", 'rm "{sp}" && ls', B),
    ("G4-12", "PowerShell", 'Remove-Item "{sp}"', B),
    ("G4-13", "PowerShell", 'rm "{sp}"', B),
    ("G4-14", "Bash", 'git rm "{sp}"', TI),
    ("G4-15", "Bash", 'git -C "{w}" mv "{sp}" "{o}"', TI),
    ("G4-16", "Bash", 'git checkout -- "{sp}"', TI),
    ("G4-17", "Bash", 'git restore "{sp}"', TI),
    ("T10-01", "Bash", 'rm "{sp}"', TI),
    ("T10-02", "Bash", 'rm -f -- "{sp}"', TI),
    ("T10-03", "Bash", 'mv "{sp}" "{o}"', TI),
    ("T10-04", "Bash", 'mv "{o}" "{sp}"', TI),
    ("T10-05", "Bash", 'cp "{o}" "{sp}"', TI),
    ("T10-06", "Bash", 'tee "{sp}"', TI),
    ("T10-07", "Bash", 'tee -a "{sp}"', TI),
    ("T10-08", "Bash", "sed -i 's/a/b/' \"{sp}\"", TI),
    ("T10-09", "Bash", 'truncate -s 0 "{sp}"', TI),
    ("T10-10", "Bash", 'touch "{sp}"', TI),
    ("T10-11", "Bash", 'dd if="{o}" of="{sp}"', TI),
    ("T10-12", "Bash", 'unlink "{sp}"', TI),
    ("T10-13", "Bash", 'ln -s "{o}" "{sp}"', TI),
    ("T10-14", "Bash", 'chmod 600 "{sp}"', TI),
    ("T10-15", "Bash", "perl -pi -e 's/a/b/' \"{sp}\"", TI),
    ("T10-16", "Bash", 'shred -u "{sp}"', TI),
    ("T10-17", "Bash", 'rm "{er}"', TI),
    ("T10-18", "Bash", 'cp "{o}" "{er}"', TI),
    ("T11-01", "Bash", 'rm "{mc}"', BD),
    ("T11-02", "Bash", 'git -C "{w}" diff -- "{mc}"', R),
    ("T11-03", "Bash", 'rm "{hc}"', BD),
    ("T11-04", "Bash", 'git -C "{w}" diff -- "{hc}"', R),
    ("T11-05", "Bash", 'rm "{tc}"', BD),
    ("T11-06", "Bash", 'git -C "{w}" diff -- "{tc}"', R),
]
PROTECTED_DENY = ("deny", "protected-path")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def judge(cls, base, new):
    if cls == B:
        return new == base
    if cls == R:
        return base == PROTECTED_DENY and new[0] == "pass"
    if cls == TI:
        return new == base if base[0] == "deny" else new == PROTECTED_DENY
    return base == PROTECTED_DENY and new == PROTECTED_DENY


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    sys.dont_write_bytecode = True
    run, out = pathlib.Path(args.run_dir), pathlib.Path(args.out)
    if run.exists() or out.exists():
        print("PROBE output path exists")
        return 5
    blob = subprocess.run(["git", "cat-file", "blob", BASE_BLOB], capture_output=True, check=True).stdout
    if hashlib.sha256(blob).hexdigest() != BASE_SHA256 or len(blob) != BASE_BYTES:
        print("PROBE BASE blob mismatch")
        return 4
    new_bytes = pathlib.Path(NEW_GUARD).read_bytes()
    run.mkdir()
    with (run / "base_guard.py").open("xb") as fh:
        fh.write(blob)
    work = run / "work"
    for rel in FILES:
        p = work / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as fh:
            fh.write(b"probe\n")
    w = work.as_posix()
    sub = {"w": w, "dd": w + "/" + FILES[0], "sp": w + "/" + FILES[1], "er": w + "/" + FILES[2],
           "o": w + "/" + FILES[3], "mc": w + "/" + FILES[4], "hc": w + "/" + FILES[5], "tc": w + "/" + FILES[6],
           "tl": w + "/" + FILES[7]}
    base_mod = load("g07_base_guard", run / "base_guard.py")
    new_mod = load("g07_new_guard", pathlib.Path(NEW_GUARD).resolve())
    rows, failed = [], []
    for cid, tool, template, cls in CASES:
        command = template.format(**sub)
        payload = {"tool_name": tool, "tool_input": {"command": command}, "cwd": w}
        base_d = base_mod.decide(payload, work)
        new_d = new_mod.decide(payload, work)
        base, new = (base_d.action, base_d.rule), (new_d.action, new_d.rule)
        ok = judge(cls, base, new)
        if not ok:
            failed.append(cid)
        rows.append({"id": cid, "tool": tool, "template": template, "command": command, "class": cls,
                     "base": list(base), "new": list(new), "ok": ok})
    doc = {"schema": "moneylab.guard07.base_probe/1", "base_commit": BASE_COMMIT, "base_blob": BASE_BLOB,
           "base_sha256": BASE_SHA256, "new_sha256": hashlib.sha256(new_bytes).hexdigest(),
           "new_bytes": len(new_bytes), "run_dir": run.as_posix(), "work": w, "cases": rows,
           "summary": {"total": len(rows), "ok": len(rows) - len(failed), "failed_ids": failed}}
    data = (json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
    with out.open("xb") as fh:
        fh.write(data)
    print("PROBE", len(rows), "ok", len(rows) - len(failed), "failed", failed, hashlib.sha256(data).hexdigest())
    return 0 if not failed else 3


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # report and fail
        print("PROBE error", type(exc).__name__, exc)
        sys.exit(6)
```
