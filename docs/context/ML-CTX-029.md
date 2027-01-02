AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2027-01-02
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / THIRD_PARTY_ANALYSIS
SOURCE_REFERENCE: 공개 X 기사(bodila @51bodila, 2026-10-14 16:38 UTC 게시, 2027-01-02 로그인 없이 열람)와 기사 안 그림 12장, 기사 아래 공개 답글 3개, 기사가 링크한 Grok Bot 공식 문서(docs.x.ai → docs.grok.com으로 이동, 2026-12-17 갱신본) 6곳, Alpaca 공식 문서 2곳과 Alpaca 포럼 답변 1건, QuantInsti 블로그 사건연구 1편, Signals and Threads 3회분 대본, YouTube 링크 3개(1개는 열리지 않아 2편의 제목·날짜만 확인, 대본은 모두 못 봄), AI Street 뉴스레터 1편, Anthropic Claude Opus 5.5 발표 페이지, Optiver 기술 블로그 1편, GitHub 공개 저장소 TauricResearch/TradingAgents(소스), 작성자 Substack 소개 페이지, 저장소 내부 문서(main 8d60e29, 미병합 PR #124 브랜치 agent/live-design-01)

# ML-CTX-029 — 외부 글 검토: "Jane Street 규칙으로 만든 24시간 AI 매매 데스크(Grok Bot + Opus 5.5)"

> 연구 참고 자료다. 사용자가 2027-01-02에 공유한 공개 X 기사(영어)와 그 안의 링크를 열어 주장을 확인한 메모다. Work Order, 승인, 사전등록, knowledge record, 거래 허가를 만들거나 대체하지 않는다. TradingAgents 저장소는 읽기 전용으로 내려받아 파일을 검색·열람만 했고, 설치·빌드·실행하지 않았다. Grok Bot·Alpaca·Tauric에 가입·로그인하지 않았다. 가격·공시 데이터를 내려받거나 분석하지 않았다.

## 1. 검토 결론

- 판단: **성과를 주장하는 글이 아니라 "만드는 법" 글이다. 수익 근거는 하나도 없다.** 첫 문장("돈을 맡길 수 있는 AI 매매 시스템", "실제로 돈을 벌 수 있는 구성")과 달리 기사 전체와 그림 12장에 수익·거래 내역·계좌 숫자가 없다. 금요일 점검 예시 표도 모든 칸이 "–"다.
- 기사가 제안하는 절차(신호 걸러 내기, 잠근 holdout을 마지막에 한 번만 보기, 한 번에 하나만 바꾸고 기록하기, 코드를 쓰는 에이전트와 검증하는 에이전트 분리, 한도를 코드에 두기, 사람이 최종 승인, 중단 파일, 실적과 백테스트 비교)는 **방향이 맞고, MoneyLab은 대부분을 이미 더 엄격하게 하고 있다**(6절). 단, historical holdout 잠금은 v0.6 사전등록 초안(미동결)의 아직 구현하지 않은 설계다.
- 권하는 전략(미국 주식, CEO·CFO 등 임원의 Form 4 장내 매수 $100K 이상 뒤 5거래일 보유)은 근거로 든 연구가 "전략·순수익 주장이 아니다"라고 스스로 밝힌 사건연구다. 5거래일 SPY 대비 평균 +1.009%지만 중앙값은 +0.203%이고 비용·생존 편향 보정이 없다(3절). 작성자가 가정한 변동 크기(거래당 10~17%)에서는 기사가 시키는 "25~50건 모의 거래"로 이 크기의 우위를 가를 가능성이 낮다(5절, 가정에 따른 계산).
- 기사 속 도구 설명 일부가 공식 문서와 다르다. 모델을 고를 수 없는데 "Opus 5.5가 코드를 맡는다"고 쓰고, 비밀값 입력·승인 만료 시간 설명이 문서와 다르다. 가장 중요한 빈틈은 **모든 봇이 같은 컴퓨터의 파일과 자격 증명을 공유**한다는 점이다(문서 명시). "봇이 한도 파일을 못 고친다"는 지시문일 뿐이고, 자동 허용한 스크립트의 내용을 다른 봇이 바꿀 수 있다(4절).
- "Jane Street 규칙"은 Jane Street 사람들의 팟캐스트·강연 발언을 작성자가 7개 규칙으로 엮은 것이다. 인용 대부분은 원문에 있다(2절). Jane Street가 이 구성을 만들거나 권했다는 근거는 찾지 못했고(관여하지 않았다는 확인은 아님), 기사 첫 그림은 Jane Street 로고를 단 Grok Bot 공유 화면이다.
- 작성자 맥락: 소개란 "Founder/CEO of Moat | making virality the moat for AI products". 기사 첫머리와 끝에 Substack(@0xcodila) 구독 권유가 있고, 마지막 "@51bodila" 링크는 실제로 x.com/@0xCodila로 간다. 그 @0xCodila 계정이 기사 아래 첫 답글로 "O MY GOD! actually gold man"이라고 달았다. 같은 운영자이거나 서로 밀어 주는 계정으로 보인다(추정). 이전 게시물 제목에는 "1996년 모델로 월 $5.3B" 같은 과장 문구가 있다. 기사 본문에 추천 코드·유료 상품 링크는 없다.

## 2. 주장별 확인

| # | 기사 주장 | 확인 결과 | 판정 |
|---|---|---|---|
| 1 | Jane Street는 미국 주식 거래의 약 10%, 하루 수천억 달러(Minsky) | 영상(Bug Bash 2026, 2026-05-14)은 있으나 대본 열람 막힘. globaltrading.net 기사 제목 "Jane Street took 10% of US equity market in 2024" | 개연성 있음, 발언 미확인 |
| 2 | Crusoe와 약 $13B GPU 계약(Bloomberg) | AI Street(2026-09-10): Bloomberg 2026-09-03 보도 인용, 5년 약 $13B | 맞음(2차 출처) |
| 3 | "유용한 데이터 1, 쓰레기 99"(In Young Cho) | Signals and Threads 22회(2025-03-10) 원문 확인, 금융 ML 맥락 | 맞음 |
| 4 | "연구 아이디어 대부분은 나쁘다", "holdout을 극도로 엄격하게", "한 번 바꿨는지 여섯 번 바꿨는지" | 같은 회차 원문 확인(앞·뒤는 Minsky, 가운데는 Cho) | 맞음 |
| 5 | "트레이더가 놓치지 않게, 그러나 귀찮게 하지 않게"(Ian Henry) | 23회(2025-05-28) 원문 확인, 옵션 데스크 알림 도구 맥락 | 맞음 |
| 6 | 에이전트가 테스트를 지우거나 사소하게 통과시킨다(Will Wilson) | 26회(2026-03-16) 원문 확인, Claude Code로 테스트 통과를 시킬 때의 경험담 | 맞음 |
| 7 | "crossed the threshold", "desperate to turn it green", "verification is now the key bottleneck"(Minsky 강연) | 영상 존재·제목·날짜만 확인, 대본 못 봄 | 미확인 |
| 8 | 공정가치 예측, 여러 시간 지평, "끌 수 있어야", 이상한 날은 사람, 모델 품질 감쇠(Dwarkesh 대담) | 영상(2026-05-21) 존재만 확인. "decay in the quality of models"는 링크 없이 인용됐고 Signals and Threads 22회에는 없음 | 미확인 |
| 9 | Optiver: Opus 5.5가 "한 데스크의 trading-support 평가에서 기록한 최고 점수" | Anthropic Opus 5.5 발표 페이지(2026-09-22)의 고객 인용에 같은 문장(Optiver AI 엔지니어링 책임자). 같은 회사의 2026-04-27 블로그는 LLM이 시장조성 모의에서 사람 트레이더에 못 미친다고 씀 | 인용 맞음, 매매 성능 근거 아님 |
| 10 | Grok Bot이 어려운 일을 Opus 5.5로 보낸다, Fable 5.5가 나오면 그대로 더 강해진다 | Grok Bot FAQ: "Grok Bot picks the model for each task", 사용자가 고를 수 없음. Opus 5.5는 비용 예시에만 등장. 게시일 기준 Fable 5.5의 출시 여부는 확인하지 못함(열람한 Anthropic 발표 페이지에는 Fable 5.1만 나옴) | 보장 안 됨 |
| 11 | 승인 카드는 그룹 채팅에 안 뜬다, 그룹은 봇 2~6개 | 공식 문서와 일치 | 맞음 |
| 12 | 루틴·다른 봇이 띄운 승인은 약 10분 뒤 만료 | 현재 문서(2026-12-17 갱신): 루틴·수신 메시지·백그라운드 작업이 띄운 카드는 30분 뒤 만료 | 현재 문서와 다름(게시 당시 값은 미확인) |
| 13 | 키는 Take over로 붙여 넣는 것이 공식 방법 | 문서: Take over는 SSO·패스키·CAPTCHA용. API 키는 보안 비밀 카드(가려지고 대화 기록·모델에서 제외)로 입력 | 틀림 |
| 14 | Ask first와 Allow automatically가 겹치면 Ask first | 문서와 일치. 단 Allow automatically도 모델 기반 자동 검토가 멈출 이유를 못 찾을 때만 통과 | 맞음 |
| 15 | Alpaca 모의 계좌: 누구나 이메일로, $100K | 문서와 일치. 모의는 약 10% 주문에 무작위 부분 체결, 배당·시장 충격·대기열 위치 미반영 | 맞음(한계 있음) |
| 16 | 진입 지정가와 손절을 OTO 한 주문으로 내면 "체결되는 순간" 손절이 살아난다 | Alpaca 문서·직원 답변(2026-07-30): 자식 주문은 **진입이 전부 체결된 뒤에만** 활성. 부분 체결분은 그동안 손절이 없다. DAY 진입이 부분 체결로 끝나면 어떻게 되는지는 문서에 없음 | 일부 틀림 |
| 17 | C-suite 내부자 매수 5일 보유는 "공개되고 결과가 발표된" 아이디어 | QuantInsti 사건연구(3절)와 맞음. 다만 연구는 $10K 이상, 기사는 $100K 이상·일평균 거래대금 $20M 이상·2×ATR 손절·지정가 진입이라 조건이 다름 | 근거 약함 |
| 18 | TradingAgents는 가장 큰 AI 매매 저장소(~98K 별), 강세·약세 토론 구조 | 2027-01-02 약 121.9K 별. 게시일 당시 "가장 큰 저장소"였는지와 별 수는 확인하지 않음. 게시일 당시 구조는 v1.0.0 이전 Python 판과 맞으나 2026-11-24 v1.0.0부터 토론·매매 구조가 없어짐(7절) | 구조는 당시 맞음, 규모 미확인, 지금은 다름 |

## 3. 근거 연구(QuantInsti, 2026-08-25, 작성자는 금융 뉴스 API 업체 AlphaAI 창업자)

- 자료: SEC Form 3/4/5 분기 파일 2022Q1~2026Q2, 가격은 yfinance. 신호 7,406개(발행사·공시일 단위). 5절 계산에는 5일 결과의 표본 수로 7,404를 썼다(두 수의 차이 원인은 원문에서 확인하지 않음, 계산 결과에는 영향이 거의 없음).
- 결과(SPY 차감 누적 초과수익): 1일 +0.534%(t 6.46), **5일 +1.009%(중앙값 +0.203%, t 5.05)**, 21일 +0.980%(유의하지 않음), 63일 +1.103%(유의하지 않음). 5일 1% 절사 평균 +0.845%.
- 작성자가 적은 한계: 거래비용·스프레드·충격·용량 모형 없음, 생존 편향 보정 없음(가격 없는 1,888건은 무작위 결측 아님), 인과 식별 없음, 다중 검정 보정 없음, "전략이나 순수익 주장이 아니다".
- 거래일을 기준으로 진입하면(미래 정보 포함) 5일 +2.572%로 부풀려진다는 비교가 있다. 기사는 공시일 기준을 따르므로 이 함정은 피했다.

## 4. 기사 구성의 빈틈(작성자 판단)

1. **holdout 오염:** 기사는 "최근 12개월을 숨겨라"라고 하면서, 2단계에서 2026-06까지 포함한 연구 결과를 먼저 재현하게 한다. 게시일(2026-10) 기준 최근 12개월의 대부분(2025-10~2026-06)이 재현 단계에서 이미 쓰인다. 연구 결론 자체도 이미 공개돼 있다.
2. **공유 컴퓨터:** Grok Bot 문서는 "그 컴퓨터의 파일·브라우저 세션·명령줄 자격 증명은 봇 전체가 쓸 수 있다"고 적는다. 밤새 X와 뉴스를 읽는 Scout와 Alpaca 키가 든 `.env`가 같은 컴퓨터에 있다. 문서는 웹 글이 요청으로 취급되지 않는다고만 적고, 파일 단위 보호 기능은 문서에서 찾지 못했다.
3. **"봇은 한도를 못 고친다":** 막는 장치가 봇 설명문의 지시뿐이다. 또 `kill.py`·`exit_due.py`·`risk_check.py`를 "자동 허용"하는데, 이 파일들을 만드는 Quant가 내용을 바꿀 수 있다. 이름으로 허용한 스크립트는 내용이 바뀌어도 이름이 같다(문서는 내용 변경 때 어떻게 되는지 적지 않음).
4. **부분 체결과 손절:** 2번 표 16행. 모의 계좌는 약 10% 주문을 무작위로 부분 체결시키므로 모의 단계에서도 손절 없는 보유가 생긴다.
5. **진입 조건 차이:** 연구는 다음 날 시가 진입, 기사는 전일 종가 +0.5% 지정가. 시가가 그보다 높게 뜨는 날(좋은 소식일수록 그럴 수 있음)은 시가에 체결되지 않고, 장중에 가격이 내려와야만 체결된다. 그래서 체결된 표본은 연구 표본과 다를 수 있다.
6. **그림 예시와 규칙의 모순:** Scout 예시 그림에 "insider cluster · PASS", "8-K filing · PASS"가 있다. 규칙은 임원 Form 4 매수가 주 신호이고 묶음 공시는 통과시키지 말라고 한다.

## 5. 표본 크기 계산(작성자 계산, 가정 포함)

- 연구의 5일 평균 +1.009%, 표준오차 약 0.20%(t 5.05), 표본 7,404개로 표준오차 × √n을 하면 약 17%다. 표준오차가 군집 보정을 포함한 값이라 이것은 개별 거래의 표준편차가 아니라 "독립 거래로 환산한 변동 크기"다. 10%는 비교를 위한 가정값이다.
- 기사 비용(편도 0.1%)을 빼면 평균 약 +0.8%. 거래 50건의 표준오차는 약 1.4%(σ 10%)~2.4%(σ 17%)라 t ≈ 0.3~0.6이다. t 2에 필요한 거래 수는 약 625~1,800건이다.
- 따라서 이 가정 아래에서 "25~50건 모의 거래가 백테스트와 맞으면 소액 실거래"라는 기준은 우위를 가를 민감도가 낮고, 운에 따라 켜질 수 있다. 실제 거래당 변동이 훨씬 작다면 결론이 달라질 수 있다. 기사는 중앙값이 +0.2%라는 점도 적지 않는다. 평균과 중앙값의 차이는 오른쪽으로 치우친 분포를 시사하고 평균이 소수의 큰 수익에 기댈 수 있지만, 1% 절사 평균도 +0.845%라 그렇다고 단정할 수는 없다.

## 6. MoneyLab과의 대응

| 기사 제안 | MoneyLab 현재 | 관계 |
|---|---|---|
| holdout 잠금, 마지막에 한 번 | v0.6 사전등록 초안(미동결) 8.1절 구간 경계 규칙(holdout 오염 방지), 19절 historical holdout 잠금 설계(아직 구현하지 않은 사양). LT-FWD-01/02는 동결 뒤 전진 기록만 | 설계상 더 엄격(기사의 재현 단계 오염 같은 문제를 구간 규칙으로 막음). v0.6 잠금은 미구현 |
| 한 번에 하나씩, 최대 5번 변경 | 사전등록 동결(해시 잠금, guard DENY, CI freeze_check), 동결 뒤 변경은 새 study | 이미 더 엄격 |
| 코드 쓰는 봇과 검증하는 봇 분리 | Claude Code 개발, Codex 2차 검토, 에이전트 merge 게이트 G1–G5 | 같은 원칙 |
| 한도는 코드에, 봇은 못 고침 | `.claude` guard(fail-closed)가 보호 경로 변경을 막음. 규칙 파일 변경은 막지 않고 검토·병합 절차를 거치게 하며 agent_merge G5가 기록함. 병합된 guard를 실제로 켜는(세션 루트 작업 폴더에 복사하는) 일은 사용자만 함 | 기사는 지시문뿐. MoneyLab은 guard와 사용자 활성화 단계로 기계적 장벽을 둠(규칙 변경 자체는 검토를 거쳐 가능) |
| 키는 봇 컴퓨터의 `.env` | 저장소 어디에도 주문·키·서명 코드 없음. 실거래 설계(PR #124, 미병합)는 키를 환경변수로만, 사용자 세션에서만 | 기사 방식보다 노출이 적음 |
| OTO 손절, 부분 체결 | 실거래 설계(PR #124, 미병합) 4.4: 부분 체결 누적, 남은 수량 취소가 종료 확정될 때까지 열린 노출, 모의 어댑터 각본에 부분 체결 포함 | 설계에서 다룸(미병합) |
| 중단 파일(KILL/PAUSE) | `risk.kill_switch` 수동 중단 파일, 실거래 설계(PR #124, 미병합) 4.7 잠김 보존 | 같은 원칙 |
| 실적 대 백테스트, 감쇠 표시 | LT-FWD 사전등록: J0부터 365일 데이터로 판정(J0+90일은 중간 보고). 사전등록이 스스로 "검정력이 제한된 실무 관문이며 수익성 증명이 아니다"라고 적음. VT-M60 NOT_MET 기록 | 기사는 20건 기준. MoneyLab은 판정 기준을 사전에 고정함(검정력 한계도 명시) |
| 6개 봇 24시간 자동 실행 | SRC-001: 24시간 자동 실행 `DEFER`, 검증 안 된 외부 코드 거래소 직접 연결 `REJECT_CANDIDATE`. SRC-009: 다중 에이전트 확장 `DEFER` | 같은 결론. 매일 한 번 판단하는 구조라 SRC-005(고빈도 LLM `REJECT_CANDIDATE`)에는 해당하지 않으나, LLM 판단 자체의 알파 결합은 SRC-005 `DEFER` |
| 대상 | Upbit KRW-BTC 현물, 레버리지 없음. v0.4: 116개 조합 중 112 REJECT, 4 RESEARCH_MORE, 0 PAPER_CANDIDATE | 미국 주식 내부자 공시 전략은 범위 밖. BTC에는 Form 4 같은 공시가 없음 |

참고만 할 만한 점(채택 아님):
- **외부 글 점검 항목 추가 후보(ML-CTX-027 6단계, ML-CTX-028 4개에 더해):** (11) 성과 숫자가 아예 없는 "만드는 법" 글인지 먼저 가른다. (12) 권위 있는 회사·사람 이름을 빌린 인용이 원문 맥락과 맞는지, 그 회사가 실제로 관여했는지 본다. (13) 글이 "공식 문서대로"라고 한 설정을 현재 공식 문서와 대조한다(이번에 3곳 다름). (14) 글이 시키는 재현 단계가 글이 말하는 holdout과 겹치는지 본다. (15) 에이전트가 고칠 수 있는 파일을 이름으로 자동 허용하는지 본다.
- 기사가 Journal에 시키는 "안 한 거래(걸러 낸 신호)의 가상 결과도 기록" 방식은 필터가 돈을 벌어 주는지 잃게 하는지 보는 데 쓸 수 있다. LT-FWD는 매일 판단(NO_ORDER 포함)을 기록하므로 같은 비교는 나중 study 설계에서 검토할 거리다.

## 7. 코드에서 확인한 것(TauricResearch/TradingAgents)

- 기사에는 작성자 자신의 코드 저장소가 없다. 주문·한도·중단 스크립트는 독자의 Quant 봇이 그때그때 쓰도록 지시문만 준다. 따라서 검토할 수 있는 코드는 링크된 TradingAgents뿐이다.
- main `d25ed95`(2026-12-23, v1.0.4), 추적 파일 237개. ML-CTX-027에서 본 커밋과 같다.
- `CHANGELOG.md` 1.0.0(2026-11-24): "Towards Agentic Finance Research". Equity·Macro·Quant·Risk 연구 에이전트와 16개 연구 skill, Tauric API 키로 데이터 제공.
- 소스 검색 결과 `bull`/`bear`는 시나리오 분석 skill(`specs/skills/scenario-analysis/SKILL.md`)의 강세·기본·약세 사례와 뉴스 감성 값뿐이고, 강세·약세 연구원 토론 에이전트는 없다. 주문·브로커·모의 거래소 코드도 없다(`order`, `broker`, `alpaca`, `simulat` 검색, 스키마의 업종 이름만 걸림).
- 설치 안내 첫 단계가 Tauric 가입이다(`README.md`). 기사가 말한 "토론 구조"는 v1.0.0 이전 Python 판 이야기다.

## 8. 확인하지 못한 것

- YouTube 영상 3편의 대본(봇 차단). 2절 1·7·8행의 발언은 영상에서 직접 확인하지 못했다. 링크 3개 중 1개는 열리지 않았고, 그것이 1·7·8행 중 어느 영상인지는 이 문서에 기록하지 못했으므로 해당 행의 영상 존재·날짜 확인도 그만큼 불확실하다.
- 기사 게시 당시(2026-10) Grok Bot 문서. 지금 문서는 2026-12-17 갱신본이라 10분/30분 차이가 그 사이 바뀐 것일 수 있다.
- 인용 게시물 속 단축 링크(x.ai/bot/… 공유 봇, t.co가 robots로 막힘). Grok Bot 요금(문서에 가격 없음).
- Alpaca OTO에서 DAY 진입이 부분 체결로 끝난 경우와 자식 주문의 만료 시점(문서·포럼 모두 답 없음).
- 기사 아래 답글 60개 중 3개만 봄. 작성자 두 계정의 관계는 링크·답글로 추정한 것이다.
- 한국 거주자의 Alpaca 실거래 계좌 가능 여부(모의 계좌만 "전 세계 누구나"로 확인).

## 출처(2027-01-02 열람)

- bodila (@51bodila), "How to Build 24/7 AI Trading System With GrokBot + Opus 5.5 & Fable 5.5 (Jane Street Infrastructure)", 2026-10-14. https://x.com/51bodila/status/2110409939600462238
- Grok Bot 문서(SpaceXSI Docs): overview, get-started, approvals-security-and-privacy, chat-and-collaboration, skills-routines-and-automations, faq. https://docs.grok.com/grok-bot/overview
- Alpaca, Paper Trading. https://docs.alpaca.markets/docs/paper-trading ; Placing Orders. https://docs.alpaca.markets/us/docs/orders-at-alpaca ; 포럼 답변(2026-07-30). https://forum.alpaca.markets/t/supported-protective-stop-workflow-for-a-partially-filled-day-entry-order/19417
- Makeev, M., "SEC Form 4 insider trading: Python event study", QuantInsti, 2026-08-25. https://blog.quantinsti.com/sec-form-4-insider-trading-python-event-study/
- Signals and Threads 22회 https://signalsandthreads.com/finding-signal-in-the-noise/ , 23회 https://signalsandthreads.com/building-tools-for-traders/ , 26회 https://signalsandthreads.com/why-testing-is-hard-and-how-to-fix-it/
- YouTube: https://www.youtube.com/watch?v=rUYP4C29yCw , https://www.youtube.com/watch?v=xKZ_8ULR91Y , https://www.youtube.com/watch?v=0ML7ZLMdcl4 (마지막은 열리지 않음)
- AI Street, 2026-09-10. https://www.ai-street.co/p/jane-streets-13b-ai-deal-ants-quant
- Anthropic, Claude Opus 5.5(2026-09-22). https://anthropic.com/news/claude-opus-5-5
- Optiver, "Where AI trading models work (and where they still fall short)", 2026-04-27. https://www.optiver.com/insights/technology-blog/where-ai-trading-models-work-and-where-they-still-fall-short/
- TauricResearch/TradingAgents, main `d25ed95`. https://github.com/TauricResearch/TradingAgents
- 0xCodila Substack 소개. https://substack.com/@0xcodila
- 저장소 내부: `docs/research_v06_preregistration_draft.md`, `docs/research-intake/2026-11-06/README.md`(SRC-001, SRC-005, SRC-009), `docs/live_execution_upbit_design.md`(미병합 PR #124 브랜치 agent/live-design-01), `src/moneylab/risk/kill_switch.py`, `src/moneylab/ops/agent_merge.py`, `src/moneylab/ops/freeze_check.py`, `docs/context/ML-CTX-027.md`, `docs/context/ML-CTX-028.md`(PR #131)
