# -*- coding: utf-8 -*-
"""地域分布：每个地区产生了多少行为、花了多少钱。

口径：地区取自每条日志自带的 city 字段，一条记录只算一个地区。
同一用户会散落在多个地区，所以统计的是"地区产生多少"，不是"地区有多少人"。"""

from __future__ import annotations

import pandas as pd


def region_distribution(df: pd.DataFrame, buy: pd.DataFrame) -> pd.DataFrame:
    """每个地区一行，按消费金额降序。

    参数：df=全部行为（数条数）、buy=只看购买（算金额）
    返回列：region / records / records_ratio / buy_records / amount / amount_ratio / aov"""
    records = df.groupby("city").size()
    paid = buy.groupby("city")["amount"].agg(["size", "sum"])

    result = pd.DataFrame({
        "region": records.index,
        "records": records.values,
    })
    order = result["region"]
    result["buy_records"] = paid["size"].reindex(order).fillna(0).astype(int).values
    result["amount"] = paid["sum"].reindex(order).fillna(0.0).values
    result = result.sort_values("amount", ascending=False).reset_index(drop=True)

    total_records = int(result["records"].sum())
    total_amount = float(result["amount"].sum())
    result["records_ratio"] = result["records"] / total_records if total_records else 0.0
    result["amount_ratio"] = result["amount"] / total_amount if total_amount else 0.0

    # 客单价：金额除以购买笔数。笔数为 0 时给 0，别除出 inf
    result["aov"] = [
        (amt / cnt) if cnt else 0.0
        for amt, cnt in zip(result["amount"], result["buy_records"])
    ]
    return result
