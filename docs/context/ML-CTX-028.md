AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2027-01-02
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / THIRD_PARTY_ANALYSIS
SOURCE_REFERENCE: 공개 X 기사(0xfab.eth @0xfab_eth, 2027-01-01 14:08 UTC 게시, 2027-01-02 로그인 없이 열람)와 기사 안 그림 5장, 기사가 인용한 원글 계정(@0xArchiveIO) 공개 게시물 목록, 기사 아래 공개 답글 3개, Hyperliquid 볼트 공개 페이지, Trading Strategy 볼트 페이지, Hyperliquid 공식 문서 1곳, GitHub 공개 저장소 enarjord/passivbot(소스·태그·이슈 목록), Mirrorly 소개 페이지 1곳, 저장소 내부 문서(main 31aac1d)

# ML-CTX-028 — 외부 글 검토: "승률 99.4% Hyperliquid 볼트(Cold Process)는 어떻게 돌아가나"

> 연구 참고 자료다. 사용자가 2027-01-02에 공유한 공개 X 기사(영어)와 그 안의 링크를 열어 주장을 확인한 메모다. Work Order, 승인, 사전등록, knowledge record, 거래 허가를 만들거나 대체하지 않는다. Passivbot 저장소는 읽기 전용으로 내려받아 파일을 검색·열람만 했고, 설치·빌드·실행하지 않았다. 가입·로그인·지갑 연결·입금을 하지 않았다. 가격·체결 데이터를 내려받거나 분석하지 않았다(Hyperliquid 공개 API는 이 환경에서 접속이 막혔다). 기사에 나온 운용자 지갑 주소 전체와 예금자 주소는 옮겨 적지 않는다.

## 1. 검토 결론

- 판단: **기사 자체는 믿을 만한 사후 분석이다. 그러나 "승률 99.4%"는 우위(edge)의 증거가 아니다.** 볼트는 실재하고(Hyperliquid 공개 페이지, 2027-01-02 TVL $281,290, 운용자 주소 앞뒤 일치), 제3자 집계(Trading Strategy)도 같은 크기·수익 규모·"martingale-like" 분류를 보여 준다. 기사가 설명한 매매 방식(손실 방향 추가 매수, 노출 상한, 손실 예산 안에서만 손절, 변동성 큰 코인 선택)은 Passivbot v7 계열 설정 이름과 코드 동작과 하나하나 맞는다(3절).
- 이 방식의 손익 구조는 "작은 이익을 매우 자주, 큰 손실을 가끔"이다. 기사 숫자로 중위 이익 $10, 평균 손실 $2,824다. 평균 이익($58.7)과 평균 손실로 계산한 금액 기준(산술) 손익분기 승률은 약 **98.0%**이고 실제 승률은 99.43%다. 거래 수가 같을 때 이익 거래 29건이 손실로 바뀌면(손실 11건 → 40건, 승률 약 97.9%) 전체 이익이 사라진다(5절, 계산은 이 문서 작성자).
- 숫자로 보이는 위험은 MoneyLab 기준을 이미 넘는다. 미실현 손실까지 시간 단위로 잰 최대 낙폭은 **−22.0%**(기사), 제3자 집계 최대 낙폭은 −16.9%, 청산된 거래만 보면 −11.3%다. 거래 한 번(XMR, 2026-12-05)에 평생 이익의 약 76%($60.6K / $79.5K)가 물려 있었다.
- 재현은 코드만으로 되지 않는다. 기사에 따르면 코인 후보 목록(22개→59개)을 운용자가 손으로 고치고, $501K 규모 포지션 8건을 손으로 정리했다. 이 판단은 공개 코드에 없다. 또 해외 무기한 선물(약 1.25배 노출)·알트코인 대상이라 MoneyLab 범위(Upbit KRW-BTC 현물, 레버리지 없음) 밖이다.
- 작성자·원글의 이해관계: 작성자 소개란에 카피트레이딩 서비스 Mirrorly(Hyperliquid 거래당 0.03% builder fee, 소개 페이지 기준)와 Reflekt가 적혀 있다. 원글(@0xArchiveIO, 2026-12-30)은 Hyperliquid 데이터 판매 업체가 "이 주소를 Claude Code·Codex에 주고 우리 오픈소스 퀀트 스킬로 역설계하라"고 권하는 글이다. 기사 본문에는 추천 링크·가입 유도가 없고, 위험을 숨기지 않는다. 홍보성 맥락은 있으나 ML-CTX-026(근거 없는 성과 주장)이나 ML-CTX-027(첨부 영상이 스스로 모의라고 적은 성과 주장) 같은 홍보와는 다르다.

