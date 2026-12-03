# ERRATA-001: ECON-FWD-M20-IMPL — D12 출력 금지 범위, CONSTANTS의 NOT_EVIDENCE, collect-status 모양, 파일 범위와 감사 기준, 위생 시험 예외, 캐시 경로, 대기 방식, 잔여물 보존, 예산, Ce gate, 재개, identity 형식

STATUS: PROPOSED
TASK_ID: ECON-FWD-M20-IMPL
ERRATA_ID: ERRATA-001
APPLIES_TO: docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md (C1 e72d5f68859a8d2d3fcf5dd3e655d601593df55a, parent 6f5cb16351f7cef6e8dc559ea080ddc5897c9bac, sha256 6e4f6c95c88a459cfaa2e3e4fd4d192a36b0fb561773d79726c5256a44ac646d)

이 파일은 불변이다. 발행(Ce) 후 수정하지 않는다. Work Order와 충돌하면 이 ERRATA가 앞선다. 바꾸지 않은 조항은 그대로 유효하다.
이 ERRATA는 사전등록, 공용 엔진, 03 코드, GOLDEN, D15 스키마, IDENTITY_ABS_TOL과 계산 기준을 바꾸지 않는다. 구현과 D15의 불일치 S1–S8은 계약 변경이 아니라 구현 결함이며, 계약대로 고친다.

## 사건 기록(보존)
- IMPLEMENTATION K3(1 failed, 3380 passed)에서 tests/test_repo_hygiene.py::test_no_secrets_or_personal_data_in_addable_files가 실패했다. 원인은 이 Work Order 31행 TASK_TEMP_ROOT 줄과 docs/tasks/ECON-FWD-M20/WORK_ORDER.md 30행 PREREGISTRATION_SOURCE_FILE 줄의 "user home path" 판정이다. 두 줄은 C1(e72d5f6)과 5cd9f09의 blob에 이미 있었다. C1 시점의 전체 시험 결과는 없다.
- K3 이후 TARGET에서 F0에 없던 ignored 항목 5개가 관측됐다(E8). 생성 원인은 미확인이다.
- 절차 이탈 기록: cd 연결 1회, 보호 경로 조회 묶음 1회(DENY), TASK_TEMP_ROOT mkdir 1회, git 잘못된 옵션 2회(exit 129), 범위 밖 행이 나온 grep 2회, 합성 라벨이 섞인 도구 출력 1회(보고에 미인용), 예외 줄 해시 계산용 python -I -B 1회(읽기 전용).
- 기존 STOP과 IMPLEMENTATION 결과(NO)는 소급해 바꾸지 않는다.

## E1 D12 출력 금지 범위 (Work Order 350행 둘째 문장을 대체)
- result.json의 모든 키와 모든 문자열 값에서, 대소문자를 무시한 부분 문자열 "b1"과 "flag"가 나오면 위반이다("B1", "SCREEN_FLAG" 포함).
- 예외는 다음 다섯 JSON 경로의 값뿐이다. 그 값이 정규식 ^[0-9a-f]{64}$와 일치할 때만, 값 안의 "b1"을 분석 지표로 보지 않는다.
  - $.constants_sha256
  - $.start.sha256
  - $.prepare.manifest_sha256
  - $.settings.sha256_raw_bytes
  - $.settings.sha256_lf_normalized
