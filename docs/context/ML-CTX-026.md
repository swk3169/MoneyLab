AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2027-01-02
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / PROMOTIONAL_CONTENT
SOURCE_REFERENCE: 공개 X 게시물(TGweb3 @TGweb3333, 2027-01-02 00:38 UTC 게시, 같은 날 로그인 없이 열람), 게시물이 링크한 GitHub 공개 저장소 8곳(1곳은 404), 공개 조사 보고 3건, 저장소 내부 문서(main 77e1074, 2027-01-02 기준)

# ML-CTX-026 — 외부 글 검토: "무료 GitHub 밈코인 자동매매 봇 8개"

> 연구 참고 자료다. 사용자가 2027-01-02에 "이거 현실성 있는건지 면밀히 조사해줘"라며 공유한 공개 X 게시물(중국어)과 그 안의 링크를 열어 주장을 확인한 메모다. Work Order, 승인, 사전등록, knowledge record, 거래 허가를 만들거나 대체하지 않는다. 어떤 저장소도 clone·설치·실행하지 않았고, 지갑 연결·로그인·가입을 하지 않았다. README는 GitHub 페이지(일부는 2026-10~12월 저장본)로 읽었다. 가격·수익률 데이터를 받거나 분석하지 않았다. 게시물과 답글의 추천(레퍼럴) 링크·코드는 옮겨 적지 않는다.

## 1. 검토 결론

- 판단: 현실성 **낮음**. 봇 코드는 대부분 실제로 있지만 "2027년 돈 버는 사람은 손으로 코인을 고르지 않는다, 자는 동안 자동으로 사고판다"는 주장을 받치는 수익 기록은 열 수 있었던 7개 저장소 어디에도 없다. 나머지 1개(2번)는 링크가 404라 확인하지 못했다(UNVERIFIED).
- 게시물은 홍보 성격이 강하다. 본문에 작성자의 pump.fun 프로필이 걸려 있고, 작성자 답글은 X의 "Paid partnership" 표시가 붙은 밈코인 거래 도구 추천(수수료 할인 초대 코드)이며, 소개란도 추천 링크다. 독자가 밈코인을 거래할수록 작성자가 버는 구조로 보인다(추정).
- 시장 자체가 불리하다. pump.fun 토큰 대다수가 펌프앤덤프·러그 양상이고, 실현 이익을 크게 낸 지갑은 극소수이며, 큰 수익의 상당 부분은 따라 할 수 없는 거래라는 공개 조사가 있다(3절).
- MoneyLab 기존 결정과 같다. SRC-002(2026-11-06)는 밈코인 실행을 `DEFER`로 두었다. SRC-001은 24시간 자동 실행을 `DEFER`, 외부 예제 코드를 검증 없이 거래소에 연결하는 것을 `REJECT_CANDIDATE`로 두었다. SRC-005는 수익성 근거 없는 고빈도 LLM 호출을 `REJECT_CANDIDATE`로, ML-CTX-020은 LLM 매매 프레임워크를 `DEFER / REFERENCE_ONLY`로 두었다. 새로 채택할 것은 없다. `REFERENCE_ONLY`.

## 2. 주장별 확인(링크 8개)