## 2. 주장별 확인

| # | 기사 주장 | 확인 결과 | 판정 |
|---|---|---|---|
| 1 | 볼트 Cold Process(0xc3b1…4b11), 2월부터 운용, TVL 약 $279K | Hyperliquid 페이지 TVL $281,290, 운용자 0xfca5…c53d(기사 주소와 앞뒤 일치). Trading Strategy: 데이터 시작 2026-02-04, TVL $280.7K, 수수료 성과보수 10%만 | 맞음 |
| 2 | 1,932건 중 1,921건 이익, 숏 0건, 11건 손실 합계 −$31.1K | 1,921/1,932 = 99.43%, 11 × $2,824 = $31.06K로 기사 안에서 일치. 원체결 데이터는 직접 못 봄(API 차단) | 내부 일치, 원자료 미확인 |
| 3 | 공식 이익 +$79.5K(수수료 $4.1K, 펀딩 $373, 출금 비용 약 $2K 차감 후) | 이익 $112.8K − 손실 $31.1K = $81.7K. 거래 손익이 수수료 차감 후라고 보면 $81.7K − $0.37K − $2K ≈ $79.3K로 맞다. 차감 전이라면 약 $4K 차이 | 해석에 따라 일치 |
| 4 | 페이지의 연 26.2%는 최근 30일 연환산 | 2027-01-02 페이지 표기는 "Past Month Return 29% APR"(날짜에 따라 변함). Trading Strategy 30일 순수익 −0.7%. 두 집계의 값이 다르다. 원인(계산 방식·기간 차이 등)은 확인하지 않음 | 미확인(값 불일치) |
| 5 | 예금자 100명 중 80명 평생 이익 | 페이지 "Depositors (100+)" 목록에 이익·손실 예금자가 섞여 있음. 직접 세지는 않음 | 미확인(개연성 있음) |
| 6 | Passivbot 또는 그 포크를 쓴다(주문 태그 20,967건 일치) | Passivbot은 주문 client ID 앞 4자리에 주문 종류 번호(예: 손절 정리 `CloseUnstuckLong`=9)를 넣는다(`src/passivbot.py` `format_custom_id_single`, `passivbot-rust/src/types.rs` `OrderType`). Hyperliquid에서는 이 값이 공개 체결에 남으므로 기사 방식으로 식별 가능. 건수는 미확인 | 방법 타당 |
| 7 | 한 번에 한 코인, 첫 진입 약 $3.3K, 기존 보유의 1.33배씩 추가, 총 노출 약 1.25배 | v7.12.0 설정 이름 `n_positions`, `entry_grid_double_down_factor`, `total_wallet_exposure_limit`과 대응. 2027-01-02 현재 보유 포지션 VVV $3,371(3x cross)로 첫 진입 크기와 맞음. ZEC 예: $3.1K→4.0→9.2→21→47.7K, 매번 약 1.29배, 합계 $85.0K | 맞음 |
| 8 | 변동성·노출이 클수록 간격을 넓히고, 청산 목표를 +1.34%→+1.12%로 낮춘다 | `entry_grid_spacing_volatility_weight`, `entry_grid_spacing_we_weight`, `close_grid_markup_start/end`와 대응. ZEC 평균 $710 → $718 청산은 +1.13% | 맞음 |
| 9 | 손절 없이, 볼트의 약 7.5~8% 손실 예산 안에서만 손실 정리 | v7 `calc_auto_unstuck_allowance`(`passivbot-rust/src/utils.rs`): 허용 손실 = 잔고 고점 × (비율 × 총 노출 상한 + 고점 대비 하락률). 예산을 다 쓰면 더 정리하지 않는다. XMR 정리 손실 $20.3K ≈ 볼트의 7.3% | 맞음 |
| 10 | 운용자가 고른 후보 목록 안에서 2시간 변동성 1위 코인을 산다(73%/98% 일치) | v7 `forager`(변동성 순위로 코인 선택)와 `approved_coins`(후보 목록) 구조와 맞음. 일치율 수치는 원자료 없이 재현 불가 | 구조 맞음, 수치 미확인 |
| 11 | XMR 12/4~6: 노출 126%, 최대 −$60.6K, 47% 정리 −$17.1K, 16% 추가 정리 −$3.2K, 나머지 $290 청산 "−$3.5K net" | 볼트 $279K × 노출 126% ≈ 명목 $351.5K까지는 기사 숫자로 나온다. 기사의 두 정리 손실만 더해도 −$20.3K이므로, "−$3.5K net"이 이 거래 전체라면 나머지 청산에서 약 +$16.8K가 나야 한다. 평균 단가·수량·정리 가격과 비율의 기준(처음 수량인지 남은 수량인지)이 기사에 없어 나머지 손익을 계산할 수 없고, "−$3.5K net"이 무엇을 합한 값인지 재현되지 않는다 | 재현 안 됨(UNVERIFIED) |
| 12 | 미실현 포함 최대 낙폭 −22.0%, 청산 기준 −11.3%, −10% 넘는 하락 7번 | Trading Strategy 최대 낙폭 −16.9%(표본 간격 차이로 보임). 방향 일치 | 방향 맞음 |
| 13 | 예치금이 늘자 수익률 하락(5~8월 +51.2%, 9~12월 +35.5%) | Trading Strategy 6개월 순수익 +55.1%, 3개월 +17.6%, 1개월 −0.7%. 겹치는 누적 기간이라 예치금 증가와 수익률 하락의 관계를 따로 입증하지는 못함 | 기사 해석, 방향만 일치 |
| 14 | 예금자 출금 때 강제 시장가 매도 109번, −$12.5K | Hyperliquid 문서: 증거금이 모자라면 주문 취소 후 포지션 20%씩 자동 청산(운용자는 비례 청산 선택 가능). 운용자는 5% 이상 보유 의무, 성과보수 10%. 건수는 미확인 | 구조 맞음 |

