# ERRATA-005: DIAG-M20-DD-01 — 재개 회차 STOP 뒤 분할 재개(A 저장소 구현 → B 외부 실행기 → C 통합 검증), COMMIT 순서 정리, E5 시간 계정 설계

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-005
TASK_ID: DIAG-M20-DD-01
STATUS: ACCEPTED
TARGET_WORK_ORDER: docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md
TARGET_WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
TARGET_WO_BYTES: 86441
TARGET_WO_BLOB: ec5c55b7fc5c97283326163c9b1a7ce9c96d9891
PRIOR_ERRATA: docs/tasks/DIAG-M20-DD-01/ERRATA-001.md (STATUS ACCEPTED)
PRIOR_ERRATA_SHA256: cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0
PRIOR_ERRATA_BYTES: 27559
PRIOR_ERRATA_BLOB: 90cca41236652ae30ad69fa6fa4e0a610d7f9255
PRIOR_ERRATA2: docs/tasks/DIAG-M20-DD-01/ERRATA-002.md (STATUS ACCEPTED)
PRIOR_ERRATA2_SHA256: 70ee43fc0affe6a176d4a8f3b4ff23cb9ac93b79abbac7704c7167eff72b5f7f
PRIOR_ERRATA2_BYTES: 38307
PRIOR_ERRATA2_BLOB: b9eb7a7c963ce67b30b468e3f443d5da7e643838
PRIOR_ERRATA3: docs/tasks/DIAG-M20-DD-01/ERRATA-003.md (STATUS ACCEPTED)
PRIOR_ERRATA3_SHA256: dfd8d179054cc4303c7ff8413f90166817051716157a1dc7a0435babefb64a6b
PRIOR_ERRATA3_BYTES: 38000
PRIOR_ERRATA3_BLOB: 3e7af268a80f6e623dbc83cac4e7270e5e0488e3
PRIOR_ERRATA4: docs/tasks/DIAG-M20-DD-01/ERRATA-004.md (STATUS ACCEPTED)
PRIOR_ERRATA4_SHA256: 4d27aa19244080e364f01681739f964f3af0802ca16d476069325fba51420dcc
PRIOR_ERRATA4_BYTES: 46009
PRIOR_ERRATA4_BLOB: 4a32fbf4da96271db25f11561d952ae2ee3e50be
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
C1: ee677cccc8777385087a76e17aaa8d3fda25b786
CE: 77d066349e38852adb01a218c02b13031ea356db
CE2: 2ec6bc8378a4a5ce27c7086347e3eaca7f564138
CE3: d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386
CE4: ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912
CE4_TREE: 15932ba760655e7f6773e13c065516f870164d75
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-005.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
DRAFTED: 2026-12-12 (Claude, 발행 전 최종 검토본 final-v3)
SUPERSEDES_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-005.PROPOSED-final-v2.md (SHA-256 d94fce6dbb82cc94eb7d87679de23a0b4a52d0e6eba6e771b4665465f0295412, 52045 B, 보존)
EARLIER_DRAFT_FINAL: C:/mltmp/diag-m20-dd-01-review/ERRATA-005.PROPOSED-final.md (SHA-256 5ac07a89ebdc3be3ffa801f56f182a4ba7c776ef6ebe7204974364c765b3023a, 51477 B, 보존)
EARLIER_DRAFT_V3: C:/mltmp/diag-m20-dd-01-review/ERRATA-005.PROPOSED-v3.md (SHA-256 5956b67e03c077c3c26797fd15f32f2e640761266d59b8d18ff75e0ad287b4bd, 30480 B, 보존)
EARLIER_DRAFT_V2: C:/mltmp/diag-m20-dd-01-review/ERRATA-005.PROPOSED-v2.md (SHA-256 33ea9eba9e30b5a6f323fd41a53e7354782f3cf88e3655b7e96ed3e4b12c1f57, 30150 B, 보존)
EARLIER_DRAFT_V1: C:/mltmp/diag-m20-dd-01-review/ERRATA-005.PROPOSED.md (SHA-256 4eb50726e1bff4a9f9fed257ce950a8edfa30d23489509a6ff862841c42eb8a6, 27963 B, 보존)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 발행 전 최종 검토본(`PROPOSED`)이다. 다음 어느 것의 권한도 주지 않는다: 발행, 배치, Ce5 커밋, E5 계정 개설·사용, 검사 예산 사용, 구현, 시험, stage, commit.
- 조건 확정: 사용자는 2026-12-12 `APPROVE: DIAG-M20-DD-01 ERRATA-005 CONDITIONS CONFIRMED — FINAL REVIEW DRAFT ONLY`에서 구조·역할(§2, §7), COMMIT 순서(§7.2), FIX·재개방·검사 예산(§8, §13), 시간 설계(§3, §9), 효력 구분(§1)을 문서 설계상 확정했다. 조건 확정은 효력도 실행 권한도 아니다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce5>`, `<CE5_TREE>`, `<ERRATA5_SHA256>`, `<ERRATA5_BYTES>`, `<ERRATA5_BLOB>`, `<Ci>`, `<CI_TREE>`, `<F>`.
- 위 식별값은 기존 보고·발행본에서 옮긴 값이다. 이 문서 작성에서 DIAG 저장소의 상태·해시·시각을 새로 조회하지 않았다. 계약 조항은 Read·Grep으로 대조했다.

## 1. 지위, 효력, 우선순위

- ACCEPTED ERRATA는 번호 순으로 적용하고 뒤 번호가 앞선다. 이 문서가 ACCEPTED가 되면 §11.1에 나열한 조항을 바꾼다. 각 변경의 대상·내용·효력 단계는 §11.1의 해당 행을 따른다.
- 이 문서는 WO·ERRATA-001~004의 상위 규칙(안전·도구 제약, 저장소 절대 규칙, guard·settings)을 바꾸지 못한다.

1.1 단계 구분

| 단계 | 의미 | 생기는 효력 | 생기지 않는 것 |
|---|---|---|---|
| 1. 조건 확정 | 사용자가 문서 조건을 확정한다(§0) | 내용이 정해진다 | 효력, 실행 권한 |
| 2. 최종 검토본 작성 | 이 문서(`PROPOSED`)를 쓴다 | 없음 | 효력, 실행 권한 |
| 3. 발행본 생성 | 별도 승인 시 Claude가 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 새 파일을 쓰고 `ERRATA5_SHA256`·`ERRATA5_BYTES`·`ERRATA5_BLOB`을 보고한다 | 없음 | 효력, 실행 권한 |
| 4. 발행본 바이트 수락 | 사용자가 `ERRATA5_SHA256`·`ERRATA5_BYTES`를 수락한다 | **단계 A 효력**: §3(승계·기존 계정 동결), §9(E5 계정 설계·시각 관측·한도 규칙), §10.1–§10.4(Ce5 고정 순서, PROTECTED 최초 생성 예외, Ce5 gate 절차·역할·커밋 예산·시간, Ce5 gate 승인 형식), §11.1의 효력 A 행 | E5 계정 개설, Ce5 gate 실행, 구현 권한 |
| 5. Ce5 gate 승인과 Ce5 고정 | 별도 승인된 Ce5 gate를 Codex가 수행해 Ce5를 만든다(§10.3) | **단계 B 효력**: §4–§8, §10.5–§10.6, §11의 효력 B 행, §12, §13 | 구현·검증 gate 실행 권한, 미승인 시간 추가 |
| 6. 각 구현·검증 gate 승인 | E5-A, E5-B, E5-C, 각 FIX, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E를 따로 승인한다 | 승인된 그 gate 하나의 실행 | 다른 gate의 실행 |

- 순환 방지: Ce5 gate를 수행하는 데 필요한 조항(PROTECTED 최초 생성 예외, 수행 주체, 커밋 예산, 시간, 승인 형식, 시각 관측)은 모두 단계 A에서 효력이 생긴다. Ce5 고정이 이 조항의 선행 조건이 아니다.
- 조건 확정, 발행본 수락, Ce5 고정 중 어느 것도 구현·검증 gate의 실행 권한을 만들지 않는다. E5 계정 개설도 §9.1의 별도 승인으로만 한다.

## 2. 이 문서가 다루는 범위

- ERRATA-004 재개 회차는 2026-12-11에 잔여 시간 부족 예상으로 STOP했다(§3.2). ERRATA-004로는 FIX 회차를 열 수 없다.
- 남은 구현(R1–R14)을 세 단위로 나눈다.
  - A: 저장소 구현. CODE_ALLOWED 네 파일과 A-부분검사.
  - B: 외부 실행기. CODE_ROOT 세 파일과 B-부분검사.
  - C: 통합 검증. 하나의 최종 소스 집합 `<F>`에 대한 원래 L0–L5 전체.
- 그 뒤 PRECOMMIT_AUDIT, Codex 커밋 전 필수 확인, COMMIT, CLEAN_COMMIT_E2E를 이어 간다(§7).
- 중간 구현 커밋은 두지 않는다. 구현 커밋은 최종 `<Ci>` 하나다. Ce5는 별도의 계약 배치 커밋이다.
- stash, restore, checkout, reset, amend, 추가 커밋을 쓰는 방안은 이 문서에 없다.

## 3. 기존 소비·기록 승계와 기존 계정 동결 (단계 A)

### 3.1 10800 s 계정 (동결)

| 항목 | 값 | 비고 |
|---|---|---|
| 누적 | 1334 s + U + T6 | 확정값 1334 s에 미측정 U·T6를 더한 표기 |
| 잔여 | 9466 s − U − T6 | 10800 − 1334 = 9466 |
| U | 미측정 | Ce4 이전 중단 시도의 미측정 구간. 기존 기록 그대로 |
| T6 | 미측정 | ERRATA-004 재개 회차. 종료 시각을 관측하지 않음 |
| 2742 s | 관측 구간 | 시작 2026-12-11T16:16:08Z와 중간 관측 17:01:50Z의 차이 |
| 2743 s | 보수적 계산값 | 관측 정밀도 때문에 1 s를 더한 값. T6의 입증된 하한이 아니다 |
| 6335 s | 참고값 | 보수적 실행 기준 9078 s에서 2743 s를 뺀 값. 확정 잔여도, 검증된 잔여 상한도 아니다 |

- 동결: 단계 A 효력 이후 이 계정에서 더 차감하지 않는다. 위 기록과 불확실성을 그대로 보존한다. U·T6를 0으로 처리하거나 확정하지 않는다.
- 보존 항목:
  - T5 실제 미측정과 승인된 273 s 차감.
  - 4회차 시간 불확실성.
  - Ce3·Ce4 집계 방식.
  - 별도 14400 s 계정(동결)의 소비 상한 1059 s와 그 불확실성. 계정끼리 합산하지 않는다.
- 사용량 한도로 gate 안에서 대기한 시간은 제외하지 않고 복구하지 않는다.
- 이 문서는 기존 계정을 초기화·복구·연장하지 않는다. 남은 시간은 실행 권한이 아니다.
- 이 문서 작성으로 기존 계정의 실제 상태나 기록이 바뀌지 않는다. ERRATA 작성·검토는 시간 계정에 넣지 않는다(ERRATA-004 §5 승계).

### 3.2 ERRATA-004 재개 회차 종료 상태 (CLAUDE_REPORTED)

- 진입 조회 27/27 통과. 종료 코드는 `NOT_OBSERVED; INFERRED 0`.
- 편집·쓰기 0회, pytest 0회, ruff 0회, mypy 0회. CODE_ROOT와 TEST 디렉터리는 만들지 않았다.
- Codex 구현 검토: `NOT_RUN`.
- 구현 상태: HEAD = CE4, tree = CE4_TREE, ` M` 3줄, index 비어 있음. 진입 대조 시점의 마지막 관측값이다. 그 뒤 다시 확인하지 않았다.
- 재개 회차는 소비 후 종료됐다. ERRATA-004로는 FIX 회차를 열 수 없다.

### 3.3 절차 기록 (보존)

- 재개 회차 호출 31: 두 번째 시각 호출이다(중간 관측). 정상 완료용이 아닌 관측을 추가한 절차 이탈로 기록한다. 계획 변경을 알린 사실은 별도 승인을 대신하지 않는다.
- 재개 회차 호출 34(`C:/mltmp` Glob): 원래 도구 응답이 남아 있지 않아, 실제 시간 초과인지 출력 제한인지 확정할 수 없다. 이후 호출 35–38이 추가 위반인지도 단정하지 않는다.
- ERRATA-005 초안 첫 시도 호출 1(Bash `test -e`): PreToolUse guard hook 시간 초과로 차단됐다. 세션 기록상 호출은 2026-12-12T06:02:04.245Z, 오류는 06:02:15.876Z다. 이 약 11.6 s 간격은 guard 자체의 실행 시간이 아니다. 원인은 미확인이다. 같은 문구의 시간 초과가 2026-12-09T04:10:18.997Z(Read 도구)에도 한 번 있었다. 두 건의 원인이 같다고 단정하지 않는다.
- 계약 대조에서 발견한 충돌: WO §24 COMMIT 행은 `srcpin`을 Ci 커밋 뒤에 실행해 `RUN_SRC_MANIFEST_SHA256`을 고정한다. 그런데 ERRATA-002 §9.4와 ERRATA-004 §7.6은 COMMIT 진입 조건에 "`srcpin` 1회 일치"를 두고, ERRATA-004 §7.4 항목 5는 "`srcpin`을 대조하고 Ci를 커밋"이라고 쓴다. 이 문서는 §7.2와 §11.1로 이 충돌을 대체한다.
- 기존 STOP·실패·정정 기록은 모두 그대로 둔다.

### 3.4 미사용 횟수와 잔여 시간의 지위

- ERRATA-004에서 쓰지 않은 pytest·ruff·mypy 횟수, FIX 회차, 남은 시간은 **자동으로 새 실행 권한이 되지 않는다.**
- 이 문서의 어떤 수치도 기존 한도 안의 자동 재배분이 아니다.

## 4. 공통 정의 (단계 B)

### 4.1 소스 집합과 식별값

- **W (작업 원바이트):** 작업 파일의 디스크 바이트다.
  - W_A: CODE_ALLOWED 네 파일(`src/moneylab/backtest/explore_1m.py`, `src/moneylab/analytics/metrics.py`, `tests/test_explore_1m.py`, `tests/test_metrics.py`).
  - W_B: CODE_ROOT 세 파일(`diag_run.py`, `test_diag_run.py`, `pytest.ini`).
  - 식별값: sha256, 바이트 수, LF 개수, CR 개수, BOM 여부.
- **S (Git 저장 내용):** stage할 때 필터·EOL 정규화를 거쳐 index와 커밋에 들어가는 blob이다. stage 이후(index blob)와 commit 이후(`<Ci>` tree blob)에만 확인할 수 있다.
- `git hash-object --no-filters <파일>`은 W 원바이트로 계산한 blob ID다. W의 보조 식별값이며 staged·committed 내용을 대신하는 증거가 아니다. S와 같으려면 WO §7.3의 관계가 RAW_IDENTICAL이어야 한다.
- CODE_ROOT는 저장소 밖에 있어 S가 없다. W_B만으로 동일성을 판정한다.
- **`<F>` (최종 소스 집합):** C의 L0 직전에 기록하는 W_A, W_B, HEAD·tree의 묶음이다.

### 4.2 증거의 적용 범위

- 모든 검증 결과에는 **적용 대상**을 붙인다. 적용 대상은 그 검증을 실행할 때의 소스 식별값(W_A, W_B, HEAD·tree 중 해당하는 것)이다.
- 소스가 바뀌면, 바뀌기 전 검증 결과는 **무효화**된다. 이 문서에서 "무효화"는 다음 뜻으로만 쓴다.
  - 그 결과를 **바뀐 소스의 통과 근거로 사용할 수 없다.**
  - 원본 결과, 로그, 실패, STOP 기록은 **삭제하거나 변경하지 않는다.** 원래 적용 대상에 대한 기록으로 그대로 남는다.
- 보고에는 변경 전 식별값과 변경 후 식별값을 함께 적고, 각 검증 결과가 어느 식별값에 적용되는지 구분한다.
- 소스가 한 바이트라도 다르면, 다른 시점의 통과 결과를 합쳐 하나의 통과로 표시하지 않는다.

### 4.3 판정 용어

- **단위 완료:** A 또는 B가 자기 완료 기준을 채운 상태다. gate PASS가 아니다.
- **부분검사:** A-부분검사, B-부분검사. 원래 L0–L5의 일부 또는 변형이다. "L0–L5 PASS"라는 이름을 붙이지 않는다.
- **최종 판정:** C에서 `<F>`에 대해 원래 L0–L5 전체를 한 회차 안에서 실행한 결과로만 한다.
- 실행하지 않은 검사는 `NOT_RUN`으로 적는다. 중단된 검사는 PASS로 적지 않는다.

## 5. 단위 A: 저장소 구현 (단계 B)

### 5.1 허용 파일

- CODE_ALLOWED 네 파일(WO §6.2). `metrics.py`는 Decimal 함수 추가와 `relative_spread` 한 줄 수정만 허용된다.
- CODE_ROOT, 계약 문서, 그 밖의 파일은 수정하지 않는다.

### 5.2 요구사항 배치

| 요구사항 | 파일 | 완료 기준 |
|---|---|---|
| R1, R10 B0 먼지 상태 전이 | `explore_1m.py`, `tests/test_explore_1m.py` | `_b0_dust_events`를 ERRATA-002 §5.2 상태기계로 완성한다. `reproduction_values`의 `side=="buy" and qty_before>0` 집계를 상태기계 결과로 바꾼다. 매수 체결, 매도 체결, 매도 거절, 매수 거절과 가상/비가상, qty 0 경계를 시험한다. |
| R3, R10 `observation_check` | 같은 두 파일 | 공개 함수 `observation_check(paths_bytes) -> None`. 검사 순서는 GRID → OBS_STATE → EVENT_AFTER_LAST_OBSERVATION → BH_CASH(ERRATA-001 §3.2). `diagnostic_summary`와 `reproduction_values`가 시작할 때 호출하고, 두 경로가 같은 코드로 거부하는지 시험한다. |
| R4 BH_CASH_MISMATCH | 같은 두 파일 | ERRATA-001 §2.3 결속 검사. 시험 (i-1)–(i-4)와 (j)의 변조 5종. |
| R5 EVENT_AFTER_LAST_OBSERVATION | 같은 두 파일 | `fill_time = last_ref`는 통과, `+1 s`는 A0 체결, B0 체결, B0 거절에서 거부. |
| R2 BUY_REFUSED 점값 | `tests/test_explore_1m.py` | 모든 점 `"1000000"`, `final_cash`는 BH-B 결과와 같고 마지막 점은 `final_value`. (i-2)와 (j) 숫자 변조 거부. |
| R6 합성 SOLD 입력 전제 | `tests/test_explore_1m.py` | ERRATA-002 §5.3, ERRATA-001 §2.5 (i-1)/(i-4)의 전제를 assert로 확인. |
| R7 metrics 시험 | `tests/test_metrics.py`, 필요 시 `metrics.py` | WO §22.2 전 항목. |
| R11 paths 스키마 | `tests/test_explore_1m.py` | `test_diag_a` 기대값을 `moneylab.diag_m20_dd_01.paths/2`로. |

- 미완성 호출부의 위치(`explore_1m.py` 1290–1340행 부근 등)는 이전 회차 기록에서 옮긴 것이다. 이 문서 작성에서 소스를 다시 읽지 않았다.

### 5.3 필요한 읽기·편집·검사

- 읽기: ERRATA-001 §2.1–§2.5, §3.1–§3.2, §4, §7. `explore_1m.py`의 해당 함수. 두 시험 파일과 `metrics.py`.
- 편집: §5.1의 네 파일만.
- 검사(A-부분검사, §8.1): L0a, L1, L3a, L4a, L4b-A, L5a.

### 5.4 입력 증거

- `<Ce5>` 식별값(commit, tree, `ERRATA5_SHA256`·`ERRATA5_BYTES`·`ERRATA5_BLOB`).
- 진입 대조: HEAD = `<Ce5>`, tree = `<CE5_TREE>`, status는 CODE_ALLOWED의 ` M` 3줄만, index 비어 있음, W_A = ERRATA-004 §2.1의 진입값, 활성 guard·settings = ERRATA-004 §4.2 A1·A2 기대값.

### 5.5 완료 기준

1. §5.2의 각 요구사항이 해당 시험으로 연결된다.
2. A-부분검사가 모두 통과한다.
3. A 동결 기록을 채팅으로 보고한다(§5.6).

### 5.6 A 동결

- 기록 항목:
  - HEAD, tree, `git status --porcelain`.
  - W_A 네 파일의 sha256, 바이트 수, LF·CR 개수, BOM 여부. 보조로 `hash-object --no-filters` blob ID.
  - 공개 API 목록: WO §8.1의 함수 4개와 `observation_check`의 이름·시그니처, paths 스키마 문자열, 거부 코드 목록.
- 기록은 채팅 보고로 한다.

### 5.7 STOP 조건

- 검사 실패, DENY·권한 거절·hook 오류·hook 시간 초과, 허용 밖 변경, 진입값 불일치, 계약 모순, 시간 한도·잔여 부족 예상.
- STOP하면 자동 수정·재실행·되돌리기를 하지 않는다. 부분 편집은 남겨 둔다. STOP 이후 추가 호출은 하지 않는다.

## 6. 단위 B: 외부 실행기 (단계 B)

### 6.1 허용 파일

- CODE_ROOT `C:/mltmp/diag-m20-dd-01-script/`의 `diag_run.py`, `test_diag_run.py`, `pytest.ini`(내용은 `[pytest]` 한 줄).
- `SHA256SUMS.txt`는 만들지 않는다. COMMIT 단계에서 Codex가 만든다(§7.2 ⑤).
- CODE_ALLOWED 네 파일은 편집하지 않는다. A 동결값과 같아야 한다.

### 6.2 요구사항

- R8, R12, R13, R14.
- WO §5 P1–P7, §7.3 srcpin, §7.4·§7.5 import 제한, §12 하위 명령, §13 D1–D8, §14 C1–C16, §15–§17, §18 RG, §19 watchcheck, §20–§21 view, §22.3 합성 시험.
- R14 인자는 `--errata-*`, `--errata2-*`, `--errata3-*`, `--errata4-*`에 더해 `--errata5-*`(§10.5)를 받는다.

### 6.3 재사용과 신규

| 구분 | 대상 |
|---|---|
| 재사용 (`diag_run.py`) | explore_1m 공개 함수(`run_explore_paths`, `paths_ledger_sha256`, `reproduction_values`, `diagnostic_summary`, `canonical_json`, `observation_check`), `econ_screen.LOCKED_SPEC`, `bars_io.load_bars`, `code_state`의 `classify_worktree`·`parse_porcelain_z`·`code_state_problems`, `storage.atomic`의 `atomic_create_new_bytes`·`CreateNewError`·`sha256_file`, `runwatch.__main__`(위치 확인용) |
| 재사용 (`test_diag_run.py`) | WO §7.5 목록: `pull_to_store`, `export_bars`, `econ_screen_pull_checks`, `issue_export_permit`, `register_exports`, `prepare_record`, `OUT_ROOT_NAME`, `INTERVALS`, `pull_stage` |
| 신규 | 인자 파싱. KEY=VALUE 출력과 예외 경로(STATUS=FAIL, 종료 코드 1, 메시지는 stderr). P1–P7 경로 규칙과 reparse 판정. srcpin manifest. D1–D8(D2 계보·문서 식별값, §10.6). C1–C16(`atomic_create_new_bytes`). ATTEMPT_RESERVED attempt/6(§10.5). stage SHA256SUMS 생성·재검증. §17 키, `PATHS_LEDGER_SHA256_A0/_B0`, OBS_CHECK. watchcheck 11개 등급과 `CHILD.` 줄. `view --integrity-only`의 ledger 인자와 `LEDGER_A0_MATCH`/`LEDGER_B0_MATCH`(해시 출력 금지). 합성 시험 일체 |

### 6.4 입력 증거

- A 동결 기록(§5.6).
- B 시작 시 W_A와 HEAD·tree를 다시 계산해 A 동결값, `<Ce5>`와 대조한다.

### 6.5 완료 기준

1. 합성 입력만으로 성공 경로가 돈다. 성공 조건은 R13 전부다.
   - STATUS=OK, STEP=DONE, REASON=NONE.
   - ATTEMPT_RESERVED·PATHS·SUMMARY·STAGE_SUMS 검증 PASS.
   - RG1, RG2A, RG2B, RG3, OBS_CHECK PASS.
   - TMP_LEFTOVER=NO.
   - FILES_PRESENT는 정확히 `ATTEMPT_RESERVED,SHA256SUMS.txt,paths.json,summary.json`.
   - ledger 키 2개가 HEX64.
2. D·C 실패 경로를 시험한다. C15·C16 실패에서 summary가 보존된다.
3. R12 view 시험.
4. B-부분검사(§8.1: L0b, L2, L3b, L4b, L5b)가 모두 통과한다.
5. B 검사 직후 W_A가 A 동결값과 같다.
6. B 동결 기록(W_B 식별값)을 채팅으로 보고한다.

- 실제 연구 입력으로 PRECHECK·COMPUTE를 실행하지 않는다. 합성 시험만 한다.

### 6.6 STOP 조건

- §5.7과 같은 조건.
- 더하여: **A 파일 수정이 필요해진 경우.** 자동으로 고치지 않고 STOP한다. 필요한 수정 내용과 이유를 보고한다. A 재개방은 별도 승인이 필요하다(§7.5).
- A 동결값 불일치.

## 7. 단위 C, 인계, COMMIT, E2E (단계 B)

### 7.1 수행 주체와 순서

| 주체 | 담당 |
|---|---|
| Claude Code | 최종 검토본·발행본 작성, E5-A·E5-B 구현과 부분검사, E5-C의 L0–L5, PRECOMMIT_AUDIT, 인계 보고, CLEAN_COMMIT_E2E |
| Codex | ERRATA-005 배치와 Ce5 커밋(§10.3), 커밋 전 필수 증거 확인, COMMIT gate의 stage·staged 검사·Ci 커밋·CODE_ROOT `SHA256SUMS.txt` 작성·`srcpin`(§7.2), 사용자가 요청한 경우의 선택적 구현 검토 |

순서 (ERRATA-004 §7.4 "Ci 인계 순서"를 대체한다. 기준 커밋은 `<Ce5>`):

1. Claude: E5-C에서 `<F>`를 기록하고(L0 직전), 원래 L0–L5를 WO §23.1 형식 그대로 한 회차 안에서 실행한다. L5 직후 `<F>`를 다시 계산해 같은지 확인한다. 다르면 그 결과는 `<F>`의 통과 근거가 되지 않고 STOP한다. 통과하면 L0–L5 PASS와 `<F>`를 보고한다.
2. (선택) Codex 구현 검토: 사용자가 별도로 요청한 경우에만, PRECOMMIT_AUDIT 전에 `<F>`를 1회 검토한다. 지적이 있으면 STOP한다(즉시 종료). 요청이 없으면 건너뛰고 `CODEX_IMPL_REVIEW: NOT_RUN`으로 기록한다. 수행하려면 §9.2의 시간 추가 승인이 먼저 필요하다.
3. Claude: 별도 승인된 PRECOMMIT_AUDIT를 수행하고 결과(`diff(<Ce5>, WT)`, WO §8.3 한 줄 검사, 감사 시점 소스 식별값 = `<F>`)를 보고·인계한다. 항목 2를 수행하지 않았어도 진행할 수 있다.
4. Codex: 커밋 전 필수 증거 확인으로, Claude가 보고한 검증·감사 결과와 소스 식별값을 읽기 전용으로 대조한다. 하나라도 다르면 STOP한다. 이 확인은 구현 검토가 아니고 그 횟수에 넣지 않는다.
5. Codex: 별도 승인된 COMMIT gate에서 §7.2 순서를 수행한다.
6. Claude: 별도 승인된 CLEAN_COMMIT_E2E를 수행한다(§7.3).

- 이 순서는 실제 gate 실행을 승인하지 않는다.

### 7.2 COMMIT gate 순서 (Codex 수행)

① 감사에서 확인한 최종 소스 `<F>`와 현재 소스(W_A, W_B, HEAD = `<Ce5>`)가 같은지 확인한다. 다르면 STOP한다.
② CODE_ALLOWED 파일만 경로를 명시해 stage한다(`git add .`, `git add -A` 금지).
③ staged 변경 집합이 CODE_ALLOWED의 부분집합이고, staged blob(S)이 `<F>`의 W_A와 WO §7.3이 허용한 관계인지 확인한다. 다르면 STOP한다.
④ Ci를 커밋한다(최대 1회). 부모는 `<Ce5>` 하나다.
⑤ CODE_ROOT `SHA256SUMS.txt`를 아래 정의대로 작성한다.
  - WO에서 확인된 규칙(그대로 유지):
    - 형식: 줄마다 `<sha256>  <name>`과 LF, 이름순 정렬, 줄바꿈 LF, 인코딩 ASCII(WO §6.5).
    - 작성은 COMMIT에서만 하고, 그 뒤에는 읽기만 한다(WO 경로 표의 CODE_ROOT 행, §6.5, §24).
    - CODE_ROOT 파일의 해시는 원바이트 기준이고 줄바꿈 차이를 허용하지 않는다(WO §7.3.2 끝).
    - 사후 대조는 WO §13 D3다: CODE_ROOT 파일 목록이 정확히 §6.5의 4개, `SHA256SUMS.txt`의 SHA-256 = `CODE_SUMS_SHA256`, 줄마다 해시 일치.
    - `srcpin`의 매니페스트 대상은 SRC_SET뿐이고 SUMS를 입력으로 쓰지 않는다(WO §7.3.3, §12.1).
  - ERRATA-005가 보충하는 규칙(WO 원문에 없던 사항):
    1. 대상은 CODE_ROOT의 `diag_run.py`, `pytest.ini`, `test_diag_run.py` 세 파일뿐이다. `SHA256SUMS.txt` 자신은 넣지 않는다.
    2. 각 파일의 변환 없는 원바이트 SHA-256을 소문자 16진수 64자리로 쓴다.
    3. 이름은 CODE_ROOT 기준 파일명만 쓴다. `./` 접두나 경로 구분자는 쓰지 않는다.
    4. 각 행은 해시, ASCII 공백 두 칸, 파일명, LF 순서다. 파일명 ASCII 오름차순으로 정렬하며 정확히 `diag_run.py`, `pytest.ini`, `test_diag_run.py` 순서의 3줄이다.
    5. ASCII 인코딩, BOM 없음, 빈 줄 없음, 마지막 줄도 LF로 끝난다.
    6. Codex가 Ci 커밋(④) 뒤 이 단계에서 새 파일 전용으로 작성한다. 파일이 이미 있으면 STOP하며, 덮어쓰거나 다시 만들지 않는다.
    7. 작성할 때 세 파일의 현재 원바이트 SHA-256이 최종 검증·감사에서 고정한 W_B(`<F>`의 B 부분)의 해당 값과 같아야 한다. 다르면 STOP한다.
    8. COMMIT 이후에는 읽기만 한다.
    9. `srcpin`은 SUMS와 독립이다. SUMS를 `srcpin`의 입력으로 더하지 않는다.
  - WO §13 D3의 "줄마다 해시 일치"는 위 정의의 3줄에 적용한다(§11.1).
⑥ `diag_run.py srcpin`을 최대 1회 실행해 `RUN_SRC_MANIFEST_SHA256`을 최초로 고정한다(WO §7.3.3).
⑦ `<Ci>`, 부모, `<CI_TREE>`, CODE_ALLOWED 파일 식별값(Ci tree blob, 원바이트 SHA-256), CODE_ROOT 파일 목록과 `CODE_SUMS_SHA256`, 매니페스트 전체, `RUN_SRC_MANIFEST_SHA256`을 보고한다.

- 커밋 전(①–③) 실패: STOP한다. stage 상태를 되돌리지 않고 그대로 보고한다.
- 커밋 뒤(⑤–⑦) 실패: 이미 생성된 `<Ci>`와 모든 기록을 보존하고 STOP한다. amend, reset, 추가 커밋은 허용하지 않는다. 계속하려면 새 ERRATA가 필요하다.
- COMMIT 진입 조건: E5-C L0–L5 PASS, Codex 구현 검토 `NOT_RUN` 또는 (요청돼 수행된 경우) `NO_FINDINGS`, PRECOMMIT_AUDIT 통과, Codex 커밋 전 확인 일치. 커밋 전 `srcpin` 일치는 진입 조건이 아니다(§11.1).
- COMMIT gate의 커밋 예산: Ci 최대 1회. 실패하거나 중단된 커밋 시도도 소비로 센다. `srcpin`은 COMMIT 1회, CLEAN_COMMIT_E2E 1회(WO §23.3 그대로).

### 7.3 CLEAN_COMMIT_E2E (Claude 수행)

- WO §24 5행과 §23.1 그대로다: Ci clean 상태 확인 → `TEST_RUNTMP_BASE/E2E-1` 라운드(L0–L5). WT에서 실행하고 별도 checkout을 쓰지 않는다.
- L0에서 `srcpin`을 1회 실행해 다시 계산한 `RUN_SRC_MANIFEST_SHA256`이 §7.2 ⑥에서 고정한 값과 같은지 확인한다.
- 검사 횟수: pytest 2, ruff 2, mypy 2, `srcpin` 1.
- 실패하면 STOP한다. Ci를 고치지 않는다(WO §23.2). FIX를 쓰지 않는다.

### 7.4 소스 동일성 대조표

| 시점 | 비교 대상 | 일치 조건 | 불일치 시 |
|---|---|---|---|
| A 시작 | HEAD·tree, status, W_A | `<Ce5>`, ` M` 3줄, ERRATA-004 §2.1 진입값 | STOP |
| A 완료(동결) | W_A, API 목록 | 기준값 생성 | — |
| B 시작 | W_A, HEAD·tree | A 동결값, `<Ce5>` | STOP |
| B 완료(동결) | W_A, W_B | W_A = A 동결값, W_B 기록 | STOP |
| C L0 직전 | W_A, W_B, HEAD·tree | 각 동결값, `<Ce5>`. 이것이 `<F>` | STOP |
| C L5 직후 | W_A, W_B | `<F>`와 같음 | 그 결과는 `<F>`의 근거가 아님, STOP |
| PRECOMMIT_AUDIT | W, `diff <Ce5>..작업트리` 이름 목록, WO §7.3 EOL 관계 | W = `<F>`, 이름 ⊆ CODE_ALLOWED, 관계가 계약 허용값 | STOP |
| 커밋 전 확인 | Claude 보고값과 현재 값 | 일치 | STOP |
| COMMIT ① | W_A, W_B, HEAD | `<F>`, `<Ce5>` | STOP |
| COMMIT ③ | staged 집합, index blob(S) | ⊆ CODE_ALLOWED, `<F>`에 대해 허용된 관계 | STOP (되돌리지 않음) |
| COMMIT ④ 뒤 | `<Ci>` tree blob, 부모, W, W_B | `<Ci>` blob = staged S, 부모 = `<Ce5>`, W = `<F>`, W_B = `<F>`의 B 부분 | STOP (Ci 보존) |
| COMMIT ⑤ | `SHA256SUMS.txt` 내용, W_B | 정확히 3줄, §7.2 ⑤ 형식, 각 줄 해시 = W_B 해당 파일의 원바이트 SHA-256(= `<F>`의 B 부분 값) | STOP (Ci 보존) |
| E2E | `<Ci>` tree, W, W_B, `RUN_SRC_MANIFEST_SHA256` | commit 직후 값, ⑥ 고정값과 같음 | STOP |

- HEAD·tree가 `<Ce5>`에서 `<Ci>`로 바뀌는 것은 COMMIT ④에서만 예상되는 정상 전환이다.
- 내용 불변(W = `<F>`, `<Ci>` blob = staged S)은 이 전환과 별도로 판정한다. HEAD가 바뀌었다고 내용 비교를 생략하지 않는다.
- A·B 동결 기록은 `srcpin`이 아니라 읽기 전용 식별값 보고다.

### 7.5 재개방과 C-FIX

- 재개방은 단위 A 또는 B의 작업(편집과 그 단위의 부분검사)으로 돌아가는 것이다. 기본 예산 밖이며 매번 별도 승인이 필요하다.
- 재개방하면 §4.2에 따라 다음 결과가 무효화된다(삭제하지 않고 기록으로 남는다).

| 재개방 대상과 시점 | 무효화되는 결과 | 다시 필요한 검사 |
|---|---|---|
| A, C 시작 전(B 도중 또는 B 완료 후) | A-부분검사, A 동결, API 목록, B-부분검사(이미 실행한 경우) | A-부분검사 1회. B-부분검사를 이미 실행했다면 기존 결과는 보존하되 바뀐 소스의 통과 근거로 쓰지 않고, B를 계속할 때 다시 1회 검사한다. 아직 실행하지 않았다면 이후의 B-부분검사는 최초 실행이며, 재실행 비용이나 이미 소비한 호출로 세지 않는다(§8.5) |
| A, C 도중(C의 L0–L5를 1회 이상 실행한 뒤) | 위 항목과 C의 모든 결과 | A-부분검사 1회, B-부분검사 1회, C L0–L5 1회 |
| B, C 도중 | B-부분검사, B 동결, C의 모든 결과 | B-부분검사 1회, C L0–L5 1회. A는 W_A 재대조만 |

- **C-FIX와 재개방의 경계:** C-FIX는 C의 L0–L5에서 수정 가능한 검사 실패(§13.1)가 나왔을 때, 별도 승인된 C-FIX gate에서 CODE_ALLOWED와 CODE_ROOT 안의 해당 파일을 고친 뒤 L0–L5 전체를 새 `RUN-<n>`에서 다시 실행하는 것이다. A·B 부분검사는 다시 하지 않는다. B 도중 A 수정이 필요한 경우는 C-FIX가 아니라 재개방이다.

## 8. 검사 명령, 횟수, 소비 산술 (단계 B)

### 8.1 명령과 디렉터리

- `<PY>` = `C:/MoneyLab-futval-v8-01-precheck/.venv/Scripts/python.exe`, `<WT>` = `C:/MoneyLab-diag-m20-dd-01`.
- `<TEST>`: E5-A, E5-A-FIX, E5-B, E5-B-FIX, E5-C, E5-C-FIX 회차마다 `C:/mltmp/diag-m20-dd-01-test/RUN-<n>`을 새로 만든다. `<n>`은 그 회차의 진입 대조에서 확인한 기존 번호 다음 값이다.
- CLEAN_COMMIT_E2E는 `TEST_RUNTMP_BASE/E2E-1`을 쓴다(WO §23.1). `RUN-<n>` 규칙을 적용하지 않는다.
- A-부분검사:
  - L0a: WO §23.1 L0 중 Python 버전, §7.3.1 import 위치, WT HEAD·tree·status, pytest·ruff·mypy 버전.
  - L1: WO §23.1 L1 그대로.
  - L3a: WO §23.1 L3의 첫 번째 명령 그대로.
  - L4a: WO §23.1 L4a 그대로.
  - L4b-A: `MYPYPATH=C:/MoneyLab-diag-m20-dd-01/src PYTHONDONTWRITEBYTECODE=1 <PY> -B -m mypy --config-file C:/MoneyLab-diag-m20-dd-01/pyproject.toml --cache-dir <TEST>/mypy-a2 <WT>/src/moneylab/backtest/explore_1m.py <WT>/src/moneylab/analytics/metrics.py`
  - L5a: WT 변경 ⊆ CODE_ALLOWED, 회차 디렉터리 밖 캐시 없음, WATCH_ROOT·OUT_ROOT 불변.
- B-부분검사:
  - L0b: L0a와 같은 항목.
  - L2: WO §23.1 L2 그대로.
  - L3b: WO §23.1 L3의 두 번째 명령 그대로.
  - L4b: WO §23.1 L4b 그대로.
  - L5b: CODE_ROOT 파일 목록, `__pycache__` 없음, 그리고 L5a 항목.
- C와 E2E: WO §23.1 L0–L5 그대로. L4a·L4b 명령은 바꾸지 않는다.
- 판정 기준은 WO §23.1 판정과 같다. L4b-A도 종료 코드 0, `Success`, 오류 0이다.

### 8.2 검사 1회당 호출 수

| 검사 묶음 | pytest | ruff | mypy |
|---|---|---|---|
| A-부분검사 (L1, L3a, L4a, L4b-A) | 1 | 1 | 2 |
| B-부분검사 (L2, L3b, L4b) | 1 | 1 | 1 |
| C L0–L5 (L1, L2, L3 두 명령, L4a, L4b) | 2 | 2 | 2 |
| CLEAN_COMMIT_E2E (`E2E-1`) | 2 | 2 | 2 |

### 8.3 소비의 정의

- **소비는 실제로 실행한 호출만 센다.** 실패하거나 중단된 호출도 실행했으면 소비다.
- 계획만 하고 실행하지 않은 호출은 소비가 아니다.
- 보고에서 다음 세 가지를 구분한다.
  1. **이미 실행한 호출:** 실제 소비량.
  2. **재개방으로 다시 필요한 호출:** 이미 실행한 단위 검사를, 바뀐 소스에 대해 다시 실행해야 하는 것.
  3. **아직 실행하지 않은 후속 호출:** 원래 계획에 있었고 아직 실행하지 않은 것. 재개방 비용으로 다시 세지 않는다.
- **상한은 추가 실행 권한이 아니다.** 상한에서 실제 소비를 뺀 나머지를 "남은 권한"으로 해석하지 않는다. 각 실행은 해당 gate의 승인으로만 한다.
- 검사가 실패하면 STOP이므로, 그 경로의 남은 칸은 쓰이지 않는다.

### 8.4 검사 상한 (확정)

FIX 1회 = 해당 단위 파일 수정 + 그 단위 검사 묶음 1회 재실행. fA, fB, fC ∈ {0, 1}.

```text
pytest 상한 = (1+fA)·1 + (1+fB)·1 + (1+fC)·2 + 2
ruff   상한 = (1+fA)·1 + (1+fB)·1 + (1+fC)·2 + 2
mypy   상한 = (1+fA)·2 + (1+fB)·1 + (1+fC)·2 + 2
```

| 경로 | fA | fB | fC | A | B | C | E2E | pytest/ruff/mypy |
|---|---|---|---|---|---|---|---|---|
| 기본 | 0 | 0 | 0 | 1/1/2 | 1/1/1 | 2/2/2 | 2/2/2 | 6/6/7 |
| A-FIX만 | 1 | 0 | 0 | 2/2/4 | 1/1/1 | 2/2/2 | 2/2/2 | 7/7/9 |
| B-FIX만 | 0 | 1 | 0 | 1/1/2 | 2/2/2 | 2/2/2 | 2/2/2 | 7/7/8 |
| C-FIX만 | 0 | 0 | 1 | 1/1/2 | 1/1/1 | 4/4/4 | 2/2/2 | 8/8/9 |
| FIX 모두 (확정 상한) | 1 | 1 | 1 | 2/2/4 | 2/2/2 | 4/4/4 | 2/2/2 | **10/10/12** |

- 확정 상한은 pytest 10, ruff 10, mypy 12다. E2E 2/2/2가 포함돼 있으므로 다시 더하지 않는다.
- pytest 10은 WO §23.3의 pytest 최대 8을 대체한다(§11.1).

### 8.5 재개방 비용 (기본 예산 밖)

- 아래 값은 "이미 실행한 선행 검사" 열의 검사를 **이미 실행한 경우**의 추가 호출 상한이다. 재개방을 승인할 때 함께 승인해야 쓸 수 있다.
- 호출을 세 가지로 나눈다(§8.3).
  1. **이미 실행한 호출:** 실제 소비량에 이미 들어 있다. 다시 세지 않는다.
  2. **다시 필요한 호출:** 이미 실행한 단위 검사를 바뀐 소스에 대해 다시 실행하는 것이다. 표의 "추가 상한"은 이것만 센다.
  3. **아직 실행하지 않은 후속 호출:** 원래 계획(§8.4)에 그대로 남는다. 재개방 비용이나 실제 소비량으로 다시 세지 않는다.
- 선행 검사를 아직 실행하지 않았다면 그 검사는 3에 해당하고 추가 상한에 넣지 않는다.
- 미실행 C는 재개방 비용으로도, 실제 소비량으로도 세지 않는다.

| 재개방 | 이미 실행한 선행 검사(전제) | 다시 필요한 검사 | 추가 상한 (pytest/ruff/mypy) | 넣지 않는 것 |
|---|---|---|---|---|
| A, C 시작 전 | A-부분검사, B-부분검사 | A 1회 + B 1회 | 2/2/3 | 미실행 C (원래 계획의 후속 호출로 남음) |
| A, C 도중 | A-부분검사, B-부분검사, C L0–L5 1회 이상 | A 1회 + B 1회 + C 1회 | 4/4/5 | — |
| B, C 도중 | B-부분검사, C L0–L5 1회 이상 | B 1회 + C 1회 | 3/3/3 | A-부분검사 |

## 9. 시간: E5 계정 (단계 A)

### 9.1 개설

- E5 계정은 이 문서의 설계로만 존재한다. 실제 개설은 발행본 바이트 수락(단계 A) 뒤 사용자의 별도 실행 승인으로만 한다. 개설 전에는 Ce5 gate를 포함한 어떤 gate도 시작하지 않는다.
- E5 계정은 기존 10800 s 계정(§3.1, 동결)과 14400 s 계정(동결)과 합산하지 않는다. 기존 계정의 복구·초기화·연장이 아니다.
- ERRATA 작성·검토는 넣지 않는다.

### 9.2 배분 (추정 배분이며 완료 가능성을 검증한 값이 아니다)

| gate·단위 | 수행 | 단위 한도 |
|---|---|---|
| Ce5 gate (배치 포함) | Codex | 900 s |
| E5-A | Claude | 5400 s |
| E5-B | Claude | 10800 s |
| E5-C (L0–L5) | Claude | 1800 s |
| PRECOMMIT_AUDIT·인계 | Claude | 600 s |
| Codex 커밋 전 필수 확인 | Codex | 600 s |
| COMMIT (§7.2 ①–⑦) | Codex | 900 s |
| CLEAN_COMMIT_E2E | Claude | 2700 s |
| **기본 경로 총계 한도** | | **23700 s** |
| E5-A-FIX | Claude | 1800 s |
| E5-B-FIX | Claude | 2700 s |
| E5-C-FIX | Claude | 1800 s |
| **FIX 포함 계정 상한** | | **30000 s** |

- 총계 한도는 23700 s에서 시작한다. FIX gate가 승인될 때마다 그 FIX의 단위 한도만큼 늘어나며, 최대 30000 s다. FIX가 없으면 FIX 시간을 소비한 것으로 세지 않는다.
- 선택적 Codex 구현 검토는 기본 예산에 넣지 않는다. 요청하려면 최대 1800 s의 시간 추가와 이 시간표의 변경을 별도로 승인받아야 한다.
- 단위 한도는 다른 단위로 옮기지 않는다. 남은 시간은 실행 권한이 아니다.
- 각 값은 추정이다. 특히 E5-B와 CLEAN_COMMIT_E2E의 소요는 측정 근거가 없다.

### 9.3 측정과 시각 관측

- 측정: gate마다 첫 도구 호출과 마지막 도구 호출의 UTC 관측 차이로 잰다(WO §23.3). 정상 완료 시 소비 = (종료 관측 − 시작 관측) + 1 s로 보수 집계한다.
- 포함·제외:
  - gate 사이의 승인 대기와 인계 대기는 넣지 않는다.
  - gate 안에서 생긴 사용량 제한 대기는 넣는다. 따로 빼거나 되돌려 주지 않는다.
- 시각 관측 방법 (각 gate에서 시작 1회, 정상 완료 1회. 조회와 섞지 않은 독립 호출):
  - Claude Code gate: `date -u +%Y-%m-%dT%H:%M:%SZ` (ERRATA-004 §6.2 항목 4 그대로).
  - Codex gate: PowerShell 독립 호출 `(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')`. Bash를 쓰지 않는다.
  - ERRATA-004 §7.3의 Ce4 gate 한정 문구 "수행 주체 Codex의 조회 수단은 Codex 환경 규칙을 따른다."는 자동으로 승계하지 않는다. Ce5 gate와 이후 Codex gate는 이 항목을 따른다.
- 각 gate 보고에 호출 기록표(순번, 도구, 대상, 관측된 UTC 또는 "관측하지 않음")를 넣는다.

### 9.4 한도, 미시작, 미측정 STOP

- **단위 한도와 총계 한도:** 각 gate는 자기 단위 한도를 넘지 않는다. 모든 gate의 소비·차감 합은 그때의 총계 한도(§9.2)를 넘지 않는다.
- **미시작 조건:** 다음 중 하나라도 해당하면 gate를 시작하지 않는다.
  1. E5 계정이 개설되지 않았다.
  2. 총계 한도에서 지금까지의 소비·차감을 뺀 잔여가 그 gate의 단위 한도보다 작다.
  3. 앞선 gate에 미측정 STOP이 있고, 아래 "미측정 STOP 뒤" 조건을 채우지 못했다.
  4. 앞선 순서(§7.1, §10.2)의 gate가 끝나지 않았거나 보고되지 않았다.
  5. 수행 주체의 추정으로 그 gate를 단위 한도 안에 끝낼 수 없다.
- **gate 안의 판단:** gate 안의 경과 시간은 시작·종료 외에 관측하지 않는다. 한도 판단은 추정으로 한다. 남은 시간이 부족하다고 예상되면 새 호출을 시작하지 않고 STOP한다.
- **한도 도달:** 이미 시작한 호출은 끝날 때까지 기다려 그 결과만 보고하고 STOP한다. 후속 호출을 하지 않는다. 이미 시작한 호출은 한도를 넘겨 끝날 수 있다.
- **정상 완료 후 초과 발견:** 종료 관측으로 계산한 소비가 단위 한도를 넘으면 시간 한도 도달로 기록한다. 그 gate의 결과와 기록은 보존하되 후속 gate를 시작하지 않는다. 계속하려면 새 ERRATA가 필요하다.
- **미측정 STOP:** STOP하면 종료 시각을 얻기 위한 추가 호출을 하지 않는다(ERRATA-004 §6.2 항목 6). 다음 세 값을 구분한다.
  - 실제 소비: 미측정. 0으로 처리하지 않는다.
  - 측정 불확실성: 위로 열려 있다. 이미 시작한 호출이 한도를 넘겼을 수 있다.
  - 회계상 차감: 그 gate의 단위 한도 전체. 실제 소비의 검증된 상한이 아니다.
- **미측정 STOP 뒤:** 후속 gate를 시작해 시간을 확인하지 않는다. 시각 관측이 필요하면 "시간 확인만" 하는 별도 승인을 받는다. 그 관측으로 얻는 값(관측 − 그 gate 시작 + 1 s)은 gate 사이 대기를 포함한 보수적 상한이다. 관측만으로 STOP이 해제되지 않는다. 후속 gate는 다음을 모두 채울 때만, 그 gate의 별도 승인으로 시작한다.
  - 미측정 STOP마다 별도 승인된 시각 관측이 있다.
  - 회계상 차감과 관측 상한 중 큰 값을 차감한 잔여가 후속 gate의 단위 한도 이상이다.
  - 후속 gate가 계약상 허용된다. 즉시 종료 사유로 STOP했다면 후속 gate는 없고 새 ERRATA가 필요하다.

## 10. Ce5 사슬, Ce5 gate, 식별값

### 10.1 Ce5 고정 순서 (단계 A)

1. 외부 검토: 사용자가 이 최종 검토본을 검토한다. Codex의 발행 전 계약 검토는 사용자가 요청할 때만 한다.
2. 발행: 별도 승인 시 Claude가 이 문서에서 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 발행본을 새 파일로 쓰고, `ERRATA5_SHA256`, `ERRATA5_BYTES`, `ERRATA5_BLOB`(`git hash-object --no-filters`, `-w` 없이)을 보고한다.
3. 수락: 사용자가 `ERRATA5_SHA256`과 `ERRATA5_BYTES`를 수락한다(단계 A 효력).
4. E5 계정 개설: 사용자의 별도 실행 승인(§9.1).
5. 배치: 별도 승인 시 Codex가 WT의 `docs/tasks/DIAG-M20-DD-01/ERRATA-005.md`에 발행본 바이트 그대로 둔다.
6. Ce5 gate(§10.3, Codex 수행, 별도 승인).

### 10.2 이후 gate 순서 (단계 B)

Ce5 → E5-A → (필요 시 E5-A-FIX) → E5-B → (필요 시 E5-B-FIX) → E5-C → (필요 시 E5-C-FIX) → (선택) Codex 구현 검토 → PRECOMMIT_AUDIT → Codex 커밋 전 확인 → COMMIT → CLEAN_COMMIT_E2E → 그 뒤 gate(WO·ERRATA-001 그대로).

### 10.3 Ce5 gate (`ERRATA5_FIX`, 단계 A, Codex 수행)

- PROTECTED 예외: 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-005.md`를 최초 생성하는 것 하나만 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 진입:
  - HEAD = Ce4 `ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912`, index 비어 있음
  - status는 ` M` 3줄(ERRATA-004 §2.1)과 `?? docs/tasks/DIAG-M20-DD-01/ERRATA-005.md` 1줄
  - 네 구현 파일의 원바이트 SHA-256이 ERRATA-004 §2.1 값과 같음
  - 배치 파일의 원바이트 SHA-256·바이트 = `ERRATA5_SHA256`·`ERRATA5_BYTES`
  - 활성 guard·settings가 ERRATA-004 §4.2 A1·A2 기대값과 같음
- 실행: 그 경로 하나만 경로를 명시해 `git add`, staged 검사(`A` 한 줄, `--check`, blob = `ERRATA5_BLOB`), 커밋 1회(메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-005`).
- 사후:
  - HEAD = Ce5, `cat-file -p <Ce5>` header의 `parent` 행이 정확히 하나이고 Ce4
  - `diff-tree Ce4 Ce5` = `A` ERRATA-005 한 줄
  - Ce5 tree의 WO·ERRATA-001·002·003·004 blob 불변
  - status ` M` 3줄, 네 파일 해시 불변
