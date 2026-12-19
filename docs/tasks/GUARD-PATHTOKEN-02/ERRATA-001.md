# ERRATA: GUARD-PATHTOKEN-02 ERRATA-001

이 파일은 불변이다. 추가 변경은 다음 번호의 ERRATA로 한다.

ERRATA_SCHEMA: moneylab.errata/1
ERRATA_ID: GUARD-PATHTOKEN-02-ERRATA-001
TASK_ID: GUARD-PATHTOKEN-02
TARGET_WORK_ORDER: docs/tasks/GUARD-PATHTOKEN-02/WORK_ORDER.md @ 9b460fe8cf82bb19387459894186b29ef63883b6 (sha256 edd1715e57de02ba8e9d61c5c56899b99755e8a4ff8888e78e81aa9eff642228)
SUPERSEDES_ERRATA: NONE
STATUS: ACCEPTED
ACCEPTED_BY: wookyu, 2026-12-18

## CHANGED_FIELDS

CHANGED_FIELDS:
- DESIGN_CONTRACT.R3
- TEST_GATES.T-7

## RATIONALE

RATIONALE: Work Order의 R3는 비허용 basetemp를 기존 DENY보다 뒤에서 ASK로 판정하라고 정했다. 그런데 T-7 마지막 행 `python -m pytest --basetemp=C:/MoneyLab-x/.claude/hooks tests/test_foo.py`는 PATH_DENY를 기대한다. 기존 `protected-path` DENY는 보호 경로와 함께 MUTATE 단어나 리디렉션이 있을 때만 나오는데(guard.py blob a74b62bf 582–583행), 이 입력에는 MUTATE 단어가 없다. 그래서 R3대로 구현하면 ASK가 되어 T-7과 모순된다(Codex IMPLEMENTATION STOP, Claude 정적 재확인). basetemp 값은 pytest가 삭제하는 경로이므로, 값 자체가 보호 경로에 해당하면 MUTATE 단어가 없어도 DENY로 판정한다. 보호 경로의 정의는 기존 `PROTECTED`(294–298행)와 `_protected_word`(494–498행)를 그대로 쓴다. 다른 R·T 항목과의 충돌은 정적 대조에서 발견되지 않았다.

## REPLACEMENT_CONTRACT

REPLACEMENT_CONTRACT:
- DESIGN_CONTRACT.R3: basetemp 값 판정(D2). 명령에 `--basetemp=<값>` 또는 `--basetemp <값>`이 있으면 각 값을 다음 순서로 판정한다. (a) normalize한 명령에서 그 옵션 바로 뒤 값(따옴표·이스케이프를 제거한 형태)이 `_protected_word`에 해당하면 DENY `protected-path`로 판정한다. 이 판정은 기존 DENY_RULES 뒤, ASK_RULES 앞에서, 기존 protected-path DENY와 같은 단계에서 한다. (b) (a)에 해당하지 않고 값이 R1 허용이 아니면 ASK `basetemp`로 판정한다. 이 판정은 기존 ASK_RULES 목록 안에서 한다. 원문에서 값을 확정할 수 없는 형태(따옴표 안 공백, 변수, 치환, 원문과 normalize 결과의 옵션 개수 불일치)는 (a)에 해당하지 않으면 ASK `basetemp`다. 기존 DENY는 줄이지 않는다.
- TEST_GATES.T-7: (필수, D2) N1 밖 basetemp:
  - `python -m pytest --basetemp=C:/MoneyLab-x tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp C:/MoneyLab-x tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=.claude tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/guard-pathtoken-01-e2e tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/pytest-bt tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=$X tests/test_foo.py` → ASK `basetemp`
  - `python -m pytest --basetemp=C:/mltmp/pytest-bt/guard-pathtoken-02/bt tests/test_foo.py` → `basetemp` 규칙에 걸리지 않음(기존 판정과 같음)
  - `python -m pytest --basetemp=C:/MoneyLab-x/.claude/hooks tests/test_foo.py` → PATH_DENY (R3 (a))
  - `python -m pytest --basetemp "C:/MoneyLab-x/.claude/hooks" tests/test_foo.py` → PATH_DENY (R3 (a))
  - `python -m pytest --basetemp=C:/MoneyLab-x/docs/tasks/T/WORK_ORDER.md tests/test_foo.py` → PATH_DENY (R3 (a))
  - `python -m pytest --basetemp=C:/MoneyLab-x/.claude tests/test_foo.py` → ASK `basetemp` (`.claude` 자체는 보호 경로가 아님. 상위 폴더는 (b)로 ASK)

## CONSTRAINTS

CONSTRAINTS:
- 우선순위 1-3(안전·도구, 저장소 절대 규칙, 고정·사전등록 계약)은 바꾸지 않는다.
- ALLOWED_FILES ∩ PROTECTED_FILES = ∅ 를 유지한다.
- ALLOWED_FILES, PROTECTED_FILES, R1, R2, R4, R5, T-1–T-6, T-8, T-9, F1 허용 목록, REQUIRED_CI_CHECKS, D1–D4는 바꾸지 않는다.
