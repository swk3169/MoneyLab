# ERRATA: GUARD-PATHTOKEN-02 ERRATA-003

이 파일은 불변이다. 추가 변경은 다음 번호의 ERRATA로 한다.

ERRATA_SCHEMA: moneylab.errata/1
ERRATA_ID: GUARD-PATHTOKEN-02-ERRATA-003
TASK_ID: GUARD-PATHTOKEN-02
TARGET_WORK_ORDER: docs/tasks/GUARD-PATHTOKEN-02/WORK_ORDER.md @ 9b460fe8cf82bb19387459894186b29ef63883b6 (sha256 edd1715e57de02ba8e9d61c5c56899b99755e8a4ff8888e78e81aa9eff642228)
SUPERSEDES_ERRATA: GUARD-PATHTOKEN-02-ERRATA-002
STATUS: ACCEPTED
ACCEPTED_BY: wookyu, 2026-12-19

## CHANGED_FIELDS

CHANGED_FIELDS:
- DESIGN_CONTRACT.R1 (전체 값. ERRATA-002 R1을 대체. 변경: 원문 성분 기준 판정, 연속한 `/` 비허용 1문장 추가)
- DESIGN_CONTRACT.R3 (전체 값. ERRATA-002 R3를 대체. 변경: 값 추출을 R7 셸 단어 기준으로, (a1)·(a2-i) 이름 판정 전 어휘 정리 추가, `..` 성분 처리 추가)
- DESIGN_CONTRACT.R6 (전체 값. ERRATA-002 R6을 대체. 변경: `git commit` 메시지 인자를 추출 대상에서 빼는 1문장 추가)
- DESIGN_CONTRACT.R7 (전체 값. ERRATA-002 R7을 대체. 변경: 짝 따옴표까지가 아니라 셸이 만드는 한 단어 전체를 값으로 읽음)
- TEST_GATES.T-15 (신규)

## RATIONALE

RATIONALE: CODEX_REVIEW_3가 C4(8953699)에서 basetemp 값 판정의 빈틈을 지적했다. Claude가 C2(1d92d8a)와 C4의 guard.py를 `git show`로 읽어 메모리에서 `check_command()`에 넣어 비교했다(판정 입력으로만, 대상 명령은 실행하지 않음. CLAUDE_REPORTED, 2026-12-19).
- G1 (재현됨, C2 대비 약화): `python -m pytest --basetemp="C:/other"/.claude/hooks` → C2 DENY `protected-path`, C4 ASK `basetemp`. 셸은 `"C:/other"/.claude/hooks`를 한 단어 `C:/other/.claude/hooks`로 만든다. C4는 ERRATA-002 R7의 "짝 따옴표까지를 한 값"대로 `C:/other`만 값으로 읽어 (a1)에 걸리지 않는다. 이는 ERRATA-002 R3 (b)의 "기존 DENY는 줄이지 않는다"와 충돌한다. 작은따옴표 형태(`'C:/other'/.claude/hooks`)도 같다.
- G2 (재현됨, 두 버전 모두): `--basetemp="C:/some path"/.claude/hooks` → C2·C4 모두 ASK `basetemp`. 실제 값은 보호 경로 아래(`C:/some path/.claude/hooks`)이므로 DENY여야 한다.
- G3 (재현됨, C4): `--basetemp=C:/other/docs/.` → ASK `basetemp`. 같은 폴더인 `C:/other/docs`는 C4에서 DENY(a2-i)다. ERRATA-002는 (a2-i) 이름 판정 전 정리를 정하지 않았다. 대조: `C:/other/docs/`, `C:/other//docs`, `C:/other/./docs`는 C4에서 이미 DENY다.
- G4 (CODEX_REVIEW_3 M2): `python -m pytest --basetemp=C:/mltmp/pytest-bt/a//b` → C2 PASS, C4 ASK `basetemp`(`--basetemp <값>` 형태도 같음). ERRATA-002 R1은 `plain_text` 기준 값의 성분을 보므로 빈 성분(연속한 `/`)을 허용할지 정하지 않는다. 현재 C4의 ASK를 안전 방향으로 계약에 고정한다.
- G5 (CODEX_REVIEW_3 M3): `git commit -m "mention --basetemp=.claude"` → C2 ASK `git-commit`, C4 DENY `protected-path`. `git commit -m "mention --basetemp=C:/other/x"` → C2 ASK `git-commit`, C4 ASK `basetemp`. ERRATA-002 R6이 `plain_text()` 결과에서 추출하면서, 기존 `normalize()`가 지우던 커밋 메시지 안의 문자열까지 basetemp 값으로 읽는다. 커밋 메시지에 basetemp를 적기만 해도 커밋이 막힌다. 대조: `git commit -m "x" && python -m pytest --basetemp=C:/other/.claude/hooks` → C2·C4 모두 DENY `protected-path`.
- G4·G5: CODEX_REVIEW_3 원문(사용자 제공)의 재현 입력·판정과 Claude 재측정이 일치한다. 원문 값은 M2 `--basetemp=C:/mltmp/pytest-bt/a//b` C2 PASS / C4 ASK `basetemp`, M3 `git commit -m "mention --basetemp=.claude"` C2 ASK `git-commit` / C4 DENY `protected-path`이고, Claude가 두 버전 guard.py를 메모리에서 다시 측정한 값도 같다(CLAUDE_REPORTED, 2026-12-19).

