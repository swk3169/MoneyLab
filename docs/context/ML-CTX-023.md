AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2027-01-01
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / LITERATURE_INDEX
SOURCE_REFERENCE: 공개 X 게시물(zostaff, 2026-12-31 15:54 UTC 게시, 2027-01-01 열람), 게시물이 링크한 논문 목록 페이지(quantleak.zip/papers, 웹 조회 도구의 저장본 2026-12-31 19:30 UTC), NBER w24877 원문, Cederburg 외(2020) 저자 원고, 저장소 내부 문서(main 4d7a7b8)

# ML-CTX-023 — 외부 글 검토: "2027년에 읽을 퀀트 논문 200편" 목록

> 연구 참고 자료다. 사용자가 2027-01-01에 "논문"으로 공유한 공개 X 게시물과 그 게시물이 링크한 논문 목록 페이지를 읽고, MoneyLab 후보와 관련된 논문 두 편을 원문으로 대조해 저장소의 기존 문서와 비교한 메모다. Work Order, 승인, 사전등록, knowledge record, 거래 허가를 만들거나 대체하지 않는다. 가격·수익률 데이터를 받거나 분석하지 않았다. 게시물과 목록은 로그인 없이 읽기만 했고, 파일을 내려받지 않았다.

## 1. 검토 결론

- 게시물은 논문 한 편이 아니라 퀀트 금융 고전·주요 논문 200편의 **링크 목록**(quantleak.zip/papers) 홍보다. 각 항목은 arXiv·NBER·DOI·SSRN 등 외부 원문으로 연결되며, 목록 자체에는 새 방법·데이터·성과가 없다. 따라서 "논문의 근거 수준"을 검증할 대상이 없고, 대신 목록의 신뢰도와 MoneyLab 관련 항목을 검토했다.
- 목록은 대체로 표준적이다(Markowitz, Fama-French, Jegadeesh-Titman, Moskowitz-Ooi-Pedersen, Bailey-López de Prado, Avellaneda-Stoikov 등). 항목마다 "정의일 뿐 검증된 우위가 아니다", "켜 둘 봇이 아니다" 같은 주의 문구가 달려 있다. 다만 큐레이터 신원과 이력은 확인되지 않았고, 사이트는 광고 슬롯을 판매한다.
- MoneyLab에 가장 가까운 주제(다중검정·과적합: DSR, PBO, White, Harvey-Liu-Zhu, Hansen SPA; 낙폭 제어: Grossman-Zhou)는 이미 `docs/research_bt4_01_evidence_review.md`와 LT-FWD-02 사전등록에 반영돼 있다.
- 새로 기록할 가치는 세 가지다(5·6절). (1) 목록의 "변동성 관리 포트폴리오"(Moreira-Muir) 항목에 대한 실시간 반대 증거(Cederburg 외 2020), (2) BTC 시계열 모멘텀 근거(Liu-Tsyvinski)의 표본 시기·비용 한계, (3) 거래량 기반 특징을 쓰기 전 확인할 거래소 거래량 부풀림 문제(Cong 외).
- 판단: `REFERENCE_ONLY`. 새 연구나 사전등록 변경을 시작할 근거는 없다. LT-FWD-01·LT-FWD-02 판정 전에는 비교 실험도 시작하지 않는다.

## 2. 게시물과 목록의 주장 요약(미검증)

| 항목 | 주장 | 확인 범위 |
|---|---|---|
| 게시물 | "The 200 quant papers you should read in 2027, FREE" + 목록 링크, 전자책 표지·목차 이미지 | 게시물 본문과 이미지 확인. 이미지의 "읽는 순서대로" 전자책 파일은 목록 페이지에서 찾지 못했다 |
| 규모 | "Every free quant paper on the internet (200)" | 과장이다. 인터넷의 공개 퀀트 논문 전부가 아니라 고른 200편이다. 이 메모는 1~184번 항목을 확인했고 185번은 잘렸으며 186~200번은 보지 못했다 |
| 무료 | 무료, 가입·결제 요구 없음 | 저장본에서 가입 양식, 결제, 지갑 연결은 보이지 않았다. 원문 PDF를 직접 올려두지 않고 외부 원문에 연결한다 |
| 큐레이터 | 작성자 소개: "phd holder / ex-quant researcher / HFT system", 연락은 Telegram | 확인 못 함. 웹 검색으로 사이트·작성자에 대한 독립 정보를 찾지 못했다. 작성자 소개에 암호화폐 주소로 보이는 문자열이 있다 |
| 방문자 | "Reach 2,000,000+ visitors", "5ML users" | 출처 없음. 광고 판매 문구다 |
| 분류 | Classics, Factors, Stat arb, Microstructure, Portfolio, Risk, Machine learning | 확인. 확인한 184개 중 암호화폐 관련은 10개이며 그중 4개는 DeFi(Uniswap·AMM)라 KRW-BTC 현물과 거리가 있다 |

