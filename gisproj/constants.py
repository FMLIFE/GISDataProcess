# -*- coding: utf-8 -*-
"""公共常量定义。"""

# 面积换算精确常量：1 亩 = 2000 / 3 平方米，因此 1 平方米 = 0.0015 亩
SQ_METER_TO_MU: float = 0.0015
MU_TO_SQ_METER: float = 2000.0 / 3.0

# ArcPy 默认运行环境参数
DEFAULT_PARALLEL_FACTOR: str = "80%"
DEFAULT_SCRATCH_GDB_NAME: str = "scratch.gdb"
