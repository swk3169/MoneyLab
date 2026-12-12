# ERRATA-008: DIAG-M20-DD-01 — ruff 실행 방식 명확화, E5-A 시간·검사 전 확보분, Ce8 사슬 연결

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-008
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
PRIOR_ERRATA5: docs/tasks/DIAG-M20-DD-01/ERRATA-005.md (STATUS ACCEPTED)
PRIOR_ERRATA5_SHA256: d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef
PRIOR_ERRATA5_BYTES: 54410
PRIOR_ERRATA5_BLOB: 38755a8797b06b5e70a7db59855ca20ab5486d78
PRIOR_ERRATA6: docs/tasks/DIAG-M20-DD-01/ERRATA-006.md (STATUS ACCEPTED)
PRIOR_ERRATA6_SHA256: d53d65eac8773ed13b99aa374c90274ea274026c46c92c05de86af48e378ac81
PRIOR_ERRATA6_BYTES: 30642
PRIOR_ERRATA6_BLOB: 1470970798897a7c864642cf1bec0aee16559821
PRIOR_ERRATA7: docs/tasks/DIAG-M20-DD-01/ERRATA-007.md (STATUS ACCEPTED)
PRIOR_ERRATA7_SHA256: 110f5ad413981ad1dda9db064e2b5a36739d4d017f91ca073e78a99a7f35ca24
PRIOR_ERRATA7_BYTES: 46916
PRIOR_ERRATA7_BLOB: 26c8464e5adcc3480b70ba721c137e7a46e1b723
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
C1: ee677cccc8777385087a76e17aaa8d3fda25b786
CE: 77d066349e38852adb01a218c02b13031ea356db
CE2: 2ec6bc8378a4a5ce27c7086347e3eaca7f564138
CE3: d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386
CE4: ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912
CE5: 780649656c3ae27f27e14e3ec7a33ef8cad873ce
CE5_TREE: 35c9f97a2b372e6e9bd7ba56a7fa84861c0e39f6
CE6: 08b156bbcb13d98ed8184f441c9d635760a6163b
CE6_TREE: b97a3d4da0371d67f2abcdf72fb27fae88558a3c
CE7: cea22ad328ac5c95205ca2bda830d2f0608f3c2e
CE7_TREE: 920b3f98142bb76d59d469d394f29822e2436566
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-008.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
DRAFTED: 2026-12-12 (Claude, 발행 전 최종 검토본)
SUPERSEDES_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-008.PROPOSED.md (SHA-256 45b338efc7f7a7f2d14b8593b44b384759e95fc1c9375dc9a86d8292be9fcf50, 35804 B, 보존)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 발행 전 최종 검토본(`PROPOSED`)이다. 다음 어느 것의 권한도 주지 않는다: 시간 확대 적용, 발행, 배치, Ce8 커밋, E5-A 시작, 검사 실행, 구현, 시험, stage, commit.
- CE5–CE7과 각 tree, ERRATA-007의 발행본 식별값과 Ce7 사후 상태는 Codex의 gate 보고값이다(Codex 보고값). 이 문서 작성에서 DIAG 저장소의 상태·해시·시각·프로세스를 조회하지 않았다.
- 계약 조항의 출처를 구분한다.
  - 직접 읽은 원문: 이 문서 준비 중 같은 대화에서 Read·Grep으로 읽은 WO §7, §23; ERRATA-005 §8.1–§8.2, §9.4, §10.4, §13; ERRATA-006 §3–§6.3; ERRATA-007 발행본 전체(발행 회차에 끝까지 읽음).
  - 재인용: 그 밖에 이 문서가 인용하는 조항(ERRATA-004의 각 조항, ERRATA-005 §3, §5–§7, §8.4–§8.5, §9.1–§9.3, §10.2–§10.3, §10.5–§10.6, ERRATA-006 §2.2·§7 등)은 ERRATA-007의 인용을 통해 재인용한 것이다. 이 문서 작성에서 그 원문을 직접 확인하지 않았다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce8>`, `<CE8_TREE>`, `<ERRATA8_SHA256>`, `<ERRATA8_BYTES>`, `<ERRATA8_BLOB>`, `<Ci>`, `<CI_TREE>`, `<F>`.

## 1. 지위, 효력, 우선순위

- ACCEPTED ERRATA는 번호 순으로 적용하고 뒤 번호가 앞선다. 이 문서가 ACCEPTED가 되면 §9.1에 나열한 조항을 바꾼다.
- 이 문서는 상위 규칙(안전·도구 제약, 저장소 절대 규칙, guard·settings)을 바꾸지 못한다.
- 이 문서는 ERRATA-007 단계 B 효력(Ce7 사후 조건 충족, Codex 보고)을 전제로 한다.
- 이 문서가 바꾸는 것은 세 가지뿐이다: ruff 실행 방식(§5), E5-A 단위 한도와 검사 전 확보분(§3, §4), Ce8 배치와 그 연결(§7, §8). 그 밖의 요구사항·예산·역할·STOP 규칙은 바꾸지 않는다(§9.2).

### 1.1 단계 구분

| 단계 | 의미 | 생기는 효력 | 생기지 않는 것 |
|---|---|---|---|
| 1. 초안·최종 검토본 작성 | 이 문서(`PROPOSED`)를 쓴다 | 없음 | 효력, 실행 권한 |
| 2. 조건 확정 | 사용자가 문서 조건을 확정한다 | 내용이 정해진다 | 효력, 실행 권한 |
| 3. 발행본 생성 | 별도 승인 시 Claude가 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 새 파일을 쓰고 `ERRATA8_SHA256`·`ERRATA8_BYTES`·`ERRATA8_BLOB`을 보고한다 | 없음 | 효력, 실행 권한 |
| 4. 발행본 바이트 수락 | 사용자가 `ERRATA8_SHA256`·`ERRATA8_BYTES`를 수락한다 | **단계 A 효력**: §2(승계), §3의 단계 A 산식, §7(Ce8 gate: 최초 배치 예외, 역할, 커밋 예산, 시간, 승인 형식, 시각 관측), §9.1의 효력 A 행 | Ce8 gate 실행, E5-A 시작 |
| 5. Ce8 gate 승인과 수행 | 별도 승인된 Ce8 gate를 Codex가 수행한다(§7) | 없음(사후 조건 충족 전) | 단계 B 효력 |
| 6. Ce8 사후 조건 충족 | §7.4의 사후 조건이 모두 충족된다 | **단계 B 효력**: §3의 단계 B 산식(E5-A 증가분), §4, §5, §8, §9.1의 효력 B 행 | E5-A 시작 |
| 7. E5-A 재승인 | 사용자가 새 조건의 E5-A를 별도로 승인한다(§8.2의 §10.4 행 형식) | 승인된 E5-A 하나의 실행. 수행 주체의 진입 판단(ERRATA-005 §9.4, ERRATA-006 §5.2, ERRATA-007 §5.1)을 거친다 | 다른 gate의 실행 |

- 순환 방지: Ce8 gate 수행에 필요한 조항(최초 배치 예외, 수행 주체, 커밋 예산, 단위 한도 900 s와 그 총계 반영, 승인 형식, 시각 관측)은 모두 단계 A에서 효력이 생긴다.
- Ce8 고정만으로 E5-A 미시작 상태가 해제되지 않는다(§2.2).

## 2. 승계 (단계 A)

### 2.1 시간 기록

- 기존 10800 s 계정: 누적 1334 s + U + T6, 잔여 9466 s − U − T6. U·T6 미측정. 동결 상태와 모든 불확실성, T5 실제 미측정과 승인된 273 s 차감, 14400 s 계정 기록을 그대로 보존한다(ERRATA-005 §3).
- E5 계정 누적 662 s를 그대로 승계하고 초기화하지 않는다. 출처 구분:
  - Ce5 gate 257 s: Codex 실행·보고(2026-12-12T07:47:44Z–07:52:00Z, ERRATA-007 §2.1).
  - Ce6 gate 196 s: Codex 직접 보고값(ERRATA-007 §2.1).
  - Ce7 gate 209 s: Codex 실행·보고값(사용자 정정 기록에 따름).
  - 누적 662 s(= 257 + 196 + 209)와 기본 잔여 30238 s: Codex 보고값(Ce7 완료 인계, E5-A 승인문 인계).
- 이 문서 작성·검토·발행은 시간 계정에 넣지 않는다(ERRATA-005 §9.1).

### 2.2 E5-A 미시작 상태와 판단 기록 (CLAUDE_REPORTED)

- ERRATA-006 §2.2와 ERRATA-007 §2.2의 기록을 그대로 보존한다.
- 2026-12-12 E5-A 승인(`ERRATA-007@cea22ad328ac5c95205ca2bda830d2f0608f3c2e`, `ROUND: E5-A`)에 대해 Claude는 도구 호출 없이 미시작으로 판단했다. E5-A 소비는 0이다. 제시한 근거: L3a 포그라운드 실행의 종료 코드 증거 적합성 미확인, 한도 내 완료 가능성 미확인(참고 기록인 다른 작업의 pytest 5381.39 s), L0a 명령 형식 미확인.
- 이후 채팅 설계와 제한된 원문 읽기(WO §7, §23; ERRATA-005 §8.1, §9.4, §13)를 거쳤다. 그 결과 L0a는 기존 계약 안에서 구체화할 수 있다고 판단했고(§6), 이 문서는 ruff와 시간만 바꾼다.
- 위 미시작 근거 중 "완료 가능성을 확인할 수 없다"는 ERRATA-005 §9.4 미시작 조건 5("수행 주체의 추정으로 그 gate를 단위 한도 안에 끝낼 수 없다")와 같은 조건이 아니다. 이 구분을 기록으로 남긴다.
- 작성 절차 기록: 기준 초안(`ERRATA-008.PROPOSED.md`)은 기존 파일이 있으면 거부하는 새 파일 전용 열기(Python `open(경로, 'xb')`)로 자리표시 한 줄만 담아 만든 뒤, 같은 파일의 그 한 줄을 Edit 도구로 본문 전체로 바꿔 작성했다. 본문의 보호 경로 문자열을 쓰기 명령과 한 Bash 호출에 섞지 않기 위한 방식이다.
- 사용자는 2026-12-12 위 방식이 본문 전체를 새 파일 전용 쓰기로 작성한 방식과 다르다는 한계를 확인하고, 그 작성 건에 한해 수락했다. 실제 기존 파일 덮어쓰기나 guard 우회가 있었다고 단정하지 않는다. 이 수락은 이후 쓰기의 조건을 면제하지 않으며, 그 작성 방식이 당시 승인 조건을 완전히 충족한 것으로 바꾸어 적지 않는다.
- 이 최종 검토본(`ERRATA-008.PROPOSED-final.md`)은 기준 초안의 바이트에 정정을 적용한 본문 전체를 새 파일 전용 열기(Python `open(경로, 'xb')`)로 한 번 작성했다.

## 3. 시간 변경 설계

| 항목 | 기존 값 (ERRATA-007 단계 B) | ERRATA-008 값 | 효력 |
|---|---|---|---|
| Ce8 gate (배치 포함, Codex) | — | 900 s (신규) | A |
| E5-A (Claude) | 10800 s | 14400 s (ΔA = +3600 s) | B |
| 그 밖의 단위 한도(Ce5 900, Ce6 900, Ce7 900, E5-B 10800, E5-C 1800, PRECOMMIT_AUDIT·인계 600, Codex 커밋 전 확인 600, COMMIT 900, CLEAN_COMMIT_E2E 2700, E5-A-FIX 1800, E5-B-FIX 2700, E5-C-FIX 1800) | ERRATA-005 §9.2, ERRATA-006 §3.1, ERRATA-007 §3 | 변경 없음 | — |

```text
단계 A (ERRATA-008 발행본 바이트 수락 뒤)
  기본 총계        = 30900 + 900          = 31800 s
  FIX 포함 최대한도 = 37200 + 900          = 38100 s
  기본 잔여        = 31800 − 662          = 31138 s  (Ce8 gate 전)

