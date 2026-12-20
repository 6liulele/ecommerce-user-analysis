# -*- coding: utf-8 -*-
"""10 张单图，签名统一：输入(算好的数据 + 输出目录) → 输出(图片路径)。"""

from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from ..config import PALETTE
from .style import save_fig


def plot_dau_trend(dau: pd.Series, out_dir):
    """DAU 趋势折线图。前 5 日单独用红点标出来。"""
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(dau.index, dau.values, color=PALETTE["primary"], linewidth=1.2,
            label="每日活跃用户数")

    first5 = dau.head(5)
    ax.plot(first5.index, first5.values, "o-", color=PALETTE["accent"],
            linewidth=2, markersize=5, label="前 5 日")

    # annotate 在点旁边写数字，xytext=(0,8) 表示相对点往上挪 8 像素
    for x, y in first5.items():
        ax.annotate(str(int(y)), (x, y), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=9, color=PALETTE["accent"])

    ax.set_title("每日活跃用户数（DAU）趋势", fontsize=14)
    ax.set_xlabel("日期")
    ax.set_ylabel("活跃用户数（去重）")
    ax.grid(alpha=0.3, linestyle="--")
    ax.legend()

    # 横轴刻度自己算每月 1 号，不用自动定位器（否则会多出一个 2026-01）
    month_ticks = pd.date_range(
        dau.index.min().replace(day=1), dau.index.max().replace(day=1), freq="MS"
    )
    ax.set_xticks(month_ticks, labels=[t.strftime("%Y-%m") for t in month_ticks])

    # 收紧横轴范围，左右各留 1 天，免得首尾的点被边框切掉
    ax.set_xlim(dau.index.min() - pd.Timedelta(days=1),
                dau.index.max() + pd.Timedelta(days=1))

    return save_fig(fig, out_dir, "dau_trend.png")


def plot_action_distribution(dist: pd.DataFrame, out_dir):
    """三类行为记录数柱状图，柱顶标条数和占比。"""
    labels = dist["action_cn"].tolist()
    counts = dist["count"].tolist()
    ratios = dist["ratio"].tolist()
    colors = [PALETTE["view"], PALETTE["add_cart"], PALETTE["purchase"]]

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, counts, color=colors[:len(labels)], width=0.55)

    for bar, ratio in zip(bars, ratios):
        ax.annotate(f"{int(bar.get_height()):,}\n({ratio:.2%})",
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=10)

    ax.set_title("用户行为类型分布", fontsize=14)
    ax.set_xlabel("行为类型")
    ax.set_ylabel("记录数（条）")
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_ylim(0, max(counts) * 1.18)

    return save_fig(fig, out_dir, "action_distribution.png")


def plot_user_activity(act: pd.Series, out_dir):
    """每人行为条数的直方图。"""
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.hist(act.values, bins=30, color=PALETTE["secondary"], edgecolor="white")
    ax.axvline(act.mean(), color=PALETTE["accent"], linestyle="--", linewidth=1.5,
               label=f"平均值 {act.mean():.1f} 条")

    ax.set_title("每位用户的行为记录数分布", fontsize=14)
    ax.set_xlabel("行为记录数（条）")
    ax.set_ylabel("用户数（人）")
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend()

    return save_fig(fig, out_dir, "user_activity.png")


