# 핀테크 광고 성과 대시보드

채널(매체 리포트) × AppsFlyer(어트리뷰션) 데이터를 조인해 ROAS를 분석하는 Streamlit 대시보드입니다.

> ⚠️ 데이터는 학습용 **가상 데이터**입니다 (실제 광고주/사용자 정보 아님).

## 대시보드 구성

| 탭 | 내용 |
|----|------|
| 📊 종합 대시보드 | KPI · 일별 추이 · 채널/캠페인/소재 ROAS 한 화면 |
| 🔧 데이터 파이프라인 | raw → 정규화 → 조인 → 품질체크 → ROAS **정제 과정 시각화** |
| 📅 일별 추이 | 일별 비용·매출·ROAS |
| 📡 채널 분석 | 채널별 ROAS·CPA·CTR 비교 |
| 🎯 캠페인 분석 | 캠페인 목적별 트리맵 |
| 🖼️ 소재 분석 | 소재 타입별(VID/IMG/CRS/TXT) 성과 |
| 🔗 원본 | 조인 결과 + CSV 다운로드 |

## 핵심 규칙

```
ROAS = AppsFlyer 구매매출 / 채널 비용
```
- 매출: AppsFlyer(어트리뷰션) 기준 · 비용: 채널 기준
- 조인 키: 일 / 채널 / 캠페인 / 그룹 / 소재
- 네이버 브랜드KW는 ROAS가 구조적으로 높아 사이드바에서 포함/제외 토글

## 로컬 실행

```bash
pip install -r requirements.txt
streamlit run dashboard/dashboard.py
```

## 데이터 파이프라인

```bash
# 새 날짜 CSV 적재 후 master 갱신
#   raw_data/channel/YYYY-MM-DD_channel.csv
#   raw_data/appsflyer/YYYY-MM-DD_appsflyer.csv
python process_roas.py   # → roas_master.xlsx
```

## 폴더 구조

```
.
├── dashboard/dashboard.py   # Streamlit 메인
├── raw_data/
│   ├── channel/             # 매체 리포트 (90일)
│   └── appsflyer/           # 어트리뷰션 (90일)
├── process_roas.py          # ETL (조인 + ROAS)
├── docs/                    # 네이밍·KPI·파이프라인 규칙
└── .streamlit/config.toml   # 다크 테마
```

## 배포

[Streamlit Community Cloud](https://share.streamlit.io) — Main file path: `dashboard/dashboard.py`
