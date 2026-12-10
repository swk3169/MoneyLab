# GUARD-COMMAND-03 Work Order

STATUS: ISSUED
VERSION: 1.0
WORK_ORDER_CONTRACT_VERSION: v1.4
TASK_ID: GUARD-COMMAND-03
WORK_ORDER_SCHEMA: moneylab.work_order/1
WORK_ORDER_ID: GUARD-COMMAND-03
TITLE: guard 명령 인자 경계 판정 재구현 (GUARD-COMMAND-01 후속)
PREDECESSOR: GUARD-COMMAND-02 (TERMINAL/STOPPED), GUARD-COMMAND-01 (STOPPED); 기록 보존
CANONICAL_BASE_SHA: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
BASE_TREE: 7e4f2d655d1e286798be4b23349424301595c959
TARGET_BRANCH: codex/guard-command-03
TARGET_WORKTREE: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab
BOOT_PY: C:/MoneyLab/.venv/Scripts/python.exe
REQUIRED_CI: pytest

## 0. 문서 상태

이 문서의 STATUS 표기와 파일 생성 자체는 실행 승인이 아니다. 실행 권한은 사용자가 최종 파일 바이트를 수락하고 별도의 유효한 DELEGATE 승인문을 보낸 경우에만 생긴다. 문서의 절차는 그 승인 범위 안에서만 수행한다.

약어:

- `WT` = `C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab`
- `PY` = `WT/.venv/Scripts/python.exe`
- 기준 원격 main 값은 선행 작업의 관측이다. 새 DELEGATE의 fetch 뒤 같아야 하며 현재 원격 값이라고 가정하지 않는다.
- `BOOT_PY` = `C:/MoneyLab/.venv/Scripts/python.exe` (Python 3.14.8, Codex 읽기 전용 실행 확인)

## ALLOWED_FILES

- M .claude/hooks/guard.py
- M tests/test_agent_guard.py
- M docs/agent_workflow.md

## DELEGATION

DELEGATION_SCHEMA: moneylab.delegation/1
LEDGER_TASK_ID: GUARD-COMMAND-03
BUDGET_TIME_SECONDS: 14400
BUDGET_FIX: 3
BUDGET_PYTEST: 2
BUDGET_SAME_FAIL: 2
REQUIRED_CI: pytest
PR_TITLE: fix(guard): separate command options from path arguments
SETUP_COMMAND_1: C:/MoneyLab/.venv/Scripts/python.exe -P -B -m venv C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv
SETUP_COMMAND_2: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir --no-deps --no-index C:/mltmp/guard-command-mypy-preflight-01/wheels/mypy-2.4.0-py3-none-any.whl
SETUP_COMMAND_3: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir -r C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/requirements-dev.txt
SETUP_COMMAND_4: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pip install --no-input --no-cache-dir --no-deps -e C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab
SETUP_COMMAND_5: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pip freeze --all
SETUP_COMMAND_6: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -c "import sys, moneylab, pytest, ruff, mypy, coverage; print(sys.version); [print(m.__name__, m.__file__) for m in (moneylab, pytest, ruff, mypy, coverage)]"
CHECK_COMMAND_1: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m ruff check --no-cache .claude/hooks/guard.py tests/test_agent_guard.py
CHECK_COMMAND_2: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m mypy --config-file C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/pyproject.toml --cache-dir C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/mypy-cache
CHECK_COMMAND_3: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/pytest-targeted-1 -q -rA
CHECK_COMMAND_4: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest tests/test_agent_guard.py tests/test_repo_hygiene.py tests/test_skills.py -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/pytest-targeted-2 -q -rA
CHECK_COMMAND_5: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/pytest-full-1 -q -rA
CHECK_COMMAND_6: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/pytest-full-2 -q -rA
CHECK_COMMAND_7: C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/Scripts/python.exe -P -B -m pytest -p no:cacheprovider --basetemp=C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab/.venv/pytest-e2e -q -rA