## 3. 코드에서 확인한 것(enarjord/passivbot)

- 저장소: master `f67f9b9`(2027-01-01), 최신 태그 v9.0.0(2026-12-05). v7 전략과 변환 명령은 v9에서 제거됨(README). 기사 속 설정 이름은 **v7.12.0**(`fc6b9e0`, 2026-05-27) 예제 설정(`configs/examples/default_trailing_grid_long_npos7.json`)에 있다. 볼트가 v7 계열을 쓰는 것으로 보이나 운용자 설정은 공개돼 있지 않다.
- 손실 정리(unstuck): v7 `passivbot-rust/src/backtest.rs`에서 허용량을 `unstuck_loss_allowance_pct × total_wallet_exposure_limit`로 계산해 `calc_auto_unstuck_allowance`에 넘긴다. 예제 값은 0.024%인데 기사가 추정한 볼트 값은 약 6%(×1.25 ≈ 7.5%)로 훨씬 크다(추정).
- v9: 기본 전략 `trailing_martingale`(손실 방향 추가 진입), 선택형 하드 손절 `hsl`(예제 설정에서 `enabled: false`), 코인 선택 가중치에 변동성(`log_range`) 포함. 백테스트와 실거래가 같은 Rust 주문 계획 코드를 쓴다(README).
- 거래소 추천 코드 파일 `broker_codes.hjson`: Binance·Bybit·Bitget·OKX·KuCoin·GateIO·WEEX에 코드가 있고 Hyperliquid는 `null`. 이 파일에는 Hyperliquid 추천 코드가 없다. 운용자 설정이 공개되지 않아 다른 방식의 수수료 관계가 있는지는 확인하지 않음.
- README 첫 줄 경고: "Used at one's own risk".
- 이슈(검색 "unstuck OR hyperliquid OR liquidation" 27건 중 열람 2건): #477(2024-12) 사용자가 손실 정리가 작동하지 않아 강제 청산됐다고 보고, 관리자는 거래소 손절 주문을 쓰지 않고 auto unstuck로 손실을 줄인다고 답함, 해결 기록 없음. #2519(2026-12-17) 사용자 재현에서 승률 96.8%·96.9% 설정이 순손실 −13.33%·−5.62%(Profit factor 0.37·0.39), 관리자는 전략 질문을 Discord로 돌림.

## 4. 기사 아래 반응(공개 답글 3개)

