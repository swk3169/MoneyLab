# Agent workflow (Claude Code)

MoneyLab에서 Claude Code 에이전트가 작업하는 규칙이다. `.claude/hooks/guard.py`, `.claude/settings.json`,
`.claude/skills/*/SKILL.md`, `tests/test_skills.py`와 함께 유지한다. guard 규칙을 바꾸면 이 문서도 같이 바꾼다
(`tests/test_skills.py`가 규칙 이름을 대조한다).

## 1. 보호 계층

| 계층 | 위치 | 강제력 | 역할 |
|---|---|---|---|
| 권한 규칙 | `.claude/settings.json` `permissions` | Claude Code가 강제 | 경로·명령 접두어 단위 allow/ask/deny |
| Guard hook | `.claude/hooks/guard.py` (PreToolUse) | Claude Code가 강제, fail-closed | 명령 텍스트·경로를 보고 deny/ask/pass |
| 저장소 테스트 | `tests/test_repo_hygiene.py`, `tests/test_agent_guard.py`, `tests/test_skills.py` | pytest·CI | frozen 해시, 위생, guard 회귀, Skill 일관성 |
| Skill 절차 | `.claude/skills/*/SKILL.md` | 에이전트가 따름 (강제 아님) | 순서, 검증 기준, 실패·복구 절차 |

강제력이 있는 것은 위 두 줄(권한 규칙, guard)뿐이다. Skill 문서는 절차이고 보안 경계가 아니다.
Skill이 "승인 필요"라고 적어도 guard나 권한 규칙이 ask를 내지 않으면 승인 창은 뜨지 않는다.
그래서 Skill 명령에는 아래 등급 태그를 달고, `tests/test_skills.py`가 태그와 실제 guard 판정이 일치하는지 검사한다.

guard는 명령을 텍스트로 매칭하는 한 계층이다. 실행 중에 조립되는 경로와 디스크에 먼저 쓴 스크립트는 보지 못한다
(`tests/test_agent_guard.py`의 strict xfail 2건). 그 공백은 권한 규칙과 해시 고정 테스트가 메운다.

## 2. 권한 등급

| 태그 | 이름 | guard 판정 | 실행 방식 | 예 |
|---|---|---|---|---|
| `[A]` | 자동 | pass, 권한 규칙 ask/deny 없음 | 승인 없이 실행 | `git status`, `git diff`, `pytest`, `record-verify`, `replay-check`, `research-build --dry-run`, `research-stats`, `w32tm /query`, `powercfg /a` |
| `[B]` | 승인 (강제) | ask, 또는 pass지만 권한 규칙 ask | 승인 창에서 사용자가 승인 | live `record`, fixture `record --provider upbit` (권한 규칙 ask), 정식 `research-build`, `research-final`, `git commit`, `git push`, `gh pr create`, `git reset --soft`, `git revert`, `pip install`, `.claude/`·`.github/`·`CLAUDE.md` 수정 |
| `[B-skill]` | 승인 (절차) | pass, 권한 규칙 ask/deny 없음 | 에이전트가 먼저 묻고 사용자가 대화로 승인 | `git add -- <경로>` (index만 바뀌고 되돌릴 수 있음) |
| C | 금지 | deny | 실행하지 않음. Skill에 넣지 않음 | force push, main 직접 push, `git add -A`/`.`, `--no-verify`, `git clean`, `reset --hard`, 시계·레지스트리·전원 변경, raw·locked·frozen 파일 변경, 키·주문 관련 문자열 |

C 등급은 태그가 없다. Skill 코드 블록에 deny 명령이 하나라도 있으면 테스트가 실패한다.

## 3. 승인 절차

1. `[B]`·`[B-skill]` 단계 전에 한 줄로 알린다: 무엇을 실행하는지, 무엇이 바뀌는지, 되돌리는 방법.
2. 승인 창(`[B]`)이나 대화(`[B-skill]`)에서 사용자가 승인한 경우에만 진행한다.
3. 거절되면 멈추고 보고한다. 같은 결과를 내는 다른 명령으로 돌아가지 않는다.
4. 승인은 그 한 번의 실행에만 유효하다. 재시도, 다른 인자, 다음 run은 새로 승인받는다.
5. guard가 deny하면 우회하지 않는다 (변수로 경로 조립, 스크립트 파일 경유, 인코딩 등). 오탐이면 `incident`로 보고하고
   정책 변경은 사용자가 결정한다.
6. `research-final`은 run당 한 번이다. 실행 전에 manifest로 test가 열리지 않았는지 확인하고, 실패해도 자동 재시도하지 않는다.
7. 사전등록(`docs/research_v04_preregistration.md`, `configs/research_v04.toml`)을 바꾸면 새 study다. Skill은 이를 바꾸지 않는다.
8. PR 생성(`gh pr create`)과 merge(`gh pr merge`)는 `github` ask 규칙의 `[B]`다. v1.2 Work Order에서 Gate Authorization이
   `PR_CREATE: YES` 또는 `MERGE_EXECUTE: YES`를 명시한 경우에만 실행하고, 승인 창에서 다시 승인받는다. merge는
   `--merge --match-head-commit <SHA>`로만 하며 `--admin`·`--auto`·`--squash`·`--rebase`·`--delete-branch`·`--force`를 쓰지
   않는다. 조건과 사전 검증은 `docs/tasks/README.md` §13을 따른다.
9. v1.3 `BUNDLE_AUTHORIZATION`(docs/tasks/README.md §14) 안에서도 `[B]` 명령은 gate당 1회이고 승인 창에서 다시 승인받는다. BGA는 settings·guard 승인 창을 대신하지 않는다. 묶음 안에서 재실행할 수 있는 것은 `[A]` 명령뿐이다.

## 4. Guard 규칙 목록

이름은 guard 거부·승인 메시지의 `[rule]`에 나온다.

- 명령 deny 규칙 (`DENY_RULES`): `clock`, `registry`, `power`, `git`, `trading`, `env`, `exec`, `hooks`
- 명령 ask 규칙 (`ASK_RULES`): `git-commit`, `git-push`, `git-history`, `git-config`, `github`, `deps`, `schedule`,
  `recursive-delete`
