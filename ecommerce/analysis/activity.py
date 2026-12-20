# -*- coding: utf-8 -*-
"""任务一：用户活跃情况 —— DAU、行为类型分布、每人行为条数、活跃度分档。"""

from __future__ import annotations

import pandas as pd

from ..config import ACTION_CN, ACTIVITY_BINS, ACTIVITY_LABELS


def daily_active_users(df: pd.DataFrame) -> pd.Series:
    """每日活跃用户数（DAU）。

    口径：某一天里出现过任意行为的有几个人。
    同一个人一天买 3 次，DAU 只算 1 —— 所以用 nunique()（去重计数），不是 count()。
    """
    dau = df.groupby("date")["user_id"].nunique().sort_index()
    dau.index.name = "date"
    dau.name = "dau"
    return dau


def action_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """三类行为各有几条记录、占比多少。

    value_counts() 统计一列里每个值出现了几次，并按次数从多到少排好。
    """
    counts = df["action"].value_counts()
    total = int(counts.sum())

    result = pd.DataFrame({"action": counts.index, "count": counts.values})
    result["action_cn"] = result["action"].map(ACTION_CN)
    result["ratio"] = result["count"] / total if total else 0.0
    return result.reset_index(drop=True)


def user_activity(df: pd.DataFrame) -> pd.Series:
    """每位用户的行为记录数，从多到少排。groupby + size = 每人几行。"""
    return df.groupby("user_id").size().sort_values(ascending=False)


def user_activity_summary(df: pd.DataFrame) -> dict:
    """人均、中位数、最多、最少 —— 概括"大家有多活跃"。"""
    act = user_activity(df)
    return {
        "users": int(act.size),
        "mean": float(act.mean()),
        "median": float(act.median()),
        "max": int(act.max()),
        "min": int(act.min()),
        "top_user": int(act.index[0]),
        "top_count": int(act.iloc[0]),
    }


def user_activity_segments(df: pd.DataFrame) -> pd.DataFrame:
    """把用户按行为条数分档，看每档多少人。

    pd.cut 按"数值区间"切（0-10、11-50、51-100、100+），
    和 qcut 的"按人数等分"不同 —— 这里要的是固定区间。
    """
    act = user_activity(df)
    seg = pd.cut(act, bins=ACTIVITY_BINS, labels=ACTIVITY_LABELS, right=True)

    # reindex 保证 0 人的档位也出现在结果里，不会凭空少一行
    counts = seg.value_counts().reindex(ACTIVITY_LABELS, fill_value=0)

    result = pd.DataFrame({"segment": ACTIVITY_LABELS, "users": counts.values})
    result["ratio"] = result["users"] / result["users"].sum()
    return result
