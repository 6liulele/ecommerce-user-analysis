# -*- coding: utf-8 -*-
"""
任务二：RFM 用户价值分层。

R = Recency   最近一次消费距今多久  → 越近越值钱
F = Frequency 消费了多少次          → 越多越值钱
M = Monetary  一共花了多少钱        → 越多越值钱
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from ..config import LEVEL_ORDER, RFM_BINS, SNAPSHOT_DATE


def score_column(series: pd.Series, higher_is_better: bool = True,
                 q: int = RFM_BINS) -> pd.Series:
    """把一列指标转成 1~q 分。

    用分位数法而不是"数值 ÷ 最大值"：后者会让大多数人挤在低分区。
    先 rank() 再 qcut：数值大量重复时分位点会撞车，先给唯一名次就一定能切得等量。"""
    if len(series) < q:
        # 人数不足，切不出 q 段，统一给中间分
        return pd.Series(3, index=series.index, dtype="Int64")

    ranks = series.rank(method="first", ascending=higher_is_better)     #先将数据按升序或降序排列   method="first":有相同数据按照原始顺序
    return pd.Series(pd.qcut(ranks, q=q, labels=False) + 1,
                     index=series.index, dtype="Int64")


def classify_level(row) -> str:
    """按 R/F/M 三个分数判层级，顺序从"最特殊"往下筛：
    三项都高→高价值；R 低→流失风险；R 高→潜力；F 或 M 较高→一般；其余→低价值。"""
    r, f, m = row["R_score"], row["F_score"], row["M_score"]

    if pd.isna(r):
        return "未购买用户"

    if r >= 4 and f >= 4 and m >= 4:
        return "高价值用户"
    if r <= 2 and (f >= 3 or m >= 3):
        return "流失风险用户"
    if r >= 4:
        return "潜力用户"
    if f >= 3 or m >= 3:
        return "一般用户"
    return "低价值用户"


def rfm_table(buy: pd.DataFrame, snapshot: datetime = SNAPSHOT_DATE) -> pd.DataFrame:
    """每个已购买用户一行：R/F/M 指标 + 分数 + 层级。

    参数 buy 是"只有购买行"的 DataFrame，不是全部行为。
    """
    rfm = buy.groupby("user_id").agg(
        last_buy=("timestamp", "max"),    # 最后一次购买时间
        F=("timestamp", "size"),          # 购买记录条数
        M=("amount", "sum"),              # 金额累加
    )

    # R = 截止日 - 最后一次购买日；clip(lower=0) 防止出现负数
    rfm["R"] = (pd.Timestamp(snapshot) - rfm["last_buy"]).dt.days
    rfm["R"] = rfm["R"].clip(lower=0)

    rfm["R_score"] = score_column(rfm["R"], higher_is_better=False)
    rfm["F_score"] = score_column(rfm["F"], higher_is_better=True)
    rfm["M_score"] = score_column(rfm["M"], higher_is_better=True)

    rfm["rfm_total"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]

    # apply(axis=1) = 一行一行地调 classify_level，把返回的标签填进新列
    rfm["user_level"] = rfm.apply(classify_level, axis=1)
    return rfm


def level_distribution(rfm: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """每个层级多少人、占全部用户多少比例。

    "未购买用户"不在 rfm 表里（没买过就没参与计算），
    所以用"总人数 - 已购买人数"倒算。
    """
    total_users = int(df["user_id"].nunique())

    bought = rfm["user_level"].value_counts()
    counts = {level: int(bought.get(level, 0)) for level in LEVEL_ORDER[:-1]}
    counts["未购买用户"] = total_users - int(len(rfm))

    result = pd.DataFrame({
        "level": LEVEL_ORDER,
        "users": [counts[lv] for lv in LEVEL_ORDER],
    })
    result["ratio"] = result["users"] / total_users
    return result
