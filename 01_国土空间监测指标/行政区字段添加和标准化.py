# -*- coding: utf-8 -*-
"""
新增行政区字段脚本
==================
功能：
  遍历 GDB 中所有要素类（含要素数据集内的图层），
  对每个图层：
    - 若已同时存在 XZQDM 和 XZQMC 字段 → 跳过
    - 否则新建缺失的字段（文本类型），并根据 XZQ 字段赋值：
        XZQDM = XZQ 字段中前置的连续数字部分（如 "510112"）
        XZQMC = XZQ 字段中去除数字后剩余的中文部分（如 "成华区"）

XZQ 字段示例值：
  "510112成华区"    →  XZQDM="510112"，XZQMC="成华区"
  "510100成都市"    →  XZQDM="510100"，XZQMC="成都市"
  "510109高新区5"   →  XZQDM="510109"，XZQMC="高新区"  （末尾多余数字自动去除）

注意：
  - 若图层无 XZQ 字段，则跳过该图层（打印警告）
  - 字段长度：XZQDM=20，XZQMC=50
  - 执行过程中会自动将所有图层 XZQDM 字段的值从 "510120" 修正为 "510117A"
"""

import arcpy
import os
import re

# ===========================================================
# 配置
# ===========================================================
GDB = r"D:\Pro Projects\2026国空监测指标计算\2026国空监测指标计算\三年\2024CDData20260605-24-4523.gdb"

# 源字段名
XZQ_SRC   = "XZQ"
# 目标字段名
XZQDM_FLD = "XZQDM"   # 数字部分（行政区代码）
XZQMC_FLD = "XZQMC"   # 中文部分（行政区名称）

arcpy.env.workspace        = GDB
arcpy.env.overwriteOutput  = True


# ===========================================================
# 辅助函数
# ===========================================================

def _has_field(fc_path, field_name):
    """判断图层是否含有指定字段（不区分大小写）"""
    names = [f.name.upper() for f in arcpy.ListFields(fc_path)]
    return field_name.upper() in names


def _parse_xzq(xzq_value):
    """
    拆分 XZQ 字段值，返回 (代码, 名称)
    规则：
      - 前置连续数字  → 行政区代码
      - 中间非数字字符 → 行政区名称
      - 末尾数字      → 忽略（处理如 "510109高新区5" 这类异常值）
    示例：
      "510112成华区"   → ("510112", "成华区")
      "510100成都市"   → ("510100", "成都市")
      "510109高新区5"  → ("510109", "高新区")  ← 末尾数字被剥离
      "成都市"         → ("",       "成都市")   ← 无数字前缀
    """
    if not xzq_value:
        return ("", "")
    xzq_str = str(xzq_value).strip()

    # 格式：[前置数字][非数字字符（名称）][末尾数字（忽略）]
    # 用贪婪匹配：前置数字组、非数字字符组（至少1个）、末尾数字组（可选）
    m = re.match(r'^(\d*?)([^\d]+?)\d*$', xzq_str)
    if m:
        code = m.group(1).strip()   # 前置数字
        name = m.group(2).strip()   # 中间非数字（名称）
    else:
        # 纯数字或纯字母等兜底处理
        digits = re.match(r'^(\d+)(.*)', xzq_str)
        if digits:
            code = digits.group(1)
            name = digits.group(2).strip()
        else:
            code = ""
            name = xzq_str
    return (code, name)