- 한 답글: "계속 더 사면 손실이 아니다. $10 이익 1,921번 뒤 XMR 주말 한 번에 평생 이익의 4분의 3이 물렸다. 우위가 아니라 안 반등하는 코인 하나를 기다리는 것."
- Trading Strategy 계정: 이런 볼트들은 마틴게일형 평균회귀 마켓메이킹이며, 일부는 2026-10-29 전후 성과가 달라졌다고 지적(해당 글 원문은 열람 안 함).
- 또 다른 답글: 진입보다 코인 선택이 핵심이라고 지적.

## 5. 손익 구조 계산(작성자 계산)

- 평균 이익 = $112.8K / 1,921 ≈ $58.7. 평균 손실 $2,824.
- 손익분기 승률 ≈ 2,824 / (2,824 + 58.7) ≈ 97.96%. 실제 99.43%와 차이는 약 1.5%p.
- 손실 1건이 늘 때 잃는 금액 ≈ 평균 손실 + 못 얻은 평균 이익 ≈ $2,883. 순이익 $81.7K를 없애는 추가 손실 건수 ≈ 28.3건. 거래 수가 같으면 28건 바뀔 때 약 $1.0K 이익이 남고, 29건(총 40건, 승률 약 97.9%)이면 이익이 사라진다.
- 이 손익분기는 금액 기준(산술)이다. ML-CTX-027 6절의 로그 성장률 기준 손익분기는 거래마다 계좌 대비 비중이 필요한데 기사에 없어 계산하지 않았다(UNVERIFIED).
- 11개월 운용에서 손절 정리 에피소드는 8번뿐이다. 꼬리 위험을 추정하기에는 표본이 작다. 큰 하락장·상장폐지가 겹치면 손실 예산 소진 후 1.25배 노출을 그대로 들고 간다(기사, 코드 구조와 일치). IP 상장폐지(6/29) 거래는 −$4.4K.

## 6. 외부 성과 주장 6단계 점검(ML-CTX-027 방식) 적용

| 단계 | 결과 |
|---|---|
| (1) 첨부 그림·작은 글씨 | 그림 5장 모두 기사 본문 숫자와 일치. 면책·모의 문구 없음. 그림 날짜 "Nov 21, 00:00"과 본문 "November 20"은 시간대 차이로 보임 |
| (2) 제3자 확인 기록 | 있음. 온체인 볼트 주소, Hyperliquid 페이지, Trading Strategy 집계로 존재·규모·낙폭 방향을 교차 확인. 최근 수익률은 두 집계가 서로 달라(2절 4번) 확인되지 않음 |
| (3) 노출 역산 | ZEC 거래 재현됨. XMR은 평균 단가·수량이 없어 역산할 수 없고 "−$3.5K net"은 재현 안 됨(2절 11번) |
| (4) 표본과 운 | 거래 수는 크지만 판단에 중요한 꼬리 사건 표본은 8번. 승률로 판단하면 안 되는 구조 |
| (5) 손익분기 승률 | 금액 기준(산술) 약 98.0%, 여유 약 1.5%p. 로그 성장률 기준은 거래별 계좌 비중이 없어 미계산(UNVERIFIED) |
| (6) 링크한 코드의 기능 | 맞음. 단, 현재 master(v9)는 설정 체계가 바뀌었고 v7은 제거됨. 볼트 설정·후보 목록·수동 정리는 공개 안 됨 |

## 7. 확인하지 못한 것

- Hyperliquid 원체결 데이터(API 접속 차단): 거래 건수, 태그 일치 건수, 2시간 변동성 일치율, 출금 강제 매도 109번, 수동 정리 8건.
- 예금자 100명 중 80명 이익: 목록은 봤지만 세지 않음.
- 원글(@0xArchiveIO 2026-12-30) 전문과 그 "오픈소스 퀀트 스킬" 저장소, Reflekt, Trading Strategy의 2026-11-14 글.
- Passivbot: 모든 파일을 줄 단위로 읽지 않음. 이슈 본문은 2건만, PR·Discord는 안 봄. v7 실거래 코드의 Hyperliquid 주문 경로는 안 봄.
- 한국 거주자의 Hyperliquid 이용 가능 여부·법적 문제(이 환경 브라우저 위치에서는 "제한 지역" 안내가 떴다. 한국에 대한 판단 아님).

## 8. MoneyLab과의 대응

