# -*- coding: utf-8 -*-
"""流水线：把数据、分析、图表、看板、报告串成一条线，对外只有 run() 一个入口。"""

from __future__ import annotations

import time
from pathlib import Path

from .analysis import (
    action_distribution, age_compare, build_user_profile, category_preference,
    conversion_by_user, daily_active_users, gender_compare, level_category_pivot,
    level_distribution, overview, purchase_frequency, purchase_with_category,
    region_distribution, rfm_table,
    save_profile, save_slot_daily, time_slot_daily, time_slot_online,
    user_activity, user_activity_segments, user_activity_summary, user_base,
    user_prefer_category,
)
from .config import (
    CLEAN_FILE, DEFAULT_OUTPUT_DIR, LOG_FILE, PRODUCT_FILE, TOTAL_RECORDS,
)
from .data import (
    clean_rows, load_clean_data, load_product_info, load_raw_csv,
    save_clean_csv, save_log,
)
from .report import build_report
from .viz import (
    build_dashboard, plot_action_distribution, plot_category_preference,
    plot_dau_trend, plot_gender_compare, plot_level_category,
    plot_level_distribution, plot_purchase_frequency, plot_region_distribution,
    plot_time_slot_online, plot_user_activity,
    setup_font,
)


def _log(msg: str, on: bool) -> None:
    if on:
        print(msg)


def run(regenerate: bool = False,
        seed: int = 42,
        out_dir=None,
        make_charts: bool = True,
        make_dashboard: bool = True,
        verbose: bool = True) -> dict:
    """跑完整条流水线。

    参数：regenerate(重造数据) / seed(随机种子) / out_dir(输出目录) /
          make_charts(10 张单图) / make_dashboard(看板) / verbose(打印进度)
    返回：包含所有输出路径和 ctx 的字典。"""
    t0 = time.time()
    # 传进来的可能是字符串（命令行 --out 传的就是字符串），统一转成 Path，
    # 后面才能用 / 直接拼子目录。
    out_dir = Path(out_dir) if out_dir else DEFAULT_OUTPUT_DIR
    chart_dir = out_dir / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)

    font = setup_font()
    _log(f"中文字体：{font or '[警告] 没找到中文字体，图上中文可能变方框'}", verbose)

    # ---------------- 1. 准备数据 ----------------
    # 数据就在项目自己的 data/ 里，不依赖外部目录。
    # 两种情况会现场生成：显式 --regenerate、或者 data/clean_data.csv 还不存在。
    quality = None
    need_generate = regenerate or not CLEAN_FILE.exists()

    if need_generate:
        if regenerate:
            _log("重新生成数据……", verbose)
        else:
            _log(f"找不到 {CLEAN_FILE.name}，自动生成……", verbose)

        save_log(LOG_FILE, TOTAL_RECORDS, seed)

        rows, skipped = load_raw_csv(LOG_FILE)
        valid, errors = clean_rows(rows)
        save_clean_csv(valid, CLEAN_FILE)

        quality = {
            "total": len(rows) + len(skipped),
            "parsed": len(rows),
            "skipped": len(skipped),
            "valid": len(valid),
            "error": len(errors),
            "error_samples": errors[:5],
        }
        _log(f"  原始 {quality['total']} 条 → 有效 {quality['valid']} / 错误 {quality['error']}"
             f" / 跳过 {quality['skipped']}", verbose)
    else:
        _log(f"复用项目自带数据：{CLEAN_FILE}", verbose)

    df = load_clean_data(CLEAN_FILE)
    product = load_product_info(PRODUCT_FILE)
    # .copy() 不能省：buy 要单独拿去打分、加列，
    # 有了副本，改动落在 buy 上，df 还是干净的原始数据。
    buy = df[df["action"] == "purchase"].copy()

    _log(f"数据读入：{len(df):,} 条 | {df['user_id'].nunique()} 用户 | "
         f"{df['date'].nunique()} 天 | 购买 {len(buy):,} 条", verbose)

    # ---------------- 2. 分析 ----------------
    info = overview(df, buy, product)
    dau = daily_active_users(df)
    dist = action_distribution(df)
    act = user_activity(df)
    act_summary = user_activity_summary(df)
    segments = user_activity_segments(df)
    slot = time_slot_online(df)
    slot_daily = time_slot_daily(df)

    rfm = rfm_table(buy)
    levels = level_distribution(rfm, df)
    freq = purchase_frequency(buy)          # F 维度：每人买了几次

    pwc = purchase_with_category(buy, product)
    cat = category_preference(pwc)
    prefer = user_prefer_category(pwc)
    pivot = level_category_pivot(pwc, rfm) if pwc is not None else None

    base = user_base(df)
    gender = gender_compare(buy, base)
    age = age_compare(buy, base)
    conv, ratios = conversion_by_user(df, buy)
    region = region_distribution(df, buy)    # 地域：按每条记录自带的地区汇总

    profile = build_user_profile(base, rfm, prefer)

    _log(f"分析完成：{len(rfm)} 人参与 RFM 打分，画像表 {profile.shape[0]}×{profile.shape[1]}",
         verbose)

    # 把 24 个结果打包成一个字典：看板和报告都只收"一个参数"，
    # 以后多算一项，只在这里加一行，不用去改那两个函数的签名。
    ctx = {
        "info": info, "df": df, "buy": buy,
        "dau": dau, "dist": dist, "act": act,
        "act_summary": act_summary, "segments": segments,
        "slot": slot, "slot_daily": slot_daily,
        "rfm": rfm, "levels": levels, "freq": freq,
        "pwc": pwc, "cat": cat, "prefer": prefer, "pivot": pivot,
        "base": base, "gender": gender, "age": age, "region": region,
        "conv": conv, "ratios": ratios, "profile": profile,
    }

    # ---------------- 3. 单图 ----------------
    charts = []
    if make_charts:
        charts = [
            plot_dau_trend(dau, chart_dir),
            plot_action_distribution(dist, chart_dir),
            plot_user_activity(act, chart_dir),
            plot_time_slot_online(slot, chart_dir),
            plot_level_distribution(levels, chart_dir),
        ]
        if cat is not None:
            charts.append(plot_category_preference(cat, chart_dir))
        charts.append(plot_gender_compare(gender, chart_dir))
        if pivot is not None:
            charts.append(plot_level_category(pivot, chart_dir))
        charts.append(plot_region_distribution(region, chart_dir))
        charts.append(plot_purchase_frequency(freq, chart_dir))
        _log(f"单图完成：{len(charts)} 张", verbose)

    # ---------------- 4. 看板 ----------------
    dashboard_path = None
    if make_dashboard:
        dashboard_path = build_dashboard(ctx, out_dir / "dashboard.png")
        _log(f"看板完成：{dashboard_path.name}", verbose)

    # ---------------- 5. 报告 + CSV ----------------
    report_path = out_dir / "report.txt"
    report_path.write_text(build_report(ctx), encoding="utf-8")

    profile_path = save_profile(profile, out_dir / "user_profile_v3.csv")
    slot_path = save_slot_daily(slot_daily, out_dir / "time_slot_daily.csv")

    elapsed = time.time() - t0
    _log(f"完成，用时 {elapsed:.1f} 秒。输出目录：{out_dir}", verbose)

    return {
        "output_dir": out_dir,
        "quality": quality,
        "charts": [Path(p) for p in charts],
        "dashboard": dashboard_path,
        "report": report_path,
        "profile": profile_path,
        "slot_csv": slot_path,
        "elapsed": elapsed,
        "ctx": ctx,
    }
