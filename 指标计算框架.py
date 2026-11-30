# -*- coding: utf-8 -*-
"""
2026年国土空间监测指标计算框架
================================
数据源：CDData1026-24-4523.gdb
指标列表：专题分析整理20260306.csv

基础空间操作：
  1. multi_intersect()     - 多图层相交
  2. buffer_cover()        - 缓冲区覆盖面积计算
  3. summarize_area()      - 按行政区+属性双条件汇总面积/长度/数量

结果输出：pandas DataFrame，按行政区（XZQDM/XZQMC）汇总
"""

import arcpy
import os
import time
import pandas as pd

# ===========================================================
# ① 路径配置
# ===========================================================
GDB       = r"D:\Pro Projects\2026国空监测指标计算\2026国空监测指标计算\三年\2024CDData20260605-24-4523.gdb"
SCRATCH   = r"D:\Pro Projects\2026国空监测指标计算\2026国空监测指标计算\三年\成果2024\scratch.gdb"   # 临时中间结果
RESULT_XLSX = r"D:\Pro Projects\2026国空监测指标计算\2026国空监测指标计算\三年\成果2024\指标计算结果汇总.xlsx"

arcpy.env.overwriteOutput = True
arcpy.env.addOutputsToMap = False
# ===========================================================
# ② 图层路径映射（GDB 内所有用到的图层）
# ===========================================================
def _fc(name):
    """返回 GDB 内要素类的完整路径"""
    return os.path.join(GDB, name)

LAYERS = {
    # ---- 行政区划 ----
    "行政区划24"          : _fc("行政区划24"),
    # ---- 国土变更 ----
    "成都市TKJ"           : _fc("成都市TKJ"),
    "成都市建设用地TKJ"   : _fc("成都市建设用地TKJ"),
    "城市国土空间监测区建设用地" : _fc("城市国土空间监测区建设用地"),
    "居住用地"            : _fc("居住用地"),
    "居住用地_CQJCFWA相交" : _fc("居住用地_CQJCFWA相交"),
    # ---- 监测区 ----
    "CQJCFWA"             : _fc("CQJCFWA"),
    # ---- 建筑 ----
    "CQNFWJZA"            : _fc("CQNFWJZA"),
    # ---- 道路（线层） ----
    "LRRL"                : _fc("LRRL"),   # 铁路
    "LRDL"                : _fc("LRDL"),   # 公路
    "LCTL"                : _fc("LCTL"),   # 城市道路
    "LVLL"                : _fc("LVLL"),   # 乡村道路
    # ---- 交通设施 ----
    "JTFWCZA"             : _fc("JTFWCZA"),  # 交通服务场站（面）
    "JTYSYDA"             : _fc("JTYSYDA"),  # 交通运输用地（面）
    "JTYSYDP"             : _fc("JTYSYDP"),  # 交通运输用地（点）
    # ---- 水域 ----
    "HYDA"                : _fc("HYDA"),   # 水域面
    "HYDL"                : _fc("HYDL"),   # 水域线
    # ---- 公园绿地 ----
    "GYYLDA"              : _fc("GYYLDA"),
    # ---- 应急避难场所 ----
    "YJBNA"               : _fc("YJBNA"),
    # ---- 内涝 ----
    "CSNLJSP"             : _fc("CSNLJSP"),  # 内涝积水点
    "CSNLJSL"             : _fc("CSNLJSL"),  # 内涝积水线
    # ---- 公用设施 ----
    "GYSSA"               : _fc("GYSSA"),   # 公用设施面
    "GYSSP"               : _fc("GYSSP"),   # 公用设施点
    # ---- 学校 ----
    "XXA"                 : _fc("XXA"),    # 学校面
    "XXP"                 : _fc("XXP"),    # 学校点
    # ---- 医疗 ----
    "YLJGA"               : _fc("YLJGA"),
    "YLJGP"               : _fc("YLJGP"),
    # ---- 福利机构 ----
    "FLJGA"               : _fc("FLJGA"),
    "FLJGP"               : _fc("FLJGP"),
    # ---- 文化活动 ----
    "WHHDA"               : _fc("WHHDA"),
    "WHHDP"               : _fc("WHHDP"),
    # ---- 文艺场馆 ----
    "WYCGA"               : _fc("WYCGA"),
    # ---- 体育 ----
    "TYHDA"               : _fc("TYHDA"),
    "TYHDP"               : _fc("TYHDP"),
    # ---- 机关团体 ----
    "JGTTA"               : _fc("JGTTA"),
    "JGTTP"               : _fc("JGTTP"),
    # ---- 福利 ----
    "FLJGA"               : _fc("FLJGA"),
    "FLJGP"               : _fc("FLJGP"),
    # ---- 社区通道 ----
    "CZZZA"               : _fc("CZZZA"),
}

# 行政区划字段（XZQDM=代码, XZQMC=名称）
# 行政区划字段（XZQDM=代码, XZQMC=名称）
XZQ_CODE = "XZQDM"
XZQ_NAME = "XZQMC"
CITY_TOTAL = "成都全市"

# 面积单位换算：GDB 面积字段单位为平方米，1亩=666.667㎡
SQM_PER_MU = 666.6667



# ===========================================================
# ③ 工具：确保 scratch GDB 存在
# ===========================================================
def ensure_scratch():
    if not arcpy.Exists(SCRATCH):
        arcpy.management.CreateFileGDB(os.path.dirname(SCRATCH),
                                       os.path.basename(SCRATCH))


# ===========================================================
# ④ 基础空间操作
# ===========================================================

def multi_intersect(input_layers, out_name, where_clauses=None):
    """
    多图层相交（保留所有属性）
    -------------------------------------------------------
    参数：
      input_layers  : list[str]  图层路径列表（第一个为主图层）
      out_name      : str        输出要素类名（存入 SCRATCH）
      where_clauses : list[str]  与 input_layers 等长的 WHERE 过滤，
                                 None 表示不过滤该层
    返回：输出要素类完整路径
    """
    ensure_scratch()
    out_fc = os.path.join(SCRATCH, out_name)

    # 先对各图层按属性筛选，创建图层视图
    lyr_list = []
    for i, fc in enumerate(input_layers):
        lyr = f"_lyr_{out_name}_{i}"
        wc = (where_clauses[i] if where_clauses and where_clauses[i] else None)
        arcpy.management.MakeFeatureLayer(fc, lyr, wc)
        lyr_list.append(lyr)

    arcpy.analysis.Intersect(
        in_features    = lyr_list,
        out_feature_class = out_fc,
        join_attributes = "ALL",
        output_type    = "INPUT"
    )

    # 清理临时图层
    for lyr in lyr_list:
        arcpy.management.Delete(lyr)

    print(f"  [相交] {out_name}: {arcpy.management.GetCount(out_fc)[0]} 个要素")
    return out_fc

def summarize_distinct_line_length(input_layers, out_name, where_clauses=None, group_field=XZQ_CODE):
    """
    输入多个线图层，进行属性过滤和去重处理（消重），并按行政区统计椭球长度。
    -------------------------------------------------------
    参数：
      input_layers : list[str]  线图层路径列表
      out_name     : str        中间结果名
      where_clauses: list[str]  对各图层的过滤条件（可选）
      group_field  : str        统计分组字段（默认行政区代码）
    返回：dict {XZQDM: length_m}
    """
    ensure_scratch()
    
    # 1. 准备要素层（处理过滤条件）
    lyr_list = []
    for i, fc in enumerate(input_layers):
        wc = None
        if isinstance(where_clauses, list):
            if i < len(where_clauses):
                wc = where_clauses[i]
        elif isinstance(where_clauses, str):
            # 如果是字符串，则默认只应用于 LCTL 图层（保持逻辑兼容性）
            if os.path.basename(fc) == "LCTL":
                wc = where_clauses
            
        lyr = f"_tmp_line_{out_name}_{i}"
        arcpy.management.MakeFeatureLayer(fc, lyr, wc)
        lyr_list.append(lyr)

    merged_fc = os.path.join(SCRATCH, f"{out_name}_merged")
    split_fc = os.path.join(SCRATCH, f"{out_name}_xzq_split")
    dissolved_fc = os.path.join(SCRATCH, f"{out_name}_dissolved")

    print(f"  [去重统计] 正在处理 {len(input_layers)} 个线图层...")
    
    # 2. 合并
    arcpy.management.Merge(lyr_list, merged_fc)
    
    # 3. 与行政区划相交
    arcpy.analysis.Intersect([merged_fc, LAYERS["行政区划24"]], split_fc)
    
    # 4. 消重（核心）
    arcpy.management.Dissolve(split_fc, dissolved_fc, [group_field])
    
    # 5. 统计
    result = geodesic_length_by_xzq(dissolved_fc, group_field)
    
    # 清理
    for lyr in lyr_list:
        arcpy.management.Delete(lyr)
    for fc in [merged_fc, split_fc, dissolved_fc]:
        if arcpy.Exists(fc):
            arcpy.management.Delete(fc)
            
    return result

