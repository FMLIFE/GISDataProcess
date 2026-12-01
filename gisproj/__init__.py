# -*- coding: utf-8 -*-
"""GISDataProcess 公共可复用能力底座。"""

from __future__ import annotations

from .config import assert_not_inside, find_repo_root, load_config, resolve_path
from .constants import (
    DEFAULT_PARALLEL_FACTOR,
    DEFAULT_SCRATCH_GDB_NAME,
    MU_TO_SQ_METER,
    SQ_METER_TO_MU,
)
from .gdb_env import (
    cleanup_scratch_gdb,
    get_feature_count,
    setup_arcpy_env,
    sr_equal,
    temp_layer_guard,
    walk_feature_classes,
    workspace_guard,
)
from .geometry_attrs import calc_geodesic_area, calc_geodesic_length
from .logutil import RunLogger, RunReport

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "SQ_METER_TO_MU",
    "MU_TO_SQ_METER",
    "DEFAULT_PARALLEL_FACTOR",
    "DEFAULT_SCRATCH_GDB_NAME",
    "find_repo_root",
    "load_config",
    "resolve_path",
    "assert_not_inside",
    "RunLogger",
    "RunReport",
    "workspace_guard",
    "temp_layer_guard",
    "setup_arcpy_env",
    "walk_feature_classes",
    "get_feature_count",
    "sr_equal",
    "cleanup_scratch_gdb",
    "calc_geodesic_area",
    "calc_geodesic_length",
]
