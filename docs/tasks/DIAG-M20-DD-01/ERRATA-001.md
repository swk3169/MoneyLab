# ERRATA-001: DIAG-M20-DD-01 — BH-B 현금 보존, 마지막 관측 뒤 이벤트, C13 순서, 고정 절차

## 0. Metadata

```text
ERRATA_SCHEMA: moneylab.work_order_errata/1
ERRATA_ID: ERRATA-001
TASK_ID: DIAG-M20-DD-01
STATUS: ACCEPTED
TARGET_WORK_ORDER: docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md
TARGET_WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
TARGET_WO_BYTES: 86441
TARGET_WO_BLOB: ec5c55b7fc5c97283326163c9b1a7ce9c96d9891
TARGET_WO_COMMIT: C1 = ee677cccc8777385087a76e17aaa8d3fda25b786
DIAG_BASE: dce0b8645800d3b287dca7950dae8c8fd2ad9a1c
FILE_PATH_AFTER_PLACEMENT: docs/tasks/DIAG-M20-DD-01/ERRATA-001.md
ENCODING: UTF-8, BOM 없음, LF, 끝 개행 1개
```

- 상태 표기는 위 `STATUS` 줄 하나뿐이다. 이 문서의 효력은 §1.1을 따른다.
- 파일 생성 자체는 수락, 발행, 배치, 실행 승인을 뜻하지 않는다.

## 1. 지위, 효력, 우선순위

1.1 효력의 두 단계

- 단계 A (절차 조항)
  - 대상: §5.2–§5.3(고정 절차, ERRATA_FIX gate), §5.5(식별값과 승인 형식), §6(예산·기록)
  - 사용자가 발행본의 `ERRATA_SHA256`과 `ERRATA_BYTES`를 채팅에서 수락한 때부터, 고정 절차를 수행하는 근거로만 효력을 가진다.
  - 단계 A는 Ce가 없어도 성립한다. Ce를 만드는 조건으로 Ce의 존재를 요구하지 않는다.
- 단계 B (구현·계산 정정)
  - 대상: §2(E1), §3(E2), §4(C13), §5.1(사슬과 diff 규칙), §5.4(바뀌는 기준 목록)
  - Ce가 §5.3의 사후 조건을 모두 만족해 고정된 뒤에만 구현, 시험, 감사, 계산에 적용된다.
  - Ce 고정 전에는 WO 본문 그대로다. 단계 B 조항을 근거로 코드를 쓰거나 시험을 실행하지 않는다.
- §7은 이 ERRATA의 정정 조항이 아니다. 기존 계약 안의 구현 결함과 미완성 작업 목록이며, 단계 A·B 어디에도 속하지 않는다.
- 운영 순서: 다음 구현(IMPLEMENTATION 3회차)은 Ce 고정 뒤 별도 Gate Authorization으로만 재개한다. §7의 분류는 Ce 고정 전 구현 재개를 허용하지 않는다.

1.2 우선순위

- (1) 안전·시스템·도구 제약과 (2) 저장소 절대 규칙(`CLAUDE.md`, `.claude/` guard·hook·settings, `docs/agent_workflow.md`)은 이 ERRATA보다 앞선다. 이 ERRATA는 이를 바꾸지 못한다.
- 효력이 생긴 범위에서 WO와 이 ERRATA가 충돌하면 이 ERRATA가 앞선다. 다루지 않은 조항은 WO 그대로다.
- WO 본문과 C1은 바꾸지 않는다.
- 이 ERRATA와 상위 규칙이 충돌하면 상위 규칙을 따르고 STOP한 뒤 보고한다.

1.3 근거 (기존 기록, CLAUDE_REPORTED)

- IMPLEMENTATION 2회차(2026-12-09T11:07:24Z–11:10:10Z)는 두 계약 공백으로 시험 전에 STOP했다.
  - BH-B `final_cash`: 기존 계산은 `cash = bp.residual_cash + sp.leg.cash_in`이고(`explore_1m.py`의 `_buy_and_hold`), `cash_in = notional − fee`다(`costs.py:142-144`). WO §10의 `exit_costs {fee, kappa, iota}`와 paths의 다른 값만으로는 `cash_in`을 복원할 수 없다. `final_value − dust_value`는 Decimal 지수 때문에 `format(x, "f")` 문자열까지 정확히 복원하지 못할 수 있다.
  - 마지막 관측 뒤 이벤트: `g_end` = E + 3일, `valuation_end` = R(E+1)이다(`portfolio.py:96-98`). 엔진 코드만으로는 `fill_time > R(E+1)`인 이벤트가 불가능하다고 단정할 수 없고, WO §9.4는 그 귀속을 정하지 않는다.

