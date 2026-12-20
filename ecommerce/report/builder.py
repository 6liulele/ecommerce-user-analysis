# -*- coding: utf-8 -*-
"""文字报告生成：一行行往列表里塞字符串，最后用换行连成整篇 txt。

pad() 要自己写：中文一个字符占两个英文宽度，str.ljust() 补出来的表格会歪。"""

from __future__ import annotations

import unicodedata

from ..config import (
    LEVEL_ORDER, RFM_BINS, SNAPSHOT_DATE,
)


def display_width(text: str) -> int:
    """算一个字符串在等宽字体下占几个字符位置。

    规则：全角字符（中文、全角标点）算 2，半角算 1。
    unicodedata.east_asian_width 返回 'W'（宽）/'F'（全角）/'A'（模糊）/'H'/'N'。
    """
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in str(text))


def pad(text, width: int, align: str = "left") -> str:
    """按显示宽度把文字补到指定宽度。"""
    text = str(text)
    space = max(0, width - display_width(text))
    return (" " * space + text) if align == "right" else (text + " " * space)


def _section(lines: list, title: str) -> None:
    lines.append("")
    lines.append(title)
    lines.append("-" * 74)


def build_report(ctx: dict) -> str:
    """根据流水线算好的结果，拼出整篇报告。返回字符串。

    报告正文一共 7 章，这里就是 7 次调用，顺序 = 报告里的章节顺序。
    每章一个函数、函数名就是章名：要改第三章，直接找 _sec_slot，
    不用在两百行里翻。
    """
    lines: list[str] = []
    lines.append("=" * 74)
    lines.append("              电商用户行为分析与画像系统  数据报告")
    lines.append("                         V3.0")
    lines.append("=" * 74)

    _sec_overview(lines, ctx["info"])
    _sec_activity(lines, ctx["dau"], ctx["info"], ctx["dist"],
                  ctx["act_summary"], ctx["segments"])
    _sec_slot(lines, ctx["slot"])
    _sec_rfm(lines, ctx["rfm"], ctx["levels"], ctx["freq"], ctx["info"])
    _sec_category(lines, ctx.get("cat"), ctx.get("prefer"))
    _sec_audience(lines, ctx["gender"], ctx["age"], ctx["region"],
                  ctx["conv"], ctx["ratios"])
    _sec_output(lines, ctx["profile"])

    lines.append("")
    lines.append("=" * 74)
    lines.append("报告结束")
    lines.append("=" * 74)
    return "\n".join(lines)


def _sec_overview(lines: list, info: dict):
    """第一章：记录数、时间范围、用户数、商品表匹配率。"""
    _section(lines, "一、数据概览")
    lines.append(f"行为记录数：{info['records']:,} 条")
    lines.append(f"时间范围：{info['start']:%Y-%m-%d} 至 {info['end']:%Y-%m-%d}")
    lines.append(f"覆盖天数：{info['days']} 天")
    lines.append(f"去重用户数：{info['users']} 人")
    lines.append(f"涉及商品数：{info['skus']} 个")
    lines.append(f"购买记录数：{info['buy_records']:,} 条，购买用户 {info['buy_users']} 人")
    if "product_rows" in info:
        lines.append(f"商品信息表：{info['product_rows']} 个 SKU，{info['product_cats']} 个类别")
        lines.append(f"商品表匹配：{info['sku_matched']}/{info['sku_total']} 个 SKU"
                     f"（匹配率 {info['match_rate']:.2%}）")


def _sec_activity(lines: list, dau, info: dict, dist, act_summary: dict, segments):
    """第二章：DAU 前 5 日、DAU 整体、行为占比、活跃度分档。"""
    _section(lines, "二、任务一：用户活跃情况")
    lines.append("（一）统计周期前 5 日 DAU")
    lines.append("")
    lines.append(pad("日期", 14) + pad("活跃用户数", 14, "right") + pad("占全部用户比例", 18, "right"))
    for date, value in dau.head(5).items():
        ratio = value / info["users"] if info["users"] else 0
        lines.append(pad(f"{date:%Y-%m-%d}", 14) + pad(int(value), 14, "right")
                     + pad(f"{ratio:.2%}", 18, "right"))

    lines.append("")
    lines.append("（二）DAU 整体情况")
    lines.append(f"统计天数：{len(dau)} 天")
    lines.append(f"日均 DAU：{dau.mean():.1f} 人")
    lines.append(f"DAU 峰值：{int(dau.max())} 人（{dau.idxmax():%Y-%m-%d}）")
    lines.append(f"DAU 谷值：{int(dau.min())} 人（{dau.idxmin():%Y-%m-%d}）")

    lines.append("")
    lines.append("（三）三类行为的记录数与占比")
    lines.append("")
    lines.append(pad("行为类型", 26) + pad("记录数", 12, "right") + pad("占比", 10, "right"))
    for _, row in dist.iterrows():
        lines.append(pad(f"{row['action_cn']}（{row['action']}）", 26)
                     + pad(f"{int(row['count']):,}", 12, "right")
                     + pad(f"{row['ratio']:.2%}", 10, "right"))

    lines.append("")
    lines.append("（四）用户活跃程度")
    lines.append(f"人均行为记录数：{act_summary['mean']:.2f} 条")
    lines.append(f"中位数：{act_summary['median']:.1f} 条")
    lines.append(f"最活跃用户：{act_summary['top_user']}（{act_summary['top_count']} 条）")
    lines.append("")
    lines.append(pad("活跃度档位", 16) + pad("用户数", 12, "right") + pad("占比", 10, "right"))
    for _, row in segments.iterrows():
        lines.append(pad(row["segment"], 16) + pad(int(row["users"]), 12, "right")
                     + pad(f"{row['ratio']:.2%}", 10, "right"))