def plot_time_slot_online(slot: pd.DataFrame, out_dir):
    """三个时段"平均每天在线人数"饼图，人数最多的那段突出显示。

    三段各 8 小时、长度相等，所以扇形面积占比 = 人数占比，不会读成"这段时间更长"。
    突出手法：外移 + 红色 + 百分比加粗 + 左上角说明牌。"""
    labels = slot["slot"].tolist()
    means = slot["daily_mean"].tolist()
    total = sum(means)
    peak = int(np.argmax(means))                 # 人数最多那一段的下标
    share = means[peak] / total if total else 0.0

    # 配色：最高的一段用强调色，其余保持"从早到晚逐渐加深"的原配色
    colors = [PALETTE["accent"] if i == peak else PALETTE["slots"][i]
              for i in range(len(labels))]
    # 外移多少是试出来的：再大，扇形会顶到右上角图例和左上角说明牌
    explode = [0.09 if i == peak else 0.0 for i in range(len(labels))]

    fig, ax = plt.subplots(figsize=(9.5, 6.2))
    wedges, _, autotexts = ax.pie(
        means,
        colors=colors,
        explode=explode,
        autopct="%1.1f%%",
        pctdistance=0.62,
        counterclock=False,                      # 顺时针：00-08 → 08-16 → 16-24
        wedgeprops=dict(edgecolor="white", linewidth=2.0),
    )

    for i, at in enumerate(autotexts):
        if i == peak:
            at.set_fontsize(13)
            at.set_fontweight("bold")
            at.set_color("white")
        else:
            at.set_fontsize(11)
            at.set_color("#333333")

    legend_labels = [f"{lb}　日均 {m:.1f} 人" for lb, m in zip(labels, means)]
    ax.legend(wedges, legend_labels, title="时间段", loc="upper right",
              frameon=False, fontsize=10.5, title_fontsize=11, handlelength=1.2)

    # 左上角说明牌：一眼看出"最多的是哪一段"
    ax.text(0.02, 0.98,
            f"★ 人数最多\n{labels[peak]}\n日均 {means[peak]:.1f} 人（占 {share:.1%}）",
            transform=ax.transAxes, va="top", ha="left",
            fontsize=10.5, color="white", linespacing=1.5,
            bbox=dict(boxstyle="round,pad=0.55",
                      facecolor=PALETTE["accent"], edgecolor="none", alpha=0.95))

    ax.set_title("每日各时段在线人数占比（按天平均）", fontsize=14, pad=12)
    # 脚注用 xlabel 放：save_fig 会统一 tight_layout，这样不会压到饼
    ax.set_xlabel("注：同一用户可在多个时段在线，三段之和 ≠ 总人数",
                  fontsize=8.5, color="#888888")

    return save_fig(fig, out_dir, "time_slot_online.png")


def plot_level_distribution(levels: pd.DataFrame, out_dir):
    """RFM 各层级人数柱状图。"""
    labels = levels["level"].tolist()
    users = levels["users"].tolist()
    ratios = levels["ratio"].tolist()

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, users, color=PALETTE["levels"][:len(labels)], width=0.6)

    for bar, ratio in zip(bars, ratios):
        ax.annotate(f"{int(bar.get_height())}\n({ratio:.2%})",
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=9)

    ax.set_title("RFM 用户价值分层", fontsize=14)
    ax.set_xlabel("用户层级")
    ax.set_ylabel("人数")
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_ylim(0, max(users) * 1.2)

    return save_fig(fig, out_dir, "rfm_levels.png")


def plot_category_preference(cat: pd.DataFrame, out_dir):
    """各商品类别消费金额横向柱状图。"""
    # ascending=True 让金额最大的排最上面（横向条形图从下往上画）
    data = cat.sort_values("消费金额", ascending=True)

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(data["category"], data["消费金额"], color=PALETTE["category"][0])

    for bar, cnt, ratio in zip(bars, data["购买次数"], data["金额占比"]):
        ax.annotate(f"{bar.get_width():,.0f} 元 / {cnt} 次 ({ratio:.1%})",
                    (bar.get_width(), bar.get_y() + bar.get_height() / 2),
                    textcoords="offset points", xytext=(6, 0),
                    va="center", fontsize=9)

    ax.set_title("各商品类别消费金额与购买次数", fontsize=14)
    ax.set_xlabel("消费金额（元）")
    ax.set_ylabel("商品类别")
    ax.set_xlim(0, data["消费金额"].max() * 1.35)   # 右侧留白放标注
    ax.grid(axis="x", alpha=0.3, linestyle="--")

    return save_fig(fig, out_dir, "category_preference.png")


