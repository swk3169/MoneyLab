AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2026-12-30
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: USER_IDEA / RESEARCH_HYPOTHESIS / EXTERNAL_CLAIM
SOURCE_REFERENCE: 사용자 아이디어(2026-12-30 대화), 공개 논문·데이터 업체 문서·블로그(2026-12-30 열람), 저장소 내부 문서(main 7de7002)

# ML-CTX-017 — 고래 지갑 아이디어의 후속: 거래소 BTC 흐름 합계를 위험 관리 신호로 쓰는 연구 후보

> 연구 참고 자료다. IDEA-WALLET-001의 후속 검토이며, Work Order, 승인, 사전등록, knowledge record, 거래 허가를 만들거나 대체하지 않는다. 이 문서를 쓰는 동안 가격·수익률 데이터를 받거나 분석하지 않았고, 외부 서비스에 가입·설치·연결하지 않았다. 특정 지갑 주소와 추천인 링크는 싣지 않는다.

## 1. 검토 결론

연구 후보로 둘 가치는 있지만 기대할 수 있는 우위는 작다.

- 특정 지갑을 따라 사는 형태(후보 A)는 Upbit KRW-BTC 연구에서 보류한다. IDEA-WALLET-001 4절의 실패 요인(사후선택, 복사 지연, 미실현 손익, 시장 불일치)이 그대로 남는다.
- 거래소로 들어가고 나오는 BTC 흐름의 하루 합계(후보 B)를 위험 관리 신호로 쓰는 형태를 다음 forward-only 연구 후보로 둔다. 공개 연구에서 거래소 흐름은 가격 방향보다 변동성과 더 일관되게 연결되었으므로, "오를 날을 고른다"가 아니라 "위험한 날 비중을 줄인다"로 설계한다.
- 가장 큰 장벽은 데이터다. 키·계정 없이 받을 수 있고 과거 값이 나중에 고쳐지지 않는(시점 고정, PIT) 일별 BTC 거래소 흐름 출처를 이번 검토에서 확인하지 못했다.
- 다음 단계는 가격 분석이 아니라 데이터 출처와 이용 조건 확인이다. 사전등록은 그 뒤에 쓴다.

## 2. 출발점: 사용자 아이디어와 기존 문서

사용자 아이디어(2026-12-30): 수익 거래를 잘하는 고래의 지갑을 알 수 있다면 매매 패턴을 알아내 따라 수익을 낼 수 있다.

| 자료 | 위치 | 관계 |
|---|---|---|
| IDEA-WALLET-001 | `docs/research-intake/2026-11-06/WALLET_INTELLIGENCE_IDEA.md` | 같은 아이디어의 원 기록. 실패 요인, 최소 실험, 중단 조건. 이 문서는 그 파일을 고치지 않는다(같은 폴더의 `PACKAGE_SHA256.txt`가 파일 해시를 고정) |
| ML-CTX-010 §2 | `docs/context/ML-CTX-010.md` | 온체인 Wallet Intelligence 연구 가설. 지갑 주소를 공개 저장소에 쓰지 않는다 |
| ML-CTX-009 | `docs/context/ML-CTX-009.md` | Wallet Intelligence Agent는 키·지갑 연결·대리주문 없이, MVP의 필수 블로커가 아님 |
| ML-CTX-016 §7 | `docs/context/ML-CTX-016.md`(추가 진행 중) | 지갑 읽기 X 게시물과 IDEA-WALLET-001의 관계 |
| LT-FWD-01·02 사전등록 | `docs/research_lowturn_preregistration.md`, `docs/research_lowturn_ddc20_preregistration.md` | 비용 모형(편도 25bp, 민감도 5·15bp), 비교 기준, 판정 형식의 참고 |

## 3. 가설의 두 형태

