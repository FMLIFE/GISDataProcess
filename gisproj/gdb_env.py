# -*- coding: utf-8 -*-
"""ArcPy 环境守卫、工作空间遍历与临时资源清理。"""

from __future__ import annotations

import os
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .constants import DEFAULT_PARALLEL_FACTOR, DEFAULT_SCRATCH_GDB_NAME
from .logutil import RunLogger


def _require_arcpy() -> Any:
    """延迟导入 arcpy，若当前不在 ArcGIS Pro 环境中则给出明确提示。"""
    try:
        import arcpy
    except ImportError as exc:
        raise RuntimeError(
            "未检测到 arcpy 模块。请使用 ArcGIS Pro 自带的 arcgispro-py3 环境运行此功能。"
        ) from exc
    return arcpy


@contextmanager
def workspace_guard(
    workspace: str | Path | None = None,
    *,
    overwrite: bool | None = None,
    add_to_map: bool | None = None,
) -> Iterator[None]:
    """安全切换 arcpy.env 工作空间与常用开关，退出时自动恢复原状态。"""
    arcpy = _require_arcpy()
    prev_workspace = getattr(arcpy.env, "workspace", None)
    prev_overwrite = getattr(arcpy.env, "overwriteOutput", None)
    prev_add_to_map = getattr(arcpy.env, "addOutputsToMap", None)

    try:
        if workspace is not None:
            arcpy.env.workspace = str(workspace)
        if overwrite is not None:
            arcpy.env.overwriteOutput = overwrite
        if add_to_map is not None:
            arcpy.env.addOutputsToMap = add_to_map
        yield
    finally:
        arcpy.env.workspace = prev_workspace
        if overwrite is not None:
            arcpy.env.overwriteOutput = prev_overwrite
        if add_to_map is not None:
            arcpy.env.addOutputsToMap = prev_add_to_map


@contextmanager
def temp_layer_guard(
    fc_path: str | Path,
    layer_name: str | None = None,
    where_clause: str | None = None,
) -> Iterator[str]:
    """创建临时要素图层并在退出上下文时自动删除，防止图层名称冲突与泄漏。"""
    arcpy = _require_arcpy()
    name = layer_name or f"_tmp_lyr_{uuid.uuid4().hex[:8]}"
    try:
        if where_clause:
            arcpy.management.MakeFeatureLayer(str(fc_path), name, where_clause)
        else:
            arcpy.management.MakeFeatureLayer(str(fc_path), name)
        yield name
    finally:
        try:
            if arcpy.Exists(name):
                arcpy.management.Delete(name)
        except Exception:
            pass


def setup_arcpy_env(
    output_dir: str | Path,
    *,
    scratch_gdb_name: str = DEFAULT_SCRATCH_GDB_NAME,
    parallel_factor: str = DEFAULT_PARALLEL_FACTOR,
    add_to_map: bool = False,
    overwrite: bool = True,
) -> Path:
    """初始化输出目录、scratch.gdb 与 arcpy 全局环境参数。"""
    arcpy = _require_arcpy()
    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    scratch_gdb = out_dir / scratch_gdb_name
    if not arcpy.Exists(str(scratch_gdb)):
        arcpy.management.CreateFileGDB(str(out_dir), scratch_gdb_name)

    arcpy.env.overwriteOutput = overwrite
    arcpy.env.addOutputsToMap = add_to_map
    arcpy.env.scratchWorkspace = str(scratch_gdb)
    try:
        arcpy.env.parallelProcessingFactor = parallel_factor
    except Exception:
        pass

    return scratch_gdb


def walk_feature_classes(
    gdb_path: str | Path,
    *,
    datatype: str = "FeatureClass",
    feature_type: str | None = None,
) -> list[tuple[str, str, str]]:
    """使用 arcpy.da.Walk 遍历 GDB 图层（不改动全局 workspace），返回 (数据集相对名, 图层名, 完整路径)。"""
    arcpy = _require_arcpy()
    gdb_str = os.path.normpath(str(gdb_path))
    results: list[tuple[str, str, str]] = []

    walk_kwargs: dict[str, Any] = {"datatype": datatype}
    if feature_type is not None:
        walk_kwargs["type"] = feature_type

    for dirpath, _dirnames, filenames in arcpy.da.Walk(gdb_str, **walk_kwargs):
        norm_dir = os.path.normpath(dirpath)
        dataset_rel = "" if norm_dir == gdb_str else os.path.relpath(norm_dir, gdb_str)
        for name in sorted(filenames):
            full_path = os.path.join(norm_dir, name)
            results.append((dataset_rel, name, full_path))

    return results


def get_feature_count(fc_path: str | Path) -> int:
    """安全获取要素类或表的记录数，出错时返回 0。"""
    arcpy = _require_arcpy()
    try:
        return int(arcpy.management.GetCount(str(fc_path)).getOutput(0))
    except Exception:
        return 0


def sr_equal(sr1: Any, sr2: Any) -> bool:
    """安全判断两个空间参考对象是否等价。"""
    if sr1 is None or sr2 is None:
        return False
    try:
        code1 = getattr(sr1, "factoryCode", None)
        code2 = getattr(sr2, "factoryCode", None)
        if code1 and code2 and code1 == code2:
            return True
    except Exception:
        pass
    try:
        return sr1.exportToString() == sr2.exportToString()
    except Exception:
        return getattr(sr1, "name", None) == getattr(sr2, "name", None)


def cleanup_scratch_gdb(
    scratch_gdb: str | Path,
    logger: RunLogger | None = None,
) -> int:
    """清理 scratch.gdb 内的全部临时要素类与表，返回删除对象数量。"""
    arcpy = _require_arcpy()
    gdb_str = os.path.normpath(str(scratch_gdb))
    if not arcpy.Exists(gdb_str):
        return 0

    deleted = 0
    for dtype in ("FeatureClass", "Table"):
        for _ds, _name, full_path in walk_feature_classes(gdb_str, datatype=dtype):
            try:
                arcpy.management.Delete(full_path)
                deleted += 1
            except Exception as exc:
                if logger is not None:
                    logger.warn(f"清理临时对象失败 ({full_path}): {exc}")

    if logger is not None:
        logger.info(f"已清理 scratch.gdb 临时对象 {deleted} 个")
    return deleted
