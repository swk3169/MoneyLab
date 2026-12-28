# LT-FWD-02 구현 결정 기록

사전등록 `docs/research_lowturn_ddc20_preregistration.md`(동결, sha256 `ce54e90a…a5eedb`·이 저장소의 LF 바이트)가 이어받은 "알려진 한계" 1이 요구하는 결정 기록이다. 사전등록이 정하지 않은 세부를 이 구현이 어떻게 정했는지 적는다. 이 파일과 같은 commit의 코드(`src/moneylab/backtest/lt_fwd_ddc.py`의 `DECISIONS`, `src/moneylab/backtest/lt_fwd_ddc_eval.py`의 `EVAL_DECISIONS`)가 사전결정이며, 준비 완료 기록이 그 commit을 참조할 때만 효력이 있다. 사전등록의 값, 판정 기준, 사용자 결정과 다른 내용은 없다.

## 이 PR의 범위

- 순수 계산만 있다: DDC-20 엔진(`lt_fwd_ddc.py`)과 평가(`lt_fwd_ddc_eval.py`). 네트워크, 파일 쓰기, 명령, 기록기는 없다.
- LT-FWD-01 코드(`lt_fwd.py`, `lt_fwd_eval.py`, 기록기)는 바꾸지 않는다(사전등록 9.1, 9.2). 이어받은 계산은 그 모듈의 함수를 그대로 호출한다: 비용, 체결 탐색(`find_fill`, `prereg_6_3`), 측정, 청산 계획(`_exit_step`), 상태 기록, 끝 상태 문서, 품질 검사(`quality`), 지표, `f*` 곡선과 P4, G2·G3.
- B2와 B3은 LT-FWD-01 엔진(`lt_fwd.step`과 그 결정 함수)으로 계산한다. DDC 셀만 이 엔진으로 계산한다.
- 기록기(별도 수집, 호가 시도 칸 :10·:30·:50, 02:20 기록, 14:20 재시도, 월요일 03:30 품질 검사, candle 허용 장치, 하루 요청 예산 40, HTTP 429·`sec` = 0 처리, 끝 상태·해시·커밋 표식·복구·G1, 경보, 해시 사본·일지)는 다음 PR이다. 사전등록 9.5의 합성 시험 가운데 기록기 항목(스냅샷 칸 선택, 429와 `sec` = 0, 하루 예산과 미룸, 복구 뒤 DDC 상태의 파일 경로)은 그 PR이 시험한다. 이 PR은 끝 상태 문서의 왕복과, 끝 상태로 이어 간 매일 실행이 최종 원장과 같음을 시험한다.

## 엔진 (`lt_fwd_ddc.py`, `DECISIONS`)

`step`은 LT-FWD-01 `_step`의 순서를 그대로 따른다(열린 체결 탐색 마무리 → 판단 → 그날 체결 시도 → 01:00 측정). 판단 부분만 사전등록 4.3~4.8이다.

