# -*- coding: utf-8 -*-
"""批量椭球几何属性（面积 / 长度）计算工具。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .constants import SQ_METER_TO_MU
from .gdb_env import _require_arcpy, get_feature_count, walk_feature_classes
from .logutil import RunLogger, RunReport

_AREA_UNIT_MAP = {
    "MU": ("SQUARE_METERS", SQ_METER_TO_MU),
    "SQM": ("SQUARE_METERS", None),
    "HECTARES": ("HECTARES", None),
}

_LENGTH_UNIT_MAP = {
    "METERS": ("METERS", None),
    "KILOMETERS": ("KILOMETERS", None),
}


def _has_field_ci(arcpy: Any, fc_path: str, field_name: str) -> bool:
    """不区分大小写判断要素类是否已包含指定字段。"""
    target = field_name.upper()
    return any(f.name.upper() == target for f in arcpy.ListFields(fc_path))


def _calc_geodesic_attribute(
    gdb_path: str | Path,
    *,
    feature_type: str,
    geom_property: str,
    field_name: str,
    unit_norm: str,
    area_unit: str,
    length_unit: str,
    multiply_factor: float | None,
    logger: RunLogger | None,
    raise_on_error: bool,
) -> RunReport:
    """统一遍历 FileGDB 中指定几何类型图层并计算椭球几何属性。"""
    arcpy = _require_arcpy()
    log = logger or RunLogger()
    report = RunReport()
    gdb_str = str(gdb_path)

    if not arcpy.Exists(gdb_str):
        raise FileNotFoundError(f"未找到目标 FileGDB: {gdb_str}")

    feature_classes = walk_feature_classes(
        gdb_str,
        datatype="FeatureClass",
        feature_type=feature_type,
    )
    log.info(f"在 {gdb_str} 中共发现 {len(feature_classes)} 个 {feature_type} 图层")

    for ds, name, fc_path in feature_classes:
        display_name = f"{ds}/{name}" if ds else name
        count = 0
        try:
            if not _has_field_ci(arcpy, fc_path, field_name):
                arcpy.management.AddField(fc_path, field_name, "DOUBLE")
                log.info(f"[{display_name}] 已新建字段 {field_name} (DOUBLE)")

            count = get_feature_count(fc_path)
            if count == 0:
                log.info(f"[{display_name}] 空图层（0 条记录），跳过计算")
                report.add({
                    "数据集": ds,
                    "要素类": name,
                    "要素数": 0,
                    "字段": field_name,
                    "单位": unit_norm,
                    "状态": "跳过(空图层)",
                    "说明": "无记录",
                })
                continue

            arcpy.management.CalculateGeometryAttributes(
                in_features=fc_path,
                geometry_property=[[field_name, geom_property]],
                area_unit=area_unit,
                length_unit=length_unit,
                coordinate_system="",
            )

            if multiply_factor is not None:
                arcpy.management.CalculateField(
                    in_table=fc_path,
                    field=field_name,
                    expression=f"!{field_name}! * {multiply_factor}",
                    expression_type="PYTHON3",
                )

            log.info(f"[{display_name}] 计算完成（{count} 条，单位: {unit_norm}）")
            report.add({
                "数据集": ds,
                "要素类": name,
                "要素数": count,
                "字段": field_name,
                "单位": unit_norm,
                "状态": "成功",
                "说明": "",
            })
        except Exception as exc:
            err_msg = str(exc)
            log.error(f"[{display_name}] 计算失败: {err_msg}")
            report.add({
                "数据集": ds,
                "要素类": name,
                "要素数": count,
                "字段": field_name,
                "单位": unit_norm,
                "状态": "失败",
                "说明": err_msg,
            })
            if raise_on_error:
                raise

    return report


def calc_geodesic_area(
    gdb_path: str | Path,
    *,
    field_name: str = "椭球面积",
    unit: str = "MU",
    logger: RunLogger | None = None,
    raise_on_error: bool = False,
) -> RunReport:
    """批量计算 FileGDB 内全部面要素类的椭球面积（支持 MU / SQM / HECTARES）。"""
    unit_norm = unit.strip().upper()
    if unit_norm not in _AREA_UNIT_MAP:
        raise ValueError(
            f"不支持的面积单位 '{unit}'，可选值为: {', '.join(sorted(_AREA_UNIT_MAP))}"
        )
    area_unit, factor = _AREA_UNIT_MAP[unit_norm]
    return _calc_geodesic_attribute(
        gdb_path,
        feature_type="Polygon",
        geom_property="AREA_GEODESIC",
        field_name=field_name,
        unit_norm=unit_norm,
        area_unit=area_unit,
        length_unit="",
        multiply_factor=factor,
        logger=logger,
        raise_on_error=raise_on_error,
    )


def calc_geodesic_length(
    gdb_path: str | Path,
    *,
    field_name: str = "椭球长度",
    unit: str = "METERS",
    logger: RunLogger | None = None,
    raise_on_error: bool = False,
) -> RunReport:
    """批量计算 FileGDB 内全部线要素类的椭球长度（支持 METERS / KILOMETERS）。"""
    unit_norm = unit.strip().upper()
    if unit_norm not in _LENGTH_UNIT_MAP:
        raise ValueError(
            f"不支持的长度单位 '{unit}'，可选值为: {', '.join(sorted(_LENGTH_UNIT_MAP))}"
        )
    length_unit, factor = _LENGTH_UNIT_MAP[unit_norm]
    return _calc_geodesic_attribute(
        gdb_path,
        feature_type="Polyline",
        geom_property="LENGTH_GEODESIC",
        field_name=field_name,
        unit_norm=unit_norm,
        area_unit="",
        length_unit=length_unit,
        multiply_factor=factor,
        logger=logger,
        raise_on_error=raise_on_error,
    )