단계 B (Ce8 사후 조건 충족 뒤)
  기본 총계        = 31800 + 3600         = 35400 s
  FIX 포함 최대한도 = 38100 + 3600         = 41700 s
  기본 잔여        = 35400 − 662 − c8
  c8 = Ce8 gate 실제 소비. 미측정 STOP이면 회계상 차감(900 s)
```

- 14400 s와 900 s는 실측으로 검증된 완료 상한이 아니다. 불확실성을 감수한 실행 한도다. 900 s의 근거는 같은 수행 주체·같은 절차의 Ce5 257 s, Ce6 196 s, Ce7 209 s(모두 Codex 보고값)다.
- L1(저장소 pytest), L4a·L4b-A(mypy)의 DIAG 소요는 미측정이다. 다른 작업의 pytest 5381.39 s는 참고 기록이며 DIAG 실측이 아니다.
- FIX 시간은 ERRATA-005 §9.2·ERRATA-006 §3.1 그대로 각 FIX gate가 승인될 때 그 FIX의 단위 한도만큼 기본 총계에 더한다. FIX 포함 최대한도는 그 상한이며 실행 권한이 아니다.
- 미측정 STOP은 ERRATA-005 §9.4 그대로 실제 소비(미측정, 0으로 처리하지 않음), 측정 불확실성(위로 열림), 회계상 차감(단위 한도 전체)을 구분한다.
- 검사 상한 pytest 10, ruff 10, mypy 12(ERRATA-005 §8.4)와 재개방 비용(§8.5), 선택적 Codex 구현 검토의 시간 규칙은 바꾸지 않는다.
- 단위 한도는 다른 단위로 옮기지 않는다. 남은 시간은 실행 권한이 아니다.

### 3.1 E5-A 내부 계획값 (구속 한도가 아님)

ERRATA-006 §3.3의 표를 다음으로 바꾼다.

| 구분 | 계획값 |
|---|---|
| 진입 대조, 계약·소스 읽기, 설계 판단, 편집 (작업 소계) | 7200 s |
| 검사·동결 보고 확보분 (L0a, L1, L3a, L4a, L4b-A, L5a, A 동결 보고, 종료 관측) | 7200 s |
| 합계 | 14400 s |

- 이 표는 계획값이다. 작업 소계의 내부 배분은 정하지 않는다. 구속력이 있는 것은 §4의 검사 전 판단 기준(확보분 7200 s)뿐이다.

## 4. E5-A 검사 전 판단 (단계 B)

ERRATA-006 §4.2를 다음으로 바꾼다.

- A 잔여 = 14400 − (검사 전 관측 − 시작 관측 + 1 s).
- A 잔여 < 7200 s이면 A-부분검사를 시작하지 않고 STOP한다. 시간 부족 예상 STOP으로 기록한다(ERRATA-005 §13.1 즉시 종료 사유).
- 7200 s는 계획상 확보분(§3.1)이며 충분성이 검증된 값이 아니다. A 잔여가 7200 s 이상이어도 완료를 보장하지 않는다. 검사 도중 시간 부족이 예상되면 ERRATA-005 §9.4 그대로 새 호출을 시작하지 않고 STOP한다.

유지:

- 관측 순서와 횟수(ERRATA-006 §4.1): 시작 관측 → 진입 대조·읽기·편집 → 검사 전 관측 → A-부분검사 → A 동결 보고 → 정상 종료 관측. 최대 3회. 명령 `date -u +%Y-%m-%dT%H:%M:%SZ`.
- STOP 시 소비 측정(ERRATA-006 §4.3)과 ERRATA-007 §8의 경로.
- 미시작 조건(ERRATA-005 §9.4): 조건 5는 "수행 주체의 추정으로 그 gate를 단위 한도 안에 끝낼 수 없다"이다. 완료 가능성의 입증이나 보장을 요구하는 조건으로 바꾸지 않는다.
- 도구 적합성 확인(ERRATA-006 §5.2, ERRATA-007 §5.1)은 시간 조건과 별개로 유지한다.
- 시간 부족 예상·한도 도달·정상 완료 후 초과 발견은 ERRATA-005 §9.4·§13.1 그대로 즉시 종료 사유다. FIX로 연결하지 않으며, 계속하려면 새 ERRATA가 필요하다.

## 5. ruff 실행 방식 (단계 B)

### 5.1 변경

ERRATA-007 §5.1 표의 ruff 행을 다음으로 바꾼다.

| 검사 | 실행 방식 |
|---|---|
| ruff (L3a, L3b, L3 두 명령) | 포그라운드 또는 비동기(`run_in_background`) 중 수행 주체가 그 검사의 시작 호출 전에 정한다 |

- 적용 범위: A·B·C·각 FIX 회차·CLEAN_COMMIT_E2E의 ruff 검사.
- 선택한 방식은 그 검사의 시작 호출 전에 채팅에 기록한다.
- 선택한 방식에 대해 ERRATA-006 §5.2의 사용 전 적합성 확인과 ERRATA-007 §5.1 첫째 항을 그대로 거친다. 확인할 수 없으면 그 검사를 시작하지 않고 STOP한다(FIX 없음).
- 시작 호출을 제출한 뒤에는 방식을 바꿔 다시 실행하지 않는다. 자동 재실행 금지(ERRATA-006 §5.3, ERRATA-007 §6.3)는 그대로다.

### 5.2 유지

- 검사 본문(WO §23.1 L3, ERRATA-005 §8.1)과 CWD 형식(ERRATA-007 §4.1, 본문 뒤 추가 금지).
- 판정 기준(WO §23.1 "L3은 위반 0이다")과 필수 증거(ERRATA-007 §6.1: 종료 코드 0, 위반 0을 나타내는 ruff 출력).
- 종료 코드의 대상(ERRATA-007 §6.2): 도구가 그 호출의 종료 코드를 명시적으로 보고해야 한다.
- 제출 소비(ERRATA-007 §5.3), 같은 실행 관측 최대 4회(§5.4), 하네스 출력 경로 조건(§7.4), 정상·STOP 경로(§8).
- 검사 상한 ruff 10(ERRATA-005 §8.4).
- pytest·mypy의 기본 방식(비동기)은 바꾸지 않는다.

### 5.3 한계

- 비동기 실행이 필요한 증거의 확보를 보장하지 않는다. 비동기 완료 알림에 담긴 종료 코드는 과거 관측 1건에서 셸 전체의 종료 코드였다(ERRATA-007 §13.1). 그 값이 ruff의 종료 코드로 인정되는지는 ERRATA-007 §6.2의 세 조건으로만 판단한다.
- 종료 코드가 관측되지 않으면 성공으로 추정하지 않는다. 증거 부족(ERRATA-007 §6.3)이다.
- 포그라운드 반환이 성공 시 종료 코드를 명시하는지는 미확인이다.

## 6. L0a 판단 기록 (변경 없음)

- L0a의 항목은 ERRATA-005 §8.1 그대로다: WO §23.1 L0 중 Python 버전, §7.3.1 import 위치, WT HEAD·tree·status, pytest·ruff·mypy 버전.
- 이 항목은 WO §7.1의 `PY`, WO §7.2의 환경(`PYTHONPATH`, `PYTHONDONTWRITEBYTECODE=1`, `-P -B`, `-I` 금지)으로, CWD에 의존하지 않는 읽기 전용 명령(`git -C <WT>`, `-P`로 현재 디렉터리를 `sys.path`에 넣지 않는 Python)으로 구체화할 수 있다고 판단했다. 구체적인 명령안은 채팅 기록이며 이 문서의 계약 문자열이 아니다.
- 이 문서는 L0·L0a·L0b에 새 CWD 형식이나 추가 도구 권한을 주지 않는다. ERRATA-007 §4.3("L0에 §4.1 형식을 적용하지 않는다")은 그대로다.
- 버전 차이는 보고만 하고 STOP 사유로 삼지 않는다(WO §23.1 L0, ERRATA-005 §13.1). import 위치 불일치는 즉시 종료 사유다.
- 미확인: WO §5.1 정규화 경로의 비교 방식, `moneylab.runwatch.__main__` import의 부작용 여부.

## 7. Ce8 gate (`ERRATA8_FIX`, 단계 A, Codex 수행)

### 7.1 범위와 예산

- Ce8는 ERRATA-008 배치용 계약 커밋이다. 구현 커밋이 아니다.
- PROTECTED 예외: 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-008.md`를 최초 생성하는 것 하나만 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 수행 주체: Codex. 커밋 예산: Ce8 최대 1회. 수정 예산 없음. 실패하거나 중단된 커밋 시도도 소비로 센다.
- 시간: E5 계정의 Ce8 단위 한도 900 s(§3). 시각 관측은 ERRATA-005 §9.3의 Codex 방법(PowerShell `(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')` 독립 호출)을 따른다.
- 이 조항은 Ce8 gate 실행 승인이 아니다. Ce8 gate는 단계 A 효력 뒤 §7.5 형식의 별도 승인으로만 수행한다.

