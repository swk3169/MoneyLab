# ERRATA-003: DIAG-M20-DD-01 — 4회차 병렬 위반 뒤 재개 설계, ledger 해시 전달, summary 작성 순서

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-003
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
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
C1: ee677cccc8777385087a76e17aaa8d3fda25b786
CE: 77d066349e38852adb01a218c02b13031ea356db
CE2: 2ec6bc8378a4a5ce27c7086347e3eaca7f564138
CE2_TREE: 6318ca3aaf6511d9acfe232128429421f7962f7c
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-003.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
DRAFTED: 2026-12-11 (Claude, 최종 검토본. 사용자의 FINAL REVIEW DRAFT 승인에 따른 작성)
SUPERSEDES_DRAFT: C:/mltmp/diag-m20-dd-01-review/ERRATA-003.PROPOSED-v2.md (SHA-256 da155d1d6bc1d9fd3253e8b011efbd934c345885e5ff78a2ad24f806cbb2949b, 33026 B, 보존). 그 이전 초안 C:/mltmp/diag-m20-dd-01-review/ERRATA-003.PROPOSED.md (SHA-256 a71278b6950fab64cd3a3e7495aa1e6131ec7c810b4cd19faa0d298bdbc18fc3, 23950 B)도 보존
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다. 이 문서는 최종 검토본이고 아직 `PROPOSED`다.
- 이 검토본은 사용자가 정한 예산, 시간, 회차, 역할, 스키마, 운영 규칙을 계약 문구로 담는다(§4, §7.4, §7.5, §7.7, §8). 이 조건들은 발행본이 수락되고 효력 단계(§1.1)에 이른 뒤에만 조건이 된다.
- 조건을 확정했다고 실행 권한이 생기지 않는다. 발행, 배치, Ce3 커밋, 구현 재개, 시험, 예산 사용은 각각 §10의 단계별 승인이 따로 있어야 한다.
- 아직 생기지 않은 값은 자리표시자로 쓴다: `<Ce3>`, `<CE3_TREE>`, `<ERRATA3_SHA256>`, `<ERRATA3_BYTES>`, `<ERRATA3_BLOB>`, `<Ci>`, `<CI_TREE>`.

## 1. 지위, 효력, 우선순위

1.1 효력의 두 단계 (ERRATA-002 §1.1과 같은 구조)

| 단계 | 효력 시점 | 대상 조항 |
|---|---|---|
| A (기록·절차·Ce3 고정) | 사용자가 발행본의 `ERRATA3_SHA256`과 `ERRATA3_BYTES`를 채팅에서 수락한 때. Ce3의 존재를 요구하지 않는다 | §3 (승계 기록과 시간 계정), §4 (도구 호출 운영 규칙), §7.2–§7.4 (배치, Ce3 gate와 그 PROTECTED 예외, 수행 주체), §7.6 중 Ce3 gate 승인 형식·필수 식별값·기대 HEAD, §7.7 (Ce3 커밋 예산과 Ce3 gate 시간 규칙) |
| B (구현·검증) | Ce3가 §7.3의 사후 조건을 모두 만족해 고정된 뒤 | §5 (G1), §6 (G2), §7.1 (Ci 사슬), §7.5 (인자·ATTEMPT_RESERVED), §7.6 (D2·Ce3 전환표, 단계 A 부분 제외), §8 (회차·검증 예산), §9 (남은 구현·실패 처리) |

- 단계 A는 Ce3를 만드는 절차의 근거다. Ce3를 만드는 데 필요한 조건(배치, Ce3 gate, PROTECTED 예외, Ce3 gate 승인 형식과 기대 HEAD, Ce3 커밋 예산, Ce3 gate 시간 규칙)은 모두 단계 A에 둔다. 그래서 Ce3 고정 뒤에야 유효해지는 조건이 Ce3 생성의 전제가 되지 않는다.
- 효력은 조건의 성립 시점을 뜻한다. 단계 A나 B의 효력이 생겨도 각 gate의 실행 권한은 따로 승인받아야 한다.
- 수락 전에는 WO, ERRATA-001, ERRATA-002 그대로다. Ce3 고정 전에는 단계 B 조항을 근거로 코드를 쓰거나 시험을 실행하지 않는다.

1.2 우선순위

- 안전·시스템·도구 제약과 저장소 절대 규칙(`CLAUDE.md`, `.claude/` guard·hook·settings, `docs/agent_workflow.md`)이 이 ERRATA보다 앞선다.
- 효력이 생긴 범위에서 WO, ERRATA-001, ERRATA-002와 충돌하면 번호가 큰 이 ERRATA가 앞선다. 다루지 않은 조항은 앞 문서 그대로다.
- WO, ERRATA-001, ERRATA-002, C1, Ce, Ce2는 바꾸지 않는다.

1.3 이 ERRATA가 필요한 이유

- IMPLEMENTATION 4회차가 병렬 도구 호출로 STOP했다(§3.2). ERRATA-002 §9.1은 병렬 도구 호출을 즉시 종료 사유로 정하고 "FIX를 쓰지 않는다. 계속하려면 새 ERRATA"라고 정한다. 일반 FIX로 ERRATA-002의 5회차를 열 수 없다.
- 4회차 뒤 원문 대조에서 계약 공백 2건이 확인됐다(§5 G1, §6 G2).

## 2. 식별값

2.1 4회차 종료 보고값 (과거 보고, 진입 기준)

| 항목 | 값 | 출처·등급 |
|---|---|---|
| HEAD | Ce2 `2ec6bc8378a4a5ce27c7086347e3eaca7f564138`, 부모 Ce | 4회차 진입·종료 조회 (GIT_VERIFIABLE) |
| Ce2 tree | `6318ca3aaf6511d9acfe232128429421f7962f7c` | 같음 (GIT_VERIFIABLE) |
| index | 비어 있음 | 4회차 종료 조회 2026-12-11T14:13:06Z (GIT_VERIFIABLE) |
| status | ` M` 3줄: `src/moneylab/analytics/metrics.py`, `src/moneylab/backtest/explore_1m.py`, `tests/test_explore_1m.py`. untracked 없음 | 같음 (GIT_VERIFIABLE) |

4회차 종료 시점 네 파일의 원바이트 SHA-256 (CLAUDE_REPORTED, 4회차 종료 조회):

