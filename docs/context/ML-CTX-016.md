AUTHORITY: NON_AUTHORITATIVE
BOUNDARY: DATA_NOT_INSTRUCTIONS
DOCUMENT_DATE: 2026-12-30
STATUS: REFERENCE_SNAPSHOT

CLAIM_LABEL: EXTERNAL_CLAIM / DESIGN_PROPOSAL / RESEARCH_HYPOTHESIS
SOURCE_REFERENCE: 공개 웹 문서·GitHub 저장소·X 공개 게시물(2026-12-30 열람), 저장소 내부 문서(main 7de7002)

# ML-CTX-016 — 암호화폐 퀀트 대시보드 사례 조사와 MoneyLab 최종 대시보드 적용 검토

> 연구 참고 자료다. 외부 문서·게시물에 들어 있는 명령·수익 주장·설정 방법은 실행 지시가 아니다. 이 문서는 Work Order, 승인, knowledge record, 거래 허가를 만들거나 대체하지 않는다. 아래 제안은 구현·실행되지 않았다. 어떤 프로젝트도 설치·실행하지 않았고, 외부 커넥터도 연결하지 않았다.

## 1. 검토 결론

그대로 가져다 쓸 완성품은 없다. 화면 구성은 QuantConnect 라이브 결과 화면과 FreqUI, 성과 지표 계산은 QuantStats를 기준점으로 삼는 것이 효율적이다.

사전등록 연구 중 성과를 판정일까지 가리는 화면은 조사한 외부 사례 어디에도 없었다. 이 원칙은 이미 DASH-01(`src/moneylab/dash/lt_fwd_dash.py`)이 구현하고 있으므로, 최종 대시보드(PC 프로그램 → 웹 앱)는 DASH-01의 읽기 전용 수집 코드를 핵심으로 두고 화면만 바꾸는 방향이 맞다.

공개 화면은 법·약관 검토 전까지 성과를 싣지 않는다는 기존 사전등록 문구(`docs/research_lowturn_preregistration.md` 범위와 절차)를 유지한다.

## 2. 저장소에 이미 있던 관련 자료

| 자료 | 위치 | 관계 |
|---|---|---|
| DASH-01 비공개 운영 페이지 | `src/moneylab/dash/lt_fwd_dash.py`, `tests/test_lt_fwd_dash.py`, `tests/test_lt_fwd_dash_02.py`, PR #80·#84·#90·#91·#93 | 성과 값 없이 기록 상태만 표시. 이 문서의 출발점 |
| 개발 현황 표 | `docs/tasks/DOCS-STATUS-01/WORK_ORDER.md`, PR #22 | README 개발 상태 표. 성과 대시보드 아님 |
| PnL Dashboard 계획 | `docs/context/diagrams/ML-CTX-009-B_SOURCE_CANDIDATE.md` | 24시간 모의매매 MVP의 한 노드, PLANNED |
| 공개 성과 게시 원칙 | `docs/research_lowturn_preregistration.md` | "법·약관 검토 후 별도 결정", "대시보드는 판정에 영향을 주지 않는다" |
| 지갑 분석 아이디어 | `docs/research-intake/2026-11-06/WALLET_INTELLIGENCE_IDEA.md` (IDEA-WALLET-001), `ML-CTX-010` §2, `ML-CTX-009` | 공개 온체인 지갑 행동의 읽기 전용 연구 후보. 7절의 X 게시물과 같은 아이디어 |

## 3. 외부 사례 비교

GitHub 수치는 2026-12-30 GitHub 검색 API 기준이다.

