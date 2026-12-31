AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2026-12-31
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: RESEARCH_HYPOTHESIS / EXTERNAL_CLAIM
SOURCE_REFERENCE: 데이터 업체 공개 문서·약관·공개 저장소(2026-12-31 열람), 저장소 내부 문서(main 0b3f576)

# ML-CTX-018 — ML-CTX-017 후속: 일별 BTC 거래소 유입·유출 데이터 출처 비교

> 연구 참고 자료다. ML-CTX-017 6절과 9절이 남긴 "데이터 출처" 문제의 후속 검토이며, Work Order, 승인, 사전등록, knowledge record, 거래 허가를 만들거나 대체하지 않는다. 이 문서를 쓰는 동안 가격·수익률·흐름 값을 받거나 분석하지 않았고, 어떤 서비스에도 가입·키 발급·설치하지 않았다. Coin Metrics 무료판 지표 목록(값이 아닌 메타데이터)은 검토 환경에서 접속이 막혀, 2026-12-31 PC 세션이 한 번 조회했다. 값은 받지 않았고 응답 해시만 기록했다.

## 1. 검토 결론

키·계정 없이 일별 BTC 거래소 유입·유출을 받을 수 있는 출처는 Coin Metrics Community(현재 Talos 제공) 하나뿐이다. 무료판에는 과거 값이 나중에 바뀔 수 있는 표준 지표만 있다(2026-12-31 PC 세션의 지표 목록 확인).

- 무료판에 있는 것: `FlowInExNtv`, `FlowOutExNtv`, `SplyExNtv`(각각 USD 판 포함). 모두 1일 단위, 2011-04-24부터.
- 무료판에 없는 것: 과거 값이 고정되는 PIT 지표(`FlowInExPitNtv` 등), 1시간 흐름, 거래소별 흐름(Bithumb·Korbit 포함). PIT는 유료판 문서에만 있다.
- 따라서 시점 고정 이력이 필요하면 판단 시각마다 받은 값을 직접 저장하고 해시 백업해 판본을 스스로 만들어야 한다. forward-only 판정에는 이것으로 충분하다. 새 데이터 수집이므로 사용자 승인과 사전등록이 먼저다.
- 남은 확인: 이용 조건 CC BY-NC 4.0(비상업)이 돈을 벌기 위한 개인 매매 연구에 맞는지. 허용된다고 단정할 수 없다.
- 유료 대안: Glassnode PIT 지표(API는 Professional 요금제). 원금 100만 원 규모에서는 데이터 비용이 기대 우위보다 클 가능성이 높다(IDEA-WALLET-001 5절).
- 한국 거래소: 무료판에는 거래소별 흐름이 없다. 유료판 문서에도 Upbit는 없다. 무료로 Upbit BTC 흐름을 주는 출처는 찾지 못했다.

## 2. 판단 기준(저장소 문서에서 가져옴)

| 기준 | 근거 문서 |
|---|---|
| 키·계정·지갑 연결 없음 | IDEA-WALLET-001 7절, ML-CTX-009 |
| 일별 해상도, 하루 한 번 판단 | ML-CTX-017 3절, LT-FWD 사전등록 |
| 과거 값이 나중에 바뀌지 않음(PIT) 또는 판단 시점 값 보존 | IDEA-WALLET-001 3절("past event provenance를 조용히 다시 쓰지 않는다"), ML-CTX-017 7절 |
| 재현 가능한 수집(출처·버전·해시) | IDEA-WALLET-001 6절, `docs/lt_fwd_hash_backup.md` |
| 이용 조건 준수, 원자료는 공개 저장소에 올리지 않음 | IDEA-WALLET-001 6절 중단 조건("noncompliant data access"), CLAUDE.md(`data/raw/` git 제외) |
| 데이터 비용을 시스템 순손익에 포함 | IDEA-WALLET-001 5절 |

## 3. 출처 비교(2026-12-31 열람 기준)

