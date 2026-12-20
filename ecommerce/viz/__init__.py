# -*- coding: utf-8 -*-
"""可视化层：10 张单图 + 1 张数据看板。"""

from .charts import (
    plot_action_distribution, plot_category_preference, plot_dau_trend,
    plot_gender_compare, plot_level_category, plot_level_distribution,
    plot_purchase_frequency, plot_region_distribution,
    plot_time_slot_online, plot_user_activity,
)
from .dashboard import build_dashboard
from .style import setup_font

__all__ = [
    "setup_font",
    "plot_dau_trend", "plot_action_distribution", "plot_user_activity",
    "plot_time_slot_online", "plot_level_distribution",
    "plot_category_preference", "plot_gender_compare", "plot_level_category",
    "plot_region_distribution", "plot_purchase_frequency",
    "build_dashboard",
]