## 1. 범위 설명

- 변경 허용 파일은 `ALLOWED_FILES` 절의 세 파일뿐이다. 세 파일 모두 기존 파일 수정(M)이다.
- PROTECTED: `docs/tasks/GUARD-COMMAND-03/**`와 `ALLOWED_FILES` 밖의 모든 tracked 경로.
- Git 설정·속성 파일(`.gitattributes`, `.git/config`, 전역·시스템 gitconfig)은 변경하지 않는다.
- 범위 밖: push, PR 생성, merge, 활성 hook 배포(새 `WT`의 `guard.py`를 활성 hook으로 쓰게 하는 모든 변경),
  GUARD-COMMAND-01·GUARD-COMMAND-02 재개, DIAG-M20-DD-01 재개, ERRATA, Work Order 변경, 만료 연장.

## 2. 승인문 형식과 역할

승인문 형식(이 문서는 승인문이 아니다):

`DELEGATE: GUARD-COMMAND-03 WO_SHA256=<발행 바이트의 SHA-256> BASE=dce0b8645800d3b287dca7950dae8c8fd2ad9a1c EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`

역할:

| 주체 | 하는 일 | 하지 않는 일 |
|---|---|---|
| Codex (실행 담당) | 구현, 검사 실행, taskctl 기록, 로컬 커밋·E2E, 보고 | 범위 밖 수정·배포 |
| Codex CLI (별도 검토 호출) | 설계 검토, 코드·증거 검토, 재검토 (읽기 전용) | 파일 수정, 시험 실행, stage·commit |

- Codex 실행 형식: `codex.exe --cd <WT> --sandbox read-only --ask-for-approval never exec --ephemeral --json '<요청>'`.
이번 guard 수리 task의 Codex 구현은 별도 사용자 DELEGATE로 승인받을 예외다. 이 문서 자체는 실행 주체 변경을
승인하지 않는다. 일반 연구 작업의 Claude 구현·Codex 검토 원칙은 바꾸지 않는다. 별도 Codex CLI 검토는 다른 호출의
검토 결과로 기록하며 사람·CI에 의한 독립 검증이라고 부르지 않는다. 도구 권한은 Codex의 실제 파일·명령 권한으로
충족하며 Claude 전용 hook이 Codex에서 실행된다고 가정하지 않는다.

- Codex 검토 결과는 수정·커밋 권한을 만들지 않는다. 지적의 반영 범위는 `ALLOWED_FILES`와 §8 예산 안이다.
- 검토 CLI 실행 중에는 실행 담당 Codex가 어떤 파일도 편집하지 않는다. 검토 대상은 검토 직전에 기록한 `git diff --binary`
  SHA-256이며, 검토 뒤 이 값이 달라졌으면 STOP한다.
- 모든 도구 호출은 한 번에 1건이다. 병렬 호출은 절차 위반으로 STOP한다.

## 3. 계보와 보존

이 task는 이전 원장을 재개하지 않는 별도 작업이다. GUARD-COMMAND-02는 C1
`e25ddb1df5070924fc6a9f26317e3830f8ac94ae`, tree `d420dd8af3a01ffcdc20d3935a8fdab091924c24`에서
SETUP_IMPORT_POLICY_BLOCK으로 TERMINAL/STOPPED가 됐고, 원장 이벤트는 5개다. 계약·원장·실패 환경은 수정하지 않는다.
기존 원장의 경과 시간 714초(마지막 status 관측), FIX 0, TEST_FULL 0은 과거 관측으로 보존한다. 이 값은 현재까지의
전체 경과 시간을 뜻하지 않으며 새 작업의 예산으로 복구하지 않는다. GUARD-COMMAND-01·02의 모든 STOP과 수동 C1
수행 기록, 절차 이탈 기록도 보존한다.