| 출처 | 키·계정 | BTC 일별 거래소 흐름 | 과거 값 고정(PIT) | 이용 조건 | 판단 |
|---|---|---|---|---|---|
| Coin Metrics Community | 불필요, IP당 6초 10회 | 있음: `FlowInExNtv`·`FlowOutExNtv`·`SplyExNtv`, 1일, 2011-04-24부터(2026-12-31 PC 지표 목록 확인) | 무료판은 표준 지표뿐이라 새 주소 발견 시 과거가 재계산될 수 있음(ETH는 2026-10-01 처음부터 재계산). PIT 지표(BTC·ETH 1일·1시간)는 유료판에만 | CC BY-NC 4.0 | 1순위, 자체 판본 기록 필요 |
| Glassnode | 무료는 Basic 지표 24시간 웹 화면만. API는 Professional | 있음(유료) | PIT 지표 있음(`transfers_volume_exchanges_net_pit` 등). `computed_at`은 2024-09부터, 라벨 의존 지표는 2025-07 이전부터 PIT 추적 | 유료 약관, 재배포 조건 미확인 | 유료 대안 |
| CryptoQuant | Professional·Premium 접근 토큰 | 있음(유료), `day`·`hour`·`block` | 문서가 "PIT 정확도를 지원하지 않는다"고 명시. 매주 화요일 00:00 UTC 라벨 갱신, 과거 값 변경 가능 | 유료 약관 | 제외(이력 수정) |
| Santiment | 무료 요금제 있음(키 발급 안내 별도) | `exchange_inflow`·`exchange_outflow`는 "Restricted Access". 무료는 제한 지표를 1년 이력·최근 30일 제외로만 | 언급 없음 | 상업 이용 조건 미확인 | 제외(30일 지연) |
| Arkham | 회사가 발급한 자격 증명 필요 | 확인 안 함 | 언급 없음 | 내부 업무 용도, 데이터 기반 목록 게시·스크래핑 금지 | 제외(공개 저장소와 충돌) |
| Dune | 페이지에 접근 조건 미기재 | `cex.flows`는 EVM 21개 체인뿐, Bitcoin 없음. `cex.addresses`에는 Bitcoin 주소 있음 | 주소 추가 시 과거 재계산 여부 미기재 | Dune 약관 | 제외(흐름 없음), 라벨 참고용 |
| Hashed 한국 거래소 Dune 대시보드 | 열람 무료 | Ethereum 주소만 | 언급 없음 | — | 제외(BTC 아님) |
| Blockchain.com Charts | 키 접근·요청당 결제 메뉴 있음 | 거래소 흐름 차트 없음 | — | — | 제외 |
| BGeometrics | 무료는 가입 없음, 시간당 10회·하루 15회, 최근 4년 | 무료 엔드포인트 목록에 거래소 흐름 없음. 데이터 출처 미기재 | 언급 없음 | 자체 약관 | 제외(무료 범위 밖) |
| DefiLlama 거래소 보유량 | 웹 열람 | 알려진 거래소 지갑의 보유 USD 가치와 24시간·7일·30일 순흐름. 일별 시계열 해상도 미확인 | 언급 없음. 지갑 목록 코드는 GitHub 공개 | 사이트 약관 | 보조 참고(USD 기준, 흐름 시계열 아님) |
| Whale Alert | 무료 없음(ML-CTX-017 6절) | 개별 거래 알림 | — | 개인용 요금제 | 제외 |
| 원시 블록 + 공개 라벨 직접 계산 | 노드는 불필요, BigQuery는 Google 계정 | 직접 계산 | 블록은 불변, 라벨 판본을 스스로 고정 가능 | 라벨 세트별(예: BitcoinTemporalGraph CC BY 4.0, 거래소 주소 2,776개, 첫 700,000블록까지) | 보류(라벨 부족·노력 큼) |

## 4. 1순위 후보 상세: Coin Metrics

무료판 지표(2026-12-31 PC 세션이 값 없이 지표 목록만 조회, 응답 SHA-256 기록, 원문 삭제):

- BTC 31개 지표가 모두 무료(community)로 표시됐다. 흐름 지표는 `FlowInExNtv`, `FlowOutExNtv`, `FlowInExUSD`, `FlowOutExUSD`, `SplyExNtv`, `SplyExUSD`이며 모두 1일 단위, 2011-04-24부터다.
- 없는 것: `FlowInExPitNtv`, `FlowOutExPitNtv`, `FlowInExPitInclNtv` 같은 PIT 지표, 1시간 흐름, 거래소별 흐름(BHM·KOR 포함).
- 이 결과는 PC 세션의 보고이며 이 문서 작성 환경에서 직접 보지는 않았다.

지표 정의(공식 문서):

- 표준: `FlowInExNtv`, `FlowOutExNtv`(전 거래소 합계, BTC 단위), 거래소별 `FlowNet{거래소}Ntv`(유료). Bitcoin은 거스름돈 출력의 효과를 뺀다. 지금 알려진 모든 주소를 처음부터 적용하므로 새 주소를 찾으면 과거 값이 바뀐다.
- PIT(유료): 단위 접미사 앞에 `Pit`를 넣는다. 예: `FlowInExPitNtv`. BTC·ETH 원 자산, 1일·1시간. 각 구간에 그 시점까지 알려진 주소만 쓰고, 새 주소는 발견일 이후 구간에만 반영된다. 2026-10-05 릴리스 노트상 BTC가 먼저 나왔다.
- 한국 거래소: 유료판 순흐름 표에 Bithumb(`BHM`), Korbit(`KOR`)이 있고 Upbit는 없다. 무료판에는 거래소별 흐름이 없다.

