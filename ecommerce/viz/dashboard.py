# -*- coding: utf-8 -*-
"""数据看板：9 个面板 + KPI + 关键结论拼成一张大图（A3）。
和 charts.py 的区别：这里字号更小、留白更紧，只为"一屏看全局"。
具体布局看 build_dashboard() 里的 GridSpec。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

from ..config import DASHBOARD_SIZE, DPI, PALETTE


def _kpi_strip(ax, items):
    """顶部指标条：一排数字，中间用竖线隔开。"""
    ax.axis("off")

    n = len(items)
    for i, (value, label) in enumerate(items):
        x = (i + 0.5) / n
        ax.text(x, 0.62, value, fontsize=21, fontweight="bold",
                color="#1a1a1a", ha="center", va="center")
        ax.text(x, 0.16, label, fontsize=9.5, color="#666666",
                ha="center", va="center")
        if i:                      # 除第一个外，左边画一条竖直分隔线
            ax.axvline(i / n, ymin=0.15, ymax=0.85, color="#dddddd", linewidth=1)


def _panel_dau(ax, dau):
    ax.plot(dau.index, dau.values, color=PALETTE["primary"], linewidth=1.0)
    first5 = dau.head(5)
    ax.plot(first5.index, first5.values, "o", color=PALETTE["accent"], markersize=3.5)
    ax.set_title("① 每日活跃用户数（DAU）", fontsize=11, loc="left", pad=6)
    ax.set_ylabel("人数", fontsize=8)
    ax.tick_params(labelsize=7.5)
    ax.grid(alpha=0.25, linestyle="--", linewidth=0.6)

    ticks = pd.date_range(dau.index.min().replace(day=1),
                          dau.index.max().replace(day=1), freq="MS")
    ax.set_xticks(ticks, labels=[t.strftime("%m月") for t in ticks], fontsize=7.5)
    ax.set_xlim(dau.index.min() - pd.Timedelta(days=2),
                dau.index.max() + pd.Timedelta(days=2))


def _panel_action(ax, dist):
    labels = dist["action_cn"].tolist()
    counts = dist["count"].tolist()
    ratios = dist["ratio"].tolist()
    colors = [PALETTE["view"], PALETTE["add_cart"], PALETTE["purchase"]]

    bars = ax.bar(labels, counts, color=colors[:len(labels)], width=0.55)
    for bar, ratio in zip(bars, ratios):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{ratio:.1%}", ha="center", va="bottom", fontsize=8.5)
    ax.set_title("② 行为类型分布", fontsize=11, loc="left", pad=6)
    ax.set_ylabel("记录数", fontsize=8)
    ax.tick_params(labelsize=8)
    ax.grid(axis="y", alpha=0.25, linestyle="--", linewidth=0.6)
    ax.set_ylim(0, max(counts) * 1.16)


def _panel_slot(ax, slot):
    """③ 各时段在线人数：饼图，人数最多的那一段用红色突出。

    和单图 time_slot_online.png 保持一致：同一种图形、同一套突出手法
    （外移 + 强调色 + 加粗），只是把说明牌换成了标签上的 ★ 前缀，
    因为面板空间小，放不下独立的说明框。
    """
    labels = slot["slot"].tolist()
    means = slot["daily_mean"].tolist()
    peak = max(range(len(means)), key=lambda i: means[i])   # 不用 numpy，避免多引一个依赖

    def _short(lb):
        """'00:00-08:00' → '00-08'，面板窄，标签要短。"""
        a, b = lb.split("-")
        return f"{a[:2]}-{b[:2]}"

    short = [_short(lb) for lb in labels]
    colors = [PALETTE["accent"] if i == peak else PALETTE["slots"][i]
              for i in range(len(labels))]
    explode = [0.10 if i == peak else 0.0 for i in range(len(labels))]

    _, texts, autotexts = ax.pie(
        means,
        colors=colors,
        explode=explode,
        autopct="%1.0f%%",
        pctdistance=0.60,
        startangle=90,
        counterclock=False,                       # 顺时针：00-08 → 08-16 → 16-24
        wedgeprops=dict(edgecolor="white", linewidth=1.4),
        labels=[f"{'★' if i == peak else ''}{s}\n{m:.1f} 人"
                for i, (s, m) in enumerate(zip(short, means))],
        labeldistance=1.10,
        textprops=dict(fontsize=7.2),
    )

    for i, at in enumerate(autotexts):
        at.set_fontsize(7.5)
        if i == peak:
            at.set_fontweight("bold")
            at.set_color("white")
        else:
            at.set_color("#333333")

    for i, t in enumerate(texts):
        if i == peak:
            t.set_color(PALETTE["accent"])
            t.set_fontweight("bold")

    ax.set_title(f"③ 各时段在线人数占比（日均，最多 {short[peak]}）",
                 fontsize=11, loc="left", pad=6)
    ax.axis("off")


def _panel_level(ax, levels):
    labels = levels["level"].tolist()
    users = levels["users"].tolist()
    bars = ax.bar(range(len(labels)), users,
                  color=PALETTE["levels"][:len(labels)], width=0.62)
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                str(int(bar.get_height())), ha="center", va="bottom", fontsize=8)
    ax.set_title("④ RFM 用户价值分层", fontsize=11, loc="left", pad=6)
    ax.set_ylabel("人数", fontsize=8)
    ax.set_xticks(range(len(labels)),
                  [l.replace("用户", "") for l in labels], fontsize=7.5, rotation=12)
    ax.grid(axis="y", alpha=0.25, linestyle="--", linewidth=0.6)
    ax.set_ylim(0, max(users) * 1.18)


def _panel_category(ax, cat):
    data = cat.sort_values("消费金额", ascending=True)
    bars = ax.barh(data["category"], data["消费金额"], color=PALETTE["category"][0])
    for bar, ratio in zip(bars, data["金额占比"]):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2,
                f" {ratio:.1%}", va="center", fontsize=8)
    ax.set_title("⑤ 品类消费金额", fontsize=11, loc="left", pad=6)
    ax.set_xlabel("金额（元）", fontsize=8)
    ax.tick_params(labelsize=8)
    ax.grid(axis="x", alpha=0.25, linestyle="--", linewidth=0.6)
    ax.set_xlim(0, data["消费金额"].max() * 1.22)


def _panel_gender(ax, gender):
    labels = gender["性别"].tolist()
    total = gender["消费总额"].tolist()
    colors = PALETTE["gender"][:len(labels)]

    bars = ax.bar(labels, total, color=colors, width=0.45)
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{bar.get_height():,.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_title("⑥ 男女消费总额对比", fontsize=11, loc="left", pad=6)
    ax.set_ylabel("金额（元）", fontsize=8)
    ax.tick_params(labelsize=8.5)
    ax.grid(axis="y", alpha=0.25, linestyle="--", linewidth=0.6)
    ax.set_ylim(0, max(total) * 1.18)


def _panel_level_category(ax, pivot):
    data = pivot.fillna(0)
    colors = PALETTE["category"]
    left = [0.0] * len(data)
    for i, cat in enumerate(data.columns):
        values = data[cat].values.astype(float)
        ax.barh(data.index, values, left=left, label=cat,
                color=colors[i % len(colors)], height=0.6)
        left = [a + b for a, b in zip(left, values)]

    ax.set_title("⑦ 用户层级 × 商品类别 消费金额", fontsize=11, loc="left", pad=6)
    ax.set_xlabel("金额（元）", fontsize=8)
    ax.tick_params(labelsize=8)
    ax.legend(fontsize=7, ncol=5, loc="lower right", frameon=False)
    ax.grid(axis="x", alpha=0.25, linestyle="--", linewidth=0.6)


def _panel_region(ax, region):
    """⑧ 地域分布：横向条形，颜色深浅表示消费金额多少。"""
    data = region.sort_values("amount", ascending=True)
    amounts = data["amount"].tolist()
    vmax = max(amounts)
    colors = [plt.cm.Blues(0.35 + 0.55 * a / vmax) for a in amounts]

    bars = ax.barh(data["region"], amounts, color=colors, height=0.62)
    for bar in bars:
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2,
                f" {bar.get_width():,.0f}", va="center", fontsize=6.5)
    ax.axvline(float(region["amount"].mean()), color=PALETTE["accent"],
               linestyle="--", linewidth=1.0)
    ax.set_title("⑧ 各地区消费金额（元）", fontsize=11, loc="left", pad=6)
    ax.tick_params(labelsize=7)
    ax.set_xlim(0, vmax * 1.30)
    ax.grid(axis="x", alpha=0.25, linestyle="--", linewidth=0.6)


def _panel_freq(ax, freq):
    """⑨ 购买次数分布：柱子是人数，柱顶标占比。"""
    labels = [l.replace(" 次", "").replace("以上", "+") for l in freq["freq"]]
    users = freq["users"].tolist()
    ratios = freq["ratio"].tolist()

    bars = ax.bar(labels, users, color=PALETTE["secondary"], width=0.55)
    for bar, ratio in zip(bars, ratios):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                f"{int(bar.get_height())}\n{ratio:.0%}", ha="center",
                va="bottom", fontsize=7.5)
    ax.set_title("⑨ 购买次数分布（人）", fontsize=11, loc="left", pad=6)
    ax.set_ylabel("人数", fontsize=8)
    ax.tick_params(labelsize=7.5)
    ax.grid(axis="y", alpha=0.25, linestyle="--", linewidth=0.6)
    ax.set_ylim(0, max(users) * 1.26)


def _panel_conclusion(ax, bullets):
    """右下角的文字结论块。"""
    ax.axis("off")

    ax.add_patch(plt.Rectangle((0.01, 0.04), 0.98, 0.90, facecolor="#F7F8FA",
                               edgecolor="#DDE1E6", linewidth=1.0,
                               transform=ax.transAxes, zorder=0))
    ax.text(0.05, 0.86, "关键结论", fontsize=11, fontweight="bold",
            color="#1a1a1a", transform=ax.transAxes, va="center")

    for i, line in enumerate(bullets):
        y = 0.72 - i * 0.16            # 结论最多 5 条，行距压缩一点，最后一条落在 0.08
        ax.text(0.05, y, "•", fontsize=10, color=PALETTE["primary"],
                transform=ax.transAxes, va="center")
        ax.text(0.10, y, line, fontsize=8.5, color="#333333",
                transform=ax.transAxes, va="center", wrap=True)


def build_dashboard(ctx: dict, out_path) -> Path:
    """拼出整张看板并保存。

    参数 ctx 是个字典，装着流水线算好的所有结果：
        info / dau / dist / act / slot / levels / freq / cat / gender / region / pivot
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    info = ctx["info"]
    dau = ctx["dau"]
    dist = ctx["dist"]
    slot = ctx["slot"]
    levels = ctx["levels"]
    cat = ctx.get("cat")
    gender = ctx["gender"]
    pivot = ctx.get("pivot")
    region = ctx["region"]
    freq = ctx["freq"]

    fig = plt.figure(figsize=DASHBOARD_SIZE, dpi=DPI)
    # 6 行：标题 / KPI / 三排面板。加了地域和购买次数后从 5 行变 6 行
    gs = GridSpec(6, 3, figure=fig,
                  height_ratios=[0.30, 0.26, 1.0, 1.0, 1.0, 1.0],
                  hspace=0.46, wspace=0.26)

    # ---- 标题 ----
    fig.text(0.035, 0.965, "电商用户行为分析与画像系统 · 数据看板",
             fontsize=25, fontweight="bold", color="#111111", va="top")
    fig.text(0.035, 0.923,
             f"数据范围 {info['start']:%Y-%m-%d} ~ {info['end']:%Y-%m-%d}",
             fontsize=10.5, color="#666666", va="top")

    # ---- KPI ----
    kpi_ax = fig.add_subplot(gs[1, :])
    total_amount = float(ctx["buy"]["amount"].sum())
    _kpi_strip(kpi_ax, [
        (f"{info['records']:,}", "有效行为记录"),
        (f"{info['users']}", "用户数"),
        (f"{info['days']}", "覆盖天数"),
        (f"{info['buy_records']:,}", "购买记录"),
        (f"￥{total_amount:,.0f}", "消费总额"),
    ])

    # ---- 九个面板 ----
    _panel_dau(fig.add_subplot(gs[2, 0]), dau)
    _panel_action(fig.add_subplot(gs[2, 1]), dist)
    _panel_slot(fig.add_subplot(gs[2, 2]), slot)
    _panel_level(fig.add_subplot(gs[3, 0]), levels)
    if cat is not None:
        _panel_category(fig.add_subplot(gs[3, 1]), cat)
    else:
        fig.add_subplot(gs[3, 1]).axis("off")
    _panel_gender(fig.add_subplot(gs[3, 2]), gender)

    if pivot is not None:
        _panel_level_category(fig.add_subplot(gs[4, 0:2]), pivot)
    else:
        fig.add_subplot(gs[4, 0:2]).axis("off")
    _panel_freq(fig.add_subplot(gs[4, 2]), freq)
    _panel_region(fig.add_subplot(gs[5, 0:2]), region)

    # ---- 结论 ----
    peak = slot.loc[slot["daily_mean"].idxmax()]
    top_level = levels.loc[levels["users"].idxmax()]
    high = levels.loc[levels["level"] == "高价值用户"]
    high_ratio = float(high["ratio"].iloc[0]) if len(high) else 0.0

    bullets = [
        f"用户最活跃时段为 {peak['slot']}，日均 {peak['daily_mean']:.1f} 人在线",
        f"人数最多的层级是「{top_level['level']}」，占 {top_level['ratio']:.1%}",
        f"高价值用户 {int(high['users'].iloc[0]) if len(high) else 0} 人，占 {high_ratio:.1%}",
    ]
    if cat is not None and len(cat):
        top_cat = cat.iloc[0]
        bullets.append(f"主力品类为「{top_cat['category']}」，占金额 {top_cat['金额占比']:.1%}")
    top_region = region.iloc[0]
    bullets.append(f"消费最高的地区是「{top_region['region']}」，占金额 {top_region['amount_ratio']:.1%}")
    _panel_conclusion(fig.add_subplot(gs[5, 2]), bullets)

    fig.subplots_adjust(left=0.045, right=0.975, top=0.915, bottom=0.035)

    fig.savefig(out_path, dpi=DPI, facecolor="#FFFFFF")
    plt.close(fig)
    return out_path
