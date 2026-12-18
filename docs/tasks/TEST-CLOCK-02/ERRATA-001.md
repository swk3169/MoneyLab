# ERRATA: TEST-CLOCK-02 ERRATA-001

이 파일은 불변이다. 추가 변경은 다음 번호의 ERRATA로 한다.

ERRATA_SCHEMA: moneylab.errata/1
ERRATA_ID: TEST-CLOCK-02-ERRATA-001
TASK_ID: TEST-CLOCK-02
TARGET_WORK_ORDER: docs/tasks/TEST-CLOCK-02/WORK_ORDER.md @ 6ceb88de2b7373563fc2376adeca4fcfc2f6a849 (sha256 caf204db47e2bd7625232e95aa7e45689323158519c04c93e2fc09f9eaf975e7)
SUPERSEDES_ERRATA: NONE
STATUS: ACCEPTED
ACCEPTED_BY: wookyu, 2026-12-18

## CHANGED_FIELDS

CHANGED_FIELDS:
- E2E_GATES
- CLEAN_COMMIT_E2E 진입 조건(이 task 한정)

## RATIONALE

RATIONALE:
- 사실(CLAUDE_REPORTED): CLEAN_COMMIT_E2E 1회차(E2E-001)는 Work Order E2E_GATES대로 구현 커밋 f1d9e5d1ca87e0065e4eead9d84a571a35a1d6e5를 `git -c core.autocrlf=false archive`로 C:/mltmp/test-clock-02-e2e/src/에 풀었다. 세 파일 blob은 D2 after와 같았고(9ceaaabb, 3d706121, 6d4020d6), `.venv` junction과 import 경로(sys.path[0] = 추출본 src) 확인도 통과했다. 그 트리에서 T1 1회 결과는 2 failed, 20 passed, 58 errors (130.48 s, 2026-12-18T09:47:53Z–09:50:04Z)였다. test_cli_scan_fixture_offline은 PASSED였다.
- 로그: TARGET_WORKTREE의 ignored 경로 logs/test-clock-02/E2E-001/stdout.log, SHA-256 8c4c0221b4342fa18bc2fd296efc73d8a906e9dd9ba095ba8ca3ad88e3b35b28. stderr 0 B.
- 관찰: 58 errors는 모두 tests/test_econ_fwd_collection.py의 setup에서 `econ-fwd-start refused: EconFwdError: the preregistration (working file or HEAD blob) does not hash to the fixed SHA-256`으로 났다.
- 원인 추정(미검증): econ-fwd-start는 사전등록 파일을 작업 파일 또는 Git HEAD blob 기준으로 대조한다. `git archive` 추출본에는 `.git`이 없어 HEAD blob을 얻을 수 없다. 같은 세 blob으로 TARGET_WORKTREE에서 돌린 T1은 80 passed였으므로 구현 커밋의 결함이 아니라 추출 방식의 문제로 본다. 2 failed(test_paths_injected_fixture_needs_out_and_raw_root, test_output_policy_reserve_command_stays_on_one_line)도 같은 원인으로 추정하며 개별 확인은 하지 않았다.
- 결정: 추출 방식을 `.git`과 HEAD가 있는 별도 로컬 clone으로 바꾼다. LF 바이트 유지와 원 저장소 worktree 목록 불변은 그대로 지킨다.
- 구현 커밋 뒤에 이 ERRATA의 Ce가 오므로 README §3 CLEAN_COMMIT_E2E 진입 조건 "HEAD = 구현 커밋"을 이 task에서는 아래 REPLACEMENT_CONTRACT의 진입 조건으로 읽는다. E2E 대상은 계속 구현 커밋이다.

## REPLACEMENT_CONTRACT

REPLACEMENT_CONTRACT:
- CLEAN_COMMIT_E2E 진입 조건: TARGET_WORKTREE HEAD = 이 ERRATA의 Ce 커밋, Ce의 parent = f1d9e5d1ca87e0065e4eead9d84a571a35a1d6e5, Ce의 변경 파일 = docs/tasks/TEST-CLOCK-02/ERRATA-001.md 1개(A), worktree clean. 하나라도 다르면 STOP.
- E2E_GATES:
  - 추출: `git clone --no-hardlinks -c core.autocrlf=false C:/MoneyLab-test-clock-02 C:/mltmp/test-clock-02-e2e/clone` 1회, 이어서 `git -C C:/mltmp/test-clock-02-e2e/clone checkout --detach f1d9e5d1ca87e0065e4eead9d84a571a35a1d6e5` 1회. clone의 HEAD가 f1d9e5d1ca87e0065e4eead9d84a571a35a1d6e5이고 clone의 tracked 변경이 0인지 확인한다. 아니면 STOP.
  - 바이트 대조: clone의 src/moneylab/cli.py, tests/test_redaction_and_cli.py, tests/test_econ_fwd_collection.py에 `git hash-object --no-filters`를 적용한 값이 DESIGN_CONTRACT.D2 after(9ceaaabbf4d35da7fd2d46470f5655a7f273336a, 3d706121d82126be1b73339292500b590c50bc7b, 6d4020d6b12c772034913c6ad3572cd19554246e)와 같아야 한다. 아니면 STOP.
  - venv: PowerShell `New-Item -ItemType Junction -Path C:/mltmp/test-clock-02-e2e/clone/.venv -Target C:/MoneyLab-test-clock-02/.venv`로 junction 1개를 만든다. cmd mklink는 쓰지 않는다.
  - import 확인: junction의 Python으로 `moneylab.__file__`와 `sys.path[0]`이 C:/mltmp/test-clock-02-e2e/clone/src를 가리키는지 확인한다. 아니면 STOP.
  - 시험: clone에서 T1과 같은 표적 시험 1회. failed 0, error 0. test_cli_scan_fixture_offline과 test_output_policy_reserve_command_stays_on_one_line은 PASSED.
  - 로그: TARGET_WORKTREE의 ignored 경로 logs/test-clock-02/E2E-002/에만 쓴다.
  - 보존: C:/mltmp/test-clock-02-e2e/src/(E2E-001 추출본과 junction)와 logs/test-clock-02/E2E-001/은 지우거나 덮어쓰지 않는다.

## CONSTRAINTS

CONSTRAINTS:
- 우선순위 1-3(안전·도구, 저장소 절대 규칙, 고정·사전등록 계약)은 바꾸지 않는다.
- ALLOWED_FILES ∩ PROTECTED_FILES = ∅ 를 유지한다. 이 ERRATA는 ALLOWED_FILES와 PROTECTED_FILES를 바꾸지 않는다.
- 구현 커밋 f1d9e5d1ca87e0065e4eead9d84a571a35a1d6e5와 TEST_GATES는 바꾸지 않는다.