| 항목 | MoneyLab 현재 | 이 글과의 관계 |
|---|---|---|
| 대상 시장 | Upbit KRW-BTC 현물, 레버리지·공매도 없음 | 해외 무기한 선물, 알트코인 59개. 범위 밖 |
| Passivbot | ML-CTX-026 7번: 손실 방향 추가 매수 trailing martingale, MDD 20% 기준과 맞지 않음 | 실제 운용 사례로 같은 결론을 숫자로 확인(미실현 −22.0%) |
| 외부 코드 | SRC-001: 검증 안 된 외부 코드를 거래소에 연결 `REJECT_CANDIDATE`, 24시간 자동 실행 `DEFER` | 볼트를 따라 Passivbot을 켜는 것이 이 경우. LLM 매매가 아니므로 SRC-005(고빈도 LLM `REJECT_CANDIDATE`)는 해당 없음 |
| 단기 신호 | v0.4: 116개 조합 중 112 REJECT, 4 RESEARCH_MORE, 0 PAPER_CANDIDATE | 기사는 이 볼트의 이익이 방향 예측이 아니라 변동성 회전에서 나온다고 해석한다(근거: 선택 코인이 24시간 뒤 후보군보다 0.46% 뒤처짐). 이 근거만으로 이익의 출처가 입증되지는 않는다 |
| 평균회귀 연구 | v0.6 사전등록 초안(일 단위 long/cash 추세·반전, 미고정) | 추가 매수(물타기)는 v0.6 초안에 없음. 바꿀 근거 없음 |
| 낙폭 측정 | `backtest_design.md`: 일별 원장 자산 곡선 MDD(`max_drawdown_log`) | 청산 거래만 보는 MDD의 함정(−11.3% vs −22.0%)은 이미 피하고 있음. 일 단위라 장중 낙폭은 안 보이지만 현물·무레버리지에서는 청산 위험이 없음 |
| 위험 목표 | MDD 20% 주 위험 기준 | 기사 기준 −22.0%로 초과 |

참고만 할 만한 점(채택 아님):
- **외부 성과 주장 점검 절차 보강 후보:** ML-CTX-027의 6단계에 (7) 승률 대신 "평균 이익 대 평균 손실"과 손익분기 승률을 같이 본다, (8) 청산 거래 기준 낙폭과 미실현 포함 낙폭을 따로 본다, (9) 규모가 커질 때 수익률이 떨어지는지 본다, (10) 코드 밖 사람 판단(후보 목록 수정, 수동 청산)이 성과에 얼마나 들어갔는지 본다.
- 주문 client ID에 주문 종류를 적어 두는 Passivbot 방식은 체결 기록만으로 "어떤 규칙이 이 주문을 냈는지" 사후에 가를 수 있게 한다. 실거래 준비 트랙(LIVE-PREP-01)의 journal 설계와 비교해 볼 만한 외부 사례다.

## 출처(2027-01-02 열람)

- 0xfab.eth (@0xfab_eth). "How a 99.4% win-rate Hyperliquid vault works", 2027-01-01. https://x.com/0xfab_eth/status/2139000801234174128
- 0xArchive (@0xArchiveIO) 공개 게시물 목록(2026-12-30 원글 포함, 본문 일부만 보임). https://x.com/0xArchiveIO
- Hyperliquid, Cold Process 볼트 페이지. https://app.hyperliquid.xyz/vaults/0xc3b1bf1f1e6fb8161ef4dc2f34e2c56f70b94b11
- Trading Strategy, Cold Process(2027-01-02 10:01 UTC 갱신). https://tradingstrategy.ai/vaults/cold-process
- Hyperliquid Docs, For vault leaders. https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/vaults/for-vault-leaders
- enarjord/passivbot, master `f67f9b9`, 태그 v7.12.0 `fc6b9e0`. https://github.com/enarjord/passivbot (이슈 #477, #2519)
- Mirrorly 소개(Slashdot). https://slashdot.org/software/p/Mirrorly/
- 저장소 내부: `docs/context/ML-CTX-026.md`, `docs/context/ML-CTX-027.md`, `docs/research_v06_preregistration_draft.md`, `docs/backtest_design.md`, `docs/research-intake/2026-11-06/reports/SRC-001_24_7_AGENTIC_TRADING.md`, `docs/research-intake/2026-11-06/reports/SRC-005_AI_COSTS_AND_ALPHA.md`, `docs/research-intake/2026-11-06/reports/SRC-006_151_TRADING_STRATEGIES.md`, `README.md`