- X1 INITIAL → ACTIVE_RISK 전이: 진입 체결이 원장에 반영된 뒤 첫 판단의 1단계에서 바꾼다. 신호 없는 날과 청산 계획 날에도 같다. 바뀐 날짜는 그 판단의 신호일이다. 기록의 `strategy_state.transitions`에 `step: 1`로 적는다.
- X2 상한 40%는 정확히 비교한다(2 (E − F) ≥ 0.40 E). 상한 아래의 u = 2 (E − F) / E는 50자리 Decimal 나눗셈 한 번이며, 목표 계산에서 반올림이 생기는 유일한 값이다. 목표 0 조건(E − F < 0.05 E)은 곱셈과 뺄셈만 쓴다.
- X3 고점 날짜는 고점 값을 처음 달성한 신호일이다. 초기 자본이 고점이면 INIT이다. 고점은 4단계에서 갱신하므로 INITIAL과 LOCKED 날은 들어가고, 신호 없는 날(3단계)과 청산 계획 날(2단계)은 들어가지 않는다.
- X4 8단계에서 Q = 0이면 적용 규칙 ZERO_EXIT, 새 주문 NO_ORDER로 적는다. 전량 매도가 최소 주문 미만이면 적용 규칙 ZERO_EXIT, 새 주문 REFUSED와 사유로 적는다. 두 경우 모두 그 판단에서 잠근다.
- X5 잠금 기록: 잠금 신호일, 판단 기준 낙폭 1 − E_D / H_D, 남은 수량, 남은 신호일 수(J0 + 363 − 잠금일, 청산 계획 날 포함).
- X6 DAILY_REDUCE 또는 ZERO_EXIT의 새 매도(ORDER 또는 REFUSED) 판단에 `control.counted = (w_D < 0.50)`을 적는다(0.40 > w_D − 0.10과 같다). N_ctrl은 이 값이 참인 판단이 낸 매도 중 가상 청산이 아닌 체결의 수다. 유지(KEPT)된 주문은 원래 판단의 값으로 센다.
- X7 ACTIVE_RISK의 월말 판단 중 target_D < 0.40인 것마다 `month_end_40`을 적는다: B_DDC(그 판단이 새로 낸 매수 금액, 없으면 0)와 B40(같은 원장과 미체결 주문에서 목표 40%로 4.6 표의 양수 열과 9~11단계를 적용했을 때 새로 낼 매수 금액, 없으면 0). 두 금액은 최소 주문 확인을 거친 체결 전 금액이다.
- X8 청산 계획(J0 + 363)은 LT-FWD-01 `_exit_step`을 그대로 쓴다: C_D, 없으면 직전 측정 가격을 쓰는 이어받은 예외. 미체결 주문은 취소 사유 VIRTUAL_EXIT로 취소하고 원래 적용 규칙을 함께 적는다. 그날 판단의 적용 규칙은 EXIT_PLAN이다. LOCKED 셀도 청산 계획을 한다.
- X10 위험 중단 확인 검사(이어받은 중단 규칙 1, LT-FWD-01 D6)는 초과 측정 시각보다 끝이 늦은 첫 주간 검사다. 주간 검사는 9.3의 첫 주간 검사(월요일 M − D_0 ≥ 7일) 이후만 있으므로, 그보다 앞선 월요일로 잡지 않는다. 그 월요일이 J0 + 365일 전이 아니면 최종 검사다. 평가의 주간 검사 구간(F1)과 같은 첫 월요일을 쓴다.
- X9 그 밖의 DDC 판단은 판단 가격으로 C_D만 쓴다(4.4). C_D가 없으면 INPUT_MISSING, 사유 `no_daily_close`다. 첫 판단 확인 실패는 호출자가 사유(`first_decision_check:<항목>`)를 넘긴다.

그 밖에 코드가 지키는 것:

- 셀마다 상태를 처음부터 따로 계산한다(`run_path`가 셀마다 새 초기 상태를 만든다). 고점, 전략 상태, 미체결 주문을 셀 사이에 쓰지 않는다.
- 미체결 주문의 적용 규칙은 끝 상태의 `ddc.pending_rule`에 있고, 원래 판단일은 이어받은 `pending.day`에 있다. 끝 상태 문서는 LT-FWD-01 문서에 `ddc` 항목(state, changed_day, high, high_day, pending_rule, lock)을 더한 것이며, DDC 셀 문서에 `ddc`가 없으면 읽지 않는다.
- 위험 감시는 LT-FWD-01 `_watch`와 같은 계산이며 후보 이름만 DDC다(E0 셀).
- 유지·취소 사유 코드는 사전등록 4.8의 정해진 목록(`KEEP_REASONS`, `CANCEL_REASONS`)만 쓴다.

## 평가 (`lt_fwd_ddc_eval.py`, `EVAL_DECISIONS`)