| 파일 | 원바이트 SHA-256 | 비고 |
|---|---|---|
| `src/moneylab/analytics/metrics.py` | `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c` | ERRATA-002 §2 값과 같음 |
| `src/moneylab/backtest/explore_1m.py` | `43554ca88bb3559e0bf1f0f4ac360285de43b0639a66721c56453ca43aef05b9` | 4회차 편집 3건으로 바뀜 |
| `tests/test_explore_1m.py` | `dbed2ce70858e3edce4fd8c4a6fd27933a72d5704ecdabe16a11898921d10b54` | ERRATA-002 §2 값과 같음 |
| `tests/test_metrics.py` | `ca804c70469c53be726aa30f2bd1111a64660157158e98bb388b3560191613d5` | ERRATA-002 §2 값과 같음 |

- CODE_ROOT(`C:/mltmp/diag-m20-dd-01-script`)와 TEST_RUNTMP_BASE(`C:/mltmp/diag-m20-dd-01-test`)는 4회차 종료 시점에 없었다(CLAUDE_REPORTED). 이번 검토본 작성에서는 조회하지 않았다.

2.2 최종 검토본 작성 중 새 관측 (2026-12-11, 승인된 제한적 읽기 조회, CLAUDE_REPORTED)

| 항목 | 관측값 | 2.1과의 관계 |
|---|---|---|
| HEAD | `2ec6bc8378a4a5ce27c7086347e3eaca7f564138` | 같음 |
| HEAD tree | `6318ca3aaf6511d9acfe232128429421f7962f7c` | 같음 |
| branch | `codex/diag-m20-dd-01` | 2.1에 기록 없음 |
| index | 비어 있음 | 같음 |
| status (`--untracked-files=all`) | ` M` 3줄(2.1과 같은 세 경로), untracked 없음 | 같음 |
| `metrics.py` | SHA-256 `43e03f42…010c`, 16090 B | 해시 같음 |
| `explore_1m.py` | SHA-256 `43554ca8…5b9`, 90892 B | 해시 같음 |
| `test_explore_1m.py` | SHA-256 `dbed2ce7…0b54`, 66971 B | 해시 같음 |
| `test_metrics.py` | SHA-256 `ca804c70…13d5`, 1577 B | 해시 같음 |
| HEAD tree의 WO, ERRATA-001, ERRATA-002 | blob `ec5c55b7…`, 86441 B / `90cca412…`, 27559 B / `b9eb7a7c…`, 38307 B | §0의 식별값과 같음 |
| 활성 guard (`C:/MoneyLab-futval-v8-01-precheck/.claude/hooks/guard.py`) | SHA-256 `1fcbf4abf3c8fdae6addb89dcc6bb7699e3520df348909fe588ebfcb1dcdac8e` | GUARD-HOOK-ACTIVATE-01 배포값과 같음 |
| 활성 settings (`C:/MoneyLab-futval-v8-01-precheck/.claude/settings.json`) | SHA-256 `954ef1bc61692d2c0ad9576ec07ced13b40fe0e81b9adbabf9d34edb1d68f81e` | 같음 |

- 2.2는 이번 작성 시점의 관측이다. 4회차 종료 보고값(2.1)과 출처·시점이 다르다. 두 값이 같다는 사실은 4회차 종료 뒤 이번 관측까지 이 항목들이 바뀌지 않았다는 정황일 뿐이고, 과거 시간 보고(§3.4)를 검증하지 않는다.
- 진입 기준은 2.1의 4회차 종료 해시다. ERRATA-002 §2의 값(`explore_1m.py` `c6b94815…`)은 4회차 진입 기준이었고 기록으로 보존한다. ERRATA-002 §2 값과 다르다는 이유만으로 STOP하지 않는다. 진입 기준과 실제 상태가 다르면 STOP한다(§7.3, §7.6).
- 바이트 수는 참고 기록이다. 진입 대조 조건은 원바이트 SHA-256이다.

## 3. 기존 소비·기록 승계 (초기화·복구·연장 없음, 단계 A)

3.1 보존하는 기록

- WO §28.5, ERRATA-001 §6, ERRATA-002 §3·§4의 소비·STOP·실패·절차 기록은 모두 그대로 둔다.
- 1–3회차 기록은 ERRATA-002 §3.1의 표기(채팅 보고값 기준, `CLAUDE_REPORTED`, 독립 검증 미완료)를 그대로 쓴다.

3.2 IMPLEMENTATION 4회차 (ERRATA-002 구간, CLAUDE_REPORTED)

- 승인: `GATE_AUTHORIZATION: DIAG-M20-DD-01 IMPLEMENTATION WO@ee677ccc… ERRATA-001@77d06634… ERRATA-002@2ec6bc83…`
- 진입 대조: 모두 일치(HEAD, tree, Ce2 부모, 계약 blob 3개, 네 파일 해시, guard·settings).
- 종료 사유: `explore_1m.py` 편집 3건을 한 응답에서 동시에 호출했다(병렬 도구 호출). ERRATA-002 §9.1의 즉시 종료 사유다.
- 결과: 4회차는 소비됐고 즉시 종료됐다. 일반 FIX로 재개할 수 없다.
- 미완성 구현:
  - `reproduction_values`에 `observation_check(paths_bytes)` 호출, B0 dust 이벤트를 `_b0_dust_events(trades, refused)` 호출로 바꾼 줄, `BH-B.final_cash`를 저장값으로 읽는 줄이 들어갔다.
  - `observation_check`와 `_b0_dust_events`의 정의는 없다. 호출 경로에서 NameError가 날 것으로 보이나 실행해 확인하지 않았다(정적 판단).
  - 이 상태를 보존한다. 되돌리거나 정리하지 않는다.
- 시험 상태: pytest 0회, ruff 0회, mypy 0회. L0–L5 미실행. CODE_ROOT 미생성.
- 정정 기록: 4회차 STOP 보고는 처음에 "FIX 승인으로 5회차 진행 가능"이라고 안내했다. 뒤에 ERRATA-002 §9.1에 따라 "계속하려면 새 ERRATA"로 정정했다. 두 보고 모두 보존한다.

3.3 소비 승계표

