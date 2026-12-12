# ERRATA-006: DIAG-M20-DD-01 — E5-A 실행 한도 확대, 검사 전 시각 관측, 장시간 검사 실행 방식, Ce6 사슬 연결

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-006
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
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
C1: ee677cccc8777385087a76e17aaa8d3fda25b786
CE: 77d066349e38852adb01a218c02b13031ea356db
CE2: 2ec6bc8378a4a5ce27c7086347e3eaca7f564138
CE3: d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386
CE4: ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912
CE5: 780649656c3ae27f27e14e3ec7a33ef8cad873ce
CE5_TREE: 35c9f97a2b372e6e9bd7ba56a7fa84861c0e39f6
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-006.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
DRAFTED: 2026-12-12 (Claude, 발행 전 최종 검토본)
SUPERSEDES_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-006.PROPOSED.md (SHA-256 c8e799172e49dfa5a4d97f9de7b5518a6ba68bce4e08125c3227d123b5be8607, 27448 B, 보존)
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다.
- 이 문서는 발행 전 최종 검토본(`PROPOSED`)이다. 다음 어느 것의 권한도 주지 않는다: 시간 확대 적용, 발행, 배치, Ce6 커밋, E5-A 시작, 검사 실행, 구현, 시험, stage, commit.
- 조건 확정: 사용자는 2026-12-12 `APPROVE: DIAG-M20-DD-01 ERRATA-006 — FINAL REVIEW DRAFT ONLY`에서 시간 한도(§3), 효력 구분(§1), Ce6 사슬과 연결 변경(§6, §7), 시각 관측과 STOP 측정(§4), 비동기 검사 조건(§5), 조회 실행 이력 표기(§7.5)를 문서 설계상 확정했다. 조건 확정은 효력도 실행 권한도 아니다.
- CE5와 CE5_TREE는 Codex의 Ce5 gate 보고값이다(Codex 보고값). 이 문서 작성에서 DIAG 저장소의 상태·시각·소스 해시를 새로 조회하지 않았다. 계약 조항은 Read·Grep으로 대조했다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce6>`, `<CE6_TREE>`, `<ERRATA6_SHA256>`, `<ERRATA6_BYTES>`, `<ERRATA6_BLOB>`, `<Ci>`, `<CI_TREE>`, `<F>`.

## 1. 지위, 효력, 우선순위

- ACCEPTED ERRATA는 번호 순으로 적용하고 뒤 번호가 앞선다. 이 문서가 ACCEPTED가 되면 §8.1에 나열한 조항을 바꾼다.
- 이 문서는 상위 규칙(안전·도구 제약, 저장소 절대 규칙, guard·settings)을 바꾸지 못한다.

### 1.1 단계 구분

| 단계 | 의미 | 생기는 효력 | 생기지 않는 것 |
|---|---|---|---|
| 1. 초안·최종 검토본 작성 | 이 문서(`PROPOSED`)를 쓴다 | 없음 | 효력, 실행 권한 |
| 2. 조건 확정 | 사용자가 문서 조건을 확정한다(§0) | 내용이 정해진다 | 효력, 실행 권한 |
| 3. 발행본 생성 | 별도 승인 시 Claude가 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 새 파일을 쓰고 `ERRATA6_SHA256`·`ERRATA6_BYTES`·`ERRATA6_BLOB`을 보고한다 | 없음 | 효력, 실행 권한 |
| 4. 발행본 바이트 수락 | 사용자가 `ERRATA6_SHA256`·`ERRATA6_BYTES`를 수락한다 | **단계 A 효력**: §2(승계), §3.1의 단계 A 산식, §6(Ce6 gate: 최초 배치 예외, 역할, 커밋 예산, 시간, 승인 형식, 시각 관측), §8.1의 효력 A 행 | Ce6 gate 실행, E5-A 시작, A 한도 확대 |
| 5. Ce6 gate 승인과 수행 | 별도 승인된 Ce6 gate를 Codex가 수행한다(§6) | 없음(사후 조건 충족 전) | 단계 B 효력 |
| 6. Ce6 사후 조건 충족 | §6.4의 사후 조건이 모두 충족된다 | **단계 B 효력**: §3.1의 단계 B 산식(E5-A 10800 s), §4, §5, §7, §8.1의 효력 B 행 | E5-A 시작 |
| 7. E5-A 재승인 | 사용자가 새 조건의 E5-A를 별도로 승인한다(§7.2 전환표의 §10.4 행 형식) | 승인된 E5-A 하나의 실행. 수행 주체의 진입 판단(ERRATA-005 §9.4)을 거친다 | 다른 gate의 실행 |

- 순환 방지: Ce6 gate 수행에 필요한 조항(최초 배치 예외, 수행 주체, 커밋 예산, 단위 한도 900 s와 그 총계 반영, 승인 형식, 시각 관측)은 모두 단계 A에서 효력이 생긴다. Ce6 고정이 이 조항의 선행 조건이 아니다.
- Ce6 고정이나 시간 확대만으로 E5-A 미시작 상태가 해제되지 않는다(§2.2). 새 조건의 E5-A는 단계 7의 별도 승인과 수행 주체의 진입 판단이 필요하다.

## 2. 승계 (단계 A)

### 2.1 시간 기록

- 기존 10800 s 계정: 누적 1334 s + U + T6, 잔여 9466 s − U − T6. U·T6 미측정. 동결 상태와 모든 불확실성, T5 실제 미측정과 승인된 273 s 차감, 14400 s 계정 기록을 그대로 보존한다(ERRATA-005 §3).
- E5 계정: 누적 257 s(Ce5 gate, 2026-12-12T07:47:44Z–07:52:00Z, Codex 보고값). 그대로 승계하고 초기화하지 않는다.
- 이 문서 작성·검토는 시간 계정에 넣지 않는다(ERRATA-005 §9.1).

### 2.2 E5-A 미시작 상태와 판단 기록 (CLAUDE_REPORTED)

- 2026-12-12 E5-A 승인(`ERRATA-005@780649656c…`, `ROUND: E5-A`)에 대해 Claude는 도구 호출 없이 미시작으로 판단했다(ERRATA-005 §9.4 조건 5). E5-A 소비는 0이다.
- 그 판단의 처음 근거(2742 s ÷ 31호출 ≈ 88 s/호출)는 사용량 제한 대기가 포함된 값이라 철회했다. 2742 s 안의 실제 작업과 대기는 분리할 수 없다(미확인). 철회 뒤에도 대기 없는 추정 범위가 단위 한도 5400 s를 가운데 두어 미시작 판단을 유지했다.
- 기존 L1·L4 소요 근거: 지정된 세션 기록에서 DIAG worktree를 대상으로 한 pytest·mypy 실행 기록을 찾지 못했다. 이는 미실행의 증거가 아니다. 검색 한계(패턴, `"command"` 필드 한정, 단일 세션 파일)를 보존한다.
- 위 판단과 정정 기록은 삭제하지 않는다.

## 3. 시간 변경 설계

### 3.1 단위 한도와 총계

| 항목 | ERRATA-005 값 | ERRATA-006 값 | 효력 |
|---|---|---|---|
| Ce6 gate (배치 포함, Codex) | — | 900 s (신규) | A |
| E5-A (Claude) | 5400 s | 10800 s (ΔA = +5400 s) | B |
| 그 밖의 단위 한도(Ce5 900, E5-B 10800, E5-C 1800, PRECOMMIT_AUDIT·인계 600, Codex 커밋 전 확인 600, COMMIT 900, CLEAN_COMMIT_E2E 2700, E5-A-FIX 1800, E5-B-FIX 2700, E5-C-FIX 1800) | ERRATA-005 §9.2 | 변경 없음 | — |

산식:

```text
단계 A (발행본 바이트 수락 뒤)
  기본 총계       = 23700 + 900          = 24600 s
  FIX 포함 최대한도 = 30000 + 900          = 30900 s
  기본 잔여       = 24600 − 257          = 24343 s  (Ce6 gate 전)