### 7.2 진입 조건 (배치 전)

- HEAD = Ce7 `cea22ad328ac5c95205ca2bda830d2f0608f3c2e`, HEAD tree = `920b3f98142bb76d59d469d394f29822e2436566`, branch `codex/diag-m20-dd-01`, index 비어 있음.
- status는 ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_explore_1m.py` 3줄뿐이고 untracked 없음.
- 배치 대상 `docs/tasks/DIAG-M20-DD-01/ERRATA-008.md`가 없음.
- 네 구현 파일의 원바이트 SHA-256·바이트가 ERRATA-004 §2.1 값과 같음. 참고(Ce7 완료 인계의 Codex 보고값): `metrics.py` `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` 16090, `explore_1m.py` `43554ca88bb3559e0bf1f0f4ac360285de43b0639a66721c56453ca43aef05b9` 90892, `tests/test_explore_1m.py` `dbed2ce70858e3edce4fd8c4a6fd27933a72d5704ecdabe16a11898921d10b54` 66971, `tests/test_metrics.py` `ca804c70469c53be726aa30f2bd1111a64660157158e98bb388b3560191613d5` 1577.
- 배치 원본(수락된 발행본)의 원바이트 SHA-256·바이트 = `ERRATA8_SHA256`·`ERRATA8_BYTES`.
- 활성 guard·settings가 ERRATA-004 §4.2 A1·A2 기대값과 같음(참고: guard `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e`, settings `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e`, Codex 보고값).
- 하나라도 다르면 덮어쓰거나 고치지 않고 STOP한다.
- 순서 명시: ERRATA-006 §6.2와 ERRATA-007 §9.2는 배치 파일의 untracked 줄과 해시를 진입 조건에 함께 적었다. Ce8에서는 배치 전 진입 조건(이 절)과 배치 직후 확인(§7.3 2단계)을 나눈다. 과거 gate의 기록과 판단은 바꾸지 않는다.

### 7.3 배치·stage·커밋

1. 배치: 수락된 발행본 바이트 그대로 대상 경로에 새 파일 전용 방식으로 둔다. 대상이 이미 있으면 STOP한다.
2. 배치 직후 확인: status = §7.2의 ` M` 3줄 + `?? docs/tasks/DIAG-M20-DD-01/ERRATA-008.md` 1줄, 배치 파일의 원바이트 SHA-256·바이트 = `ERRATA8_SHA256`·`ERRATA8_BYTES`. 다르면 고치지 않고 STOP한다.
3. stage: 그 경로 하나만 경로를 명시해 `git add`한다(`git add .`, `git add -A` 금지).
4. staged 검사: `diff --cached --name-status`가 `A docs/tasks/DIAG-M20-DD-01/ERRATA-008.md` 한 줄, `diff --cached --check` 통과, staged blob = `ERRATA8_BLOB`.
5. 커밋 1회. 메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-008`.