def buffer_cover_JZYD(source_layers, cover_layer, radii, out_name="tmp",
                 where_clauses=None, cover_where=None):
    """
    缓冲区覆盖率计算（按行政区汇总）
    -------------------------------------------------------
    参数：
      source_layers : list[str]  缓冲源图层路径列表（支持多个，合并后缓冲）
      cover_layer   : str        被覆盖图层路径（如居住用地、监测区）
      radii         : list[float] 与 source_layers 等长的缓冲半径（米）
      out_name      : str        中间结果前缀
      where_clauses : list[str]  对 source_layers 的属性过滤
      cover_where   : str        对 cover_layer 的属性过滤
    返回：dict {XZQDM: {'buffer_area': xx, 'cover_total': xx, 'ratio': xx}}
    """
    ensure_scratch()
    buf_layers = []

    # 对每个源图层分别缓冲
    for i, (fc, r) in enumerate(zip(source_layers, radii)):
        lyr = f"_src_{out_name}_{i}"
        if isinstance(where_clauses, str):
            wc = where_clauses
        elif isinstance(where_clauses, list) and i < len(where_clauses):
            wc = where_clauses[i]
        else:
            wc = None
        arcpy.management.MakeFeatureLayer(fc, lyr, wc)
        buf_fc = os.path.join(SCRATCH, f"{out_name}_buf_{i}")
        arcpy.analysis.Buffer(lyr, buf_fc, f"{r} Meters",
                              dissolve_option="ALL")
        buf_layers.append(buf_fc)
        arcpy.management.Delete(lyr)

    # 合并所有缓冲结果并消除重叠
    merged_buf = os.path.join(SCRATCH, f"{out_name}_bufmerge")
    if len(buf_layers) > 1:
        arcpy.management.Merge(buf_layers, merged_buf)
        dissolved_buf = os.path.join(SCRATCH, f"{out_name}_bufdiss")
        arcpy.management.Dissolve(merged_buf, dissolved_buf)
    else:
        dissolved_buf = buf_layers[0]

    # 缓冲区与行政区划相交，获取各行政区缓冲面积
    #buf_xzq = os.path.join(SCRATCH, f"{out_name}_buf_xzq")
    #arcpy.analysis.Intersect([dissolved_buf, LAYERS["行政区划24"]],
    #                         buf_xzq, join_attributes="ALL")

    # 被覆盖图层（cover）与行政区划相交
    cov_lyr = f"_cov_{out_name}"
    arcpy.management.MakeFeatureLayer(cover_layer, cov_lyr, cover_where)
    #cov_xzq = os.path.join(SCRATCH, f"{out_name}_cov_xzq")
    #arcpy.analysis.Intersect([cov_lyr, LAYERS["行政区划24"]],
    #                         cov_xzq, join_attributes="ALL")
    #arcpy.management.Delete(cov_lyr)

    # 缓冲区与被覆盖图层再相交，得到覆盖面积
    covered = os.path.join(SCRATCH, f"{out_name}_covered")
    arcpy.analysis.Intersect([dissolved_buf, cov_lyr], covered,
                             join_attributes="ALL")

    # 汇总 covered 面积（缓冲相交派生结果无椭球字段，实时 geodesic 计算）
    covered_area = geodesic_area_by_xzq(covered, XZQ_CODE)
    # 汇总 cover 总面积（原始图层优先读椭球面积字段，缺失时实时计算）
    total_area   = geodesic_area_by_xzq(cov_lyr, XZQ_CODE)
    arcpy.management.Delete(cov_lyr)

    result = {}
    for code in total_area:
        ca = covered_area.get(code, 0)
        ta = total_area[code]
        result[code] = round(ca / ta * 100, 4) if ta > 0 else 0
    return result

def buffer_cover_XZQ(source_layers, cover_layer, radii, out_name="tmp",
                 where_clauses=None, cover_where=None):
    """
    缓冲区覆盖率计算（按行政区汇总）
    -------------------------------------------------------
    参数：
      source_layers : list[str]  缓冲源图层路径列表（支持多个，合并后缓冲）
      cover_layer   : str        被覆盖图层路径（如居住用地、监测区）
      radii         : list[float] 与 source_layers 等长的缓冲半径（米）
      out_name      : str        中间结果前缀
      where_clauses : list[str]  对 source_layers 的属性过滤
      cover_where   : str        对 cover_layer 的属性过滤
    返回：dict {XZQDM: {'buffer_area': xx, 'cover_total': xx, 'ratio': xx}}
    """
    ensure_scratch()
    buf_layers = []

    # 对每个源图层分别缓冲
    for i, (fc, r) in enumerate(zip(source_layers, radii)):
        lyr = f"_src_{out_name}_{i}"
        if isinstance(where_clauses, str):
            wc = where_clauses
        elif isinstance(where_clauses, list) and i < len(where_clauses):
            wc = where_clauses[i]
        else:
            wc = None
        arcpy.management.MakeFeatureLayer(fc, lyr, wc)
        buf_fc = os.path.join(SCRATCH, f"{out_name}_buf_{i}")
        arcpy.analysis.Buffer(lyr, buf_fc, f"{r} Meters",
                              dissolve_option="ALL")
        buf_layers.append(buf_fc)
        arcpy.management.Delete(lyr)

    # 合并所有缓冲结果并消除重叠
    merged_buf = os.path.join(SCRATCH, f"{out_name}_bufmerge")
    if len(buf_layers) > 1:
        arcpy.management.Merge(buf_layers, merged_buf)
        dissolved_buf = os.path.join(SCRATCH, f"{out_name}_bufdiss")
        arcpy.management.Dissolve(merged_buf, dissolved_buf)
    else:
        dissolved_buf = buf_layers[0]

    # 缓冲区与行政区划相交，获取各行政区缓冲面积
    buf_xzq = os.path.join(SCRATCH, f"{out_name}_buf_xzq")
    arcpy.analysis.Intersect([dissolved_buf, LAYERS["居住用地_CQJCFWA相交"]],
                             buf_xzq, join_attributes="ALL")

    # 被覆盖图层（cover）与行政区划相交
    cov_lyr = f"_cov_{out_name}"
    arcpy.management.MakeFeatureLayer(cover_layer, cov_lyr, cover_where)
    #cov_xzq = os.path.join(SCRATCH, f"{out_name}_cov_xzq")
    #arcpy.analysis.Intersect([cov_lyr, LAYERS["行政区划24"]],
    #                         cov_xzq, join_attributes="ALL")
    #arcpy.management.Delete(cov_lyr)

    # 缓冲区与被覆盖图层再相交，得到覆盖面积
    #covered = os.path.join(SCRATCH, f"{out_name}_covered")
    #arcpy.analysis.Intersect([dissolved_buf, cov_lyr], covered,
    #                         join_attributes="ALL")

    # 汇总 covered 面积（缓冲相交派生结果无椭球字段，实时 geodesic 计算）
    covered_area = geodesic_area_by_xzq(buf_xzq, XZQ_CODE)
    # 汇总 cover 总面积（原始图层优先读椭球面积字段，缺失时实时计算）
    total_area   = geodesic_area_by_xzq(cov_lyr, XZQ_CODE)
    arcpy.management.Delete(cov_lyr)

    result = {}
    for code in total_area:
        ca = covered_area.get(code, 0)
        ta = total_area[code]
        result[code] = round(ca / ta * 100, 4) if ta > 0 else 0
    return result

def buffer_cover_JCQ(source_layers, cover_layer, radii, out_name="tmp",
                 where_clauses=None, cover_where=None):
    """
    缓冲区覆盖率计算（按行政区汇总）
    -------------------------------------------------------
    参数：
      source_layers : list[str]  缓冲源图层路径列表（支持多个，合并后缓冲）
      cover_layer   : str        被覆盖图层路径（如居住用地、监测区）
      radii         : list[float] 与 source_layers 等长的缓冲半径（米）
      out_name      : str        中间结果前缀
      where_clauses : list[str]  对 source_layers 的属性过滤
      cover_where   : str        对 cover_layer 的属性过滤
    返回：dict {XZQDM: {'buffer_area': xx, 'cover_total': xx, 'ratio': xx}}
    """
    ensure_scratch()
    buf_layers = []

    # 对每个源图层分别缓冲
    for i, (fc, r) in enumerate(zip(source_layers, radii)):
        lyr = f"_src_{out_name}_{i}"
        if isinstance(where_clauses, str):
            wc = where_clauses
        elif isinstance(where_clauses, list) and i < len(where_clauses):
            wc = where_clauses[i]
        else:
            wc = None
        arcpy.management.MakeFeatureLayer(fc, lyr, wc)
        buf_fc = os.path.join(SCRATCH, f"{out_name}_buf_{i}")
        arcpy.analysis.Buffer(lyr, buf_fc, f"{r} Meters",
                              dissolve_option="ALL")
        buf_layers.append(buf_fc)
        arcpy.management.Delete(lyr)

    # 合并所有缓冲结果并消除重叠
    merged_buf = os.path.join(SCRATCH, f"{out_name}_bufmerge")
    if len(buf_layers) > 1:
        arcpy.management.Merge(buf_layers, merged_buf)
        dissolved_buf = os.path.join(SCRATCH, f"{out_name}_bufdiss")
        arcpy.management.Dissolve(merged_buf, dissolved_buf)
    else:
        dissolved_buf = buf_layers[0]

    # 缓冲区与行政区划相交，获取各行政区缓冲面积
    #buf_xzq = os.path.join(SCRATCH, f"{out_name}_buf_xzq")
    #arcpy.analysis.Intersect([dissolved_buf, LAYERS["行政区划24"]],
    #                         buf_xzq, join_attributes="ALL")

    # 被覆盖图层（cover）与行政区划相交
    cov_lyr = f"_cov_{out_name}"
    arcpy.management.MakeFeatureLayer(cover_layer, cov_lyr, cover_where)
    #cov_xzq = os.path.join(SCRATCH, f"{out_name}_cov_xzq")
    #arcpy.analysis.Intersect([cov_lyr, LAYERS["行政区划24"]],
    #                         cov_xzq, join_attributes="ALL")
    #arcpy.management.Delete(cov_lyr)

    # 缓冲区与被覆盖图层再相交，得到覆盖面积
    covered = os.path.join(SCRATCH, f"{out_name}_covered")
    arcpy.analysis.Intersect([dissolved_buf, cov_lyr], covered,
                             join_attributes="ALL")

    # 汇总 covered 面积（缓冲相交派生结果无椭球字段，实时 geodesic 计算）
    covered_area = geodesic_area_by_xzq(covered, XZQ_CODE)
    # 汇总 cover 总面积（原始图层优先读椭球面积字段，缺失时实时计算）
    total_area   = geodesic_area_by_xzq(cov_lyr, XZQ_CODE)
    arcpy.management.Delete(cov_lyr)
    result = {}
    for code in total_area:
        ca = covered_area.get(code, 0)
        ta = total_area[code]
        result[code] = round(ca / ta * 100, 4) if ta > 0 else 0
    return result