- 경로 규칙: `locked`, `protected-path`, `protected-word` (deny), `inline-code`, `untracked-script` (ask)
- MoneyLab CLI (ask): `research-final`, `research-build` (`--dry-run` 제외), `record-live` (`--source fixture` 제외),
  `controlled-read` (정확한 형태만. 그 밖의 형태는 `controlled-read-form` deny)
- 파일 도구: `locked`, `env`, `frozen`, `raw-or-git`, `claude-settings` (deny), `protected-edit` (ask),
  `task-contract`, `prereg-protected`, `worktree-detect` (deny 또는 ask)
- 입력 오류: `malformed` (deny)

계약·사전등록·다른 worktree (파일 도구):

- `task-contract`: `docs/tasks/<id>/WORK_ORDER.md`, `docs/tasks/<id>/ERRATA-*.md`는 작업 트리에 있으면 deny, 없으면 ask다. 그 밖의
  `docs/tasks/**`는 ask다. guard는 승인 여부를 판단하지 않고 파일 존재만 본다. 승인은 Gate Authorization과 승인 창이 맡는다.
- `prereg-protected`: `docs/research_*_preregistration.md`, `configs/research_*.toml`, `configs/bt4_*.toml`은 있으면 deny, 없으면
  ask다. `docs/research_*_preregistration_draft.md`는 ask다. `*`는 경로 구분자를 넘지 않는다. `frozen`과 `protected-edit`로 이미
  판정되는 v04·v05 파일은 그 판정과 규칙명을 유지한다. `configs/backtest_costs.toml`은 대상이 아니다.
- `protected-edit` 추가 대상: `tests/test_agent_guard.py`, `tests/test_skills.py`, `tests/test_repo_hygiene.py`,
  `docs/agent_workflow.md`.
- 다른 worktree: 세션 루트 밖 경로는 `git worktree list`와 실제 경로 해석으로 같은 저장소의 worktree인지 판별한다. worktree면 그
  worktree 기준 상대 경로에 같은 경로 판정을 적용한다. 저장소 밖 경로와 다른 저장소 경로는 pass다.
- `worktree-detect`: 판별 자체가 실패한 경우다. 경로 끝부분이 보호 대상 이름이면 deny, 그 외는 ask다.
  `locked`, `env`, `claude-settings`가 먼저 적용된다.

계약·사전등록·자기 보호 (명령):

- `protected-path` 경로 텍스트에 계약 파일, 사전등록 패턴(v05 초안 포함), `tests/test_agent_guard.py`, `tests/test_skills.py`,
  `tests/test_repo_hygiene.py`, `docs/agent_workflow.md`, `.claude/skills`를 포함한다. 변경 동사나 그 경로로의 redirect가 함께 있으면
  deny다. 읽기 명령과 pytest 실행도 기존 deny·ask 규칙과 아래 읽기 경로 예외에 따라 판정한다.
  git add에는 경로 인자 완화 예외를 적용하지 않고 BASE 판정과 규칙명을 유지한다.
- `git commit --amend`는 `git` deny다. `git checkout <ref> -- <경로>`, `git worktree remove|move|prune`, `git branch -f`,
  `git update-ref`, `git symbolic-ref`는 BASE에서 `git-history` ask다. 단일 Bash checkout·restore의 보호 경로 피연산자는 아래 G4에 따라 protected-path deny가 된다. ask 승인은 Work Order의 금지를 해제하지 않는다.

GUARD-COMMAND-03의 Bash 경로 인자 예외 (GUARD-COMMAND-07 G1–G4 반영, `check_command`):

기존 전체 문자열 판정(`protected-path`의 변경 동사·redirect 검사, `locked`, deny·ask 규칙)은 그대로 먼저 낸다. 이 판정을 BASE
판정이라 부른다. BASE 판정과 달라지는 경우는 아래 두 가지뿐이다.

| 변경 | 조건 |
|---|---|
| 완화: BASE `protected-path` deny → pass | 아래 예외 허용 형식이고 G1–G3을 모두 만족하며, 제외한 뒤 다시 낸 판정이 pass일 때 |
| 강화: BASE pass·ask → `protected-path` deny | G4: 변경 명령의 피연산자 단어가 단어 단위 보호 경로이고, BASE 판정이 deny가 아닐 때 |

deny→ask, ask→pass, 그 밖의 완화·강화는 없다. G4 강화에서는 BASE가 이미 deny이면 그 판정과 규칙명을 그대로 낸다. 위 표의 G1–G3 완화는 별도로 적용한다.

| 예외 허용 형식 (단일 명령) | 변경 동사 오탐 검사에서만 제외하는 인자 |
|---|---|
| sha256sum [--] FILE | FILE 하나 |
| wc -c [--] FILE | FILE 하나 |
| cmp [--] FILE1 FILE2 | 두 FILE |
| git [-C DIR] status | DIR |
| git [-C DIR] diff/log -- PATH | DIR, PATH 하나 |
| git [-C DIR] show REV:PATH / cat-file -p REV:PATH | DIR, PATH 부분 (REV는 계속 검사) |
| git [-C DIR] ls-tree REV -- PATH | DIR, PATH 하나 |

- G1 실행 파일 이름: 첫 단어의 따옴표를 처리한 결과가 정확히 소문자 이름일 때만 인정한다. 예외 허용 형식은 `sha256sum`,
  `wc`, `cmp`, `git`, G4 변경 명령은 `rm`, `rmdir`, `unlink`, `mv`, `cp`, `ln`, `tee`, `touch`, `truncate`, `shred`, `chmod`,
  `chown`, `dd`, `sed`, `perl`, `git`이다. 디렉터리 접두·`.exe` 접미를 떼거나 대소문자를 바꾸지 않는다. `"sha256sum"`은
  인정하고, `SHA256SUM`, `sha256sum.exe`, `/usr/bin/sha256sum`, `GIT`, `git.exe`, `/usr/bin/rm`, `RM`, `rm.exe`는 인정하지
  않는다. 인정하지 않은 이름은 완화도 강화도 하지 않고 BASE 판정을 낸다.