| # | 저장소 | 게시물 주장 | 확인 결과 | 판정 |
|---|---|---|---|---|
| 1 | mikegianfelice/Hunter (스타 46) | Solana·Base 인기 코인 감시, 매수 후 3% 하락 시 자동 손절 | 3% 손절 설정은 있으나 실행 여유 슬리피지 15%를 둔다. 기본값은 실거래(`test_mode: false`). README의 실거래 성과 절은 2026-02-11 커밋으로 삭제. 저장소 `docs/performance_180d.png`(2027-01-02 갱신)는 **180일 거래 0건, 수익률 +0.00%** | 기능 있음, 수익 근거 없음 |
| 2 | nirholas/… | pump.fun 신규 코인 선점 매수 후 자동 매도 | 링크 주소(`nirholas/solana-se3`)가 **404**. 같은 계정의 `solana-sniper-mcp`(기본 simulate)가 의도한 저장소일 수 있으나 확인 불가 | UNVERIFIED |
| 3 | BadmonLano/meme-sniper (스타 7) | 거래 전 러그 위험 자동 검사, 통과해야 거래 | 러그 검사 기능 있음(데이터 출처 미기재). README 안에서 "첫 실행부터 실거래"와 "새 설정은 모의가 기본"이 서로 맞지 않음. `test_mode` 설정은 없고 `SNIPER_PAPER_MODE` 사용 | 부분적 |
| 4 | swcstudiospace/PumpDesk (스타 369, AGPL-3.0) | 로컬 실행, AI 에이전트 10개 분업, 모의 운용 | 에이전트 10개와 research→paper→live 단계 있음. 실거래는 선행 조건 9개와 사람 결정으로 잠김. 스스로 "수익 주장 없음"을 명시 | 기능 맞음, 수익 주장 없음 |
| 5 | edkdev/defi-trading-mcp (스타 61) | AI 비서에게 지시하면 Base 체인 신규 코인 검색·매수 | 맞음. 개인키(`USER_PRIVATE_KEY`)를 MCP 설정 파일에 평문으로 넣는 예시, 모의 모드 없음, 손실 위험 경고 없음 | 기능 맞음, 위험 큼 |
| 6 | NoFxAiOS/nofx (스타 13,510, AGPL-3.0) | Binance·OKX·Hyperliquid AI 자동매매, 스타 13.5k | 스타 수 맞음. 거래소 9곳. LLM이 전략을 정함. 거래소 추천 링크 있음, 모델 호출 유료(x402, USDC), 모의 모드 언급 없음, 수익 주장 없음 | 기능 맞음, 수익 근거 없음 |
| 7 | enarjord/passivbot (스타 2,231, Unlicense) | 10개 거래소 연결, 진입·청산 자동 | 맞음(README 제목 기준 10곳). 무기한 선물 전용, 기본 전략은 손실 방향으로 추가 매수하는 trailing martingale. 거래소 추천 링크 있음. 수익 주장 없음 | 기능 맞음, 전략 성격 주의 |
| 8 | romankurnovskii/etemaro (스타 32, PolyForm Noncommercial) | AI가 Meteora 풀 사이에서 SOL을 옮겨 수수료 수익 | LLM 기반 Meteora DLMM 유동성 관리 있음, `--dry-run` 있음. 수익률 수치 없음, 비영구적 손실(IL)·손실 경고 없음, 비영리 라이선스 | 기능 맞음, 수익 근거 없음 |

게시물의 "1·2·3·4·8번은 모의 모드가 있으니 `test_mode: true`를 켜라"는 안내는 절반만 맞다. 그 이름의 설정은 1번에만 있고(기본은 실거래), 2번은 링크가 없으며, 3·4·8번은 설정 이름과 방식이 다르다. 3번은 기본값이 실거래일 수 있다. 안내대로만 따르면 실거래로 돌 수 있다.

스타 수는 2027-01-02 GitHub 검색 API 기준이다. 인기 지표는 수익 근거가 아니다.

## 3. 시장 근거(공개 조사)

| 출처 | 내용 | 한계 |
|---|---|---|
| Solidus Labs, 2025 Rug Pull Report | 2024-01~2025-03 pump.fun 토큰의 98.6%(요약부 98.7%)가 펌프앤덤프·러그 양상. 거래 5회 이상 토큰 700만여 개 중 유동성 $1,000 이상 유지는 약 9.7만 개 | 분류 기준은 보고서 정의 |
| Dune 자료(Cointelegraph 2025-01-11 보도) | 1,355만 지갑 중 실현 이익 $10,000 초과 약 0.41% | 실현 이익만 셈. 과소 추정 반론 있음 |
| Bitquery 조사(KuCoin 2026-10-25 보도) | 2025-10~2026-08 이익 $10만 이상 포지션 3,170건의 이익 중 74%는 따라 할 수 없는 거래(전송받은 토큰 매도 51%, 담합 의심 13%, 미분류 10%) | 따라 한 사람의 실제 성과는 재지 않음 |

해석: 자동화가 해결하는 것은 속도와 감시 시간이다. 대부분 토큰이 가치가 없어지는 시장에서 기대값이 양수라는 근거를 만들어 주지는 않는다. 수수료·우선순위 수수료·슬리피지·MEV가 작은 계좌에 더 크게 작용한다(추정, 실측 없음).

## 4. MoneyLab과의 대응