환경 원인: GUARD-COMMAND-02의 컴파일된 mypy __init__.pyd가 Windows Code Integrity 이벤트 3077·3033과
정책 {0283ac0f-fff1-49ae-ada1-8a933130cad6}에 의해 차단됐다. 같은 2.4.0 버전의 공식 순수 Python 휠은 별도 시험
환경에서 import·버전·정상 합성 코드·의도적 타입 오류 검출을 통과했다. 이는 환경 사전 검증이며 프로젝트 전체 검증은 아니다.

공식 순수 Python 휠(읽기 전용 설치 입력):
- 경로: C:/mltmp/guard-command-mypy-preflight-01/wheels/mypy-2.4.0-py3-none-any.whl
- SHA-256: d01c5d26a352acc6d5cf3128225477e1e8465e8d3029d4c345807fbf7f3cf093
- 크기: 2800734 B
- 출처: https://pypi.org/project/mypy/2.4.0/#files
- 공식 파일: https://files.pythonhosted.org/packages/81/12/46ae8670c98a3cd0286ca5645c2f918f8f6be65edfed81b916010619f668/mypy-2.4.0-py3-none-any.whl

SETUP 전에 위 파일의 원바이트 해시·크기를 대조한다. 불일치·누락이면 STOP하며 다른 배포본으로 바꾸지 않는다.
SETUP_COMMAND_2에서 이 휠을 먼저 설치한 뒤 같은 버전의 고정 requirements를 설치한다. 기존 preflight 환경과 휠은
변경하지 않는다. Smart App Control·Code Integrity·Windows 보안 설정을 바꾸거나 차단 DLL을 변경하지 않는다.

GUARD-COMMAND-02 보존: SETUP_DONE 직후와 LOCAL_DONE 직전에 HEAD·tree·계약 SHA-256·tracked 상태·index와
원장 이벤트 파일 목록·해시를 대조한다. 기준은 진입 시 기록하되 HEAD·tree는 위 C1 값, 원장 이벤트 수는 5,
마지막 상태는 TERMINAL/STOPPED여야 한다. 기존 venv·산출물은 수정·삭제하지 않는다.

GUARD-COMMAND-01 기록(발행 전 확인 값, 2026-12-10, CLAUDE_REPORTED, SHA는 GIT_VERIFIABLE):

| 항목 | 값 |
|---|---|
| worktree | `C:/Users/USER/.codex/worktrees/guard-command-01/MoneyLab` |
| HEAD | `e64c6ca2b04f2dc80a0faa38bf53507c59b8aba1` |
| HEAD tree | `8b5b568031796c25e07cf23895b87709e7820287` |
| HEAD 부모 | `dce0b8645800d3b287dca7950dae8c8fd2ad9a1c` |
| status | ` M` 3건(아래 세 파일), index 비어 있음 |
| `git diff --binary` SHA-256 | `2fe5dd9e580ed93ea1f5b5b72ad22abd240ad2fa6c59690b051b70a52b0ece38` |
| `.claude/hooks/guard.py` | `d1f32cc47bc4bbf869b586b1e0bb05385939cc244e50fb31bf286af62fb3d5ae`, 30993 B |
| `tests/test_agent_guard.py` | `23e1a94f22cd0d76b3d57d0e9cae28314b456ce991030f8ae4724477f303aa94`, 69112 B |
| `docs/agent_workflow.md` | `79d65a9e006cb32a87ada058d4ce2b102f23cec2c5f04a7cb0209a5f99d54f8f`, 34068 B |

- GUARD-COMMAND-01의 작업 공간, venv, 캐시, 원장, 예산 소비, 실패·STOP 기록은 변경하지 않는다.
- 이 task의 예산(§8)은 새로 배정한 것이다. GUARD-COMMAND-01 예산의 복구나 이월이 아니며, 두 task의 소비량은 따로 보고한다.
- 기존 부분 패치는 읽기 참조 자료다. 적용·복사하지 않고 `WT`에서 새로 작성한다.
- SETUP_DONE 직후와 LOCAL_DONE 직전에 위 표의 HEAD, status, diff SHA-256, 세 파일 SHA-256을 읽기 전용으로 다시
  계산한다. 하나라도 다르면 STOP한다.