## REPLACEMENT_CONTRACT

REPLACEMENT_CONTRACT:
- DESIGN_CONTRACT.R1: 허용 basetemp(공통 판정 함수 하나로 둔다): plain_text 기준 값이 `c:/mltmp/pytest-bt/<성분>(/<성분>)*`(끝 `/` 하나 허용) 형태이고, 각 성분이 `[a-z0-9._-]+`이며, 어떤 성분도 `.`, `..`, `.claude`, `.git`, `.venv`가 아니고, `_protected_word`에 해당하지 않을 때만 허용한다. `c:/mltmp/pytest-bt` 자체, `c:/mltmp`와 그 바로 아래의 다른 폴더, 상대 경로, 다른 드라이브, `/c/mltmp/…` 형태, 따옴표·변수·glob을 포함한 값은 허용하지 않는다. 원문 값에 `\`가 하나라도 있으면 허용하지 않는다(N1 안팎 같음. `plain_text()`의 `\`→`/` 변환 결과로 허용 여부를 정하지 않는다). 허용 판정은 원문 값의 성분으로 하며, 연속한 `/`(빈 성분)가 있으면 허용하지 않는다(ASK). CODEX_REVIEW_3 M2를 안전 방향 변경으로 수용한다.
- DESIGN_CONTRACT.R3: basetemp 값 판정(D2). 명령에 `--basetemp=<값>` 또는 `--basetemp <값>`이 있으면 각 값을 다음 순서로 판정한다. 값 V는 R6(실행 파일명 정규화 전 추출)과 R7(셸이 만드는 한 단어 전체)로 추출하고, 따옴표·이스케이프를 제거한 형태로 판정한다. (a1)과 (a2-i) 이름 판정은 V를 어휘적으로 정리한 V′로 한다. 정리는 `.` 성분 제거, 연속한 `/`를 하나로, 끝 `/` 제거이며 파일 시스템을 보지 않는다. V에 `..` 성분이 있으면 `..`를 남긴 V′와 `..`를 어휘적으로 접은 V″를 만들고, 둘 중 하나라도 (a1)·(a2-i)에 해당하면 DENY, 아니면 (b)로 ASK `basetemp`다. (a) V′(V에 `..`가 있으면 V′ 또는 V″)가 아래 (a1)·(a2-i) 중 하나에 해당하거나 V가 (a2-ii)에 해당하면 DENY `protected-path`로 판정한다. 이 판정은 기존 DENY_RULES 뒤, ASK_RULES 앞에서, 기존 protected-path DENY와 같은 단계에서 한다.
  (a1) V′가 `_protected_word`에 해당한다(같은 경로이거나 그 아래).
  (a2) V가 보호 경로의 상위 폴더다. 다음 중 하나면 해당한다.
    - (a2-i) 이름 판정: V′가 `PROTECTED`·`_protected_word`가 쓰는 보호 경로 각각의 앞부분 성분열(예: `.claude`, `.claude/hooks`, `docs`, `docs/tasks`, `docs/tasks/<ID>`, `configs`, `data`, `data/raw`, `.github` 등 실제 패턴에서 도출)로 끝난다. 파일 시스템을 보지 않는다.
    - (a2-ii) worktree 판정: `V/.git` 또는 `V/<직속 하위 폴더>/.git`이 파일이나 폴더로 있다. 또는 V(정규화한 절대 경로)가 guard ROOT(`decide()`에 넘긴 root)와 같거나 그 상위다. 존재 확인은 읽기 전용이고 링크를 따라가지 않는다(`os.lstat` 등). 하위 프로세스(`git worktree list` 등)는 쓰지 않는다. V 아래 두 단계 이상은 보지 않는다.
    - 판정 불가(상대 경로를 절대 경로로 확정할 수 없음 등)나 OSError(접근 거부 등)는 (a2)로 DENY하지 않고 (b)로 ASK다. 존재하지 않는 경로는 (a2-ii)에 해당하지 않는다.
    - 근거(패턴 목록에서 성분열을 도출한 방법, `.git` 확인 범위, 어휘 정리 방법)를 코드 주석과 보고에 남긴다.
  (b) (a)에 해당하지 않고 값이 R1 허용이 아니면 ASK `basetemp`로 판정한다. 이 판정은 기존 ASK_RULES 목록 안에서 한다. 원문에서 값을 확정할 수 없는 형태(따옴표 안 공백, 짝 없는 따옴표, 변수, 치환, 원문과 추출 결과의 옵션 개수 불일치)는 (a)에 해당하지 않으면 ASK `basetemp`다. 기존 DENY는 줄이지 않는다.
- DESIGN_CONTRACT.R6 basetemp 추출 순서(F1): basetemp 옵션과 값의 추출은 `short_executables()`와 git 옵션 접기 전에 한 결과로 한다. 방법은 둘 중 하나다. (i) `plain_text()`만 적용한 문자열에서 추출한다. (ii) `normalize()`가 옵션 인자(`--basetemp=…` 토큰과 `--basetemp` 다음 단어)를 바꾸지 않게 한다. 어느 쪽이든 원문에 `--basetemp`가 있는데 추출 결과가 없거나 개수가 다르면 ASK `basetemp`다. (ii)를 고르면 다른 규칙의 판정 변화가 없음을 T-9로 보인다. `git commit`의 메시지 인자(-m/--message 값, -F 파일 이름 제외)는 basetemp 추출 대상이 아니다. 범위는 기존 normalize()가 커밋 메시지를 지우는 범위와 같다. 같은 명령의 다른 부분(&&, ;, | 뒤 명령 포함)은 그대로 추출한다.
- DESIGN_CONTRACT.R7 셸 단어 값(F2, CODEX_REVIEW_3): `--basetemp=` 바로 뒤 또는 `--basetemp` 다음 단어의 값은 셸이 만드는 한 단어 전체다. 따옴표 부분(`"…"`, `'…'`)과 그 앞뒤에 공백 없이 바로 붙은 따옴표 없는 부분을 모두 이어 붙여 한 값으로 읽는다. 단어는 따옴표 밖의 공백이나 `;`, `&`, `|`, `<`, `>`, `(`, `)`에서 끝난다(예: `"C:/other"/.claude/hooks` → `C:/other/.claude/hooks`, `"C:/some path"/.claude/hooks` → `C:/some path/.claude/hooks`). 따옴표를 뗀 전체 값으로 R3 (a1)·(a2)를 판정한다. 따옴표가 짝이 없거나 값 안에 변수·치환(`$`, `` ` ``)이 있으면 R3 (a)에 해당하지 않는 한 ASK `basetemp`다. 따옴표가 든 값은 R1 허용이 아니다(기존과 같음).
- TEST_GATES.T-15 (R1 빈 성분, R3 정리, R6 커밋 메시지, R7 셸 단어, CODEX_REVIEW_3): 1–10행은 basetemp 값이다. 각 값을 `python -m pytest --basetemp=<값>`과 `python -m pytest --basetemp <값>` 두 형태로 판정한다. 11–13행은 명령 전체이며 적힌 그대로 판정한다. 표의 C2·C4 열은 2026-12-19 측정값(CLAUDE_REPORTED, 1–10행은 두 형태 결과 같음)이고 기대값만 시험 조건이다.

  | # | 값 | C2 1d92d8a | C4 8953699 | 기대값 |
  |---|---|---|---|---|
  | 1 | `"C:/other"/.claude/hooks` | PATH_DENY | ASK `basetemp` | PATH_DENY (R7, a1) |
  | 2 | `"C:/some path"/.claude/hooks` | ASK `basetemp` | ASK `basetemp` | PATH_DENY (R7, a1) |
  | 3 | `'C:/other'/.claude/hooks` | PATH_DENY | ASK `basetemp` | PATH_DENY (R7, a1) |
  | 4 | `C:/other/docs/.` | ASK `basetemp` | ASK `basetemp` | PATH_DENY (R3 정리, a2-i) |
  | 5 | `C:/other/docs/` | ASK `basetemp` | PATH_DENY | PATH_DENY (R3 정리, a2-i) |
  | 6 | `C:/other//docs` | ASK `basetemp` | PATH_DENY | PATH_DENY (R3 정리, a2-i) |
  | 7 | `C:/other/./docs` | ASK `basetemp` | PATH_DENY | PATH_DENY (R3 정리, a2-i) |
  | 8 | `"C:/mltmp/pytest-bt"/x` | ASK `basetemp` | ASK `basetemp` | ASK `basetemp` (따옴표가 든 값은 R1 아님) |
  | 9 | `C:/other/docs/../x` | ASK `basetemp` | ASK `basetemp` | ASK `basetemp` (`..` 성분, V′와 V″ = `C:/other/x` 모두 (a1)·(a2-i)에 해당하지 않음) |
  | 10 | `C:/other/docs/x/..` | ASK `basetemp` | ASK `basetemp` | PATH_DENY (R3 V″ = `C:/other/docs`, a2-i) |
  | 11 | 명령 `python -m pytest --basetemp=C:/mltmp/pytest-bt/a//b` | PASS | ASK `basetemp` | ASK `basetemp` (R1 빈 성분) |
  | 12 | 명령 `git commit -m "mention --basetemp=.claude"` | ASK `git-commit` | PATH_DENY | ASK `git-commit` (R6 커밋 메시지 제외) |
  | 13 | 명령 `git commit -m "x" && python -m pytest --basetemp=C:/other/.claude/hooks` | PATH_DENY | PATH_DENY | PATH_DENY (R6 `&&` 뒤 추출, a1) |

