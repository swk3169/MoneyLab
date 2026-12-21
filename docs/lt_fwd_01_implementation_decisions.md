# LT-FWD-01 구현 결정 기록

사전등록 `docs/research_lowturn_preregistration.md`(동결, sha256 `7d444efe…a500e4`)의 "알려진 한계" 1이 요구하는 결정 기록이다. 사전등록이 정하지 않은 세부를 이 구현이 어떻게 정했는지 적는다. 이 파일과 같은 commit의 코드(`src/moneylab/backtest/lt_fwd.py`의 `DECISIONS`, `src/moneylab/providers/upbit/lt_fwd_recorder.py`)가 사전결정이며, 준비 완료 기록이 그 commit을 참조할 때만 효력이 있다. 사전등록의 값, 판정 기준, 사용자 결정과 다른 내용은 없다.

## 계산

- D1 체결 검색이 실행 시각에 끝나지 않으면 그 주문은 SEARCHING(검색 마감 시각 포함)으로 기록한다. 다음 실행이 자기 날짜를 판단하기 전에 같은 범위로 `find_fill`(prereg_6_3)을 다시 한다. 예정 봉이 도착했으면 FILLED, 대체 봉이 있으면 SUBSTITUTED, 둘 다 없으면 SEARCH_ENDED이고 주문은 이월된다. 최종 원장은 실행 시각 없이 같은 계산을 하므로 검색이 그 자리에서 끝나며, VT-M60 `_simulate`와 같은 순서가 된다(시험: VT-M60 참고 경로가 `simulate_vt`와 정확히 같고, 매일 실행을 이어 붙인 결과가 최종 원장과 같다).
- D2 첫 시도에서 대체 봉만 있으면 E0 체결 기록은 SEARCHING이고, 같은 실행에 SUBSTITUTED 기록을 함께 적는다. 그래서 E0 체결 기록의 FILLED는 언제나 예정 봉 체결이다(G3 표본).
- D3 매일 기록하는 셀은 E0·E1·E2(25 bp, 1,000만 KRW)다. E1·E2 기록은 G1 항목이 아니다. 민감도 셀(5·15 bp, 100만 KRW)은 최종 원장에서만 계산한다.
- D4 월말은 그 달의 마지막 UTC 일봉이다(D + 1일이 다른 달).
- D5 후보 B의 상한 구속은 Decimal로 σ̂ × 3 > 2이다. σ̂ = 0은 구속이 아니다(목표 30%).
- D6 위험 감시는 A·B의 E0 셀에 적용한다. 예정된 확인 검사는 초과 측정 시각보다 늦은 첫 월요일 00:00 UTC이고, 그 월요일이 J0 + 365일 전이 아니면 최종 검사다.
- D7 일별 입력에서 두 수집본의 값이 다른 bucket은 빼고(결측으로 다루고) 실행 기록의 `input_conflicts`에 적는다. 같은 값의 중복은 하나로 합친다. 최종 원장과 Q6는 사전등록대로 따로 판정한다.
- D8 B2는 최초 진입 단계(첫 진입 체결까지 매일 100% 진입 주문, 미체결이면 유지) 뒤에는 가상 청산까지 주문하지 않는다. B3은 현금이다. VT-M60 참고는 `target_for`(vt, σ* 20%)와 `rebalance_side`를 매일 적용한다.

## 기록기

- 호가 스냅샷: `GET /v1/orderbook?markets=KRW-BTC`. 00:59:02, 00:59:20, 00:59:40 UTC(로컬 시계)에 유효한 것이 나올 때까지 시도한다. 응답 본문은 받은 그대로 저장한다. 응답 구조(`timestamp` 밀리초, `orderbook_units[0]`의 `bid_price`·`ask_price`)는 문서와 검증된 WebSocket 메시지에 따른 것이며 실제 REST 응답으로 확인하지 않았다(UNVERIFIED). 첫 live 응답을 확인한 뒤 필요하면 파서를 고치고, 저장된 본문으로 다시 파싱한다.
- 캔들 수집: `pull_to_store`로 일봉(최근 3일)과 1시간봉(최근 48시간)을 받는다. 처음 한 번은 `--lookback`으로 일봉 230일과 1시간봉 202일을 받는다. 00:00~00:05 UTC와 매 정시 직후 3분에는 실행하지 않는다.
- 기록 실행: 01:05 UTC 이후. 마지막 끝 상태 다음 기록일부터 오늘까지 계산하고, 오늘보다 앞선 날은 RECOVERED로 적는다. 커밋되지 않은 코드로는 실행하지 않는다(fixture 제외).
- 파일 배치(모두 create-new, 덮어쓰거나 지우지 않음):
  - `data/raw/upbit/lt_fwd_01_orderbook/<UTC 날짜>/<stamp>.body`, `.json`
  - `data/raw/upbit/lt_fwd_01_candles/<interval>_KRW-BTC_<stamp>/`(candles-pull 형식)
  - `data/processed/lt_fwd_01[-trial]/start.json`, `records/<기록일>/run_<stamp>.json`, `end_state_<stamp>.json`, `hashes/<UTC 날짜>/daily_hashes_<stamp>.json`
- 시범 운영(`--mode trial`)은 `lt_fwd_01-trial`에 DRY_RUN으로 기록하고, 판정 기록(`--mode study`)과 디렉터리를 나눈다.
- G1 집계: 끝 상태에 J0부터 그 기록일 전까지의 누락일 수, 현재 연속 누락 일수, 누락일 목록을 적는다. 그날 만든 일별 해시 파일과 그날 쓴 기록(복구 기록 제외)이 모두 있어야 기록된 날이다.

## 이 PR에 없는 것

주간·최종 품질 검사, 위험 중단 확인 재계산, 최종 원장의 B5·`f*`·G2·G3 계산, 중간 보고는 다음 PR에서 이 엔진(`run_path`)과 VT-M60 지표 함수로 만든다. 준비 완료 기록(R)은 그 PR까지 merge된 commit을 참조해야 사전결정이 된다.