- 보존: 기존 venv(`BOOT_PY`의 환경 포함)와 캐시(`.ruff_cache` 포함), DIAG-M20-DD-01 부분 구현과 산출물, 연구 데이터,
  활성 Claude hook·settings.

## 4. 수정 요구

### D1. 경로 인자만 오탐 검사에서 제외

- 계속 검사: 실행 명령 자체, 변경 기능이 있는 옵션(git `-c`, `--config-env`, 출력 옵션 `-o`·`--output`,
  `--exec-path`), redirect, locked 검사, 기존 deny·ask 규칙 전부.
- 오탐 검사(명령 이름 패턴 등)에서 제외하는 것은 지원하는 형식에서 경로 인자로 확인된 토큰뿐이다: git 전역
  `-C <path>`의 값, `--` 뒤의 pathspec, `<rev>:<path>`의 경로 부분, 부록 A 명령의 지정 위치.
- Bash: 단일 단순 명령만 지원한다. POSIX 규칙으로 토큰화하고 인용을 제거한다. 파이프, `;`, `&&`, `||`, `$(…)`,
  백틱, 변수·글로브 확장, heredoc, `eval`, subshell이 하나라도 있으면 미지원이다.
- PowerShell: 기존 PowerShell 판정 경로는 그대로 둔다. 이번 task는 PowerShell에 경로 인자 제외를 적용하지 않는다.
- 미지원 형식은 경로 제외 없이 기존 판정을 그대로 낸다.

### D2. Git `-C`와 `-c` 구분 (대소문자를 보존한 토큰 기준)

| 형식 | 토큰 | 처리 |
|---|---|---|
| `-C <path>` (분리형) | 두 토큰 | 경로 인자 |
| `-c <key=value>` (분리형) | 두 토큰 | 설정 옵션, 기존 정책 유지 |
| `-C<path>`, `-c<key=value>` (붙임형) | 한 토큰 | 미지원, 완화 없음 |

`--config-env`, `--git-dir=`, `--work-tree=`는 기존 판정을 유지한다.

### D3. 판정 비완화

- 허용되는 판정 변화는 부록 A에 열거한 사례에서 기존 DENY가 PASS로 바뀌는 것뿐이다.
- 그 밖의 모든 완화(DENY→ASK, DENY→PASS, ASK→PASS)는 STOP이다. 모호하거나 미지원인 형식에서 DENY가 ASK로 바뀌는
  것도 STOP이다.
- `controlled_read`와 taskctl 관련 판정은 바꾸지 않는다.
- 증거: 기존 시험 입력의 기대 판정은 바꾸지 않는다. 부록 B 사례의 기대 판정은 BASE의 판정과 같게 시험에 적고, Codex
  코드 검토에서 BASE `guard.py`를 읽어 그 값이 BASE 판정과 같은지 대조한다(정적 대조).

### D4. 문서

`docs/agent_workflow.md`에 지원 명령과 경로 인자 위치 표, Bash·PowerShell 범위, 미지원 형식의 처리, `-C`/`-c`
규칙, 부록 A의 stage 단서를 실제 동작대로 적는다.

### 부록 A. DENY→PASS 허용 사례

`<wt>`는 `-dd-`처럼 명령 이름 패턴이 들어간 worktree 경로, `<protected>`는 `docs/tasks/<TASK_ID>/` 아래의 정확한
단일 파일 경로다.

