# Upbit KRW-BTC 실전 전환 준비: 설계 (LIVE-PREP-01)

상태: **설계 문서.** 이 문서와 뒤따르는 구현 PR은 주문을 내지 않는다. API 키를 읽지 않고, 요청에 서명하지 않으며,
Upbit 주문·계좌 엔드포인트를 호출하지 않는다. 실제 주문, 키 사용, 자동매매, 실거래 자금은 사용자의 명시적
승인 전에는 구현하지 않는다(`CLAUDE.md` 절대 규칙 1). 이 문서가 준비하는 것은 순수 로직과 모의 어댑터뿐이다.

- 기준: `docs/live_execution_design.md`(Polymarket용 설계, 미구현), `src/moneylab/backtest/order_rules.py`
  (`readiness`는 어떤 입력에도 NOT_LIVE_READY), `src/moneylab/risk/kill_switch.py`(잠기는 중단 장치),
  `src/moneylab/execution/base.py`(`ExecutionClient`), LT-FWD-01·02 사전등록과 엔진(`backtest/lt_fwd.py`,
  `backtest/lt_fwd_ddc.py`).
- 증거 등급: 이 문서의 Upbit 사실은 저장소에 이미 기록된 것만 쓴다(최소 주문 5,000 KRW와 호가 단위 1,000 KRW는
  `vt_m60.order_rules()`의 DOC_PUBLIC, 수량 단위는 UNCONFIRMED). 주문 종류, 인증 방식, 주문 상태 값, 요청 한도,
  계정 수수료는 **확인하지 않았다(UNVERIFIED)**. 실거래 어댑터를 만들기 전에 공식 문서와 실제 응답으로 확인한다
  (`CLAUDE.md` 절대 규칙 5).

## 1. 목표와 범위

- 목표: LT-FWD 후보가 사전등록 판정을 통과하면, 사용자가 자기 Upbit 키로 작은 금액부터 켤 수 있게 나머지를 모두
  준비해 둔다. 판단(목표 비중)에서 주문 의도, 주문 전 검사, 제출, 체결 반영, 대조, 중단까지를 키 없이 모의
  어댑터로 끝까지 돌리고 테스트한다.
- 이번 범위(구현 PR 두 개, 7절): 주문 의도 계산, 위험 한도, Upbit용 중단 조건, 모의 어댑터, 부분 체결·대조·중복
  방지·장애 복구의 상태 기계, 주문 전 dry-run 경로.
- 범위 밖(별도 명시 승인 필요): 실제 Upbit 어댑터(HTTP 주문·취소·조회), 키 보관과 서명, 예약 작업 등록,
  자금 이동. 이 문서는 그 어댑터가 지켜야 할 조건만 적는다(5절).
- 판정과의 관계: 실전 전환은 사전등록 판정 결과(LT-FWD-01 2027-12 최종, 중간 보고는 판정이 아님)를 바꾸지 않는다.
  study 폴더, 기록기, 엔진, 예약 작업은 건드리지 않는다.

## 2. 지금 상태와 빈칸

| 있는 것 | 실전에 모자란 점 |
|---|---|
| `order_rules.plan_buy`·`plan_sell`: 최소 주문, 수량 단위, 비용을 Decimal로 계산 | 계획만 한다. 주문 상태, 부분 체결, 재시도가 없다 |
| `order_rules.readiness`: NOT_LIVE_READY와 고정 사유 5개 | 사유를 없앨 수단이 없다(3절) |
| `risk.kill_switch.KillSwitch`: 잠김, 콜백, `reset("RESET")`, 수동 중단 파일 | 조건이 Polymarket 호가·YES 수량·float 기준이다 |
| `execution.base.ExecutionClient`: submit / cancel / cancel_all | 주문 조회, 잔고 조회, 멱등 키가 없다 |
| LT-FWD 엔진: 목표 비중, 리밸런스 판단(밴드 10%p), 체결 시나리오 | 가상 체결만 있다 |

## 3. NOT_LIVE_READY를 없애는 조건

`order_rules.FIXED_NOT_READY_REASONS`의 다섯 사유마다, 무엇이 생기면 그 사유가 빠지는지 정한다. 새 함수
`live.readiness.live_readiness(...)`가 이 조건을 하나씩 확인하고, 남은 사유를 돌려준다. 기존 `order_rules.readiness`는
바꾸지 않는다(백테스트 라벨은 그대로 NOT_LIVE_READY).

