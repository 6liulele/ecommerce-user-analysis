# -*- coding: utf-8 -*-
"""
读取：把 CSV 变成带正确类型的 DataFrame。

V2.0 里这段逻辑写在 load_clean_data / load_product_info 两个函数里，
这里原样搬过来并整理。
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from ..config import ENCODING


def load_clean_data(path) -> pd.DataFrame:
    """读清洗后的行为数据，补三个派生列（date / month / hour）。

    用 Int64（可空整数）而不是 int：int 列一旦有空值会直接报错。"""
    df = pd.read_csv(path, encoding=ENCODING)

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["user_id"] = pd.to_numeric(df["user_id"], errors="coerce").astype("Int64")
    df["age"] = pd.to_numeric(df["age"], errors="coerce").astype("Int64")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").astype(float)

    # 时间解析不了的行直接扔掉，避免后面一条脏数据让整段崩掉
    df = df[df["timestamp"].notna()].copy()

    df["date"] = df["timestamp"].dt.normalize()
    df["month"] = df["timestamp"].dt.to_period("M").astype(str)
    df["hour"] = df["timestamp"].dt.hour

    return df.reset_index(drop=True)


def load_product_info(path) -> pd.DataFrame | None:
    """读商品表。文件不存在就返回 None，下游自己决定是否跳过相关分析。"""
    path = Path(path) if not isinstance(path, Path) else path
    if not path.exists():
        return None
    return pd.read_csv(path, encoding=ENCODING)