### 7.4 사후 조건

- HEAD = `<Ce8>`. `cat-file -p <Ce8>` header의 `parent` 행이 정확히 하나이고 값이 Ce7 `cea22ad328ac5c95205ca2bda830d2f0608f3c2e`.
- `diff-tree Ce7 Ce8` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-008.md` 한 줄.
- Ce8 tree의 committed blob: `ERRATA-008.md` = `ERRATA8_BLOB`.
- Ce8 tree의 기존 계약 blob 8개 불변: `WORK_ORDER.md` `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891`, `ERRATA-001.md` `90cca41236652ae30ad69fa6fa4e0a610d7f9255`, `ERRATA-002.md` `b9eb7a7c963ce67b30b468e3f443d5da7e643838`, `ERRATA-003.md` `3e7af268a80f6e623dbc83cac4e7270e5e0488e3`, `ERRATA-004.md` `4a32fbf4da96271db25f11561d952ae2ee3e50be`, `ERRATA-005.md` `38755a8797b06b5e70a7db59855ca20ab5486d78`, `ERRATA-006.md` `1470970798897a7c864642cf1bec0aee16559821`, `ERRATA-007.md` `26c8464e5adcc3480b70ba721c137e7a46e1b723`.
- status ` M` 3줄(§7.2와 같은 세 파일), untracked 없음, index 비어 있음.
- 네 구현 파일의 원바이트 SHA-256·바이트 불변(ERRATA-004 §2.1).
- 활성 guard·settings 불변(ERRATA-004 §4.2 A1·A2).
- 실패 시 amend, reset, 복원, 재커밋으로 정리하지 않는다. 현재 상태와 기록을 보존하고 STOP한다.

### 7.5 Ce8 gate 승인 형식 (단계 A)

첫 줄:

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 ERRATA8_FIX WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912 ERRATA-005@780649656c3ae27f27e14e3ec7a33ef8cad873ce ERRATA-006@08b156bbcb13d98ed8184f441c9d635760a6163b ERRATA-007@cea22ad328ac5c95205ca2bda830d2f0608f3c2e
```