| 사유 | 빠지는 조건 | 누가 |
|---|---|---|
| `account_fee_unconfirmed` | 사용자가 자기 계정의 KRW-BTC 수수료율과 확인 날짜를 설정 파일에 적는다(값, `confirmed_at`, 출처 "사용자 계정 화면") | 사용자 |
| `partial_fill_not_implemented` | 주문 상태 기계가 부분 체결을 누적하고, 남은 수량을 취소하거나 다음 판단으로 넘긴다(4.4). 모의 어댑터 시험 통과 | 구현 PR B |
| `order_state_reconciliation_not_implemented` | 대조기가 로컬 일지와 거래소(모의) 주문·잔고를 비교해 차이를 중단 사유로 낸다(4.5) | 구현 PR B |
| `duplicate_order_prevention_not_implemented` | 주문 의도마다 멱등 키를 만들고, 제출 전에 일지에 먼저 적어 같은 키의 두 번째 제출을 거부한다(4.2) | 구현 PR A·B |
| `failure_recovery_not_implemented` | 재시작하면 일지의 미완료 의도를 거래소(모의) 조회로 먼저 확정한 뒤에만 새 판단을 한다(4.6) | 구현 PR B |

여기에 실전 전용 조건 세 개를 더한다. 다섯 사유가 모두 빠져도 이 셋이 남으면 NOT_LIVE_READY다.

- `rules_unconfirmed`: `order_rules.rule_labels`에 RULES_UNCONFIRMED가 남아 있다(지금은 수량 단위). 공식 문서나 실제
  응답으로 DOC_PUBLIC이 되어야 빠진다.
- `live_adapter_not_implemented`: 실제 어댑터가 없다. 이 문서의 범위에서는 항상 남는다.
- `owner_approval_missing`: 사용자의 서면 승인(날짜, 후보, 한도)이 설정 파일에 없다.

## 4. 구성 요소 (`src/moneylab/live/`, 새 패키지)

```
판단(목표 비중, 직전 상태) -> intent.plan_intent -> limits.check -> kill.allows -> journal.record_intent
    -> adapter.place (모의) -> orders.apply_update (부분 체결 누적) -> reconcile.compare -> kill.evaluate
```

- 의존: `live/`는 `domain`, `backtest.order_rules`, `backtest.costs`, `risk.kill_switch`만 import한다. `providers`와 LT-FWD
  기록기는 import하지 않는다(아키텍처 시험에 추가). 돈과 수량은 모두 `Decimal`이다(float 거부, `order_rules.require_decimal`).

### 4.1 주문 의도 (`live/intent.py`)

- 입력: 시장(`KRW-BTC`), 목표 비중 w, 현재 KRW 현금, 현재 BTC 수량, 기준 가격 P(판단에 쓴 가격), 규칙(`OrderRules`),
  비용(`CostModel`, 사용자 확인 수수료), 판단 식별자(study, 후보, 기록일).
- 리밸런스 판단은 LT-FWD와 같은 규칙을 쓴다: 목표 0이면 전량 매도, 현금에서 진입, 그 밖에는 |w − 현재 비중| ≥ 밴드일 때만.
  밴드와 규칙은 인자로 받고, LT-FWD 엔진을 import하지 않는다(값은 후보의 사전등록에서 사용자가 설정에 적는다).
- 수량: 매수는 `plan_buy`, 매도는 `plan_sell` 그대로. 최소 주문 미만이면 의도 없음(사유 `below_min_order`).
- 지정가: 매수는 P × (1 + 허용 슬리피지), 매도는 P × (1 − 허용 슬리피지)를 호가 단위로 내림(매수)·올림(매도)한
  값. 시장가 주문은 쓰지 않는다(체결 가격 상한이 없다).
- 결과 `OrderIntent`: side, 수량, 지정가, 예상 명목 금액, 멱등 키, 만든 시각, 근거(판단 식별자, w, P).

### 4.2 멱등 키와 일지 (`live/journal.py`)

- 키 = SHA-256(study, 후보, 기록일, side, 수량, 지정가) 앞 32자. 같은 판단에서 나온 같은 주문은 같은 키다.
- 일지: 의도마다 create-new 파일 하나(`<journal>/<기록일>/<키>.json`), 그 뒤 상태 변화는 같은 폴더에 순서 번호를 붙인
  create-new 파일로만 더한다. 기존 파일은 고치지 않는다(`storage/atomic.py`).
- 제출 순서: 일지에 의도를 먼저 쓰고, 그다음 어댑터에 제출한다. 같은 키의 의도가 이미 있으면 제출하지 않고
  `duplicate_intent`로 거부한다. 어댑터 주문에는 키를 클라이언트 주문 식별자로 붙인다(실제 Upbit의 해당 필드는 UNVERIFIED).

### 4.3 위험 한도 (`live/limits.py`)

설정 파일에서 읽고, 실행 중에는 더 엄격하게만 바꿀 수 있다(느슨하게 바꾸면 거부).