| # | 명령 | 기대 |
|---|---|---|
| A1 | `git -C <wt> status`, `git -C <wt> diff -- <path>`, `git -C <wt> log -- <path>` | PASS |
| A2 | `git -C <wt> show <rev>:<path>`, `git -C <wt> cat-file -p <rev>:<path>`, `git -C <wt> ls-tree <rev> -- <path>` | PASS |
| A3a | `sha256sum -- <protected>` | PASS |
| A3b | `sha256sum <protected>` | PASS |
| A4a | `wc -c -- <protected>` | PASS |
| A4b | `wc -c <protected>` | PASS |
| A5a | `cmp -- <protected> <다른 파일>` | PASS |
| A5b | `cmp <protected> <다른 파일>` | PASS |
| A6 | `git -C <wt> add -- <protected>` (정확한 단일 경로) | PASS |
| A7 | `git -C <wt> add -- <비보호 허용 파일>` | PASS |

- A3b·A4b·A5b(`--` 없는 형태)는 경로 토큰이 `-`로 시작하지 않고, 다른 옵션·redirect·파이프가 없을 때만 해당한다.
- A6은 `--`와 경로 하나만 붙은 경우다. pathspec magic, 글로브, `.`, 디렉터리, `-A`·`-u`·`-p`·`-f`·`-N`이 있으면
  기존 판정을 유지한다.
- A6 단서: stage 허용은 파일 본문 수정 허용이 아니다. 사용자 승인, Gate Authorization, settings 권한 창을 대체하지
  않는다.

### 부록 B. 비완화 대조 사례

- 부록 A와 같은 경로에 대한 `rm`, `mv`, `cp`, `sed -i`, `tee`, redirect, `git checkout -- <path>`, `git restore`,
  `git rm`.
- `-c` 설정 옵션과 출력 옵션이 들어간 명령.
- 미지원 Bash 구문과 PowerShell 형식.

## 5. 시험 (`tests/test_agent_guard.py`)

- T1 짝 검증: 부록 A 각 사례의 PASS와, 같은 경로에 대한 부록 B 변경 명령의 기존 판정을 짝으로 단언한다.
- T2 보호 경로 인식: 보호 경로 판정이 대상 경로를 보호로 인식하는지 직접 단언한다(공백·인용 경로 포함). 같은 경로의
  실제 변경 명령이 거부되는지는 별도 시험으로 단언한다. 정상 읽기에서 보호·비보호 경로의 판정이 달라야 한다는
  요구는 두지 않는다.
- T3 원인 분리: 출력 옵션 시험은 `DD`가 들어간 경로와 들어가지 않은 보호 경로 양쪽으로 실행한다.
- T4 인자 경계: 인용된 옵션(`'-c' 'k=v'`, `"-C" "<path>"`), 공백 경로(`-C "<a b>"`), 경로 안의 옵션 문자열
  (`<dir>/-c/<file>`, `<dir>-C-<x>`), Git 설정 옵션의 분리형 `-c k=v`와 붙임형 `-ck=v`, `-C`와 `-c` 혼용.
- T5 저장소 밖 경로: `tmp_path` 아래에 합성 세션 루트와 외부 대상을 따로 만든다. `resolve()` 결과로 외부 대상이
  세션 루트 밖임을 단언하고, 둘 다 junction이나 symlink가 아님을 단언한다. 전제가 깨지면 skip하지 않고 실패로
  처리한다. 기존 세 시험(종료 코드 2, 조회 실패 시 ASK/DENY, 빈 조회 ASK)의 기대 판정은 유지한다.
- T6 약화 금지: 기존 skip, xfail, 기대 판정을 바꾸지 않는다. 입력을 바꾼 기존 시험은 바꾸기 전과 후의 검증 목적을
  보고하고 Codex 코드 검토 대상에 넣는다.

## 6. 명령 환경

- 모든 SETUP·CHECK 명령은 `DELEGATION` 절의 텍스트 그대로 실행한다. taskctl은 그 텍스트의 SHA-256만 대조하므로
  텍스트를 바꾸거나 자리표시자를 치환하지 않는다.
- CHECK 명령의 CWD는 `WT`다.
- 설치 환경(SETUP_ENV): `PYTHONDONTWRITEBYTECODE`를 요구하지 않는다. pip가 `WT/.venv` 안에 바이트코드를 만드는 것은
  허용한다.