첫 줄 뒤의 필수 줄(ERRATA-005 §10.4의 줄 전체에 `ERRATA6_*`–`ERRATA8_*`를 더한 것):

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
ERRATA5_SHA256: d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef
ERRATA5_BYTES: 54410
ERRATA5_BLOB: 38755a8797b06b5e70a7db59855ca20ab5486d78
ERRATA6_SHA256: d53d65eac8773ed13b99aa374c90274ea274026c46c92c05de86af48e378ac81
ERRATA6_BYTES: 30642
ERRATA6_BLOB: 1470970798897a7c864642cf1bec0aee16559821
ERRATA7_SHA256: 110f5ad413981ad1dda9db064e2b5a36739d4d017f91ca073e78a99a7f35ca24
ERRATA7_BYTES: 46916
ERRATA7_BLOB: 26c8464e5adcc3480b70ba721c137e7a46e1b723
ERRATA8_SHA256: <ERRATA8_SHA256>
ERRATA8_BYTES: <ERRATA8_BYTES>
ERRATA8_BLOB: <ERRATA8_BLOB>
EXPECTED_HEAD: cea22ad328ac5c95205ca2bda830d2f0608f3c2e
```

- 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.
- Ce8 gate 승인과 이후 승인의 `ERRATA8_*` 값은 같아야 한다.

## 8. Ce8 이후 연결 변경 (단계 B)

### 8.1 사슬과 diff

- DIAG_BASE → C1 → Ce → Ce2 → Ce3 → Ce4 → Ce5 → Ce6 → Ce7 → Ce8 → Ci. 중간 구현 커밋은 두지 않고 구현 커밋은 최종 `<Ci>` 하나다.
- Ce8의 유일한 부모는 Ce7, Ci의 유일한 부모는 Ce8다.
- `diff(Ce7, Ce8)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-008.md`}, 상태 `A` 하나.
- `diff(Ce8, Ci)` ⊆ CODE_ALLOWED.
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001, ERRATA-002, ERRATA-003, ERRATA-004, ERRATA-005, ERRATA-006, ERRATA-007, ERRATA-008} ∪ `diff(Ce8, Ci)`.

### 8.2 전환표

| 위치 (ERRATA-005, ERRATA-006 §7.2, ERRATA-007 §10.2 적용 후) | 기존 | ERRATA-008 이후 |
|---|---|---|
| ERRATA-005 §5.4 A 입력 증거 | `<Ce5>`–`<Ce7>` 식별값과 `ERRATA6_*`·`ERRATA7_*`, HEAD = `<Ce7>`, tree = `<CE7_TREE>` | 여기에 `<Ce8>` 식별값과 `ERRATA8_*` 추가, HEAD = `<Ce8>`, tree = `<CE8_TREE>`. 그 밖의 진입 조건 그대로 |
| §5.6 A 동결 HEAD·tree | 그 시점 값(= `<Ce7>`) | 그 시점 값(= `<Ce8>`) |
| §6.4 B 시작 대조 | A 동결값, `<Ce7>` | A 동결값, `<Ce8>` |
| §6.5 B 동결 | HEAD 기대값 `<Ce7>` | HEAD 기대값 `<Ce8>` |
| §7.1 순서의 기준 커밋 | `<Ce7>` | `<Ce8>` |
| §7.1 PRECOMMIT_AUDIT diff | `diff(<Ce7>, WT)` | `diff(<Ce8>, WT)` |
| §7.2 ① | HEAD = `<Ce7>` | HEAD = `<Ce8>` |
| §7.2 ④ Ci 부모 | `<Ce7>` 하나 | `<Ce8>` 하나 |
| §7.4 A 시작 | `<Ce7>`, `<CE7_TREE>` | `<Ce8>`, `<CE8_TREE>` |
| §7.4 B 시작, C L0 직전 | `<Ce7>` | `<Ce8>` |
| §7.4 `<F>` | W_A, W_B, HEAD·tree(= `<Ce7>`, `<CE7_TREE>`) | W_A, W_B, HEAD·tree(= `<Ce8>`, `<CE8_TREE>`) |
| §7.4 PRECOMMIT_AUDIT | `diff <Ce7>..작업트리` | `diff <Ce8>..작업트리` |
| §7.4 COMMIT ① | `<F>`, `<Ce7>` | `<F>`, `<Ce8>` |
| §7.4 COMMIT ④ 뒤 | 부모 = `<Ce7>` | 부모 = `<Ce8>` |
| §7.4 정상 전환 문장 | `<Ce7>`에서 `<Ci>`로 | `<Ce8>`에서 `<Ci>`로 |
| §9.2 Ce8 gate | — | 900 s (신규, 단계 A) |
| §9.2 E5-A | 10800 | 14400 (단계 B) |
| §9.2 기본 총계 / FIX 포함 상한 | 30900 / 37200 | 단계 A 31800 / 38100, 단계 B 35400 / 41700 |
| §10.2 gate 순서 | Ce5 → Ce6 → Ce7 → E5-A → … | Ce5 → Ce6 → Ce7 → Ce8 → E5-A → … (나머지 같음) |
| §10.4 승인 첫 줄 | … `ERRATA-006@08b156bbcb13d98ed8184f441c9d635760a6163b ERRATA-007@<Ce7>` | … `ERRATA-006@08b156bbcb13d98ed8184f441c9d635760a6163b ERRATA-007@cea22ad328ac5c95205ca2bda830d2f0608f3c2e ERRATA-008@<Ce8>` |
| §10.4 필수 줄 | `WO_*`–`ERRATA7_*`, `EXPECTED_HEAD` | 같음(`ERRATA7_*`는 발행본 값) + `ERRATA8_SHA256`·`ERRATA8_BYTES`·`ERRATA8_BLOB` (`EXPECTED_HEAD` 앞) |
| §10.4 표: E5-A·B·C와 각 FIX | 진입·종료 `<Ce7>` | 진입·종료 `<Ce8>` |
| §10.4 표: PRECOMMIT_AUDIT | `<Ce7>` | `<Ce8>` |
| §10.4 표: COMMIT | 진입 `<Ce7>`, 종료 `<Ci>` | 진입 `<Ce8>`, 종료 `<Ci>` |
| §10.4 표: CLEAN_COMMIT_E2E와 그 뒤 gate | `<Ci>` | `<Ci>` (같음) |
| §10.5 인자·키 | ERRATA-007 §10.3, attempt/8 | §8.3 |
| §10.6 사슬·D2 | ERRATA-007 §10.1, §10.4 | §8.1, §8.4 |
| ERRATA-004 §4 진입 조회의 기대값 | ERRATA-007 §10.5 (33개) | §8.5 (35개) |

### 8.3 인자와 `ATTEMPT_RESERVED`

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce8 | ERRATA-008 커밋 | `--errata8-commit` | `errata8_commit` | Ce8 gate 사후 조건, D2 parent(Ci) |
| `ERRATA8_SHA256` | 발행본 원바이트 SHA-256 | `--errata8-sha256` | `errata8_sha256` | 발행 보고, 수락, Ce8 gate 진입, D2 |
| `ERRATA8_BYTES` | 발행본 바이트 수 | `--errata8-bytes` | `errata8_bytes` | 같음 |
| `ERRATA8_BLOB` | `git hash-object --no-filters <발행본>` | `--errata8-blob` | `errata8_blob` | 발행 보고, Ce8 gate staged·committed blob, D2 |

- 스키마: `moneylab.diag_m20_dd_01.attempt/9`를 채택한다. attempt/8의 키 전체와 의미를 그대로 두고 위 네 키를 더한다. `contract_commit` = C1은 유지한다.
- 기존 `errata_*`–`errata7_*`의 의미와 식별값은 바꾸지 않는다.
- 확인 위치의 변화는 하나뿐이다: Ce7(`--errata7-commit`)는 Ci의 부모가 Ce8로 바뀌므로 D2 parent(Ci)가 아니라 D2 parent(Ce8)에서 확인한다. Ce6(`--errata6-commit`)는 D2 parent(Ce7), Ce5(`--errata5-commit`)는 D2 parent(Ce6) 그대로다. 각 문서의 sha256·bytes·blob은 Ci tree에서 확인한다.
- 인자가 하나라도 없거나, 형식이 틀리거나, 승인값과 다르면 STOP한다.
- 이 인자·키·스키마는 B 단위 구현 범위다(ERRATA-005 §6.2의 R14에 `--errata8-*`를 더한다).

### 8.4 D2

- 부모 사슬: Ci→Ce8, Ce8→Ce7, Ce7→Ce6, Ce6→Ce5, Ce5→Ce4, Ce4→Ce3, Ce3→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE. 대상 커밋 각각에 대해 `cat-file -p <x>` 조회 성공, header의 `parent ` 행이 정확히 하나, 그 SHA = 기대 부모. 하나라도 어긋나면 STOP.
- diff 규칙: 기존 항목(ERRATA-007 §10.4)에서 `diff(Ce7, Ci)` ⊆ CODE_ALLOWED 항목을 `diff(Ce7, Ce8)` = {ERRATA-008}, `diff(Ce8, Ci)` ⊆ CODE_ALLOWED로 바꾼다.
- 문서 식별: 기존 여덟 항목(WO, ERRATA-001–007) + ERRATA-008: Ci tree의 blob = `ERRATA8_BLOB`, `cat-file -p` SHA-256 = `ERRATA8_SHA256`, 길이 = `ERRATA8_BYTES`.

### 8.5 Ce8 이후 Claude 진입 조회 (35개)

- 조회 문자열과 실행 조건(ERRATA-004 §4.1)은 바꾸지 않는다. "실행 문자열"은 기존 문자열(ERRATA-004 §4.2·§4.4, ERRATA-006 §7.5, ERRATA-007 §10.5) 또는 새 문자열(C17·C18)이고, "Ce8 이후 기대값"은 이 문서가 정하는 기대값이다.
- ERRATA-007 §4의 CWD 형식은 이 조회에 적용하지 않는다.
- "실행 이력"은 기존 Claude 보고를 인용한 것이다(CLAUDE_REPORTED). 이 문서 작성에서 다시 확인하지 않았다. ERRATA-006 이후 이 조회는 실행되지 않았다(E5-A 미시작 2회).

| ID | 실행 문자열 | Ce8 이후 기대값 | 실행 이력 |
|---|---|---|---|
| G1 | 기존: ERRATA-004 §4.2 | `<Ce8>` | 문자열은 과거 통과 보고 있음. 이 기대값으로는 미실행 |
| G2 | 기존: ERRATA-004 §4.2 | `<CE8_TREE>` | 같음 |
| G3 | 기존: ERRATA-004 §4.2 | `codex/diag-m20-dd-01` | 문자열·기대값 모두 과거 통과 보고 있음 |
| G4 | 기존: ERRATA-004 §4.2 | header의 `parent` 정확히 1행, 값 = Ce7 `cea22ad328ac5c95205ca2bda830d2f0608f3c2e` | 문자열은 과거 통과 보고 있음. 이 기대값으로는 미실행 |
| G5, G6 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 기대값 변경 없음. 과거 통과 보고 있음 |
| F1–F8 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 같음 |
| T1 | 기존: ERRATA-004 §4.2 | 정확히 9항목: `ERRATA-001.md` `90cca41236652ae30ad69fa6fa4e0a610d7f9255` 27559, `ERRATA-002.md` `b9eb7a7c963ce67b30b468e3f443d5da7e643838` 38307, `ERRATA-003.md` `3e7af268a80f6e623dbc83cac4e7270e5e0488e3` 38000, `ERRATA-004.md` `4a32fbf4da96271db25f11561d952ae2ee3e50be` 46009, `ERRATA-005.md` `38755a8797b06b5e70a7db59855ca20ab5486d78` 54410, `ERRATA-006.md` `1470970798897a7c864642cf1bec0aee16559821` 30642, `ERRATA-007.md` `26c8464e5adcc3480b70ba721c137e7a46e1b723` 46916, `ERRATA-008.md` `<ERRATA8_BLOB>` `<ERRATA8_BYTES>`, `WORK_ORDER.md` `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891` 86441 | 문자열은 과거 통과 보고 있음. 이 기대값으로는 미실행 |
| C1–C8 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 기대값 변경 없음. 과거 통과 보고 있음 |
| C9 | 기존: ERRATA-004 §4.4 | `4d27aa19244080e364f01681739f964f3af0802ca16d476069325fba51420dcc` | ERRATA-004 재개 회차 진입 대조(27/27)에서 통과했다는 기존 Claude 보고 인용. 재확인하지 않음 |
| C10 | 기존: ERRATA-004 §4.4 | `46009` | 같음 |
| C11 | 기존: ERRATA-006 §7.5 (`sha256sum` ERRATA-005.md) | `d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef` | 미실행 |
| C12 | 기존: ERRATA-006 §7.5 (`wc -c` ERRATA-005.md) | `54410` | 미실행 |
| C13 | 기존: ERRATA-006 §7.5 (`sha256sum` ERRATA-006.md) | `d53d65eac8773ed13b99aa374c90274ea274026c46c92c05de86af48e378ac81` | 미실행 |
| C14 | 기존: ERRATA-006 §7.5 (`wc -c` ERRATA-006.md) | `30642` | 미실행 |
| C15 | 기존: ERRATA-007 §10.5 (`sha256sum` ERRATA-007.md) | `110f5ad413981ad1dda9db064e2b5a36739d4d017f91ca073e78a99a7f35ca24` (ERRATA-007의 자리표시자를 발행본 값으로 전환) | 미실행 |
| C16 | 기존: ERRATA-007 §10.5 (`wc -c` ERRATA-007.md) | `46916` (같음) | 미실행 |
| C17 (새 문자열) | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-008.md"` | `<ERRATA8_SHA256>` | 미실행 문자열. C15와 같은 형태 |
| C18 (새 문자열) | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-008.md"` | `<ERRATA8_BYTES>` | 미실행 문자열. C16과 같은 형태 |
| A1, A2 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 기대값 변경 없음. 과거 통과 보고 있음 |