서지 대조: 직접 연 항목(NBER w24877 Liu-Tsyvinski, w25882 Liu-Tsyvinski-Wu)은 목록 표기와 일치했다. 나머지 항목의 서지 정확성은 전수 확인하지 않았다.

## 3. 목록의 신뢰도와 한계

1. **편향된 선택:** 대부분 주식 횡단면·옵션 가격결정·고빈도 미시구조 문헌이다. MoneyLab의 조건(단일 자산, 현물 long/cash, 일 1회 이하 판단, ₩1M, 수수료 25bp 가정)에 직접 맞는 문헌은 적다. 이 점은 `SRC-006`(151 Trading Strategies)에서 이미 내린 결론과 같다: 전략 목록 부족이 문제가 아니라 사전등록한 가설이 비용을 넘는지가 문제다.
2. **반대 증거가 고르게 들어 있지 않다:** 재현·출판 후 감소 문헌(McLean-Pontiff, Hou-Xue-Zhang, Jensen-Kelly-Pedersen, Harvey-Liu-Zhu)은 들어 있지만, "변동성 관리 포트폴리오" 항목의 직접 반론(Cederburg 외 2020)은 확인한 1~184번 항목에 없다.
3. **MoneyLab이 실제로 쓰는 문헌이 확인한 범위에 없다:** LT-FWD-01이 인용한 Faber(이동평균 추세)와 Detzel 외(2021, Financial Management), LT-FWD-02가 인용한 Grossman-Zhou(1993)·Black-Perold(1992, CPPI)는 확인한 1~184번 항목에 없다.
4. **목록은 근거가 아니다:** 목록에 실렸다는 사실, 게시물의 북마크·조회 수는 어떤 논문의 타당성도 보여주지 않는다. 인용할 때는 반드시 원문을 연다.

## 4. 저장소의 기존 문서와의 대응(main 4d7a7b8 기준)

| 목록 항목(번호는 페이지 순서) | 저장소에 있는 것 | 근거 문서 | 이 메모에서 새로 더하는 것 |
|---|---|---|---|
| Deflated Sharpe(49), PBO(50), White Reality Check(131), Harvey-Liu-Zhu(41) | 원문 대조와 MoneyLab 적용 범위(Hansen SPA 포함). 단 White Reality Check(S08)는 원문 텍스트를 추출하지 못해 `UNVERIFIED_CANDIDATE`이고, 그 서술은 S05·S06이 전하는 2차 서술이다 | `docs/research_bt4_01_evidence_review.md` S03~S08, `docs/bt4_design_01.md` | 없음 |
| López de Prado, ML 펀드 실패 이유(132) | 백테스트 회의 점검표 | `docs/context/ML-CTX-019.md` | 없음 |
| 전략·알파 공식 목록(101 Alphas(2) 등) | 전략 목록은 비권위 색인, 대량 백테스트 금지 | `docs/research-intake/2026-11-06/reports/SRC-006_151_TRADING_STRATEGIES.md`, `ML-CTX-010` | 없음(같은 결론) |
| 시계열 모멘텀·추세 추종(30, 32, 33), 암호화폐 위험·수익(90, 91) | v0.6 초안 M20·M60·M120, ECON-SCREEN-03, VT-M60 판정, LT-FWD-01 후보 A(TF-SMA200-M) | `docs/research_v06_preregistration_draft.md`, `docs/research_lowturn_preregistration.md` | BTC 모멘텀 근거의 표본 시기·비용 한계(5.1절) |
| 변동성 관리(45), 모멘텀 변동성 조절(76) | VT-M60(σ\* 20%) NOT_MET, LT-FWD-01 후보 B(FV-VC60) | `docs/research_vt_m60_result.md` | 실시간 반대 증거(5.2절) |
| 거래소 간 가격 차이(92 Makarov-Schoar) | 김치 프리미엄은 백로그, KRW 가격 분리 주의 | `docs/research_lowturn_preregistration.md` 백로그, `ML-CTX-017` | 없음 |
| 암호화폐 거래량 부풀림(175 Cong 외) | 없음 | — | 거래량 특징 도입 전 점검 후보(6절 3번) |
| 고빈도 시장조성·집행(53~57, 94~112, 141~153) | v0.4 미시구조 연구 비용 후 기각 | 저장소 지도(v0.4 REJECT) | 없음. ₩1M·일 단위 판단에는 해당하지 않는다 |

