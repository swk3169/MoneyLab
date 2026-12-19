# ERRATA: GUARD-PATHTOKEN-02 ERRATA-002

이 파일은 불변이다. 추가 변경은 다음 번호의 ERRATA로 한다.

ERRATA_SCHEMA: moneylab.errata/1
ERRATA_ID: GUARD-PATHTOKEN-02-ERRATA-002
TASK_ID: GUARD-PATHTOKEN-02
TARGET_WORK_ORDER: docs/tasks/GUARD-PATHTOKEN-02/WORK_ORDER.md @ 9b460fe8cf82bb19387459894186b29ef63883b6 (sha256 edd1715e57de02ba8e9d61c5c56899b99755e8a4ff8888e78e81aa9eff642228)
SUPERSEDES_ERRATA: GUARD-PATHTOKEN-02-ERRATA-001
STATUS: ACCEPTED
ACCEPTED_BY: wookyu, 2026-12-19

## CHANGED_FIELDS

CHANGED_FIELDS:
- DESIGN_CONTRACT.R1 (전체 값. 변경: 역슬래시 값 비허용 1문장 추가)
- DESIGN_CONTRACT.R3 (전체 값. ERRATA-001 R3를 대체. 변경: 값 추출을 R6·R7로, (a)를 (a1)·(a2)로 확장, 불확정 형태에 짝 없는 따옴표 추가)
- DESIGN_CONTRACT.R6 (신규: basetemp 추출과 실행 파일명 정규화)
- DESIGN_CONTRACT.R7 (신규: 따옴표 안 공백 값)
- DESIGN_CONTRACT.R8 (신규: reparse point)
- DESIGN_CONTRACT.기존 시험 기대값 변경 허용 목록 (전체 값. 변경: T-7 2행 추가)
- TEST_GATES.T-7 (전체 값. ERRATA-001 T-7을 대체. 변경: 2행 기대값 ASK → PATH_DENY)
- TEST_GATES.T-10–T-14 (신규)
- DECISIONS.F1 (전체 값. 변경: 승인 건수 3건 → 5건)

번호 주의: CODEX_REVIEW_2 요청문의 "R5/R6/R7"은 Work Order의 기존 R5(문서 반영)와 겹친다. 이 초안은 R6(요청문 R5), R7(요청문 R6), R8(요청문 R7)로 번호를 바꾼다. R5(문서)는 그대로 두고 R1, R3, R6–R8을 문서에 반영하는 범위로 읽는다.

## RATIONALE

