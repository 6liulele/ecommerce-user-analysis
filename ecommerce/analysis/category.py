# -*- coding: utf-8 -*-
"""
任务三：商品消费偏好。

流程：先给每条购买记录贴上商品类别（merge 商品表），
      再按类别汇总、按用户打偏好标签、做层级×类别交叉表。
"""

from __future__ import annotations

import pandas as pd

from ..config import LEVEL_ORDER

# 商品表里要带的列
_PRODUCT_COLS = ["sku_id", "product_name", "category"]


def purchase_with_category(buy: pd.DataFrame, product: pd.DataFrame | None):
    """把购买记录和商品表关联，让每条记录都带上"商品类别"。

    merge 相当于 Excel 的 VLOOKUP。
    how="left" 表示以左边（购买记录）为准：左边每条都保留，右边查不到的填 NaN。
    """
    if product is None:
        return None
    return buy.merge(product[_PRODUCT_COLS], on="sku_id", how="left")


def category_preference(merged):
    """整体来看：每个类别被买了多少次、花了多少钱、多少人来买。"""
    if merged is None or merged.empty:
        return None

    result = (
        merged.groupby("category")
        .agg(
            购买次数=("sku_id", "size"),        # 这个类别有多少条购买记录
            消费金额=("amount", "sum"),        # 合计金额
            购买人数=("user_id", "nunique"),   # 有多少不同的买家
        )
        .sort_values("消费金额", ascending=False)   # 按金额从高到低
        .reset_index()
    )

    total = result["消费金额"].sum()
    result["金额占比"] = result["消费金额"] / total if total else 0.0
    return result


def user_prefer_category(merged) -> pd.Series:
    """给每个用户打一个"最常买哪类"的标签。

    口径：累计消费金额最高的类别；金额并列比购买次数，仍并列取先出现的。"""
    if merged is None or merged.empty:
        return pd.Series(dtype="object")

    grouped = (
        merged.groupby(["user_id", "category"])
        .agg(amount=("amount", "sum"), cnt=("amount", "size"))
        .reset_index()
    )
    grouped = grouped.sort_values(
        ["user_id", "amount", "cnt"], ascending=[True, False, False]
    )

    # drop_duplicates 每个用户只留第一行；set_index 方便后面按用户号查标签
    return grouped.drop_duplicates("user_id").set_index("user_id")["category"]


def level_category_pivot(merged, rfm: pd.DataFrame):
    """"用户层级 × 商品类别"交叉表，格子里是消费金额。

    一眼看出"高价值用户主要买什么""低价值用户买不买美妆"。
    """
    if merged is None or merged.empty:
        return None

    # 先把每个用户的层级贴到购买记录上
    tagged = merged.merge(rfm[["user_level"]], left_on="user_id",
                          right_index=True, how="left")

    pivot = pd.pivot_table(
        tagged,
        index="user_level",
        columns="category",
        values="amount",
        aggfunc="sum",
        fill_value=0,
    )

    # 层级按固定顺序排，别让 pandas 按拼音乱排
    ordered = [lv for lv in LEVEL_ORDER if lv in pivot.index]
    return pivot.reindex(ordered)