- 진입 대조는 위 35개 명령(G1–G6, F1–F8, T1, C1–C18, A1, A2)을 이 순서로 하나씩 실행한다. 하나라도 DENY, 권한 거절, hook 오류, 비정상 종료 표시, 기대값 불일치가 있으면 STOP하고 남은 명령을 실행하지 않는다(ERRATA-004 §4.4 마지막 항목과 같은 규칙).
- ERRATA-007 조회는 C15·C16뿐이며 중복 추가하지 않는다.
- 과거 통과는 다음 실행의 통과를 보장하지 않고, 재시도 권한을 주지 않는다.
- 종료 코드 표기는 ERRATA-004 §4.3 (b) 그대로다.

## 9. 조항별 대체와 유지

### 9.1 대체

| 대상 조항 | 기존 내용 | ERRATA-008 대체 내용 | 효력 |
|---|---|---|---|
| ERRATA-005 §9.2 (Ce8 행 추가와 총계) | Ce8 없음, 30900 / 37200 | §3: Ce8 900 s, 31800 / 38100 | A |
| ERRATA-005 §10.4 (Ce8 gate 행 추가) | 없음 | §7.5 | A |
| ERRATA-005 §10.3 구조의 Ce8 적용 | Ce5–Ce7 gate | §7.1–§7.4 | A |
| ERRATA-006 §3.1의 E5-A 행 | 10800 s | §3: 14400 s, 총계 35400 / 41700 | B |
| ERRATA-006 §3.3 계획 표 | 작업 6000, 확보분 4800 | §3.1: 작업 7200, 확보분 7200 | B |
| ERRATA-006 §4.2 | A 잔여 = 10800 − …, 기준 4800 s | §4: A 잔여 = 14400 − …, 기준 7200 s | B |
| ERRATA-007 §5.1 표의 ruff 행 | 포그라운드 | §5.1: 포그라운드 또는 비동기 중 시작 전 선택 | B |
| ERRATA-007 §10.2 전환표의 `<Ce7>` 기준 행 | 기준 `<Ce7>` | §8.2: 기준 `<Ce8>` | B |
| ERRATA-005 §10.2 | Ce5 → Ce6 → Ce7 → E5-A | Ce5 → Ce6 → Ce7 → Ce8 → E5-A | B |
| ERRATA-007 §10.3 | attempt/8 | §8.3: attempt/9, `--errata8-*`, `errata8_*`, Ce7 확인 위치 D2 parent(Ce8) | B |
| ERRATA-007 §10.1, §10.4 | … → Ce7 → Ci | §8.1, §8.4 | B |
| ERRATA-007 §10.5 | 33개 명령 | §8.5: 35개 명령과 기대값 | B |
| ERRATA-005 §6.2 R14 인자 목록 | `--errata7-*`까지 | `--errata8-*` 추가 | B |