- G2 따옴표 없는 확장: 완화는 원문(따옴표 안 포함)에 역슬래시, 역따옴표, `; & | < > ( ) $ * ? [ ] { }`, CR, LF가 없고, 따옴표 밖에
  `~`, `!`, `#`이 하나도 없을 때만 적용한다. 따옴표 안의 `~ ! #`은 문자로 본다. 예: `sha256sum ~/docs/tasks/T-DD/WORK_ORDER.md`,
  `sha256sum "<경로>" #note`, `cmp "<경로>" a!b`는 BASE 판정이다.
- G3 `--` 뒤 파일명: sha256sum·wc -c·cmp는 `--`가 있으면 그 뒤 비어 있지 않은 단어를 `-`로 시작해도 파일명으로 보고,
  `--`가 없으면 `-`로 시작하는 피연산자가 있을 때 완화하지 않는다. `:`로 시작하는 단어는 파일명이다. git diff·log·ls-tree의
  `--` 뒤 PATH는 `-`로 시작해도 경로이고, `:`로 시작하면 pathspec magic이므로 완화하지 않는다. show·cat-file의 REV:PATH는
  REV가 비어 있지 않고 `-`로 시작하지 않으며, PATH 부분이 비어 있지 않고 `:`로 시작하지 않아야 한다. 빈 단어는 완화하지 않는다.
- G4 단어 단위 보호 판정: 따옴표를 제거한 단어 하나 안에서 공백이 든 task ID나 ERRATA 파일명까지 보호 경로로 인식한다.
  이 판정은 변경 명령의 피연산자 위치에만 쓴다. G1 변경 명령(git 제외)은 프로그램 다음의 모든 단어이고(`dd`의 `of=`·`if=` 값,
  `sed`·`perl` 스크립트 인자처럼 옵션이 섞인 단어 포함), `git [-C DIR] rm|mv|checkout|restore`는 하위 명령 다음의 모든 단어다.
  문장처럼 보이는지는 따지지 않고 명령과 인자 위치로만 정한다. 예: `printf '%s' '<보호 경로 문장>'`, `echo`, 알 수 없는 명령은
  BASE 판정(pass)이고, 같은 인자를 `rm`·`cp`의 피연산자로 쓰면 `protected-path` deny다. 예외 허용 형식에는 G4를 쓰지 않는다.
  G4 강화에서는 따옴표 밖 `~ ! #`이 강화를 막지 않는다.
- POSIX 토큰 인용을 제거하되 대소문자를 보존하여 -C DIR과 설정 옵션 -c key=value를 구분한다. 경로 속 -c 문자열은
  옵션이 아니다(보호 패턴에 실제로 맞는 경로 기준).
- git add는 모든 형식에서 경로 인자 완화 대상이 아니며 BASE의 PASS·ASK·DENY와 규칙명을 그대로 유지한다.
  파일 존재 여부·index 구성·MSYS 경로 해석으로 stage 예외를 부여하지 않는다. BASE의 PASS도 파일 변경 권한이나
  사용자 승인·실제 도구 권한을 대신하지 않는다.

미지원 처리:

- 위 표 이외 형식, 추가 옵션, Git 설정 -c·--config-env·--git-dir·--work-tree, 붙임형 -Cdir·-ck=v, glob·pathspec magic·
  다중 stage·디렉터리 stage는 완화 예외가 아니다. G4 강화는 별도로 적용하며, 그 밖에는 BASE 판정을 유지한다.
  G1에서 인정한 변경 명령 이름으로 시작하는 단일 Bash 명령(아래 복합 구문이 아닌 것)에서, BASE 판정이 deny가 아니고
  G4 피연산자가 보호 경로일 때만 protected-path deny로 강화한다. G4 강화에서는 BASE가 이미 deny이면 원래 판정과
  규칙명을 유지한다. G4 피연산자는 G1 변경 명령(git 제외)이면 프로그램 다음 모든 단어, `git [-C DIR] rm|mv|checkout|restore`이면 하위 명령 다음
  모든 단어다. 예: `git checkout main -- "<공백 포함 보호 경로>"`는 deny다. Git 설정 -c 등 다른 전역 옵션이 하위 명령
  앞에 있으면 G4 형식이 아니므로 BASE 판정을 낸다.
- 파이프·redirect·연결 명령·치환·역슬래시·줄바꿈 등 복합 Bash 구문, PowerShell, G1에서 인정하지 않은 실행 파일 표기는
  완화도 G4 강화도 하지 않고 BASE 판정을 낸다.

한계:

- 판정 시점 검사다. 판정과 실행 사이의 경합(파일 교체 등)은 막지 않는다.
- 출력 옵션에는 예외를 적용하지 않고 BASE 판정을 유지한다. DD 같은 동사 오탐 문자열이 없는 경로의 git diff --output=...까지
  차단한다고 보장하지 않는다.
- 복합 구문·PowerShell·인정하지 않은 실행 파일 표기 안의 공백 경로 변경(예: `rm "<공백 task ID 경로>"; ls`,
  PowerShell `Remove-Item`, `/usr/bin/rm`)은 BASE 판정(pass일 수 있음)이 그대로 나온다. 이는 BASE의 기존 한계이며 G4가
  고치지 않는다.
- 이 guard는 텍스트 판정 계층이며 완전한 셸 보안 경계가 아니다.
- 새 worktree의 구현 검증이며, 기존 Claude 세션의 활성 hook이나 settings에 자동 배포하지 않는다.

제한 읽기 CLI `moneylab.controlled_read` (AUTO-08-CONTROLLED-READ D3, D13, ERRATA-001 E3·E5·E6):

- 검사 대상: 정규화된 명령에 모듈 실행 표기(`(?<![\w./-])-[a-z]*m\s*moneylab\.controlled_read(?!\w)`: 분리형 `-m`, 붙임형
  `-mmoneylab.controlled_read`, 결합 옵션 `-Bm`, 하위 모듈 `moneylab.controlled_read.__main__`)가 있거나, 인라인 코드
  (`python -c`, `python -`)이면서 `moneylab.controlled_read`를 포함하는 명령. `DENY_RULES` 다음, `protected-path` 검사 앞에서
  판정한다.