| 항목 | 1–3회차 (ERRATA-002 §3·§8.1) | ERRATA-002 구간 | 승계 상태 |
|---|---|---|---|
| IMPLEMENTATION 라운드 | 3/3 (채팅 보고 기준) | 4회차 소비, 즉시 종료 | 1–4회차 소비와 종료 기록 유지. ERRATA-002의 5회차(FIX)는 열리지 않았고 열 수 없다. 이 ERRATA의 5·6회차는 §8.1의 새 회차다 |
| `BUDGET_FIX` | 2/2 (채팅 보고) | +1 미소비 | ERRATA-002의 미소비분은 쓰지 않는다. 이 ERRATA의 수정 예산은 §8.1 |
| pytest | 0 (WO 한도 8 = IMPLEMENTATION 6 + E2E 예약 2) | 0 (ERRATA-002 실제 사용 상한 6) | §8.2 |
| ruff | 0 | 0 (실제 사용 상한 6) | §8.2 |
| mypy | 0 | 0 (실제 사용 상한 6) | §8.2 |
| Codex 구현 검토 | — | 0/1 미사용 | 미사용 1회 승계(§8.3) |
| 커밋 | C1 1/1, Ce 1/1 | Ce2 1/1 (GIT_VERIFIABLE), Ci 0/1 | Ce3 신규 최대 1(§7.7), Ci 기존 미사용 최대 1(§8.4) |
| `srcpin` | 0/2 | 0 | 기존 한도 그대로 |
| `BUDGET_SAME_FAIL` (ERRATA-002 §9.2 새 계수) | 기존 계수 도달 기록 보존 | 4회차는 검사 실패가 아니어서 사유 키 없음 | §9.2 |

- 기존 종료 승인(1–4회차, 4회차 STOP)을 되살리지 않는다. 남은 횟수와 남은 시간은 재개 권한을 뜻하지 않는다. 사용하려면 이 ERRATA의 수락과 각 gate 승인이 모두 있어야 한다.

3.4 시간 (10800 s 계정 계속 사용)

| 계정 | 구간 | 값 | 출처·불확실성 |
|---|---|---|---|
| 14400 s 계정 (동결) | 1–3회차 등 | 소비 상한 1059 s | ERRATA-002 §3.2. 639 s 추정 포함, 모두 CLAUDE_REPORTED. 별도 보존 |
| 10800 s 계정 (`BUDGET_TIME_SECONDS_E2`) | Ce2 gate | 235 s | Codex 보고값(보수값) |
| 같음 | IMPLEMENTATION 4회차 | 348 s (14:07:18Z–14:13:06Z) | Claude 보고값. 시작 시각은 대화 요약에서 옮긴 값이고 독립 검증되지 않았다 |
| 같음 | 누적 / 잔여 | 583 s / 10217 s | 위 두 보고값의 합과 차. 같은 불확실성을 가진다 |

- 이 ERRATA 뒤의 모든 gate(Ce3 gate 포함)는 10800 s 계정을 이어 쓴다. 누적 583 s와 잔여 10217 s를 보고값으로 승계한다. 초기화·복구·연장하지 않는다.
- 14400 s 계정과 합산하지 않는다. 14400 s 계정의 소비 상한 1059 s와 그 불확실성은 별도로 보존한다.
- 측정 방법, 포함·제외 범위, 잔여가 부족할 때 시작하지 않는 규칙, 실행 중 한도 도달 처리, 한도 도달 뒤 호출 제한은 ERRATA-002 §8.2를 그대로 승계한다. ERRATA 작성·검토(이 검토본 포함)는 시간 계정에 넣지 않는다.

## 4. 도구 호출 운영 규칙 (병렬 호출 재발 방지, 단계 A)

4.1 재발 사실 (보존)

- 순차 실행 지시가 있었는데도 병렬 호출이 반복됐다: WO §28.5(v2 편집 5건, v4 편집 2건), ERRATA-002 §4(ERRATA-001 C1 검증 중 8건과 1회차 위반의 기록 인용, 3회차 재발, 재조사 `wc -c` 2건), 4회차 편집 3건(§3.2).
- 공통 정황: 서로 독립된 같은 종류의 동작(여러 곳 편집, 여러 파일 조회)을 한 응답에 묶었다. 지시를 다시 적는 것만으로는 재발을 막지 못했다.

4.2 규칙 (모든 gate 수행 주체에 적용)

1. 한 assistant 응답에는 도구 호출을 최대 하나만 둔다. 결과를 읽은 뒤에 다음 호출을 보낸다.
2. 읽기, 편집, 검사(pytest·ruff·mypy·실행 점검), 기록 쓰기를 각각 별도 호출로 한다. 조회와 쓰기를 섞은 복합 명령과 임의 helper를 쓰지 않는다.
3. 각 호출 전에 채팅에 순번, 목적, 대상을 적는다. 예: "호출 3/12 (편집): `explore_1m.py`에 `observation_check` 추가".
4. gate 시작 때 번호를 붙인 호출 계획을 채팅에 적는다. 계획이 바뀌면 바꾸는 이유를 먼저 적고, 그 뒤에도 한 호출씩 진행한다.
5. 편집 호출 수를 줄이는 작성 방식을 쓴다. 새 파일은 한 번의 쓰기로 만들고, 한 파일에 새 함수를 넣을 때는 한 위치에 모아 한 번에 넣는다. 여러 위치를 고쳐야 하면 위치마다 별도 응답으로 한다.
6. gate 보고에 호출 기록표(순번, 도구, 대상, UTC)를 넣는다.

4.3 지위와 한계

- 위 규칙은 행동 규칙이다. 도구, 설정, guard가 이를 강제한다는 것은 검증되지 않았다. 강제 장치로 표현하지 않는다.
- 병렬 호출을 기계적으로 감지하거나 막는 방법(hook 등)이 있는지는 조사하지 않았다. 그런 방법에 guard·settings 변경이 필요한지도 확인하지 않았다. 이에 대한 판단은 이 ERRATA에 두지 않는다.
- 발견은 채팅 기록과 호출 기록표의 사후 검토(사용자, Codex)에 의존한다.
- 위반의 처리는 ERRATA-002 §9.1 그대로 즉시 종료 사유다. 이 ERRATA는 그 분류를 완화하지 않는다.

## 5. G1 — §20 integrity-only의 ledger 해시 대조 기준 (단계 B)

5.1 확인된 공백 (원문 근거)

