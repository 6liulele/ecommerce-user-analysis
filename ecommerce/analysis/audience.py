# -*- coding: utf-8 -*-
"""
任务四：不同用户群体对比（性别 / 年龄 / 转化率）。

这里有一个关键前提：用户的性别、年龄、城市要"每人一个值"。
但原始日志是每生成一行就随机取一次，同一个人在不同记录里可能是男也可能是女。
所以先有 user_base() 把每个人收敛成一个代表值，后面所有群体对比都基于它。
"""

from __future__ import annotations

import pandas as pd

from ..config import ACTION_CN, AGE_BINS, AGE_LABELS


def mode_or_first(series: pd.Series):
    """取出现次数最多的值；并列时取整列中先出现的那个。

    【为什么不用 pandas 自带的 mode()】
        mode() 并列时会按大小排序返回最小的那个。
        年龄并列次数相同时，它永远返回最小值，结果所有人的年龄被拉低
        （实测 <18 岁会冒出 59 人）。这里自己实现"先出现的优先"，避免偏向。
    """
    counts = series.value_counts(dropna=True)
    if counts.empty:
        return series.iloc[0]

    candidates = set(counts[counts == counts.max()].index)

    for value in series:
        if value in candidates:
            return value
    return series.iloc[0]


def user_base(df: pd.DataFrame) -> pd.DataFrame:
    """每个用户一行：性别、年龄、城市、行为条数、最后活跃时间。"""
    base = df.groupby("user_id").agg(
        gender=("gender", mode_or_first),
        age=("age", mode_or_first),
        city=("city", mode_or_first),
        total_records=("user_id", "size"),      # 这个人一共几条行为
        last_active=("timestamp", "max"),       # 最后一次行为时间
    )
    base["age"] = base["age"].astype("Int64")
    return base


def gender_compare(buy: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """男女购买力对比：人数、消费总额、人均、购买渗透率。

    性别用用户级代表值，保证每个人只被算进一边，不会一个人算两次。
    """
    # 每个用户的累计消费和购买次数
    per_user = buy.groupby("user_id")["amount"].agg(消费金额="sum", 购买次数="size")

    # join：以用户表为主体，把消费数据贴上去；没买过的会是 NaN
    merged = base.join(per_user, how="left")
    merged["是否购买"] = merged["消费金额"].notna()   # 有金额 = 买过

    result = (
        merged.groupby("gender")
        .agg(
            用户总数=("是否购买", "size"),
            购买人数=("是否购买", "sum"),     # True 当 1 加起来
            消费总额=("消费金额", "sum"),
        )
        .reset_index()
    )

    result["购买人数"] = result["购买人数"].astype(int)
    result["消费总额"] = result["消费总额"].fillna(0.0)

    # 人均消费 = 总额 ÷ 购买人数；分母为 0 时给 0，避免除零
    result["人均消费"] = result.apply(
        lambda r: r["消费总额"] / r["购买人数"] if r["购买人数"] else 0.0, axis=1
    )
    result["购买渗透率"] = result["购买人数"] / result["用户总数"]

    result = result.rename(columns={"gender": "性别"})
    return result.sort_values("性别").reset_index(drop=True)


def age_compare(buy: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """各年龄段：人数、购买人数、消费金额、人均。"""
    users = base.copy()
    users["age_segment"] = pd.cut(users["age"], bins=AGE_BINS, labels=AGE_LABELS)

    per_user = buy.groupby("user_id").agg(
        消费金额=("amount", "sum"), 购买次数=("amount", "size")
    )
    merged = users.join(per_user, how="left")
    merged["是否购买"] = merged["消费金额"].notna()

    # observed=False：某个年龄段一个人都没有时，也保留这一行显示 0
    result = (
        merged.groupby("age_segment", observed=False)
        .agg(
            用户数=("是否购买", "size"),
            购买人数=("是否购买", "sum"),
            消费金额=("消费金额", "sum"),
            购买次数=("购买次数", "sum"),
        )
        .reset_index()
    )

    result["购买人数"] = result["购买人数"].astype(int)
    result["消费金额"] = result["消费金额"].fillna(0.0)
    result["购买次数"] = result["购买次数"].fillna(0).astype(int)
    result["人均消费"] = result.apply(
        lambda r: r["消费金额"] / r["购买人数"] if r["购买人数"] else 0.0, axis=1
    )
    return result


def conversion_by_user(df: pd.DataFrame, buy: pd.DataFrame):
    """用户转化：浏览/加购/购买各多少人，以及环节转化率。

    这是"人数"口径，不是"订单"口径 —— 同一个人浏览 100 次也只算 1 人。
    日志里没有会话和订单编号，做不了严格漏斗，这是数据条件决定的。

    返回 (各环节人数表, 转化率表)。
    """
    users = {
        "view": set(df.loc[df["action"] == "view", "user_id"]),
        "add_cart": set(df.loc[df["action"] == "add_cart", "user_id"]),
        "purchase": set(buy["user_id"]),
    }

    rows = [
        {"action": a, "action_cn": ACTION_CN[a], "users": len(users[a])}
        for a in ("view", "add_cart", "purchase")
    ]

    total = int(df["user_id"].nunique())
    counts = pd.DataFrame(rows)
    counts["占全部用户"] = counts["users"] / total if total else 0.0

    ratios = pd.DataFrame([
        {"环节": "浏览 → 加购",
         "比例": len(users["add_cart"]) / len(users["view"]) if users["view"] else 0},
        {"环节": "加购 → 购买",
         "比例": len(users["purchase"]) / len(users["add_cart"]) if users["add_cart"] else 0},
        {"环节": "浏览 → 购买",
         "比例": len(users["purchase"]) / len(users["view"]) if users["view"] else 0},
    ])

    return counts, ratios
