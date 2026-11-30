# -*- coding: utf-8 -*-
"""gisproj 基础底座单元测试（不依赖真实 GDB 数据）。"""

from __future__ import annotations

import csv
import sys
import tempfile
import types
import unittest
from pathlib import Path

import gisproj
from gisproj import (
    SQ_METER_TO_MU,
    RunLogger,
    RunReport,
    assert_not_inside,
    find_repo_root,
    load_config,
    resolve_path,
    temp_layer_guard,
    workspace_guard,
)


def _make_stub_arcpy():
    """构造最小化 arcpy 替身模块用于测试守卫上下文。"""
    arcpy_mod = types.ModuleType("arcpy")
    env_ns = types.SimpleNamespace(
        workspace=r"C:\Initial\Default.gdb",
        overwriteOutput=False,
        addOutputsToMap=True,
    )
    created_layers: set[str] = set()
    deleted_layers: list[str] = []

    def make_feature_layer(fc_path: str, name: str, where_clause: str | None = None) -> None:
        created_layers.add(name)

    def delete_obj(name: str) -> None:
        deleted_layers.append(name)
        created_layers.discard(name)

    def exists_obj(name: str) -> bool:
        return name in created_layers

    arcpy_mod.env = env_ns
    arcpy_mod.Exists = exists_obj
    arcpy_mod.management = types.SimpleNamespace(
        MakeFeatureLayer=make_feature_layer,
        Delete=delete_obj,
    )
    return arcpy_mod, created_layers, deleted_layers


class FoundationTests(unittest.TestCase):
    def test_package_and_constants(self) -> None:
        self.assertEqual(gisproj.__version__, "0.1.0")
        self.assertAlmostEqual(10000.0 * SQ_METER_TO_MU, 15.0, places=12)

    def test_load_config_example_and_errors(self) -> None:
        repo_root = find_repo_root()
        example_cfg = repo_root / "config.example.yaml"
        self.assertTrue(example_cfg.is_file())

        full_cfg = load_config(example_cfg)
        self.assertIn("defaults", full_cfg)
        self.assertIn("projects", full_cfg)

        csjc = load_config(example_cfg, section="projects.csjc2026")
        self.assertIn("admin_gdb", csjc)

        with self.assertRaises(FileNotFoundError):
            load_config(repo_root / "not_exists_config_12345.yaml")

        with self.assertRaises(KeyError):
            load_config(example_cfg, section="projects.nonexistent_section")

    def test_resolve_path_and_assert_not_inside(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp).resolve()
            ro_dir = tmp_path / "readonly_src"
            ro_dir.mkdir()
            sibling_out = tmp_path / "output_dir"
            sibling_out.mkdir()

            resolved = resolve_path("output_dir", base_dir=tmp_path, must_exist=True)
            self.assertEqual(resolved, sibling_out)

            # 同级输出目录允许写入
            assert_not_inside(sibling_out, [ro_dir])

            # 源目录本身及内部子路径均应拦截
            with self.assertRaises(ValueError):
                assert_not_inside(ro_dir, [ro_dir])
            with self.assertRaises(ValueError):
                assert_not_inside(ro_dir / "sub" / "out.gdb", [ro_dir])

    def test_logger_and_report_csv_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            log_file = tmp_path / "logs" / "test.log"
            csv_file = tmp_path / "reports" / "报告.csv"

            logger = RunLogger(log_file, echo=False)
            logger.section("第一阶段")
            logger.info("测试日志消息")
            logger.warn("测试警告")

            log_text = log_file.read_text(encoding="utf-8")
            self.assertIn("[INFO] 第一阶段", log_text)
            self.assertIn("[INFO] 测试日志消息", log_text)
            self.assertIn("[WARN] 测试警告", log_text)

            report = RunReport()
            report.add({"区县": "锦江区", "要素数": 120})
            report.extend([{"区县": "青羊区", "要素数": 85}])
            self.assertEqual(len(report), 2)

            written = report.write_csv(csv_file)
            self.assertTrue(written.is_file())
            raw_bytes = written.read_bytes()
            self.assertTrue(raw_bytes.startswith(b"\xef\xbb\xbf"))

            with written.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows, [
                {"区县": "锦江区", "要素数": "120"},
                {"区县": "青羊区", "要素数": "85"},
            ])

    def test_workspace_and_temp_layer_guards_with_stub_arcpy(self) -> None:
        stub_arcpy, created_layers, deleted_layers = _make_stub_arcpy()
        prev_arcpy = sys.modules.get("arcpy")
        sys.modules["arcpy"] = stub_arcpy
        try:
            with workspace_guard(r"D:\Temp\Work.gdb", overwrite=True, add_to_map=False):
                self.assertEqual(stub_arcpy.env.workspace, r"D:\Temp\Work.gdb")
                self.assertTrue(stub_arcpy.env.overwriteOutput)
                self.assertFalse(stub_arcpy.env.addOutputsToMap)

            self.assertEqual(stub_arcpy.env.workspace, r"C:\Initial\Default.gdb")
            self.assertFalse(stub_arcpy.env.overwriteOutput)
            self.assertTrue(stub_arcpy.env.addOutputsToMap)

            with self.assertRaises(RuntimeError):
                with temp_layer_guard(r"D:\Temp\Work.gdb\fc", where_clause="1=1") as lyr:
                    self.assertIn(lyr, created_layers)
                    raise RuntimeError("模拟异常")

            self.assertEqual(len(created_layers), 0)
            self.assertEqual(len(deleted_layers), 1)
        finally:
            if prev_arcpy is None:
                sys.modules.pop("arcpy", None)
            else:
                sys.modules["arcpy"] = prev_arcpy


if __name__ == "__main__":
    unittest.main()
