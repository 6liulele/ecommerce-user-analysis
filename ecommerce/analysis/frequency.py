# -*- coding: utf-8 -*-
"""
购买次数分布：每人买了几次（就是 RFM 里的 F），看人数和人均消费。

为什么分档，而不直接画 1 次、2 次、3 次……的逐条柱子：
    单次人数太少，柱子高矮差一大截多半是随机波动，读不出规律。
    按 config.FREQ_BINS 归成 4 档，每档样本足够，才看得出"形状"。
"""

from __future__ import annotations

import pandas as pd

from ..config import FREQ_BINS, FREQ_LABELS


def purchase_frequency(buy: pd.DataFrame) -> pd.DataFrame:
    """按"每人购买次数"分档统计。

    返回列：freq / users / ratio / spend_mean / spend_total / spend_ratio"""
    per_user = buy.groupby("user_id")["amount"].agg(times="size", spend="sum")
    bins = pd.cut(per_user["times"], FREQ_BINS, labels=FREQ_LABELS)

    total_users = len(per_user)
    total_amount = float(per_user["spend"].sum())

    rows = []
    for label in FREQ_LABELS:
        part = per_user[bins == label]
        spend = float(part["spend"].sum())
        rows.append({
            "freq": label,
            "users": int(len(part)),
            "ratio": len(part) / total_users if total_users else 0.0,
            "spend_mean": float(part["spend"].mean()) if len(part) else 0.0,
            "spend_total": spend,
            "spend_ratio": spend / total_amount if total_amount else 0.0,
        })
    return pd.DataFrame(rows)