- WO §20(960–963행)은 INTEGRITY에서 "paths 바이트에서 A0·B0 `paths_ledger_sha256`을 계산해 COMPUTE 보고값과 대조"하고, COMPUTE 보고값은 "`watchcheck`의 `CHILD.` 줄에서 옮긴다"고 정한다.
- 그러나 WO §12.2(633행)의 `compute` 키는 "§17의 키 전체"이고, WO §17(782–800행)과 ERRATA-001 §4(189–192행)의 키 집합에는 ledger 해시 키가 없다. 대조 기준값의 정의·생성·전달 경로가 없다.

5.2 정정 (대조를 유지하고 두 해시를 전달한다)

- WO §17 키 집합에 다음 두 키를 더한다.

| 키 | 허용 값 |
|---|---|
| `PATHS_LEDGER_SHA256_A0` | HEX64 또는 `NOT_COMPUTED` |
| `PATHS_LEDGER_SHA256_B0` | HEX64 또는 `NOT_COMPUTED` |

- 계산 시점과 값
  - C14에서 저장한 `paths.json`을 다시 읽은 바이트로 `paths_ledger_sha256(paths, T)`(T = A0, B0)를 계산하고, 그 값이 C13의 RG2a 값과 같을 때(RG2b PASS) 그 HEX64를 넣는다.
  - 그 밖의 모든 경우(C14 이전 실패, RG2a FAIL, RG2b FAIL, 다시 읽기 실패, 계산 실패)는 `NOT_COMPUTED`다.
  - 값을 기본값으로 채우거나 메모리의 RG2a 값만으로 채우지 않는다.
- 출력 예외의 범위
  - WO §12.2(642행)의 출력 금지(가격, 행 값, 원장, 경로 값, 진단 수치)는 그대로다.
  - 예외는 `compute` 표준출력(과 그것을 옮긴 `watchcheck`의 `CHILD.` 줄)에 쓰는 위 두 키의 SHA-256 값뿐이다. 원장 본문, 원장 행, 개별 필드 값, 가격, 진단 수치는 어느 출력에도 쓰지 않는다.
- `watchcheck`
  - 자식 표준출력 검증(WO §19.5 항목 4)의 키 형식 목록에 두 키를 더한다. `STDOUT_FORMAT=OK`일 때 `CHILD.PATHS_LEDGER_SHA256_A0`, `CHILD.PATHS_LEDGER_SHA256_B0` 줄로 옮긴다.
- `view --integrity-only`
  - 기존 인자와 기존 필수 출력은 그대로다. 특히 WO §12.2(634–640행)의 소스 동일성 키 `SRC_IDENTITY`, `SRC_FILES`, `SRC_RAW_IDENTICAL_FILES`, `SRC_EOL_ONLY_DIFF_FILES`, `SRC_STOP_REASON`, `RUN_SRC_MANIFEST_SHA256`, `RUN_SRC_MANIFEST_MATCH`와 WO §20(961–964행)의 RG2b·소스 동일성 재확인 출력을 유지한다.
  - 인자 `--paths-ledger-sha256-a0 <HEX64>`, `--paths-ledger-sha256-b0 <HEX64>`를 더한다. 형식이 HEX64가 아니면 거부한다.
  - stage의 `paths.json` 바이트(`--paths-sha256`과 일치 확인 뒤)로 두 해시를 다시 계산해 인자와 비교한다.
  - 추가 출력 키는 `LEDGER_A0_MATCH`, `LEDGER_B0_MATCH`(`PASS`, `FAIL`, `NOT_RUN`) 두 개다. 두 ledger 해시 값은 인자로 받은 값이든 다시 계산한 값이든 출력하지 않는다.
  - 진단 값을 출력하지 않는다는 WO §12.1(617행)과 §20(963행, "값은 출력하지 않는다")은 그대로다.
- INTEGRITY 기준값의 조건
  - 기준값은 COMPUTE 감시 실행의 `watchcheck` 분류가 `SUCCESS`이고, `CHILD.STATUS=OK`, §6.3의 성공 조건이 성립한 보고에서만 옮긴다.
  - 두 키가 없거나, `NOT_COMPUTED`이거나, HEX64 형식이 아니면 INTEGRITY를 시작하지 않고 STOP한다.
  - `view --integrity-only`에서 `LEDGER_A0_MATCH`나 `LEDGER_B0_MATCH`가 `FAIL`이거나 `NOT_RUN`이면 STOP한다. 소스 동일성 키의 판정 규칙(WO §7.3.2–§7.3.3)도 그대로 적용한다.

5.3 시험 (WO §22.3 추가)

- 성공 COMPUTE: 두 키가 HEX64이고, 저장된 `paths.json`으로 계산한 `paths_ledger_sha256`과 같다.
- C14 이전 실패(C13 RG2a 실패 포함)와 RG2b 실패: 두 키가 `NOT_COMPUTED`다.
- `watchcheck`: `SUCCESS` 기록에서 두 `CHILD.` 줄이 그대로 옮겨진다. 형식 오류 값은 `OUTPUT_MISMATCH`다.
- `view --integrity-only`
  - 일치 시 `LEDGER_A0_MATCH=PASS`, `LEDGER_B0_MATCH=PASS`이고 §5.2의 소스 동일성 키가 모두 있다.
  - 한 글자 다른 인자 시 해당 키가 `FAIL`이다. HEX64가 아닌 인자는 거부한다.
  - 표준출력에 두 ledger 해시 값이 나오지 않는다. 원장 본문·행 값·가격·진단 수치도 나오지 않는다.

## 6. G2 — summary 작성 순서와 `gates` (단계 B)

6.1 확인된 공백 (원문 근거)

- WO §11(602행)은 `gates`에 C1–C16의 PASS/FAIL을 담게 하고, 키 구조를 계산 전에 고정한다(603–604행).
- WO §14(708–713행)는 C15에서 summary를 쓰고 다시 읽어 확인하며, C16(SUMS 작성과 파일 집합 확인)은 그 뒤에 실행한다.
- summary 바이트가 확정되는 시점에는 C15 자신과 C16의 결과가 없다. 미리 PASS로 쓰면 실행하지 않은 검사를 통과로 기록하게 된다.

6.2 정정