- Bash 도구 호출이고 정규화 전 원문 명령 전체가 아래 여섯 형태 중 하나와 정확히(fullmatch) 같으면 `controlled-read` ask다.
  토큰 구분자는 ASCII 공백 1개다. 따옴표, 탭, `=` 형태, 축약, 순서 변경, 중복, 추가 토큰, `;`·`&&`·`|`·redirect, 다른 실행 파일
  경로, 등록되지 않은 PROFILE은 모두 `controlled-read-form` deny다. PowerShell 도구 호출은 형태와 관계없이 deny다.
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read run --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --selector <SELECTOR> --profile <PROFILE> --attempt <ATTEMPT>`
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read status --task <TASK_ID> --attempt <ATTEMPT>`
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read precheck --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --profile <PROFILE>`
    (AUTO-09-CONTROLLED-READ-PRECHECK D1, D11)
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read diagnose --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --profile <PROFILE> --expect-prefix-bytes <N> --expect-prefix-sha256 <SHA>`
    (AUTO-10-CONTROLLED-READ-DIAGNOSE D1, D11)
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read candidates --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --profile <PROFILE> --expect-prefix-bytes <N> --expect-prefix-sha256 <SHA>`
    (AUTO-15-CONTROLLED-READ-CANDIDATES)
  - `.venv/Scripts/python.exe -B -m moneylab.controlled_read export --task <TASK_ID> --project-key <PROJECT_KEY> --session <SESSION> --selector <SELECTOR> --profile <PROFILE> --expect-prefix-bytes <N> --expect-prefix-sha256 <SHA> --expect-body-sha256 <BSHA> --expect-body-bytes <B> --expect-body-lf <L> --attempt <NNN>`
    (AUTO-18-CONTROLLED-READ-EXPORT; SELECTOR는 `:text:<1-99>` 필수, BSHA는 소문자 hex 64자, B는 `[1-9][0-9]{0,6}`(정수
    1048576 이하), L은 `[1-9][0-9]{0,6}`(정수 B 이하))
  - 값 문법(ASCII fullmatch): TASK_ID `[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*`(64자 이하), PROJECT_KEY `[A-Za-z0-9-]{1,200}`,
    SESSION 소문자 UUID, SELECTOR `assistant:<SESSION>` 또는 `tool_result:[A-Za-z0-9_]{1,128}`에 선택적 `:text:<1-99>`,
    PROFILE `ECON-FWD-M20-WO/1`, `ECON-FWD-M20-PREREG/1` 또는 `ECON-FWD-M20-WO/2`, ATTEMPT `001`-`999`, N `[1-9][0-9]{0,7}`(정수 67108864 이하),
    SHA 소문자 hex 64자.
- 검사 대상이 아닌 명령은 기존 판정 그대로다(`git diff -- src/moneylab/controlled_read/`, 파일 경로를 언급하는 grep, pytest 등).
- 붙임형 `-m`, 결합 옵션, 하위 모듈, 다른 인터프리터와 실행 파일 경로, 옵션 추가·누락은 `controlled-read-form` deny다.
- 한계: 이 규칙은 알려진 실행 표기를 식별하는 문자열 규칙이다. 모든 Python 실행, 동적 import, 간접 호출(변수, 스크립트 파일,
  다른 모듈 경유)을 막는 보안 격리를 보장하지 않는다. 이를 보완하려고 범용 Python 허용이나 광범위한 명령 차단을 추가하지 않는다.
- 알려진 오탐(안전 쪽): 실행 프로그램과 관계없이 `-<영문자들>m moneylab.controlled_read` 토큰 열이 있으면 deny다.
- guard는 호출 형태만 판정한다. 승인 존재, 대상 실재, 경로 안전, 형식 유효성은 도구 내부 검증이 맡는다. guard도 도구도 채팅
  승인을 인증하지 않는다.
- 승인은 채팅 메시지 한 줄이고, 메시지 1건이 시도 1회를 승인한다:
  `CONTROLLED_READ_AUTHORIZATION: AUTO-08-CONTROLLED-READ TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> SELECTOR=<SELECTOR> PROFILE=<PROFILE> ATTEMPT=<ATTEMPT> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
  - 호출 전에 에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지 확인한다. 고정 토큰 `AUTO-08-CONTROLLED-READ`를 확인하고,
    승인 필드 6개를 run 인자와 1:1 문자열 완전 일치로 대조한다(TASK와 `--task`, PROJECT_KEY와 `--project-key`, SESSION과
    `--session`, SELECTOR와 `--selector`, PROFILE과 `--profile`, ATTEMPT와 `--attempt`). EXPIRES_UTC는 호출 직전 UTC와 비교한다.
    원문을 확인할 수 없으면 멈춘다.
  - `status`는 이 승인을 소비하지 않는다. 사용자의 명시적 요청이 있고 guard ask 승인 창을 거친 경우에만 실행한다.
  - 한계: 프로그램은 승인을 보지 못하고 인증하지도 못한다. 정규식에 맞는 입력은 승인 증거가 아니다. 그래서 기록에는
    `approval: "NOT_VERIFIED_BY_PROGRAM"`이 고정 값으로 들어간다. 실패하거나 결과 불명이면 다음 ATTEMPT 번호로 새 승인을 받는다.
  - 감사 기록(`data/processed/controlled_read/<TASK_ID>/<NNN>/`)은 비권위 기록이다. 실행 진위, 작성자, 승인, 재실행 권한을
    증명하지 않는다. `status`의 `OUTCOME_UNKNOWN`을 성공이나 미실행으로, `NOT_FOUND`를 미실행으로 바꾸지 않는다.
  - `RESULT_FOUND`는 두 기록 파일이 형식과 식별값 면에서 유효하다는 뜻일 뿐이다. 그 호출의 stdout, 호출 전체의 성공, 임시 파일
    정리를 증명하지 않는다. result.json 생성 시도가 파일을 완성한 뒤 실패하면 stdout은 `STORE_FAILED`이고 result.json에는 처리
    결과 문서가 남는다. 저장 실패는 `final_created`와 관계없이 성공이 아니며, 프로그램은 남은 파일을 지우거나 고치지 않는다.
  - 최초 실사용 전에 실제 세션 형식과의 호환성 확인, 실제 세션의 활성 hook 경로와 적용 guard 코드 확인, 별도 승인이 필요하다.
- `precheck` (AUTO-09-CONTROLLED-READ-PRECHECK D1–D12): 지정 세션 하나의 prefix 전체에서 PROFILE의 BEGIN 또는 END 표식 줄을
  가진 text block을 후보로 찾고, 후보가 정확히 하나이고 run의 선택 경로를 통과할 때만 그 후보를 run SELECTOR 문법으로
  돌려준다. 본문·텍스트는 출력하거나 저장하지 않는다.
  - `precheck`는 기록을 만들지 않으며(`data/processed/controlled_read/`에 쓰지 않는다) `status` 대상이 아니다.
  - 의미 한계: `checks.scan`은 run이 요구하지 않는 추가 탐색 검사를 포함한다. `PRECHECK_OK`는 이후 RUN의 성공, prefix 동일성,
    정본 여부를 보장하지 않는다. `prefix_sha256`은 관측값이고 run 인자가 아니다. precheck 결과는 정본 수락이나 RUN 승인을
    대신하지 않는다.
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_PRECHECK_AUTHORIZATION: AUTO-09-CONTROLLED-READ-PRECHECK TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> PROFILE=<PROFILE> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 4개(TASK, PROJECT_KEY, SESSION, PROFILE)가 precheck 인자와
    문자열로 완전히 같은지, 만료되지 않았는지 확인하고, 하나라도 확인하지 못하면 멈춘다. 이 승인은
    `CONTROLLED_READ_AUTHORIZATION`을 대신하지 않는다.
- `diagnose` (AUTO-10-CONTROLLED-READ-DIAGNOSE D1–D12): 승인 입력으로 고정한 prefix `[0, N)`의 길이·SHA-256·LF 정렬을
  확인한 뒤 precheck scan과 같은 검사를 같은 순서로 적용하고, 최초 FORMAT_UNSUPPORTED 위반의 줄·검사 ID·적용 등급·고정 필드
  경로·기대 타입·실제 JSON 타입·block/item 위치만 보고한다. 문자열 값, 키 이름, uuid·tool_use_id, 본문은 출력하지 않는다.
  - `diagnose`는 기록을 만들지 않으며(`data/processed/controlled_read/`에 쓰지 않는다) `status` 대상이 아니다.
  - 의미 한계: `DIAGNOSE_NO_VIOLATION`은 고정 prefix에서 scan 검사가 위반을 찾지 못했다는 뜻일 뿐이며, `PRECHECK_OK`,
    selector 존재, RUN 성공을 뜻하지 않는다. 재해시 결과가 처리 결과를 대체하면 violation은 버린다.
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_DIAGNOSE_AUTHORIZATION: AUTO-10-CONTROLLED-READ-DIAGNOSE TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> PROFILE=<PROFILE> EXPECT_PREFIX_BYTES=<N> EXPECT_PREFIX_SHA256=<SHA> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 6개(TASK, PROJECT_KEY, SESSION, PROFILE,
    EXPECT_PREFIX_BYTES, EXPECT_PREFIX_SHA256)가 diagnose 인자와 문자열로 완전히 같은지, 만료되지 않았는지 확인하고, 하나라도
    확인하지 못하면 멈춘다. 이 승인은 다른 controlled_read 승인(`CONTROLLED_READ_AUTHORIZATION`,
    `CONTROLLED_READ_PRECHECK_AUTHORIZATION`)을 대신하지 않는다.
- `candidates` (AUTO-15-CONTROLLED-READ-CANDIDATES N1–N7): 승인 입력으로 고정한 prefix `[0, N)`의 길이·SHA-256·LF 정렬을
  diagnose와 같은 방법으로 확인한 뒤, PROFILE의 후보 text 문자열을 prefix 순서로 최대 8개까지 열거한다. 후보마다 위치(줄,
  block 위치, text 순번), run selector 표현 가능 여부, 기존 run 선택·추출 경로의 판정, 본문의 SHA-256·바이트 수·LF 수만
  출력한다. 본문, 주변 문맥, 표식 줄, 키 이름, type 이름, 표현할 수 없는 식별자는 출력하지 않는다.
  - `candidates`는 기록을 만들지 않으며(`data/processed/controlled_read/`에 쓰지 않는다) `status` 대상이 아니다.
  - 상한: 아홉 번째 후보를 적재하기 전에 탐색을 멈추고 `CANDIDATES_LIMIT_EXCEEDED`와 하한 `candidate_count_at_least: 9`를
    보고한다. 이 값은 관측한 하한이며 정확한 전체 수가 아니다. 부분 목록은 출력하지 않는다.
  - 전체 실패나 재해시 불일치가 나면 후보 목록과 계산값을 모두 버린다(`candidates`, `candidate_count`,
    `candidate_count_at_least`가 null).
  - 의미 한계: 표식이 있다는 것이나 `OK` 판정은 유효한 지시문이라는 판단이 아니다. 프로그램은 후보를 자동으로 고르지 않고
    추천·최신·정본 표시를 하지 않는다. values가 같아도 정본 확정이 아니며, 내용 digest 일치는 위치 동일성의 증거가 아니다.
    유일성은 지원되는 개별 text 문자열 범위로 한정된다. 후보 0개의 `CANDIDATES_LISTED`는 후보 발견이나 추출 성공이 아니다.
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_CANDIDATES_AUTHORIZATION: AUTO-15-CONTROLLED-READ-CANDIDATES TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> PROFILE=<PROFILE> EXPECT_PREFIX_BYTES=<N> EXPECT_PREFIX_SHA256=<SHA> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 6개(TASK, PROJECT_KEY, SESSION, PROFILE,
    EXPECT_PREFIX_BYTES, EXPECT_PREFIX_SHA256)가 candidates 인자와 문자열로 완전히 같은지, 만료되지 않았는지 확인하고, 하나라도
    확인하지 못하면 멈춘다. 이 승인은 다른 controlled_read 승인을 대신하지 않는다.
- `export` (AUTO-18-CONTROLLED-READ-EXPORT N1–N8): 승인 입력으로 고정한 prefix `[0, N)`의 길이·SHA-256·LF 정렬을 diagnose와
  같은 방법으로 확인하고, run의 선택·추출 경로로 SELECTOR의 본문을 얻은 뒤 prefix를 재해시하고, 본문의 SHA-256·바이트 수·LF
  수가 기대값(BSHA, B, L)과 모두 같을 때만 `data/processed/controlled_read_export/<TASK_ID>/<NNN>/body.txt`를 새 파일로 한 번
  만들고 생성 후 다시 검증한다. 출력 문서(`export/1`)에는 본문, 주변 문맥, 예외 메시지, 절대 경로를 넣지 않는다.
  - 경로 분리: export 경로는 run 기록(`data/processed/controlled_read/`)과 분리되어 있고 `status` 대상이 아니다. 기록을 만들지
    않는다.
  - 기대값 검증: 기대 본문 값은 프로그램이 직접 대조한다. 다르면 `BODY_VALUES_MISMATCH`이고 파일을 만들지 않는다.
  - 실패 구분: 쓰기 전 실패(`write: null`, 디렉터리·파일 생성 없음), 쓰기 중 실패(`EXPORT_FAILED` 등, `write`에 실제로 만든
    디렉터리·생성 시도·임시 파일 여부), 쓰기 후 실패(`EXPORT_VERIFY_FAILED`, 쓰기 뒤 마감 초과, 파일이 남을 수 있음)를
    구분해 보고한다. 확정할 수 없는 부작용은 `false`가 아니라 `null`이다. 어느 실패도 성공이 아니다.
  - 보존: `body.txt`와 생성된 디렉터리는 ignored 로컬 산출물이다. Git, PR, 공개 백업 대상이 아니고 비공개로 둔다. 자동 삭제,
    복원, 재시도는 없으며 같은 ATTEMPT로 다시 부르면 `EXPORT_EXISTS`다.
  - 열람: 내보낸 파일을 읽는 일은 이 명령의 범위가 아니며 별도 계약과 승인으로 한다.
  - 의미 한계: `EXPORTED`는 고정 prefix 안에서 그 SELECTOR의 선택·추출 본문이 기대값과 같았고 새 파일로 생성·검증됐다는
    뜻일 뿐이다. 내보냄은 지시 수락, 실행 승인, 정본 확정, 후보 선택이 아니다. 경로 검사는 원자적이지 않다(TOCTOU).
  - 승인은 채팅 메시지 한 줄이고, 메시지 1건이 호출 1회를 승인한다:
    `CONTROLLED_READ_EXPORT_AUTHORIZATION: AUTO-18-CONTROLLED-READ-EXPORT TASK=<TASK_ID> PROJECT_KEY=<PROJECT_KEY> SESSION=<SESSION> SELECTOR=<SELECTOR> PROFILE=<PROFILE> EXPECT_PREFIX_BYTES=<N> EXPECT_PREFIX_SHA256=<SHA> EXPECT_BODY_SHA256=<BSHA> EXPECT_BODY_BYTES=<B> EXPECT_BODY_LF=<L> ATTEMPT=<NNN> EXPIRES_UTC=<YYYY-MM-DDTHH:MM:SSZ>`
    에이전트는 현재 세션에 사용자가 보낸 그 원문이 있는지, 필드 11개(TASK부터 ATTEMPT까지)가 export 인자와 문자열로 완전히
    같은지, 실행 직전 UTC가 EXPIRES_UTC보다 엄격히 이른지 확인하고, 하나라도 확인하지 못하면 멈춘다. 이 승인은 다른
    controlled_read 승인을 대신하지 않는다.
- PROFILE `ECON-FWD-M20-WO/2` (AUTO-12-CONTROLLED-READ-NONTEXT, version 2): tool_result content 배열에서 type이 `text`가
  아닌 문자열인 객체 항목(비텍스트 항목)은 S4d 대신 제한된 탐색을 거친다. 그 아래 객체 키나 문자열 값에 BEGIN 또는 END 표식
  문자열 전체가 들어 있으면 S4e, 탐색 한도(깊이 64, 항목당 노드 100000, 호출당 노드 합 2000000)를 넘으면 S4f(run·precheck에서는
  `FORMAT_UNSUPPORTED`), 그 밖에는 텍스트 목록에서 뺀다. `ECON-FWD-M20-WO/1`과 `ECON-FWD-M20-PREREG/1`의 동작은 바뀌지 않는다.
  - (가) 후보는 지원되는 개별 text 문자열(assistant text block, tool_result 문자열 content, content 배열의 `type == "text"`
    항목)에 기존 규칙(줄 단위 완전 일치)으로 BEGIN 또는 END 표식 줄이 있는 것뿐이다.
  - (나) 항목 결합, 첨부 해석, 추가 디코딩은 없다.
  - (다) /2의 유일성은 (가)의 범위 안에서만 의미가 있으며 비텍스트 내용 전체의 유일성을 뜻하지 않는다.
  - (라) 비텍스트 검사는 건너뛰기를 거부할 조건의 확인이며, 비텍스트의 지원이나 검증이 아니다.
  - 한계: 문자열은 JSON 파싱 뒤의 값으로만 검사한다. 추가 인코딩(base64, 퍼센트 인코딩, 이중 이스케이프 등), 외부 참조, 여러
    문자열로 나뉜 표식은 감지하지 못한다.
  - /2의 PRECHECK_OK는 /1과 의미가 다르다. 표식 없는 비텍스트 항목을 건너뛴 결과이며, 그 항목의 내용을 확인했다는 뜻이 아니다.

GitHub CLI:

- `gh`, `gh.exe`, 절대 경로 표기(`"/c/Program Files/GitHub CLI/gh.exe"`, `"C:\Program Files\GitHub CLI\gh.exe"`,
  `C:/tools/gh.exe`, PowerShell `& "…\gh.exe"`)는 모두 `gh`로 정규화된다. `github` ask 규칙과 읽기 전용 allowlist
  (`--version`, `auth status`, `pr view/list/status/diff/checks`, `run view/list`)가 모든 표기에 같이 적용된다.
- gh `pr`/`issue` `create`/`edit`/`comment`에 `--body-file -` 또는 `-F -`로 넘기는 인용 heredoc(`<<'WORD'`, `<<"WORD"`,
  `<<-`) 본문은 명령이 아니라 게시 텍스트로 취급한다. 조건: Bash 도구, 명령 전체에 heredoc이 하나, gh 앞에는 `cd DIR &&`만,
  gh부터 `<<`까지 `;` `&` `|` `(` `)` backtick `$(` 줄바꿈 없음, 따옴표·주석·줄 이어짐이 모호하지 않음, `WORD`와 정확히 같은
  닫는 줄(CRLF `\r`이면 닫힘으로 보지 않음)이 있음. 하나라도 어긋나면 분리하지 않고 명령 전체를 검사한다.
- 게시 본문도 `env`와 `trading`으로 검사한다. 본문은 텍스트를 지우는 정규화(`git commit` 메시지 제거, 실행 파일 축약 등)를
  거치지 않는다. 본문 밖의 모든 텍스트(체인, redirect, 닫는 줄 이후)는 명령으로 검사되고, gh mutation은 여전히 `github` ask다.
- 비인용·부분 인용 heredoc(`<<EOF`, `<<\EOF`, `<<E"O"F`), gh 이외 명령(bash, python, cat, 읽기 전용 gh 등)의 heredoc,
  PowerShell here-string(`@'…'@`), `--body-file=-`는 전체를 검사한다.

알려진 오탐 (안전 쪽, 정책 미수정):

- `git stash list` 같은 읽기 전용 stash 명령도 `git-history`로 ask된다. Skill에서는 stash를 쓰지 않는다.
- 한 명령에 `sed` 등 변경 동사와 frozen 파일 경로가 함께 있으면 deny된다. 명령을 나눈다.
  계약·사전등록·자기 보호 경로도 같다. `sed -n`처럼 읽기 목적이어도 deny되고, 그 경로를 인자로 준 pytest 명령에 `-k` 등으로
  변경 동사 단어가 들어가도 deny된다. 커밋 메시지는 명령이 `git commit`으로 시작할 때만 검사에서 빠진다.
- `.env` 문자열이 들어간 명령은 `ls`라도 deny된다.
- `locked/` 경로는 단독 `sha256sum`·`ls`만 허용된다. `&&`로 다른 명령과 묶거나 `<run>` 같은 꺾쇠 자리표시자를 쓰면
  deny된다. Skill에서는 `data/processed/research/*/locked/test.jsonl.gz`처럼 glob을 쓴다.
- 인라인 `--title`/`-t`, `--body`/`-b` 텍스트는 여전히 명령 텍스트로 검사된다. 긴 본문은 인용 heredoc(`--body-file -`)으로 넘긴다.
- 게시 본문의 `place_order`·`/v1/orders`·`.env.local`·`UPBIT_ACCESS_KEY`처럼 `trading`·`env`에 매치되는 표현은 deny된다.

알려진 한계:

- `.claude/settings.json`의 `Bash(gh pr *)` 권한 규칙은 전체 경로 gh 표기와 매치되지 않는다(defense in depth 한계).
  전체 경로 표기는 guard의 `github` 규칙으로만 ask된다.
- `git commit`의 비인용 heredoc 본문은 검사 전에 제거되어, 본문의 `$(…)`가 deny 대신 `git-commit` ask로 내려간다.
  후속 작업으로 미뤘다(`tests/test_agent_guard.py`의 strict xfail).
- 다른 worktree를 대상으로 한 명령은 문자열 규칙으로만 판정하며, 파일 도구와 동등한 보호를 보장하지 않는다. 상대 경로, `cd` 이후
  실행, 변수·문자열·스크립트 내부에서 조립한 경로는 보호 경로로 인식되지 않을 수 있다. 공백이 든 인용 경로로의 redirect도 경로
  전체를 하나로 보지 못한다. 반대로 문자열 규칙은 저장소를 구분하지 않아서 다른 저장소의 같은 경로 문자열도 같은 판정을 받을 수 있다.
- 명령 판정 함수는 PowerShell 명령도 같은 문자열 규칙으로 처리하지만, PowerShell 도구 호출에 hook이 실제로 적용되는지는 직접 관측하지
  않았다.
- `configs/backtest_costs.toml`은 guard가 보호하지 않는다. 변경 제한은 Work Order와 gate가 맡는다.

## 5. Skill 작성 규칙

- 위치: `.claude/skills/<name>/SKILL.md`. 스크립트 파일은 두지 않는다 (미추적 스크립트는 ask, 기존 CLI와 중복).
- frontmatter: `name`(폴더 이름과 같음), `description`. 데이터를 만들거나 외부로 나가는 Skill
  (`collect-session`, `research-run`, `git-ship`)은 `disable-model-invocation: true`로 사용자만 호출한다.
- `allowed-tools`는 읽기 도구(`Read`, `Grep`, `Glob`)만 쓸 수 있다. Bash나 쓰기 도구를 넣어 승인을 미리 주지 않는다.
- 필수 절: `## 입력`, `## 절차`, `## 검증 기준`, `## 실패 처리`, `## 승인 조건`, `## 복구 절차`.
  `git-ship`의 복구 절차는 `### commit 전`, `### commit 후`, `### push 후`로 나눈다.
- 실행 명령은 ` ```bash ` 블록에 한 줄에 하나씩 쓰고 줄 끝에 `# [A]`, `# [B]`, `# [B-skill]` 중 하나를 단다.
  자리표시자는 `<session>`처럼 꺾쇠로 쓴다.
- MoneyLab 명령은 `./.venv/Scripts/python.exe -m moneylab <subcommand>` 형태로 쓰고, 존재하는 하위 명령만 쓴다.
- `/`로 시작하는 인자를 받는 Windows 명령(`w32tm`, `powercfg`, `wevtutil` 등)에는 `MSYS_NO_PATHCONV=1`을 붙인다.
  Git Bash가 `/query`를 `C:/Program Files/Git/query`로 바꿔 넘기기 때문이다. 접두어가 없으면 `w32tm /query /status`는 exit 87,
  `powercfg /a`는 인자 오류(exit 1)로 끝난다 (2026-10-10 관측). guard 판정은 접두어가 있든 없든 pass다.
- 이 명령들은 콘솔 코드 페이지(이 PC는 949, CP949)로 출력해서 한글이 깨진다. `chcp.com`으로 코드 페이지를 확인하고
  `| iconv --from-code=CP949 --to-code=UTF-8`로 바꾼다. `-f`는 `tests/test_skills.py`의 `force` 패턴에 걸리므로 긴 옵션을 쓴다.
  `iconv`가 실패하면(`cannot convert`, 0이 아닌 종료) 변환 없이 다시 실행해 원본을 보존하고 오류를 보고한다.
- 금지: `--no-verify`, `$(...)`·백틱, 변수로 만든 경로, `bash -c`·`python -c`, `eval`, 인코딩된 명령,
  `disableAllHooks`, `--dangerously-skip-permissions`, `core.hooksPath`.
- 비밀정보, 사용자 홈 경로, 개인 이메일을 쓰지 않는다 (`tests/test_repo_hygiene.py`가 검사).

## 6. 장애 대응과 복구

공통: 사실(관측한 출력, 경로, 종료 사유)과 가설을 나눠 적는다. HTTP 451/401/403의 원인을 단정하지 않는다.
보고서는 `incident` Skill이 `docs/incidents/YYYYMMDD-<slug>.md`로 쓴다. 복구 실행은 해당 Skill의 승인 절차를 따른다.

| 상황 | 즉시 조치 | 복구 |
|---|---|---|
| guard deny | 멈추고 규칙 이름과 명령 보고 | 오탐이면 정책 변경 제안 (사용자 결정, `.claude/` 수정은 `[B]`) |
| 모든 도구 호출이 막힘 (guard fail-closed) | 에이전트는 고칠 수 없음 | 사용자가 `!` 명령으로 venv, `CLAUDE_PROJECT_DIR`, `timeout` 확인 |
| guard·settings 수정 중 모든 도구 호출이 막힘 | 에이전트는 멈추고 다른 경로를 시도하지 않음 | 사용자가 Claude Code 밖 터미널에서 해당 파일을 Work Order 커밋(C1) 상태로 복원하고 보고한다. `!` 명령의 hook 적용 여부는 미검증이라 여기에 의존하지 않는다 |
| 커밋 전 잘못 쓴 Work Order·ERRATA 초안 (`task-contract` deny) | 에이전트는 고치지 않고 멈춤 | 사용자가 처리한다 |
| 수집 중단 (`disk_low`, `connection_failure`, `clock_unstable`, 451/401/403) | raw 데이터 보존, 종료 사유·로그 수집 | 원인 해소 후 같은 `--out`으로 이어서 수집 (`[B]`), 품질 판정은 사용자 |
| research-build 실패 | 실패한 run 디렉터리 보존 | 새 run 생성 (`[B]`). 삭제는 사용자 결정 |
| research-final 실패 | 재시도하지 않음 | test가 열렸는지 manifest로 확인 후 보고. 열린 run은 재사용 불가 |
| 무결성 불일치 (frozen·manifest·locked 해시) | 모든 작업 중지 | 사용자 보고. 에이전트는 파일을 되돌리지 않음 |
| 잘못된 stage·commit·push | `git-ship` 복구 절차 | commit 전/후/push 후를 구분해 되돌림 |

재시도 정책: `[A]`는 원인을 확인한 뒤 1회까지. `[B]`·`[B-skill]`은 재시도도 새 승인이다.
네트워크 재시도는 `core/http.HttpClient`가 맡고, recorder는 451/401/403을 재시도하지 않는다.

## 7. CI 범위

`data/`는 git에 없으므로 CI에서는 `tests/test_repo_hygiene.py`의 `@needs_runs` 3건이 skip된다
(run manifest 대조, locked split 해시·미개봉, raw manifest 대조). 이 3건은 로컬에서만 검증된다.
frozen blob 해시, CRLF checkout, 위생·비밀정보 검사, guard 테스트, Skill 테스트는 CI에서도 돈다.
Windows나 Git Bash가 필요한 일부 guard 테스트는 러너 환경에 따라 skip될 수 있다.

## 8. 범위 밖 (향후 과제)

이번 단계에서 구현하지 않는다: 무인 실행 루프, 작업 큐, 스케줄러(`schtasks`, 클라우드 routine), headless 실행의 비용 한도,
실행 로그 hook, recorder 중복 실행 lock, 실거래·지갑·주문 기능. 무인화 전에는 headless 모드에서 ask 판정이 어떻게
처리되는지 실측해야 한다. 실거래는 `CLAUDE.md` 절대 규칙 1과 `docs/live_execution_design.md`를 따른다.

GUARD-BOUNDARY-FIX-01 보완: Bash 단어 경계의 공백은 ASCII space·tab이다. NBSP 등 Unicode 공백과 수직 tab·form feed는 단어 내부 문자이므로 그 뒤의 #를 주석 시작으로 보지 않는다. git -C DIR의 DIR은 비어 있으면 예외 대상이 아니며, -·: 시작 이름도 디렉터리 인자로 처리한다. FILE·PATH의 옵션/pathspec 제한과 구분한다.

G4-EMPTY-C-01 보완: Git은 빈 `-C ""`를 현재 디렉터리로 처리한다. 그래서 빈 DIR은 읽기 완화의 예외 대상이 아니지만, G4
강화에서는 빈 DIR이어도 `git -C "" rm|mv|checkout|restore`의 하위 명령 다음 피연산자를 검사한다. BASE 판정이 deny가
아니고 그 피연산자가 보호 경로일 때만 protected-path deny로 강화한다. G4 강화에서는 BASE가 이미 deny이면 원래 판정과
규칙명을 유지한다. BASE 정규화는 `git -c <단어>`를 설정 옵션으로 접으므로 빈 -C 뒤의 하위 명령 이름을 보지 못한다.
