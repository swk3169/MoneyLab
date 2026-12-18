# ERRATA-001: GUARD-PATHTOKEN-01 — 날짜 의존 기존 실패 test_cli_scan_fixture_offline의 분류

STATUS: ACCEPTED
TASK_ID: GUARD-PATHTOKEN-01
ERRATA_ID: ERRATA-001
APPLIES_TO: docs/tasks/GUARD-PATHTOKEN-01/WORK_ORDER.md (C1 92b226956f204fc3fc3fafb407e97720590d5f74, sha256 b07376329ee7a950093e9de93ffb759fe33ec9268773f9289e1d6c997ed0b3d7)

이 파일은 불변이다. 발행(Ce) 후 수정하지 않는다. Work Order와 충돌하면 이 ERRATA가 앞선다. 바꾸지 않은 조항은 그대로 유효하다.
이 ERRATA는 ALLOWED_FILES, PROTECTED_FILES, REQUIRED_CI_CHECKS, CI 요구 수준, 검사 횟수 후보, 예산을 바꾸지 않는다.

## 사건 기록(보존)
- guard-pathtoken-01 작업 위치에서 tests/test_redaction_and_cli.py::test_cli_scan_fixture_offline이 실패했다
  (2026-12-17 파일별 측정 1회, 2026-12-18 -x -vv 단독 1회). 실패 assert는 36행
  `"500001" in out and "0.620" in out and "$210.35K" in out`이다.
- 원인(정적 판단): fixture tests/fixtures/gamma_markets_sample.json의 시장 500001은 endDate 2026-12-10T00:00:00Z이고,
  이 테스트는 scanner 시계를 고정하지 않는다. 실행 시각이 그 뒤이면 500001이 후보에서 빠진다.
- 시험 파일 blob 21b1ffd5…와 fixture blob 5322b6d6…는 CANONICAL_BASE dce0b864…와 C1에서 같다. guard.py·시험 T·문서 D와 무관하다.
- 시계 고정 수정은 7be8f4c(codex/guard-sanitizer-arg-01)에만 있고, CANONICAL_BASE·origin/main에는 없다. 7be8f4c는 guard 변경과 섞여 있어 이 task에 들여오지 않는다.
- FULL-001(전체 시험)은 2700 s 한도에서 종료 코드 124로 끝났고, 이 테스트에 도달하지 못했다. 기존 STOP과 결과는 소급해 바꾸지 않는다.

## E1 기존 날짜 실패의 분류 (STOP_CONDITIONS "시험 실패"와 §7 "실패하면 STOP"에 대한 한정 예외)
- 대상은 node id tests/test_redaction_and_cli.py::test_cli_scan_fixture_offline 하나다.
- 아래 조건을 모두 만족할 때만 이 실패를 BASE_DATE_FAILURE로 분류하고, 이 task의 로컬 시험 gate(표적 회귀, 전체 시험, CLEAN_COMMIT_E2E)에서 STOP 사유로 보지 않는다.
  1. 실행 시각(UTC)이 2026-12-10T00:00:00Z 이후다.
  2. 실행한 작업 위치의 두 파일 blob이 21b1ffd599c4e31229d4decfb43628b0ed11759c, 5322b6d6f6364cdeb5710146ab045aac57379cc8과 같다.
  3. 실패가 36행 assert 하나이고, 출력에 500001이 없으며, cli 종료 코드는 EXIT_OK다.
  4. 같은 실행의 나머지 결과에 다른 failed·error가 없고, skip·xfail은 §6.2 기대 목록과 같다.
- 하나라도 다르면 기존 규칙대로 STOP한다. 보고에는 이 실패를 통과로 쓰지 않고 BASE_DATE_FAILURE로 따로 적는다.
- 이 시험 파일과 fixture는 고치지 않는다(ALLOWED_FILES 밖). pytest -k·--deselect·skip 추가로 제외하지 않는다.

## E2 적용하지 않는 범위
- PR_CI: REQUIRED_CI_CHECKS(pytest, windows-latest)의 실패는 E1로 허용하지 않는다. 이 실패로 CI가 실패하면 기존 규칙대로 STOP한다.
  해소는 시계 고정 수정을 main에 넣는 별도 task와, 그 뒤의 기준 갱신 절차로만 한다. 이 ERRATA는 그 task를 승인하지 않는다.
- §6.3 T-A의 P1 행은 명령 문자열에 대한 guard 판정만 대조한다. 이 테스트의 실행 결과와 무관하므로 바꾸지 않는다.

## E3 hunk 수 정정 (선택 항목, 사용자가 넣을지 결정)
- §0 58행과 §1.1 제목의 "새 B0→활성 작업 파일 hunk 6개"를, 2026-12-18 `git diff --full-index dce0b864 -- .claude/hooks/guard.py`(precheck 작업 파일) 기준 hunk 5개(§1.1 항목 1–5와 일치)로 정정한다.
  내용과 blob 식별값(64730e02… → 1129f68d…)은 바뀌지 않는다.