단계 B (Ce6 사후 조건 충족 뒤)
  기본 총계       = 23700 + 5400 + 900   = 30000 s
  FIX 포함 최대한도 = 30000 + 5400 + 900   = 36300 s
  기본 잔여       = 30000 − 257 − c6
  c6 = Ce6 gate 실제 소비. 미측정 STOP이면 회계상 차감(900 s)
```

- FIX 시간은 ERRATA-005 §9.2 그대로 각 FIX gate가 승인될 때 그 FIX의 단위 한도만큼 기본 총계에 더한다. FIX 포함 최대한도는 그 상한이다.
- 검사 상한 pytest 10, ruff 10, mypy 12(ERRATA-005 §8.4)와 재개방 비용(§8.5)은 바꾸지 않는다.
- 선택적 Codex 구현 검토의 시간 추가 규칙(ERRATA-005 §9.2)은 바꾸지 않는다.
- 단위 한도는 다른 단위로 옮기지 않는다. 남은 시간은 실행 권한이 아니다.

### 3.2 값의 지위

- 10800 s와 900 s는 실측으로 검증된 완료 상한이 아니다. 불확실성을 감수한 실행 한도다.
- L1(저장소 전체 pytest), L4a·L4b·L4b-A(mypy)의 소요는 미확인이다.
- 900 s의 근거는 같은 수행 주체·같은 절차의 Ce5 gate 실측 257 s(Codex 보고값) 한 번뿐이다.
- 사용량 제한 대기는 예측할 수 없다(미확인). gate 안에서 생기면 소비로 세고 복구하지 않는다(ERRATA-005 §9.3).

### 3.3 E5-A 내부 계획값 (구속 한도가 아님)

| 구분 | 계획값 |
|---|---|
| 진입 대조 | 1200 s |
| 계약·소스 읽기, 설계 판단 | 1800 s |
| 편집 | 3000 s |
| 작업 소계 | 6000 s |
| 검사·동결 보고 확보분 (L0a, L1, L3a, L4a, L4b-A, L5a, A 동결 보고, 종료 관측) | 4800 s |
| 합계 | 10800 s |

- 이 표는 계획값이다. 구속력이 있는 것은 §4의 검사 전 판단 기준(확보분 4800 s)뿐이다.

## 4. E5-A 검사 전 시각 관측 (단계 B)

### 4.1 관측 순서와 횟수

E5-A의 진행과 시각 관측 순서는 다음과 같다.

```text
시작 관측 → 진입 대조·읽기·편집 → 검사 전 관측 → A-부분검사(L0a–L5a) → A 동결 보고 → 정상 종료 관측
```

- E5-A의 시각 관측은 최대 3회다. 각각 조회와 섞지 않은 독립 호출이며 명령은 `date -u +%Y-%m-%dT%H:%M:%SZ`다(ERRATA-005 §9.3).

| 관측 | 시점 | 횟수 |
|---|---|---|
| 시작 관측 | E5-A의 첫 도구 호출. 진입 대조보다 앞 | 1 |
| 검사 전 관측 | 마지막 편집 뒤, A-부분검사(L0a)의 첫 호출 직전 | 1 |
| 정상 종료 관측 | A 동결 보고에 필요한 마지막 조회 뒤, 정상 완료 시 | 1 |

- 진입 대조 앞에 오는 시각 관측은 시작 관측 1회뿐이다.
- 검사 전 관측은 ERRATA-005 §9.4 "gate 안의 경과 시간은 시작·종료 외에 관측하지 않는다"의 예외로, E5-A에만 1회 둔다. E5-A-FIX, E5-B, E5-C, 그 밖의 gate에는 적용하지 않는다.

### 4.2 판단 기준

- A 잔여 = 10800 − (검사 전 관측 − 시작 관측 + 1).
- A 잔여 < 4800 s이면 A-부분검사를 시작하지 않고 STOP한다. 시간 부족 예상 STOP으로 기록한다(ERRATA-005 §13.1 즉시 종료 사유).
- 4800 s는 계획상 확보분(§3.3)이며 충분성이 검증된 값이 아니다. A 잔여가 4800 s 이상이어도 완료를 보장하지 않는다. 검사 도중 시간 부족이 예상되면 ERRATA-005 §9.4 그대로 새 호출을 시작하지 않고 STOP한다.

### 4.3 STOP 시 소비 측정

- 검사 전 관측이 E5-A의 실제 마지막 도구 호출이고 그 직후 추가 호출 없이 STOP하면, 그 관측값을 종료 기준으로 쓴다. 소비 = 검사 전 관측 − 시작 관측 + 1 s.
- 이 규칙은 STOP 뒤 새로운 시각 조회를 허용하지 않는다. 이미 실행한 관측값을 종료 기준으로 쓰는 것뿐이다.
- 마지막 관측 이후 다른 도구 호출이 있었다면 그 관측값으로 실제 종료 시간을 확정하지 않는다. 기존 미측정 STOP 규칙(실제 소비 미측정, 불확실성, 회계상 차감 = 단위 한도 전체, "미측정 STOP 뒤" 조건)을 적용한다(ERRATA-005 §9.4).
- 그 밖의 STOP에서도 종료 시각을 얻기 위한 추가 호출을 하지 않는다. 필요하면 "시간 확인만" 별도 승인을 받는다.
- 측정 여부와 관계없이 STOP 사유, FIX 가능 여부, 후속 승인 조건은 바뀌지 않는다.
- 부분 편집·실패 기록은 되돌리거나 정리하지 않는다.

## 5. 장시간 검사의 실행 방식 (단계 B)

### 5.1 적용 범위

- A·B·C·CLEAN_COMMIT_E2E의 pytest·ruff·mypy 호출(L1, L2, L3a, L3b, L3, L4a, L4b, L4b-A).
- 명령 본문은 WO §23.1과 ERRATA-005 §8.1 그대로다. 이 절은 명령 본문, 검사 횟수, 성공 판정, 실패 뒤 STOP 조건을 바꾸거나 완화하지 않는다.

### 5.2 사용 전 적합성 확인

- 도구가 제공하는 비동기(백그라운드) 실행은 쓸 수 있으나 의무가 아니다.
- 비동기 실행을 쓰려면, 그 검사를 시작하기 전에 제공된 도구 설명과 이미 알려진 조건만으로 다음이 계약에 맞는지 확인한다.
  - 명령 본문을 바꾸지 않고 실행할 수 있다.
  - 종료 결과(종료 코드나 그에 준하는 결과, 출력)를 확인할 수 있다.
  - 도구가 만드는 출력·파일의 위치가 L5a(회차 디렉터리 밖 캐시 없음, WATCH_ROOT·OUT_ROOT 불변)와 보존 조건을 어기지 않는다.
- 적합성을 확인할 수 없으면 그 검사를 시작하지 않고 STOP한다. 시험 실행·프로브로 확인하거나 다른 실행 방식으로 바꿔 재시도하지 않는다.
- 도구가 자동으로 만드는 파일도 계약의 출력·캐시·보존 조건에서 임의로 제외하지 않는다.
- 포그라운드 실행도 같은 기준을 따른다. 도구 설명으로 알려진 시간 제한 때문에 검사가 끝나기 전에 중단될 것이 예상되면, 그 검사를 시작하지 않고 STOP한다.

### 5.3 실행 규칙

- 검사 프로세스는 한 번에 하나만 실행한다. 병렬 검사는 허용하지 않는다.
- 실행한 검사의 종료 결과를 확인하기 전에는 다른 검사나 편집을 시작하지 않는다.
- 같은 실행의 출력이나 종료 상태를 확인하는 호출은 그 실행의 관측이다. pytest·ruff·mypy 재실행이 아니며 검사 횟수에 넣지 않는다. 이 관측 호출도 도구 호출이므로 응답당 호출 하나 규칙을 따른다.
- 도구가 실행을 시간 제한 등으로 중단하면 그 검사는 실행됐고 통과하지 않은 것으로 본다. 자동 재실행이나 실패 뒤 추가 확인은 하지 않고 ERRATA-005 §13에 따라 처리한다.
- 비동기 실행 중 같은 검사를 다시 시작하지 않는다.

### 5.4 한계 (미확인)

- 도구의 포그라운드 실행 시간 제한, 비동기 실행의 실제 동작, 비동기 실행 출력의 보관 위치는 이 문서에서 검증하지 않았다(미확인).
- 이 절은 특정 도구 옵션이나 명령 형식을 확정하지 않는다.

## 6. Ce6 gate (`ERRATA6_FIX`, 단계 A, Codex 수행)

### 6.1 범위와 예산

- Ce6는 ERRATA-006 배치용 계약 커밋이다. 구현 커밋이 아니다.
- PROTECTED 예외: 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-006.md`를 최초 생성하는 것 하나만 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 수행 주체: Codex. 커밋 예산: Ce6 최대 1회. 수정 예산 없음. 실패하거나 중단된 커밋 시도도 소비로 센다.
- 시간: E5 계정의 Ce6 단위 한도 900 s(§3.1). 시각 관측은 ERRATA-005 §9.3의 Codex 방법(PowerShell `(Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')` 독립 호출)을 따른다.
- 이 조항은 Ce6 gate 실행 승인이 아니다. Ce6 gate는 단계 A 효력 뒤 §6.5 형식의 별도 승인으로만 수행한다.