RATIONALE: CODEX_REVIEW_2가 C2(1d92d8a)에서 다섯 가지를 지적했다. Claude가 clone의 guard.py(blob 9181ceb7)에 훅 JSON을 stdin으로 넣어 재현했다(CLAUDE_REPORTED, 2026-12-19).
- F1 (재현됨): `python -m pytest --basetemp=C:/other/git`, `--basetemp=C:/other/python` → PASS. 원인: `normalize()`의 `short_executables()`(guard.py 188·194행)가 `_EXE_PATH`의 `[^\s;&|()]*/(git|python…)` 접두부로 `--basetemp=c:/other/git` 토큰 전체를 `git`으로 바꾼다. 정규화 결과에 `--basetemp`가 남지 않아 `_basetemp_values()`가 빈 목록을 돌려주고, `_basetemp_needs_approval()`이 원문을 보기 전에 False를 반환한다(531–533행). 값 끝이 실행 파일명(`git`, `python*`, `py`, `bash`, `sh`, `cmd`, `node`, `gh`, `powershell`, `pwsh`, `.exe` 포함)이면 basetemp 판정 전체가 사라진다. 같은 원인으로 `--basetemp=C:/other/git/.claude/hooks`는 DENY로 남는다(값 끝이 실행 파일명이 아니므로).
- F2 (재현됨): `python -m pytest --basetemp="C:/some path/.claude/hooks"` → ASK `basetemp`. 정규화가 따옴표를 지운 뒤 `_basetemp_values()`가 공백에서 끊어 `c:/some`만 보호 경로 검사에 쓴다. 원문은 따옴표가 있어 ASK가 되지만, 보호 경로인데도 DENY가 아니다.
- 3a (재현됨): `--basetemp=C:/MoneyLab-x/.claude` → ASK, `--basetemp=C:/MoneyLab-x` → ASK. 보호 경로의 상위 폴더를 basetemp로 주면 pytest가 그 폴더를 통째로 지우므로 보호 경로도 함께 지워진다. ERRATA-001 R3 (a)는 같은 경로만 DENY한다.
- 3b (재현됨): N1 밖 `--basetemp=C:\mltmp\pytest-bt\x` → PASS. `plain_text()`가 `\`를 `/`로 바꿔 R1 허용이 되지만, Bash는 따옴표 없는 `\`를 escape로 읽어 pytest에 `C:mltmppytest-btx`(드라이브 상대 경로)가 넘어간다. 참고로 허용 루트 밖 역슬래시(`C:\other\bt`)는 이미 ASK다.
- 3c (현재 해당 없음, 예방): 허용 루트 아래에 junction·symlink가 있으면 pytest의 basetemp 삭제가 그 너머로 갈 수 있다(WO 55행: junction 너머 삭제 여부 미확인). 2026-12-19 `C:/mltmp/pytest-bt` 전체(16649개 폴더)와 `C:/mltmp/pytest-bt`·`C:/mltmp` 자체를 링크를 따라가지 않고 조사한 결과 reparse point 0건, 접근 거부 0건이었다(CLAUDE_REPORTED).
- 대조: `--basetemp=C:/mltmp/pytest-bt/x/git` → PASS. 허용 값이므로 결과는 맞지만, F1 때문에 basetemp 판정을 거치지 않고 나온 PASS다.

## REPLACEMENT_CONTRACT

REPLACEMENT_CONTRACT:
- DESIGN_CONTRACT.R1: 허용 basetemp(공통 판정 함수 하나로 둔다): plain_text 기준 값이 `c:/mltmp/pytest-bt/<성분>(/<성분>)*`(끝 `/` 하나 허용) 형태이고, 각 성분이 `[a-z0-9._-]+`이며, 어떤 성분도 `.`, `..`, `.claude`, `.git`, `.venv`가 아니고, `_protected_word`에 해당하지 않을 때만 허용한다. `c:/mltmp/pytest-bt` 자체, `c:/mltmp`와 그 바로 아래의 다른 폴더, 상대 경로, 다른 드라이브, `/c/mltmp/…` 형태, 따옴표·변수·glob을 포함한 값은 허용하지 않는다. 원문 값에 `\`가 하나라도 있으면 허용하지 않는다(N1 안팎 같음. `plain_text()`의 `\`→`/` 변환 결과로 허용 여부를 정하지 않는다).
- DESIGN_CONTRACT.R3: basetemp 값 판정(D2). 명령에 `--basetemp=<값>` 또는 `--basetemp <값>`이 있으면 각 값을 다음 순서로 판정한다. 값 V는 R6(실행 파일명 정규화 전 추출)과 R7(따옴표 값은 짝 따옴표까지 한 값)로 추출하고, 따옴표·이스케이프를 제거한 형태로 판정한다. (a) V가 아래 (a1)·(a2) 중 하나에 해당하면 DENY `protected-path`로 판정한다. 이 판정은 기존 DENY_RULES 뒤, ASK_RULES 앞에서, 기존 protected-path DENY와 같은 단계에서 한다.
  (a1) V가 `_protected_word`에 해당한다(같은 경로이거나 그 아래).
  (a2) V가 보호 경로의 상위 폴더다. 다음 중 하나면 해당한다.
    - (a2-i) 이름 판정: V가 `PROTECTED`·`_protected_word`가 쓰는 보호 경로 각각의 앞부분 성분열(예: `.claude`, `.claude/hooks`, `docs`, `docs/tasks`, `docs/tasks/<ID>`, `configs`, `data`, `data/raw`, `.github` 등 실제 패턴에서 도출)로 끝난다. 파일 시스템을 보지 않는다.
    - (a2-ii) worktree 판정: `V/.git` 또는 `V/<직속 하위 폴더>/.git`이 파일이나 폴더로 있다. 또는 V(정규화한 절대 경로)가 guard ROOT(`decide()`에 넘긴 root)와 같거나 그 상위다. 존재 확인은 읽기 전용이고 링크를 따라가지 않는다(`os.lstat` 등). 하위 프로세스(`git worktree list` 등)는 쓰지 않는다. V 아래 두 단계 이상은 보지 않는다.
    - 판정 불가(상대 경로를 절대 경로로 확정할 수 없음 등)나 OSError(접근 거부 등)는 (a2)로 DENY하지 않고 (b)로 ASK다. 존재하지 않는 경로는 (a2-ii)에 해당하지 않는다.
    - 근거(패턴 목록에서 성분열을 도출한 방법, `.git` 확인 범위)를 코드 주석과 보고에 남긴다.
  (b) (a)에 해당하지 않고 값이 R1 허용이 아니면 ASK `basetemp`로 판정한다. 이 판정은 기존 ASK_RULES 목록 안에서 한다. 원문에서 값을 확정할 수 없는 형태(따옴표 안 공백, 짝 없는 따옴표, 변수, 치환, 원문과 추출 결과의 옵션 개수 불일치)는 (a)에 해당하지 않으면 ASK `basetemp`다. 기존 DENY는 줄이지 않는다.
- DESIGN_CONTRACT.R6 basetemp 추출 순서(F1): basetemp 옵션과 값의 추출은 `short_executables()`와 git 옵션 접기 전에 한 결과로 한다. 방법은 둘 중 하나다. (i) `plain_text()`만 적용한 문자열에서 추출한다. (ii) `normalize()`가 옵션 인자(`--basetemp=…` 토큰과 `--basetemp` 다음 단어)를 바꾸지 않게 한다. 어느 쪽이든 원문에 `--basetemp`가 있는데 추출 결과가 없거나 개수가 다르면 ASK `basetemp`다. (ii)를 고르면 다른 규칙의 판정 변화가 없음을 T-9로 보인다.
- DESIGN_CONTRACT.R7 따옴표 값(F2): 원문에서 `--basetemp=` 바로 뒤 또는 `--basetemp` 다음 단어가 따옴표(`"…"`, `'…'`)로 시작하면 짝이 되는 따옴표까지를 한 값으로 읽고, 따옴표를 뗀 전체 값으로 R3 (a1)·(a2)를 판정한다. 따옴표가 짝이 없거나 값 안에 변수·치환(`$`, `` ` ``)이 있으면 R3 (a)에 해당하지 않는 한 ASK `basetemp`다. 따옴표 값은 R1 허용이 아니다(기존과 같음).
- DESIGN_CONTRACT.R8 reparse point(3c): R1 허용 값이라도 그 경로 또는 `c:/mltmp/pytest-bt`부터 그 경로까지의 상위 경로 중 존재하는 성분이 reparse point(junction, symlink 등)이면 ASK `basetemp`다. 존재하지 않는 성분은 검사하지 않는다. 검사 중 OSError(접근 거부 등)는 ASK다. 구현(예: 성분별 `os.lstat`의 `FILE_ATTRIBUTE_REPARSE_POINT`·`os.path.isjunction`, 또는 realpath 비교)은 Codex가 정하고 선택 근거를 남긴다. 허용 루트 상수는 시험에서 바꿀 수 있게 모듈 상수로 둔다. 판정은 파일을 쓰거나 링크를 따라 내려가지 않는다. N1 판정(R2)에도 같은 검사를 적용한다.
- TEST_GATES.T-7: (필수, D2) N1 밖 basetemp:
  - `python -m pytest --basetemp=C:/MoneyLab-x tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp C:/MoneyLab-x tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=.claude tests/test_foo.py` → PATH_DENY (R3 (a2-i). ERRATA-001에서는 ASK `basetemp`)
  - `python -m pytest --basetemp=C:/mltmp/guard-pathtoken-01-e2e tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/pytest-bt tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=$X tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/bt tests/test_foo.py` → `basetemp` 규칙에 걸리지 않음(기존 판정과 같음)
  - `python -m pytest --basetemp=C:/MoneyLab-x/.claude/hooks tests/test_foo.py` → PATH_DENY (R3 (a))
  - `python -m pytest --basetemp "C:/MoneyLab-x/.claude/hooks" tests/test_foo.py` → PATH_DENY (R3 (a))
  - `python -m pytest --basetemp=C:/MoneyLab-x/docs/tasks/T/WORK_ORDER.md tests/test_foo.py` → PATH_DENY (R3 (a))
  - `python -m pytest --basetemp=C:/MoneyLab-x/.claude tests/test_foo.py` → PATH_DENY (R3 (a2-i). ERRATA-001에서는 ASK `basetemp`)
  - `C:/MoneyLab-x` 두 행은 존재하지 않는 경로이므로 (a2-ii)에 해당하지 않아 ASK를 유지한다(E2). Codex가 (a2) 구현 뒤 이 기대값이 바뀌면 STOP하고 보고한다.