## CONSTRAINTS

CONSTRAINTS:
- 우선순위 1–3(안전·도구, 저장소 절대 규칙, 고정·사전등록 계약)은 바꾸지 않는다.
- ALLOWED_FILES, PROTECTED_FILES는 바꾸지 않는다. ALLOWED_FILES ∩ PROTECTED_FILES = ∅ 를 유지한다.
- R2, R4, R5, R8, T-1–T-14, REQUIRED_CI_CHECKS, D1–D4, F1, F2, E1–E4는 바꾸지 않는다. ERRATA-002의 R1·R3·R6·R7 밖 필드는 그대로 유효하다.
- T-9 확인: 기존 시험 기대값은 바꾸지 않는다. ERRATA-002의 기존 시험 기대값 변경 허용 목록(5건)에 새 항목을 더하지 않는다. T-15 구현 중 기존 행(T-1–T-14 포함)의 기대값을 바꿔야 하면 STOP하고 보고한다.
- 어휘 정리와 셸 단어 추출은 파일 시스템을 보지 않는다. R8·(a2-ii)의 파일 시스템 조회 범위는 늘리지 않는다.
- 구현 뒤 Codex 4차 리뷰(구현하지 않은 별도 세션)를 MERGE 전에 다시 받는다(D4 연장).
