AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2027-01-02
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / PROMOTIONAL_CONTENT
SOURCE_REFERENCE: 공개 X 게시물(眼镜橘客 @YJJKNN, 2027-01-01 14:55 UTC 게시, 2027-01-02 로그인 없이 열람)과 첨부 동영상, 같은 작성자의 직전 게시물(2026-12-31)과 동영상, 게시물이 링크한 GitHub 공개 저장소 4곳(소스 파일·커밋·이슈 전체 목록), pump.fun 페이지 1곳, Hyperliquid 공식 문서 2곳, 공개 기사 2건, 저장소 내부 문서(main 0122d95)

# ML-CTX-027 — 외부 글 검토: "오픈소스 4개로 Claude Code 7-에이전트 코인 선물 트레이딩 데스크, 36시간 $150 → $4,560"

> 연구 참고 자료다. 사용자가 2027-01-02에 공유한 공개 X 게시물(중국어)과 그 안의 링크를 열어 주장을 확인한 메모다. Work Order, 승인, 사전등록, knowledge record, 거래 허가를 만들거나 대체하지 않는다. 저장소 4곳은 읽기 전용으로 내려받아 파일을 검색·열람만 했고, 설치·빌드·실행하지 않았다. 가입·로그인·지갑 연결을 하지 않았다. 가격 데이터를 내려받거나 분석하지 않았다(Hyperliquid 공개 API는 이 환경에서 접속이 막혀 시도만 했다). 게시물의 추천(레퍼럴) 코드와, 이슈에 적힌 지갑 주소·링크는 옮겨 적지 않는다.

## 1. 검토 결론

- 판단: 성과 주장은 **근거 없음**(UNVERIFIED). 게시물 본문은 "내가 직접 $150로 36시간 시험했다"고 하지만, **게시물에 첨부된 동영상 하단에 "SIMULATED SESSION, NOT REAL FILLS · NOT FINANCIAL ADVICE"(모의 세션, 실제 체결 아님)라는 문구가 있다.** 같은 작성자의 직전 글($100 → $4,938) 동영상에도 "simulated session · demo fills · invented tickers"(모의 세션, 가짜 체결, 지어낸 종목명)가 적혀 있다. 게시물이 보여 준 유일한 증거가 모의 화면이므로 실거래 증거는 없다. 따로 실거래를 했는지는 확인할 수 없다(4절).
- 게시물은 홍보다. 본문의 "트레이딩 데스크" 링크는 pump.fun 추천 코드 초대 페이지이고, 직전 글의 같은 자리 링크는 다른 거래 도구의 추천 링크다. pump.fun 문서상 추천인은 가입자의 입금 매칭 보상과 같은 금액을 받는다.
- 링크한 저장소 4곳은 모두 실재한다. 그러나 (가) 게시물의 조합이나 4개 규칙을 구현한 곳은 없고, (나) TradingAgents는 2026-11-24 v1.0.0부터 매매 판단·실행 없는 리서치 도구로 바뀌었으며, (다) 무기한 선물 주문을 내는 유일한 저장소인 CloddsBot은(tradememory-protocol은 선택 기능으로 Alpaca 주문만 전달) 기본값이 실거래이고 안전 점검을 거치지 않는 주문 경로가 남아 있으며, 게시물 규칙에 필요한 기능(Hyperliquid 15분봉 조회, Binance 손절·익절 주문)이 고장났다는 미해결 이슈가 있다(3절).
- 손익 숫자에서 역산한 노출이 승패에 따라 다르다. 이긴 거래는 계좌의 약 20배, 진 거래는 약 7배 노출이다(5절). 게시물은 25배 레버리지만 적고 매번 계좌의 얼마를 증거금으로 넣는지는 적지 않아 규칙 위반이라고 단정할 수는 없지만, 손실 때만 노출이 작아지는 것은 설명이 필요한 비대칭이다. 동영상 화면 속 포지션도 같은 비대칭을 보인다.
- 이긴 거래의 노출(계좌의 약 20배)을 모든 거래에 같게 적용한다고 가정하면(계산 가정), 손절 −1.5% 규칙은 승률이 약 49% 미만이면 장기적으로 계좌가 줄어드는 구조이고, 손절 한 번(약 −30%)으로 MoneyLab의 MDD 20% 기준을 넘는다(6절).
- MoneyLab 기존 결정과 같다: ML-CTX-020(TradingAgents `DEFER / REFERENCE_ONLY`), ML-CTX-026(밈코인 봇 홍보글 `REFERENCE_ONLY`), SRC-001(24시간 자동 실행 `DEFER`, 외부 예제 코드를 검증 없이 거래소에 연결 `REJECT_CANDIDATE`), SRC-005(수익성 근거 없는 고빈도 LLM 호출 `REJECT_CANDIDATE`), v0.4(초단기 미시구조 116개 조합 중 112개 REJECT, PAPER_CANDIDATE 0). 레버리지·공매도는 기존 사전등록 범위 밖이다. 새로 채택할 것은 없다. `REFERENCE_ONLY`.