- 앞의 세 경로는 D15 414행이 이름으로 정한 SHA-256 필드다. 뒤의 두 경로는 D15의 settings: object(settings_hashes)가 backtest.settings.settings_hashes에 위임한 키다. 시험은 settings_hashes가 돌려주는 키 집합이 {path, file_name, normalization, sha256_lf_normalized, sha256_raw_bytes}임을 고정한다. 다르면 STOP한다.
- 예외 경로의 값이 64자 소문자 hex가 아니면 위반이다. 키 이름과 그 밖의 모든 경로($.settings.path, $.settings.file_name, $.settings.normalization 포함)에는 예외가 없다.
- 해시를 바꾸거나, 다시 인코딩하거나, 생략하거나, 다른 경로로 옮겨서 검사를 피하지 않는다. 위반은 StopCalculation(where "result")이다.
- 호출 금지(B1, benchmarks.compare, benchmarks.alignment, econ_screen.describe, econ_screen.screen_flags)는 그대로다.
- 시험(test_tb2_*, test_schema_*):
  - 예외 경로의 "b1"이 든 64자 hex 값은 통과한다.
  - 같은 값을 예외 밖 경로에 두면 위반이다.
  - 예외 경로의 값이 hex가 아니거나 "flag"를 담으면 위반이다.
  - 키 "b1_x"와 문자열 값 "SCREEN_FLAG"는 위반이다.

## E2 CONSTANTS의 NOT_EVIDENCE (D1 183행에 추가)
- CONSTANTS에 키 "NOT_EVIDENCE"를 두고, 값은 domain.bars.NOT_EVIDENCE의 문자열 값으로 직렬화한다. CONSTANTS의 키 수는 42다.
- constants_sha256은 계산값이다. 구현 뒤 test_constants_match_contract로 다시 계산해 보고한다. 이전 값의 유지를 요구하지 않는다.

## E3 collect-status 출력 모양 (D15 405행을 명확화)
- collect-status 출력: {"per_interval": {"day": X, "hour": X}, "overall": str, "cap_exceeded_observed": bool, "mismatch_dirs": [dir_name]}
  - X = {reservations: int, calls_min: int, calls_max: int, attempts: [{attempt_no, state, observed_state, ruled, call_class}], conflicts: [attempt_no], fixed: bool, status: str}
- prepare quality.json의 collection은 다른 스키마다: {"overall": str, "per_interval": {"day": X, "hour": X}}. cap_exceeded_observed와 mismatch_dirs를 넣지 않는다.

## E4 파일 범위와 감사 기준 (ALLOWED_FILES, PROTECTED_FILES, FILE_COUNT_RULE, AUDIT_CHECKS)
- ALLOWED_FILES는 정확히 6개다:
  - A src/moneylab/backtest/econ_fwd.py
  - A src/moneylab/providers/upbit/fwd_pulls.py
  - M src/moneylab/cli.py (CLI_EDIT_EXCEPTION 그대로)
  - A tests/test_econ_fwd.py
  - A tests/test_econ_fwd_collection.py
  - M tests/test_repo_hygiene.py (E5의 최소 수정만)
