# -*- coding: utf-8 -*-
"""
数据概览：几条描述性数字，报告开头和看板 KPI 都用它。
"""

from __future__ import annotations

import pandas as pd


def overview(df: pd.DataFrame, buy: pd.DataFrame, product: pd.DataFrame | None) -> dict:
    """汇总记录数、用户数、天数、购买条数等基础指标。"""
    info = {
        "records": len(df),
        "start": df["timestamp"].min(),
        "end": df["timestamp"].max(),
        "days": int(df["date"].nunique()),
        "users": int(df["user_id"].nunique()),
        "skus": int(df["sku_id"].nunique()),
        "buy_records": len(buy),
        "buy_users": int(buy["user_id"].nunique()),
    }

    # 商品表体检：为任务三的 merge 提前确认"能不能对上号"
    if product is not None:
        info["product_rows"] = len(product)
        info["product_cats"] = product["category"].nunique()

        df_skus = set(df["sku_id"].dropna().unique())
        prod_skus = set(product["sku_id"].unique())
        info["sku_matched"] = len(df_skus & prod_skus)
        info["sku_total"] = len(df_skus)
        info["match_rate"] = (info["sku_matched"] / info["sku_total"]
                              if info["sku_total"] else 0.0)
    return info
