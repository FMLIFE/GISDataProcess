# -*- coding: utf-8 -*-
"""
图层相交分析脚本
=================
功能描述：
    读取 CDData1026-24-4523.gdb 数据库中的指定图层，
    与"行政区划24"图层进行相交（Intersect）操作，
    保留重叠部分，并保留所有图层与行政区划24的关联属性。

相交图层：
    1. 城市国土空间监测区建设用地
    2. CQJCFWA
    3. 成都市建设用地TKJ
    4. 居住用地
    5. CQNFWJZA
    6. JTFWCZA

相交对象：行政区划24

输出：相交结果保存到指定的输出 GDB 中

使用方式：在 ArcGIS Pro 的 Python 环境中运行本脚本
"""

import arcpy
import os
import time

# ============================================================
# 配置参数
# ============================================================

# 输入 GDB 路径
input_gdb = r"C:\Data\2026国空监测指标计算\2026国空监测指标计算\分析数据\CDData1026-24-4523.gdb"

# 输出 GDB 路径（如果不存在则自动创建）
output_gdb = r"C:\Data\2026国空监测指标计算\结果输出\相交分析结果.gdb"

# 行政区划图层名称
xzqh_layer = "行政区划24"

# 需要与行政区划相交的图层列表
intersect_layers = [
    "城市国土空间监测区建设用地",
    "CQJCFWA",
    "成都市建设用地TKJ",
    "居住用地",
    "CQNFWJZA",
    "JTFWCZA",
]

# ============================================================
# 辅助函数
# ============================================================

def print_separator():
    """打印分隔线"""
    print("=" * 70)


def get_feature_count(fc_path):
    """获取要素类的要素数量"""
    result = arcpy.management.GetCount(fc_path)
    return int(result[0])


def validate_input_layers(gdb_path, layer_names, xzqh_name):
    """
    验证输入 GDB 中是否存在所有需要的图层
    返回：(是否全部存在, 缺失的图层列表)
    """
    arcpy.env.workspace = gdb_path

    # 获取 GDB 中所有要素类（包括要素数据集内的）
    all_fcs = []

    # 顶层要素类
    top_fcs = arcpy.ListFeatureClasses() or []
    all_fcs.extend(top_fcs)

    # 要素数据集内的要素类
    datasets = arcpy.ListDatasets(feature_type="Feature") or []
    for ds in datasets:
        ds_fcs = arcpy.ListFeatureClasses(feature_dataset=ds) or []
        all_fcs.extend(ds_fcs)

    print(f"\nGDB 中发现的所有要素类：")
    for fc in sorted(all_fcs):
        print(f"  - {fc}")
    print()

    # 检查所需图层是否存在
    missing = []
    all_needed = layer_names + [xzqh_name]
    for name in all_needed:
        if name not in all_fcs:
            missing.append(name)

    return len(missing) == 0, missing, all_fcs


def find_feature_class_path(gdb_path, fc_name):
    """
    在 GDB 中查找要素类的完整路径（包括在要素数据集中的情况）
    """
    arcpy.env.workspace = gdb_path

    # 先检查顶层
    top_fcs = arcpy.ListFeatureClasses() or []
    if fc_name in top_fcs:
        return os.path.join(gdb_path, fc_name)

    # 再检查要素数据集
    datasets = arcpy.ListDatasets(feature_type="Feature") or []
    for ds in datasets:
        ds_fcs = arcpy.ListFeatureClasses(feature_dataset=ds) or []
        if fc_name in ds_fcs:
            return os.path.join(gdb_path, ds, fc_name)

    return None


def create_output_gdb(gdb_path):
    """创建输出 GDB（如果不存在）"""
    if not arcpy.Exists(gdb_path):
        gdb_dir = os.path.dirname(gdb_path)
        gdb_name = os.path.basename(gdb_path)

        # 确保目录存在
        if not os.path.exists(gdb_dir):
            os.makedirs(gdb_dir)

        arcpy.management.CreateFileGDB(gdb_dir, gdb_name)
        print(f"已创建输出 GDB：{gdb_path}")
    else:
        print(f"输出 GDB 已存在：{gdb_path}")


def perform_intersect(input_fc_path, xzqh_fc_path, output_fc_path, layer_name):
    """
    执行相交分析
    参数：
        input_fc_path: 输入要素类的完整路径
        xzqh_fc_path: 行政区划要素类的完整路径
        output_fc_path: 输出要素类的完整路径
        layer_name: 图层名称（用于日志输出）
    """
    print(f"\n  正在处理：{layer_name}")
    print(f"    输入要素：{input_fc_path}")
    print(f"    行政区划：{xzqh_fc_path}")
    print(f"    输出路径：{output_fc_path}")

    # 获取输入要素数量
    input_count = get_feature_count(input_fc_path)
    print(f"    输入要素数量：{input_count}")

    # 如果输出已存在，先删除
    if arcpy.Exists(output_fc_path):
        arcpy.management.Delete(output_fc_path)
        print(f"    已删除已有输出要素类")

    # 构建相交输入参数
    # Intersect 工具接受多个输入要素类，以分号分隔
    # 格式为：[[要素类1, 等级], [要素类2, 等级]]
    intersect_input = [input_fc_path, xzqh_fc_path]

    start_time = time.time()

    # 执行相交操作
    # join_attributes="ALL" 保留所有字段
    # output_type="" 使用默认（与输入相同的几何类型，对于面与面相交为面）
    arcpy.analysis.Intersect(
        in_features=intersect_input,
        out_feature_class=output_fc_path,
        join_attributes="ALL",  # 保留所有属性字段
        output_type="INPUT"     # 输出类型与输入一致
    )

    elapsed = time.time() - start_time

    # 获取输出要素数量
    output_count = get_feature_count(output_fc_path)
    print(f"    输出要素数量：{output_count}")
    print(f"    处理耗时：{elapsed:.2f} 秒")
    print(f"    ✓ 完成！")

    return output_count