- tests/test_repo_hygiene.py는 PROTECTED_FILES의 tests/**에서 빠진다. 그 밖의 보호는 그대로이며 ALLOWED_FILES ∩ PROTECTED_FILES = ∅이다.
- FILE_COUNT_RULE의 숫자를 5에서 6으로 바꾼다. 대상은 COMMIT(Ci)의 git add 경로 수, K5 대상 수, 구현 변경 집합 크기, 보고 파일 목록이다.
- docs/tasks/ECON-FWD-M20-IMPL/ERRATA-001.md는 구현 파일이 아니라 계약 기록이며 PROTECTED다. Ce에서만 만들어진다.
- 커밋별 기준:
  - C1 = e72d5f6. parent 6f5cb16. 변경은 docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md 1개(A).
  - Ce. parent = C1. git diff --name-status C1 Ce = "A docs/tasks/ECON-FWD-M20-IMPL/ERRATA-001.md" 정확히 1줄. 그 blob의 sha256·바이트·LF = 수락 승인값. 이번에 승인되는 ERRATA-001.md 추가를 제외한 기존 PROTECTED 파일의 C1 대비 변경은 0이다(WORK_ORDER.md 포함).
  - Ci. parent = Ce. git diff --name-status Ce Ci = 위 ALLOWED_FILES 6줄(A 4, M 2). Ce 대비 PROTECTED diff 0(ERRATA-001.md와 WORK_ORDER.md 포함).
- PRECOMMIT_AUDIT A1: HEAD = Ce. 작업 트리 변경 집합 = ALLOWED_FILES 6개. 예상 밖 untracked 0. ignored 비교는 F0 + E8. ERRATA-001.md는 Ce에 커밋된 상태로 확인하며, 작업 트리 변경 집합에 나오지 않는 것이 정상이다.
- A2: cli.py는 기존 조건 그대로다.
- A3:
  - "기존 시험 파일 변경 0"의 예외는 tests/test_repo_hygiene.py의 E5 범위 수정뿐이다.
  - 수집 기준선은 IMPLEMENTATION 진입 때 실행한 K4 1회의 결과 3355다. 이 K4는 다시 실행하지 않고 그 결과를 재사용한다. Ce는 시험을 추가하지 않으므로 기준선은 바뀌지 않는다.
  - 최종 수집은 기존 BUDGET 495행이 PRECOMMIT_AUDIT에 허용한 K4 1회(E6의 명령 형식)로 한다. 그 밖의 수집 실행은 없다.
  - 판정: 그 PRECOMMIT_AUDIT K4 1회의 수집 수 ≥ 3355 + 새 시험 수. 새 시험 수는 같은 수집 결과에서 센, tests/test_econ_fwd.py와 tests/test_econ_fwd_collection.py의 수집 항목 수에 tests/test_repo_hygiene.py에서 늘어난 수집 항목 수(E5의 추가 시험)를 더한 값이다. 기준선 3355 수집에는 새 시험이 없어야 정상이며, 기준선 결과에 새 시험을 요구하지 않는다.
  - 새 파일과 수정분에 skip, skipif, xfail, pytest.skip(, pytest.xfail(이 없어야 한다.
- PR 감사 범위: ALLOWED_FILES 6개 ∪ docs/tasks/ECON-FWD-M20-IMPL/**(WORK_ORDER.md, ERRATA-001.md). ERRATA-001.md는 예상 파일이다.

## E5 위생 시험 예외 (tests/test_repo_hygiene.py)
- 운영 예외 목록은 APPROVED_LINE_EXCEPTIONS 정확히 2개다. 각 항목은 (repo 상대 경로, 줄 접두사, 줄 바이트 sha256, 판정 이름)이다. 줄 바이트는 파일을 b"\n"으로 나눈 한 줄이며 개행은 넣지 않는다.
  - ("docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md", "TASK_TEMP_ROOT: ", "48ef8eadec1559807e2de9632233c6605a9a107e59e97e50fdd0bcbeac5e428e", "user home path")
  - ("docs/tasks/ECON-FWD-M20/WORK_ORDER.md", "PREREGISTRATION_SOURCE_FILE: ", "a8d381d00829133392b6e2f1c3e589962e938bcf9301f337ba74e245d3cc4b76", "user home path")
- 허용하는 최소 수정:
  - (a) 모듈 수준에 운영 예외 목록 상수 1개와 예외 판정 helper 함수를 새로 추가한다. helper는 판정할 경로·텍스트와 예외 목록을 인자로 명시적으로 받는다. 기본값이나 전역 조회로 예외 목록을 바꿀 수 없다.
  - (b) test_no_secrets_or_personal_data_in_addable_files 안에서 found를 계산하는 줄 하나만, APPROVED_LINE_EXCEPTIONS를 명시적으로 넘기는 helper 호출로 바꾼다.
  - (c) E5의 단위 시험 함수들을 새로 추가한다.
  - 그 밖의 기존 줄(SECRET_PATTERNS, SCAN_EXCLUDE, secret_hits, addable_files, MAX_TRACKED_BYTES, 다른 시험 함수, 그 함수의 나머지 줄)은 바이트 불변이다. 확인은 git diff -U0 -- tests/test_repo_hygiene.py의 삭제 줄이 (b)의 한 줄뿐인 것이다.
- 금지:
  - 기존 검사 함수의 재정의, 가림(shadowing), 래핑 교체
  - monkeypatch나 fixture로 판정을 끄는 것
  - SCAN_EXCLUDE 확대, 파일 전체 제외
  - SECRET_PATTERNS 변경
  - 운영 예외 목록(APPROVED_LINE_EXCEPTIONS)의 파일·필드·해시 추가나 변경
- helper 판정:
  - 전달받은 예외 목록에 있는 파일에서만, 접두사로 시작하고 줄 해시가 일치하는 줄에서 "user home path" 판정 하나를 뺀다.
  - 그 줄에도 다른 8개 판정을 적용한다.
  - 파일의 나머지 줄과 목록 밖의 모든 파일은 기존 secret_hits로 판정한다.
  - 전달받은 예외 목록의 각 파일에서 일치하는 줄이 정확히 1개가 아니면 실패한다.
- 단위 시험:
  - 실행 중에 합성한 줄(가짜 드라이브·가짜 사용자 이름으로 만든 경로)과, 그 합성 줄에서 계산한 시험용 해시로 만든 시험용 예외 목록을 helper에 명시적으로 넘긴다.
  - 실제 개인정보 줄을 쓰거나, 운영 예외 해시의 역상을 만들거나 추정하려고 하지 않는다.
  - 확인할 경우: (1) 일치 줄은 통과한다. (2) 값을 1바이트 바꾸면 실패한다. (3) 같은 줄 값을 다른 필드 접두사로 쓰면 실패한다. (4) 예외 줄이 2번이면 실패한다. (5) 예외 줄에 다른 비밀정보 패턴(예: 합성 aws 키 형식)을 덧붙이면 그 판정으로 실패한다. (6) 예외 목록 밖 파일의 같은 줄은 실패한다. (7) 예외 줄이 없어도 실패한다.
  - 운영 예외 목록이 정확히 위 2개 항목인지(개수, 경로, 접두사, 해시, 판정 이름)를 별도 단위 시험으로 고정한다.
- 실제 저장소 전체 검사는 기존 test_no_secrets_or_personal_data_in_addable_files가 고정된 운영 예외 목록만으로 수행하며, 단위 시험과 별도로 통과해야 한다.
- 이 ERRATA와 보고에는 사용자 경로 원문을 쓰지 않는다.

## E6 캐시 경로 (TASK_TEMP_ROOT 31행, CHECK_COMMANDS)
- TASK_TEMP_ROOT 하위 허용 경로를 pytest-basetemp/, mypy-cache/, pycache/로 한다.
- K1–K4와 K6은 기존 명령의 -B와 다른 인자를 그대로 두고, 같은 한 줄 명령 앞에 환경 지정 PYTHONPYCACHEPREFIX=<TMP>/pycache를 붙인다. 독립 호출, 체인·파이프·리다이렉션·스크립트 없음은 그대로다.
- K1 대상에 <T>/tests/test_repo_hygiene.py를 더한다(K1+K2 합계에 포함).
- K5 대상은 E4의 6개 파일이다.
- 저장소 안에 새 캐시가 생기지 않는다는 효과는 실행 후 P2로 확인할 사항이다. 이 ERRATA는 그 효과와 기존 잔여물의 원인을 단정하지 않는다.

## E7 대기 방식
- 예약 깨우기 도구(ScheduleWakeup, CronCreate 등)를 쓰지 않는다. 긴 실행은 백그라운드 완료 통지로만 기다린다(TIMING 488행). sleep과 polling을 쓰지 않는다.

## E8 잔여물 보존 예외 (PRESERVATION_CHECK P2. F0는 바꾸지 않는다)
- F0는 그대로 보존한다. 아래 5개 항목에 한해서만 "F0 대비 허용되는 차이"로 기록한다. 삭제·이동·변경은 승인하지 않는다. 생성 원인은 미확인이다(예약 깨우기 도구, 하위 Python 프로세스 관련 설명은 가설이다).
- R1 lock 파일 (캐시와 별개 대상, 내용 미열람):
  - .claude/scheduled_tasks.lock — 일반 파일, 124 B, mtime 2026-12-02T12:55:57.622641900Z. 내용 해시는 확보하지 않았고 계산하지 않는다.
- R2–R5 캐시 디렉터리 4개 (모두 디렉터리, 파일은 일반 파일, mtime UTC):
  - R2 src/moneylab/__pycache__/ — __init__.cpython-314.pyc 273 B (13:43:42.913Z)
  - R3 src/moneylab/research/__pycache__/ — __init__.cpython-314.pyc 560 B (13:43:43.206Z), stats.cpython-314.pyc 23448 B (13:43:43.414Z)
  - R4 src/moneylab/research/v06/__pycache__/ — __init__.cpython-314.pyc 671 B (13:43:43.209Z), montecarlo.cpython-314.pyc 89914 B (13:43:43.226Z), procedures.cpython-314.pyc 20184 B (13:43:43.427Z), risk_model.cpython-314.pyc 13539 B (13:43:43.421Z), synthetic.cpython-314.pyc 14051 B (13:43:43.432Z)
  - R5 src/moneylab/storage/__pycache__/ — __init__.cpython-314.pyc 247 B (13:43:43.609Z), atomic.cpython-314.pyc 10869 B (13:43:43.613Z)
- 허용 상태는 위의 경로, 종류, 파일 목록, 크기, mtime이다. pyc의 내용 해시는 확보하지 않았으므로 이 ERRATA는 해시를 고정하지 않는다.
- 이후 P2 비교에서는 다음이 하나라도 있으면 STOP이다: F0 + R1–R5와 다른 ignored 항목, R1–R5의 파일 목록·크기·mtime 변화.
- 정리는 이 task 범위 밖이며 별도 승인 사항이다.

## E9 예산 (BUDGET 494행에 추가. 기존 사용량은 초기화하지 않는다)
- 한도:
  - 경과 시간 14400 s에 14400 s를 더해 합계 28800 s
  - 수정 반복 5회에 3회를 더해 합계 8회
  - K5 6회에 4회를 더해 합계 10회
  - K1+K2 12회, K3 3회, K4 1회, K6 6회, 같은 실패 연속 2회, 실행당 3600 s는 그대로
- 사용량(보수적):
  - 2026-12-02T11:59:05Z(gate 승인)부터 2026-12-02T14:17:25Z까지 8300 s를 전부 사용 시간으로 센다. 중단 보고, 보완 조사, 이 후보 작성을 포함하며 사용자 대기는 빼지 않는다.
  - 14:17:25Z 이후의 후보 작성 시간은 다음 gate 보고에서 측정값으로 더한다.
  - 이후 사용자 승인 대기(이 후보 보고부터 다음 승인 메시지 수신까지)는 TIMING 489행대로 따로 기록하고 사용 시간에서 뺀다.
- 사용 횟수: K1+K2 5, K3 1, K4 1, K5 4, K6 2, 수정 반복 3.

## E10 Ce gate (ERRATA_FREEZE)
- 승인 형식: GATE_AUTHORIZATION: ECON-FWD-M20-IMPL ERRATA_FREEZE WO@e72d5f68859a8d2d3fcf5dd3e655d601593df55a ERRATA_SHA256=<64 hex> ERRATA_BYTES=<n> ERRATA_LF=<n>
- 묶을 수 없다(BGA-1). push, PR, IMPLEMENTATION을 포함하지 않는다.
- 진입 확인:
  - HEAD = C1이고 branch는 codex/econ-fwd-m20-impl이다.
  - WORK_ORDER.md sha256이 APPLIES_TO의 값과 같다.
  - ERRATA-001.md가 없다.
  - 작업 트리는 다음과 정확히 같다(clean 요구의 예외):
    - M src/moneylab/cli.py sha256 ea4d9c61a6e20cda167e33031d255803440e26167ca8882b101a5a758abca07b
    - ?? src/moneylab/backtest/econ_fwd.py 25bf0571fc563bb1ce9b74ce32ea5d56453dc5f8c8852c39eaa5c51532348987
    - ?? src/moneylab/providers/upbit/fwd_pulls.py 2d0888ce737a178f150e46040358c4087eaec593fa7bf82aa2f97a969942461f
    - ?? tests/test_econ_fwd.py 91d8b1c26febbdba81d4f579eb68ada09e81064e2868b3020957a28289c695fb
    - ?? tests/test_econ_fwd_collection.py a873dfeefce29955c9576c866ba217c0c9d46ede1a029525ada7fe2f95844062
    - ignored = F0 + E8
- 동작:
  - 승인된 원문으로 docs/tasks/ECON-FWD-M20-IMPL/ERRATA-001.md를 Write 1회로 만들고, sha256·바이트·LF를 승인값과 대조한다.
  - git add -- docs/tasks/ECON-FWD-M20-IMPL/ERRATA-001.md 1회
  - 커밋 "docs(task): add ECON-FWD-M20-IMPL ERRATA-001" 1회
  - 구현 파일 5개는 stage하지 않는다. git add .과 git add -A는 쓰지 않는다.
- 종료 확인:
  - Ce의 parent = C1
  - git diff --name-status C1 Ce가 정확히 1줄(A docs/tasks/ECON-FWD-M20-IMPL/ERRATA-001.md)
  - 작업 트리의 5개 파일이 위 해시 그대로
  - 이번에 승인된 ERRATA-001.md 추가를 제외한 기존 PROTECTED 파일의 C1 대비 변경 0
  - ignored = F0 + E8
  - 결과를 보고하고 멈춘다.
- 이 ERRATA 파일에는 사용자 경로 원문이 없어야 한다(위생 시험 대상).

## E11 재개
- IMPLEMENTATION 재개에는 Ce 뒤에 별도 승인이 필요하다: GATE_AUTHORIZATION: ECON-FWD-M20-IMPL IMPLEMENTATION WO@e72d5f68859a8d2d3fcf5dd3e655d601593df55a ERRATA@<Ce 40 hex>
- 기존 파일은 미검증 초안으로 이어 쓰며, 삭제하거나 처음부터 다시 쓰지 않는다.
- 검증 순서(매 Python 실행 직전 pwd 확인, E6 접두사):
  - K5(6개) → K6 → K1(대상 2개 + test_repo_hygiene.py: 예외 단위 시험과 실제 저장소 전체 검사) → K2 → K3 1회 → K7 → P2(F0 + E8)·P3·P6
  - K4는 IMPLEMENTATION에서 다시 실행하지 않는다(E4 A3).

## E12 D13 identity 형식 (D13 354–355행을 명확화)
- metrics.identity의 네 키 fsum, ln_ratio, abs_error, tolerance의 값은 각각 backtest.performance.value(v)의 결과로 직렬화한다.
  - 형식: {"value": float, "reason": null}. tolerance는 value(IDENTITY_ABS_TOL)이다.
  - 유한값이 아니면 value가 MetricError를 던지며, 이는 그 조합의 StopCalculation이다.
  - null 값은 허용하지 않는다(항등식이 계산되지 않은 조합은 metrics 자체가 null이다).
  - 다른 대체 형식은 만들지 않는다.
- 항등식 판정 |fsum(r) − ln(final/initial)| ≤ IDENTITY_ABS_TOL은 직렬화 전의 실제 float으로 한다. 직렬화 형식 변경을 이유로 계산 기준이나 허용 오차를 바꾸지 않는다.
- 시험: identity 네 값의 형식과, 판정이 직렬화 전 값으로 이뤄지는지를 확인한다.
