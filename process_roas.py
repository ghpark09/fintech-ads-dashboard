"""
ROAS Pipeline - Channel + AppsFlyer 조인 & ROAS 계산
매일 새 CSV 파일이 들어오면 이 스크립트 한 번 실행으로 roas_master.xlsx 갱신.

사용법:
  python process_roas.py

raw_data/
  appsflyer/  → YYYY-MM-DD_appsflyer.csv
  channel/    → YYYY-MM-DD_channel.csv

output:
  roas_master.xlsx
    - 1_raw_joined   : 전체 조인 데이터
    - 2_daily_roas   : 날짜 × 채널 ROAS 요약
    - 3_channel_roas : 채널별 누적 요약
"""

import os
import glob
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from pathlib import Path

# ── 경로 설정 ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
AF_DIR   = BASE_DIR / "raw_data" / "appsflyer"
CH_DIR   = BASE_DIR / "raw_data" / "channel"
OUT_PATH = BASE_DIR / "roas_master.xlsx"

# ── 미디어소스 → 채널 매핑 ─────────────────────────────────────────────────
MEDIA_TO_CHANNEL = {
    "googleadwords_int": "구글",
    "Google Ads": "구글",
    "Facebook Ads": "메타",
    "meta_int": "메타",
    "naver_search": "네이버",
    "naver_int": "네이버",
    "kakao_int": "카카오",
    "organic": "오가닉",
}

# ── 1. 전체 CSV 로드 ────────────────────────────────────────────────────────
def load_all_csv(directory: Path, suffix: str) -> pd.DataFrame:
    files = sorted(glob.glob(str(directory / f"*_{suffix}.csv")))
    if not files:
        raise FileNotFoundError(f"No files found in {directory}")
    dfs = [pd.read_csv(f, encoding="utf-8-sig") for f in files]
    return pd.concat(dfs, ignore_index=True)

df_af = load_all_csv(AF_DIR, "appsflyer")
df_ch = load_all_csv(CH_DIR, "channel")

# ── 2. 채널 키 정규화 ───────────────────────────────────────────────────────
df_af["채널"] = df_af["미디어소스"].map(MEDIA_TO_CHANNEL).fillna(df_af["미디어소스"])

JOIN_KEYS = ["일", "채널", "캠페인", "그룹", "소재"]

# ── 3. 조인 ────────────────────────────────────────────────────────────────
# CH 컬럼: 채널분류, 캠페인목적, 노출, 비용 + 중복 집계 컬럼은 _ch 접미사
df_ch_join = df_ch.rename(columns={
    "클릭":    "클릭_ch",
    "회원가입": "회원가입_ch",
    "구매":    "구매_ch",
    "구매매출": "구매매출_ch",
})
df_af_join = df_af.rename(columns={
    "클릭":    "클릭_af",
    "회원가입": "회원가입_af",
    "구매":    "구매_af",
    "구매매출": "구매매출_af",
}).drop(columns=["미디어소스"])

df = pd.merge(df_ch_join, df_af_join, on=JOIN_KEYS, how="left")

# ── 4. ROAS 계산 ────────────────────────────────────────────────────────────
# AF 기준 ROAS (어트리뷰션 매출 / 광고비) — 주력 지표
# CH 기준 ROAS (채널 보고 매출 / 광고비) — 비교용
df["ROAS_AF"] = df["구매매출_af"] / df["비용"].replace(0, pd.NA)
df["ROAS_CH"] = df["구매매출_ch"] / df["비용"].replace(0, pd.NA)

# 컬럼 순서 정리
ORDERED_COLS = [
    "일", "채널", "채널분류", "캠페인목적",
    "캠페인", "그룹", "소재",
    "노출", "클릭_ch", "클릭_af",
    "비용",
    "회원가입_ch", "회원가입_af",
    "구매_ch", "구매_af",
    "구매매출_ch", "구매매출_af",
    "ROAS_AF", "ROAS_CH",
]
df = df[[c for c in ORDERED_COLS if c in df.columns]]
df = df.sort_values(["일", "채널", "캠페인", "그룹", "소재"]).reset_index(drop=True)

