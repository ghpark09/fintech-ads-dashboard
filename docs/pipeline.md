# 데이터 파이프라인 (ETL 흐름)

> raw CSV → 조인 → ROAS master → 대시보드.
> 매일 파일 2개만 떨구고 명령어 1줄 실행하면 끝.

---

## 1. 폴더 구조

```
국민대/클로드/
├── raw_data/
│   ├── channel/      YYYY-MM-DD_channel.csv      ← 매체 리포트 (노출·비용 포함)
│   ├── appsflyer/    YYYY-MM-DD_appsflyer.csv    ← 어트리뷰션 (전환 기준)
│   └── braze/        CRM 도메인 (보관 전용, 조인 대상 아님)
│       ├── purchases_YYYY-QN.csv
│       ├── users_YYYY-MM-DD.csv
│       └── campaigns/roundN_YYYY-MM.csv
├── process_roas.py   ← 정본 ETL (조인 + ROAS → 엑셀)
├── roas_master.xlsx  ← 산출물 (3시트: raw_joined / daily_roas / channel_roas)
└── dashboard/
    └── dashboard.py  ← Streamlit (파이프라인 시각화 + 분석)
```

---

## 2. ETL 5단계

| 단계 | 처리 | 비고 |
|------|------|------|
| **STEP 0** Raw 적재 | `channel/`, `appsflyer/` 일별 CSV 결합 | utf-8-sig |
| **STEP 1** 채널 정규화 | AF `미디어소스`(영문) → `채널`(한글) 매핑 | 아래 표 |
| **STEP 2** 5키 조인 | `일·채널·캠페인·그룹·소재`, how=left | 채널 비용 기준 |
| **STEP 3** 품질 체크 | 비용0 / AF미매칭 / 클릭괴리 20%+ | kpi-rules §5 |
| **STEP 4** ROAS 산출 | `구매매출_af / 비용` | AF 매출 기준 |

### 채널 매핑 (STEP 1)

| 미디어소스 (AF) | 채널 |
|----------------|------|
| `googleadwords_int` | 구글 |
| `Facebook Ads` | 메타 |
| `naver_search` | 네이버 |
| `kakao_int` | 카카오 |

---

## 3. 일별 운영 루틴

```bash
# 1. 파일 2개 떨구기
raw_data/channel/2025-04-01_channel.csv
raw_data/appsflyer/2025-04-01_appsflyer.csv

# 2. master 갱신
python process_roas.py

# 3. 대시보드 (자동 새로고침, 캐시 TTL 5분)
cd dashboard && streamlit run dashboard.py
#   → http://localhost:8501
```

---

## 4. 핵심 규칙 (요약)

- **ROAS = AppsFlyer 구매매출 / 채널 비용** — 매출은 AF, 비용은 채널. (`구매매출_ch`는 비교용)
- **네이버 브랜드KW 분리** — `NVR_CMP_01_브랜드KW`는 ROAS가 구조적으로 매우 높음(>100). 대시보드 사이드바에서 포함/제외 토글.
- **비용 0 행** ROAS 계산 제외.
- **클릭 30 미만 소재** 통계 불안정 → "참고용" 표기.
- 상세 규칙: `docs/kpi-rules.md`, `docs/naming-convention.md`.

---

## 5. 업데이트 이력

| 날짜 | 내용 |
|------|------|
| 2026-05-30 | 초안 — 90일치(2025 1~3월) 적재, 파이프라인 시각화 탭 추가 |