- 커밋 예산: Ce5 최대 1회. 수정 예산 없음. 실패하거나 중단된 커밋 시도도 소비로 센다.
- 시간: E5 계정의 Ce5 단위 한도 900 s(§9.2). 시각 관측은 §9.3의 Codex 방법을 따른다.
- 이 조항은 Ce5 gate 실행 승인이 아니다. Ce5 gate는 단계 A 효력과 E5 계정 개설 뒤 §10.4 형식의 별도 승인으로만 수행한다.

### 10.4 승인 형식 (Ce5 gate 행은 단계 A, 나머지 단계 B)

공통 승인문 첫 줄:

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 <GATE> WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912 ERRATA-005@<Ce5>
```

첫 줄 뒤에 모두 쓰는 줄 (하나라도 다르거나 빠지면 그 승인은 무효이고 STOP):

```text
WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
WO_BYTES: 86441
ERRATA_SHA256: cf1a63399f0d26da3330b4cc99e6ab891b5df6d9b7a345af866f964775c8e8c0
ERRATA_BYTES: 27559
ERRATA_BLOB: 90cca41236652ae30ad69fa6fa4e0a610d7f9255
ERRATA2_SHA256: 70ee43fc0affe6a176d4a8f3b4ff23cb9ac93b79abbac7704c7167eff72b5f7f
ERRATA2_BYTES: 38307
ERRATA2_BLOB: b9eb7a7c963ce67b30b468e3f443d5da7e643838
ERRATA3_SHA256: dfd8d179054cc4303c7ff8413f90166817051716157a1dc7a0435babefb64a6b
ERRATA3_BYTES: 38000
ERRATA3_BLOB: 3e7af268a80f6e623dbc83cac4e7270e5e0488e3
ERRATA4_SHA256: 4d27aa19244080e364f01681739f964f3af0802ca16d476069325fba51420dcc
ERRATA4_BYTES: 46009
ERRATA4_BLOB: 4a32fbf4da96271db25f11561d952ae2ee3e50be
ERRATA5_SHA256: <ERRATA5_SHA256>
ERRATA5_BYTES: <ERRATA5_BYTES>
ERRATA5_BLOB: <ERRATA5_BLOB>
EXPECTED_HEAD: <아래 표의 진입 HEAD>
```

E5 회차 승인에는 다음 한 줄을 더한다: `ROUND: <E5-A | E5-A-FIX | E5-B | E5-B-FIX | E5-C | E5-C-FIX>`.

| gate | 승인 첫 줄 | 진입 HEAD | 종료 HEAD | 수행 | 효력 |
|---|---|---|---|---|---|
| Ce5 gate `ERRATA5_FIX` | 위 형식에서 `ERRATA-005@<Ce5>`를 뺀 줄, gate 이름 `ERRATA5_FIX` | Ce4 `ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912` | `<Ce5>` | Codex | A |
| E5-A, E5-B, E5-C와 각 FIX | 위 형식, gate 이름 `IMPLEMENTATION`, `ROUND:` 줄 | `<Ce5>` | `<Ce5>` (작업 트리만 변경) | Claude | B |
| PRECOMMIT_AUDIT | gate 이름 `PRECOMMIT_AUDIT` | `<Ce5>` | `<Ce5>` | Claude | B |
| COMMIT | gate 이름 `COMMIT` | `<Ce5>` | `<Ci>` | Codex | B |
| CLEAN_COMMIT_E2E | gate 이름 `CLEAN_COMMIT_E2E` | `<Ci>` | `<Ci>` | Claude | B |
| PRECHECK, COMPUTE, INTEGRITY, SUMMARY_VIEW | 각 gate 이름 | `<Ci>` | `<Ci>` | WO·ERRATA-001 그대로 | B |

- Ce5 gate 승인문에서는 `ERRATA5_*` 세 줄을 발행본 값으로, `EXPECTED_HEAD`를 Ce4로 쓴다. Ce5 gate 승인과 이후 승인의 `ERRATA5_*` 값은 같아야 한다.
- 선택적 Codex 구현 검토와 "시간 확인만" 승인은 gate가 아니다. 사용자가 채팅에서 별도로 요청·승인한다.

### 10.5 `diag_run.py` 인자와 `ATTEMPT_RESERVED` (단계 B)

- 기존 `errata_*`, `errata2_*`, `errata3_*`, `errata4_*`의 의미는 바꾸지 않는다.

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce5 | ERRATA-005 커밋 | `--errata5-commit` | `errata5_commit` | Ce5 gate 사후 조건, D2 parent(Ci) |
| `ERRATA5_SHA256` | 발행본 원바이트 SHA-256 | `--errata5-sha256` | `errata5_sha256` | 발행 보고, 수락, Ce5 gate 진입, D2 |
| `ERRATA5_BYTES` | 발행본 바이트 수 | `--errata5-bytes` | `errata5_bytes` | 같음 |
| `ERRATA5_BLOB` | `git hash-object --no-filters <발행본>` | `--errata5-blob` | `errata5_blob` | 발행 보고, Ce5 gate staged·committed blob, D2 |

- 스키마: `moneylab.diag_m20_dd_01.attempt/6`를 채택한다. attempt/5의 키 전체와 의미를 그대로 두고 위 네 키를 더한다. `contract_commit` = C1은 유지한다.
- 인자가 하나라도 없거나, 형식이 틀리거나, 승인값과 다르면 STOP한다.

### 10.6 Ci 사슬과 D2 (단계 B)

- DIAG_BASE → C1 → Ce → Ce2 → Ce3 → Ce4 → Ce5 → Ci. Ce5의 유일한 부모는 Ce4, Ci의 유일한 부모는 Ce5다.
- `diff(Ce4, Ce5)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-005.md`}, 상태 `A` 하나.
- `diff(Ce5, Ci)` ⊆ CODE_ALLOWED.
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001, ERRATA-002, ERRATA-003, ERRATA-004, ERRATA-005} ∪ `diff(Ce5, Ci)`.
- D2 부모 사슬: Ci→Ce5, Ce5→Ce4, Ce4→Ce3, Ce3→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE. 대상 커밋 각각에 대해 `cat-file -p <x>` 조회 성공, header의 `parent ` 행이 정확히 하나, 그 SHA = 기대 부모. 하나라도 어긋나면 STOP.
- D2 diff 규칙: 기존 항목에 `diff(Ce4, Ce5)` = {ERRATA-005}, `diff(Ce5, Ci)` ⊆ CODE_ALLOWED를 쓴다.
- D2 문서 식별: 기존 다섯 항목 + ERRATA-005: Ci tree의 blob = `ERRATA5_BLOB`, `cat-file -p` SHA-256 = `ERRATA5_SHA256`, 길이 = `ERRATA5_BYTES`.
- 식별값 대응: Ce4(`--errata4-commit`)는 D2 parent(Ce5), Ce5(`--errata5-commit`)는 D2 parent(Ci)에서 확인한다. 각 문서의 sha256·bytes·blob은 Ci tree에서 확인한다.

## 11. 조항별 대체와 유지

### 11.1 대체

| 대상 조항 | 기존 내용 | ERRATA-005 대체 내용 | 효력 |
|---|---|---|---|
| ERRATA-004 §5 (시간) | 10800 s 계정 계속 사용, 이후 모든 gate 소비를 이 계정에서 차감 | §3.1: 10800 s 계정 동결(기록·불확실성 보존). §9: E5 계정(개설은 별도 승인) | A |
| ERRATA-004 §6.2 항목 4 (시각 관측) | `date -u …` 독립 호출로만 | §9.3: Claude gate는 그대로, Codex gate는 PowerShell UTC 독립 호출. Ce4 한정 문구는 승계하지 않음 | A |
| ERRATA-004 §6.2 항목 6 (STOP 뒤 미측정) | 미측정, 차감값은 사용자 결정 | 그대로 두고 §9.4의 구분(실제 소비·불확실성·회계상 차감)과 "미측정 STOP 뒤" 조건을 더함 | A |
| ERRATA-004 §7.1 Ci 사슬 | … → Ce4 → Ci, `diff(Ce4, Ci)` ⊆ CODE_ALLOWED | §10.6 | B |
| ERRATA-004 §7.4 수행 주체 표 | Claude·Codex 담당 (Ce4 기준) | §7.1 표. Ce5 배치·커밋 행은 A | Ce5 부분 A, 나머지 B |
| ERRATA-004 §7.4 Ci 인계 순서 항목 5 | "COMMIT gate에서 `srcpin`을 대조하고 Ci를 커밋" | §7.2 ①–⑦ (커밋 뒤 `SHA256SUMS.txt` 작성과 `srcpin` 최초 고정) | B |
| ERRATA-004 §7.5 인자·`ATTEMPT_RESERVED` | attempt/5 | §10.5: attempt/6, `--errata5-*`, `errata5_*` | B |
| ERRATA-004 §7.6 승인 형식·gate별 HEAD | `ERRATA-004@<Ce4>`, 진입 `<Ce4>` | §10.4 | Ce5 gate 행 A, 나머지 B |
| ERRATA-004 §7.6 "COMMIT 진입" 행 | 그 밖의 조건과 "`srcpin` 1회 일치(WO §7.3.3)" | §7.2 COMMIT 진입 조건. 커밋 전 `srcpin` 일치는 진입 조건이 아니고, `srcpin`은 §7.2 ⑥에서 최초 고정 | B |
| ERRATA-004 §7.6 D2 행들 | Ci→Ce4 …, ERRATA-004 문서 식별 | §10.6 | B |
| ERRATA-004 §8 (회차·검사) | 재개 회차 1, FIX 회차 1, 검사 2+2+E2E 2 | §8: E5 회차, FIX 단위별 1, 상한 10/10/12 | B |
| ERRATA-004 §9 (남은 구현) | 단일 재개 회차 | §5–§7: A(R1–R7, R10, R11), B(R8, R12–R14), C(R9) | B |
| ERRATA-002 §9.4 "COMMIT" 진입 | "… `srcpin` 1회 일치(WO §7.3.3)" | §7.2 COMMIT 진입 조건 | B |
| ERRATA-002 §9.1 표의 회차 명칭 | "4회차", "5회차" | 단위 회차(E5-A·E5-B·E5-C)와 그 FIX 회차로 읽는다. 수정 가능 목록에 L4b-A 오류를 더한다(§13.1) | B |
| WO §23.1 | L0–L5 | A·B 부분검사(§8.1)를 더한다. C와 E2E는 원래 형식 그대로 | B |
| WO §23.3 pytest·라운드·FIX | pytest 최대 8, 라운드 최대 3, FIX 2 | §8.4 상한 10/10/12, E5 회차와 단위별 FIX 1 | B |
| WO §24 COMMIT 행 | add → Ci 커밋 → SUMS → `srcpin` → 보고 | §7.2 ①–⑦ (순서는 같고, ①의 불변 확인과 ③의 staged 검사를 명시) | B |
| WO §6.5 CODE_ROOT `SHA256SUMS.txt`와 WO §13 D3 | 형식(`<sha256>  <name>` 줄, 이름순, LF, ASCII)과 COMMIT 작성만 정하고 기재 대상을 열거하지 않음. D3는 "줄마다 해시가 일치" | §7.2 ⑤: WO 형식 규칙은 그대로 두고, 대상(세 파일, `SHA256SUMS.txt` 자신 제외), 소문자 원바이트 SHA-256, 파일명 표기, 3줄 순서, 마지막 줄 LF·BOM·빈 줄 규칙, 새 파일 전용 작성과 W_B 일치 조건을 보충한다. D3의 줄별 대조는 이 정의의 3줄에 적용한다. `srcpin` 규칙은 바꾸지 않는다 | B |

### 11.2 유지

- WO §4–§22의 사양, C와 CLEAN_COMMIT_E2E에서 쓰는 WO §23.1 L0–L5 원래 형식과 판정, WO §23.2의 E2E 실패 처리, §25 STOP 조건, §26 보존, §27 증거 등급.
- ERRATA-001–003의 요구사항 R1–R14.
- ERRATA-002 §9.1의 즉시 종료 사유 목록.
- ERRATA-004 §4(검증된 진입 조회 명령, 기대 HEAD만 `<Ce5>`로 바꿔 읽음), §6.1·§6.2 항목 1–3·5·7, 종료 코드 표기 (b), §8.3 Codex 구현 검토의 선택 조항과 기록 방식.
- `srcpin` 한도: COMMIT 1, CLEAN_COMMIT_E2E 1. 자동 재실행 없음.
- Ci 1회, C1 1회(소비됨).

## 12. 증거 기록 (단계 B)

- 실행 증거는 채팅 보고로 한다. 새 증거 폴더는 만들지 않는다.
- 증거 등급(GIT_VERIFIABLE, CLAUDE_REPORTED, INDEPENDENT)을 값마다 붙인다. Claude가 실행한 결과를 INDEPENDENT로 쓰지 않는다. Codex의 보고는 Codex 보고값으로 표시한다.

## 13. 실패 처리 (단계 B)

### 13.1 분류

| 분류 | 해당 | 처리 |
|---|---|---|
| 수정 가능한 검사 실패 | L1·L2의 시험 실패·오류, L3(L3a·L3b 포함) ruff 위반, L4a·L4b·L4b-A mypy 오류 | 즉시 STOP·보고. 사용자가 해당 단위의 FIX gate(E5-A-FIX, E5-B-FIX, E5-C-FIX)를 별도로 승인하면 1회 진행 |
| 즉시 종료 사유 | ERRATA-002 §9.1 목록(병렬 도구 호출, guard DENY, 권한 거절, hook 오류, CODE_ALLOWED 밖·PROTECTED 변경, 예상 밖 untracked, 식별값·해시·계보 불일치, L0 import 위치 불일치·`SRC_*` 실패, 시간 한도 도달·잔여 부족 미시작, 예산 초과, Codex 구현 검토 지적, E2E 실패, 계약 모순)과 다음: hook 시간 초과, L0·L5의 필수 조건·보존·범위·동일성 검사 실패, PRECOMMIT_AUDIT 실패, Codex 커밋 전 확인 불일치, COMMIT 실패, 진입값 불일치 | 즉시 STOP. FIX를 쓰지 않는다. 해당 gate 종료. 계속하려면 새 ERRATA |
| FIX 회차 실패 | 분류와 관계없이 | 그 단위의 FIX가 남아 있지 않으므로 종료. 계속하려면 새 ERRATA |

- pytest·ruff·mypy 버전 차이는 보고만 하고 STOP 사유로 삼지 않는다(WO §23.1 L0 그대로).
- Python 버전은 기존 계약대로 보고 항목이다. 판정 기준이 원문에서 확인되지 않았다는 이유만으로 새로운 실패 기준을 만들지 않는다.
- FIX를 진행하려면 §9.4의 미시작 조건(미측정 STOP 뒤 조건 포함)도 채워야 한다.
- "같은 사유 재발"(ERRATA-002 §9.2)은 기록용으로만 쓴다. FIX 회차 실패는 재발 여부와 관계없이 그 단위를 종료한다.

### 13.2 공통

- 검사 실패: 즉시 STOP. 자동 수정, 재실행, 되돌리기 없음.
- 시간 부족 예상: 새 호출을 시작하지 않고 STOP. 부분 편집은 되돌리지 않는다. STOP 이후 상태 확인 호출은 다음 승인 뒤에 한다.
- DENY, 권한 거절, hook 오류, hook 시간 초과: 즉시 STOP. 다른 도구나 변형 명령으로 재시도하지 않는다. guard·settings를 바꾸거나 우회하지 않는다.
- 뒤 단위가 실패해도 앞 단위의 기록은 그대로 남는다. 최종 판정은 C에서 `<F>`에 대해 실행한 결과로만 한다.

## 14. 남은 단계

1. 사용자의 최종 검토본 검토(선택: Codex 발행 전 계약 검토).
2. 발행본 생성(별도 승인), 바이트 수락, E5 계정 개설(별도 승인), 배치(별도 승인), Ce5 gate(별도 승인).
3. 이후 각 gate의 별도 승인(§10.2).