## 2. E1 — BH-B 경로의 현금 정보

2.1 WO §10 `targets.BH-B` 키 추가

| 키 | 값 | 출처 |
|---|---|---|
| `exit_state` | `SOLD`, `SELL_REFUSED`, `BUY_REFUSED` 중 하나 | 기존 BH-B 분기 결과 |
| `final_cash` | Decimal 문자열 | 기존 BH-B 계산이 결과 dict `buy_and_hold.BH-B.final_cash`에 넣은 바로 그 Decimal 값 |
| `exit_cash_in` | Decimal 문자열 또는 null | `exit_state = SOLD`일 때만 `sp.leg.cash_in` |

- `final_cash`, `exit_cash_in`, `dust_quantity`, `dust_value`, 마지막 점 값은 결과 dict를 만든 같은 한 번의 계산에서 얻은 Decimal 값을 그대로 보존한다. 따로 다시 계산하지 않는다.
- `final_value − dust_value`로 `final_cash`를 만들거나 복원하지 않는다.
- `targets.BH-A`의 키는 바꾸지 않는다.
- paths `schema`는 `moneylab.diag_m20_dd_01.paths/2`로 바꾼다. 실제 데이터로 만든 paths는 아직 없다.

2.2 분기별 값과 null 규칙 (없는 leg를 만들거나 금액을 추정하지 않는다)

| 키 | `BUY_REFUSED` (`bp.leg is None`) | `SELL_REFUSED` (`sp.leg is None`) | `SOLD` (`sp.leg` 있음) |
|---|---|---|---|
| `buy_refused` | `bp.refused` | null | null |
| `sell_refused` | null | `sp.refused` | null |
| `entry_costs` | null | `bp.leg` 비용 | `bp.leg` 비용 |
| `exit_costs` | null | null | `sp.leg` 비용 |
| `exit_cash_in` | null | null | `sp.leg.cash_in` |
| `quantity` | 기존 분기의 `Decimal(0)` (계획 Q는 쓰지 않는다, WO §9.9) | `bp.quantity` | `bp.quantity` |
| `residual_cash` | K0 | `bp.residual_cash` | `bp.residual_cash` |
| `final_cash` | 기존 분기 값 K0 | 기존 `cash` = `bp.residual_cash + Decimal(0)` | 기존 `cash` = `bp.residual_cash + sp.leg.cash_in` |
| `dust_quantity` | 기존 분기의 `Decimal(0)` | 기존 `dust_q` = `sp.remainder` | 기존 `dust_q` = `sp.remainder` |
| `dust_value` | 기존 분기의 `Decimal(0)` | 기존 `dust_v` = `dust_q * pn` | 기존 `dust_v` = `dust_q * pn` |
| 마지막 점 값 (s_n) | 기존 분기의 `final_value` = K0 | 기존 `final` = `cash + dust_v` | 기존 `final` = `cash + dust_v` |
| 중간 점 값 (s_1 … s_{n−1}) | K0 (WO §9.9 "모든 점의 값은 K0", `K0 + 0·price`로 다시 계산하지 않는다) | `bp.residual_cash + bp.quantity * price_i` | `bp.residual_cash + bp.quantity * price_i` |

2.3 저장값 결속 검사 (`BH_CASH_MISMATCH`)

- paths만으로 아래를 검사한다. 비교는 Decimal 값과 `format(x, "f")` 문자열이 모두 같아야 한다. 허용 오차는 없다.
- 공통
  1. `exit_state`와 §2.2의 null·비null 조합이 맞는다.
- `BUY_REFUSED` (기존 분기의 리터럴 값을 그대로 대조한다. 가격으로 다시 계산하지 않는다)
  2. `final_cash` = `residual_cash` = 모든 점(s_0 … s_n)의 값 = `format(K0, "f")` = `"1000000"`
  3. `quantity` = `dust_quantity` = `dust_value` = `format(Decimal(0), "f")` = `"0"`
  - 이 분기에서 `dust_quantity · pn`을 계산해 `dust_value`와 비교하지 않는다.
- 매수 성공 분기 (`SELL_REFUSED`, `SOLD`). 계산은 `Context(prec=50)`에서 기존 연산 순서대로 한다.
  4. `SELL_REFUSED`: `final_cash = residual_cash + Decimal(0)`, `dust_quantity = quantity`
  5. `SOLD`: `final_cash = residual_cash + exit_cash_in`
  6. `dust_value = dust_quantity * pn` (pn = A0 마지막 daily 행 `price`)
  7. 마지막 점 값 = `final_cash + dust_value`