| 항목 | MoneyLab 현재 | 이 글과의 관계 |
|---|---|---|
| 대상 시장 | Upbit KRW-BTC 현물, 근거 기반 연구, 실거래 없음 | 글은 온체인 밈코인·해외 선물. 범위 밖 |
| 밈코인 실행 | SRC-002 `DEFER` | 같은 결론. 바꿀 근거 없음 |
| 외부 봇 코드 | SRC-001 외부 예제 코드를 검증 없이 거래소에 연결하는 것 `REJECT_CANDIDATE`, 24시간 자동 실행 `DEFER` | 게시물의 권유(받아서 켜기)가 바로 이 경우 |
| LLM 매매 판단 | SRC-001 권한 분리(분석과 결정론적 위험·실행 분리) `ADOPT_CANDIDATE`, SRC-005 고빈도 LLM `REJECT_CANDIDATE`, ML-CTX-020 `DEFER / REFERENCE_ONLY` | 6·8번은 LLM이 직접 전략·실행을 정함. 기존 원칙과 충돌 |
| 위험 목표 | MDD 20% 주 위험 기준 | 7번 마틴게일은 손실 방향으로 노출이 커짐. 맞지 않음 |
| 유료 데이터 | 쓰지 않음(사용자 2027-01-02, ML-CTX-025). 유료 서비스 일반에 대한 결정은 기록된 것이 없다 | 6번 모델 호출 유료(새로 쓰려면 사용자 결정), 5·8번 일부 API 키 필요(에이전트는 API 키를 쓰지 않는다, `CLAUDE.md`) |
| 실거래 준비 | 실거래 준비 트랙(설계 PR #124, PR A #125, PR B #126 미병합) | 아래 참고 항목만 비교 대상 |

참고만 할 만한 설계(채택 아님):
- passivbot: 실거래와 백테스트가 같은 Rust 주문 계획 코드를 쓴다. 백테스트·실거래 동등성(parity) 원칙의 외부 사례.
- PumpDesk: research → paper → live 단계, 선행 조건 9개가 모두 맞아야 live가 열리고, 사람이 만든 기록 안에서만 금액 상한을 두고 주문한다. 실거래 준비 트랙의 게이트 설계와 같은 방향의 외부 사례.
- 1번 Hunter의 성과 그림처럼 "거래 0건"도 그대로 보이는 자동 갱신 성과 기록은, 미달 결과도 공개한다는 MoneyLab 원칙과 같은 방향이다.

## 5. 반론과 한계

- 소수의 지갑은 밈코인 거래로 큰 이익을 낸다(3절). 그들이 자동화를 썼는지는 3절 조사로 알 수 없다. 3절 조사는 그 이익 상당 부분이 일반 사용자가 복제할 수 없는 경로임을 시사한다.
- 코드를 실행하지 않았으므로 각 봇의 실제 동작(손절 체결, 러그 검사 정확도)은 확인하지 않았다. README와 저장소 파일 목록, 성과 그림 1장만 근거다.
- 일부 README는 2026-10~12월 저장본을 읽었다. 이후 바뀌었을 수 있다.
- 2번 링크의 원래 저장소는 확인하지 못했다. 게시물 이미지 5장은 열지 않았다.
- 한국 거주자가 해외 거래소·온체인 도구를 쓸 때의 법·규제 문제는 검토하지 않았다.

## 출처(2027-01-02 열람)

- TGweb3 (@TGweb3333). 밈코인 자동매매 봇 8개 소개 게시물, 2027-01-02. https://x.com/TGweb3333/status/2139159236521460102
- https://github.com/mikegianfelice/Hunter (성과 그림: https://github.com/mikegianfelice/Hunter/blob/main/docs/performance_180d.png)
- https://github.com/nirholas/solana-se3 (404)
- https://github.com/BadmonLano/meme-sniper
- https://github.com/swcstudiospace/PumpDesk
- https://github.com/edkdev/defi-trading-mcp
- https://github.com/NoFxAiOS/nofx
- https://github.com/enarjord/passivbot
- https://github.com/romankurnovskii/etemaro
- Solidus Labs. The 2025 Rug Pull Report. https://www.soliduslabs.com/reports/solana-rug-pulls-pump-dumps-crypto-compliance
- Cointelegraph, 2025-01-11. https://cointelegraph.com/news/pump-fun-crypto-traders-majority-do-not-realize-profits-dune-data
- KuCoin News, 2026-10-25(Bitquery 조사 보도). https://www.kucoin.com/news/flash/bitquery-study-reveals-74-of-pump-fun-gains-cannot-be-replicated-by-copy-traders
- 저장소: `docs/research-intake/2026-11-06/reports/SRC-001_24_7_AGENTIC_TRADING.md`, `docs/research-intake/2026-11-06/reports/SRC-002_BAYESIAN_EVENT_MARKET_EXECUTION.md`, `docs/research-intake/2026-11-06/reports/SRC-005_AI_COSTS_AND_ALPHA.md`, `docs/context/ML-CTX-020.md`