def print_field_info(fc_path, layer_name):
    """打印要素类的字段信息"""
    fields = arcpy.ListFields(fc_path)
    print(f"\n  {layer_name} 的字段列表（共 {len(fields)} 个字段）：")
    for field in fields:
        print(f"    - {field.name} ({field.type}, 长度: {field.length})")


# ============================================================
# 主程序
# ============================================================

def main():
    """主执行函数"""
    print_separator()
    print("图层相交分析脚本")
    print(f"开始时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
    print_separator()

    # 设置环境
    arcpy.env.overwriteOutput = True
    arcpy.env.workspace = input_gdb

    # ----------------------------------------------------------
    # 第1步：验证输入数据
    # ----------------------------------------------------------
    print("\n【第1步】验证输入数据...")
    print(f"  输入 GDB：{input_gdb}")

    if not arcpy.Exists(input_gdb):
        print(f"  ✗ 错误：输入 GDB 不存在！路径：{input_gdb}")
        return

    valid, missing, all_fcs = validate_input_layers(
        input_gdb, intersect_layers, xzqh_layer
    )

    if not valid:
        print(f"  ✗ 错误：以下图层在 GDB 中不存在：")
        for m in missing:
            print(f"    - {m}")
        print(f"\n  请检查图层名称是否正确。GDB 中可用的图层如上所列。")
        return

    print(f"  ✓ 所有需要的图层均已找到！")

    # ----------------------------------------------------------
    # 第2步：创建输出 GDB
    # ----------------------------------------------------------
    print("\n【第2步】创建输出 GDB...")
    create_output_gdb(output_gdb)

    # ----------------------------------------------------------
    # 第3步：获取行政区划图层信息
    # ----------------------------------------------------------
    print("\n【第3步】获取行政区划图层信息...")
    xzqh_path = find_feature_class_path(input_gdb, xzqh_layer)
    if xzqh_path is None:
        print(f"  ✗ 错误：无法定位行政区划图层 '{xzqh_layer}'")
        return

    xzqh_count = get_feature_count(xzqh_path)
    print(f"  行政区划图层路径：{xzqh_path}")
    print(f"  行政区划要素数量：{xzqh_count}")

    # 打印行政区划的字段信息
    print_field_info(xzqh_path, xzqh_layer)

    # ----------------------------------------------------------
    # 第4步：逐个执行相交分析
    # ----------------------------------------------------------
    print_separator()
    print("\n【第4步】执行相交分析...")
    print(f"  共需处理 {len(intersect_layers)} 个图层")

    results = []
    success_count = 0
    fail_count = 0

    for i, layer_name in enumerate(intersect_layers, 1):
        print(f"\n  ---- [{i}/{len(intersect_layers)}] ----")

        try:
            # 获取输入图层的完整路径
            input_fc_path = find_feature_class_path(input_gdb, layer_name)
            if input_fc_path is None:
                print(f"  ✗ 跳过：无法定位图层 '{layer_name}'")
                fail_count += 1
                results.append((layer_name, "失败", "无法定位图层", 0))
                continue

            # 构建输出要素类名称（添加后缀 _相交行政区划）
            output_fc_name = f"{layer_name}_相交行政区划"
            output_fc_path = os.path.join(output_gdb, output_fc_name)

            # 执行相交
            output_count = perform_intersect(
                input_fc_path, xzqh_path, output_fc_path, layer_name
            )

            success_count += 1
            results.append((layer_name, "成功", "", output_count))

        except arcpy.ExecuteError:
            error_msg = arcpy.GetMessages(2)
            print(f"  ✗ ArcPy 执行错误：{error_msg}")
            fail_count += 1
            results.append((layer_name, "失败", error_msg, 0))

        except Exception as e:
            print(f"  ✗ 未知错误：{str(e)}")
            fail_count += 1
            results.append((layer_name, "失败", str(e), 0))

    # ----------------------------------------------------------
    # 第5步：输出汇总报告
    # ----------------------------------------------------------
    print_separator()
    print("\n【第5步】处理结果汇总")
    print_separator()
    print(f"\n  成功：{success_count} 个")
    print(f"  失败：{fail_count} 个")
    print(f"  总计：{len(intersect_layers)} 个")
    print(f"\n  输出 GDB 路径：{output_gdb}")

    print(f"\n  {'图层名称':<30} {'状态':<8} {'输出要素数':<12} {'备注'}")
    print(f"  {'-' * 80}")
    for layer_name, status, note, count in results:
        count_str = str(count) if status == "成功" else "-"
        print(f"  {layer_name:<30} {status:<8} {count_str:<12} {note}")

    print(f"\n结束时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
    print_separator()
    print("脚本执行完毕！")


# ============================================================
# 入口点
# ============================================================

if __name__ == "__main__":
    main()