- 하나라도 어긋나면 `BH_CASH_MISMATCH`로 STOP한다.
- 이 검사는 §4의 `OBS_CHECK`에 포함한다. `reproduction_values`도 같은 검사를 다시 하고, 통과한 뒤에만 `BH-B.final_cash = format(저장된 final_cash, "f")`를 반환한다.

2.4 유지

- RG3의 `BH-B.final_cash` 비교는 유지한다. 허용 오차 없이 WO 부록 A 문자열과 정확히 같아야 한다. RG3의 다른 필드와 비교 기준도 바꾸지 않는다.
- `run_explore` 결과 바이트와 `EXPECTED_RESULT_SHA256`(`bc89e55501421cefce0f1bcc47acee47004f1f284d625c9abc693e3d484f0b55`)은 바꾸지 않는다. 이 정정은 paths에만 영향을 준다.
- WO §22.1 (a) `run_explore = run_explore_paths()[0]`은 그대로다.

2.5 도달 가능성과 시험 (WO §22.1 추가)

- 정상 BH-B 경로의 도달 가능 분기
  - 제약 규칙에서 매수 수량은 `Q = floor(raw/s)·s`로 step s의 정수배다(WO §9.9). 같은 s로 전량 매도하면 `Q_s = floor(q/s)·s = q`이므로 매도 성공 뒤 `sp.remainder = 0`이다.
  - 정상 BH-B 경로에서 도달 가능한 분기는 `SOLD`(dust 0), `BUY_REFUSED`, `SELL_REFUSED`다. `SOLD`이면서 `remainder > 0`인 경우는 정상 BH-B 경로에서 도달하지 않는다.
  - 단위나 step만 바꿔 "매도 성공 뒤 반올림 dust"를 정상 경로 사례로 만들지 않는다.
- 공통 조건
  - 비용 모형, 주문 규칙, 가격은 시험이 계산 전에 명시적으로 정한 합성 값이다. 실행 도중 바꾸지 않는다.
  - 정상 입력 검증(`CostModel`, `OrderRules`, `require_*`의 검사)을 우회하지 않는다.
  - 각 사례는 분기 전제를 시험 안에서 단언한다(아래). 전제가 성립하지 않으면 시험은 실패한다. 이름이나 대역 종류로 분기를 가정하지 않는다.
- (i-1) `SOLD`, 정상 경로
  - 손계산이 가능하도록 시험이 K0, p0, pn, 수수료율, κ, ι, qty_step, 최소 주문액을 정한다. 조건은 WO §9.9 식으로 확인 가능한 것이어야 한다.
    - 매수 성공: `S ≤ K0`, `Q > 0`, `N = Q·E_b ≥ m`
    - 매도 성공: `Q_s = q ≥ s`, `N_s = Q_s·E_s ≥ m`
  - 기대값(Q, S, 수수료, `residual_cash`, `cash_in`, `final_cash`, `final_value`)은 시험 안에서 WO §9.9 식으로 손계산해 Decimal 리터럴로 적는다. 시험 대상 코드의 출력에서 기대값을 얻지 않는다.
  - 단언: `bp.leg is not None`, `sp.leg is not None`, `sp.remainder == 0`, `exit_state == "SOLD"`, 각 기대값 일치, §2.3 통과
  - 기존 시험 대역 `world`를 추가로 쓸 수 있다. 이 경우에도 결과의 BH-B 분기를 먼저 단언하고, 이름으로 성공을 가정하지 않는다.
- (i-2) `BUY_REFUSED`, 정상 경로
  - 최소 주문액이 K0보다 큰 합성 주문 규칙
  - p0와 중간·마지막 가격에 소수 자릿수가 있어야 한다(예: 소수점 아래 둘째 자리 이상). `K0 + 0·price`로 다시 계산하면 문자열 자릿수가 달라질 수 있는 조건을 일부러 만든다.
  - 단언: `bp.leg is None`, `exit_state == "BUY_REFUSED"`, 모든 점의 값 문자열 = `"1000000"`, `quantity`·`dust_quantity`·`dust_value` 문자열 = `"0"`, paths `final_cash` 문자열 = 결과 dict `final_cash` 문자열, 마지막 점 값 문자열 = 결과 dict `final_value` 문자열, §2.3 통과
- (i-3) `SELL_REFUSED`, 정상 경로
  - 매수는 성공하고, 마지막 가격 하락으로 매도 교환액 `N_s`가 최소 주문액에 못 미치는 합성 가격
  - 단언: `bp.leg is not None`, `sp.leg is None`, `exit_state == "SELL_REFUSED"`, `dust_quantity = quantity`, `dust_value = dust_quantity * pn`, 마지막 점 = `final_cash + dust_value`, paths 값 = 결과 dict 값(문자열), §2.3 통과
