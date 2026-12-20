# -*- coding: utf-8 -*-
"""造数据：生成电商用户行为日志。

用独立的 random.Random(seed)：给定种子 100% 可复现，也不干扰调用方的随机状态。"""

from __future__ import annotations

import csv
import random
import string
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

from ..config import (
    ACTION_LIST, ACTION_WEIGHT, ANOMALY_RATE, CITY_LIST, CITY_WEIGHTS, ENCODING,
    GEN_END_TIME, GEN_START_TIME, LOG_FIELDS, SKU_COUNT, TOTAL_RECORDS, USER_COUNT,
)


def _random_time(rng: random.Random, start: datetime, end: datetime) -> datetime:
    """在 [start, end] 之间均匀随机取一个时间点。

    做法：算出总秒数，随机取一个 0~总秒数 之间的小数，再加到起点上。
    """
    span_seconds = (end - start).total_seconds()
    return start + timedelta(seconds=rng.uniform(0, span_seconds))


def make_record(rng: random.Random, index: int) -> list:
    """生成一条日志。

    index 的作用：前 200 条依次用 1~200 号用户、前 100 条依次用 100 个 SKU，
    保证"用户不少于 200、商品不少于 100"这条硬要求一定满足，
    而不是靠随机碰运气。
    """
    if index < USER_COUNT:
        user_id = index + 1
    else:
        user_id = rng.randint(1, USER_COUNT)

    if index < SKU_COUNT:
        sku_id = f"SKU{1001 + index}"
    else:
        sku_id = f"SKU{rng.randint(1001, 1000 + SKU_COUNT)}"

    action = rng.choices(ACTION_LIST, weights=ACTION_WEIGHT, k=1)[0]

    # 只有购买才有金额
    amount = round(rng.uniform(1, 500), 2) if action == "purchase" else 0.0

    age = rng.randint(10, 70)
    gender = rng.choice(["M", "F"])
    # 城市按权重抽（不是等概率）：一线人多、西北东北人少，
    # 否则 12 个地区人数几乎一样，地域图画出来是一排等高的柱子。
    city = rng.choices(CITY_LIST, weights=CITY_WEIGHTS, k=1)[0]

    normal_time = _random_time(rng, GEN_START_TIME, GEN_END_TIME)
    timestamp = normal_time.strftime("%Y-%m-%d %H:%M:%S")

    # ---- 按 8% 的比例制造脏数据，共 6 种 ----
    if rng.random() < ANOMALY_RATE:
        error_type = rng.randint(1, 6)

        if error_type == 1:
            # 年龄异常：负数 / 超大值 / 字母
            age = rng.choice([
                rng.randint(-99, 0),
                rng.randint(150, 999),
                rng.choice(string.ascii_lowercase),
            ])
        elif error_type == 2:
            # 性别异常
            gender = rng.choice(["", "未知", "666"])
        elif error_type == 3:
            # 金额为负
            amount = -round(rng.uniform(1, 500), 2)
        elif error_type == 4:
            # SKU 为空
            sku_id = ""
        elif error_type == 5:
            # 时间戳格式错误（只到月）
            timestamp = normal_time.strftime("%Y-%m")
        elif error_type == 6:
            # 非购买行为带了金额
            if action != "purchase":
                amount = round(rng.uniform(1, 500), 2)
            else:
                amount = -round(rng.uniform(1, 500), 2)

    return [user_id, gender, age, city, action, timestamp, sku_id, amount]


def generate_records(n: int = TOTAL_RECORDS, seed: int | None = None) -> List[list]:
    """生成 n 条日志，返回二维列表（不含表头）。"""
    rng = random.Random(seed)
    return [make_record(rng, i) for i in range(n)]


def save_log(path, n: int = TOTAL_RECORDS, seed: int | None = None) -> Path:
    """生成并写入 CSV，返回文件路径。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    rows = generate_records(n, seed)
    with open(path, "w", encoding=ENCODING, newline="") as f:
        writer = csv.writer(f)
        writer.writerow(LOG_FIELDS)
        writer.writerows(rows)
    return path
