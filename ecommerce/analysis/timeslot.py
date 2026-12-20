# -*- coding: utf-8 -*-
"""
各时段在线人数：一天切成三段，看每段平均有多少人在线。

"在线"的定义：这一时段里只要有一条记录（浏览/加购/购买都算）就算在线；
同一人在同一时段有多条记录只算 1 个人。
"""

from __future__ import annotations

import pandas as pd

from ..config import TIME_SLOT_BINS, TIME_SLOT_LABELS


def _add_slot(df: pd.DataFrame) -> pd.DataFrame:
    """给每条记录贴上时段标签。

    pd.cut 把 0~23 小时装进三个区间。right=True 是左开右闭：
    小时 8 落进 (7,15]，也就是 08:00-16:00，符合直觉。
    """
    slot = pd.cut(df["hour"], bins=TIME_SLOT_BINS, labels=TIME_SLOT_LABELS, right=True)
    return df.assign(slot=slot)


def time_slot_long(df: pd.DataFrame) -> pd.DataFrame:
    """长表：一行一个"日期 + 时段"组合，记录该组合的在线人数。

    observed=True 表示只算数据里真实出现过的组合；
    不加这个参数，pandas 会把三个时段标签铺满每一天，凭空造出没人来的格子。
    """
    tmp = _add_slot(df)
    return (
        tmp.groupby(["date", "slot"], observed=True)["user_id"]
        .nunique()
        .rename("online")
        .reset_index()
    )


def time_slot_daily(df: pd.DataFrame) -> pd.DataFrame:
    """宽表：行是日期，列是三个时段，格子是当天该时段的在线人数。

    这就是导出的 time_slot_daily.csv 的内容。
    """
    long = time_slot_long(df)
    wide = (
        long.pivot(index="date", columns="slot", values="online")
        .reindex(columns=TIME_SLOT_LABELS)     # 固定列顺序
        .fillna(0)
        .astype(int)
    )
    wide.index.name = "date"
    return wide


def time_slot_online(df: pd.DataFrame) -> pd.DataFrame:
    """汇总表：每个时段一行，给出日均、最高、最低、累计人次、占比。

    【为什么不能把三段人次相加当总人数】
        一个人可以同一天既上午来、又晚上来，三段会各算他一次。
        所以同时给"累计人次"和"去重人数"两个口径，别混着用。
    """
    tmp = _add_slot(df)
    daily = time_slot_long(df)

    all_users = int(df["user_id"].nunique())
    rows = []
    for name in TIME_SLOT_LABELS:
        part = daily.loc[daily["slot"] == name, "online"]
        users = int(tmp.loc[tmp["slot"] == name, "user_id"].nunique())
        rows.append({
            "slot": name,
            "uniq_users": users,                  # 跨全部日期去重后，来过多少人
            "visits": int(part.sum()),            # 累计人次
            "daily_mean": float(part.mean()),     # 平均每天多少人
            "daily_max": int(part.max()),
            "daily_min": int(part.min()),
            "days": int(len(part)),
            "users_ratio": users / all_users if all_users else 0.0,
        })

    result = pd.DataFrame(rows)
    total_visits = int(result["visits"].sum())
    result["visits_ratio"] = result["visits"] / total_visits if total_visits else 0.0
    return result