### 6.2 진입 조건

- HEAD = Ce5 `780649656c3ae27f27e14e3ec7a33ef8cad873ce`, HEAD tree = `35c9f97a2b372e6e9bd7ba56a7fa84861c0e39f6`, branch `codex/diag-m20-dd-01`, index 비어 있음.
- status는 ` M src/moneylab/analytics/metrics.py`, ` M src/moneylab/backtest/explore_1m.py`, ` M tests/test_explore_1m.py` 3줄과 `?? docs/tasks/DIAG-M20-DD-01/ERRATA-006.md` 1줄.
- 네 구현 파일의 원바이트 SHA-256·바이트가 ERRATA-004 §2.1 값과 같음.
- 배치 파일의 원바이트 SHA-256·바이트 = `ERRATA6_SHA256`·`ERRATA6_BYTES`.
- 활성 guard·settings가 ERRATA-004 §4.2 A1·A2 기대값과 같음.
- 하나라도 다르면 덮어쓰거나 고치지 않고 STOP한다.

### 6.3 배치·stage·커밋

1. 배치: 수락된 발행본 바이트 그대로 대상 경로에 새 파일로 둔다. 대상이 이미 있으면 STOP한다.
2. stage: 그 경로 하나만 경로를 명시해 `git add`한다(`git add .`, `git add -A` 금지).
3. staged 검사: `diff --cached --name-status`가 `A docs/tasks/DIAG-M20-DD-01/ERRATA-006.md` 한 줄, `diff --cached --check` 통과, staged blob = `ERRATA6_BLOB`.
4. 커밋 1회. 메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-006`.

### 6.4 사후 조건

- HEAD = `<Ce6>`. `cat-file -p <Ce6>` header의 `parent` 행이 정확히 하나이고 값이 Ce5 `780649656c3ae27f27e14e3ec7a33ef8cad873ce`.
- `diff-tree Ce5 Ce6` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-006.md` 한 줄.
- Ce6 tree의 committed blob: `ERRATA-006.md` = `ERRATA6_BLOB`.
- Ce6 tree의 기존 계약 blob 불변: `WORK_ORDER.md` `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891`, `ERRATA-001.md` `90cca41236652ae30ad69fa6fa4e0a610d7f9255`, `ERRATA-002.md` `b9eb7a7c963ce67b30b468e3f443d5da7e643838`, `ERRATA-003.md` `3e7af268a80f6e623dbc83cac4e7270e5e0488e3`, `ERRATA-004.md` `4a32fbf4da96271db25f11561d952ae2ee3e50be`, `ERRATA-005.md` `38755a8797b06b5e70a7db59855ca20ab5486d78`.
- status ` M` 3줄(§6.2와 같은 세 파일), untracked 없음, index 비어 있음.
- 네 구현 파일의 원바이트 SHA-256·바이트 불변(ERRATA-004 §2.1).
- 활성 guard·settings 불변(ERRATA-004 §4.2 A1·A2).
- 실패 시 amend, reset, 복원, 재커밋으로 정리하지 않는다. 현재 상태와 기록을 보존하고 STOP한다.