def process_layer(fc_path, fc_name):
    """
    处理单个图层：检查并补充 XZQDM / XZQMC 字段
    """
    has_xzqdm = _has_field(fc_path, XZQDM_FLD)
    has_xzqmc = _has_field(fc_path, XZQMC_FLD)

    # 两个字段都存在 → 跳过
    if has_xzqdm and has_xzqmc:
        print(f"  [跳过] {fc_name}  （已有 XZQDM + XZQMC）")
        return

    # 检查是否有 XZQ 源字段
    if not _has_field(fc_path, XZQ_SRC):
        print(f"  [跳过] {fc_name}  （无 XZQ 字段，无法赋值）")
        return

    print(f"  [处理] {fc_name}")

    # ── 添加缺失字段 ─────────────────────────────────────────────────
    if not has_xzqdm:
        arcpy.management.AddField(fc_path, XZQDM_FLD, "TEXT",
                                  field_length=20,
                                  field_alias="行政区代码")
        print(f"          → 新建字段 {XZQDM_FLD}")

    if not has_xzqmc:
        arcpy.management.AddField(fc_path, XZQMC_FLD, "TEXT",
                                  field_length=50,
                                  field_alias="行政区名称")
        print(f"          → 新建字段 {XZQMC_FLD}")

    # ── 赋值 ─────────────────────────────────────────────────────────
    update_fields = [XZQ_SRC]
    if not has_xzqdm:
        update_fields.append(XZQDM_FLD)
    if not has_xzqmc:
        update_fields.append(XZQMC_FLD)

    updated = 0
    with arcpy.da.UpdateCursor(fc_path, update_fields) as cur:
        for row in cur:
            xzq_val = row[0]
            code, name = _parse_xzq(xzq_val)

            idx = 1
            if not has_xzqdm:
                row[idx] = code
                idx += 1
            if not has_xzqmc:
                row[idx] = name

            cur.updateRow(row)
            updated += 1

    print(f"          → 已赋值 {updated} 条记录")

def update_xzqdm_value(fc_path, fc_name):
    """
    修正 XZQDM 字段：将 510120 替换为 510117A
    """
    if not _has_field(fc_path, XZQDM_FLD):
        return

    updated = 0
    with arcpy.da.UpdateCursor(fc_path, [XZQDM_FLD]) as cur:
        for row in cur:
            if row[0] == "510120":
                row[0] = "510117A"
                cur.updateRow(row)
                updated += 1

    if updated > 0:
        print(f"  [修正] {fc_name} → {updated} 条记录 XZQDM '510120' 被替换为 '510117A'")


# ===========================================================
# 主程序
# ===========================================================
def main():
    print("=" * 65)
    print("新增行政区字段（XZQDM / XZQMC）")
    print(f"GDB：{GDB}")
    print("=" * 65)

    arcpy.env.workspace = GDB

    # 收集所有图层路径（顶层 + 要素数据集内）
    all_layers = []

    top_fcs = arcpy.ListFeatureClasses() or []
    for fc in top_fcs:
        all_layers.append((os.path.join(GDB, fc), fc))

    datasets = arcpy.ListDatasets(feature_type="Feature") or []
    for ds in datasets:
        ds_fcs = arcpy.ListFeatureClasses(feature_dataset=ds) or []
        for fc in ds_fcs:
            fc_path = os.path.join(GDB, ds, fc)
            all_layers.append((fc_path, f"{ds}/{fc}"))

    print(f"\n共发现 {len(all_layers)} 个图层\n")

    skip_count    = 0
    process_count = 0
    error_count   = 0

    for fc_path, fc_name in all_layers:
        try:
            # 记录处理前状态
            before_xzqdm = _has_field(fc_path, XZQDM_FLD)
            before_xzqmc = _has_field(fc_path, XZQMC_FLD)

            process_layer(fc_path, fc_name)

            # 新增功能：将所有图层 XZQDM 字段中的 510120 替换为 510117A
            update_xzqdm_value(fc_path, fc_name)

            if before_xzqdm and before_xzqmc:
                skip_count += 1
            else:
                process_count += 1

        except arcpy.ExecuteError:
            print(f"  [错误] {fc_name}: {arcpy.GetMessages(2)}")
            error_count += 1
        except Exception as e:
            print(f"  [错误] {fc_name}: {e}")
            error_count += 1

    print("\n" + "=" * 65)
    print(f"处理完成：已处理 {process_count} 个，跳过 {skip_count} 个，错误 {error_count} 个")
    print("=" * 65)


if __name__ == "__main__":
    main()