- WO §11 `gates`의 키 집합을 다음으로 바꾼다: D1–D8, C1–C14, `RG1`, `RG2a`, `RG2b`, `RG3`, `OBS_CHECK`. 값은 summary 작성 시점에 끝난 각 관문의 결과다. summary는 이 관문이 모두 PASS일 때만 만들어지므로 값은 모두 `PASS`다.
- C15·C16은 `gates`에 넣지 않는다. 그 결과는 WO §17 표준출력(`STATUS`, `STEP`, `REASON`, `SUMMARY_EXISTS`·`SUMMARY_SHA256`·`SUMMARY_VERIFIED`, `STAGE_SUMS_EXISTS`·`STAGE_SUMS_SHA256`·`STAGE_SUMS_VERIFIED`, `FILES_PRESENT`, `TMP_LEFTOVER`)으로만 보고한다.
- `diag_run.py`의 `SUMMARY_KEY_SCHEMA`는 이 키 집합으로 계산 전에 고정한다.
- 뒤 단계 실패
  - C15의 다시 읽기·해시·키 구조 확인 실패나 C16 실패 시 이미 만든 `summary.json`은 지우거나 고치지 않고 보존한다(WO §14 실패 처리).
  - 이런 summary는 완료된 성공 산출물로 취급하지 않는다. INTEGRITY와 SUMMARY_VIEW의 대상이 아니다.

6.3 COMPUTE 성공 판정

- `STEP=DONE` 하나로 성공을 판정하지 않는다. 다음이 모두 성립해야 성공이다.
  - `STATUS=OK`, `STEP=DONE`, `REASON=NONE`
  - `ATTEMPT_RESERVED_VERIFIED`, `PATHS_VERIFIED`, `SUMMARY_VERIFIED`, `STAGE_SUMS_VERIFIED`가 모두 `PASS`
  - `RG1`, `RG2A`, `RG2B`, `RG3`, `OBS_CHECK`가 모두 `PASS`
  - `TMP_LEFTOVER=NO`, `FILES_PRESENT`가 정확히 `ATTEMPT_RESERVED,SHA256SUMS.txt,paths.json,summary.json`
  - `PATHS_LEDGER_SHA256_A0`·`_B0`가 HEX64 (§5.2)
  - COMPUTE 감시 실행의 `watchcheck` 분류가 `SUCCESS`
- `diag_run.py`는 위 조건 중 표준출력 키 조건이 모두 성립할 때만 `STATUS=OK`를 쓴다.

6.4 시험 (WO §22.3 추가)

- 성공 summary의 `gates` 키 집합이 정확히 §6.2와 같다.
- C15 확인 실패 주입: `STATUS=FAIL`, `STEP=C15`, `SUMMARY_EXISTS=YES`, `SUMMARY_VERIFIED=FAIL`, summary 보존.
- C16 실패 주입: `STATUS=FAIL`, `STEP=C16`, summary 보존, 성공 조건 불성립. 이 stage에 대한 `view`는 값을 표시하지 않는다.

## 7. 재개 사슬, Ce3, 식별값

7.1 Ci 사슬 (WO §6.1, ERRATA-001 §5.1, ERRATA-002 §7.1 정정, 단계 B)

- DIAG_BASE → C1 → Ce → Ce2 → Ce3 → Ci. Ce3의 유일한 부모는 Ce2, Ci의 유일한 부모는 Ce3다.
- `diff(Ce2, Ce3)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-003.md`}, 상태 `A` 하나 (이 조건 자체는 §7.3 사후 조건으로 단계 A에서 검사한다)
- `diff(Ce3, Ci)` ⊆ CODE_ALLOWED (WO §6.2 그대로)
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001, ERRATA-002, ERRATA-003} ∪ `diff(Ce3, Ci)`
- ERRATA-002 §7.1과의 대체 관계는 §7.6 전환표에 둔다.

7.2 고정 순서 (단계 A)

1. 외부 검토: 사용자, Codex의 최종 검토본 검토
2. 발행: 별도 승인 시 Claude가 검토로 확정된 본문에서 `STATUS:` 한 줄만 `STATUS: ACCEPTED`로 바꾼 발행본을 새 파일로 쓰고 `ERRATA3_SHA256`, `ERRATA3_BYTES`, `ERRATA3_BLOB`(`git hash-object --no-filters`)을 보고한다.
3. 수락: 사용자가 채팅에서 `ERRATA3_SHA256`과 `ERRATA3_BYTES`를 수락한다. 이 시점에 단계 A가 효력을 가진다.
4. 배치: 별도 승인 시 Codex가 WT의 `docs/tasks/DIAG-M20-DD-01/ERRATA-003.md`에 발행본 바이트 그대로 둔다.
5. Ce3 gate (§7.3, Codex 수행, 별도 승인)

7.3 Ce3 gate (`ERRATA3_FIX`, 단계 A, Codex 수행)

- PROTECTED 예외: 이 gate에서 수락된 발행본 바이트 그대로 `docs/tasks/DIAG-M20-DD-01/ERRATA-003.md`를 최초 생성하는 것 하나만 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 승인 형식과 기대 HEAD는 §7.6의 Ce3 gate 행이다(단계 A).
- ERRATA-002 §7.3의 절차를 준용하고 다음 값을 바꾼다.
  - 진입: HEAD = Ce2, index 비어 있음, status는 ` M` 3줄(§2.1)과 `?? docs/tasks/DIAG-M20-DD-01/ERRATA-003.md` 1줄, 네 파일의 원바이트 SHA-256이 §2.1의 4회차 종료 값과 같음, 배치 파일의 SHA-256·바이트 = `ERRATA3_SHA256`·`ERRATA3_BYTES`, 활성 guard·settings 일치
  - 실행: 그 경로 하나만 경로 명시 `git add`, staged 검사(`A` 한 줄, `--check`, blob = `ERRATA3_BLOB`), 커밋 1회(메시지 `docs(task): add DIAG-M20-DD-01 ERRATA-003`)
  - 사후: HEAD = Ce3, `cat-file -p <Ce3>`의 `parent` 행이 정확히 하나이고 Ce2, `diff-tree Ce2 Ce3` = `A` ERRATA-003 한 줄, Ce3 tree의 WO·ERRATA-001·ERRATA-002 blob 불변, status ` M` 3줄, 네 파일 해시 불변
- 커밋 예산과 시간 규칙은 §7.7(단계 A)이다.

7.4 수행 주체

