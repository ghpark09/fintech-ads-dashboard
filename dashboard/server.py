"""ROAS Streaming Dashboard — FastAPI + Server-Sent Events"""
import asyncio, glob, json, math
from pathlib import Path
import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse

BASE   = Path(__file__).parent.parent
AF_DIR = BASE / "raw_data" / "appsflyer"
CH_DIR = BASE / "raw_data" / "channel"
INDEX  = Path(__file__).parent / "index.html"

MEDIA_MAP = {
    "googleadwords_int": "구글", "Google Ads": "구글",
    "Facebook Ads": "메타",      "meta_int": "메타",
    "naver_search": "네이버",    "naver_int": "네이버",
    "kakao_int": "카카오",
}

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"])


def _s(v):
    if v is None: return None
    if isinstance(v, float) and not math.isfinite(v): return None
    if hasattr(v, "item"): v = v.item()
    if isinstance(v, pd.Timestamp): return str(v.date())
    return v


def load() -> pd.DataFrame:
    af_files = sorted(glob.glob(str(AF_DIR / "*_appsflyer.csv")))
    ch_files = sorted(glob.glob(str(CH_DIR / "*_channel.csv")))

    af = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in af_files], ignore_index=True)
    ch = pd.concat([pd.read_csv(f, encoding="utf-8-sig") for f in ch_files], ignore_index=True)

    af["채널"] = af["미디어소스"].map(MEDIA_MAP).fillna(af["미디어소스"])
    ch = ch.rename(columns={"클릭": "클릭_ch", "회원가입": "회원가입_ch",
                             "구매": "구매_ch", "구매매출": "구매매출_ch"})
    af = af.rename(columns={"클릭": "클릭_af", "회원가입": "회원가입_af",
                             "구매": "구매_af", "구매매출": "구매매출_af"}).drop(columns=["미디어소스"])

    df = pd.merge(ch, af, on=["일", "채널", "캠페인", "그룹", "소재"], how="left")
    df["ROAS"] = (df["구매매출_af"] / df["비용"].replace(0, pd.NA)).round(2)
    return df.sort_values(["채널", "캠페인", "그룹", "소재"]).reset_index(drop=True)


@app.get("/")
def index():
    return FileResponse(INDEX)


@app.get("/api/stream")
async def stream():
    df = load()
    rows = [{k: _s(v) for k, v in r.items()} for r in df.to_dict("records")]

    async def gen():
        yield f"data: {json.dumps({'type': 'start', 'total': len(rows)})}\n\n"
        for i, r in enumerate(rows):
            yield f"data: {json.dumps({'type': 'row', 'data': r, 'index': i})}\n\n"
            await asyncio.sleep(0.055)
        yield f"data: {json.dumps({'type': 'complete'})}\n\n"

    return StreamingResponse(
        gen(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
