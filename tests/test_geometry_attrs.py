# -*- coding: utf-8 -*-
"""gisproj.geometry_attrs 单元测试（使用桩 arcpy 模块）。"""

from __future__ import annotations

import os
import sys
import types
import unittest

from gisproj import RunLogger, calc_geodesic_area, calc_geodesic_length


def _make_stub_arcpy(
    *,
    gdb_path: str,
    layers: dict[str, dict],
):
    """构造支持 Walk / ListFields / AddField / GetCount / CalculateGeometryAttributes / CalculateField 的桩 arcpy。"""
    arcpy_mod = types.ModuleType("arcpy")
    env_ns = types.SimpleNamespace(workspace=r"C:\Initial\Default.gdb")
    calls: list[tuple] = []

    def exists_fn(path: str) -> bool:
        norm = os.path.normpath(path)
        return norm == os.path.normpath(gdb_path) or norm in layers

    def walk_fn(root_path: str, datatype: str = "FeatureClass", type: str | None = None):
        grouped: dict[str, list[str]] = {}
        for full_path, meta in layers.items():
            if type is not None and meta["type"] != type:
                continue
            parent = os.path.dirname(full_path)
            grouped.setdefault(parent, []).append(os.path.basename(full_path))
        for dirpath, names in grouped.items():
            yield dirpath, [], names

    def list_fields_fn(fc_path: str):
        meta = layers[os.path.normpath(fc_path)]
        return [types.SimpleNamespace(name=n) for n in meta["fields"]]

    def add_field_fn(fc_path: str, field_name: str, field_type: str):
        norm = os.path.normpath(fc_path)
        calls.append(("AddField", norm, field_name, field_type))
        layers[norm]["fields"].append(field_name)

    def get_count_fn(fc_path: str):
        count = layers[os.path.normpath(fc_path)]["count"]
        return types.SimpleNamespace(getOutput=lambda idx: str(count))

    def calc_geom_fn(in_features: str, geometry_property, area_unit="", length_unit="", coordinate_system=""):
        calls.append((
            "CalculateGeometryAttributes",
            os.path.normpath(in_features),
            geometry_property,
            area_unit,
            length_unit,
        ))

    def calc_field_fn(in_table: str, field: str, expression: str, expression_type: str = "PYTHON3"):
        calls.append(("CalculateField", os.path.normpath(in_table), field, expression, expression_type))

    arcpy_mod.env = env_ns
    arcpy_mod.Exists = exists_fn
    arcpy_mod.ListFields = list_fields_fn
    arcpy_mod.da = types.SimpleNamespace(Walk=walk_fn)
    arcpy_mod.management = types.SimpleNamespace(
        AddField=add_field_fn,
        GetCount=get_count_fn,
        CalculateGeometryAttributes=calc_geom_fn,
        CalculateField=calc_field_fn,
    )
    return arcpy_mod, calls


class GeometryAttrsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.gdb = os.path.normpath(r"D:\Data\Sample.gdb")
        self.fc_root = os.path.join(self.gdb, "XXA")
        self.fc_ds = os.path.join(self.gdb, "XHDataset", "YLJGA")
        self.fc_empty = os.path.join(self.gdb, "EMPTY_POLY")
        self.fc_line = os.path.join(self.gdb, "LRDL")
        self.fc_line_empty = os.path.join(self.gdb, "XHDataset", "EMPTY_LINE")

    def _with_stub(self, layers: dict[str, dict]):
        stub, calls = _make_stub_arcpy(gdb_path=self.gdb, layers=layers)
        prev = sys.modules.get("arcpy")
        sys.modules["arcpy"] = stub
        return stub, calls, prev

    def _restore_arcpy(self, prev) -> None:
        if prev is None:
            sys.modules.pop("arcpy", None)
        else:
            sys.modules["arcpy"] = prev

    def test_calc_geodesic_area_mu_and_empty_skip(self) -> None:
        layers = {
            self.fc_root: {"type": "Polygon", "fields": ["OBJECTID", "椭球面积"], "count": 12},
            self.fc_ds: {"type": "Polygon", "fields": ["OBJECTID"], "count": 5},
            self.fc_empty: {"type": "Polygon", "fields": ["OBJECTID"], "count": 0},
            self.fc_line: {"type": "Polyline", "fields": ["OBJECTID"], "count": 8},
        }
        stub, calls, prev = self._with_stub(layers)
        try:
            report = calc_geodesic_area(
                self.gdb,
                unit="mu",
                logger=RunLogger(echo=False),
            )
            # 不改写全局 workspace
            self.assertEqual(stub.env.workspace, r"C:\Initial\Default.gdb")

            # XXA 已有字段不重复建；YLJGA 与 EMPTY_POLY 需新建字段
            add_calls = [c for c in calls if c[0] == "AddField"]
            self.assertEqual({c[1] for c in add_calls}, {self.fc_ds, self.fc_empty})

            # 空图层不触发几何计算与换算
            geom_calls = [c for c in calls if c[0] == "CalculateGeometryAttributes"]
            self.assertEqual(len(geom_calls), 2)
            for _, _, prop, area_u, length_u in geom_calls:
                self.assertEqual(prop, [["椭球面积", "AREA_GEODESIC"]])
                self.assertEqual(area_u, "SQUARE_METERS")
                self.assertEqual(length_u, "")

            field_calls = [c for c in calls if c[0] == "CalculateField"]
            self.assertEqual(len(field_calls), 2)
            self.assertIn("0.0015", field_calls[0][3])

            self.assertEqual(len(report), 3)
            statuses = {r["要素类"]: r["状态"] for r in report.rows}
            self.assertEqual(statuses, {
                "XXA": "成功",
                "YLJGA": "成功",
                "EMPTY_POLY": "跳过(空图层)",
            })
        finally:
            self._restore_arcpy(prev)

    def test_calc_geodesic_area_sqm_and_hectares(self) -> None:
        layers = {
            self.fc_root: {"type": "Polygon", "fields": ["OBJECTID", "AREA_M2"], "count": 3},
        }
        stub, calls, prev = self._with_stub(layers)
        try:
            # 大小写不敏感跳过新建字段：area_m2 vs AREA_M2
            calc_geodesic_area(self.gdb, field_name="area_m2", unit="SQM", logger=RunLogger(echo=False))
            self.assertEqual([c for c in calls if c[0] == "AddField"], [])
            self.assertEqual([c for c in calls if c[0] == "CalculateField"], [])
            geom_call = [c for c in calls if c[0] == "CalculateGeometryAttributes"][0]
            self.assertEqual(geom_call[3], "SQUARE_METERS")

            calls.clear()
            calc_geodesic_area(self.gdb, field_name="AREA_HA", unit="HECTARES", logger=RunLogger(echo=False))
            geom_call = [c for c in calls if c[0] == "CalculateGeometryAttributes"][0]
            self.assertEqual(geom_call[3], "HECTARES")
            self.assertEqual([c for c in calls if c[0] == "CalculateField"], [])
        finally:
            self._restore_arcpy(prev)

    def test_calc_geodesic_length_and_empty_skip(self) -> None:
        layers = {
            self.fc_line: {"type": "Polyline", "fields": ["OBJECTID"], "count": 9},
            self.fc_line_empty: {"type": "Polyline", "fields": ["OBJECTID"], "count": 0},
        }
        stub, calls, prev = self._with_stub(layers)
        try:
            report = calc_geodesic_length(
                self.gdb,
                unit="kilometers",
                logger=RunLogger(echo=False),
            )
            geom_calls = [c for c in calls if c[0] == "CalculateGeometryAttributes"]
            self.assertEqual(len(geom_calls), 1)
            self.assertEqual(geom_calls[0][1], self.fc_line)
            self.assertEqual(geom_calls[0][2], [["椭球长度", "LENGTH_GEODESIC"]])
            self.assertEqual(geom_calls[0][4], "KILOMETERS")

            statuses = {r["要素类"]: r["状态"] for r in report.rows}
            self.assertEqual(statuses, {"LRDL": "成功", "EMPTY_LINE": "跳过(空图层)"})
        finally:
            self._restore_arcpy(prev)

    def test_invalid_unit_and_missing_gdb(self) -> None:
        stub, _calls, prev = self._with_stub({})
        try:
            with self.assertRaises(ValueError):
                calc_geodesic_area(self.gdb, unit="ACRES")
            with self.assertRaises(ValueError):
                calc_geodesic_length(self.gdb, unit="FEET")
            with self.assertRaises(FileNotFoundError):
                calc_geodesic_area(r"D:\Data\NotExists.gdb")
            with self.assertRaises(FileNotFoundError):
                calc_geodesic_length(r"D:\Data\NotExists.gdb")
        finally:
            self._restore_arcpy(prev)


if __name__ == "__main__":
    unittest.main()
