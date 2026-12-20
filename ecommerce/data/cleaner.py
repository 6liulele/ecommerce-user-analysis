# -*- coding: utf-8 -*-
"""清洗：把原始日志逐行校验，分成"有效 / 错误 / 跳过"三堆。

有效=8 项全过；错误=能读进来但字段不合规；跳过=CSV 那行列数就不对。
8 项校验规则和 V1.0 完全一致。"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

from ..config import (
    AGE_VALID_MAX, AGE_VALID_MIN, ENCODING, GEN_END_TIME, GEN_START_TIME,
    LOG_FIELDS, TS_FORMAT,
)


@dataclass
class UserBehavior:
    """一条清洗后的行为记录。

    用类而不是字典，好处是字段名打错会立刻报错，
    而不是等到几分钟后分析阶段才发现"KeyError"。
    """
    user_id: int
    gender: str
    age: int
    city: str
    action: str
    timestamp: datetime
    sku_id: str
    amount: float

    def as_dict(self) -> Dict[str, Any]:
        """转成字典，方便塞进 DataFrame。"""
        return {
            "user_id": self.user_id,
            "gender": self.gender,
            "age": self.age,
            "city": self.city,
            "action": self.action,
            "timestamp": self.timestamp.strftime(TS_FORMAT),
            "sku_id": self.sku_id,
            "amount": self.amount,
        }


def load_raw_csv(path) -> Tuple[List[dict], List[dict]]:
    """读原始 CSV。

    返回 (可解析的行, 跳过的行)。
    跳过的行：CSV 里那一行的列数不对，DictReader 会给出 None 值或 None 键。
    """
    rows: List[dict] = []
    skipped: List[dict] = []

    with open(path, "r", encoding=ENCODING, newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []

        missing = [x for x in LOG_FIELDS if x not in fields]
        if missing:
            raise ValueError("CSV 缺少必要字段：" + ", ".join(missing))

        for row_number, row in enumerate(reader, start=2):
            if None in row or any(row.get(x) is None for x in LOG_FIELDS):
                skipped.append({
                    "row_number": row_number,
                    "raw": row,
                    "reason": "CSV 行字段数量不正确",
                })
            else:
                rows.append(row)

    return rows, skipped


def validate_row(row: dict) -> Tuple[bool, str, UserBehavior | None]:
    """校验单行，返回 (是否通过, 错误原因, 对象或 None)。

    8 项检查：user_id 正整数 / gender M|F / age 10~70 / city 非空 / action 三类 /
    timestamp 可解析且在区间内 / sku_id 非空 / amount 有限非负且与 action 匹配。"""
    errors: List[str] = []

    uid_raw = str(row.get("user_id", "")).strip()
    try:
        user_id = int(uid_raw)
        if user_id <= 0:
            errors.append(f"user_id 必须为正整数：{user_id}")
    except (ValueError, TypeError):
        errors.append(f"user_id 不是有效整数：{uid_raw}")
        user_id = None

    gender = str(row.get("gender", "")).strip().upper()
    if gender not in ("M", "F"):
        errors.append(f"性别异常：{gender}")

    age_raw = str(row.get("age", "")).strip()
    try:
        age = int(age_raw)
        if age < AGE_VALID_MIN or age > AGE_VALID_MAX:
            errors.append(f"年龄越界：{age}")
    except (ValueError, TypeError):
        errors.append(f"年龄不是有效整数：{age_raw}")
        age = None

    city = str(row.get("city", "")).strip()
    if not city:
        errors.append("城市字段为空")

    action = str(row.get("action", "")).strip()
    if action not in ("view", "add_cart", "purchase"):
        errors.append(f"行为类型非法：{action}")

    ts_raw = str(row.get("timestamp", "")).strip()
    try:
        ts = datetime.strptime(ts_raw, TS_FORMAT)
        if ts < GEN_START_TIME or ts > GEN_END_TIME:
            errors.append(f"时间超出指定范围：{ts_raw}")
    except (ValueError, TypeError):
        errors.append(f"时间格式错误：{ts_raw}")
        ts = None

    sku = str(row.get("sku_id", "")).strip()
    if not sku:
        errors.append("SKU 为空")

    amount_raw = str(row.get("amount", "")).strip()
    try:
        amount = float(amount_raw)
        if not math.isfinite(amount):
            errors.append(f"金额不是有限数值：{amount_raw}")
        elif amount < 0:
            errors.append(f"金额为负数：{amount}")
        # 浏览/加购不该有金额
        if action in ("view", "add_cart") and amount != 0:
            errors.append(f"非购买行为存在金额：action={action}, amount={amount}")
        # 购买金额必须大于 0
        if action == "purchase" and math.isfinite(amount) and amount <= 0:
            errors.append(f"购买行为金额必须大于 0：{amount}")
    except (ValueError, TypeError):
        errors.append(f"金额无法转换为数字：{amount_raw}")
        amount = None

    if errors:
        return False, "; ".join(errors), None

    obj = UserBehavior(
        user_id=user_id, gender=gender, age=age, city=city,
        action=action, timestamp=ts, sku_id=sku, amount=amount,
    )
    return True, "", obj


def clean_rows(rows: List[dict]) -> Tuple[List[UserBehavior], List[dict]]:
    """把可解析的行逐条校验，返回 (有效对象列表, 错误记录列表)。"""
    valid: List[UserBehavior] = []
    errors: List[dict] = []

    for row_number, row in enumerate(rows, start=2):
        ok, reason, obj = validate_row(row)
        if ok:
            valid.append(obj)
        else:
            errors.append({"row_number": row_number, "raw": row, "reason": reason})

    return valid, errors


def save_clean_csv(valid: List[UserBehavior], path) -> Path:
    """把有效数据写成 clean_data.csv。

    列名和顺序沿用原始日志，下游不用改名。
    timestamp 还原成字符串，amount 统一两位小数（避免 199.00000000000003 这种尾巴）。
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding=ENCODING, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        for item in valid:
            rec = item.as_dict()
            rec["amount"] = f"{item.amount:.2f}"
            writer.writerow(rec)

    return path