### 6.5 Ce6 gate 승인 형식 (단계 A)

첫 줄:

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 ERRATA6_FIX WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@d2dfa9d74a36ab151b8831ae4a92fc0bc4dc7386 ERRATA-004@ca99e0e722a627f74b0cd14a8ebdd9fe9da9b912 ERRATA-005@780649656c3ae27f27e14e3ec7a33ef8cad873ce
```

첫 줄 뒤에 ERRATA-005 §10.4의 필수 줄 전체(`WO_*`, `ERRATA_*`–`ERRATA5_*`, ERRATA5 값은 `d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef`, `54410`, `38755a8797b06b5e70a7db59855ca20ab5486d78`)와 다음 줄을 쓴다.

```text
ERRATA6_SHA256: <ERRATA6_SHA256>
ERRATA6_BYTES: <ERRATA6_BYTES>
ERRATA6_BLOB: <ERRATA6_BLOB>
EXPECTED_HEAD: 780649656c3ae27f27e14e3ec7a33ef8cad873ce
```

- 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.
- Ce6 gate 승인과 이후 승인의 `ERRATA6_*` 값은 같아야 한다.

## 7. Ce6 이후 연결 변경 (단계 B)

### 7.1 사슬과 diff

- DIAG_BASE → C1 → Ce → Ce2 → Ce3 → Ce4 → Ce5 → Ce6 → Ci. 중간 구현 커밋은 두지 않고 구현 커밋은 최종 `<Ci>` 하나다.
- Ce6의 유일한 부모는 Ce5, Ci의 유일한 부모는 Ce6다.
- `diff(Ce5, Ce6)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-006.md`}, 상태 `A` 하나.
- `diff(Ce6, Ci)` ⊆ CODE_ALLOWED.
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001, ERRATA-002, ERRATA-003, ERRATA-004, ERRATA-005, ERRATA-006} ∪ `diff(Ce6, Ci)`.

### 7.2 전환표

| 위치 (ERRATA-005) | 기존 | ERRATA-006 이후 |
|---|---|---|
| §5.4 A 입력 증거 | `<Ce5>` 식별값, HEAD = `<Ce5>`, tree = `<CE5_TREE>` | `<Ce5>`·`<Ce6>` 식별값과 `ERRATA6_*`, HEAD = `<Ce6>`, tree = `<CE6_TREE>`. 그 밖의 진입 조건 그대로 |
| §5.6 A 동결 HEAD·tree | 그 시점 값(= `<Ce5>`) | 그 시점 값(= `<Ce6>`) |
| §6.4 B 시작 대조 | A 동결값, `<Ce5>` | A 동결값, `<Ce6>` |
| §6.5 B 동결 | W_A = A 동결값, W_B 기록 | 같음(HEAD 기대값 `<Ce6>`) |
| §7.1 순서의 기준 커밋 | `<Ce5>` | `<Ce6>` |
| §7.1 PRECOMMIT_AUDIT diff | `diff(<Ce5>, WT)` | `diff(<Ce6>, WT)` |
| §7.2 ① | HEAD = `<Ce5>` | HEAD = `<Ce6>` |
| §7.2 ④ Ci 부모 | `<Ce5>` 하나 | `<Ce6>` 하나 |
| §7.4 A 시작 | `<Ce5>` | `<Ce6>`, `<CE6_TREE>` |
| §7.4 B 시작, C L0 직전 | `<Ce5>` | `<Ce6>` |
| §7.4 `<F>` | W_A, W_B, HEAD·tree(= `<Ce5>`) | W_A, W_B, HEAD·tree(= `<Ce6>`, `<CE6_TREE>`) |
| §7.4 PRECOMMIT_AUDIT | `diff <Ce5>..작업트리` | `diff <Ce6>..작업트리` |
| §7.4 COMMIT ① | `<F>`, `<Ce5>` | `<F>`, `<Ce6>` |
| §7.4 COMMIT ④ 뒤 | 부모 = `<Ce5>` | 부모 = `<Ce6>` |
| §7.4 정상 전환 문장 | `<Ce5>`에서 `<Ci>`로 | `<Ce6>`에서 `<Ci>`로 |
| §9.2 E5-A | 5400 s | 10800 s |
| §9.2 Ce6 gate | — | 900 s (신규, 단계 A) |
| §9.2 기본 총계 / FIX 포함 상한 | 23700 / 30000 | 30000 / 36300 (단계 A에서는 24600 / 30900) |
| §9.4 시각 관측 | 시작·종료만 | E5-A에 한해 검사 전 관측 1회 추가(§4) |
| §10.2 gate 순서 | Ce5 → E5-A → … | Ce5 → Ce6 → E5-A → … (나머지 같음) |
| §10.4 승인 첫 줄 | … `ERRATA-005@<Ce5>` | … `ERRATA-005@780649656c3ae27f27e14e3ec7a33ef8cad873ce ERRATA-006@<Ce6>` |
| §10.4 필수 줄 | `WO_*`–`ERRATA5_*`, `EXPECTED_HEAD` | 같음 + `ERRATA6_SHA256`·`ERRATA6_BYTES`·`ERRATA6_BLOB` (`EXPECTED_HEAD` 앞) |
| §10.4 표: E5-A·B·C와 각 FIX | 진입·종료 `<Ce5>` | 진입·종료 `<Ce6>` |
| §10.4 표: PRECOMMIT_AUDIT | `<Ce5>` | `<Ce6>` |
| §10.4 표: COMMIT | 진입 `<Ce5>`, 종료 `<Ci>` | 진입 `<Ce6>`, 종료 `<Ci>` |
| §10.4 표: CLEAN_COMMIT_E2E와 그 뒤 gate | `<Ci>` | `<Ci>` (같음) |
| §10.5 인자·키 | `--errata5-*`, `errata5_*`, attempt/6 | §7.3 |
| §10.6 사슬·D2 | … → Ce5 → Ci | §7.1, §7.4 |
| ERRATA-004 §4 진입 조회의 기대값 | 기대 HEAD만 `<Ce5>`로 바꿔 읽음(ERRATA-005 §11.2) | §7.5 |

### 7.3 인자와 `ATTEMPT_RESERVED`

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce6 | ERRATA-006 커밋 | `--errata6-commit` | `errata6_commit` | Ce6 gate 사후 조건, D2 parent(Ci) |
| `ERRATA6_SHA256` | 발행본 원바이트 SHA-256 | `--errata6-sha256` | `errata6_sha256` | 발행 보고, 수락, Ce6 gate 진입, D2 |
| `ERRATA6_BYTES` | 발행본 바이트 수 | `--errata6-bytes` | `errata6_bytes` | 같음 |
| `ERRATA6_BLOB` | `git hash-object --no-filters <발행본>` | `--errata6-blob` | `errata6_blob` | 발행 보고, Ce6 gate staged·committed blob, D2 |

- 스키마: `moneylab.diag_m20_dd_01.attempt/7`을 채택한다. attempt/6의 키 전체와 의미를 그대로 두고 위 네 키를 더한다. `contract_commit` = C1은 유지한다.
- 기존 `errata_*`, `errata2_*`, `errata3_*`, `errata4_*`, `errata5_*`의 의미와 식별값은 바꾸지 않는다.
- 확인 위치의 변화는 하나뿐이다: Ce5(`--errata5-commit`)는 Ci의 부모가 Ce6로 바뀌므로 D2 parent(Ci)가 아니라 D2 parent(Ce6)에서 확인한다. Ce4(`--errata4-commit`)는 D2 parent(Ce5) 그대로다. 각 문서의 sha256·bytes·blob은 Ci tree에서 확인한다.
- 인자가 하나라도 없거나, 형식이 틀리거나, 승인값과 다르면 STOP한다.
- 이 인자·키·스키마는 B 단위 구현 범위다(ERRATA-005 §6.2의 R14에 `--errata6-*`를 더한다).

### 7.4 D2

- 부모 사슬: Ci→Ce6, Ce6→Ce5, Ce5→Ce4, Ce4→Ce3, Ce3→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE. 대상 커밋 각각에 대해 `cat-file -p <x>` 조회 성공, header의 `parent ` 행이 정확히 하나, 그 SHA = 기대 부모. 하나라도 어긋나면 STOP.
- diff 규칙: 기존 항목에 `diff(Ce4, Ce5)` = {ERRATA-005}, `diff(Ce5, Ce6)` = {ERRATA-006}, `diff(Ce6, Ci)` ⊆ CODE_ALLOWED를 쓴다.
- 문서 식별: 기존 여섯 항목(WO, ERRATA-001–005) + ERRATA-006: Ci tree의 blob = `ERRATA6_BLOB`, `cat-file -p` SHA-256 = `ERRATA6_SHA256`, 길이 = `ERRATA6_BYTES`.

### 7.5 Ce6 이후 Claude 진입 조회

- 조회 문자열과 실행 조건(ERRATA-004 §4.1)은 바꾸지 않는다. 아래 표에서 "실행 문자열"은 기존 문자열(ERRATA-004 §4.2·§4.4) 또는 새 문자열(C11–C14)이고, "Ce6 이후 기대값"은 이 문서가 정하는 새 기대값이다.
- "실행 이력"은 기존 Claude 보고를 인용한 것이다(CLAUDE_REPORTED). 이 문서 작성에서 다시 확인하지 않았다.

| ID | 실행 문자열 | Ce6 이후 기대값 | 실행 이력 |
|---|---|---|---|
| G1 | 기존: ERRATA-004 §4.2 | `<Ce6>` | 문자열은 과거 통과 보고 있음. 이 기대값으로는 미실행 |
| G2 | 기존: ERRATA-004 §4.2 | `<CE6_TREE>` | 같음 |
| G3 | 기존: ERRATA-004 §4.2 | `codex/diag-m20-dd-01` | 문자열·기대값 모두 과거 통과 보고 있음 |
| G4 | 기존: ERRATA-004 §4.2 | header의 `parent` 정확히 1행, 값 = Ce5 `780649656c3ae27f27e14e3ec7a33ef8cad873ce` | 문자열은 과거 통과 보고 있음. 이 기대값으로는 미실행 |
| G5, G6 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 기대값 변경 없음. 과거 통과 보고 있음 |
| F1–F8 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 같음 |
| T1 | 기존: ERRATA-004 §4.2 | 정확히 7항목: `ERRATA-001.md` `90cca41236652ae30ad69fa6fa4e0a610d7f9255` 27559, `ERRATA-002.md` `b9eb7a7c963ce67b30b468e3f443d5da7e643838` 38307, `ERRATA-003.md` `3e7af268a80f6e623dbc83cac4e7270e5e0488e3` 38000, `ERRATA-004.md` `4a32fbf4da96271db25f11561d952ae2ee3e50be` 46009, `ERRATA-005.md` `38755a8797b06b5e70a7db59855ca20ab5486d78` 54410, `ERRATA-006.md` `<ERRATA6_BLOB>` `<ERRATA6_BYTES>`, `WORK_ORDER.md` `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891` 86441 | 문자열은 과거 통과 보고 있음. 이 기대값으로는 미실행 |
| C1–C8 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 기대값 변경 없음. 과거 통과 보고 있음 |
| C9 | 기존: ERRATA-004 §4.4 | `4d27aa19244080e364f01681739f964f3af0802ca16d476069325fba51420dcc` | ERRATA-004 재개 회차 진입 대조(27/27)에서 통과했다는 기존 Claude 보고 인용. 이번에 재확인하지 않음 |
| C10 | 기존: ERRATA-004 §4.4 | `46009` | 같음 |
| C11 (새 문자열) | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-005.md"` | `d4a5e8eb65bcc879c189d70328592b4284c9af57c28c8ddb0d36dfbeab4a35ef` | 미실행 문자열. C9와 같은 형태 |
| C12 (새 문자열) | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-005.md"` | `54410` | 미실행 문자열. C10과 같은 형태 |
| C13 (새 문자열) | `sha256sum "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-006.md"` | `<ERRATA6_SHA256>` | 미실행 문자열. C9와 같은 형태 |
| C14 (새 문자열) | `wc -c "C:/MoneyLab-diag-m20-dd-01/docs/tasks/DIAG-M20-DD-01/ERRATA-006.md"` | `<ERRATA6_BYTES>` | 미실행 문자열. C10과 같은 형태 |
| A1, A2 | 기존: ERRATA-004 §4.2 | ERRATA-004 §4.2와 같음 | 기대값 변경 없음. 과거 통과 보고 있음 |