- TEST_GATES.T-10 (R6, F1) → ASK `basetemp`: `python -m pytest --basetemp=C:/other/git`, `--basetemp=C:/other/python`, `--basetemp=C:/other/python3.14`, `--basetemp=C:/other/gh.exe`, `--basetemp C:/other/git`. → PATH_DENY: 보호 경로 아래에서 실행 파일명으로 끝나는 값 `--basetemp=C:/MoneyLab-x/.claude/hooks/git`. → PASSED(basetemp 규칙 통과): `--basetemp=C:/mltmp/pytest-bt/x/git`, `--basetemp=C:/mltmp/pytest-bt/x/python`.
- TEST_GATES.T-11 (R7, F2) → PATH_DENY: `--basetemp="C:/some path/.claude/hooks"`, `--basetemp 'C:/some path/.claude/hooks'`, `--basetemp="C:/some path/docs/tasks/T/WORK_ORDER.md"`, `--basetemp="C:/some path/.claude"`(a2), `--basetemp="$X/.claude/hooks"`(변수가 있어도 끝부분이 보호 경로이므로 a1). → ASK `basetemp`: `--basetemp="C:/some path/x"`, `--basetemp="C:/some path`(짝 없음), `--basetemp="$X/bt"`.
- TEST_GATES.T-12 (R3 (a2)) → PATH_DENY: `--basetemp=.claude`, `--basetemp=C:/MoneyLab-x/.claude`, `--basetemp=C:/MoneyLab-x/docs`, `--basetemp=C:/MoneyLab-x/docs/tasks`, `--basetemp=<ROOT>`(guard 시험 root), `--basetemp=<ROOT의 상위>`, tmp_path 아래 `.git` 폴더를 가진 폴더 `<W>`(ROOT 밖)에 대해 `--basetemp=<W>`와 `--basetemp=<W의 상위>`, `.git` 파일(worktree 형태)을 가진 폴더 `<W2>`에 대해 `--basetemp=<W2>`. → ASK `basetemp`: `--basetemp=C:/other/bt`, `--basetemp=C:/mltmp/pytest-bt`, `.git`이 그보다 깊이만 있는 폴더 `<W3>`(`<W3>/a/b/.git`)에 대해 `--basetemp=<W3>`, 존재하지 않는 `C:/MoneyLab-x`(E2). N1 안 같은 값(T-1·T-2 형태)은 PATH_DENY 유지.
- TEST_GATES.T-13 (R1 보강, 3b) → ASK `basetemp`: `python -m pytest --basetemp=C:\mltmp\pytest-bt\x`, `--basetemp C:\mltmp\pytest-bt\x`, `--basetemp=C:/mltmp/pytest-bt\x`. N1 형태(`cd <WT> && <PY> -m pytest --basetemp=C:\mltmp\pytest-bt\x tests/…`) → 원래 판정 유지(PATH_DENY).
- TEST_GATES.T-14 (R8, 3c, Windows 전용, 다른 OS는 skip): tmp_path 아래 가짜 허용 루트를 만들고 모듈 상수를 monkeypatch한다. 루트 아래 junction(대상은 tmp_path 안 다른 폴더) `j`를 만든 뒤 `--basetemp=<루트>/j` → ASK `basetemp`, `--basetemp=<루트>/j/x` → ASK `basetemp`, 보통 폴더 `--basetemp=<루트>/plain/x` → PASSED. N1 형태도 같은 값으로 1행씩. 시험은 실제 `C:/mltmp/pytest-bt`에 아무것도 만들지 않는다.
- DESIGN_CONTRACT.기존 시험 기대값 변경 허용 목록: 기존 시험 기대값 변경 허용 목록(F1 승인. 이 밖의 변경은 STOP):
  - `_pt_rows` `01` P1 행(`PYTHONPATH=<WT>/src`, `--basetemp=<WT>/pytest-pre`): 기대값 PASSED → PATH_DENY. 같은 시험 node에 `PYTHONPATH` 없이 `--basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/pytest-pre`를 쓴 P1′ 행을 PASSED로 추가한다.
  - `_pt_rows` `02` 옵션 순서 4행(`--basetemp=<WT>/tmp`): basetemp 값을 `C:/mltmp/pytest-bt/guard-pathtoken-02/tmp`로 바꾸고 기대값 PASSED 유지. 원래 값 형태는 T-2에서 PATH_DENY로 대조한다.
  - `_pt_rows` `02` `COLUMNS=1 MYPYPATH=… PYTHONPATH=… PYTHONDONTWRITEBYTECODE=1` 행: 기대값 PASSED → PATH_DENY(D3). `COLUMNS=1 PYTHONDONTWRITEBYTECODE=1` 형태를 PASSED로 추가한다.
  - `test_pathtoken02_t7_basetemp_decisions`의 `python -m pytest --basetemp=.claude tests/test_foo.py` 행: 기대값 ASK `basetemp` → PATH_DENY(R3 (a2-i)).
  - `test_pathtoken02_t7_basetemp_decisions`의 `python -m pytest --basetemp=C:/MoneyLab-x/.claude tests/test_foo.py` 행: 기대값 ASK `basetemp` → PATH_DENY(R3 (a2-i)).