| 주체 | 담당 |
|---|---|
| Claude Code | 검토본 작성, 이후 별도 승인된 발행본 작성, 재개 IMPLEMENTATION(5·6회차)의 구현·검증, PRECOMMIT_AUDIT, CLEAN_COMMIT_E2E |
| Codex | 이후 별도 승인된 ERRATA-003 배치, Ce3 gate의 Ce3 커밋, COMMIT gate의 Ci 커밋, 필요한 독립 검토(§8.3의 구현 검토 포함) |

- Codex가 다지점 구현 편집을 맡는 역할 대안은 채택하지 않는다.
- 배치, 커밋, 이후 각 gate는 별도 승인으로 남긴다.

7.5 `diag_run.py` 인자와 `ATTEMPT_RESERVED` (단계 B)

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 (attempt/4) | 검사 위치 |
|---|---|---|---|---|
| Ce3 | ERRATA-003 커밋 | `--errata3-commit` | `errata3_commit` | Ce3 gate 사후 조건, D2 parent(Ci) |
| `ERRATA3_SHA256` | 발행본 원바이트 SHA-256 | `--errata3-sha256` | `errata3_sha256` | 발행 보고, 수락, Ce3 gate 진입, D2 |
| `ERRATA3_BYTES` | 발행본 바이트 수 | `--errata3-bytes` | `errata3_bytes` | 발행 보고, 수락, Ce3 gate 진입, D2 |
| `ERRATA3_BLOB` | `git hash-object --no-filters <발행본>` | `--errata3-blob` | `errata3_blob` | 발행 보고, Ce3 gate staged·committed blob, D2 |

- 기존 `errata_*`는 ERRATA-001, `errata2_*`는 ERRATA-002의 값만 뜻한다. 이 의미를 바꾸지 않는다. `errata3_*`에 다른 ERRATA 값을 넣지 않는다.
- `--errata3-*` 인자 하나라도 없거나, 형식이 틀리거나, 승인값과 다르면 STOP한다(WO §12.1 "인자 값은 고정값과 같아야 한다" 준용). `--errata-*`, `--errata2-*`도 같다.
- `ATTEMPT_RESERVED` 스키마는 `moneylab.diag_m20_dd_01.attempt/4`로 한다. attempt/3의 키 전체와 그 의미를 그대로 두고 `errata3_*` 네 키를 더한다. `contract_commit` = C1 유지.
- WO §14의 "읽을 수 없거나 스키마가 다른 표식은 사용된 것으로 본다"는 그대로다.

7.6 Ce3 전환표 (ERRATA-002 조항의 대체. 단계 B. 단 Ce3 gate 승인 형식·필수 식별값·기대 HEAD는 단계 A)