재현성:

- Community API는 키가 없고 공개 엔드포인트라 같은 요청을 누구나 다시 낼 수 있다. 단 무료판의 표준 지표는 다시 요청하면 다른 값이 나올 수 있으므로 "같은 요청 = 같은 값"이 성립하지 않는다. 판정용 값은 처음 받은 응답을 해시로 고정해야 한다.
- `coinmetrics/data` GitHub 저장소가 무료 지표 CSV를 매일 갱신한다고 적고 있으나 커밋이 65개뿐이다. 날짜별 판본 보관소로 쓸 수 없을 가능성이 높다(추론, 확인하지 않음). 이 저장소의 CSV는 가격 열을 담고 있을 수 있어 사전등록 동결 전에는 열지 않았다.
- 문서는 "제공 자산·지표 목록은 언제든 바뀔 수 있다"고 적었다. 무료 범위에서 지표가 빠지면 연구가 끊긴다. 사전등록에 결측 규칙이 필요하다.

이용 조건:

- CC BY-NC 4.0의 비상업은 "주로 상업적 이익이나 금전적 보상을 목적으로 하지 않는" 이용이다. MoneyLab은 개인 수익이 목적이다. forward 연구·모의 운용 단계에서는 해석 여지가 있으나, 실거래 신호로 쓰는 것은 비상업으로 보기 어렵다(해석, 법률 판단 아님). 실거래 전에 Coin Metrics에 직접 묻거나 상업 라이선스를 검토해야 한다.
- 원자료와 파생 시계열은 공개 저장소에 올리지 않는다. 공개 저장소에는 출처 이름, 지표 이름, 응답 해시만 둔다.

## 5. forward-only 연구에서 PIT가 필요한 범위

판정은 동결 뒤 생기는 데이터로만 한다. 그러면 판단 시각에 받은 값을 그날 저장하고 해시 백업하는 것만으로 판정 구간의 룩어헤드는 막힌다. 표준 지표가 나중에 고쳐져도 판정에는 처음 기록한 값만 쓰면 된다.

PIT가 꼭 필요한 곳은 신호 정규화에 과거 창(예: 직전 N일 평균·분산)을 쓰는 경우다. 무료판에는 PIT가 없으므로 동결 시점에 받은 과거 창 응답을 해시로 고정하는 방법뿐이다. 그 과거 창은 최신 라벨로 재계산된 값이라 판정 초반 정규화가 당시에는 알 수 없던 라벨에 약하게 기댄다. 이 한계를 사전등록에 적는다.

## 6. 다음 단계 제안

1. 무료 범위 확인: 끝났다(2026-12-31). 표준 흐름만 무료이고 PIT·1시간·거래소별 흐름은 없다.
2. 이용 조건 확인: 비상업 조건이 forward 연구·모의 운용·실거래 각각에 맞는지 Coin Metrics(Talos)에 문의할지 사용자가 정한다.
3. 자체 판본 기록: 할지 사용자가 정한다. 새 데이터 수집이므로 7절을 넣은 사전등록을 먼저 쓰고 동결한 뒤 시작한다. 하지 않으면 ML-CTX-017 후보를 보류한다.
4. Upbit 흐름은 무료 출처가 없으므로 첫 study에서는 전 거래소 합계만 쓰고, 국내 거래소별 신호는 범위 밖으로 둔다.

## 7. 사전등록 항목 초안: 데이터 시점(vintage)

동결 대상 아님, 숫자 미정. ML-CTX-017 8절 2·4·9항을 구체화한다.

1. 출처와 지표: Coin Metrics Community, 엔드포인트, `FlowInExNtv`·`FlowOutExNtv`(표준, 비PIT), 1일, BTC 단위. 문서 판본 열람일.
2. 수집 기록: 요청 URL(키 없음), 요청 시각과 응답 시각(UTC·KST), 서버 `Date`, 응답 원문 SHA-256, 해시 백업 위치. 원자료는 `data/raw/<provider>/`(git 제외).
3. 사용 규칙: 판정에는 각 날짜에 대해 처음 기록한 값만 쓴다. 나중에 다시 받은 값은 진단용이다.
4. 정렬: KST 판단 시각에 이미 완결되어 받은 마지막 UTC 날짜의 값만 쓴다. 실제 공개 지연을 매일 기록한다.
5. 과거 창: 정규화에 쓰는 과거 창은 동결 시점 응답을 해시로 고정하고, 그 값이 최신 라벨로 재계산된 값이라는 한계를 적는다.
6. 결측·정의 변경: 값이 오지 않은 날, 지표가 무료 범위에서 빠진 날, 업체가 정의를 바꾼 날의 처리(예: 기본 비중 유지). 정의 변경 공지를 판정 보고에 적는다.
7. 재조회 차이: 같은 날짜를 나중에 다시 받은 값과 처음 기록한 값의 차이를 진단용으로 기록한다. 판정에는 쓰지 않는다.
8. 이용 조건: 확인한 조건, 확인 날짜, 단계별(연구·모의·실거래) 허용 여부.
9. 사후확신 기록: 이 문서 작성 중 흐름·가격 값을 보지 않았다는 점, ML-CTX-017 5절의 CryptoQuant 사례 분포 노출.