- (i-4) 비정규 초기 수량 주입 단위 시험 (`SOLD`, `remainder > 0`)
  - step의 정수배가 아닌 초기 수량 q를 시험에서 명시적으로 정해 `plan_sell(q, pn, costs, rules)`를 정상 인자 검증 그대로 호출한다. 이 q는 엔진의 dust 보유 상태와 같은 종류의 입력이다.
  - 그 결과로 BH-B 항목을 만들고 `final_cash = r + sp.leg.cash_in`, `dust_quantity = sp.remainder > 0`, `dust_value = dust_quantity * pn`, 마지막 점 = `final_cash + dust_value`, §2.3 통과를 확인한다.
  - 시험 이름과 주석에 "합성 주입 경로, 정상 BH 경로에서 도달하지 않음"을 표시한다. 정상 BH 경로에서 도달한 사례로 보고하지 않는다.
- (j) 변조 거부: `final_cash` 1자리, `exit_cash_in` 1자리, `exit_state` 교체, §2.2 null 규칙 위반, `BUY_REFUSED` 점 값의 자릿수 변경(`"1000000"` → `"1000000.00"`)을 각각 `BH_CASH_MISMATCH`로 거부한다.

## 3. E2 — 마지막 관측 뒤 이벤트

3.1 정의

- `last_ref` = A0 daily 격자 G의 마지막 값(R(E+1), WO §9.2)
- 아래 중 하나라도 `fill_time > last_ref`이면 `EVENT_AFTER_LAST_OBSERVATION`으로 STOP한다.
  - A0 원장 `trades`
  - B0 원장 `trades` (C0는 B0 원장을 쓰므로 여기에 포함된다)
  - B0 `refused` (`RefusedOrder.fill_time`)
- `fill_time = last_ref`는 허용한다. 오른쪽 끝 이벤트이고 k = n이다(WO §9.4).
- 기존 엔진, 거래, 평가 범위는 바꾸지 않는다. 이벤트를 지우거나 마지막 관측점으로 옮기지 않는다.
- BH-A·BH-B 경로에는 원장 이벤트가 없다. 비용 귀속은 WO §9.8·§9.9의 k = 1, k = n 그대로다.

3.2 공개 함수 (WO §8.1 추가)

- `observation_check(paths_bytes) -> None`
  - paths를 엄격하게 파싱한 뒤 다음 순서로 검사하고, 실패하면 `DiagnosticMismatch(code)`를 던진다.
    1. `GRID_MISMATCH` (WO §9.2)
    2. `OBS_STATE_MISMATCH` (WO §9.3)
    3. `EVENT_AFTER_LAST_OBSERVATION` (§3.1)
    4. `BH_CASH_MISMATCH` (§2.3)
  - 진단 값을 반환하거나 출력하지 않는다.
- `diagnostic_summary`와 `reproduction_values`는 각자 필요한 위 검사를 다시 하고, 같은 코드로 거부한다.
- `diag_run.py`의 import 허용(WO §7.4 "`explore_1m`의 public 이름")에 이 함수가 포함된다.

3.3 이름

- 코드 상수, 예외 `code`, WO §17 `REASON` 값, 시험 이름에서 `EVENT_AFTER_LAST_OBSERVATION` 하나만 쓴다.

3.4 시험

- WO §22.1 (k) 경계
  - `fill_time = last_ref`는 통과한다(k = n).
  - `fill_time = last_ref + 1 s`는 A0 체결, B0 체결, B0 거부 주문 각각에서 `EVENT_AFTER_LAST_OBSERVATION`으로 거부된다.
  - 원장 데이터는 합성 paths를 변조해 만든다.
- WO §22.3 추가
  - `run_explore_paths`를 시험 대역으로 바꿔 C13에서 각 `OBS_CHECK` 사유(`GRID_MISMATCH`, `OBS_STATE_MISMATCH`, `EVENT_AFTER_LAST_OBSERVATION`, `BH_CASH_MISMATCH`)와 RG3 실패가 나게 한다.
  - 확인 항목
    - `STATUS=FAIL`, `STEP=C13`, 해당 `REASON`
    - `ATTEMPT_CONSUMED=YES`
    - `PATHS_EXISTS=NO`, `SUMMARY_EXISTS=NO`, `ATTEMPT_RESERVED_EXISTS=YES`
    - stage와 `ATTEMPT_RESERVED` 보존
    - 진단 값이 표준출력에 없다.

## 4. C13 순서

- WO §14 C13을 다음으로 바꾼다. 메모리에서만 확인한다.
  1. RG1
  2. RG2a
  3. `OBS_CHECK` (`observation_check`: 격자, 상태, 마지막 관측 뒤 이벤트, BH-B 현금 결속)
  4. RG3 (`reproduction_values`, 경로 기반 값 대조)