공통 승인문 첫 줄 형식 (ERRATA-002 §7.5 첫 줄에 `ERRATA-003@<Ce3>`를 더함):

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 <GATE> WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@77d066349e38852adb01a218c02b13031ea356db ERRATA-002@2ec6bc8378a4a5ce27c7086347e3eaca7f564138 ERRATA-003@<Ce3>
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
ERRATA3_SHA256: <ERRATA3_SHA256>
ERRATA3_BYTES: <ERRATA3_BYTES>
ERRATA3_BLOB: <ERRATA3_BLOB>
EXPECTED_HEAD: <아래 표의 진입 HEAD>
```

gate별 기대 HEAD (ERRATA-002 §7.5 표 대체):

| gate | 승인 첫 줄 | 진입 HEAD | 종료 HEAD | 수행 | 효력 |
|---|---|---|---|---|---|
| Ce3 gate `ERRATA3_FIX` | 위 형식에서 `ERRATA-003@<Ce3>`를 뺀 줄, gate 이름 `ERRATA3_FIX` | Ce2 | `<Ce3>` | Codex | A |
| IMPLEMENTATION 5회차 (재개) | 위 형식, gate 이름 `IMPLEMENTATION` | `<Ce3>` | `<Ce3>` (작업 트리만 변경) | Claude | B |
| IMPLEMENTATION 6회차 (FIX) | 5회차와 같은 문장 | `<Ce3>` | `<Ce3>` | Claude | B |
| PRECOMMIT_AUDIT | gate 이름 `PRECOMMIT_AUDIT` | `<Ce3>` | `<Ce3>` | Claude | B |
| COMMIT | gate 이름 `COMMIT` | `<Ce3>` | `<Ci>` | Codex | B |
| CLEAN_COMMIT_E2E | gate 이름 `CLEAN_COMMIT_E2E` | `<Ci>` | `<Ci>` | Claude | B |
| PRECHECK, COMPUTE, INTEGRITY, SUMMARY_VIEW | 각 gate 이름 | `<Ci>` | `<Ci>` | WO·ERRATA-001 그대로 | B |

- Ce3 gate 승인문의 필수 식별값은 첫 줄 뒤의 모든 줄이고, `ERRATA3_*` 세 줄은 발행본 값, `EXPECTED_HEAD`는 Ce2다. Ce3 gate 승인과 이후 승인의 `ERRATA3_*` 값은 같아야 한다.

조항별 대체:

| ERRATA-002 조항 | 기존 내용 | ERRATA-003 대체 내용 | 효력 |
|---|---|---|---|
| §7.1 Ci 사슬 | DIAG_BASE → C1 → Ce → Ce2 → Ci, Ci의 유일한 부모 Ce2, `diff(Ce2, Ci)` ⊆ CODE_ALLOWED, `diff(DIAG_BASE, Ci)` = {WO, E1, E2} ∪ … | §7.1: … → Ce2 → Ce3 → Ci, Ci의 유일한 부모 Ce3, `diff(Ce3, Ci)` ⊆ CODE_ALLOWED, `diff(DIAG_BASE, Ci)` = {WO, E1, E2, E3} ∪ `diff(Ce3, Ci)` | B |
| §7.5 승인 형식 | 첫 줄 `… ERRATA-002@<Ce2>`, 뒤 줄 `ERRATA2_*`까지 | 위 공통 형식(`ERRATA-003@<Ce3>`, `ERRATA3_*` 세 줄 추가) | Ce3 gate 행은 A, 나머지 B |
| §7.5 gate별 HEAD | IMPLEMENTATION·PRECOMMIT_AUDIT·COMMIT 진입 Ce2 | 위 gate별 표: 진입 `<Ce3>` | Ce3 gate 행은 A, 나머지 B |
| §9.4 4회차 진입 | HEAD = Ce2, 네 파일 해시 = ERRATA-002 §2 값 | 5회차 진입: HEAD = `<Ce3>`, index 비어 있음, status ` M` 3줄, 네 파일 원바이트 SHA-256 = 이 문서 §2.1의 4회차 종료 값, 활성 guard·settings 일치. 실제 상태가 이 기준과 다르면 STOP. ERRATA-002 §2 값과 다르다는 이유만으로는 STOP하지 않는다 | B |
| §9.4 5회차 진입 | 4회차 수정 가능 실패 + FIX 승인 | ERRATA-002의 5회차는 열리지 않는다. 이 ERRATA의 6회차 진입: 5회차가 수정 가능한 검사 실패로 STOP하고 FIX 승인이 있음(§8.1). 진입 해시는 5회차 종료 보고값 | B |
| §9.4 COMMIT 진입 (PRECOMMIT_AUDIT 기준) | `diff(Ce2, WT)` ⊆ CODE_ALLOWED, WO §8.3 한 줄 검사 | `diff(Ce3, WT)` ⊆ CODE_ALLOWED, WO §8.3 한 줄 검사 그대로. 그 밖의 COMMIT 진입 조건(L0–L5 PASS, Codex 구현 검토, 감사·커밋 사이 소스 불변, `srcpin` 일치)은 그대로. Codex 구현 검토는 §8.3에 따라 지적 없음이어야 한다 | B |
| §7.6 D2 HEAD | `<Ci>` | 그대로 `<Ci>` | B |
| §7.6 D2 부모 사슬 | Ci→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE | Ci→Ce3, Ce3→Ce2, Ce2→Ce, Ce→C1, C1→DIAG_BASE. 대상 커밋 Ci, Ce3, Ce2, Ce, C1 각각에 대해 `cat-file -p <x>` 조회 성공, 출력 머리의 `parent ` 행이 정확히 하나, 그 SHA = 기대 부모. 하나라도 어긋나면 STOP | B |
| §7.6 D2 diff 규칙 | `diff(DIAG_BASE, C1)` = {WO}, `diff(C1, Ce)` = {E1}, `diff(Ce, Ce2)` = {E2}, `diff(Ce2, Ci)` ⊆ CODE_ALLOWED | 앞 세 항목 그대로, `diff(Ce2, Ce3)` = {ERRATA-003}, `diff(Ce3, Ci)` ⊆ CODE_ALLOWED | B |
| §7.6 D2 문서 식별 | WO, ERRATA-001, ERRATA-002 (Ci tree의 blob, `cat-file -p` SHA-256, 길이) | 세 항목 그대로 + ERRATA-003: Ci tree의 blob = `ERRATA3_BLOB`, `cat-file -p` SHA-256 = `ERRATA3_SHA256`, 길이 = `ERRATA3_BYTES` | B |
| §7.6 식별값 대응 | `errata_*` = ERRATA-001 값, Ce는 D2 parent(Ce2)에서 확인. `errata2_*` = ERRATA-002 값, Ce2는 D2 parent(Ci)에서 확인 | 의미는 그대로. Ce3 사슬에서 확인 위치: Ce(`--errata-commit`)는 D2 parent(Ce2), Ce2(`--errata2-commit`)는 D2 parent(Ce3), Ce3(`--errata3-commit`)는 D2 parent(Ci). 각 문서의 sha256·bytes·blob은 Ci tree에서 확인 | B |
| §7.6 ATTEMPT_RESERVED | `attempt/3` = WO §16 키 + `errata_*` + `errata2_*` | `attempt/4` = attempt/3 키 전체(의미 유지) + `errata3_*` 네 키 (§7.5) | B |
| §9.1 실패 분류 표의 회차 명칭 | 4회차, 5회차 | §9.2: 그 표의 "4회차"는 이 ERRATA의 5회차, "5회차"는 6회차로 읽는다 | B |

7.7 Ce3 gate의 예산과 시간 (단계 A)

- 효력 시점은 단계 A다. Ce3 gate가 Ce3 고정 전에 실행되므로 이 조항을 단계 B에 두지 않는다.
- Ce3 커밋: 신규 최대 1회. 수정 예산 없음(ERRATA-002 §7.3 준용). 실패하거나 중단된 커밋 시도도 소비로 센다.
- 시간: Ce3 gate의 소비는 10800 s 계정(§3.4)에 더한다. 측정, 포함·제외, 잔여 부족 시 미시작, 실행 중 한도 도달 처리, 한도 도달 뒤 호출 제한은 ERRATA-002 §8.2 그대로다. 측정·보고는 수행 주체(Codex)가 한다.
- 이 조건들은 실행 권한이 아니다. Ce3 gate는 §7.6 형식의 별도 승인으로만 수행한다.

## 8. 회차·검증 예산 (단계 B)

8.1 IMPLEMENTATION 회차와 수정

- 이 ERRATA의 IMPLEMENTATION은 최대 2회다.
  - 5회차: 재개 회차. 이 ERRATA의 첫 구현 회차이고 FIX가 아니다.
  - 6회차: 5회차가 수정 가능한 검사 실패로 STOP한 뒤의 FIX 회차. 최대 1회.
- 1–4회차의 소비와 종료 기록은 그대로 둔다. 기존 종료 승인을 되살리지 않는다. ERRATA-002의 5회차(FIX)는 열리지 않았고, 이 ERRATA의 5회차와 다르다.
- 검사 실패 뒤 수정은 최대 1회(6회차)다. 절차 위반, 병렬 도구 호출, DENY, 권한 거절, hook 오류 등 ERRATA-002 §9.1의 즉시 종료 사유에는 쓸 수 없다. 이런 사유로 STOP하면 계속하려면 새 ERRATA가 필요하다.

8.2 pytest, ruff, mypy

| 검사 | 5회차 | 6회차 | CLEAN_COMMIT_E2E | 실제 최대 |
|---|---|---|---|---|
| pytest | 최대 2 | 최대 2 | 예약 2 | 6 |
| ruff | 최대 2 | 최대 2 | 최대 2 | 6 |
| mypy | 최대 2 | 최대 2 | 최대 2 | 6 |

- pytest의 기존 WO 한도 8 중 남는 2회는 추가 실행 권한이 아니다.
- 회차 사이에 남은 횟수를 옮겨 쓰지 않는다.
- 실패하거나 중단된 호출도 소비로 센다.

8.3 Codex 구현 검토

- ERRATA-002의 미사용 1회를 승계한다. 이 ERRATA에서 새로 더하지 않는다.
- 대상은 L0–L5를 통과한 최종 소스이고, 1회 검토한다.
- 지적이 하나라도 나오면 STOP한다. 검토 뒤 수정과 재검토 예산은 없다. 계속하려면 새 ERRATA가 필요하다.

8.4 커밋

- Ce3: 신규 최대 1회(§7.7).
- Ci: 기존 미사용 최대 1회.
- 실패하거나 중단된 커밋 시도도 소비로 센다.

8.5 분기별 실제 소비 상한

| 분기 | IMPL 회차 | pytest | ruff | mypy | Codex 검토 | Ci 커밋 | 결과 |
|---|---|---|---|---|---|---|---|
| 5회차 즉시 종료 사유로 STOP | 1 | 그때까지 실제 사용(≤2) | ≤2 | ≤2 | 0 | 0 | STOP, 새 ERRATA 필요 |
| 5회차 수정 가능 실패 → 6회차 실패나 즉시 종료 | 2 | ≤4 | ≤4 | ≤4 | 0 | 0 | STOP, 새 ERRATA 필요 |
| 5회차 통과 → Codex 검토 지적 | 1 | ≤2 | ≤2 | ≤2 | 1 | 0 | STOP, 수정·재검토 없음 |
| 5회차 실패 → 6회차 통과 → Codex 검토 지적 | 2 | ≤4 | ≤4 | ≤4 | 1 | 0 | STOP, 수정·재검토 없음 |
| 5회차 통과 → 검토 지적 없음 → Ci → E2E 통과 | 1 | ≤4 | ≤4 | ≤4 | 1 | 1 | 이후 gate는 별도 승인 |
| 5회차 실패 → 6회차 통과 → 검토 지적 없음 → Ci → E2E 통과 | 2 | ≤6 | ≤6 | ≤6 | 1 | 1 | 이후 gate는 별도 승인 |
| 위 두 경로에서 E2E 실패 | 1 또는 2 | ≤4 또는 ≤6 | ≤4 또는 ≤6 | ≤4 또는 ≤6 | 1 | 1 | STOP. Ci는 소비됨. 이 ERRATA에 E2E 뒤 수정 예산 없음 |
| PRECOMMIT_AUDIT 또는 COMMIT 실패 | 1 또는 2 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | ≤2 또는 ≤4 | 1 | 시도했으면 1 | STOP |

- 표의 값은 상한이다. 실제 보고는 실패·중단 호출을 포함한 실제 횟수로 한다.
- `srcpin`은 기존 한도(§3.3) 그대로다.

8.6 시간

- 모든 gate는 10800 s 계정을 이어 쓴다(§3.4, §7.7). 초기화·복구·연장하지 않는다.

## 9. 남은 구현과 실패 처리 (단계 B)

9.1 남은 구현

| 번호 | 내용 | 근거 |
|---|---|---|
| R1–R9 | ERRATA-002 §5.1 그대로 | ERRATA-002 |
| R10 | 4회차의 미완성 호출부 완성: `observation_check` 정의(ERRATA-001 §3.2 순서), `_b0_dust_events` 정의(ERRATA-002 §5.2 상태 전이) | §3.2 |
| R11 | 기존 시험 `test_diag_a`의 paths schema 기대값을 `moneylab.diag_m20_dd_01.paths/2`(ERRATA-001 §2.1)로 맞춤 | ERRATA-001 §2.1 |
| R12 | G1: §17 두 키, `watchcheck` 형식, `view --integrity-only` 인자·추가 출력과 기존 출력 유지, 시험 | §5 |
| R13 | G2: `gates` 키 집합, `SUMMARY_KEY_SCHEMA`, 성공 판정, C15·C16 실패 시험 | §6 |
| R14 | §7.5·§7.6의 인자, ATTEMPT_RESERVED attempt/4, D2 | §7.5, §7.6 |

- 5회차의 진입 해시는 §2.1의 4회차 종료 값이다(§7.6 "§9.4 4회차 진입" 행). 미완성 상태를 진입 전에 고치지 않는다.

9.2 실패 처리

- ERRATA-002 §9.1의 분류를 그대로 쓴다. 그 표의 "4회차"는 이 ERRATA의 5회차, "5회차"는 6회차로 읽는다.
- 병렬 도구 호출은 즉시 종료 사유로 유지한다(§4.3).
- ERRATA-002 §9.2의 "같은 사유 재발" 비교 범위를 5회차와 6회차 사이로 바꾼다. 기존 회차 사유와 비교하지 않는다.

## 10. 남은 단계와 미결

10.1 남은 단계 (각각 별도 승인, 순서대로)

1. 계약 검토: Codex와 사용자가 이 최종 검토본을 검토한다.
2. 발행본 생성: 별도 승인 시 Claude가 `STATUS` 한 줄만 바꾼 발행본을 새 파일로 쓰고 `ERRATA3_SHA256`·`ERRATA3_BYTES`·`ERRATA3_BLOB`을 보고한다.
3. 바이트 수락: 사용자가 `ERRATA3_SHA256`과 `ERRATA3_BYTES`를 수락한다(단계 A 효력).
4. 배치: 별도 승인 시 Codex가 발행본을 WT에 둔다.
5. Ce3 gate: §7.6 형식의 승인으로 Codex가 수행한다(Ce3 고정 시 단계 B 효력).
6. 후속 gate: 5회차, (필요 시) 6회차, PRECOMMIT_AUDIT, COMMIT, CLEAN_COMMIT_E2E, 그 뒤 gate는 각각 §7.6 형식의 별도 승인이 필요하다.

10.2 미결

1. Codex 검토 결과와 그에 따른 문구 정정
2. §3.2의 정정 기록은 원문 인용이 아닌 요약 표현이다. 원문 인용으로 바꿀지는 이번 범위 밖으로 남긴다.
3. Ce3 gate 진입 시 §2.1 기준과 실제 상태를 다시 대조한다. §2.2 관측은 그 대조를 대신하지 않는다.