### 9.2 유지

- 요구사항 R1–R14와 단위 배치(ERRATA-005 §5–§7), CODE_ALLOWED, PROTECTED.
- 검사 명령 본문과 환경(WO §23.1, §7.2, ERRATA-005 §8.1), CWD 형식(ERRATA-007 §4), 판정 기준(WO §23.1, ERRATA-005 §8.1).
- 검사 상한 pytest 10, ruff 10, mypy 12, 재개방 비용, FIX 규칙과 FIX 단위 한도(E5-A-FIX 1800 s 포함).
- pytest·mypy의 실행 방식(ERRATA-007 §5.1), 소비 정의(§5.3), 관측 상한(§5.4), PASS 증거(§6), 하네스 출력(§7), 정상·STOP 경로(§8).
- E5-A 관측 순서·최대 3회(ERRATA-006 §4.1), STOP 시 소비 측정(ERRATA-006 §4.3).
- 미시작 조건(ERRATA-005 §9.4)과 즉시 종료 사유(ERRATA-005 §13.1).
- L0·L0a·L0b의 항목과 CWD 제한(ERRATA-005 §8.1, ERRATA-007 §4.3).
- 진입 조회 문자열과 실행 조건(ERRATA-004 §4.1·§4.4).
- 자동 재실행, 프로브, 프로세스 종료, timeout 확대 금지.
- 역할: E5 회차와 CLEAN_COMMIT_E2E는 Claude, Ce8·COMMIT은 Codex. Codex 구현 검토는 선택 사항이다.
- Ci 1회, C1·Ce5·Ce6·Ce7 각 1회(소비됨).