def summarize_area(fc, group_field=XZQ_CODE, where_clause=None,
                   unit="mu", mode="area"):
    """
    按行政区（+可选属性过滤）汇总椭球面积或椭球长度
    -------------------------------------------------------
    参数：
      fc           : str   要素类路径
      group_field  : str   分组字段，默认行政区代码
      where_clause : str   属性过滤条件
      unit         : str   面积: 'mu'（亩）| 'sqm'（平方米）
                           长度: 'km'（千米）| 'm'（米）
      mode         : str   'area'（面积）| 'length'（长度）

    说明：
      - mode='area'   优先读"椭球面积"字段（㎡），字段缺失时实时计算 geodesic 面积
      - mode='length' 优先读"椭球长度"字段（m），字段缺失时实时计算 geodesic 长度
    返回：dict {group_value: value}
    """
    if mode == "area":
        result = geodesic_area_by_xzq(fc, group_field, where_clause)
        if unit == "mu":
            result = {k: v / SQM_PER_MU for k, v in result.items()}
        # unit='sqm' → 保持平方米，不换算
    else:  # mode == "length"
        result = geodesic_length_by_xzq(fc, group_field, where_clause)
        if unit == "km":
            result = {k: v / 1000.0 for k, v in result.items()}
        # unit='m' → 保持米，不换算

    return result

def summarize_count(fc, group_field=XZQ_CODE, where_clause=None):
    """
    按行政区统计要素个数（用于机场、火车站等）
    返回：dict {group_value: count}
    """
    lyr = "_cnt_lyr_tmp"
    arcpy.management.MakeFeatureLayer(fc, lyr, where_clause)

    result = {}
    with arcpy.da.SearchCursor(lyr, [group_field]) as cur:
        for row in cur:
            code = row[0]
            result[code] = result.get(code, 0) + 1

    # 计算全市汇总
    if result:
        result[CITY_TOTAL] = sum(result.values())

    arcpy.management.Delete(lyr)
    return result

def calc_hhi(values_by_district):
    """
    计算赫芬达尔-赫希曼指数（HHI）均衡性
    -------------------------------------------------------
    参数：values_by_district : dict {区代码: 规模值}
    返回：float HHI（0~1，越小越均衡）
    """
    # 排除全市汇总项后再计算
    clean_values = {k: v for k, v in values_by_district.items() if k != CITY_TOTAL}
    total = sum(clean_values.values())
    if total == 0:
        return None
    hhi = sum((v / total) ** 2 for v in clean_values.values())
    return round(hhi, 6)

# ===========================================================
# ⑤ 内部辅助
# ===========================================================

def geodesic_area_by_xzq(fc, code_field, where_clause=None):
    """
    按行政区代码汇总椭球面积（㎡）。
    不再读取预计算字段，统一通过 Geometry.getArea('GEODESIC','SQUAREMETERS') 实时计算。
    返回：dict {code: 面积(㎡)}
    """
    result = {}
    lyr = "_geo_area_lyr_tmp"
    arcpy.management.MakeFeatureLayer(fc, lyr, where_clause)

    # 实时按 geodesic 计算
    with arcpy.da.SearchCursor(lyr, [code_field, "SHAPE@"]) as cur:
        for row in cur:
            code, geom = row[0], row[1]
            area = geom.getArea("GEODESIC", "SQUAREMETERS") if geom else 0
            result[code] = result.get(code, 0) + area
            
    # 计算全市汇总
    if result:
        result[CITY_TOTAL] = sum(result.values())

    arcpy.management.Delete(lyr)
    return result

def geodesic_length_by_xzq(fc, code_field, where_clause=None):
    """
    按行政区代码汇总椭球长度（m）。
    不再读取预计算字段，统一通过 Geometry.getLength("GEODESIC", "METERS") 实时计算。
    返回：dict {code: 长度(m)}
    """
    result = {}
    lyr = "_geo_len_lyr_tmp"
    arcpy.management.MakeFeatureLayer(fc, lyr, where_clause)

    # 实时通过 SHAPE@ 计算 geodesic 长度
    with arcpy.da.SearchCursor(lyr, [code_field, "SHAPE@"]) as cur:
        for row in cur:
            code, geom = row[0], row[1]
            length = geom.getLength("GEODESIC", "METERS") if geom else 0
            result[code] = result.get(code, 0) + length

    # 计算全市汇总
    if result:
        result[CITY_TOTAL] = sum(result.values())

    arcpy.management.Delete(lyr)
    return result


def _sum_area_by_xzq(fc, code_field, where_clause=None):
    """
    按行政区代码汇总椭球面积（㎡）—— 内部统一入口。
    等同于 geodesic_area_by_xzq()。
    """
    return geodesic_area_by_xzq(fc, code_field, where_clause)

def _get_xzq_info():
    """读取行政区划24，返回 {XZQDM: XZQMC} 映射"""
    info = {}
    with arcpy.da.SearchCursor(LAYERS["行政区划24"],
                               [XZQ_CODE, XZQ_NAME]) as cur:
        for row in cur:
            info[row[0]] = row[1]
    return info

def merge_geodesic_areas(area_dicts):
    """
    合并多个按行政区汇总的面积结果字典。
    参数:
        area_dicts: list[dict], 其中每个 dict 的格式为 {XZQDM: area}
    返回:
        合并后的 dict: {XZQDM: sum_area}
    """
    merged_result = {}
    for d in area_dicts:
        if not d:
            continue
        for code, area in d.items():
            merged_result[code] = merged_result.get(code, 0) + (area or 0)
    return merged_result

def merge_geodesic_lengths(length_dicts):
    """
    合并多个按行政区汇总的长度结果字典。
    参数:
        length_dicts: list[dict], 其中每个 dict 的格式为 {XZQDM: length}
    返回:
        合并后的 dict: {XZQDM: sum_length}
    """
    merged_result = {}
    for d in length_dicts:
        if not d:
            continue
        for code, length in d.items():
            merged_result[code] = merged_result.get(code, 0) + (length or 0)
    return merged_result

def _length_mul_width_by_xzq(fc, code_field, where_clause=None):
    """
    单独添加的功能：获取图层的椭球长度和WIDTH，每条记录相乘以后，根据XZQDM字段进行汇总
    返回: dict {XZQDM: area(㎡)}
    """
    result = {}
    lyr = "_len_wid_lyr_tmp"
    arcpy.management.MakeFeatureLayer(fc, lyr, where_clause)
    
    # 读SHAPE@实时计算 geodesic 长度
    with arcpy.da.SearchCursor(lyr, [code_field, "SHAPE@", "WIDTH"]) as cur:
        for row in cur:
            code = row[0]
            geom = row[1]
            length = geom.getLength("GEODESIC", "METERS") if geom else 0
            width = row[2] or 0
            try:
                area = float(length) * float(width)
            except:
                area = 0
            result[code] = result.get(code, 0) + area
                
    # 计算全市汇总
    if result:
        result[CITY_TOTAL] = sum(result.values())

    arcpy.management.Delete(lyr)
    return result
# ===========================================================
# ⑥ 指标计算函数
# ===========================================================
# 每个函数返回 dict: {XZQDM: 计算结果值}

# ---------- 城市土地利用 ----------

def calc_国土开发强度():
    """
    建设用地面积 / 行政区域面积 × 100  (%)
    全域，图层：成都市建设用地TKJ / 行政区划24  """

    # ── 分子：各行政区下建设用地的椭球面积汇总（㎡）──────────────────
    # 成都市建设用地TKJ 含 XZQDM 字段，可直接按行政区分组
    numerator = geodesic_area_by_xzq(
        LAYERS["成都市建设用地TKJ"], XZQ_CODE
    )
    # 分母：行政区划24 每个行政区自身的椭球面积（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["行政区划24"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result 