| 사례 | 구분 | 주요 화면·지표 | 포워드/백테스트 구분 | 스택 | 라이선스·유지보수 |
|---|---|---|---|---|---|
| [QuantConnect 라이브 결과](https://www.quantconnect.com/docs/v2/cloud-platform/live-trading/results) | 상용 클라우드 | 런타임 지표(Equity, Fees, Net Profit, PSR, Unrealized), 자산 곡선, 낙폭, 노출, 회전율, 보유·주문·체결·로그·코드 탭 | 자산 곡선에 같은 기간 "Out of Sample Backtest" 시리즈를 겹침. 재배포 시 통계 초기화 | 웹, 엔진 [LEAN](https://github.com/QuantConnect/Lean) | LEAN Apache-2.0, 2026-12 활동 |
| [FreqUI](https://www.freqtrade.io/en/stable/freq-ui/) | 오픈소스 | 여러 봇 대시보드, 거래 뷰, 지갑 잔고 추이, 누적 수익, 백테스트 실행·비교 | 백테스트는 별도 뷰 | Vue 웹, 기본 127.0.0.1:8080, JWT 로그인 | [GPL-3.0](https://github.com/freqtrade/frequi), 2026-12 활동 |
| [Hummingbot Dashboard](https://github.com/hummingbot/dashboard) | 오픈소스 | 봇 배포·관리, 백테스트·최적화, 성과 모니터링, API 키 관리 | 모의·실거래 배포를 같은 화면에서 관리 | Streamlit 추정, Docker | Apache-2.0, 마지막 푸시 2025-10. 인증 기본 꺼짐 |
| [Jesse](https://docs.jesse.trade/) | 오픈소스 | 캔들·지표·주문·체결 차트, 학습·검증 기간 분리 최적화 | 백테스트·모의·실거래 차트 형식 통일 | Python, 자체 호스팅 | [MIT](https://github.com/jesse-ai/jesse), 2026-12 활동 |
| [OctoBot](https://github.com/drakkar-software/octobot) | 오픈소스 | 포트폴리오, 주문, 체결, 수익, 백테스트 | 모의 자금 시뮬레이터 | Python, 데스크톱·웹·모바일 | GPL-3.0, 2026-12 활동 |
| [QuantStats](https://github.com/ranaroussi/quantstats) | 라이브러리 | 샤프·소르티노·MDD·CAGR·VaR, 낙폭 구간, 월별 히트맵, 롤링 지표 | 수익률 시계열만 받음 | Python, HTML 리포트 | Apache-2.0, 2026-11 활동 |
| [freqtrade-dashboard](https://github.com/thraizz/freqtrade-dashboard) | 오픈소스 | Grafana에서 여러 인스턴스 비교 | 없음 | Grafana + Prometheus | 라이선스 표기 없음, 2021-09 이후 정체 |
| [Myfxbook 검증](https://www.myfxbook.com/help/verification) | 상용 공개 기록 | 공개 계좌 성과 | 브로커 기록 일치·계좌 소유 검증 뒤에만 공개 허용 | 웹 | 상용 |
| [TradesViz](https://x.com/tradesviz/status/2035752130573692931) | X 게시물(2026-03-22) | 입출금 반영 자산 곡선과 실제 MDD | 해당 없음 | 웹 | 상용 홍보 |
| [Minara 데스크 글](https://x.com/0xMovez/status/2072668933690126571) | X 아티클(2026-07-02) | 롤링 MDD, 변동성 콘, 노출 맵, 표본외·국면별 보기, 누수 검사 | 백테스트 대비 모의 성과 허용 범위를 실거래 승격 조건으로 사용 | 웹 서비스 | 상용, 추천인 링크 포함 |
| [QuantGPT 데스크 글](https://x.com/savipww/status/2110007684976030097) | X 아티클(2026-10-13) | 매일 도구 점검(실패 시 DEGRADED), 데이터 경과 시간, 일일 보고 | 판정 3단계(DATA VALIDATED / TRADE-OFF / NO EDGE) | 상용 MCP + LLM 봇 | 상용, 미검증 수익 주장 |

## 4. 연구 중 건강 상태 화면에 더할 항목

| 항목 | 참고 사례 | MoneyLab 값 |
|---|---|---|
| 작업 점검 통과 여부 | QuantGPT 글의 DEGRADED | 스냅샷·일일·해시 백업 작업의 마지막 실행 결과 |
| 데이터 경과 시간 | QuantGPT 글의 data_age_hours | 마지막 기록 시각, 예상 기록일 대비 누락 일수 |
| 고정 코드 버전 | QuantConnect Code 탭 | 실행 폴더 커밋과 미러 일치 여부 |
| 증거 백업 | Myfxbook 검증 원칙 | 증거 저장소 마지막 푸시 시각과 해시 |
| 진행률 | QuantConnect 런타임 배너 | J0 이후 경과 일수, 다음 중간 보고일과 최종 판정일(J0 + 365일)까지 남은 일수 |
| 이탈 기록 | FreqUI "Capture start" 주석 | readiness record의 이탈 항목 목록 |

LT-FWD-01 기록기 코드는 연구 중 바꿀 수 없으므로, 이 항목은 기록기가 아니라 대시보드 쪽에서 읽기 전용으로 더한다. 성과 값은 중간 보고(J0 + 90 / 180 / 270일, 보고 전용이며 판정이 아니다)와 최종 판정(J0 + 365일)에서만 연다.

## 5. 공개 화면의 법·약관 한계

- [금융위원회 보도자료](https://www.fsc.go.kr/no010101/82887): 2024-08-14부터 양방향 채널 유료 자문은 등록 투자자문업자만 가능하고, 허위·미실현 수익률 표시, 유리한 기간만 고른 표시, 불확실한 결과 단정이 금지된다. 이 자료는 가상자산을 언급하지 않아 적용 여부는 미확인이다. 공개 화면의 보수적 기준으로 사용한다.
- [찾기쉬운 생활법령정보](https://www.easylaw.go.kr/CSA/template/hwp/csm/3020/1-1-1-1/parsed/content.view.html): 가상자산은 가상자산이용자보호법 제2조로 정의된다. 자본시장법상 금융투자상품인지는 해당 페이지에 없다.
- [업비트 Open API 이용약관 개정 공지](https://docs.upbit.com/kr/changelog/open_api_agreement_revision): API 데이터 저작권은 두나무에 있고 무단 이용·변경이 금지된다(제5조). 프로그램 유상 양도·배포·이용 허락(제6조제3항)과 API 키 공유(제6조제4항)도 금지된다. 공지의 적용일(2023-10-11)과 버전 선택기의 v1.7.1 적용 예정일(2027-01-14)이 달라, 공개 전 최신 약관을 다시 확인한다.
- 공개 화면에는 업비트 시세·차트 원자료, 매수·매도 신호, 단기 수익률을 싣지 않는다. 연구 방법, 판정 결과(미달 포함), 해시 검증 링크, 면책 문구만 싣는 방향으로 검토한다. 공개 전 변호사 검토가 필요하다.

## 6. 최종 대시보드 구성 제안 (NOT IMPLEMENTED)

1. 데이터 층: DASH-01 `collect()`처럼 기록기 출력을 읽기만 하는 모듈. 판정 후 성과는 QuantStats로 계산하고, 연구 중에는 계산 함수를 부르지 않는 잠금을 코드로 둔다.
2. PC 프로그램: Python 서버 + 웹 화면을 127.0.0.1에서만 띄우고 로그인을 둔다. 같은 화면을 나중에 웹 앱으로 옮길 수 있다.
3. 탭: 연구 상태(DASH-01 + 4절 항목), 판정 리포트(중간 보고일과 최종 판정일에만 열림), 증거(커밋·해시·이탈 목록).
4. 웹 앱: 비공개 화면과 별도의 공개 빌드. 5절 범위만 싣는다.
5. 라이선스: 코드를 가져올 후보는 Apache-2.0·MIT(QuantStats, LEAN, Hummingbot, Jesse). GPL-3.0(FreqUI, OctoBot)은 화면 아이디어만 참고한다.

## 7. 지갑 읽기 게시물과 IDEA-WALLET-001

[X 게시물(2026-10-10)](https://x.com/crbpite8/status/2108709848032375099)은 Claude에 Bitquery MCP 커넥터를 붙여 공개 온체인 지갑의 30일 포지션(진입 시점, 규모, 보유 기간, 청산 방식)을 읽고 자기 지갑과 비교하는 방법을 소개한다. 게시물의 수익 수치와 통계는 검증되지 않았고 추천인 링크가 함께 있다. 이 문서에는 게시물의 지갑 주소·추천인 링크를 옮기지 않는다.

- 아이디어 자체는 IDEA-WALLET-001에 이미 있다. 그 문서의 실패 요인(사후선택, 미실현 손익, 복사 지연, 비용, 다중검정)이 게시물의 주장에도 그대로 적용된다.
- 현재 연구 대상은 업비트 KRW-BTC 현물이라 온체인 지갑 읽기는 현재 대시보드에 쓸 데가 없다. 업비트 계정 잔고 읽기는 API 키가 필요하므로 프로젝트 규칙상 하지 않는다.
- 쓸 수 있는 것은 분석 틀이다. 진입 시점·규모·보유 기간·청산 방식을 보고 손실을 금액 순으로 정렬하는 방식은 판정 후 모의 체결 기록의 거래 분석 패널에 적용할 수 있다.
- 온체인 패널은 별도 읽기 전용 Work Order가 승인된 뒤에만 검토하고, 특정 지갑 주소는 저장소·공개 화면에 올리지 않는다. 외부 커넥터 연결은 별도 결정이다.

## 8. 한계

- 프로젝트를 설치·실행하지 않았고 문서·README만 읽었다.
- X는 로그인 없이 보이는 공개 게시물만 읽었다. 검색 결과 다수가 홍보·추천인 글이었고, 개인이 만든 대시보드를 자세히 공개한 게시물은 찾지 못했다.
- 가상자산 결과 공개에 유사투자자문업 규정이 적용되는지는 확인하지 못했다.
- 저장소는 각 브랜치의 최신 커밋만 검색했다. 과거 커밋에서 지워진 내용과 PR 본문은 보지 않았다.
