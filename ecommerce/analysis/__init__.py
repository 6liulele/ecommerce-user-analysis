# -*- coding: utf-8 -*-
"""分析层：四个任务 + 时段统计 + 画像表。全部是纯函数，不保存状态。"""

from .activity import (
    action_distribution, daily_active_users, user_activity,
    user_activity_segments, user_activity_summary,
)
from .audience import age_compare, conversion_by_user, gender_compare, user_base
from .category import (
    category_preference, level_category_pivot,
    purchase_with_category, user_prefer_category,
)
from .frequency import purchase_frequency
from .overview import overview
from .profile import build_user_profile, save_profile, save_slot_daily
from .region import region_distribution
from .rfm import classify_level, level_distribution, rfm_table, score_column
from .timeslot import time_slot_daily, time_slot_online

__all__ = [
    "overview",
    "daily_active_users", "action_distribution", "user_activity",
    "user_activity_summary", "user_activity_segments",
    "time_slot_online", "time_slot_daily",
    "score_column", "classify_level", "rfm_table", "level_distribution",
    "purchase_with_category", "category_preference",
    "user_prefer_category", "level_category_pivot",
    "purchase_frequency", "region_distribution",
    "mode_or_first", "user_base", "gender_compare", "age_compare", "conversion_by_user",
    "build_user_profile", "save_profile", "save_slot_daily",
]