def calc_绿地率():
    """
    （公园+绿地+广场）/ 城市国土空间监测区建设用地面积 × 100  (%)
    监测区，图层：GYYLDA / 城市国土空间监测区建设用地    """

    # ── 分子：各行政区下 GYYLDA 的椭球面积汇总（㎡）─────────────────
    # GYYLDA 含公园、绿地、广场，无需额外属性过滤，直接全部汇总
    numerator = geodesic_area_by_xzq(LAYERS["GYYLDA"], XZQ_CODE)

    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_蓝绿空间比例():
    """(绿地面积+水域面积)/监测区面积 (%), 监测区"""
    # 绿地: 成都市TKJ, DLBM IN('0810','0810A','0301','0302','0305','0307',
    #         '0401','0403','0404','0303','0304','0306','0402','1105','1106','1108')
    # 水域: 成都市TKJ, DLBM IN('1101','1102','1103','1104','1107','1110')
    # 绿地面积+水域面积: 成都市TKJ、CQJCFWA
    # ── 分子：各行政区下绿地面积+水域面积的椭球面积汇总（㎡）──────────────────
    # 绿地面积+水域面积来源于2024年国土变更数据库；
    dlbm_filter = (
        "DLBM IN ('0810','0810A','0301','0302','0305','0307','0401','0403','0404','0303','0304','0306','0402','1105','1106','1108','1101','1102','1103','1104','1107','1110')"
    )
    
    # 首先对成都市TKJ和CQJCFWA进行相交操作取交集
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["成都市TKJ"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect",
        where_clauses=[dlbm_filter, None]
    )


    numerator = geodesic_area_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下CQJCFWA的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["CQJCFWA"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_居住用地比例():
    """居住用地面积与/城市国土空间监测区建设用地面积 (%), 监测区"""
    # ── 分子：各行政区下居住用地的椭球面积汇总（㎡）──────────────────
    # 居住用地面积来源于2024年国土变更数据库；
    # 首先对居住用地和城市国土空间监测区建设用地面积进行相交操作取交集
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["居住用地"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect",
        where_clauses=[None, None]
    )
    numerator = geodesic_area_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_商业用地比例():
    """商业用地面积/城市国土空间监测区建设用地面积 (%), 监测区"""
    # 商业用地: 成都市TKJ, DLBM='05H1'
    # ── 分子：各行政区下商业用地的椭球面积汇总（㎡）──────────────────
    # 商业用地面积来源于2024年国土变更数据库；
    dlbm_filter = (
        "DLBM IN ('05H1')"
    )
    # 首先对成都市TKJ和城市国土空间监测区建设用地面积进行相交操作取交集
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["成都市TKJ"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect",
        where_clauses=[dlbm_filter, None]
    )
    numerator = geodesic_area_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_工业用地比例():
    """工业用地面积/城市国土空间监测区建设用地面积 (%), 监测区"""
    # 工业用地: 成都市TKJ, DLBM='0601'
    # ── 分子：各行政区下工业用地的椭球面积汇总（㎡）──────────────────
    # 工业用地面积来源于2024年国土变更数据库；
    dlbm_filter = (
        "DLBM IN ('0601')"
    )
        # 首先对成都市TKJ和城市国土空间监测区建设用地面积进行相交操作取交集
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["成都市TKJ"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect",
        where_clauses=[dlbm_filter, None]
    )
    numerator = geodesic_area_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_医疗用地面积比例():
    """医疗用地面积/城市国土空间监测区建设用地面积 (%), 监测区, 图层:YLJGA"""
    # 医疗用地: YLJGA
    # ── 分子：各行政区下医疗用地的椭球面积汇总（㎡）──────────────────
    # 医疗用地面积来源于2024年国土变更数据库；
    # 首先对YLJGA和城市国土空间监测区建设用地面积进行相交操作取交集
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["YLJGA"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect",
        where_clauses=[None, None]
    )
    numerator = geodesic_area_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_社会福利机构用地比例():
    """社会福利机构用地面积/监测区建设用地面积 (%), 监测区, 图层:FLJGA"""
    # 社会福利机构用地: FLJGA
    # ── 分子：各行政区下社会福利机构用地的椭球面积汇总（㎡）──────────────────
    # 社会福利机构用地面积来源于2024年国土变更数据库；
    # 首先对FLJGA和城市国土空间监测区建设用地面积进行相交操作取交集
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["FLJGA"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect",
        where_clauses=[None, None]
    )
    numerator = geodesic_area_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_文体活动用地比例():
    """文体活动用地面积/监测区建设用地面积 (%), 监测区, 图层:WYCGA,WHHDA,TYHDA"""
    # 文体活动用地: WYCGA,WHHDA,TYHDA
    # ── 分子：各行政区下文体活动用地的椭球面积汇总（㎡）──────────────────
    # 文体活动用地面积来源于2024年国土变更数据库；
    # 首先对WYCGA、WHHDA、TYHDA和城市国土空间监测区建设用地面积分别进行相交操作取交集
    intersect_fc1 = multi_intersect(
        input_layers=[LAYERS["WYCGA"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect1",
        where_clauses=[None, None]
    )
    numerator_1 = geodesic_area_by_xzq(intersect_fc1, XZQ_CODE)
    intersect_fc2 = multi_intersect(
        input_layers=[LAYERS["WHHDA"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect2",
        where_clauses=[None, None]
    )
    numerator_2 = geodesic_area_by_xzq(intersect_fc2, XZQ_CODE)
    intersect_fc3 = multi_intersect(
        input_layers=[LAYERS["TYHDA"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect3",
        where_clauses=[None, None]
    )
    numerator_3 = geodesic_area_by_xzq(intersect_fc3, XZQ_CODE)

    numerator = merge_geodesic_areas([numerator_1, numerator_2, numerator_3])
    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_公用设施用地比例():
    """公用设施用地面积/监测区建设用地面积 (%), 监测区, 图层:GYSSA"""
    # 公用设施用地: GYSSA
    # ── 分子：各行政区下公用设施用地的椭球面积汇总（㎡）──────────────────
    # 公用设施用地面积来源于2024年国土变更数据库；
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["GYSSA"], LAYERS["城市国土空间监测区建设用地"]],
        out_name="lanlv_intersect",
        where_clauses=[None, None]
    )
    numerator = geodesic_area_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下城市国土空间监测区建设用地的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_城镇建设用地面积():
    """监测范围内建设用地面积总和 (亩), 监测区, 图层:城市国土空间监测区建设用地"""
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)
    # ── 计算亩 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        if denom > 0:
            result[code] = round(denom / SQM_PER_MU, 4)
        else:
            result[code] = None

    return result

def calc_建筑密度():
    """建筑基地总面积/建设用地面积 (%), 监测区"""
    # 建筑基地: CQNFWJZA, FAREA字段
    # 建设用地: 成都市建设用地TKJ
    # ── 分子：各行政区下建筑基地的椭球面积汇总（㎡）──────────────────
    # 建筑基地面积来源于2024年国土变更数据库；
    result = {}
    lyr = "_build_dens_lyr"
    arcpy.management.MakeFeatureLayer(LAYERS["CQNFWJZA"], lyr)
    # 实时汇总
    with arcpy.da.SearchCursor(lyr, [XZQ_CODE, "FAREA"]) as cur:
        for row in cur:
            code, area = row[0], row[1] or 0
            result[code] = result.get(code, 0) + area

    # 计算全市汇总
    if result:
        result[CITY_TOTAL] = sum(result.values())

    arcpy.management.Delete(lyr)
    numerator = result
    # ── 分母：各行政区下成都市建设用地TKJ的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["城市国土空间监测区建设用地"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

# ---------- 交通便捷 ----------

def calc_城区道路网密度():
    """路网总长度/监测区面积 (米/亩), 监测区, 图层:LCTL,CQJCFWA"""
    # 路网总长度/监测区面积: LCTL,CQJCFWA
    # ── 分子：各行政区下路网总长度（米）──────────────────
    # 路网总长度来源于2024年国土变更数据库；
    intersect_fc = multi_intersect(
        input_layers=[LAYERS["LCTL"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect",
        where_clauses=[None, None]
    )
    numerator = geodesic_length_by_xzq(intersect_fc, XZQ_CODE)
    # ── 分母：各行政区下CQJCFWA的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["CQJCFWA"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(round(numer / 1000, 4) / round(denom / 1000000, 4), 4)
        else:
            result[code] = None

    return result

def calc_全域道路密度():
    """路网总长度(LRRL+LCTL+LRDL+LVLL)/行政区面积 (米/亩), 全域"""
    # 路网总长度/行政区面积: LRRL+LCTL+LRDL+LVLL,行政区划24
    # ── 分子：各行政区下路网总长度（米）──────────────────
    # 使用新增的去重统计函数，避免线层重叠导致的重复计算
    numerator = summarize_distinct_line_length(
        input_layers=[LAYERS["LRRL"], LAYERS["LCTL"], LAYERS["LRDL"], LAYERS["LVLL"]],
        out_name="quanyu_road_distinct",
        where_clauses=None
    )
    
    # ── 分母：各行政区下行政区划24的椭球面积汇总（㎡）
    denominator = geodesic_area_by_xzq(LAYERS["行政区划24"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(round(numer / 1000, 4) / round(denom / 1000000, 4), 4)
        else:
            result[code] = None

    return result

def calc_轨道站点800米半径覆盖通勤比例():
    """轨道站点缓冲面积/居住用地面积 (%), 监测区, 缓冲:800米"""
    # 轨道站点: JTYSYDA+JTYSYDP, CCN='轨道交通站点（地铁站）'
    result = buffer_cover_JZYD([LAYERS['JTYSYDA'],LAYERS['JTYSYDP']],LAYERS['居住用地_CQJCFWA相交'], [800,800], where_clauses=["CCN='轨道交通站点（地铁站）'","CCN='轨道交通站点（地铁站）'"])
    return result

def calc_高速公路线路长度():
    """统计高速公路线路长度 (千米), 全域, 图层:LRDL, RTEG='高速'"""
    # 高速公路线路长度: LRDL，RTEG='高速'
    # ── 分子：各行政区下高速公路长度（千米）──────────────────
    # 高速公路长度来源于2024年国土变更数据库；
    numerator = geodesic_length_by_xzq(LAYERS["LRDL"], XZQ_CODE, where_clause="RTEG='高速'")

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, length in numerator.items():
        if length > 0:
            result[code] = round(length / 1000, 4)
        else:
            result[code] = None

    return result

def calc_机场个数():
    """统计机场个数 (个), 全域, 图层:JTFWCZA, TYPE='机场'"""
    # 统计机场个数: JTFWCZA, CCN='机场'
    # ── 分子：各行政区下机场个数（个）──────────────────
    # 机场个数来源于2024年国土变更数据库；
    result = summarize_count(LAYERS["JTFWCZA"], XZQ_CODE, where_clause="CCN='机场'")
    return result

def calc_机场用地面积():
    """统计机场面积 (亩), 全域, 图层:JTFWCZA, TYPE='机场'"""
    # 统计机场面积: JTFWCZA, CCN='机场'
    # ── 分子：各行政区下机场面积（亩）──────────────────
    # 机场面积来源于2024年国土变更数据库；
    result = summarize_area(LAYERS["JTFWCZA"], XZQ_CODE, mode="area", unit="mu", where_clause="CCN='机场'")
    return result

def calc_火车站个数():
    """统计火车站个数 (个), 监测区, 图层:JTFWCZA, TYPE='火车站'"""
    # 统计火车站个数: JTFWCZA, TYPE='火车站'
    # ── 分子：各行政区下火车站个数（个）──────────────────
    # 火车站个数来源于2024年国土变更数据库；
    result = summarize_count(LAYERS["JTFWCZA"], XZQ_CODE, where_clause="TYPE='火车站'")
    return result

def calc_火车站用地面积():
    """统计火车站面积 (亩), 监测区, 图层:JTFWCZA, TYPE='火车站'"""
    # 统计火车站面积: JTFWCZA, TYPE='火车站'
    # ── 分子：各行政区下火车站面积（亩）──────────────────
    # 火车站面积来源于2024年国土变更数据库；
    result = summarize_area(LAYERS["JTFWCZA"], XZQ_CODE, mode="area", unit="mu", where_clause="TYPE='火车站'")
    return result

def calc_长途汽车站个数():
    """统计长途汽车站个数 (个), 监测区, 图层:JTFWCZA, TYPE='长途汽车站'"""
    # 统计长途汽车站个数: JTFWCZA, TYPE='长途汽车站'
    # ── 分子：各行政区下长途汽车站个数（个）──────────────────
    # 长途汽车站个数来源于2024年国土变更数据库；
    result = summarize_count(LAYERS["JTFWCZA"], XZQ_CODE, where_clause="TYPE='长途汽车站'")
    return result

def calc_长途汽车站用地面积():
    """统计长途汽车站面积 (亩), 监测区, 图层:JTFWCZA, TYPE='长途汽车站'"""
    # 统计长途汽车站面积: JTFWCZA, TYPE='长途汽车站'
    # ── 分子：各行政区下长途汽车站面积（亩）──────────────────
    # 长途汽车站面积来源于2024年国土变更数据库；
    result = summarize_area(LAYERS["JTFWCZA"], XZQ_CODE, mode="area", unit="mu", where_clause="TYPE='长途汽车站'")
    return result

def calc_港口客运码头个数():
    """统计码头个数 (个), 监测区, 图层:JTFWCZA, TYPE='码头'"""
    # 统计码头个数: JTFWCZA, TYPE='码头'
    # ── 分子：各行政区下码头个数（个）──────────────────
    # 码头个数来源于2024年国土变更数据库；
    result = summarize_count(LAYERS["JTFWCZA"], XZQ_CODE, where_clause="TYPE='码头'")
    return result

def calc_港口客运码头用地面积():
    """统计码头面积 (亩), 监测区, 图层:JTFWCZA, TYPE='码头'"""
    # 统计码头面积: JTFWCZA, TYPE='码头'
    # ── 分子：各行政区下码头面积（亩）──────────────────
    # 码头面积来源于2024年国土变更数据库；
    result = summarize_area(LAYERS["JTFWCZA"], XZQ_CODE, mode="area", unit="mu", where_clause="TYPE='码头'")
    return result

def calc_对外交通便利度():
    """铁路+公路+城市道路(快速路/主干路)总长度 (千米), 全域"""
    # LRRL全部 + LRDL全部 + LCTL WHERE TYPE IN('快速路','主干路')
    # 铁路+公路+城市道路(快速路/主干路)总长度 (千米)
    # ── 分子：各行政区下铁路+公路+城市道路(快速路/主干路)去重总长度（米）──────────────────
    numerator_m = summarize_distinct_line_length(
        input_layers=[LAYERS["LRRL"], LAYERS["LCTL"], LAYERS["LRDL"]],
        out_name="dwjt_distinct",
        where_clauses=[None, "TYPE IN('快速路','主干路')", None]
    )

    # ── 计算千米 ─────────────────────────────────────────────────────
    result = {}
    for code, length in numerator_m.items():
        if length > 0:
            result[code] = round(length / 1000, 4)
        else:
            result[code] = None

    return result

def calc_城区道路面积率():
    """(轨道+公路+城市道路+交通场站)/城区面积 (%), 监测区
    1.轨道交通用地：LRRL长度*1435mm (1.435m)
    2.公路用地：LRDL长度*路宽（WIDTH字段）
    3.城市道路用地：LCTL长度*路宽（WIDTH字段）
    4.交通服务场站用地：JTFWCZA统计面积
    5.城区范围面积：CQJCFWA统计面积
    6.城区道路面积率：（轨道交通用地+公路用地+城镇村道路用地+交通服务场站用地）/城区范围面积
    """
    # ── 分子：各行政区下(轨道+公路+城市道路+交通场站)面积（㎡）──────────────────
    
    # 1.轨道交通面积 (㎡) = LRRL 长度 * 1.435
    intersect_fc1 = multi_intersect(
        input_layers=[LAYERS["LRRL"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect1",
        where_clauses=[None, None]
    )
    len_dict1 = geodesic_length_by_xzq(intersect_fc1, XZQ_CODE)


    numerator1 = {k: v * 1.435 for k, v in len_dict1.items()}
    # 2.公路用地面积 (㎡) = LRDL 长度 * WIDTH
    intersect_fc2 = multi_intersect(
        input_layers=[LAYERS["LRDL"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect2",
        where_clauses=[None, None]
    )

    numerator2 = _length_mul_width_by_xzq(intersect_fc2, XZQ_CODE,where_clause="WIDTH > 0")
    # 3.城市道路用地面积 (㎡) = LCTL 长度 * WIDTH
    intersect_fc3 = multi_intersect(
        input_layers=[LAYERS["LCTL"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect3",
        where_clauses=[None, None]
    )

    numerator3 = _length_mul_width_by_xzq(intersect_fc3, XZQ_CODE,where_clause="WIDTH > 0")
    # 4.交通场站面积 (㎡) = JTFWCZA 面积
    intersect_fc4 = multi_intersect(
        input_layers=[LAYERS["JTFWCZA"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect4",
        where_clauses=[None, None]
    )
    numerator4 = geodesic_area_by_xzq(intersect_fc4, XZQ_CODE)
    # 汇总分子各项面积
    numerator_sum = merge_geodesic_areas([numerator1, numerator2, numerator3, numerator4])
    # ── 分母：城区范围面积 CQJCFWA（㎡）────────────────────────────────────────
    denominator = geodesic_area_by_xzq(LAYERS["CQJCFWA"], XZQ_CODE)
    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator_sum.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_水面率():
    """水域面积/全域面积 (%), 全域, 图层:HYDA，行政区划24"""
    # ── 分子：各行政区下水域面积（㎡）──────────────────
    numerator = geodesic_area_by_xzq(LAYERS["HYDA"], XZQ_CODE)

    # ── 分母：各行政区下全域面积（㎡）────────────────────────────────────────
    denominator = geodesic_area_by_xzq(LAYERS["行政区划24"], XZQ_CODE)

    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator.get(code, 0)
        if denom > 0:
            result[code] = round(numer / denom * 100, 4)
        else:
            result[code] = None

    return result

def calc_避难场所有效避难覆盖率():
    """YJBNA缓冲500米面积/监测区面积 (%), 监测区"""
    # YJBNA，CQJCFWA, 500米缓冲区
    result = buffer_cover_JZYD([LAYERS['YJBNA']],LAYERS['CQJCFWA'], [500])
    return result

def calc_超高层建筑数量():
    """HEIGHT>100的建筑数量 (幢), 监测区, 图层:CQNFWJZA"""
    result = summarize_count(LAYERS['CQNFWJZA'], where_clause="HEIGHT>100")
    return result

def calc_城区透水面积占比():
    """1-(建筑+道路+广场)/城区面积 (%)
    1.单体建筑占地面积：CQNFWJZA图层，FAREA字段
    2.道路面积：LCTL*路宽（WIDTH字段）+LRDL*路宽（WIDTH字段）
    3.广场面积:GYYLD图层，属性：CCN = '广场'
    4.城区面积：CQJCFWA
    5.计算公式：1-（单体建筑占地面积+道路面积+广场面积）/城区面积*100%
    """
    # 建筑:CQNFWJZA FAREA字段; 道路:LCTL+LRDL WIDTH; 广场:GYYLDA CCN='广场'
    # ── 分子：各行政区下(建筑+道路+广场)面积（㎡）──────────────────
    # 2.单体建筑占地面积
    result = {}
    lyr = "_trans_area_lyr"
    arcpy.management.MakeFeatureLayer(LAYERS["CQNFWJZA"], lyr)
    intersect_fc1 = multi_intersect(
        input_layers=[lyr, LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect1",
        where_clauses=[None, None]
    )
    # 实时汇总
    with arcpy.da.SearchCursor(intersect_fc1, [XZQ_CODE, "FAREA"]) as cur:
        for row in cur:
            code, area = row[0], row[1] or 0
            result[code] = result.get(code, 0) + area

    # 计算全市汇总
    if result:
        result[CITY_TOTAL] = sum(result.values())

    arcpy.management.Delete(lyr)
    numerator1 = result
    # 2.道路面积：LCTL*路宽（WIDTH字段）+LRDL*路宽（WIDTH字段）
    intersect_fc2 = multi_intersect(
        input_layers=[LAYERS["LRDL"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect2",
        where_clauses=[None, None]
    )
    numerator2 = _length_mul_width_by_xzq(intersect_fc2, XZQ_CODE,where_clause="WIDTH > 0")
    intersect_fc3 = multi_intersect(
        input_layers=[LAYERS["LCTL"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect3",
        where_clauses=[None, None]
    )
    numerator3 = _length_mul_width_by_xzq(intersect_fc3, XZQ_CODE,where_clause="WIDTH > 0")
    # 3.广场面积:GYYLD图层，属性：CCN = '广场'
    intersect_fc4 = multi_intersect(
        input_layers=[LAYERS["GYYLDA"], LAYERS["CQJCFWA"]],
        out_name="lanlv_intersect4",
        where_clauses=[None, None]
    )
    numerator4 = geodesic_area_by_xzq(intersect_fc4, XZQ_CODE,where_clause="CCN = '广场'")
    
    # 汇总分子各项面积
    numerator_sum = merge_geodesic_areas([numerator1, numerator2, numerator3, numerator4])
    print (numerator_sum)
    # ── 分母：城区范围面积 CQJCFWA（㎡）────────────────────────────────────────
    denominator = geodesic_area_by_xzq(LAYERS["CQJCFWA"], XZQ_CODE)
    # ── 计算比例 ─────────────────────────────────────────────────────
    result = {}
    for code, denom in denominator.items():
        numer = numerator_sum.get(code, 0)
        if denom > 0:
            result[code] = round((1-numer / denom)* 100, 4)
        else:
            result[code] = None

    return result

def calc_城市内涝积水点线覆盖率():
    """内涝缓冲500米面积/监测区面积 (%), 监测区"""
    # CSNLJSL、CSNLJSP，CQJCFWA, 500米缓冲区
    result = buffer_cover_JZYD([LAYERS['CSNLJSL'],LAYERS['CSNLJSP']],LAYERS['CQJCFWA'], [500,500])
    return result

def calc_消防站覆盖率():
    """(标准消防站1500米+小微型1000米)缓冲面积/监测区面积 (%), 监测区"""
    # 标准: GYSSA+GYSSP CCN='消防站' AND TYPE<>'微型消防站', 缓冲1500米
    # 小微: GYSSA+GYSSP CCN='消防站' AND TYPE='微型消防站',  缓冲1000米
    # 两类合并dissolve后与CQJCFWA相交计算覆盖率
    result = buffer_cover_JZYD([LAYERS['GYSSA'],LAYERS['GYSSP']],LAYERS['CQJCFWA'], [1500,1000], where_clauses=["CCN='消防站' AND TYPE<>'微型消防站'","CCN='消防站' AND TYPE='微型消防站'"])
    return result

def calc_公安派出所覆盖率():
    """公安派出所3000米缓冲面积/监测区面积 (%), 监测区"""
    # JGTTA、JGTTP、CQJCFWA, 3000米缓冲区
    result = buffer_cover_JZYD([LAYERS['JGTTA'],LAYERS['JGTTP']],LAYERS['CQJCFWA'], [3000,3000])
    return result

# ---------- 公共服务15/10/5分钟覆盖率 ----------

def calc_幼儿园步行5分钟覆盖率():
    """幼儿园300米缓冲/居住用地 (%), 监测区"""
    # XXA+XXP, TYPE IN('幼儿园','幼儿园（含幼托）'), 缓冲300米
    result = buffer_cover_JZYD([LAYERS['XXA'],LAYERS['XXP']],LAYERS['居住用地_CQJCFWA相交'], [300,300], where_clauses=["TYPE IN('幼儿园','幼儿园（含幼托）')","TYPE IN('幼儿园','幼儿园（含幼托）')"])
    #2023年及24年算法
    #result = buffer_cover_JZYD([LAYERS['XXA'],LAYERS['XXP']],LAYERS['居住用地_CQJCFWA相交'], [300,300], where_clauses=["CCN IN('幼儿园')","CCN IN('幼儿园')"])

    return result

def calc_小学个数():
    """小学个数 (个), 监测区, XXA+XXP, CCN='中小学' AND TYPE='小学'"""
    
    # 分别统计面图层(XXA)和点图层(XXP)中的小学个数
    result_1 = summarize_count(LAYERS["XXA"], XZQ_CODE, where_clause="CCN='中小学' AND TYPE='小学'")
    result_2 = summarize_count(LAYERS["XXP"], XZQ_CODE, where_clause="CCN='中小学' AND TYPE='小学'")
    
    # 将两个图层的结果按行政区代码进行合并
    result = {}
    all_codes = set(list(result_1.keys()) + list(result_2.keys()))
    for code in all_codes:
        result[code] = result_1.get(code, 0) + result_2.get(code, 0)
        
    return result

def calc_小学设施步行10分钟覆盖率():
    """小学500米缓冲/居住用地 (%), 监测区"""
    # XXA+XXP, CCN = '中小学' AND TYPE = '小学', 缓冲500米
    result = buffer_cover_JZYD([LAYERS['XXA'],LAYERS['XXP']],LAYERS['居住用地_CQJCFWA相交'], [500,500], where_clauses=["CCN = '中小学' AND TYPE = '小学'","CCN = '中小学' AND TYPE = '小学'"])
    return result


def calc_中学个数():
    """中学个数 (个), 监测区, XXA+XXP, CCN='中小学' AND TYPE<>'小学'"""
    # 分别统计面图层(XXA)和点图层(XXP)中的中学个数
    result_1 = summarize_count(LAYERS["XXA"], XZQ_CODE, where_clause="CCN='中小学' AND TYPE <> '小学'")
    result_2 = summarize_count(LAYERS["XXP"], XZQ_CODE, where_clause="CCN='中小学' AND TYPE <> '小学'")
    
    # 将两个图层的结果按行政区代码进行合并
    result = {}
    all_codes = set(list(result_1.keys()) + list(result_2.keys()))
    for code in all_codes:
        result[code] = result_1.get(code, 0) + result_2.get(code, 0)
    
    return result

def calc_中学设施步行15分钟覆盖率():
    """中学1000米缓冲/居住用地 (%), 监测区"""
    # XXA+XXP, CCN = '中小学' AND TYPE <> '小学', 缓冲1000米
    result = buffer_cover_JZYD([LAYERS['XXA'],LAYERS['XXP']],LAYERS['居住用地_CQJCFWA相交'], [1000,1000], where_clauses=["CCN = '中小学' AND TYPE <> '小学'","CCN = '中小学' AND TYPE <> '小学'"])
    return result


def calc_专门学校个数():
    """专门学校(工读学校)个数 (个), 全域, XXA, CCN='专门学校（工读学校）'"""
    # 统计面图层(XXA)中的专门学校(工读学校)个数
    result = summarize_count(LAYERS["XXA"], XZQ_CODE, where_clause="CCN='专门学校（工读学校）'")
    
    return result


def calc_休闲设施15分钟覆盖率():
    """GYYLDA 1000米缓冲/居住用地 (%), 监测区"""
    # GYYLDA, 缓冲1000米
    result = buffer_cover_JZYD([LAYERS['GYYLDA']],LAYERS['居住用地_CQJCFWA相交'], [1000,1000])
    return result


def calc_商业服务业步行10分钟覆盖率():
    """商业用地500米缓冲/居住用地 (%), 监测区"""
    # 成都市TKJ, DLBM='05H1', 缓冲500米
    result = buffer_cover_JZYD([LAYERS['成都市TKJ']],LAYERS['居住用地_CQJCFWA相交'], [500,500], where_clauses="DLBM = '05H1'")
    return result


def calc_医院行车5分钟3公里覆盖率():
    """医院3000米缓冲/居住用地 (%), 监测区"""
    # YLJGA, CCN='医院' AND TYPE<>'专科医院' AND NAME NOT LIKE '%美容%',缓冲3000米
    result = buffer_cover_JZYD([LAYERS['YLJGA']],LAYERS['居住用地_CQJCFWA相交'], [3000,3000], where_clauses="CCN='医院' AND TYPE<>'专科医院' AND NAME NOT LIKE '%美容%'")
    return result


def calc_社区卫生服务设施步行15分钟覆盖率():
    """社区卫生中心1000米+卫生站300米缓冲/居住用地 (%), 监测区"""
    # YLJGA、YLJGP, CCN = '社区卫生服务设施' 做缓冲区(TYPE= '社区卫生服务中心'做1000米缓冲区、TYPE= '社区卫生服务站'做300米缓冲区）
    result = buffer_cover_JZYD([LAYERS['YLJGA'],LAYERS['YLJGP'],LAYERS['YLJGA'],LAYERS['YLJGP']],LAYERS['居住用地_CQJCFWA相交'], [1000,1000,300,300], where_clauses=["CCN = '社区卫生服务设施' AND TYPE = '社区卫生服务中心'","CCN = '社区卫生服务设施' AND TYPE = '社区卫生服务中心'","CCN = '社区卫生服务设施' AND TYPE = '社区卫生服务站'","CCN = '社区卫生服务设施' AND TYPE = '社区卫生服务站'"])
    
    return result


def calc_社区养老设施步行5分钟覆盖率():
    """养老设施300米缓冲/居住用地 (%), 监测区"""
    # FLJGA+FLJGP, CCN='养老设施', 缓冲300米
    result = buffer_cover_JZYD([LAYERS['FLJGA'],LAYERS['FLJGP']],LAYERS['居住用地_CQJCFWA相交'], [300,300], where_clauses="CCN='养老设施'")
    return result


def calc_社区文化活动设施步行15分钟覆盖率():
    """文化活动中心1000米+活动站300米缓冲/居住用地 (%), 监测区"""
    # WHHDA、WHHDP, TYPE IN('文化活动中心（街道）','文化活动中心（社区）')  做缓冲区1000米，TYPE IN('文化活动站（社区）')做300米缓冲区
    result = buffer_cover_JZYD([LAYERS['WHHDA'],LAYERS['WHHDP'],LAYERS['WHHDA'],LAYERS['WHHDP']],LAYERS['居住用地_CQJCFWA相交'], [1000,1000,300,300], where_clauses=["TYPE IN('文化活动中心（街道）')","TYPE IN('文化活动中心（街道）')","TYPE IN('文化活动站（社区）')","TYPE IN('文化活动站（社区）')"])
    return result


def calc_公共停车场步行10分钟覆盖率():
    """公共停车场500米缓冲/居住用地 (%), 监测区"""
    # JTFWCZA, CCN IN('公共停车场（地上）','公共停车楼（地上）')，500米缓冲区
    result = buffer_cover_JZYD([LAYERS['JTFWCZA']],LAYERS['居住用地_CQJCFWA相交'], [500], where_clauses="CCN IN('公共停车场（地上）','公共停车楼（地上）')")
    # 2023年算法
    #result = buffer_cover_JZYD([LAYERS['JTFWCZA']],LAYERS['居住用地_CQJCFWA相交'], [500], where_clauses="CCN IN('公共停车场（地面）','停车楼（地上）')")

    return result


def calc_文化艺术场馆步行15分钟覆盖率():
    """文化艺术场馆1000米缓冲/居住用地 (%), 监测区"""
    # WYCGA, TYPE<>'档案馆'，1000米缓冲区
    result = buffer_cover_JZYD([LAYERS['WYCGA']],LAYERS['居住用地_CQJCFWA相交'], [1000], where_clauses="TYPE <> '档案馆'")
    return result


def calc_体育设施步行15分钟覆盖率():
    """体育设施1000米缓冲/居住用地 (%), 监测区"""
    # TYHDA+TYHDP, NAME NOT LIKE '%高尔夫%' AND NAME NOT LIKE '%GOLF%',1000米缓冲区
    result = buffer_cover_JZYD([LAYERS['TYHDA'],LAYERS['TYHDP']],LAYERS['居住用地_CQJCFWA相交'], [1000,1000], where_clauses="NAME NOT LIKE '%高尔夫%' AND NAME NOT LIKE '%GOLF%'")
    return result


def calc_足球场地设施步行15分钟覆盖率():
    """足球场地1000米缓冲/居住用地 (%), 监测区"""
    # TYHDA+TYHDP, IFFF IN('独立','含')，1000米缓冲区
    result = buffer_cover_JZYD([LAYERS['TYHDA'],LAYERS['TYHDP']],LAYERS['居住用地_CQJCFWA相交'], [1000,1000], where_clauses="IFFF IN('独立','含')")
    return result


def calc_水域可达性():
    """水域1000米缓冲/监测区面积 (%), 监测区"""
    # HYDA+HYDL，CQJCFWA, 1000米缓冲区
    result = buffer_cover_JCQ([LAYERS['HYDA'],LAYERS['HYDL']],LAYERS['CQJCFWA'], [1000,1000])
    return result


# ---------- 均衡性（HHI）指标 ----------

def calc_三甲医疗机构区域配置均衡性():
    """HHI指数, 监测区, YLJGA+YLJGP, GRADE='三级甲等'"""
    result_a = summarize_count(LAYERS["YLJGA"], XZQ_CODE, where_clause="GRADE='三级甲等'")
    result_p = summarize_count(LAYERS["YLJGP"], XZQ_CODE, where_clause="GRADE='三级甲等'")
    
    merged_result = {}
    all_codes = set(list(result_a.keys()) + list(result_p.keys()))
    for code in all_codes:
        merged_result[code] = result_a.get(code, 0) + result_p.get(code, 0)
        
    hhi_val = calc_hhi(merged_result)
    
    if hhi_val is None:
        return None
        
    return {code: hhi_val for code in all_codes}


def calc_高等教育区域配置均衡性():
    """HHI指数, 全域, XXA+XXP, CCN='高等院校'"""
    result_a = summarize_count(LAYERS["XXA"], XZQ_CODE, where_clause="CCN='高等院校'")
    result_p = summarize_count(LAYERS["XXP"], XZQ_CODE, where_clause="CCN='高等院校'")
    
    merged_result = {}
    all_codes = set(list(result_a.keys()) + list(result_p.keys()))
    for code in all_codes:
        merged_result[code] = result_a.get(code, 0) + result_p.get(code, 0)
        
    hhi_val = calc_hhi(merged_result)
    
    if hhi_val is None:
        return None
        
    return {code: hhi_val for code in all_codes}


def calc_文化艺术场馆区域配置均衡性():
    """HHI指数, 监测区, WYCGA, TYPE<>'档案馆'"""
    result_a = summarize_count(LAYERS["WYCGA"], XZQ_CODE, where_clause="TYPE<>'档案馆'")
    
    hhi_val = calc_hhi(result_a)
    
    if hhi_val is None:
        return None
        
    return {code: hhi_val for code in result_a.keys()}


def calc_体育场馆区域配置均衡性():
    """HHI指数, 监测区, TYHDA, NAME NOT LIKE '%高尔夫%'"""
    result_a = summarize_count(LAYERS["TYHDA"], XZQ_CODE, where_clause="NAME NOT LIKE '%高尔夫%' AND NAME NOT LIKE '%GOLF%'")
    hhi_val = calc_hhi(result_a)
    
    if hhi_val is None:
        return None
    return {code: hhi_val for code in result_a.keys()}


# ===========================================================
# ⑦ 指标注册表（驱动批量计算与导出）
# ===========================================================
# 格式：(指标名称, 计算函数, 所属分类, 单位)
INDICATOR_REGISTRY = [
    # 城市土地利用
    ("国土开发强度",             calc_国土开发强度,             "城市土地利用", "%"),
    ("绿地率",                   calc_绿地率,                   "城市土地利用", "%"),
    ("蓝绿空间比例",             calc_蓝绿空间比例,             "城市土地利用", "%"),
    ("居住用地比例",             calc_居住用地比例,             "城市土地利用", "%"),
    ("商业用地比例",             calc_商业用地比例,             "城市土地利用", "%"),
    ("工业用地比例",             calc_工业用地比例,             "城市土地利用", "%"),
    ("医疗用地面积比例",         calc_医疗用地面积比例,         "城市土地利用", "%"),
    ("社会福利机构用地比例",     calc_社会福利机构用地比例,     "城市土地利用", "%"),
    ("文体活动用地比例",         calc_文体活动用地比例,         "城市土地利用", "%"),
    ("公用设施用地比例",         calc_公用设施用地比例,         "城市土地利用", "%"),
    ("城镇建设用地面积",         calc_城镇建设用地面积,         "城市土地利用", "亩"),
    ("建筑密度",                 calc_建筑密度,                 "城市土地利用", "%"),
    # 交通便捷
    ("城区道路网密度",           calc_城区道路网密度,           "交通便捷",   "米/亩"),
    ("全域道路密度",             calc_全域道路密度,             "交通便捷",   "米/亩"),
    ("轨道站点800米半径覆盖通勤比例", calc_轨道站点800米半径覆盖通勤比例, "交通便捷", "%"),
    ("高速公路线路长度",         calc_高速公路线路长度,         "交通便捷",   "千米"),
    ("机场个数",                 calc_机场个数,                 "交通便捷",   "个"),
    ("机场用地面积",             calc_机场用地面积,             "交通便捷",   "亩"),
    ("火车站个数",               calc_火车站个数,               "交通便捷",   "个"),
    ("火车站用地面积",           calc_火车站用地面积,           "交通便捷",   "亩"),
    ("长途汽车站个数",           calc_长途汽车站个数,           "交通便捷",   "个"),
    ("长途汽车站用地面积",       calc_长途汽车站用地面积,       "交通便捷",   "亩"),
    ("港口客运码头个数",         calc_港口客运码头个数,         "交通便捷",   "个"),
    ("港口客运码头用地面积",     calc_港口客运码头用地面积,     "交通便捷",   "亩"),
    ("对外交通便利度",           calc_对外交通便利度,           "交通便捷",   "千米"),
    ("城区道路面积率",           calc_城区道路面积率,           "交通便捷",   "%"),
    ("水面率",                   calc_水面率,                   "交通便捷",   "%"),
    # 韧性安全
    ("避难场所有效避难覆盖率",   calc_避难场所有效避难覆盖率,   "韧性安全",   "%"),
    ("超高层建筑数量",           calc_超高层建筑数量,           "韧性安全",   "幢"),
    ("城区透水面积占比",         calc_城区透水面积占比,         "韧性安全",   "%"),
    ("城市内涝积水点/线覆盖率",  calc_城市内涝积水点线覆盖率,   "韧性安全",   "%"),
    ("消防站覆盖率",             calc_消防站覆盖率,             "韧性安全",   "%"),
    ("公安派出所覆盖率",         calc_公安派出所覆盖率,         "韧性安全",   "%"),
    # 公共服务
    ("幼儿园步行5分钟覆盖率",   calc_幼儿园步行5分钟覆盖率,   "公共服务",   "%"),
    ("小学个数",                 calc_小学个数,                 "公共服务",   "个"),
    ("小学设施步行10分钟覆盖率", calc_小学设施步行10分钟覆盖率, "公共服务",   "%"),
    ("中学个数",                 calc_中学个数,                 "公共服务",   "个"),
    ("中学设施步行15分钟覆盖率", calc_中学设施步行15分钟覆盖率, "公共服务",   "%"),
    ("专门学校（工读学校）个数", calc_专门学校个数,             "公共服务",   "个"),
    ("休闲设施15分钟覆盖率",     calc_休闲设施15分钟覆盖率,     "公共服务",   "%"),
    ("商业服务业步行10分钟覆盖率", calc_商业服务业步行10分钟覆盖率, "公共服务", "%"),
    ("医院行车5分钟3公里覆盖率", calc_医院行车5分钟3公里覆盖率, "公共服务",   "%"),
    ("社区卫生服务设施步行15分钟覆盖率", calc_社区卫生服务设施步行15分钟覆盖率, "公共服务", "%"),
    ("社区养老设施步行5分钟覆盖率", calc_社区养老设施步行5分钟覆盖率, "公共服务", "%"),
    ("社区文化活动设施步行15分钟覆盖率", calc_社区文化活动设施步行15分钟覆盖率, "公共服务", "%"),
    ("公共停车场、停车楼步行10分钟覆盖率", calc_公共停车场步行10分钟覆盖率, "公共服务", "%"),
    ("文化艺术场馆步行15分钟覆盖率", calc_文化艺术场馆步行15分钟覆盖率, "公共服务", "%"),
    ("体育设施步行15分钟覆盖率", calc_体育设施步行15分钟覆盖率, "公共服务",   "%"),
    ("足球场地设施步行15分钟覆盖率", calc_足球场地设施步行15分钟覆盖率, "公共服务", "%"),
    ("水域可达性",               calc_水域可达性,               "公共服务",   "%"),
    # 均衡性
    ("三甲医疗机构区域配置均衡性", calc_三甲医疗机构区域配置均衡性, "均衡性", "HHI"),
    ("高等教育区域配置均衡性",   calc_高等教育区域配置均衡性,   "均衡性",   "HHI"),
    ("文化艺术场馆区域配置均衡性", calc_文化艺术场馆区域配置均衡性, "均衡性", "HHI"),
    ("体育场馆区域配置均衡性",   calc_体育场馆区域配置均衡性,   "均衡性",   "HHI"),
]

# ===========================================================
# ⑧ 主程序：批量计算 + 导出 Excel
# ===========================================================
def main(targets=None):
    import sys
    
    # 解析要运行的指标
    if targets is None:
        targets = sys.argv[1:] if len(sys.argv) > 1 else ["ALL"]
    elif isinstance(targets, str):
        targets = [targets]

    if "ALL" in targets or "all" in targets:
        run_registry = INDICATOR_REGISTRY
    else:
        run_registry = [item for item in INDICATOR_REGISTRY if item[0] in targets]

    if not run_registry:
        print("⚠ 未找到指定的指标，请检查名称。可用指标列表如下：")
        print("、".join([item[0] for item in INDICATOR_REGISTRY]))
        return

    print("=" * 60)
    print("2026 国土空间监测指标计算")
    print(f"拟计算 {len(run_registry)} 个指标")
    print("=" * 60)

    ensure_scratch()

    # 读取行政区信息，构建结果 DataFrame 骨架
    xzq_info = _get_xzq_info()           # {XZQDM: XZQMC}
    codes     = sorted(xzq_info.keys())
    
    # 构建包含“成都全市”的行
    display_codes = codes + [CITY_TOTAL]
    display_names = [xzq_info[c] for c in codes] + [CITY_TOTAL]
    
    df = pd.DataFrame({"行政区代码": display_codes,
                       "行政区名称": display_names})

    skipped = []
    for name, func, category, unit in run_registry:
        print(f"\n[{category}] {name} ...")
        t_start = time.time()
        try:
            result = func()          # dict {XZQDM: value} or None
            elapsed = time.time() - t_start
            if result is None:
                print(f"  ⚠ 尚未实现，跳过 (耗时: {elapsed:.2f} 秒)")
                skipped.append(name)
                df[f"{name}({unit})"] = None
            else:
                # 将结果映射到主表
                df[f"{name}({unit})"] = df["行政区代码"].map(result)
                print(f"  ✓ 完成 (耗时: {elapsed:.2f} 秒)")
        except Exception as e:
            elapsed = time.time() - t_start
            print(f"  ✗ 错误: {e} (耗时: {elapsed:.2f} 秒)")
            import traceback
            traceback.print_exc()
            df[f"{name}({unit})"] = None

    # 导出 Excel（增量更新机制）
    import os
    if os.path.exists(RESULT_XLSX):
        try:
            print(f"\n找到已有结果文件：{RESULT_XLSX}，准备进行增量更新...")
            # 读取已有的 excel，并以行政区代码作为合并和对照的基础
            old_df = pd.read_excel(RESULT_XLSX)
            
            # 使用 update 或者 merge，这里以 merge 之后处理比较安全，或直接操作列
            # 设置"行政区代码"为索引以方便按列覆盖
            old_df.set_index("行政区代码", inplace=True)
            df.set_index("行政区代码", inplace=True)
            
            # 【核心修正】确保 old_df 包含 df 的所有索引（即添加“成都全市”行）
            # reindex 会补齐缺失的行，并保留 old_df 原有的列
            old_df = old_df.reindex(df.index)
            
            # 遍历当前算出来的所有列
            for col in df.columns:
                # 覆盖计算出的指标列，同时确保“行政区名称”也被正确填充（特别是新加的行）
                old_df[col] = df[col]
            
            # 把索引重置回来并保存
            old_df.reset_index(inplace=True)
            old_df.to_excel(RESULT_XLSX, index=False)
            
        except Exception as e:
            print(f"\n⚠ 增量更新失败 ({e})，将直接覆盖保存为新文件...")
            df.to_excel(RESULT_XLSX, index=False)
    else:
        # 文件不存在，直接整体保存
        df.to_excel(RESULT_XLSX, index=False)

    print(f"\n结果已保存：{RESULT_XLSX}")
    if skipped:
        print(f"\n⚠ 以下 {len(skipped)} 个指标尚未实现：")
        for s in skipped:
            print(f"  - {s}")

    print("\n计算完成！")
if __name__ == "__main__":
    main()