# ── 5. 요약 피벗 ────────────────────────────────────────────────────────────
pivot_daily = (
    df.groupby(["일", "채널"])
    .agg(
        노출=("노출", "sum"),
        비용=("비용", "sum"),
        구매_af=("구매_af", "sum"),
        구매매출_af=("구매매출_af", "sum"),
    )
    .reset_index()
)
pivot_daily["ROAS_AF"] = pivot_daily["구매매출_af"] / pivot_daily["비용"].replace(0, pd.NA)

pivot_ch = (
    df.groupby("채널")
    .agg(
        노출=("노출", "sum"),
        비용=("비용", "sum"),
        구매_af=("구매_af", "sum"),
        구매매출_af=("구매매출_af", "sum"),
    )
    .reset_index()
)
pivot_ch["ROAS_AF"] = pivot_ch["구매매출_af"] / pivot_ch["비용"].replace(0, pd.NA)

# ── 6. Excel 스타일 헬퍼 ────────────────────────────────────────────────────
FONT_BODY  = Font(name="Arial", size=10)
FONT_HEADER = Font(name="Arial", size=10, bold=True, color="FFFFFF")
FILL_HEADER = PatternFill("solid", start_color="2C3E6B")
FILL_TOTAL  = PatternFill("solid", start_color="EBF0FA")
FILL_ROAS_GOOD = PatternFill("solid", start_color="D6F0D6")   # ROAS ≥ 3
FILL_ROAS_MID  = PatternFill("solid", start_color="FFF5CC")   # 1 ≤ ROAS < 3
FILL_ROAS_BAD  = PatternFill("solid", start_color="FFD6D6")   # ROAS < 1
ALIGN_CTR  = Alignment(horizontal="center", vertical="center")
ALIGN_LEFT = Alignment(horizontal="left",   vertical="center")
ALIGN_RIGHT= Alignment(horizontal="right",  vertical="center")
THIN = Side(style="thin", color="CCCCCC")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

def style_header_row(ws, row: int, max_col: int):
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CTR
        cell.border = BORDER

def style_data_row(ws, row: int, max_col: int, roas_cols: list[int] = None):
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = FONT_BODY
        cell.border = BORDER
        v = cell.value
        if isinstance(v, str):
            cell.alignment = ALIGN_LEFT
        else:
            cell.alignment = ALIGN_RIGHT

def set_col_widths(ws, widths: dict):
    for col_letter, width in widths.items():
        ws.column_dimensions[col_letter].width = width

def color_roas_cell(cell):
    v = cell.value
    if v is None or not isinstance(v, (int, float)):
        return
    if v >= 3:
        cell.fill = FILL_ROAS_GOOD
    elif v >= 1:
        cell.fill = FILL_ROAS_MID
    else:
        cell.fill = FILL_ROAS_BAD

def write_df_to_sheet(ws, dataframe, roas_col_names=None):
    headers = list(dataframe.columns)
    roas_col_names = roas_col_names or []
    roas_col_indices = {headers.index(c) + 1 for c in roas_col_names if c in headers}

    # 헤더
    for c_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=c_idx, value=h)
    style_header_row(ws, 1, len(headers))

    # 데이터
    for r_idx, row_data in enumerate(dataframe.itertuples(index=False), 2):
        for c_idx, val in enumerate(row_data, 1):
            # NaN → None
            if isinstance(val, float) and pd.isna(val):
                val = None
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            cell.font = FONT_BODY
            cell.border = BORDER
            if isinstance(val, str):
                cell.alignment = ALIGN_LEFT
            else:
                cell.alignment = ALIGN_RIGHT
            if c_idx in roas_col_indices:
                cell.number_format = "0.00"
                color_roas_cell(cell)
            elif "비용" in headers[c_idx-1] or "매출" in headers[c_idx-1]:
                cell.number_format = "#,##0"
            elif headers[c_idx-1] in ("노출", "클릭_ch", "클릭_af", "구매_ch", "구매_af", "회원가입_ch", "회원가입_af"):
                cell.number_format = "#,##0"

# ── 7. Workbook 생성 ────────────────────────────────────────────────────────
wb = Workbook()