- 검사 환경(LINT, TYPECHECK, TEST_TARGETED, TEST_FULL, CLEAN_E2E): 프로세스 환경에 `PYTHONDONTWRITEBYTECODE=1`을
  설정한 상태로 실행해, pytest가 띄우는 자식 Python 프로세스까지 상속되게 한다. 이 환경 변수는 명령 텍스트 밖에서
  설정하고, 실행 직전 값을 확인해 보고한다.
- 캐시: ruff는 `--no-cache`. mypy는 `WT/.venv/mypy-cache` 한 경로를 재사용한다. pytest는 `-p no:cacheprovider`와
  명령별 고정 `--basetemp`(`.venv/pytest-targeted-1`, `-targeted-2`, `-full-1`, `-full-2`, `-e2e`)를 쓴다.
- 기존 `.ruff_cache`는 삭제하지 않는다.

### TYPECHECK의 한계

CHECK_COMMAND_2는 경로 인자 없이 `pyproject.toml`의 기존 `[tool.mypy]` 범위(execution, pnl, scanner, sizing,
taskctl)를 검사한다. 이 범위에 `.claude/hooks/guard.py`와 `tests/`는 없으므로 TYPECHECK는 이번 변경 파일을 검사하지
않는다. 이 task는 mypy 범위를 바꾸지 않으며, TYPECHECK 성공을 `guard.py` 타입 검증의 증거로 보고하지 않는다.

## 7. 생성 순서와 taskctl 단계

생성 직전 확인(어느 하나라도 실패하면 STOP):

1. `git remote get-url origin`이 `https://github.com/swk3169/MoneyLab.git`이다.
2. DELEGATE 승인 뒤 origin URL을 대조하고, main ref만 fetch 1회 수행한다. 명령은 git -C C:/MoneyLab fetch --no-tags --no-recurse-submodules origin refs/heads/main:refs/remotes/origin/main 이다. 실패하거나 fetch 후 refs/remotes/origin/main이 CANONICAL_BASE_SHA와 다르면 STOP한다. --all·--prune은 사용하지 않는다.
3. 로컬·원격 추적 branch `codex/guard-command-03`가 없고, `WT` 경로가 없으며, 등록된 worktree와 겹치지 않는다.
4. BASE commit이 로컬에 있고 tree가 `7e4f2d655d1e286798be4b23349424301595c959`이다.

생성 순서:

1. 새 worktree 생성: `git -C C:/MoneyLab worktree add -b codex/guard-command-03 C:/Users/USER/.codex/worktrees/guard-command-03/MoneyLab dce0b8645800d3b287dca7950dae8c8fd2ad9a1c`.
2. 계약 배치와 C1: 승인된 바이트 그대로 `docs/tasks/GUARD-COMMAND-03/WORK_ORDER.md`에 두고, 원바이트 SHA-256이
   승인문의 `WO_SHA256`과 같음을 확인한 뒤 `git add -- docs/tasks/GUARD-COMMAND-03/WORK_ORDER.md`와 commit 1회.
   이 stage나 commit이 guard DENY, 권한 거절, hook 오류로 막히면 우회나 변형 재시도 없이 STOP한다. 이후 처리는
   사용자가 정하며, 사용자가 직접 수행하면 수동 수행 주체 예외로 기록한다.
3. taskctl init: `BOOT_PY`를 읽기 전용으로 사용한다. 환경 `PYTHONPATH=<WT>/src`, `PYTHONDONTWRITEBYTECODE=1`,
   플래그 `-P -B`. 실행 전에 같은 환경에서 `moneylab.taskctl`의 import 위치가 `WT/src/moneylab/taskctl/` 아래임을
   확인한다. `BOOT_PY` 환경에 설치하거나 쓰지 않으며, `WT`나 `BOOT_PY` 환경에 `__pycache__`가 새로 생기면 STOP한다.