- 하나라도 실패하면 paths와 summary를 쓰지 않고, 진단 값을 표시하지 않는다.
- C13은 C10(stage 생성) 뒤이므로 실패하면 시도는 소비된다. 이미 만든 디렉터리와 파일은 지우거나 고치지 않는다. WO §17의 실제 파일 상태 관측 규칙은 그대로다.
- 출력 스키마
  - WO §17 키 집합에 `OBS_CHECK`(`PASS`, `FAIL`, `NOT_RUN`)를 더한다.
  - WO §17 `REASON` 허용 목록에 `GRID_MISMATCH`, `OBS_STATE_MISMATCH`, `EVENT_AFTER_LAST_OBSERVATION`, `BH_CASH_MISMATCH`를 더한다.
  - WO §11 `gates`에 `OBS_CHECK`를 더한다. `SUMMARY_KEY_SCHEMA`는 이를 반영해 계산 전에 고정한다.
  - WO §25 STOP 조건에 `EVENT_AFTER_LAST_OBSERVATION`과 `BH_CASH_MISMATCH`를 더한다.

## 5. 고정 절차, 커밋 사슬, 식별값

5.1 사슬과 diff 규칙 (WO §6.1, §6.3, §6.4 정정, 단계 B)

- DIAG_BASE → C1 → Ce → Ci
  - Ce의 유일한 부모는 C1, Ci의 유일한 부모는 Ce다.
- `diff(DIAG_BASE, C1)` = {`docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md`} (변경 없음)
- `diff(C1, Ce)` = {`docs/tasks/DIAG-M20-DD-01/ERRATA-001.md`}, 상태 `A` 하나
- `diff(Ce, Ci)` ⊆ CODE_ALLOWED
- `diff(DIAG_BASE, Ci)` = {WO, ERRATA-001} ∪ `diff(Ce, Ci)`
- PROTECTED 예외에 "ERRATA_FIX gate의 Ce에서 수락된 발행본 바이트 그대로 `ERRATA-001.md`를 최초 생성하는 것"을 더한다. 그 밖의 `docs/tasks/DIAG-M20-DD-01/**` 변경은 계속 금지다.
- 커밋 예산: C1 1, Ce 1(신규), Ci 1

5.2 고정 순서 (단계 A)

1. 외부 검토: 사용자와 외부 검토자가 이 문서를 검토한다.
2. 발행: 사용자의 별도 승인이 있으면 Claude가 `C:/mltmp/diag-m20-dd-01-review/ERRATA-001.ISSUED.md`를 새 파일로 쓴다.
   - 발행본은 검토를 거쳐 확정된 본문에서 `STATUS:` 줄 하나만 `STATUS: ACCEPTED`로 바꾼 것이다(`CLAUDE.md`: ACCEPTED ERRATA만 적용). 그 밖의 바이트는 바꾸지 않는다.
   - LF, BOM 없음. `ERRATA_SHA256`, `ERRATA_BYTES`, `ERRATA_BLOB`(`git hash-object --no-filters`)을 보고한다(CLAUDE_REPORTED).
3. 수락: 사용자가 발행본의 `ERRATA_SHA256`과 `ERRATA_BYTES`를 채팅에서 수락한다. 수락 기록을 반영하려고 파일을 다시 고치지 않는다.
4. 배치: 사용자가 발행본을 WT의 `docs/tasks/DIAG-M20-DD-01/ERRATA-001.md`에 바이트 그대로 수동 복사한다.
   - 사용자가 제공하는 배치 파일 해시는 `USER_REPORTED`로 기록한다. 독립 재검증이 없으면 `INDEPENDENT`라고 쓰지 않는다.
5. ERRATA_FIX gate (§5.3)

5.3 ERRATA_FIX gate