# ── Sheet 1: raw_joined ─────────────────────────────────────────────────────
ws1 = wb.active
ws1.title = "1_raw_joined"
ws1.freeze_panes = "A2"

write_df_to_sheet(ws1, df, roas_col_names=["ROAS_AF", "ROAS_CH"])

col_w1 = {
    "A": 12, "B": 8,  "C": 8,  "D": 10,
    "E": 26, "F": 16, "G": 34,
    "H": 10, "I": 10, "J": 10,
    "K": 12,
    "L": 12, "M": 12,
    "N": 10, "O": 10,
    "P": 14, "Q": 14,
    "R": 10, "S": 10,
}
set_col_widths(ws1, col_w1)

ws1.row_dimensions[1].height = 22
total_rows_1 = len(df) + 1
ws1.auto_filter.ref = f"A1:{get_column_letter(len(df.columns))}{total_rows_1}"

# ── Sheet 2: daily_roas ─────────────────────────────────────────────────────
ws2 = wb.create_sheet("2_daily_roas")
ws2.freeze_panes = "A2"

write_df_to_sheet(ws2, pivot_daily, roas_col_names=["ROAS_AF"])
set_col_widths(ws2, {"A": 12, "B": 8, "C": 12, "D": 12, "E": 14, "F": 10})

# 합계 행 (직접 계산값)
def write_total_row(ws, row_idx, col_values: dict, all_cols: list):
    for col_idx, col_name in enumerate(all_cols, 1):
        val = col_values.get(col_name)
        cell = ws.cell(row=row_idx, column=col_idx, value=val)
        cell.font = Font(name="Arial", size=10, bold=True)
        cell.fill = FILL_TOTAL
        cell.border = BORDER
        if isinstance(val, (int, float)) and val is not None:
            cell.alignment = ALIGN_RIGHT
            if col_name == "ROAS_AF":
                cell.number_format = "0.00"
                color_roas_cell(cell)
            else:
                cell.number_format = "#,##0"
        else:
            cell.alignment = ALIGN_LEFT

sum_row = len(pivot_daily) + 2
total_cost2 = pivot_daily["비용"].sum()
total_rev2  = pivot_daily["구매매출_af"].sum()
write_total_row(ws2, sum_row, {
    "일":          "합계",
    "노출":        int(pivot_daily["노출"].sum()),
    "비용":        int(total_cost2),
    "구매_af":     int(pivot_daily["구매_af"].sum()),
    "구매매출_af":  int(total_rev2),
    "ROAS_AF":     round(total_rev2 / total_cost2, 2) if total_cost2 else None,
}, list(pivot_daily.columns))

ws2.auto_filter.ref = f"A1:{get_column_letter(len(pivot_daily.columns))}{len(pivot_daily)+1}"

# ── Sheet 3: channel_roas ───────────────────────────────────────────────────
ws3 = wb.create_sheet("3_channel_roas")
ws3.freeze_panes = "A2"

write_df_to_sheet(ws3, pivot_ch, roas_col_names=["ROAS_AF"])
set_col_widths(ws3, {"A": 8, "B": 12, "C": 12, "D": 14, "E": 10})

sum_row3 = len(pivot_ch) + 2
total_cost3 = pivot_ch["비용"].sum()
total_rev3  = pivot_ch["구매매출_af"].sum()
write_total_row(ws3, sum_row3, {
    "채널":        "합계",
    "노출":        int(pivot_ch["노출"].sum()),
    "비용":        int(total_cost3),
    "구매_af":     int(pivot_ch["구매_af"].sum()),
    "구매매출_af":  int(total_rev3),
    "ROAS_AF":     round(total_rev3 / total_cost3, 2) if total_cost3 else None,
}, list(pivot_ch.columns))

# ── 저장 ───────────────────────────────────────────────────────────────────
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
wb.save(OUT_PATH)
print(f"Done: {OUT_PATH}")
print(f"  rows: {len(df)}")
print(f"  date: {df['일'].min()} ~ {df['일'].max()}")
print(f"  channels: {sorted(df['채널'].unique())}")
