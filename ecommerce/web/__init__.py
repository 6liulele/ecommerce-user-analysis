# -*- coding: utf-8 -*-
"""Web 层：把算好的结果变成 HTTP 接口。不重算任何指标。"""

from .api import create_app

__all__ = ["create_app"]
