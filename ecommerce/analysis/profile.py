# -*- coding: utf-8 -*-
"""
导出层：用户画像宽表 + 两个 CSV 落盘。

这是最终交给老师看的表，所以列名全部用中文。
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..config import ENCODING, LEVEL_ORDER


def build_user_profile(base: pd.DataFrame, rfm: pd.DataFrame,
                       prefer: pd.Series | None) -> pd.DataFrame:
    """把所有信息拼成"每个用户一行"的宽表：基础信息 + RFM + 层级 + 偏好标签。"""
    profile = base.join(
        rfm[["last_buy", "R", "F", "M", "R_score", "F_score", "M_score",
             "rfm_total", "user_level"]],
        how="left",
    )

    # 没买过的人没有层级，补成"未购买用户"
    profile["user_level"] = profile["user_level"].fillna("未购买用户")
    # F/M 是计数和金额，没买过就是 0，补 0 比留空合理
    profile["F"] = profile["F"].fillna(0)
    profile["M"] = profile["M"].fillna(0.0)

    # 左连接会让整数列出现空值，pandas 自动转成浮点（0 变 0.0）。
    # 这里转回可空整数，导出的 CSV 才是 0、10 而不是 0.0、10.0。
    profile["R"] = profile["R"].astype("Int64")
    profile["F"] = profile["F"].astype("Int64")

    # index.map(Series)：拿用户号去偏好表里查，查到就贴过来
    if prefer is not None and len(prefer):
        profile["prefer_category"] = profile.index.map(prefer)
    else:
        profile["prefer_category"] = pd.NA
    profile["prefer_category"] = profile["prefer_category"].fillna("无购买记录")

    # 内部用英文顺手，导出的表里用中文更易读
    profile = profile.rename(columns={
        "total_records": "行为记录数",
        "last_active": "最近活跃时间",
        "last_buy": "最近购买时间",
        "R": "R_最近购买间隔天数",
        "F": "F_购买次数",
        "M": "M_消费总额",
        "R_score": "R_评分",
        "F_score": "F_评分",
        "M_score": "M_评分",
        "rfm_total": "RFM_总分",
        "user_level": "用户分层",
        "prefer_category": "消费偏好类别",
    })

    profile = profile.reset_index()

    # 按层级顺序排，同层级内按消费金额从高到低。
    # 做法：层名映射成序号（高价值=0 … 未购买=5），排完再删掉这列。
    level_rank = {lv: i for i, lv in enumerate(LEVEL_ORDER)}
    profile["_order"] = profile["用户分层"].map(level_rank).fillna(99)
    profile = profile.sort_values(["_order", "M_消费总额"], ascending=[True, False])
    profile = profile.drop(columns="_order")

    return profile.reset_index(drop=True)


def save_profile(profile: pd.DataFrame, path) -> Path:
    """画像表写成 CSV。

    导出前两件事：
        1. 时间列转字符串（CSV 只能存文本）
        2. 金额保留两位小数
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    export = profile.copy()
    if "最近活跃时间" in export:
        export["最近活跃时间"] = export["最近活跃时间"].dt.strftime("%Y-%m-%d %H:%M:%S")
    if "最近购买时间" in export:
        export["最近购买时间"] = export["最近购买时间"].dt.strftime("%Y-%m-%d %H:%M:%S")
    export["M_消费总额"] = export["M_消费总额"].round(2)

    export.to_csv(path, index=False, encoding=ENCODING)
    return path


def save_slot_daily(daily: pd.DataFrame, path) -> Path:
    """每天 × 每时段在线人数明细写成 CSV。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(path, encoding=ENCODING, date_format="%Y-%m-%d")
    return path