def _sec_slot(lines: list, slot):
    """第三章：口径说明 + 三时段表格 + 最活跃/最冷清时段。"""
    _section(lines, "三、每天各时段的在线人数")
    lines.append("口径：该时段内只要有一条行为（浏览/加购/购买）就算在线；")
    lines.append("      同一人在同一时段有多条记录只算 1 人；下面给的是逐日平均。")
    lines.append("")
    lines.append(pad("时间段", 14) + pad("日均在线", 11, "right")
                 + pad("单日最高", 11, "right") + pad("单日最低", 11, "right")
                 + pad("累计人次", 11, "right") + pad("人次占比", 11, "right"))
    for _, row in slot.iterrows():
        lines.append(pad(row["slot"], 14)
                     + pad(f"{row['daily_mean']:.1f}", 11, "right")
                     + pad(int(row["daily_max"]), 11, "right")
                     + pad(int(row["daily_min"]), 11, "right")
                     + pad(f"{int(row['visits']):,}", 11, "right")
                     + pad(f"{row['visits_ratio']:.2%}", 11, "right"))

    peak = slot.loc[slot["daily_mean"].idxmax()]
    cold = slot.loc[slot["daily_mean"].idxmin()]
    lines.append("")
    lines.append(f"最活跃时段：{peak['slot']}（日均 {peak['daily_mean']:.1f} 人）")
    lines.append(f"最冷清时段：{cold['slot']}（日均 {cold['daily_mean']:.1f} 人）")
    lines.append("说明：同一用户同一天可能出现在两个时段，三段「累计人次」相加")
    lines.append("      不等于去重总人数；逐日明细见 time_slot_daily.csv。")


def _sec_rfm(lines: list, rfm, levels, freq, info: dict):
    """第四章：RFM 口径、R/F/M 取值范围、各层级人数、购买次数分布。"""
    _section(lines, "四、任务二：RFM 用户价值分层")
    lines.append(f"统计截止日：{SNAPSHOT_DATE:%Y-%m-%d}")
    lines.append("指标口径：R=最近购买距截止日天数，F=购买行为记录数，M=累计购买金额")
    lines.append(f"评分方法：R/F/M 各自用分位数法转为 1~{RFM_BINS} 分，R 越小得分越高")
    lines.append(f"参与评分用户：{len(rfm)} 人（发生过购买）；"
                 f"未购买用户 {info['users'] - len(rfm)} 人单独统计，不参与评分")
    lines.append("")
    lines.append(pad("指标", 10) + pad("最小值", 12, "right")
                 + pad("平均值", 12, "right") + pad("最大值", 12, "right"))
    for col in ("R", "F", "M"):
        s = rfm[col]
        lines.append(pad(col, 10) + pad(f"{s.min():.2f}", 12, "right")
                     + pad(f"{s.mean():.2f}", 12, "right") + pad(f"{s.max():.2f}", 12, "right"))

    lines.append("")
    lines.append("各用户层级人数与占比")
    lines.append("")
    lines.append(pad("用户层级", 18) + pad("人数", 10, "right") + pad("占比", 10, "right"))
    for _, row in levels.iterrows():
        lines.append(pad(row["level"], 18) + pad(int(row["users"]), 10, "right")
                     + pad(f"{row['ratio']:.2%}", 10, "right"))

    lines.append("")
    lines.append("（三）每人购买次数分布（RFM 里的 F，分档统计）")
    lines.append(f"参与购买的用户：{int(freq['users'].sum())} 人")
    lines.append("")
    lines.append(pad("购买次数", 14) + pad("人数", 10, "right")
                 + pad("占比", 10, "right") + pad("人均消费", 14, "right"))
    for _, row in freq.iterrows():
        lines.append(pad(row["freq"], 14) + pad(int(row["users"]), 10, "right")
                     + pad(f"{row['ratio']:.2%}", 10, "right")
                     + pad(f"{row['spend_mean']:,.0f}", 14, "right"))