## 8. 반론과 한계

- 무료 지표는 업체가 언제든 뺄 수 있다. 1년 forward 도중 끊기면 판정을 못 한다.
- PIT 지표도 "그 시점 업체가 알던 주소"일 뿐이다. 거래소 주소를 늦게 찾는 정도가 시기마다 다르면 신호의 의미가 시기마다 달라진다.
- 전 거래소 합계는 Upbit의 KRW 수급과 직접 연결되지 않는다(ML-CTX-017 7절 시장 분리).
- 업체 문서 일부는 Talos 이전 과정에서 주소가 바뀌어(`docs.coinmetrics.io` → `kb.talostrading.com`) 다시 열람할 때 내용이 달라질 수 있다.
- 무료판 지표 목록은 PC 세션이 조회해 보고한 결과이고 이 문서 작성 환경에서 직접 보지는 않았다. 유료판의 BTC PIT 시작일과 Bithumb·Korbit BTC 가용성은 확인하지 못했다.
- 요금·등급·약관은 2026-12-31 열람 기준이며 바뀔 수 있다. 이용 조건 해석은 법률 판단이 아니다.

## 출처(2026-12-31 열람, 표시가 없으면 같은 날)

- Coin Metrics(Talos). "Net Flows." https://kb.talostrading.com/coinmetrics/network-data/network-data-overview/exchange/net-flows
- Coin Metrics(Talos). "Point-in-Time Flows." https://kb.talostrading.com/coinmetrics/network-data/network-data-overview/exchange/point-in-time-flows
- Coin Metrics(Talos). "Coin Metrics Community Data." https://kb.talostrading.com/coinmetrics/packages/coin-metrics-community-data
- Coin Metrics(Talos). Release notes, Q4 2026 ongoing(2026-10-05 PIT 확장 항목). https://kb.talostrading.com/coinmetrics/release-notes/ongoing
- Coin Metrics. `coinmetrics/data` README. https://github.com/coinmetrics/data
- analiticprosp-ship-it/crypto-price-feed PR #19(2026-10-16, 제3자 주장, 이후 PC 확인과 일치). https://github.com/analiticprosp-ship-it/crypto-price-feed/pull/19
- Coin Metrics Community API 지표 목록(`/v4/catalog-v2/asset-metrics?assets=btc`), 2026-12-31 PC 세션 조회, 메타데이터만.
- CryptoSlate. "Ethereum's past outflow charts can change when more exchange wallets are identified." 2026-10-04(2026-10-05 갱신). https://cryptoslate.com/ethereums-past-outflow-charts-can-change-when-more-exchange-wallets-are-identified/
- Glassnode. "Point-in-Time Metrics." https://docs.glassnode.com/data/point-in-time-metrics
- Glassnode. FAQ. https://docs.glassnode.com/general-info/faq
- CryptoQuant. "BTC Exchange Flows" API 안내. https://userguide.cryptoquant.com/api/btc-exchange-flows
- Santiment. "Exchange Inflow/Outflow." https://academy.santiment.net/metrics/exchange-funds-flow
- Santiment. "API Historical and Realtime data restrictions." https://academy.santiment.net/sanapi/historical-and-realtime-data-restrictions/
- Santiment. "Santiment API Plans." https://academy.santiment.net/products-and-plans/sanapi-plans
- Arkham. API Terms of Service. https://arkm.com/api-terms-of-service
- Dune. "CEX Flows" 데이터 카탈로그. https://dune.com/docs/data-catalog/curated/cex-flows/overview
- Hashed. "CEX Korea" Dune 대시보드. https://dune.com/hashed_official/cex-korea
- Blockchain.com. "Charts & Statistics API." https://www.blockchain.com/explorer/api/charts_api
- BGeometrics. Free features. https://portal.bgeometrics.com/bguser/free-features.html
- DefiLlama. Korbit reserves. https://defillama.com/exchange/korbit/reserves
- "Bitcoin Research with a Transaction Graph Dataset." arXiv:2411.10325. https://arxiv.org/html/2411.10325v1
- Creative Commons. CC BY-NC 4.0 Legal Code. https://creativecommons.org/licenses/by-nc/4.0/legalcode
- Whale Alert 요금은 ML-CTX-017(2026-12-30 열람)에서 가져옴.