| 구분 | 후보 A: 특정 지갑 따라 하기 | 후보 B: 거래소 흐름 합계 신호 |
|---|---|---|
| 보는 것 | 과거 수익이 좋았던 개별 주소의 거래 | 모든 주소에서 거래소로 들어가고 나오는 BTC의 하루 합계 |
| 가정 | 그 지갑의 판단이 앞으로도 맞는다 | 거래소로 들어오는 큰 물량은 매도 가능 물량, 빠져나가는 물량은 장기 보관 신호다 |
| 주된 실패 요인 | 사후 선택, 복사 지연, 미실현 손익, 여러 주소·거래소 계정 | 주소 라벨 오류와 소급 수정, 거래소 내부 이체 |
| KRW-BTC와의 연결 | 약하다. 성과가 눈에 띄는 지갑은 주로 다른 체인의 알트코인·DEX 거래 | 직접적이다. BTC 자체의 수급 지표다 |
| 저장소 기록 | 지갑 주소를 다뤄야 한다(금지) | 주소 없이 합계 시계열만 쓴다 |
| 판단 주기 | 거래마다 | 하루 한 번, 기존 LT-FWD 틀과 같다 |

후보 B가 맞는 이유: MoneyLab의 시장은 Upbit KRW-BTC 현물 long/cash다. 개별 지갑 추종은 다른 시장의 거래를 옮겨 오는 일이라 IDEA-WALLET-001 4절 8항의 시장 불일치가 남는다. BTC의 큰 지갑은 대부분 거래소·수탁사·장기 보관 주소라 "매매"로 읽을 거래가 적다(추정, 출처로 확인하지 않음). 하루 한 번 판단하는 저회전 규칙과 맞아 비용 가정에서도 회전율을 낮게 묶을 수 있다.

## 4. 반증 가능한 가설(사전등록 전 문장, 숫자 미정)

- H1(위험): 판단 시점에 이미 공개된 거래소 순유입 신호로 BTC 비중을 낮추는 규칙은, 같은 평균 비중으로 그냥 들고 있는 것보다 일별 MDD가 작다.
- H2(비용 후 수익): 그 규칙의 비용 후 연환산 순 로그수익률은 0보다 크고, 같은 평균 비중 보유보다 정해 둔 폭 이상 뒤지지 않는다.
- H3(신호의 몫): 같은 횟수만큼 비중을 바꾸되 날짜를 무작위로 고른 대조 규칙보다 H1의 개선 폭이 크다.
- 귀무가설: 거래소 순유입 신호는 다음 판단 구간의 위험과 수익에 대해, 판단 시점에 쓸 수 있는 다른 정보 이상의 정보를 주지 않는다.

판정은 동결 뒤 생기는 데이터로만 한다. 과거 가격과 흐름을 맞춰 보는 분석은 사전등록 동결 전에 하지 않는다(`CLAUDE.md`).

## 5. 공개 연구 근거

따라 하기에 대한 근거는 대체로 부정적이고, 거래소 흐름은 방향보다 변동성 예측에서 더 일관된 결과가 나왔다. 어느 자료도 KRW-BTC에서 비용 후 수익을 보여 주지 않는다.