- F1 품질 검사 구간(9.3): 준비 [R − 30일, R), 주간 [D_0, 월요일), 최종 [D_0, J0 + 365일). 첫 주간 검사는 월요일 M − D_0 ≥ 7일(기대 일봉 7개)인 첫 월요일이다. 검사 항목은 LT-FWD-01 `quality` 그대로다.
- F2 최종 원장 셀(6절): DDC, B2, B3 × E0·E1·E2 × 25·5·15·50 bp × 1,000만·100만 KRW, 셀마다 새 초기 상태. DDC 셀마다 B5-D(LT-FWD-01 B5 정의 E7을 DDC 셀에 적용, 셀의 비용 모형은 F10).
- F3 N_ctrl은 판정 셀 최종 원장의 X6 계수다. 판정 셀 최종 원장이 없으면 0이 아니라 UNAVAILABLE이다.
- F4 체결되지 않은 수: `control.counted`인 판단 중 새 매도가 REFUSED였거나, 낸 주문이 판정 구간 끝까지 가상 청산이 아닌 체결을 얻지 못한 것(취소, 끝까지 미체결, 청산 때 취소).
- F5 줄어든 월말 매수 수: `month_end_40.reduced`인 판단의 수(X7).
- F6 판단 기준 최대 낙폭: TARGET 판단(INPUT_MISSING, 청산 계획 제외)의 1 − E_D / H_D 최댓값.
- F7 등급 확인 순서(7절 표): 위험 중단 확정 → NOT_MET(위험), NOT_EVALUABLE 조건, P2 NOT_EVALUATED이고 P1 또는 P3 FAIL → NOT_MET, P2 NOT_EVALUATED → NOT_EVALUABLE, 그 밖은 LT-FWD-01 표(P4 NOT_EVALUATED이고 P1~P3에 FAIL이 없으면 NOT_EVALUABLE, LIVE_REVIEW_CANDIDATE, RISK_REVIEW, NOT_MET). 결과에 적용한 줄 번호(`grading_row`)를 적는다.
- F8 해석별 등급 비교는 `grade` 이름만 비교한다. NOT_MET(위험)은 NOT_MET과 다른 이름으로 본다(보수적 선택: 위험 중단 확정 여부가 해석마다 다르면 NOT_EVALUABLE). CONTROL_NOT_ACTIVATED 표시는 이름에 넣지 않고, 해석마다 다르면 "해석마다 다름"으로 적는다.
- F9 NOT_EVALUABLE 조건은 LT-FWD-01의 것에서 "후보 A: 보유일 0일"을 뺀 것이다. "해석에 따라 등급이 달라지는 모호함"은 호출자가 넘기는 사실이며, 해석 하나를 매길 때는 넣지 않는다.
- F10 비용 격자(`CostModel.scenario`)에는 50 bp가 없다. 50 bp 셀은 그 시나리오의 25 bp 비용 모형에서 수수료만 바꾼 것(`vt_m60.costs_with_fee`, `f*` 재실행과 같은 방식)이다. 5·15·25 bp 셀은 격자를 쓴다. LT-FWD-01 `run_b5`는 격자만 쓰므로 B5-D는 같은 계산을 이 모듈의 `run_b5d`로 한다(25 bp에서 두 결과가 같음을 시험한다).

- F11 최종 원장에 DDC 판정 셀이 없어도 등급 순서는 그대로다: 위험 중단이 확정됐으면 1번 줄 NOT_MET(위험), 아니면 2번 줄 NOT_EVALUABLE(`final_ledger_unavailable`). 이때 P1·P3은 FAIL, P2는 NOT_EVALUATED, N_ctrl은 UNAVAILABLE이고 CONTROL_NOT_ACTIVATED 표시는 없다.

## 남은 것

- 기록기 PR: 위 범위의 기록기와 명령, 그 시험. 준비 완료 기록(R)은 그 PR까지 merge된 commit을 참조해야 이 결정들이 사전결정이 된다.
- 실데이터 수집, 시범 운영, 예약 작업 등록은 사용자가 따로 승인한다.