| 한도 | 뜻 | 소액 단계 기본값(제안) |
|---|---|---|
| `max_order_krw` | 주문 하나의 예상 명목 금액 상한 | 50,000 KRW |
| `max_daily_krw` | UTC 하루에 제출한 주문 명목 금액 합 | 100,000 KRW |
| `max_position_weight` | 주문 뒤 BTC 비중 상한 | 후보의 비중 상한 |
| `max_capital_krw` | 이 전략에 쓰는 총자본(현금 + BTC 평가) 상한. 넘는 잔고는 없는 것으로 본다 | 300,000 KRW |
| `max_orders_per_day` | 하루 제출 주문 수 | 4 |
| `daily_loss_stop` | UTC 하루 손실률(그날 첫 평가 기준) 이하이면 중단 | −5% |
| `mdd_stop` | 고점 대비 낙폭 이상이면 중단 | 후보 사전등록의 위험 중단 값과 같거나 더 엄격 |

`check(intent, account, day_totals)`는 어기는 한도의 목록을 돌려준다. 하나라도 있으면 그 주문은 내지 않는다.
주문을 고쳐서 한도 안으로 줄이지 않는다(기존 설계의 LiveGuard 원칙).

### 4.4 주문 상태 기계 (`live/orders.py`)

상태: `INTENDED → SUBMITTED → (PARTIAL)* → FILLED | CANCELLED | REJECTED`, 그리고 확인 못 한 제출은 `UNKNOWN`.

- 체결 갱신은 누적 체결 수량과 평균 가격으로 받는다. 누적 수량이 줄거나 주문 수량을 넘으면 `state_error`로 중단한다.
- 제한 시간(`order_ttl`, 기본 10분)이 지나면 남은 수량을 취소한다. 부분 체결분은 잔고에 반영하고, 남은 차이는 다음
  판단이 새로 계산한다(미체결분을 따로 다시 내지 않는다).
- 제출 응답이 없거나 시간 초과면 `UNKNOWN`으로 두고, 조회로 확정하기 전에는 같은 시장에 새 주문을 내지 않는다.

### 4.5 대조 (`live/reconcile.py`)

- 시작할 때와 주문 상태가 끝날 때마다: 일지가 아는 미완료 주문과 거래소의 미완료 주문, 일지로 계산한 잔고와 거래소
  잔고(허용 오차: 수량 단위 하나)를 비교한다.
- 거래소에만 있는 주문, 일지에만 있는 미완료 주문, 잔고 차이는 모두 중단 사유다. 자동으로 고치지 않고 사람이 본다.

### 4.6 장애 복구

- 재시작: 일지를 읽고 `INTENDED`·`SUBMITTED`·`PARTIAL`·`UNKNOWN`인 의도를 거래소 조회(멱등 키 또는 주문 id)로 먼저
  확정한다. 확정하지 못하면 중단한다.
- 일지 폴더를 읽을 수 없거나 파일이 깨졌으면 중단한다(추측해서 이어가지 않는다).

### 4.7 중단 장치 (`live/kill.py`)

`risk.kill_switch.KillSwitch`의 잠김·콜백·수동 해제(`reset("RESET")`)·수동 중단 파일을 그대로 쓰고, 판단 조건만
Upbit용으로 새로 둔다: 하루 손실, MDD, 대조 불일치, 주문 상태 오류, 연속 어댑터 오류(기본 3), 기준 가격이 오래됨
(판단 가격 시각이 N분 이상 지남), 체결 가격이 지정가를 벗어남, 로컬 시계와 거래소 시각 차이(기본 5초 초과). 걸리면
`cancel_all`을 부르고, 사람이 풀 때까지 새 주문을 막는다.

### 4.8 모의 어댑터 (`live/adapter.py`)

- 인터페이스 `ExchangeAdapter`: `place_limit(intent) -> order_id`, `cancel(order_id)`, `cancel_all() -> int`,
  `get_order(order_id | client_key)`, `open_orders()`, `balances()`, `server_time()`. `execution.base.ExecutionClient`와 이름을
  맞추되 Decimal과 멱등 키를 쓰는 별도 인터페이스로 둔다(기존 것은 float·Polymarket 필드).
- `MockUpbitAdapter`: 메모리 안에서 동작하고 네트워크가 없다. 시험이 각본(전량 체결, 부분 체결, 거부, 응답 없음, 늦은
  체결, 거래소에만 있는 주문, 잔고 차이)을 정한다. 결과가 입력만으로 정해진다.
- 실제 어댑터(`UpbitLiveAdapter`)는 만들지 않는다. 만들 때 지킬 조건: 5절.

### 4.9 주문 전 dry-run (`live/dry_run.py`)

