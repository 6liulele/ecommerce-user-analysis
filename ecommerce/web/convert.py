# -*- coding: utf-8 -*-
"""pandas / numpy → 能直接 JSON 化的原生类型。

不转会抛 TypeError: Object of type int64 is not JSON serializable；
顺手把 NaN 变 null（前端拿到 NaN 会画崩）、日期变 "2025-07-01"。"""

from __future__ import annotations

import math
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd


def native(value):
    """把一个值转成 Python 原生类型。"""
    if value is None:
        return None
    if isinstance(value, np.bool_):
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        number = float(value)
        return None if math.isnan(number) else round(number, 4)
    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, float):
        return None if math.isnan(value) else value
    return value


def records(df: pd.DataFrame) -> list:
    """DataFrame → [{列名: 值}, ...]。"""
    return [{str(key): native(val) for key, val in row.items()}
            for row in df.to_dict("records")]


def series_points(series: pd.Series) -> list:
    """Series（索引通常是日期）→ [{date, value}, ...]。"""
    return [{"date": native(idx), "value": native(val)} for idx, val in series.items()]