## 2. 게시물 주장과 확인 결과(요약)

| # | 게시물 주장 | 확인 결과 | 판정 |
|---|---|---|---|
| 1 | $150로 36시간 직접 시험, $4,560 | 첨부 동영상이 스스로 "모의 세션, 실제 체결 아님"이라고 적음. 거래 내역·지갑 주소 없음 | **UNVERIFIED**(첨부 영상은 모의 체결, 실거래 증거 없음) |
| 2 | 4개 저장소 조합으로 Claude Code 7-에이전트 데스크 | 조합 코드·설정 없음. 4곳 어디에도 없음 | UNVERIFIED |
| 3 | TradingAgents = 다중 에이전트 매매 구조, 127K+ | 스타 128,260(2027-01-02). v1.0.0(2026-11-24)부터 주식 리서치 질의응답 CLI. 매매·주문 없음 | 실재, 설명이 낡음 |
| 4 | claude-trading-skills = 기술분석·차트 스킬, 11K+ | 스타 11,562. 미국 주식 중심, 주문 전송 코드 없음 | 실재, 용도 안 맞음 |
| 5 | CloddsBot = Hyperliquid·Binance 무기한 선물 자율 실행, 3K+ | 스타 3,271. 실제 주문 코드 있음. 안전·기능 결함 미해결(3.3절) | 실재, 위험 큼 |
| 6 | tradememory-protocol = 결정 감사·거래 기억 | 스타 1,552. 주문 안 냄(Alpaca용 선택 기능 제외). 스스로 검증 부족을 공개 | 실재, 수익 근거 아님 |
| 7 | 규칙 4개(15분 돌파, 거래량 2.5배, BTC 필터, 손절 −1.5%·익절 +2.5%·25배) | 4곳 소스 전체 검색에서 이 규칙 조합 없음. Hyperliquid는 HYPE·SUI 최대 10배라 25배 불가 | 출처 없음, 일부 모순 |
| 8 | HYPE 69.60 롱 → 71.34 익절 +$1,495.20 | 69.60 → 71.34는 정확히 +2.5%(익절 폭과 맞음). $1,495.20은 포지션 수량이 게시물에 없어 검산하지 못함. 그 무렵 HYPE가 $69.97(기사) 근처여서 가격대만 그럴듯함 | 가격대만 그럴듯 |

## 3. 저장소별 확인(코드 수준)

읽은 방법: 각 저장소 기본 브랜치의 최신 커밋을 읽기 전용으로 내려받아 전체 파일을 문자열 검색했고, 주문·키·안전·과금 관련 파일은 직접 열었다. 이슈는 GitHub 검색 API로 전 목록(본문 포함)을 받았다. 이슈 댓글과 PR 토론은 읽지 못했다(7절).

### 3.1 TradingAgents (TauricResearch, Apache-2.0, `d25ed95`, 2026-12-23 v1.0.4)