- 입력: 판단 파일(JSON: 목표 비중, 기준 가격, 판단 식별자)과 계좌 상태 파일(현금, BTC), 설정 파일(한도, 규칙, 수수료).
- 출력: 만들어질 의도, 한도 검사 결과, 중단 장치 상태, `live_readiness`의 남은 사유. 파일을 쓰지 않고 네트워크도 없다.
- `--simulate`를 주면 같은 입력으로 모의 어댑터에서 제출부터 대조까지 한 번 돌리고 결과를 출력한다(일지는 임시 폴더).
- 실행: `python -m moneylab.live.dry_run --decision <json> --account <json> --config <toml> [--simulate]`.
  `live` 명령이나 실제 어댑터로 가는 길은 없다.

## 5. 실제 어댑터를 만들 때의 조건 (이번 범위 밖)

기존 Polymarket 설계의 3절(명시적 opt-in)과 7절(키 격리)을 Upbit에 맞춰 그대로 적용한다.

1. 시작 조건 모두: 환경변수 `MONEYLAB_LIVE_TRADING=I_UNDERSTAND_REAL_MONEY`, 전용 명령의 `--live`, 한도 설정 파일,
   시장·한도·자본을 보여 준 뒤 사람이 숫자를 입력하는 확인, 소액 단계.
2. 키: 저장소, `.env`, 로그, 명령줄에 두지 않는다. OS 키 저장소에서 시작 때 읽어 서명 객체 메모리에만 둔다. 출금 권한이
   없는 키만 쓴다(Upbit 키 권한 범위는 UNVERIFIED, 사용자가 확인). 허용 IP 설정은 사용자가 한다.
3. 모든 네트워크 호출은 `core/http.HttpClient`로, 로그는 `core/redaction.py`로. 401·403·451은 재시도하지 않고 멈춘다.
4. 주문 API 사실(주문 종류, 상태 값, 클라이언트 주문 식별자, 요청 한도, 최소 주문·단위)은 공식 문서와 실제 응답으로
   확인하고 파서 주석에 적는다. 모의 어댑터와 실제 응답이 다르면 모의 어댑터를 먼저 고친다.
5. 사용자의 서면 승인(날짜, 후보, 한도)이 있어야 하고, 어댑터 PR은 따로 승인받는다.

## 6. 전환 순서

1. LT-FWD 후보가 사전등록 판정을 통과한다(중간 보고는 판정이 아니다).
2. 사용자가 계정 수수료를 확인해 설정에 적고, 수량 단위 같은 미확인 규칙을 확인한다.
3. 실제 어댑터 PR(별도 승인). 실제 응답으로 주문 조회·취소·잔고만 먼저 확인한다(주문 없음).
4. 소액 단계: `max_capital_krw` 30만 원 안팎, 매일 모의 결과(같은 판단의 가상 체결)와 실제 체결을 비교한다.
5. 한도는 검토 뒤에만 올린다.

## 7. 구현 PR 나누기 (규칙 v3: 구현은 Claude Code, 검토는 Codex)

- **PR A (순수 로직):** `intent.py`, `limits.py`, `kill.py`, `readiness.py`, 아키텍처 시험. 시험: 리밸런스 분기 전부,
  최소 주문 경계, 지정가 호가 단위 내림·올림, 멱등 키 안정성, 한도 하나씩 위반, 한도 느슨하게 바꾸기 거부, 중단 조건
  하나씩, 잠김과 수동 해제, readiness 사유가 조건마다 빠지고 실전 전용 세 사유는 남음.
- **PR B (모의 실행):** `adapter.py`(모의), `orders.py`, `journal.py`, `reconcile.py`, `dry_run.py`. 시험: 각본별 상태 전이,
  부분 체결 누적과 제한 시간 취소, 응답 없음 → UNKNOWN → 조회로 확정, 중복 키 거부, 재시작 복구, 대조 불일치 세 종류가
  모두 중단으로 이어짐, dry-run이 파일·네트워크를 쓰지 않음.
- 두 PR 모두: 새 패키지 없음, 네트워크 없음, `providers` import 없음, study 폴더·기록기·예약 작업 변경 없음.

## 8. 결정이 필요한 것 (사용자)

1. 소액 단계 기본값(4.3 표의 금액)은 제안이다. 실제 값은 전환 때 사용자가 정한다.
2. 지정가 방식(기준 가격 ± 허용 슬리피지, 제한 시간 10분 뒤 취소)과 허용 슬리피지 값. 후보 사전등록의 체결 시나리오와
   다르면 모의·실제 비교에 차이로 적는다.
3. 어느 후보부터 켤지는 판정 뒤에 정한다.