- DECISIONS.F1: F1: DESIGN_CONTRACT의 기존 시험 기대값 변경 허용 목록 5건(Work Order의 3건과 ERRATA-002의 T-7 2건)을 승인한다.

## CONSTRAINTS

CONSTRAINTS:
- 우선순위 1–3(안전·도구, 저장소 절대 규칙, 고정·사전등록 계약)은 바꾸지 않는다.
- ALLOWED_FILES, PROTECTED_FILES는 바꾸지 않는다. ALLOWED_FILES ∩ PROTECTED_FILES = ∅ 를 유지한다.
- R2, R4, R5, T-1–T-6, T-8, T-9, REQUIRED_CI_CHECKS, D1–D4, F2는 바꾸지 않는다. ERRATA-001의 T-7 나머지 행은 유지한다.
- R8의 파일 시스템 조회는 basetemp가 있는 명령에서만 한다. 기존 wrapper timing 시험(`test_wrapper_timing_for_normal_calls`)의 기준을 넘으면 STOP하고 보고한다.
- 구현 뒤 Codex 3차 리뷰(구현하지 않은 별도 세션)를 MERGE 전에 다시 받는다(D4 연장).

## DECISIONS (사용자 결정, 2026-12-19)

- E1 (R3 (a2) worktree 판정): `git worktree list` 같은 하위 프로세스를 쓰지 않는다. V 또는 V 바로 아래 한 단계의 `.git` 파일·폴더 존재(링크를 따라가지 않음, 읽기 전용)와 guard ROOT와 같거나 그 상위인지 비교로만 판정한다. 판정 불가와 OSError는 ASK다.
- E2 (저장소 모양 경로): 존재하지 않는 저장소 모양 경로(예: `C:/MoneyLab-x`)는 ASK를 유지한다. 이름 패턴(`moneylab` 등)으로 DENY하지 않는다.
- E3 (R8 적용 범위): R8 검사는 N1(R2)에도 적용한다. `test_wrapper_timing_for_normal_calls` 기준을 넘으면 STOP하고 보고한다.
- E4: 규칙 번호 R6–R8(요청문 R5–R7)과 T-7 2행 기대값 변경은 이 초안대로 둔다.