| 자료(발표 시점) | 대상 | 확인한 내용 | 한계 |
|---|---|---|---|
| [Jia·Sun, Beyond Profit Rankings](https://arxiv.org/abs/2610.34754) (arXiv, 2026-10-27) | Polymarket 지갑 | 과거 수익 순위가 높은 지갑도 행동이 제각각이고, 관측된 성과를 복제 수익으로 바꾸기 어렵다고 결론 | 초록 수준만 확인. 예측시장 |
| [Joseph 외, When Influence Misleads](https://www.arxiv.org/pdf/2507.01817) (arXiv, 2025-07-03) | eToro 2013년, 16만여 명(주로 외환) | 과거 성과가 미래 성과를 예측하지 못함. 따라 하는 계좌 평균 약 −10.98bp, 따라 하지 않는 계좌 약 +1.15bp | 오래된 외환 자료. 위험·수수료 미분석 |
| [Apesteguia 외, Copy Trading](https://bse.eu/research/publications/copy-trading) (Management Science 66(12), 2020) | 실험 시장 | 남의 성과를 보여 주면 위험 감수가 늘고, 직접 복사하면 더 늘어 과도한 위험 감수로 이어짐 | 실험실 자료 |
| [Chi·Chu·Hao, On-Chain Flows](https://arxiv.org/pdf/2411.06327) (arXiv 2411.06327, 2025-06 판) | BTC·ETH 거래소 순유입, 2017-12~2023-01, 1~6시간 | BTC 순유입은 4시간 수익률에만 5% 수준에서 유의, 부호는 양(+). 1·2·3·6시간은 유의하지 않음. 변동성과는 음(−)의 관계 | R²가 0에 가까움. 표본외 결과를 표로 보이지 않음. BTC 비용 후 백테스트 없음 |
| [Herremans·Low, Whale transactions](https://ar5iv.labs.arxiv.org/html/2211.08281) (arXiv 2211.08281, Expert Systems with Applications) | Whale Alert 게시물·CryptoQuant 지표, 2016-01~2021-09 일별 | 고래의 거래소 순흐름 절댓값과 일별 변동성의 상관 0.47. 변동성 급등 분류에서 기존 모형보다 나음 | 목표가 변동성. 가격 방향 예측은 보이지 않음 |
| [CryptoQuant, Exchange Netflow](https://cryptoquant.com/blog/6afe506827da9460d2ae9545-Exchange-Netflow-When-Bitcoin-Inflows-Actually-Matter) (블로그, 2026-11 자료 기준) | BTC 일별 순유입 급증 41회, 2020-01 이후 | 급증 뒤 30일 동안 다른 날보다 더 자주 하락하지 않음. 세부 조건별로 결과가 갈렸다고 보고 | 업체 홍보 글. 세부 집단이 12~18건 |
| [Glassnode, Exchange Metrics](https://research.glassnode.com/exchange-metrics/) (2021-04-22) | 거래소 지표 전반 | 거래소 라벨은 계속 추가·재배정되어 과거 값이 바뀐다. 중장기 추세에는 쓸 만하지만 하루 단위 판단에는 약하다 | 업체 설명 글 |

설계에 주는 함의: 방향 예측은 부호부터 자료마다 엇갈리므로 "유입이 크면 판다"를 전제로 두지 않는다. 변동성과의 관계가 더 일관되므로 비중 축소형 위험 관리 규칙이 가장 덜 무리한 형태다.

사후확신 기록: 이 검토 중 CryptoQuant 글의 급증 사례별 30일 수익률 분포(세부 조건 포함)를 읽었다. 이 후보의 사전등록은 이 노출을 사후확신 절에 적어야 한다(LT-FWD-02 사전등록 2절과 같은 방식). 그 밖의 BTC 가격·수익률은 열람하거나 계산하지 않았다.

## 6. 데이터 출처(2026-12-30 업체 문서 기준)

| 출처 | 키·계정 | 거래소 흐름 해상도·이력 | 과거 값 수정 | 이용 조건 |
|---|---|---|---|---|
| [Coin Metrics Community](https://kb.talostrading.com/coinmetrics/packages/coin-metrics-community-data) (현재 Talos가 제공) | 키 불필요, IP당 6초 10회 | 흐름 지표는 [일별](https://docs.coinmetrics.io/network-data/network-data-overview/exchange/net-flows), 약 40개 거래소. 무료 범위에 BTC 흐름이 들어 있는지는 확인 못 함(검토 환경에서 API 접속이 막힘) | 일반 지표는 라벨 갱신 때 다시 계산될 수 있음(ETH 사례, 7절). PIT 지표는 별도 | CC BY-NC 4.0(비상업) |
| [Glassnode](https://docs.glassnode.com/general-info/faq) | 무료 계정은 웹 화면, 기본 지표만 24시간 해상도. 전체 API는 Professional | 유료 등급에 따라 1시간~10분 | 과거 잔고가 바뀔 수 있다고 [명시](https://docs.glassnode.com/further-information/exchange-data-transparency-notice). PIT 지표 제공 | 유료 약관 |
| [CryptoQuant](https://docs.cryptoquant.com/guides/plans-and-limits) | 모든 요금제가 키 필요 | 온체인 흐름은 Professional부터 일별·1년, Premium이 시간별·전체 이력 | 2025-11 Coinbase 이전 때 잔고 왜곡을 스스로 경고 | Professional까지 개인용, Premium 상업용 |
| [Whale Alert](https://developer.whale-alert.io/pricing.html) | 무료 없음 | 알림 월 29.95달러, REST 월 699달러(30일 이력), 과거 자료 1년치 1,990달러 | 개별 거래 알림 | 알림 요금제는 개인용 |
| 원시 블록 데이터 직접 처리(자체 노드, [BigQuery 공개 데이터](https://cloud.google.com/blog/topics/public-datasets/bitcoin-in-bigquery-blockchain-analytics-on-public-data)) | 노드는 계정 불필요, BigQuery는 Google 계정 필요 | 거래 자체는 전부 있음 | 블록 기록은 바뀌지 않음 | 거래소 주소 라벨을 스스로 만들어야 한다 |

데이터 비용도 시스템 순손익에 들어간다(IDEA-WALLET-001 5절). 원금 100만 원 규모에서는 월 수만 원 이상의 유료 데이터가 기대 우위를 넘어서기 쉽다. 무료·키 없는 PIT 출처를 찾지 못하면, 판단 시점마다 무료 지표 값을 직접 저장하고 해시 백업하는 방식(`docs/lt_fwd_hash_backup.md`와 같은 원리)으로 스스로 시점 고정 기록을 만드는 방안이 남는다. 이것은 새 데이터 수집이므로 사용자 결정이 필요하다.

## 7. 주요 편향과 위험

| 위험 | 내용 | 대응 |
|---|---|---|
| 사후 선택·생존자 편향 | 지금 잘한 지갑을 골라 과거를 보면 미래가 섞인다(후보 A의 핵심 문제) | 후보 B는 지갑을 고르지 않는다 |
| 라벨 소급 수정(룩어헤드) | Coin Metrics가 2026-10 무렵 ETH 흐름 지표를 최신 라벨로 처음부터 [다시 계산](https://coinstats.app/news/cbbc22a9fb3fba41e015af2627359974b683f9f8200d306d94312d3b7c077e9f_Ethereum-ExchangeFlow-History-Was-Rewritten--Heres-Why-Backtests-Can-Be-Wrong)했다. Glassnode도 과거 잔고가 바뀐다고 명시 | PIT 지표만 쓰거나, 판단 시점의 값을 스스로 저장·해시 백업 |
| 거래소 내부 이체 | 2025-11-22 Coinbase가 자기 지갑 사이로 약 80만 BTC를 [옮겼고](https://cryptoslate.com/no-800k-btc-didnt-hit-the-market-how-exchange-utxo-housekeeping-fooled-traders/), 라벨 없는 알림은 이를 대량 매도로 읽었다 | 순흐름(유입−유출)만 쓰고, 극단값 처리 규칙을 사전등록에서 고정 |
| 커버리지 변화 | 거래소 추가, 현물 ETF·수탁사로의 이동으로 같은 지표의 의미가 바뀔 수 있다(추정) | 출처·지표 버전을 기록하고, 버전이 바뀌면 판정에서 표시 |
| 시차와 시간대 | 업체 일별 값은 UTC 하루가 끝난 뒤 나오고, MoneyLab의 판단은 KST 기준 | "판단 시각에 이미 받은 값"만 쓰고, 실제 공개 지연을 매일 기록 |
| 시장 분리 | 글로벌 거래소 흐름이 KRW 가격(김치 프리미엄 포함)에 같은 시각·크기로 전달된다는 보장이 없다(추정) | Upbit·국내 거래소를 따로 다루는 출처가 있는지 확인 |
| 표본과 검정력 | CryptoQuant 기준 순유입 급증은 2020-01 이후 41회, 연 6회 안팎이다. 1년 forward로는 급증 규칙을 판정할 수 없다 | 급증 이벤트가 아닌 연속 신호로 비중을 조절하고, 유의성을 주장하지 않는 실무 관문으로 둔다 |
| 다중검정 | 지표, 창 길이, 기준선을 여러 개 바꿔 보면 우연히 좋은 것이 나온다 | 후보 하나, 값 하나로 사전등록 |
| 비용 | 판정 수수료 편도 25bp(민감도 5·15bp)와 슬리피지 가정은 LT-FWD-01과 같다. 비중 변경이 잦으면 우위가 사라진다 | 비중 변경 폭에 밴드를 두고 회전율을 판정 항목에 넣는다 |
| 데이터 이용 조건 | CC BY-NC는 비상업 조건이다. 수익 목적 매매 시스템에 쓰는 것이 허용되는지 불분명 | 실거래 전에 이용 조건을 따로 확인. 원자료는 공개 저장소에 올리지 않음 |
| 업체 단일 의존 | 지표 정의·주소 기준은 업체 내부 방식이고 말없이 바뀔 수 있다 | 데이터 결측·정의 변경 때의 규칙(기본 비중 유지 등)을 미리 정함 |

## 8. 사전등록 스케치(동결 대상 아님, 숫자 미정)

형식은 LT-FWD-02 사전등록을 따른다.

1. 연구 ID와 지위: 새 study ID, 보호 파일 이름 규칙, 동결은 운영 규칙 v3 게이트 merge.
2. 데이터 출처: 업체, 지표 이름, PIT 여부, 버전, 이용 조건. PIT가 아니면 판단 시점 값을 직접 저장하고 해시 백업하는 절차.
3. 신호 정의: 순유입의 집계 창, 과거 값만으로 하는 정규화 방식, 극단값 처리, 내부 이체로 보이는 날의 처리.
4. 판단 시각과 정렬: KST 판단 시각, 그 시각에 이미 받은 데이터의 기준일, 공개 지연 기록 방법.
5. 비중 규칙: long/cash 범위 안에서 기본 비중과 축소 비중, 변경 밴드, 최소 주문.
6. 비용 모형: LT-FWD-01의 수수료 25bp(민감도 5·15bp), κ, ι, 체결 방식을 어디까지 이어받는지.
7. 비교 기준: 전량 보유, 현금, 같은 평균 비중 보유(B5 형식), 같은 횟수로 날짜만 무작위인 대조 규칙. 다른 study의 후보는 비교 기준으로 쓰지 않는다.
8. 판정 기준: H1~H3 각각의 통과 조건, 일별 MDD 20% 한도, 손익분기 수수료 조건. 모두 동결 전에 숫자로 정한다.
9. 결측과 정의 변경: 데이터가 오지 않은 날, 업체가 정의를 바꾼 날의 규칙.
10. 기간과 검정력: forward 기간, 그 기간으로 주장할 수 있는 것과 없는 것.
11. 사후확신 기록: 사전등록 전에 본 자료(5절의 CryptoQuant 사례 분포 포함)와 보지 않은 것.
12. 범위 밖: 실주문, API 키, 지갑 연결, 특정 지갑 주소, 동결 전 가격 분석.

## 9. 기대 우위와 반론

솔직한 판단은 "수익을 크게 늘릴 전략"이 아니라 "낙폭을 조금 줄일지도 모르는 보조 신호"다. 연 +100% 목표에 직접 기여할 거라고 볼 근거는 없다.

반론(안 될 이유):

- 거래소 흐름은 여러 업체가 실시간으로 파는 널리 알려진 지표다. 누구나 보는 정보에 남은 우위는 작거나 이미 가격에 반영됐을 수 있다.
- 방향 근거는 약하고 엇갈린다. Chi 외는 4시간에서 양(+)의 관계를, CryptoQuant는 "급증 뒤 더 내리지 않음"을 보고했다. "유입 = 매도 압력"은 상식이지 입증된 사실이 아니다.
- 현물 ETF와 수탁 구조가 커지면서 거래소 흐름이 실제 매도 의도를 덜 대표할 수 있다(추정).
- 유료 데이터를 쓰면 100만 원 규모에서는 비용이 우위보다 클 가능성이 높다.
- 1년 forward로는 통계적 유의성을 말할 수 없다.

그래도 해볼 이유:

- 변동성과의 관계는 자료들이 비교적 일관되게 보고했고, MoneyLab의 1차 위험 지표는 MDD 20%다.
- 가격에서 만든 신호(추세·변동성·낙폭)와 출처가 다른 정보다.
- 하루 한 번 판단·저회전이라 기존 LT-FWD 기록기, 해시 백업, 대시보드 틀을 거의 그대로 재사용할 수 있다.

판단을 바꿀 조건: 무료·키 없는 PIT 일별 흐름을 이용 조건에 맞게 쓸 수 있으면 우선순위를 올린다. 찾지 못하고 직접 저장 방식도 막히면 보류한다. 후보 A는 별도 시장(DEX 등) 연구를 열기 전까지 보류한다.

## 10. 한계

- 논문 일부는 초록 또는 웹 요약 수준으로만 확인했다. 수치는 각 출처가 보고한 값이며 다시 계산하지 않았다.
- Coin Metrics 무료 범위의 BTC 흐름 포함 여부, Upbit 등 국내 거래소 흐름을 다루는 출처의 유무는 확인하지 못했다.
- 업체 요금·등급·이용 조건은 2026-12-30 열람 기준이며 바뀔 수 있다.
- 이 문서는 어떤 데이터 수집, 사전등록, 실행도 승인하지 않는다. 데이터 출처 확인·수집은 사용자가 따로 정한다. 운영 규칙 v3(`CLAUDE.md`)에서는 Work Order를 쓰지 않지만, 새 데이터 수집 시작은 여전히 사용자에게 직접 묻고 승인을 받는다.

## 출처(2026-12-30 열람)

- Jia, H. & Sun, S. "Beyond Profit Rankings: Identifying, Understanding, and Evaluating Smart Money in Prediction Markets." arXiv:2610.34754, 2026-10-27. https://arxiv.org/abs/2610.34754
- Joseph, B., Riedl, C., Pentland, A. & Moro, E. "When Influence Misleads: Informational and Strategic Limits of Social Learning in Trading Networks." arXiv:2507.01817v2, 2025-07-03. https://www.arxiv.org/pdf/2507.01817
- Apesteguia, J., Oechssler, J. & Weidenholzer, S. "Copy Trading." Management Science 66(12), 5608–5622, 2020. https://bse.eu/research/publications/copy-trading
- Chi, Y., Chu, Q. & Hao, W. "Return and Volatility Forecasting Using On-Chain Flows in Cryptocurrency Markets." arXiv:2411.06327 (2025-06 판). https://arxiv.org/pdf/2411.06327
- Herremans, D. & Low, K. W. "Forecasting Bitcoin volatility spikes from whale transactions and CryptoQuant data using Synthesizer Transformer models." arXiv:2211.08281. https://ar5iv.labs.arxiv.org/html/2211.08281
- CryptoQuant. "Exchange Netflow: When Bitcoin Inflows Actually Matter." 블로그(게시일 표기 없음, 자료 2026-11-05까지). https://cryptoquant.com/blog/6afe506827da9460d2ae9545-Exchange-Netflow-When-Bitcoin-Inflows-Actually-Matter
- Glassnode. "Bitcoin On-Chain Exchange Metrics: The Good, The Bad, The Ugly." 2021-04-22. https://research.glassnode.com/exchange-metrics/
- Glassnode. "Exchange Data: Transparency Notice"(날짜 표기 없음). https://docs.glassnode.com/further-information/exchange-data-transparency-notice
- Glassnode. FAQ. https://docs.glassnode.com/general-info/faq
- CryptoQuant. "Plans and limits." https://docs.cryptoquant.com/guides/plans-and-limits
- Coin Metrics(Talos). "Coin Metrics Community Data." https://kb.talostrading.com/coinmetrics/packages/coin-metrics-community-data
- Coin Metrics. "Net Flows." https://docs.coinmetrics.io/network-data/network-data-overview/exchange/net-flows
- Whale Alert. API pricing. https://developer.whale-alert.io/pricing.html
- Google Cloud. "Bitcoin in BigQuery: blockchain analytics on public data." https://cloud.google.com/blog/topics/public-datasets/bitcoin-in-bigquery-blockchain-analytics-on-public-data
- CryptoSlate. "No, 800k BTC didn't hit the market: how exchange UTXO housekeeping fooled traders." 2025-11-25(2025-12-05 갱신). https://cryptoslate.com/no-800k-btc-didnt-hit-the-market-how-exchange-utxo-housekeeping-fooled-traders/
- CoinStats 뉴스. "Ethereum Exchange Flow History Was Rewritten: Here's Why Backtests Can Be Wrong."(2026-10 무렵, 정확한 게시일 표기 없음). https://coinstats.app/news/cbbc22a9fb3fba41e015af2627359974b683f9f8200d306d94312d3b7c077e9f_Ethereum-ExchangeFlow-History-Was-Rewritten--Heres-Why-Backtests-Can-Be-Wrong