## 10. 실패 처리

- Ce8 gate 실패: ERRATA-005 §13.1 즉시 종료 사유와 같다. Ce8를 고치거나 다시 만들지 않는다. 계속하려면 새 ERRATA가 필요하다.
- ruff 방식의 적합성 미확인(§5.1): 즉시 종료 사유 STOP. FIX를 쓰지 않는다.
- 검사 전 판단 미달(§4), 시간 부족 예상, 한도 도달, 정상 완료 후 초과 발견: 즉시 종료 사유. FIX를 쓰지 않는다. 계속하려면 새 ERRATA가 필요하다(ERRATA-005 §9.4, §13.1).
- 그 밖의 분류와 처리는 ERRATA-005 §13, ERRATA-007 §12 그대로다.

## 11. 미확인 사항과 남은 단계

### 11.1 미확인 사항

- L1·L4a·L4b-A의 DIAG 소요 시간과, 14400 s·7200 s의 충분성.
- 현재 WT `pyproject.toml`의 pytest 설정(`addopts`의 선택 해제 범위). WO §23.1의 설명은 DIAG_BASE 기준이다.
- 비동기 ruff 완료 알림의 종료 코드 표시와, 포그라운드 반환의 성공 시 종료 코드 표시.
- E5-A의 구현 범위(R1–R7·R10·R11)에 걸리는 시간. ERRATA-005 §5.2는 이 문서 작성에서 다시 읽지 않았다.
- WO §5.1 정규화 경로 비교 방식, `moneylab.runwatch.__main__` import의 부작용 여부.
- ERRATA-007 §13.1의 나머지 미확인 사항.

### 11.2 남은 단계

1. 사용자의 초안 검토와 조건 확정.
2. 최종 검토본·발행본 생성(별도 승인), 바이트 수락, Ce8 gate(별도 승인, Codex).
3. Ce8 사후 조건 충족 뒤 새 조건의 E5-A 별도 승인과 수행 주체의 진입 판단.