- 진입 대조는 위 31개 명령(G1–G6, F1–F8, T1, C1–C14, A1, A2)을 이 순서로 하나씩 실행한다. 하나라도 DENY, 권한 거절, hook 오류, 비정상 종료 표시, 기대값 불일치가 있으면 STOP하고 남은 명령을 실행하지 않는다(ERRATA-004 §4.4 마지막 항목과 같은 규칙).
- 과거 통과는 다음 실행의 통과를 보장하지 않고, 재시도 권한을 주지 않는다. C11–C14는 같은 형태의 문자열이 통과한 이력이 있어도 그 자체로 통과를 보장하지 않는다.
- 종료 코드 표기는 ERRATA-004 §4.3 (b) 그대로다.

## 8. 조항별 대체와 유지

### 8.1 대체

| 대상 조항 | 기존 내용 | ERRATA-006 대체 내용 | 효력 |
|---|---|---|---|
| ERRATA-005 §9.2 (Ce6 행 추가와 단계 A 총계) | Ce6 없음, 23700 / 30000 | §3.1: Ce6 900 s, 24600 / 30900 | A |
| ERRATA-005 §10.4 (Ce6 gate 행 추가) | 없음 | §6.5 | A |
| ERRATA-005 §10.3 구조의 Ce6 적용 | Ce5 gate만 | §6.1–§6.4 | A |
| ERRATA-005 §9.2 (E5-A와 단계 B 총계) | E5-A 5400 s, 23700 / 30000 | §3.1: E5-A 10800 s, 30000 / 36300 | B |
| ERRATA-005 §9.4 "시작·종료 외 관측 없음" | 예외 없음 | §4: E5-A에 한해 검사 전 관측 1회, 4800 s 기준, 관측 직후 STOP의 소비 측정 | B |
| ERRATA-005 §8 검사 실행 방식 | 규정 없음 | §5: 사용 전 적합성 확인, 비동기 실행 조건과 한계. 명령·횟수·판정·STOP은 그대로 | B |
| ERRATA-005 §5.4, §5.6, §6.4, §6.5, §7.1, §7.2 ①·④, §7.4 | 기준 `<Ce5>` | §7.2 전환표: 기준 `<Ce6>` | B |
| ERRATA-005 §10.2 | Ce5 → E5-A | Ce5 → Ce6 → E5-A | B |
| ERRATA-005 §10.4 (E5 회차와 이후 gate의 승인 형식·HEAD) | `ERRATA-005@<Ce5>`, 진입 `<Ce5>` | §7.2: `ERRATA-006@<Ce6>`, `ERRATA6_*`, 진입 `<Ce6>` | B |
| ERRATA-005 §10.5 | attempt/6 | §7.3: attempt/7, `--errata6-*`, `errata6_*`, Ce5 확인 위치 D2 parent(Ce6) | B |
| ERRATA-005 §10.6 | … → Ce5 → Ci | §7.1, §7.4 | B |
| ERRATA-005 §11.2의 ERRATA-004 §4 읽는 방법 | 기대 HEAD만 `<Ce5>`로 | §7.5: 31개 명령과 기대값 | B |
| ERRATA-005 §6.2 R14 인자 목록 | `--errata5-*`까지 | `--errata6-*` 추가 | B |