def _sec_category(lines: list, cat, prefer):
    """第五章：整体类别偏好 + 用户主要偏好类别；商品表缺失时给一句说明。"""
    _section(lines, "五、任务三：用户商品消费偏好")
    if cat is not None:
        lines.append("（一）整体类别偏好（按消费金额降序）")
        lines.append("")
        lines.append(pad("商品类别", 14) + pad("消费金额", 14, "right")
                     + pad("购买次数", 12, "right") + pad("购买人数", 12, "right")
                     + pad("金额占比", 12, "right"))
        for _, row in cat.iterrows():
            lines.append(pad(row["category"], 14)
                         + pad(f"{row['消费金额']:,.2f}", 14, "right")
                         + pad(int(row["购买次数"]), 12, "right")
                         + pad(int(row["购买人数"]), 12, "right")
                         + pad(f"{row['金额占比']:.2%}", 12, "right"))

        lines.append("")
        lines.append("（二）用户主要消费偏好类别")
        lines.append("")
        if prefer is not None and len(prefer):
            vc = prefer.value_counts()
            total_pref = len(prefer)
            lines.append(pad("商品类别", 14) + pad("人数", 12, "right")
                         + pad("占比", 12, "right"))
            for name, cnt in vc.items():
                lines.append(pad(name, 14) + pad(f"{cnt} 人", 12, "right")
                             + pad(f"{cnt / total_pref:.2%}", 12, "right"))
    else:
        lines.append("商品信息表缺失，本任务已跳过。")


def _sec_audience(lines: list, gender, age, region, conv, ratios):
    """第六章：男女购买力、各年龄段消费、地域分布、转化漏斗。"""
    _section(lines, "六、任务四：不同用户群体对比")
    lines.append("（一）男女购买力")
    lines.append("")
    lines.append(pad("性别", 8) + pad("购买人数", 12, "right") + pad("消费总额", 16, "right")
                 + pad("人均消费", 14, "right") + pad("购买渗透率", 14, "right"))
    for _, row in gender.iterrows():
        lines.append(pad(row["性别"], 8)
                     + pad(int(row["购买人数"]), 12, "right")
                     + pad(f"{row['消费总额']:,.2f}", 16, "right")
                     + pad(f"{row['人均消费']:,.2f}", 14, "right")
                     + pad(f"{row['购买渗透率']:.2%}", 14, "right"))

    lines.append("")
    lines.append("（二）各年龄段消费")
    lines.append("")
    lines.append(pad("年龄段", 12) + pad("购买人数", 12, "right")
                 + pad("消费金额", 16, "right") + pad("人均消费", 14, "right"))
    for _, row in age.iterrows():
        lines.append(pad(row["age_segment"], 12)
                     + pad(int(row["购买人数"]), 12, "right")
                     + pad(f"{row['消费金额']:,.2f}", 16, "right")
                     + pad(f"{row['人均消费']:,.2f}", 14, "right"))

    lines.append("")
    lines.append("（三）地域分布（地区取自每条日志，一条记录只算一个地区）")
    lines.append("")
    lines.append(pad("地区", 10) + pad("行为记录", 12, "right") + pad("购买笔数", 12, "right")
                 + pad("消费金额", 16, "right") + pad("金额占比", 12, "right")
                 + pad("客单价", 12, "right"))
    for _, row in region.iterrows():
        lines.append(pad(row["region"], 10)
                     + pad(int(row["records"]), 12, "right")
                     + pad(int(row["buy_records"]), 12, "right")
                     + pad(f"{row['amount']:,.0f}", 16, "right")
                     + pad(f"{row['amount_ratio']:.2%}", 12, "right")
                     + pad(f"{row['aov']:,.0f}", 12, "right"))

    lines.append("")
    lines.append("（四）用户转化（去重人数口径）")
    lines.append("")
    lines.append(pad("环节", 16) + pad("人数", 10, "right") + pad("占全部用户", 14, "right"))
    for _, row in conv.iterrows():
        lines.append(pad(row["action_cn"], 16) + pad(int(row["users"]), 10, "right")
                     + pad(f"{row['占全部用户']:.2%}", 14, "right"))
    lines.append("")
    for _, row in ratios.iterrows():
        lines.append(pad(row["环节"], 20) + pad(f"{row['比例']:.2%}", 12, "right"))


def _sec_output(lines: list, profile):
    """第七章：画像表行列数 + 各层级人数。"""
    _section(lines, "七、输出物清单")
    lines.append(f"用户画像表：{len(profile)} 行 × {profile.shape[1]} 列")
    lines.append("分层统计：")
    # fill_value=0：某一层一个人都没有时（比如全部用户都买过），
    # reindex 会补 NaN，直接 int() 会炸，所以补 0。
    level_counts = profile["用户分层"].value_counts().reindex(LEVEL_ORDER, fill_value=0)
    for level, cnt in level_counts.items():
        lines.append("  " + pad(level, 16) + pad(f"{int(cnt)} 人", 10, "right"))