4. SETUP_ENV: SETUP_COMMAND_1–6.
5. SETUP_DONE.

SETUP_ENV에서 확인할 조건(하나라도 어긋나면 STOP):

- SETUP_COMMAND_1–6의 종료 코드가 모두 0이다.
- SETUP_COMMAND_5 출력이 `requirements.txt`와 `requirements-dev.txt`의 고정 버전과 모두 같다. 그 밖의 항목은
  `moneylab` editable 항목과 pip 자체뿐이다.
- mypy 배포 메타데이터가 Root-Is-Purelib: true, Tag: py3-none-any이고 mypy.__file__이 WT/.venv 아래 __init__.py다. mypy 버전은 2.4.0이어야 한다.
- SETUP_COMMAND_6 출력에서 `sys.version`이 `3.14.8`로 시작하고, `moneylab.__file__`이
  `WT/src/moneylab/__init__.py`이며, pytest·ruff·mypy·coverage의 `__file__`이 `WT/.venv` 아래다.
- tracked 변경이 없고, 새 untracked 파일은 ignore 대상뿐이며, `WT/.venv` 밖에 `__pycache__`가 없다.

단계 대응(Codex 검토용 새 taskctl 단계는 만들지 않는다):

| taskctl 단계 | 명령 / 작업 |
|---|---|
| SETUP_DONE | 전이 후, IMPLEMENT 시작 전에 Codex 설계 검토. 입력은 BASE, ALLOWED_FILES, D1–D4, 부록 A·B. 편집 없음 |
| IMPLEMENT | 편집. 허용 파일은 LF로 저장 |
| LINT | CHECK_COMMAND_1 |
| TYPECHECK | CHECK_COMMAND_2 |
| TEST_TARGETED | 첫 시도 CHECK_COMMAND_3, 두 번째 시도 CHECK_COMMAND_4 |
| TEST_FULL | 첫 시도 CHECK_COMMAND_5, 두 번째 시도 CHECK_COMMAND_6. 성공 기록 뒤, LOCAL_AUDIT 시작 전에 diff SHA-256을 기록하고 Codex 코드·증거 검토. 지적이 있으면 IMPLEMENT로 돌아가 §8의 수정 회차를 쓰고, 그 뒤 LINT·TYPECHECK·TEST_TARGETED·TEST_FULL을 모두 다시 성공한 다음 재검토 |
| LOCAL_AUDIT | 범위, D3 증거, §9 바이트 대조, 캐시 경로, §3 보존 대조 |
| LOCAL_COMMIT | Ci: §9 순서로 `git add -- .claude/hooks/guard.py tests/test_agent_guard.py docs/agent_workflow.md`와 commit 1회 |
| CLEAN_E2E | CHECK_COMMAND_7 |
| LOCAL_DONE | 최종 상태와 §3 보존 확인 |
| PR 문안 등록 | PR_TITLE, REQUIRED_CI, 본문 초안 |
| READY_TO_PUBLISH | 검증 결과와 taskctl이 만든 다음 승인문을 보고하고 정지 |

- 마지막 IMPLEMENT 뒤에 LINT, TYPECHECK, TEST_TARGETED, TEST_FULL이 모두 다시 성공해야 한다.
- LOCAL_COMMIT 바로 앞의 완료 단계는 LOCAL_AUDIT다.
- 각 검사 단계 전후로 tracked 상태와 ignore된 최상위 항목이 같아야 한다. 검사 산출물은 `WT/.venv` 아래의 위
  고정 경로에만 생긴다. 다르면 STOP한다.
- 정상 단계 전환에는 채팅 승인을 다시 받지 않는다. 권한 창, guard 판정, §10 STOP 조건은 그대로 따른다.

## 8. 예산