def plot_gender_compare(gender: pd.DataFrame, out_dir):
    """男女购买力对比，两个子图：总额 / 人均。"""
    labels = gender["性别"].tolist()
    total = gender["消费总额"].tolist()
    avg = gender["人均消费"].tolist()
    colors = PALETTE["gender"][:len(labels)]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    bars = axes[0].bar(labels, total, color=colors, width=0.5)
    axes[0].set_title("消费总额对比")
    axes[0].set_ylabel("金额（元）")
    for bar in bars:
        axes[0].annotate(f"{bar.get_height():,.0f}",
                         (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                         textcoords="offset points", xytext=(0, 4), ha="center")

    bars = axes[1].bar(labels, avg, color=colors, width=0.5)
    axes[1].set_title("人均消费对比")
    axes[1].set_ylabel("金额（元）")
    for bar in bars:
        axes[1].annotate(f"{bar.get_height():,.0f}",
                         (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                         textcoords="offset points", xytext=(0, 4), ha="center")

    for ax in axes:
        ax.grid(axis="y", alpha=0.3, linestyle="--")
        ax.set_ylim(0, ax.get_ylim()[1] * 1.15)     # 顶部留白

    fig.suptitle("男女购买力对比", fontsize=14)

    return save_fig(fig, out_dir, "gender_compare.png")


def plot_level_category(pivot: pd.DataFrame, out_dir):
    """层级 × 类别 的堆叠条形图。"""
    data = pivot.fillna(0)
    categories = list(data.columns)
    colors = PALETTE["category"]

    fig, ax = plt.subplots(figsize=(10, 5))
    # left 记录每根柱子已经画到哪儿，后画的类别从那里接着画，形成堆叠
    left = np.zeros(len(data))
    for i, cat in enumerate(categories):
        values = data[cat].values.astype(float)
        ax.barh(data.index, values, left=left, label=cat,
                color=colors[i % len(colors)])
        left += values

    ax.set_title("不同用户层级的商品类别消费金额", fontsize=14)
    ax.set_xlabel("消费金额（元）")
    ax.set_ylabel("用户层级")
    ax.legend(title="商品类别", fontsize=9, bbox_to_anchor=(1.01, 1), loc="upper left")
    ax.grid(axis="x", alpha=0.3, linestyle="--")

    return save_fig(fig, out_dir, "level_category.png")

def plot_region_distribution(region: pd.DataFrame, out_dir):
    """各地区消费金额横向柱状图：颜色越深金额越高，红色虚线是平均值。"""
    data = region.sort_values("amount", ascending=True)     # 横向图从下往上画
    amounts = data["amount"].tolist()
    ratios = data["amount_ratio"].tolist()
    vmax = max(amounts)

    # 同一个色系按金额深浅：钱多深、钱少浅，一眼看出头部在哪
    colors = [plt.cm.Blues(0.35 + 0.55 * a / vmax) for a in amounts]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(data["region"], amounts, color=colors, height=0.66)

    for bar, ratio in zip(bars, ratios):
        ax.annotate(f"{bar.get_width():,.0f} 元（{ratio:.1%}）",
                    (bar.get_width(), bar.get_y() + bar.get_height() / 2),
                    textcoords="offset points", xytext=(6, 0),
                    va="center", fontsize=9)

    avg = float(region["amount"].mean())
    ax.axvline(avg, color=PALETTE["accent"], linestyle="--", linewidth=1.4,
               label=f"平均每地区 {avg:,.0f} 元")

    ax.set_title("各地区消费金额分布（按购买记录归属地）", fontsize=14)
    ax.set_xlabel("消费金额（元）\n注：地区取自每条行为日志的 city 字段，一条记录只算一个地区")
    ax.set_ylabel("地区")
    ax.set_xlim(0, vmax * 1.40)          # 右侧留白放标注
    ax.grid(axis="x", alpha=0.3, linestyle="--")
    ax.legend(loc="lower right")

    return save_fig(fig, out_dir, "region_distribution.png")


def plot_purchase_frequency(freq: pd.DataFrame, out_dir):
    """购买次数分档：柱子是人数，红线是这一档的人均消费（双纵轴）。"""
    labels = freq["freq"].tolist()
    users = freq["users"].tolist()
    ratios = freq["ratio"].tolist()
    spend = freq["spend_mean"].tolist()

    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.bar(labels, users, color=PALETTE["secondary"], width=0.55)

    for bar, ratio in zip(bars, ratios):
        ax.annotate(f"{int(bar.get_height())} 人\n({ratio:.1%})",
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    textcoords="offset points", xytext=(0, 4),
                    ha="center", fontsize=10)
    ax.set_ylabel("用户数（人）")
    ax.set_ylim(0, max(users) * 1.32)

    # 右轴：这一档的人均消费。两个量纲差太大（人数 vs 元），只能双轴
    ax2 = ax.twinx()
    ax2.plot(labels, spend, "o-", color=PALETTE["accent"], linewidth=2, markersize=7)
    for x, y in zip(labels, spend):
        ax2.annotate(f"人均 {y:,.0f} 元", (x, y), textcoords="offset points",
                     xytext=(0, 11), ha="center", fontsize=9, color=PALETTE["accent"])
    ax2.set_ylabel("本档人均消费（元）", color=PALETTE["accent"])
    ax2.set_ylim(0, max(spend) * 1.38 if max(spend) else 1)
    ax2.tick_params(axis="y", colors=PALETTE["accent"])

    ax.set_title("用户购买次数分布（柱子=人数，折线=人均消费）", fontsize=14)
    ax.set_xlabel("每人购买次数（分档）")
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    return save_fig(fig, out_dir, "purchase_frequency.png")