승인 형식 (Ce가 아직 없으므로 `ERRATA-001@<Ce>`를 쓰지 않는다):

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 ERRATA_FIX WO@ee677cccc8777385087a76e17aaa8d3fda25b786
WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
WO_BYTES: 86441
ERRATA_SHA256: <수락값>
ERRATA_BYTES: <수락값>
ERRATA_BLOB: <발행 보고값>
EXPECTED_HEAD: ee677cccc8777385087a76e17aaa8d3fda25b786
```

진입 조건 (하나라도 다르면 STOP):

- HEAD = C1, branch = `codex/diag-m20-dd-01`, index 비어 있음
- `git status --porcelain=v1 --untracked-files=all`이 정확히 다음 4줄이다.
  - ` M src/moneylab/analytics/metrics.py`
  - ` M src/moneylab/backtest/explore_1m.py`
  - ` M tests/test_explore_1m.py`
  - `?? docs/tasks/DIAG-M20-DD-01/ERRATA-001.md`
- 부분 구현 파일의 원바이트 SHA-256 (IMPLEMENTATION 2회차 보고값, CLAUDE_REPORTED)
  - `src/moneylab/analytics/metrics.py` = `43e03f428eb8dfb77828f2d8a4a6cdcf1f198024217a7694d0e94cf0b94b010c`
  - `src/moneylab/backtest/explore_1m.py` = `74619643a4dc46826be4ff0e0ee5e12f5ec90f7dea0f5102268d8db3d0f0ab18`
  - `tests/test_explore_1m.py` = `dbed2ce70858e3edce4fd8c4a6fd27933a72d5704ecdabe16a11898921d10b54`
  - 변경 없는 `tests/test_metrics.py` = `ca804c70469c53be726aa30f2bd1111a64660157158e98bb388b3560191613d5`
- 배치 파일 검증은 보호 경로이므로 git 읽기 명령만 쓰고, 보호 경로와 sed를 섞지 않는다.

실행 (각 호출 하나씩 순차):

1. `git add -- docs/tasks/DIAG-M20-DD-01/ERRATA-001.md` 1회. `git add .`, `git add -A`는 쓰지 않는다.
2. staged 검사: `git diff --cached --name-status` = `A` 그 경로 하나, `git diff --cached --check` 통과, `git ls-files -s -- <경로>`의 blob = `ERRATA_BLOB`
3. 커밋 1회. 메시지는 아래와 같다.

```text
docs(task): add DIAG-M20-DD-01 ERRATA-001

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

커밋 금지 사항: amend, `--no-verify`, push를 쓰지 않는다.

사후 조건 (하나라도 다르면 STOP, 고치지 않는다):

- `git rev-parse HEAD` = Ce, `git rev-list --parents -n 1 Ce`의 부모가 C1 하나
- `git diff-tree --no-commit-id --name-status -r C1 Ce` = `A docs/tasks/DIAG-M20-DD-01/ERRATA-001.md` 한 줄
- committed blob: `git ls-tree Ce -- <경로>`의 blob = `ERRATA_BLOB`, `git cat-file -s <blob>` = `ERRATA_BYTES`
- `git ls-tree Ce -- docs/tasks/DIAG-M20-DD-01/WORK_ORDER.md`의 blob = `ec5c55b7fc5c97283326163c9b1a7ce9c96d9891`
- index 비어 있음, status는 정확히 ` M` 3줄(untracked 없음)
- 부분 구현 3개 파일과 `tests/test_metrics.py`의 원바이트 SHA-256이 진입값과 같다. stage하거나 고치지 않는다.
- stash, restore, checkout, reset, clean을 쓰지 않는다.

보고:

- Ce, Ce tree, 부모, 변경 집합, staged·committed blob (GIT_VERIFIABLE)
- 보존 해시와 실행 결과 (CLAUDE_REPORTED)
- 사용자 제공 해시 (USER_REPORTED)
- 이 gate는 구현을 재개하지 않는다. 보고 뒤 멈춘다.

5.4 Ce 고정 뒤 바뀌는 기준 (단계 B)

| 위치 | 기존 | 정정 |
|---|---|---|
| WO §6.1 | DIAG_BASE → C1 → Ci | §5.1 |
| WO §6.3 | C1 생성 예외 | Ce 생성 예외 추가 |
| WO §6.4 | C1 1, Ci 1 | C1 1, Ce 1, Ci 1 |
| WO §13 D2 | HEAD = Ci, parent(Ci) = C1, parent(C1) = DIAG_BASE | HEAD = Ci, parent(Ci) = Ce, parent(Ce) = C1, parent(C1) = DIAG_BASE, §5.1의 diff 규칙, §5.5의 ERRATA 식별값 검사, Ci tree의 WO blob = `ec5c55b7…` |
| WO §16 | `attempt/1`, `contract_commit` = C1 | `schema` = `moneylab.diag_m20_dd_01.attempt/2`, `contract_commit` = C1 유지, §5.5의 `errata_*` 키 추가 |
| WO §12.1 승인 인자 | §2 값, Ci, C1, … | §5.5의 ERRATA 인자 추가 |
| WO §10, §11, §14, §17, §25 | WO 본문 | §2–§4 |
| WO §22.1, §22.3 | WO 본문 | §2.5, §3.4 추가 |
| WO §23.1 L0·L5 (IMPLEMENTATION 3회차) | WT HEAD = C1 | WT HEAD = Ce, status 변화는 CODE_ALLOWED 안 |
| WO §24 | 10행 | IMPLEMENTATION 2회차 STOP 뒤에 ERRATA_FIX(쓰기: ERRATA 1경로, Ce)를 넣고 IMPLEMENTATION을 재개(3회차) |
| PRECOMMIT_AUDIT | diff 기준 C1 | `diff(Ce, WT)` ⊆ CODE_ALLOWED. WO §8.3 한 줄 검사는 DIAG_BASE 기준 유지(Ce의 `metrics.py` blob = DIAG_BASE blob) |
| COMMIT | Ci 부모 C1 | Ci 부모 Ce |
| CLEAN_COMMIT_E2E, PRECHECK, COMPUTE, INTEGRITY | 계보 C1 | 정정된 D2 계보. SRC_SET·매니페스트 규칙(WO §7.3.2–§7.3.3)은 그대로(Ci 기준) |