| 항목 | 상한 | 집계 |
|---|---|---|
| 총 시간 | 14400 s | taskctl `BUDGET_TIME_SECONDS` |
| taskctl FIX | 3 | taskctl `BUDGET_FIX` |
| 계약 수정 회차(검토 지적에 따른 수정 포함) | 3 | 실행 담당 Codex 별도 기록 |
| TEST_FULL 시작 | 2 | taskctl `BUDGET_PYTEST` |
| TEST_TARGETED | 2 | 실행 담당 Codex 별도 기록 |
| CLEAN_E2E | 1 (예약, TEST_FULL 계수 제외) | 별도 |
| 실제 pytest 호출 총계(실패·중단 포함) | 5 | 실행 담당 Codex 별도 기록 |
| 같은 실패 연속 | 2 | taskctl `BUDGET_SAME_FAIL` |
| Codex 검토 호출 | 3 (설계 1, 코드 1, 재검토 1) | 실행 담당 Codex 별도 기록 |
| 커밋 | C1 1, Ci 1 | |

- taskctl FIX와 계약 수정 회차는 따로 세며, 어느 쪽이든 먼저 상한에 닿으면 따른다.
- 수정을 시작하기 전에 남은 TEST_TARGETED가 1회 이상, 남은 TEST_FULL이 1회 이상인지 확인한다. 하나라도 0이면 수정
  예산이 남아 있어도 진행하지 않고 STOP한다.
- 위 규칙에 따라 pytest를 거친 뒤의 수정은 실질적으로 1회까지다. 수정 예산 3회를 모두 쓸 수 있는 경우는 LINT나
  TYPECHECK 실패에 따른 수정뿐이다.
- GUARD-COMMAND-01·02의 소비량과 STOP 기록은 각 task의 원장에 그대로 두며, 새 task의 소비와 구분한다.

## 9. 커밋 바이트 조건

1. IMPLEMENT: 허용 파일 세 개를 LF로 저장한다. BOM은 넣지 않는다.
2. LOCAL_AUDIT: 파일마다 다음을 기록하고 대조한다.
   - 작업 파일 원바이트의 CR(0x0D) 바이트 수가 0이고, 처음 3바이트가 UTF-8 BOM이 아니다.
   - 작업 파일 원바이트의 SHA-256(감사 SHA-256).
   - `git hash-object --no-filters -- <f>`와 `git hash-object -- <f>`가 같다(감사 blob).
3. LOCAL_COMMIT:
   - stage 직전에 원바이트 SHA-256을 다시 계산한다. 감사 SHA-256과 다르면 stage하지 않고 STOP한다.
   - stage 뒤 `git ls-files -s -- <f>`의 blob이 감사 blob과 같다. 다르면 commit하지 않고 STOP한다.
   - commit 뒤 `git ls-tree HEAD -- <f>`의 blob이 감사 blob과 같고, `git cat-file -p HEAD:<f>`의 SHA-256이 감사
     SHA-256과 같다. 다르면 STOP한다.
4. 이 저장소의 `core.autocrlf`는 `true`(시스템 gitconfig)다. Git 설정·속성은 바꾸지 않으며, 위 대조로만 커밋 바이트를
   확인한다.

## 10. STOP 조건

- 생성 직전 확인(§7) 실패, BASE 불일치.
- guard DENY, 권한 거절, hook 오류.
- `ALLOWED_FILES` 밖 변경, PROTECTED 변경, 예상 밖 untracked 파일.
- D3 위반, §9 바이트 불일치, §3 보존 대조 불일치.
- 횟수 상한을 초과하는 추가 작업 시작, 또는 §8의 필수 재검증 예산 부족이면 STOP한다. 허용된 마지막 회차가 성공한 경우에는 해당 종류의 추가 실행만 금지하며, 남은 승인 범위의 감사·커밋·예약 E2E·보고는 계속할 수 있다. 총 시간 한도·승인 만료·같은 실패 연속 2회와 나머지 STOP 조건은 그대로 적용한다.
- 같은 실패 연속 2회.
- 커밋 후 실패(CLEAN_E2E 포함).
- 병렬 호출, Codex 검토 중 diff 변경.
