# -*- coding: utf-8 -*-
"""
HTTP 接口层。

定位：只做"从 ctx 里取一块 → 转 JSON"，一个指标都不重新算。
所有数字都来自 pipeline.run() 返回的 ctx，和命令行跑出来的完全一致。
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from ..config import DEFAULT_OUTPUT_DIR
from . import state
from .convert import native, records, series_points

PROJECT_DIR = Path(__file__).resolve().parent.parent.parent
WEB_DIR = PROJECT_DIR / "web"
CHART_DIR = DEFAULT_OUTPUT_DIR / "charts"

CHART_TITLES = {
    "dau_trend.png": "每日活跃用户数（DAU）",
    "action_distribution.png": "行为类型分布",
    "user_activity.png": "用户活跃度分布",
    "time_slot_online.png": "各时段在线人数占比",
    "rfm_levels.png": "RFM 用户价值分层",
    "category_preference.png": "品类消费金额",
    "gender_compare.png": "男女消费对比",
    "level_category.png": "层级 × 品类消费",
    "region_distribution.png": "各地区消费金额",
    "purchase_frequency.png": "购买次数分布",
}


def _ctx():
    """取当前这份数据。第一次调用会触发一次计算（约 2 秒）。"""
    return state.load()[0]


def _conclusions(ctx) -> list:
    """5 条关键结论。

    这里只是"从已经算好的结果里挑最大的那一个"，不产生新指标，
    和看板 dashboard.py 里那 5 条口径一致。
    """
    slot = ctx["slot"]
    peak = slot.loc[slot["daily_mean"].idxmax()]

    levels = ctx["levels"]
    top_level = levels.loc[levels["users"].idxmax()]
    high = levels.loc[levels["level"] == "高价值用户"]
    high_users = int(high["users"].iloc[0]) if len(high) else 0
    high_ratio = float(high["ratio"].iloc[0]) if len(high) else 0.0

    region = ctx["region"]
    top_region = region.iloc[0]

    bullets = [
        f"用户最活跃的时段是 {peak['slot']}，日均 {peak['daily_mean']:.1f} 人在线",
        f"人数最多的层级是「{top_level['level']}」，占 {top_level['ratio']:.1%}",
        f"高价值用户 {high_users} 人，占 {high_ratio:.1%}",
        f"消费最高的地区是「{top_region['region']}」，占金额 {top_region['amount_ratio']:.1%}",
    ]

    cat = ctx.get("cat")
    if cat is not None and len(cat):
        top_cat = cat.iloc[0]
        bullets.insert(3, f"主力品类是「{top_cat['category']}」，占金额 {top_cat['金额占比']:.1%}")
    return bullets


def create_app() -> FastAPI:
    app = FastAPI(title="电商用户行为分析与画像平台", version="1.0.0")

    # 静态资源：前端自己的 js/css，和已经画好的 PNG
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
    if CHART_DIR.exists():
        app.mount("/charts", StaticFiles(directory=CHART_DIR), name="charts")

    @app.get("/", include_in_schema=False)
    def index():
        page = WEB_DIR / "index.html"
        if not page.exists():
            raise HTTPException(status_code=500, detail="前端页面缺失")
        return FileResponse(page)

    @app.get("/api/summary", summary="KPI + 关键结论")
    def summary():
        ctx = _ctx()
        info = ctx["info"]
        meta = state.load()[1]
        return {
            "kpi": {
                "records": info["records"],
                "users": info["users"],
                "days": info["days"],
                "buy_records": info["buy_records"],
                "amount": round(float(ctx["buy"]["amount"].sum()), 2),
            },
            "range": {"start": native(info["start"]), "end": native(info["end"])},
            "conclusions": _conclusions(ctx),
            "meta": meta,
        }

    @app.get("/api/dau", summary="每日活跃用户数")
    def dau():
        return series_points(_ctx()["dau"])

    @app.get("/api/actions", summary="行为类型分布")
    def actions():
        return records(_ctx()["dist"])

    @app.get("/api/slots", summary="各时段在线人数")
    def slots():
        table = _ctx()["slot"]
        return [
            {
                "slot": row["slot"],
                "daily_mean": native(row["daily_mean"]),
                "daily_max": native(row["daily_max"]),
                "visits": native(row["visits"]),
                "visits_ratio": native(row["visits_ratio"]),
            }
            for row in records(table)
        ]

    @app.get("/api/rfm", summary="RFM 各层级人数")
    def rfm():
        return records(_ctx()["levels"])

    @app.get("/api/category", summary="品类消费金额")
    def category():
        cat = _ctx().get("cat")
        return [] if cat is None else records(cat)

    @app.get("/api/gender", summary="男女消费对比")
    def gender():
        return records(_ctx()["gender"])

    @app.get("/api/region", summary="各地区消费金额")
    def region():
        return records(_ctx()["region"])

    @app.get("/api/frequency", summary="购买次数分布")
    def frequency():
        return records(_ctx()["freq"])

    @app.get("/api/charts", summary="已生成的单图列表")
    def charts():
        items = []
        for name, title in CHART_TITLES.items():
            path = CHART_DIR / name
            if path.exists():
                items.append({"title": title, "url": f"/charts/{name}"})
        return items

    @app.get("/api/report", response_class=PlainTextResponse, summary="文字报告原文")
    def report():
        path = DEFAULT_OUTPUT_DIR / "report.txt"
        if not path.exists():
            raise HTTPException(status_code=404, detail="还没生成 report.txt")
        return path.read_text(encoding="utf-8")

    @app.post("/api/refresh", summary="重新跑一遍流水线")
    def refresh():
        _, meta = state.load(force=True)
        return {"ok": True, "meta": meta}

    @app.get("/api/health", summary="健康检查")
    def health():
        return {"status": "ok"}

    return app