5.5 ERRATA 식별값과 승인 형식

식별값 대응 (모든 gate 승인문은 아래 이름만 쓴다):

| 승인값 | 정의 | `diag_run.py` 인자 | `ATTEMPT_RESERVED` 키 | 검사 위치 |
|---|---|---|---|---|
| Ce | `ERRATA-001@<Ce>`의 커밋 | `--errata-commit` | `errata_commit` | ERRATA_FIX 사후 조건(HEAD), D2(parent(Ci) = Ce) |
| `ERRATA_SHA256` | 발행본 원바이트 SHA-256 | `--errata-sha256` | `errata_sha256` | 발행 보고, 수락, D2: SHA-256(`git cat-file -p <Ci>:docs/tasks/DIAG-M20-DD-01/ERRATA-001.md`) |
| `ERRATA_BYTES` | 발행본 바이트 수 | `--errata-bytes` | `errata_bytes` | 발행 보고, 수락, ERRATA_FIX 사후 조건(`git cat-file -s`), D2(같은 출력의 길이) |
| `ERRATA_BLOB` | `git hash-object --no-filters <발행본>` | `--errata-blob` | `errata_blob` | 발행 보고, ERRATA_FIX staged·committed blob, D2(`git ls-tree <Ci>`의 blob) |

- 이 대응은 WO §13 D2의 git 읽기 명령 제한(`rev-parse`, `cat-file -p`, `diff --name-only`, `status`, `ls-tree`)을 따른다. `git cat-file -s`는 ERRATA_FIX gate에서만 쓴다.
- D2에서 하나라도 다르면 STOP한다. WO §12.1에 따라 인자 값은 승인값과 같아야 한다.

Ce 이후 승인 형식 (Ce 생성 뒤의 모든 gate):

```text
GATE_AUTHORIZATION: DIAG-M20-DD-01 <GATE> WO@ee677cccc8777385087a76e17aaa8d3fda25b786 ERRATA-001@<Ce>
WO_SHA256: f95042292fb2293db74db2aa2736366c8ffcf5d605d226126eeb93e63b97489d
WO_BYTES: 86441
ERRATA_SHA256: <수락값>
ERRATA_BYTES: <수락값>
ERRATA_BLOB: <발행 보고값>
EXPECTED_HEAD: <gate별 기대 HEAD>
```

- Ce 생성 전 승인(ERRATA_FIX)에는 `ERRATA-001@<Ce>`가 없고, Ce 생성 뒤 승인부터 붙인다.
- ERRATA_FIX 승인과 Ce 이후 승인의 `ERRATA_SHA256`, `ERRATA_BYTES`, `ERRATA_BLOB` 값은 같아야 한다.
- 두 문서의 식별값 중 하나라도 다르거나 빠지면 그 승인은 무효이고 STOP한다.

## 6. 예산과 기록

6.1 횟수 예산 (자동 복구·상한 확대 없음)

| 항목 | 소비 / 상한 |
|---|---|
| IMPLEMENTATION 라운드 | 2/3 |
| `BUDGET_FIX` | 1/2 |
| pytest | 0/8 (IMPLEMENTATION 최대 6, E2E 예약 2는 IMPLEMENTATION에서 사용 불가) |
| ruff, mypy | 0 |
| C1 | 1/1 |
| Ce | 0/1 (신규) |
| Ci | 0/1 |

- ERRATA_FIX는 IMPLEMENTATION 라운드, FIX, pytest, ruff, mypy, Ci를 쓰지 않는다.
- 다음 구현은 IMPLEMENTATION 3회차이자 FIX 2회차이며, Ce 고정 뒤 별도 승인이 필요하다. 3회차는 마지막 라운드이고, 그 뒤 남는 FIX는 없다.

6.2 시간 (`BUDGET_TIME_SECONDS` 14400)