## 5. MoneyLab 후보와 관련된 두 논문의 원문 확인

### 5.1 Liu & Tsyvinski, "Risks and Returns of Cryptocurrency"(RFS 34(6), 2021; NBER w24877)

| 항목 | 원문 내용 | MoneyLab 관점의 한계 |
|---|---|---|
| 표본 | CoinDesk 가격, BTC 2011-01-01~2018-05-31(일·주·월) | 판정 구간(2024~)과 거래소(Upbit KRW)가 다르다. 표본 끝(2018-05-31)에서 8년 넘게 지났다 |
| 결과 | 이번 주 수익률이 1~4주 뒤 수익률을 유의하게 예측. 1주 기준 상위 5분위 주평균 11.22%(Sharpe 0.45), 하위 2.60% | 2011~2013년 초기 고변동 구간이 크게 기여했을 수 있다(추정, 원문 미분해) |
| 표본 외 | 처음 2년으로 분위 경계를 정하고 이후를 표본 외로 본 분석 하나 | 나머지는 표본 내. 사전등록·시도 수 보고 없음 |
| 비용 | 확인한 범위에서 거래비용 가정 서술을 찾지 못했다 | 주 단위 신호의 회전율로는 비용 후 결과를 알 수 없다 |

해석: BTC 시계열 모멘텀이 "있었다"는 학술 근거로는 쓸 수 있지만, Upbit KRW-BTC에서 비용 후 우위의 사전 근거로 쓰면 안 된다. 출판 뒤 이상 수익이 줄어든다는 McLean-Pontiff(목록 82번, 이 메모에서 원문 미확인)의 결과도 같은 방향의 주의다. VT-M60(M60 신호 + 변동성 목표)이 2024-04~2026-10 판정 구간에서 비용 후 −0.54%/년으로 NOT_MET이었다는 저장소 결과와 모순되지 않는다.

### 5.2 Cederburg, O'Doherty, Wang, Yan, "On the performance of volatility-managed portfolios"(JFE 138(1), 2020)

| 항목 | 원문 내용 | MoneyLab 관점 |
|---|---|---|
| 표본 | 미국 주식 전략 103개(요인 9개 + 이상현상 94개), 데이터 끝 2016-12 | 주식이다. BTC에 바로 옮길 수 없다 |
| 직접 비교 | 변동성 관리판의 Sharpe가 높은 경우 53개, 낮은 경우 50개. 동일 성과 이항검정 p = 0.84 | "변동성 조절이 대체로 낫다"는 일반화는 성립하지 않는다 |
| Moreira-Muir식 회귀 | 표본 내 알파 양수 77개(유의 23개) | 사후 최적 결합 비중(전 표본 정보)에서 나온 이득이라고 저자는 본다 |
| 실시간 결합 | 과거 자료만으로 매달 비중을 다시 추정하면 원 전략보다 Sharpe가 높은 경우 45/103, CER이 높은 경우 31/103. 실시간판은 사후 최적판보다 103개 중 102개(Sharpe)에서 낮다 | 사후 결합 비중은 미래 정보 누설이다. MoneyLab 연구는 이미 실시간 규칙만 판정한다 |
| 예외 | 모멘텀 전략 9개는 모두 변동성 관리판이 나았다(5개 유의) | 주식 횡단면 롱숏 모멘텀의 급락(목록 75·76번)을 줄이는 효과다. long/cash 단일 자산 모멘텀과는 구조가 다르다 |
| 비용 | 확인한 범위에서 거래비용을 정량화하지 않았다. 필요 레버리지 99분위수가 400%를 넘는다 | VT-M60의 실패 원인(회전율 연 11.6배, 비용 연 3.85%)과 같은 축이다 |