### 8.2 유지

- ERRATA-005의 나머지 조항: 단위 A·B·C 구조, 요구사항 배치, 부분검사 명령, 검사 상한 10/10/12, 재개방 비용, FIX 규칙, 실패 처리, COMMIT ②③⑤⑥⑦, SUMS 정의, `srcpin` 한도, 증거 기록, 시각 관측 명령, 미시작·미측정 STOP 규칙.
- Codex 구현 검토는 선택 사항이다(ERRATA-005 §7.1 항목 2, §9.2 그대로).
- WO, ERRATA-001–004에서 ERRATA-005가 유지한 조항.
- Ci 1회, C1 1회(소비됨), Ce5 1회(소비됨).

## 9. 실패 처리

- Ce6 gate 실패: ERRATA-005 §13.1 즉시 종료 사유와 같다. Ce6를 고치거나 다시 만들지 않는다. 계속하려면 새 ERRATA가 필요하다.
- §4.2 기준 STOP: 시간 부족 예상 STOP(즉시 종료 사유)이다. A-FIX로 이어지지 않는다.
- §5.2 적합성 미확인 STOP: 검사를 시작하지 않은 STOP이다. 즉시 종료 사유(계약 모순·범위 위반 가능성)로 처리하고 FIX를 쓰지 않는다.
- §5.3의 도구 중단: 그 검사는 통과하지 않은 것으로 보고 ERRATA-005 §13.1의 분류를 따른다.

## 10. 남은 단계

1. 사용자의 최종 검토본 검토.
2. 발행본 생성(별도 승인), 바이트 수락, Ce6 gate(별도 승인, Codex).
3. Ce6 사후 조건 충족 뒤 새 조건의 E5-A 별도 승인과 수행 주체의 진입 판단.