- 1회차: 시작 2026-12-09T10:56:45Z. 종료 기록이 없어 2회차 첫 호출 11:07:24Z까지를 상한 639 s로 둔다. 승인 대기가 섞인 추정 상한이다.
- 2회차: 11:07:24Z–11:10:10Z, 166 s (측정)
- 누적 상한 805 s, 잔여 최소 13595 s. 이 값을 초기화하거나 복구하지 않는다.
- ERRATA_FIX gate의 첫·마지막 도구 호출 차이를 이 누적에 더한다.
- 계약·ERRATA 문서의 작성·검토 시간은 별도로 기록하고, 이 한도에서 제외한다.

6.3 `BUDGET_SAME_FAIL`

- 두 STOP을 사유별로 1건씩 보존한다. 기존 기록을 초기화하지 않는다.

| 사유 | 회차 | 건수 | 내용 |
|---|---|---|---|
| 절차 위반 (병렬 호출) | 1회차 | 1 | 병렬 호출 7건, 시험 미실행 |
| 계약 공백 | 2회차 | 1 | BH-B `final_cash`, 마지막 관측 뒤 체결, 시험 미실행 |

- 같은 사유가 다시 생기면 그 사유는 2건이 되고, WO §23.2의 반복 실패 규칙(IMPLEMENTATION 종료와 보고, 계속하려면 새 ERRATA)을 적용한다.

6.4 유지되는 절차 기록

- WORKSPACE_SETUP 검증 중 보호 경로를 포함한 복합 읽기 명령의 guard 차단 1건
- C1 검증 중 병렬 호출 위반(8건 동시 전송)과 guard 차단. C1은 사용자가 수동으로 만들었다.
- 계약 검토 단계의 병렬 편집 위반 v2 5건, v4 2건 (WO §28.5)
- IMPLEMENTATION 1회차: 병렬 호출 위반 7건으로 STOP
- IMPLEMENTATION 2회차: 계약 공백으로 STOP. 새 위반 없음

6.5 결정 기록 (사용자 결정, 채팅)

- 문서 작성·검토 시간은 별도 기록하고 구현 시간 한도에서 제외한다(§6.2).
- ERRATA_FIX 시간은 14400 s 한도에 합산한다(§6.2).
- 두 STOP은 사유별 1건씩 보존하고, 같은 사유가 재발하면 반복 실패 규칙을 적용한다(§6.3).
- 발행 때는 `STATUS:` 한 줄만 바꾼다(§5.2). 효력은 §1.1을 따르며, 파일 생성 자체는 승인이 아니다.

## 7. 기존 계약 안의 구현 결함과 미완성 작업 (정정 조항 아님)

- 이 절은 이 ERRATA의 효력 단계(§1.1)에 속하지 않는다. 처리는 Ce 고정 뒤 별도로 승인되는 IMPLEMENTATION 3회차에서 한다.
- B0 dust 재구성 결함
  - 현재 부분 구현은 `qty_before > 0`만으로 `DUST_CARRIED_INTO_POSITION`을 판정한다.
  - 엔진은 매수 직전 상태가 `FLAT_WITH_DUST`일 때만 이 이벤트를 만든다(`constrained_run.py:305-308`). WO §18 RG3 `B0.dust` 일치를 위해 고친다.
  - 재구성은 체결·거부 행을 시간순으로 따라가며 엔진의 상태 전이와 거부 이벤트 의미를 재현한다.
    - 매수 체결 → LONG
    - 매도 체결 → 남은 수량 > 0이면 FLAT_WITH_DUST(가상 아님이면 `DUST_FROM_ROUNDING`), 아니면 FLAT
    - 거부된 매도 → 가상 아님이면 `DUST_FROM_MIN_ORDER_REFUSAL`(수량 0 포함), 상태는 수량 > 0이면 FLAT_WITH_DUST, 아니면 FLAT
    - 거부된 매수 → 상태 변화 없음
  - 시험: LONG 상태 매수와 FLAT_WITH_DUST 상태 매수를 구분하는 합성 시험을 추가한다.
- BH-B 매수 거부 점 값
  - 현재 부분 구현의 BH 점 생성은 중간 점을 `base + q·price`로 계산한다. 매수 거부 분기에서 이 식은 `K0 + 0·price`가 되어 가격 자릿수에 따라 `"1000000"`과 다른 문자열을 낼 수 있다. WO §9.9("모든 점의 값은 K0")에 맞춰 K0를 그대로 쓰도록 고친다. 시험은 §2.5 (i-2)다.
- 아직 작성하지 않은 항목과 미실행 상태
  - `tests/test_metrics.py`의 WO §22.2 시험
  - CODE_ROOT의 `diag_run.py`, `test_diag_run.py`, `pytest.ini`
  - L0–L5는 한 번도 실행하지 않았다.

## 8. 미결

- 없음. 이전 미결 Q1–Q3는 §6.5의 결정으로 해소했다.