해석: 변동성 조절의 이득은 표본 내 회귀에서 크게 보이고 실시간으로는 체계적으로 나타나지 않았다. MoneyLab은 레버리지를 쓰지 않고(비중 상한) 비용을 1회 차감하므로 결과 수치를 비교할 수는 없지만, "변동성 조절 = 개선"을 사전 가정으로 두지 않는 근거가 된다.

## 6. 기록해 둘 후보(채택되지 않음)

1. **변동성 조절 재시도 시 배경 기록:** VT-M60-02 같은 변동성 조절 연구를 제안한다면 사전등록 배경에 Cederburg 외(2020)의 실시간 결과와 VT-M60 NOT_MET을 함께 적고, 사후 최적 결합 비중이나 전 표본 변동성 추정치를 쓰지 않는다는 점을 명시한다. 새 연구는 사용자 결정이며 누적 시도 수에 더한다.
2. **모멘텀 문헌 인용 범위:** BTC 시계열 모멘텀 문헌(Liu-Tsyvinski)은 "과거 표본에서 관찰됨"으로만 인용하고 표본 시기·비용 미반영을 함께 적는다. LT-FWD 판정의 사전 기대치나 통과 기준 근거로 쓰지 않는다.
3. **거래량 품질 점검(DEFER):** 거래량·체결 흐름을 특징으로 쓰는 연구를 다시 제안할 때는 Cong 외(목록 175번, 이 메모에서 원문 미확인)가 다룬 거래량 부풀림 가능성을 먼저 점검 항목에 넣는다. Upbit에 해당하는지는 확인하지 않았다.
4. **목록 활용:** 이 목록은 비권위 문헌 색인으로만 둔다. 저장소에 목록 사본이나 링크 묶음을 넣지 않는다(큐레이터 미확인, 광고 사이트).

## 7. 반론과 한계

- 목록의 대부분이 MoneyLab과 거리가 멀다는 판단은 현재 범위(단일 KRW-BTC 현물, 저회전) 기준이다. 범위가 넓어지면(다자산, 파생, 시장조성) 관련 항목이 늘어난다.
- Cederburg 외(2020)는 주식 표본이며, BTC처럼 변동성 군집이 강한 자산에서는 결과가 다를 수 있다. 반대로 BTC에서 변동성 조절이 낫다는 독립 증거도 이 메모에서 확인하지 않았다.
- Liu-Tsyvinski의 표본 외 분석(원문 Table 17)은 수치를 직접 확인하지 않았다. 원문 PDF 일부(뒷부분 약 14%)는 읽지 않았다.
- 목록 페이지는 웹 조회 도구의 저장본(2026-12-31 19:30 UTC)으로 읽었다. 186~200번 항목과 이후 변경은 확인하지 않았다. 이 환경의 직접 접속은 사이트 접근 제한으로 막혔다.
- DDC-20 사전등록이 "(미확인)"으로 둔 Grossman & Zhou(1993) 서지(Mathematical Finance 3(3), 241–276)는 RePEc/IDEAS 서지 기록과 일치했다. 원문은 이 메모에서도 열지 않았다. 동결 문서이므로 고치지 않는다.

## 출처(2027-01-01 열람)

- zostaff. "The 200 quant papers you should read in 2027, FREE" X 게시물, 2026-12-31. https://x.com/zostaff/status/2138665116484989394
- quantleak.zip. Papers 페이지(웹 조회 도구 저장본, 2026-12-31 19:30 UTC). https://quantleak.zip/papers
- Liu, Y., & Tsyvinski, A. "Risks and Returns of Cryptocurrency." Review of Financial Studies 34(6), 2689–2727 (2021). NBER Working Paper w24877. https://www.nber.org/papers/w24877
- Cederburg, S., O'Doherty, M. S., Wang, F., & Yan, X. S. "On the performance of volatility-managed portfolios." Journal of Financial Economics 138(1), 95–117 (2020). 저자 원고: https://www.lehigh.edu/~xuy219/research/COWY.pdf
- Grossman, S. J., & Zhou, Z. "Optimal Investment Strategies for Controlling Drawdowns." Mathematical Finance 3(3), 241–276 (1993). 서지 기록: https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html