- 2026-11-24 v1.0.0에서 TypeScript 기반 "Agentic Finance Research" CLI로 전면 개편. 에이전트는 Equity Research·Macro Strategy·Quant Research·Risk Analysis 4개와 리서치 스킬 16개. 답의 숫자마다 출처를 단다(`README.md`, `CHANGELOG.md`).
- 매매·주문 코드 없음. 브로커·거래소 API 호출 없음(`src/` 전체 검색: alpaca·ccxt·binance·hyperliquid·주문 전송 패턴 0건, Tauric API 스키마의 문자열만 일치). 2026-12-23 커밋 `1c4617b`는 README에서 "주문을 내지 않는다" 문장을 지웠으나 코드에 주문 기능이 추가되지는 않았다.
- 설치 안내 첫 단계가 Tauric 가입·API 키 발급이다. 다른 LLM 제공자를 쓰면 공시·재무·뉴스 자료용으로 Tauric 키를 추가로 붙인다(`README.md`, `docs/models.md`). 요금은 확인하지 않았다.
- 게시물의 "다중 에이전트 매매 구조"(분석가 → 강세·약세 토론 → 트레이더 → 위험팀)는 v0.7.x까지의 Python 구조다. 게시물 시점(2027-01-01)의 저장소와 다르다.
- 이전 버전 백테스트의 사후 정보 누설 버그가 여럿 보고·수정됐다: 미래 뉴스 유입(#1007), 발표 전 FRED 거시자료·수정치 유입(#1275), 과거 분석에 현재 Reddit·StockTwits 유입(#1220), 결정일 장 마감 후 뉴스 사용(#1518), 기억 로그 시점 가드 없음(#1251). 모델 자체의 학습 시점 누설 문제(#805)는 열려 있다. ML-CTX-020의 "원 논문 근거가 약하다"는 판단을 보강한다.

### 3.2 claude-trading-skills (tradermonty, MIT, `e8aa8a0`, 2027-01-01)

- 스킬 106개, 파일 5,309개. 미국 주식·ETF 중심. 암호화폐는 시장 국면 점수 스킬 하나(`skills/crypto-regime-analyzer`, CoinGecko·Binance 펀딩비 공개 자료).
- 주문 전송 코드 없음. `skills/`·`scripts/`의 Python 전체에서 쓰기 요청은 GitHub 이슈 댓글(`scripts/check_coverage_waiver_expiry.py`)과 알림 웹훅(`scripts/job_monitor.py`) 두 곳뿐이다. Alpaca는 계좌·보유 조회와 연결 확인만 한다. `breakout-trade-planner`는 주문 "템플릿"만 출력하고, `vcp-intraday-entry`는 설명에 "never submit orders"를 적는다.
- Hyperliquid·무기한 선물 실행 기능 없음. 15분 돌파·거래량 2.5배 규칙 없음(유사 문자열은 주식 VCP 스크리너 테스트뿐).
- 참고할 점: 최근 추가된 스킬이 백테스트 블라인드 재현(`blind-backtest-replication`), 체결 가능성 재현(`execution-feasibility-analyzer`), 비용 후 AI 판단 증분 측정(`ai-judgment-backtester`), 주문 없는 전진 관찰(이슈 #1361)이다. 게시물의 주장과 반대로, 이 저장소 자체는 비용·재현·전진 검증을 강조한다.

### 3.3 CloddsBot (alsk1992, MIT, `c930628`, 2026-09-12가 기본 브랜치 마지막 커밋)

- 규모: TypeScript 약 29만 줄, 파일 837개, 단일 파일 `src/agents/index.ts` 18,182줄. 커밋 355개 중 349개(약 98%)가 소유자 계정(alsk1992)과 AL·ALSK 이름으로 되어 있다(같은 사람인지는 확인하지 않음). 테스트 파일 52개. `AUDIT.md`는 자체 점검 문서이며 외부 감사가 아니다.
- **기본값이 실거래다.** Hyperliquid·Binance·Bybit·MEXC 등 스킬은 환경변수 `DRY_RUN`이 정확히 `true`일 때만 모의로 돈다(`src/skills/bundled/hyperliquid/index.ts` 41행 등). 예외는 Percolator 하나. 개인키는 환경변수 `HYPERLIQUID_PRIVATE_KEY`로 받아 SDK에 넘긴다(`src/exchanges/hyperliquid/index.ts` 157–175행). 시장가 주문은 중간가 ±0.5% 지정가 IOC로 보낸다(같은 파일 842–895행).
- **안전 점검을 거치지 않는 주문 경로가 있다.** 2026-09-12 커밋 `aae5ee3`가 선물·스왑에 공통 사전 점검(`src/trading/pre-trade.ts`: 차단기·안전관리자·주문 크기 상한)을 넣었고, 에이전트 대화 경로(`src/agents/handlers/hyperliquid.ts`)는 이를 거친다. 그러나 `/hl long` 등 슬래시 명령 경로(`src/skills/bundled/hyperliquid/index.ts` 502–530행 등)는 점검 없이 바로 `placePerpOrder`를 부른다. 또 사전 점검은 게이트웨이가 켜졌을 때만 설치된다(`src/gateway/index.ts` 670행). 외부 검토자의 미해결 이슈 #126(시장가 주문이 호출자가 준 가격으로 크기 상한을 우회, Drift·Pump.fun·Meteora 경로 미점검, Jupiter가 모의 설정 무시)과 #127도 열려 있다.
- **게시물 규칙에 필요한 기능이 고장났다는 미해결 이슈:**
  - #182(2026-12-02): Binance가 2025-12에 조건부 주문을 별도 엔드포인트로 옮긴 뒤, CloddsBot이 기존 주문 경로로 보내는 손절·익절 주문이 거부된다는 보고. 본 주문은 체결되고 손절·익절만 실패해 **손절 없는 포지션**이 남는다는 내용. 코드상 손절·익절은 실제로 기존 경로(`src/trading/futures/index.ts` 549·563행 `/fapi/v1/order`)로 보내고, 새 엔드포인트 호출은 저장소에 없다. Binance 쪽 거부 동작은 직접 확인하지 않았다.
  - #179(2026-11-27): Hyperliquid 캔들 조회가 HTTP 422로 실패. 코드(`src/exchanges/hyperliquid/index.ts` 309–314행)는 요청 본문에 `req` 묶음을 쓰지 않는데, Hyperliquid 공식 문서는 `candleSnapshot`에 `req` 묶음을 요구한다. 15분 범위 돌파를 보려면 캔들이 필요하다.
  - 이 두 이슈 모두 기본 브랜치 마지막 커밋(2026-09-12) 이후에 열렸고 고친 커밋이 없다.
- **보안·운영 신호:** 이슈 #177(2026-11-25)은 "유출 데이터에서 이 저장소 관련 키가 발견됐으니 자금을 '대응용 지갑'으로 옮기라"는 전형적인 지갑 탈취 사기 글인데 열린 채 남아 있다(주소·링크는 옮기지 않음). #150은 유료 호출(x402) 재시도 때 중복 결제 가능성, #161·#168은 비공개 보안 제보 창구 요청이다. 원격 스킬 저장소(`registry.clodds.dev`)에서 받은 스킬의 체크섬 검증은 값이 있을 때만 한다(`src/skills/index.ts` 485행). #62 "이걸로 실제로 수익 낸 사람 있나?"(2026-07-28)에 대한 답은 읽지 못했다.
- README에 프로젝트 자체 pump.fun 토큰 주소가 있다(코드에서는 쓰지 않음). 유료 기능(x402)의 수신 주소는 사용자 설정값이며 하드코딩된 수수료 지갑·추천 코드는 찾지 못했다. README 데모 GIF용 스크립트(`scripts/capture-demo.js`)의 "long ETH 25x hyperliquid … Position opened" 화면은 손으로 쓴 가짜 대화다.
- 모델 목록은 Claude 4.x 세대까지다(`src/providers/index.ts`). 설정으로 다른 모델명을 넣을 수 있는지는 일부만 확인했다.

### 3.4 tradememory-protocol (mnemox-ai, MIT 본체 + 선택 기능 AGPL-3.0, `cb599bd`, 2026-10-10)

- 기억·감사 계층. 기본은 주문을 내지 않는다. 선택 기능 `proxy`만 Alpaca 브로커 MCP와 에이전트 사이에서 정책에 맞는 주문을 전달한다(`src/tradememory/proxy/alpaca.py`). Hyperliquid·Binance는 체결 내역 가져오기만.
- 검증 상태를 스스로 공개한다(`LIMITATIONS.md`, `validation/final_verdict.md`): 실거래 표본 n=14는 "통계적으로 의미 없음", 통합 검증 Phase 5는 **INVALID**(보정 에이전트가 거래의 97%를 건너뛰어 낙폭이 줄어든 것처럼 보였을 뿐, DSR 통과 0/100). Phase 4 실험은 "슬리피지·거래비용 없음" 조건(`scripts/research/phase4_results.md`).
- 결정 기록을 SHA-256 연쇄와 일별 머클 루트로 묶고, 기본값으로 외부 시각 인증(RFC 3161, freetsa.org)을 요청한다(`src/tradememory/mcp_server.py` 1304–1327행).
- 이슈 10건. 성과·사기 관련 제기 없음. "[brake]" 제목의 빈 이슈 3건.

## 4. 동영상 확인

| 항목 | 이번 게시물(00:28) | 직전 게시물(2026-12-31, 00:27) |
|---|---|---|
| 화면 제목 | "CLAUDE OPUS 5.6 · PERP DESK", "7-AGENT ENGINE", "4 RULES ARMED" | "Claude Code · Signal Desk", 캐릭터 애니메이션 |
| 하단 문구(작게) | "CLAUDE OPUS 5.6 AUTONOMOUS PERP DESK · 36H COMPOUNDING RUN · **SIMULATED SESSION, NOT REAL FILLS** · NOT FINANCIAL ADVICE" | "**simulated session · demo fills · invented tickers**", "not financial advice" |
| 거래소 화면 여부 | 거래소 로고·주소·계정 표시 없음. 직접 만든 대시보드 형태 | 가상의 종목명(QUAGGO, BIFFLO 등) |
| 날짜 | 화면 시계 "Dec 25" | 게시물 본문과 같은 UTC 22:15–05:35 |
| 포지션 | SUI 롱 11,443개 @0.5530(지갑 약 $298의 약 21배), 직전 HYPE 손절 36.7개 @69.80(지갑 약 $337의 약 7.6배) | — |

해석: 두 동영상 모두 제작자 스스로 모의·가짜 체결이라고 적은 화면이다. 본문은 이 사실을 빼고 "내가 직접 시험했다"고 쓴다. 동영상 날짜(12-25)도 게시물의 "36시간" 시점 설명과 맞는지 확인되지 않는다. 동영상은 X 웹 플레이어로 재생해 일부 장면을 확대 캡처해 읽었고, 전 장면을 프레임 단위로 보지는 않았다.

## 5. 손익 기록의 내부 불일치

게시물이 준 잔고 순서(150 → 222 → 337 → 298 → 457 → 691 → 1,040 → 937 → 1,400 → 2,085 → 3,065 → 4,560)에서, 거래마다 가격이 +2.5%(익절) 또는 −1.5%(손절) 움직였다고 놓고 계좌 대비 명목 노출을 역산했다.

| 구분 | 잔고 변화 | 역산한 명목 노출(계좌 대비) |
|---|---|---|
| 이긴 거래 9번 | +47.0% ~ +53.4% | 18.8 ~ 21.3배 |
| 진 거래 2번 | −11.6%, −9.9% | 7.7배, 6.6배 |

계산 가정으로 모든 거래가 같은 약 20배 노출이었다면(게시물은 증거금 비중을 적지 않음) 손절 한 번은 계좌 약 −30%이고, 같은 승패 순서에서도 최종 잔고는 약 $2,826(수수료 전), 왕복 수수료 0.09% 가정 시 약 $2,406이다. 동영상 속 포지션(4절)도 같은 비대칭이다. 모의 화면을 결과에 맞춰 만든 것으로 보는 것이 가장 간단한 설명이다(추정).

운의 크기: 실거래였다고 해도, 거래가 서로 독립이고 승률이 일정하다고 가정하면 참 승률 50%에서 11번 중 9번 이상 이길 확률은 약 3.3%, 40%면 약 0.6%다.

## 6. 이 규칙의 장기 성장률

계산 가정: 모든 거래에 계좌 대비 명목 노출 20배(게시물의 25배 레버리지와는 다른 값이며, 5절의 이긴 거래 역산값), 익절 +2.5%, 손절 −1.5%, 왕복 수수료 0.09%(Hyperliquid·Binance 실제 요율은 확인하지 않음)에서 한 거래당 계좌 배수는 이기면 ×1.482, 지면 ×0.682다.

- 산술 손익분기 승률은 약 40%다.
- 로그 성장률(반복할 때 계좌가 늘지 줄지) 손익분기 승률은 **약 49.3%**다. 승률 45%면 거래당 기대 로그 성장률이 약 −3.3%라, 기대값이 양수여도 반복할수록 계좌가 줄어든다.
- 연속 2패면 계좌는 약 −53%다. 손절 미끄러짐, 갭, 청산, 펀딩비는 넣지 않았다. 3.3절처럼 손절 주문 자체가 실패하면 의도한 손실 한도가 사라져 손실이 −1.5%를 넘어설 수 있다.

## 7. 확인하지 못한 것

- 저장소의 모든 파일을 한 줄씩 읽지는 않았다. 전체 파일을 문자열 검색하고, 주문·키·안전·과금·검증 관련 파일을 직접 열었다. 특히 CloddsBot(약 29만 줄)과 claude-trading-skills(파일 5,309개)는 검색으로 찾은 부분 위주다.
- 이슈는 전 목록과 본문을 읽었으나 **댓글과 PR 토론은 읽지 못했다**(이 환경의 API 권한 밖). #62·#177 등의 답변 여부를 모른다.
- 코드를 실행하지 않았으므로 CloddsBot 버그(#179, #182)는 이슈 내용과 코드·공식 문서 대조로만 확인했다. Binance 쪽 거부 동작은 직접 보지 않았다.
- TradingAgents의 Tauric API 요금, CloddsBot 원격 스킬 저장소의 현재 상태는 확인하지 않았다.
- Hyperliquid 공개 가격 API는 이 환경에서 막혀, HYPE 가격은 기사 1건으로만 확인했다. 거래량 5.4배 주장은 확인하지 않았다.
- 한국 거주자의 해외 파생상품 거래소 이용에 관한 법·규제는 검토하지 않았다.

## 8. MoneyLab과의 대응

| 항목 | MoneyLab 현재 | 이 글과의 관계 |
|---|---|---|
| 대상 시장 | Upbit KRW-BTC 현물, 레버리지·공매도 없음(`docs/research_lowturn_preregistration.md`, `docs/backtest_design.md`) | 해외 무기한 선물·알트코인·양방향. 범위 밖 |
| 단기 신호 | v0.4 초단기 미시구조: 116개 조합 중 112개 비용 후 REJECT, RESEARCH_MORE 4, PAPER_CANDIDATE 0(`README.md`, `docs/research_v05_preregistration_draft.md`) | 15분 돌파·거래량 신호도 비용 후 검증 없이는 근거가 아님 |
| LLM 매매 판단 | SRC-001(권한 분리 `ADOPT_CANDIDATE`, 24시간 자동 실행 `DEFER`), SRC-005(고빈도 LLM `REJECT_CANDIDATE`), ML-CTX-020(`DEFER / REFERENCE_ONLY`) | 같은 결론. TradingAgents는 이제 매매 판단 도구도 아님 |
| 홍보성 X 글 | ML-CTX-026(같은 날, pump.fun 연결 밈코인 봇 글) | 같은 유형. 이번에는 첨부 동영상이 모의임을 스스로 적음 |
| 위험 목표 | MDD 20% 주 위험 기준 | 손절 한 번(약 −30%)으로 초과 |
| 실거래 준비 | LIVE-PREP-01(설계 PR #124, PR A #125, PR B #126 미병합), API 키·실주문은 사용자만 | CloddsBot의 "기본 실거래", 점검 우회 경로, 손절 주문 실패는 실거래 준비 트랙이 막아야 할 실패 유형의 외부 사례 |

참고만 할 만한 점(채택 아님):
- **외부 성과 주장 점검 절차:** (1) 첨부 이미지·동영상의 작은 글씨까지 읽는다(이번처럼 "모의"가 적혀 있을 수 있다), (2) 거래 내역·주소 등 제3자가 확인할 수 있는 기록이 있는가, (3) 잔고 순서에서 거래당 노출을 역산해 주장한 규칙과 맞는가, (4) 표본 크기에서 운으로 나올 확률, (5) 로그 성장률 기준 손익분기 승률, (6) 링크한 코드가 게시물 시점에 실제로 그 기능을 하는가(최신 커밋·미해결 이슈).
- **실거래 준비 트랙 점검 항목 후보(LIVE-PREP-01 참고, 채택 아님):** 모의가 기본값이고 실거래는 명시적으로 켜야 하는지, 모든 주문 진입점이 같은 사전 점검을 거치는지, 손절 주문이 실제로 접수됐는지 확인하고 실패하면 포지션을 닫거나 멈추는지, 거래소 API 변경(엔드포인트 이동)을 감지하는지. CloddsBot 이슈 #126·#182가 실제 사례다.
- tradememory-protocol의 "n=14는 의미 없음", "Phase 5 INVALID" 공개와 claude-trading-skills의 블라인드 재현·비용 후 AI 증분 측정 스킬은 MoneyLab의 미달 결과 공개·사전등록 원칙과 같은 방향의 외부 사례다. tradememory의 결정 기록 해시 연쇄 + 외부 시각 인증(RFC 3161)은 MoneyLab 해시 백업과 비교해 볼 수 있는 외부 설계다.

## 출처(2027-01-02 열람)

- 眼镜橘客 (@YJJKNN). 4개 오픈소스로 만든 7-에이전트 코인 선물 데스크 게시물과 첨부 동영상, 2027-01-01. https://x.com/YJJKNN/status/2139012519771664851
- 같은 작성자 직전 게시물과 동영상, 2026-12-31. https://x.com/YJJKNN/status/2138465443052421396
- TauricResearch/TradingAgents, 커밋 `d25ed95`(v1.0.4). https://github.com/TauricResearch/TradingAgents
- tradermonty/claude-trading-skills, 커밋 `e8aa8a0`. https://github.com/tradermonty/claude-trading-skills
- alsk1992/CloddsBot, 커밋 `c930628`. https://github.com/alsk1992/CloddsBot (이슈 #62, #116, #126, #127, #150, #177, #179, #182)
- mnemox-ai/tradememory-protocol, 커밋 `cb599bd`. https://github.com/mnemox-ai/tradememory-protocol
- pump.fun 추천 초대 페이지(게시물 본문 링크, 코드는 옮기지 않음), pump.fun Referral Rewards 문서. https://pump.fun/docs/referral-rewards
- Hyperliquid Docs, Margin tiers. https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margin-tiers
- Hyperliquid Docs, Info endpoint(candleSnapshot 요청 형식). https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint
- Journal Arta, 2026-12-31, "Hyperliquid Surges 8.08% After Stock Perps Court Setback". https://journalarta.com/en/2026/12/31/hyperliquid-surges-8-08-after-stock-perps-court-setback/
- Invezz, 2025-05-30, Binance Futures HYPE 상장(최대 75배). https://invezz.com/news/2025/05/30/hype-token-lists-on-binance-futures-with-up-to-75x-leverage-but-market-reaction-muted/
- 저장소: `docs/context/ML-CTX-020.md`, `docs/context/ML-CTX-026.md`, `docs/research-intake/2026-11-06/reports/SRC-001_24_7_AGENTIC_TRADING.md`, `docs/research-intake/2026-11-06/reports/SRC-005_AI_COSTS_AND_ALPHA.md`, `docs/research_v04_preregistration.md`, `docs/research_v05_preregistration_draft.md`, `docs/research_lowturn_preregistration.md`, `docs/backtest_design.md`, `README.md`
