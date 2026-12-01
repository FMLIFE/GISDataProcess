# GISDataProcess

面向 **ArcGIS Pro (`arcpy`)** 的空间数据处理脚本与 Notebook 仓库（共收录 **87** 个脚本：82 个 `.ipynb` + 5 个 `.py`），按业务场景归类整理，方便快速检索复用。

---

## 目录结构

```text
GISDataProcess/
├── gisproj/                       # 公共可复用核心库（配置加载、日志报告、ArcPy 环境守卫、几何属性）
├── templates/                     # 新建任务标准 Notebook 模板（含名片注释与安全护栏）
├── tests/                         # 基础底座单元测试
├── scratch/                       # 临时实验区（仅保留 README.md，其余内容已被 .gitignore 忽略）
├── 01_国土空间监测指标/          # 26 个文件：国空监测指标计算框架、公共服务覆盖率、密度与缓冲区统计
├── 02_GDB建库合并与拆分/          # 16 个文件：CSJC2026 拆合裁剪、整库合并、跨年度变化检测
├── 03_地籍与不动产数据处理/       # 25 个文件：不动产分类重叠、生命周期打标、质检与汇总
├── 04_通用GIS几何与属性工具/      # 5 个文件：批量加字段、椭球面积/长度、投影转换、批量转点
├── 05_表格导出与行业统计/         # 11 个文件：GDB 导出 CSV/Excel、Sheet 前缀处理、行业 CSV 统计
├── 06_专项工具_CAD与栅格矢量转换/ # 4 个文件：DWG 文件按坐标归类、Excel 转矢量面、湖体栅格分区统计
├── docs/                          # 设计文档（整合设计与迁移方案）
├── backup/                        # 本地全量备份（已通过 .gitignore 忽略，不入库）
├── pyproject.toml                 # gisproj 本地可编辑安装配置
├── requirements.txt               # 第三方依赖列表（pandas / openpyxl / PyYAML）
├── config.example.yaml            # 脱敏路径配置模板（本地复制为 config.yaml 使用）
├── .gitignore                     # Git 忽略规则（backup/、config.yaml、scratch/、*.gdb 等）
└── README.md                      # 本功能总索引
```

## 使用方式

1. **一次性注册公共底座包 `gisproj`（推荐）**：在 ArcGIS Pro 中克隆一个工作环境（例如 `arcgispro-py3-clone`）并设为 Active，然后在克隆环境的 `Lib\site-packages` 下写入一行 `gisproj.pth`（或在 VS Code 中使用 `pip install --no-build-isolation --no-deps -e .`），之后无论在哪个 Pro 工程中都可以直接 `import gisproj`：
   ```powershell
   # 方式 A：向克隆环境写入 .pth 引导文件（推荐，不依赖 setuptools）
   Set-Content -Path "$env:LOCALAPPDATA\ESRI\conda\envs\arcgispro-py3-clone\Lib\site-packages\gisproj.pth" -Value "d:\Project\GitHub\GISDataProcess" -Encoding ASCII
   # 方式 B：或使用 pip 可编辑安装到克隆环境
   & "$env:LOCALAPPDATA\ESRI\conda\envs\arcgispro-py3-clone\python.exe" -m pip install --no-build-isolation --no-deps -e .
   ```
2. **本地路径配置**：将 [config.example.yaml](config.example.yaml) 复制为 `config.yaml` 并填入本机真实路径（`config.yaml` 已被 `.gitignore` 忽略，不会泄露个人路径）。
3. **新需求起步**：复制 [templates/新任务模板.ipynb](templates/新任务模板.ipynb) 开始新脚本；临时实验统一放在 [scratch/](scratch/README.md)。
4. **ArcGIS Pro 中直接调用**：在 Catalog 窗格将本仓库根目录添加到 **Favorites（收藏夹）**，在任意工程中打开对应子目录下的 `.ipynb` 即可运行（无需再向各工程拷贝脚本）。
5. **VS Code / Jupyter 运行**：将 Python 解释器切换为 ArcGIS Pro 环境（`arcgispro-py3`）即可执行绝大多数不依赖当前地图窗口的脚本。
6. **配对脚本路径说明**：所有引用同级 `.py` 模块的 Notebook（共 5 组）已改用**相对当前目录**加载；在对应子目录内直接打开 Notebook 即可正常 `import` 同目录 `.py` 文件，运行前请根据实际项目修改数据输入/输出路径参数。

---

## 一、01_国土空间监测指标（26 个）

> 覆盖 2025/2026 国土空间监测指标计算总控框架、行政区标准化、公共服务设施步行/车行覆盖率、建筑/路网密度及地铁 800 米缓冲区专题计算。

| 脚本文件 | 类型 | 功能说明 | 关联 / 备注 |
| :--- | :--- | :--- | :--- |
| [指标计算脚本.ipynb](01_国土空间监测指标/指标计算脚本.ipynb) | Notebook | 2026 国土空间监测 50+ 项指标计算统一入口，支持单指标、多指标列表或全量执行 | 调用同目录 `指标计算框架.py`（已改相对路径） |
| [指标计算框架.py](01_国土空间监测指标/指标计算框架.py) | Python 模块 | 2026 国空监测指标核心计算框架（多图层相交、缓冲区覆盖、按行政区汇总并增量写 Excel） | 被 `指标计算脚本.ipynb` 引用 |
| [行政区字段添加和标准化.ipynb](01_国土空间监测指标/行政区字段添加和标准化.ipynb) | Notebook | 为 GDB 全库图层补齐 `XZQDM` / `XZQMC` 并标准化代码 | 调用同目录 `行政区字段添加和标准化.py`（已改相对路径） |
| [行政区字段添加和标准化.py](01_国土空间监测指标/行政区字段添加和标准化.py) | Python 模块 | 遍历 GDB 及要素数据集，依据 `XZQ` 解析并修正区县代码（如 `510120` → `510117A`） | 被 `行政区字段添加和标准化.ipynb` 引用 |
| [图层按行政区裁剪脚本-暂时不用.ipynb](01_国土空间监测指标/图层按行政区裁剪脚本-暂时不用.ipynb) | Notebook | 旧版行政区相交分析入口 | 通过 `exec` 运行同目录 `图层相交分析.py`（已改相对路径） |
| [图层相交分析.py](01_国土空间监测指标/图层相交分析.py) | Python 模块 | 指定监测图层与 `行政区划24` 批量相交并保留关联属性 | 被 `图层按行政区裁剪脚本-暂时不用.ipynb` 引用 |
| [二级及以上等级医院2千米覆盖率(%).ipynb](01_国土空间监测指标/二级及以上等级医院2千米覆盖率%28%25%29.ipynb) | Notebook | 计算二级及以上等级医院 2 千米缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [五人制足球场地设施步行15分钟覆盖率(%).ipynb](01_国土空间监测指标/五人制足球场地设施步行15分钟覆盖率%28%25%29.ipynb) | Notebook | 计算五人制足球场地步行 15 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [公园绿地、广场步行5分钟覆盖率(%).ipynb](01_国土空间监测指标/公园绿地、广场步行5分钟覆盖率%28%25%29.ipynb) | Notebook | 计算公园绿地与广场步行 5 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [小学.ipynb](01_国土空间监测指标/小学.ipynb) | Notebook | 计算小学 500 米缓冲区与城区详细规划单元相交覆盖率 | 2025 指标早期单脚本 |
| [消防救援5分钟可达覆盖率(%).ipynb](01_国土空间监测指标/消防救援5分钟可达覆盖率%28%25%29.ipynb) | Notebook | 计算消防救援站点 5 分钟可达范围对城区详细规划单元的覆盖率 | 2025 指标单脚本系列 |
| [社区中学步行15分钟覆盖率(%).ipynb](01_国土空间监测指标/社区中学步行15分钟覆盖率%28%25%29.ipynb) | Notebook | 计算中学设施步行 15 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [社区体育设施步行15分钟覆盖率(%).ipynb](01_国土空间监测指标/社区体育设施步行15分钟覆盖率%28%25%29.ipynb) | Notebook | 计算社区体育设施步行 15 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [社区养老设施步行5分钟覆盖率(%).ipynb](01_国土空间监测指标/社区养老设施步行5分钟覆盖率%28%25%29.ipynb) | Notebook | 计算社区养老设施步行 5 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [社区卫生服务设施步行15分钟覆盖率(%).ipynb](01_国土空间监测指标/社区卫生服务设施步行15分钟覆盖率%28%25%29.ipynb) | Notebook | 计算社区卫生服务设施步行 15 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [社区小学步行10分钟覆盖率(%).ipynb](01_国土空间监测指标/社区小学步行10分钟覆盖率%28%25%29.ipynb) | Notebook | 计算小学设施步行 10 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [社区文化活动设施步行15分钟覆盖率(%).ipynb](01_国土空间监测指标/社区文化活动设施步行15分钟覆盖率%28%25%29.ipynb) | Notebook | 计算社区文化活动设施步行 15 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [足球场地设施步行15分钟覆盖率(%).ipynb](01_国土空间监测指标/足球场地设施步行15分钟覆盖率%28%25%29.ipynb) | Notebook | 计算足球场地设施步行 15 分钟缓冲区对居住用地的覆盖率 | 2025 指标单脚本系列 |
| [城区建筑密度_五城区融合.ipynb](01_国土空间监测指标/城区建筑密度_五城区融合.ipynb) | Notebook | 基于 `CQNFWJZA` 计算“五城区融合”范围城区建筑密度 | 建筑密度（五城区融合版） |
| [城区建筑密度_详规单元.ipynb](01_国土空间监测指标/城区建筑密度_详规单元.ipynb) | Notebook | 基于 `CQNFWJZA` 计算“城区详细规划单元”建筑密度 | 建筑密度（详规单元版） |
| [城区道路网密度.ipynb](01_国土空间监测指标/城区道路网密度.ipynb) | Notebook | 计算“城区详细规划单元”内的城区道路网密度 | 道路网密度基础版 |
| [城区道路网密度_五城区融合.ipynb](01_国土空间监测指标/城区道路网密度_五城区融合.ipynb) | Notebook | 计算“五城区融合”范围城区道路网密度 | 道路网密度（五城区融合版） |
| [城区道路网密度_详规单元.ipynb](01_国土空间监测指标/城区道路网密度_详规单元.ipynb) | Notebook | 针对 `城区详细规划单元_城区道路网密度` 图层计算道路网密度 | 道路网密度（详规单元版） |
| [每个规划单元的城区居住面积计算.ipynb](01_国土空间监测指标/每个规划单元的城区居住面积计算.ipynb) | Notebook | 统计每个城区详细规划单元内的城区居住用地面积（写入 `CQJZYDMJ`） | 辅助前期指标计算 |
| [地铁缓冲区800米指标计算.ipynb](01_国土空间监测指标/地铁缓冲区800米指标计算.ipynb) | Notebook | 计算地铁站点 800 米缓冲区多项监测指标（椭球面积/长度）并导出 Excel | 专题指标计算 |
| [TOB新增范围计算.ipynb](01_国土空间监测指标/TOB新增范围计算.ipynb) | Notebook | 地铁站点 800 米缓冲区新增范围指标计算并输出 Excel | 与 `地铁缓冲区800米指标计算.ipynb` 同源变体 |

---

## 二、02_GDB建库合并与拆分（16 个）

> 覆盖区县 GDB 拆分、按监测范围裁剪、多库同构合并、多年度变化检测（一致/新增/灭失）与数据库要素盘点。

| 脚本文件 | 类型 | 功能说明 | 关联 / 备注 |
| :--- | :--- | :--- | :--- |
| [GDB按行政区拆分_CSJC2026.ipynb](02_GDB建库合并与拆分/GDB按行政区拆分_CSJC2026.ipynb) | Notebook | 成都市 CSJC2026 整库按 22 个行政区裁剪拆分的运行入口 | 调用同目录 `GDB按行政区拆分_CSJC2026.py`（已改相对路径） |
| [GDB按行政区拆分_CSJC2026.py](02_GDB建库合并与拆分/GDB按行政区拆分_CSJC2026.py) | Python 模块 | 源库只读裁剪拆分 22 个区县 GDB，保留要素数据集与空要素类并输出质检报告 | 被 `GDB按行政区拆分_CSJC2026.ipynb` 引用 |
| [按行政区监测区裁剪GDB_CSJC2026.ipynb](02_GDB建库合并与拆分/按行政区监测区裁剪GDB_CSJC2026.ipynb) | Notebook | 按 2026 新增监测范围对 22 个区县 GDB 进行 1 对 1 裁剪的配置与启动入口 | 调用同目录 `按行政区监测区裁剪GDB_CSJC2026.py`（已改相对路径） |
| [按行政区监测区裁剪GDB_CSJC2026.py](02_GDB建库合并与拆分/按行政区监测区裁剪GDB_CSJC2026.py) | Python 模块 | 自动按 `XZQDM` 融合监测面、识别跳过无监测区区县、保留层级并生成盘点 CSV | 被 `按行政区监测区裁剪GDB_CSJC2026.ipynb` 引用 |
| [合并五城区.ipynb](02_GDB建库合并与拆分/合并五城区.ipynb) | Notebook | 合并指定多区县 GDB 中的同名要素类并保留要素数据集结构 | 合并五城区专用版本 |
| [合并成都市整库.ipynb](02_GDB建库合并与拆分/合并成都市整库.ipynb) | Notebook | 合并成都市多个区县 GDB 为整库，保留数据集与字段结构 | 整库合并基础版 |
| [合并成都市整库(1).ipynb](02_GDB建库合并与拆分/合并成都市整库%281%29.ipynb) | Notebook | 目录扫描版整库合并脚本，支持递归扫描 `.gdb` 路径 | 与 `合并成都市整库-输入GDBs路径.ipynb` 同源 |
| [合并成都市整库-输入GDBs路径.ipynb](02_GDB建库合并与拆分/合并成都市整库-输入GDBs路径.ipynb) | Notebook | 通过 `arcpy.da.Walk` 自动扫描目录内所有 GDB 并合并，支持自排除与坐标系回退 | 推荐使用的整库合并版本 |
| [合并成都市整库-输入GDB路径数组.ipynb](02_GDB建库合并与拆分/合并成都市整库-输入GDB路径数组.ipynb) | Notebook | 通过手动传入 GDB 路径列表完成整库合并 | 早期数组传参版 |
| [拆分GDB22-24.ipynb](02_GDB建库合并与拆分/拆分GDB22-24.ipynb) | Notebook | 遍历 GDB 要素类，按字段前缀批量删除记录（用于 22-24 年分库拆分） | 注意运行前先备份源 GDB |
| [复制GDB.ipynb](02_GDB建库合并与拆分/复制GDB.ipynb) | Notebook | 结合删除指定前缀记录、合并整库并导出带前缀 Sheet 的 Excel | 0829 交省成果处理脚本 |
| [GDB提取XZQ数据合并.ipynb](02_GDB建库合并与拆分/GDB提取XZQ数据合并.ipynb) | Notebook | 批量扫描多个区县 GDB，提取其中的 `XZQ` 图层合并为 `XZQCD` | 不动产前端准备脚本 |
| [图形一致的提取.ipynb](02_GDB建库合并与拆分/图形一致的提取.ipynb) | Notebook | 多期 GDB 对比，提取图形完全一致（`ARE_IDENTICAL_TO`）的要素并从原库移除 | 变化检测早期版 |
| [图形一致的提取（新增和灭失）.ipynb](02_GDB建库合并与拆分/图形一致的提取（新增和灭失）.ipynb) | Notebook | 对比两期 GDB，依次提取图形一致、新增与灭失图斑 | 变化检测扩展版 |
| [最终版-需修改年份参数.ipynb](02_GDB建库合并与拆分/最终版-需修改年份参数.ipynb) | Notebook | 23-24 年 GDB 变化检测最终版：提取未变化、零重叠新增与灭失，保留部分重叠记录 | 变化检测定稿版 |
| [数据库记录统计.ipynb](02_GDB建库合并与拆分/数据库记录统计.ipynb) | Notebook | 遍历 GDB 根目录及要素数据集，汇总打印各图层要素记录数 | 通用盘点脚本 |

---

## 三、03_地籍与不动产数据处理（25 个）

> 覆盖不动产分类合并与重叠分析、地籍交叉比对、重叠率筛选、连通分量分组打标、自相交检查及分行政区质检汇总。

| 脚本文件 | 类型 | 功能说明 | 关联 / 备注 |
| :--- | :--- | :--- | :--- |
| [不动产数据处理.ipynb](03_地籍与不动产数据处理/不动产数据处理.ipynb) | Notebook | 按 `BDCDYH[12:14]` 分类合并区县库并做自身/两两重叠分析及分区县统计 | 注意内含 `LIMIT_GDB_COUNT = 2` 测试限制 |
| [不动产数据处理-排除JA和JB、JC的重叠计算.ipynb](03_地籍与不动产数据处理/不动产数据处理-排除JA和JB、JC的重叠计算.ipynb) | Notebook | 在全库流程中排除 `(JA, JB)`、`(JA, JC)` 组合的重叠计算 | 变体版本（`LIMIT_GDB_COUNT = None`） |
| [不动产数据处理-排除未分类以及JA和JB、JC的重叠计算.ipynb](03_地籍与不动产数据处理/不动产数据处理-排除未分类以及JA和JB、JC的重叠计算.ipynb) | Notebook | 排除“未分类”数据及 `(JA, JB)`、`(JA, JC)` 组合的重叠计算 | 变体版本（`keep_unclassified = False`） |
| [不动产数据处理-排除JA和JB、JC的重叠计算+征地供地.ipynb](03_地籍与不动产数据处理/不动产数据处理-排除JA和JB、JC的重叠计算+征地供地.ipynb) | Notebook | 最完整版：分类合并 + 合并 `XZQ` 与征地/供地切分 + 重叠检查 + 分区县统计 | 功能最全、字段守卫最完善 |
| [calculate_overlap_double.ipynb](03_地籍与不动产数据处理/calculate_overlap_double.ipynb) | Notebook | 计算两个独立图层（已调查已登记 vs 调查数据）相互重叠面积比例并输出 CSV | 双图层重叠度计算 |
| [calculate_overlap_single.ipynb](03_地籍与不动产数据处理/calculate_overlap_single.ipynb) | Notebook | 对单个地籍图层计算层内每对重叠图形的重叠比例，写入关系表 | 单图层重叠率计算 |
| [计算重叠面积比率.ipynb](03_地籍与不动产数据处理/计算重叠面积比率.ipynb) | Notebook | 遍历 `重叠图形_已从原库删除.gdb` 所有面图层，计算层内重叠比例关系表 | 与 `calculate_overlap_single.ipynb` 同源 |
| [计算重叠面积大于等于90.ipynb](03_地籍与不动产数据处理/计算重叠面积大于等于90.ipynb) | Notebook | 筛选两图层间重叠面积比例均大于等于指定阈值（默认 90%）的图斑 | 通用重叠筛选函数 |
| [重叠面积筛选90.ipynb](03_地籍与不动产数据处理/重叠面积筛选90.ipynb) | Notebook | 将 `Result.gdb` 与调查库相交筛选互重叠 >90% 的图斑，并回写 `QX`/`BDCH` | 含属性传递版 |
| [提取重叠的图形到新的数据库同时删除原数据库对应记录.ipynb](03_地籍与不动产数据处理/提取重叠的图形到新的数据库同时删除原数据库对应记录.ipynb) | Notebook | 查找图层内互相重叠图形并导出到新 GDB，同时从原库删除对应记录 | 前置拆解重叠图斑 |
| [group_label.ipynb](03_地籍与不动产数据处理/group_label.ipynb) | Notebook | 基于重叠关系表构建无向图做 BFS 求连通分量（`group_id`），初步标注 `保留`/`删除`/`待确认` | 配合 `计算重叠面积比率.ipynb` 使用 |
| [label_process.ipynb](03_地籍与不动产数据处理/label_process.ipynb) | Notebook | 根据生命周期优先级字典对 `group_id` 分组后的 `label` 进行二次处理 | 分组标注后处理 v1 |
| [label_process2.ipynb](03_地籍与不动产数据处理/label_process2.ipynb) | Notebook | 修正含“保留”分组的其他记录为“删除”，并按 `src_oid` 去重导出保留数据表 | 分组标注后处理 v2 |
| [新建笔记本 (1).ipynb](03_地籍与不动产数据处理/新建笔记本%20%281%29.ipynb) | Notebook | 对 `地籍调查数据待补充` 按 `group_id` 与生命周期优先级自动判断并更新 `label` | 地籍生命周期分组打标 |
| [数据处理13步.ipynb](03_地籍与不动产数据处理/数据处理13步.ipynb) | Notebook | 在地籍调查数据中新增关联字段并与已调查已登记合并层做内存 `PairwiseIntersect` | 地籍数据整理前置脚本 |
| [excel匹配已调查已登记.ipynb](03_地籍与不动产数据处理/excel匹配已调查已登记.ipynb) | Notebook | 读取不动产权证号统计 Excel，基于 Pandas + OID 索引快速匹配提取已调查已登记图斑 | Excel 驱动图斑提取 |
| [数据质检综合脚本.ipynb](03_地籍与不动产数据处理/数据质检综合脚本.ipynb) | Notebook | 综合质检流：自相交检查 → 6 图层两两重叠分档（>=90% / <90%）→ 融合裁剪统计 Excel | 质检全流程整合版 |
| [图层自相交检查脚本.ipynb](03_地籍与不动产数据处理/图层自相交检查脚本.ipynb) | Notebook | 使用 `CheckGeometry` 排查基础数据图层的自相交及几何错误（自动跳过空结果） | 基础库几何质检 |
| [自相交检查.ipynb](03_地籍与不动产数据处理/自相交检查.ipynb) | Notebook | 全库遍历自相交（`Self Intersections`）要素导出 GDB，并融合裁剪统计面积（亩） | 独立版自相交质检 |
| [图层两两重叠检查ipynb.ipynb](03_地籍与不动产数据处理/图层两两重叠检查ipynb.ipynb) | Notebook | 对指定 GDB 图层做两两重叠分析（椭球面积计算重叠率），导出重叠检查 GDB 与 Excel（亩） | 独立版重叠质检 |
| [图层批量融合.ipynb](03_地籍与不动产数据处理/图层批量融合.ipynb) | Notebook | 对指定 GDB 内除行政区外的全部图层批量执行 `Dissolve` 并保存为 `原名_融合` | 质检辅助融合脚本 |
| [按fqid或qxdm汇总数量.ipynb](03_地籍与不动产数据处理/按fqid或qxdm汇总数量.ipynb) | Notebook | 统计 GDB 各图层的 `fqid` 或 `qxdm` 数量分布并导出 Excel（例：`自相交_登记_数量.xlsx`） | 质检结果单表统计 |
| [按fqid或qxdm汇总到不同的sheet.ipynb](03_地籍与不动产数据处理/按fqid或qxdm汇总到不同的sheet.ipynb) | Notebook | 按 `fqid`/`qxdm` 分区统计 GDB 各图层记录数，每个图层写入 Excel 独立 Sheet | 质检结果分 Sheet 统计 |
| [统计行政区范围内调查数据的数量.ipynb](03_地籍与不动产数据处理/统计行政区范围内调查数据的数量.ipynb) | Notebook | 结合行政区划图层空间统计目标 GDB 各图层在各行政区内的要素数量并输出 Excel | 空间归属统计 |
| [数量面积统计.ipynb](03_地籍与不动产数据处理/数量面积统计.ipynb) | Notebook | 统计结果 GDB 各要素类数量与面积并导出汇总 Excel（含 `QX` 字段检查赋值） | Result 库成果汇总 |

---

## 四、04_通用GIS几何与属性工具（5 个）

> 不绑定单一专题业务的通用 FileGDB 批量处理工具。

| 脚本文件 | 类型 | 功能说明 | 关联 / 备注 |
| :--- | :--- | :--- | :--- |
| [addfieldandvalue.ipynb](04_通用GIS几何与属性工具/addfieldandvalue.ipynb) | Notebook | 批量为 FileGDB 所有要素类添加 `XZQ`（库名）和 `LayerType`（图层名）文本字段并赋值 | 含要素数据集遍历 |
| [计算椭球面积.ipynb](04_通用GIS几何与属性工具/计算椭球面积.ipynb) | Notebook（薄壳） | 批量计算 FileGDB 内所有面要素类的椭球面积（默认亩，统一系数 `0.0015`） | **已迁入 `gisproj.geometry_attrs.calc_geodesic_area`** |
| [计算椭球长度.ipynb](04_通用GIS几何与属性工具/计算椭球长度.ipynb) | Notebook（薄壳） | 批量计算 FileGDB 内线要素类的椭球长度（自动跳过空图层） | **已迁入 `gisproj.geometry_attrs.calc_geodesic_length`** |
| [批量坐标系转换.ipynb](04_通用GIS几何与属性工具/批量坐标系转换.ipynb) | Notebook | 批量将源 GDB 内的要素类投影转换到目标 WKID（如 `4523`）并输出到新 GDB | 坐标系统一工具 |
| [批量转点.ipynb](04_通用GIS几何与属性工具/批量转点.ipynb) | Notebook | 调用自定义工具箱 `BatchFeatureToPoint` 将多个面要素批量转为点要素 | 依赖外部 `.atbx` 工具箱 |

---

## 五、05_表格导出与行业统计（11 个）

> 负责 GDB 属性表批量导出为 CSV/Excel、工作表前缀处理以及基于导出 CSV 的专题分类汇总。

| 脚本文件 | 类型 | 功能说明 | 关联 / 备注 |
| :--- | :--- | :--- | :--- |
| [导出表.ipynb](05_表格导出与行业统计/导出表.ipynb) | Notebook | 遍历 GDB 所有要素类导出独立 CSV，列名使用**字段别名（Alias）** | 字段别名导出正确版 |
| [导出csv.ipynb](05_表格导出与行业统计/导出csv.ipynb) | Notebook | 与 `导出表.ipynb` 同源，但实际写入 CSV 列名为字段英文名（`field_names`） | 导出别名 vs 字段名注意区分 |
| [导出excel.ipynb](05_表格导出与行业统计/导出excel.ipynb) | Notebook | 批量将 FileGDB 中的所有要素类属性表转换导出为 `.xlsx` 文件 | 通用 GDB 转 Excel |
| [数据统计并导出Excel.ipynb](05_表格导出与行业统计/数据统计并导出Excel.ipynb) | Notebook | 合并年份 GDB、添加追踪字段、计算椭球面积与统计并导出整套 Excel 报表 | 2024 成果汇总全流程 |
| [sheet添加前缀.ipynb](05_表格导出与行业统计/sheet添加前缀.ipynb) | Notebook | 遍历指定文件夹下所有 `.xlsx`，为每个工作簿的所有 Sheet 名统一加前缀（如 `b_`） | Excel 批量预处理 |
| [CZZZA.ipynb](05_表格导出与行业统计/CZZZA.ipynb) | Notebook | 统计 `CZZZA`（城镇住宅用地）CSV 总记录数、椭球面积及按 `XZQ`/`CC` 分组统计 | 行业 CSV 统计系列 |
| [交通情况.ipynb](05_表格导出与行业统计/交通情况.ipynb) | Notebook | 统计 `JTYSYDA`、`JTYSYDP`、`JTFWCZA` 中高速服务区、地铁站、交通场站数量与面积 | 行业 CSV 统计系列 |
| [医疗情况.ipynb](05_表格导出与行业统计/医疗情况.ipynb) | Notebook | 对 `YLJGA`/`YLJGP` 按 `XZQ`、`CCN`、`TYPE` 统计医疗设施数量及指标并输出 CSV | 行业 CSV 统计系列 |
| [就学教育情况.ipynb](05_表格导出与行业统计/就学教育情况.ipynb) | Notebook | 对 `XXA`/`XXP` 按 `XZQ`、`CC`、`TYPE` 统计学校记录数与椭球面积并输出 CSV | 行业 CSV 统计系列 |
| [社会福利情况.ipynb](05_表格导出与行业统计/社会福利情况.ipynb) | Notebook | 对 `FLJGA`/`FLJGP` 统计社会福利设施数量与面积并汇总输出 CSV | 行业 CSV 统计系列 |
| [文体活动情况.ipynb](05_表格导出与行业统计/文体活动情况.ipynb) | Notebook | 对 `WHHDA`/`WHHDP` 统计文化活动设施数量与面积并汇总输出 CSV | 行业 CSV 统计系列 |

---

## 六、06_专项工具_CAD与栅格矢量转换（4 个）

> 针对 CAD（`.dwg`）文件整理、Excel 坐标表转面以及特定项目栅格分区统计的专项工具。

| 脚本文件 | 类型 | 功能说明 | 关联 / 备注 |
| :--- | :--- | :--- | :--- |
| [move_dwg_files_bycoors.ipynb](06_专项工具_CAD与栅格矢量转换/move_dwg_files_bycoors.ipynb) | Notebook | 根据 `.txt` 文件列表将对应 DWG 文件从源目录批量移动到指定目标目录 | CAD 文件归档整理 |
| [move_unkowncoors.ipynb](06_专项工具_CAD与栅格矢量转换/move_unkowncoors.ipynb) | Notebook | 扫描源目录 DWG 文件并按未知坐标系/分类规则批量搬运到目标文件夹 | CAD 文件归档整理 |
| [Excel转矢量面.ipynb](06_专项工具_CAD与栅格矢量转换/Excel转矢量面.ipynb) | Notebook | 读取坐标汇总 Excel 表生成 Polygon 矢量面，写入指定属性并按 `.prj` 定义坐标系 | 坐标转矢量面工具 |
| [阳宗海湖体分区.ipynb](06_专项工具_CAD与栅格矢量转换/阳宗海湖体分区.ipynb) | Notebook | 批量读取多波段水质 `.tif` 栅格（DO/COD/TP/TN/Chla），按湖体分区 SHP 提取统计 | 阳宗海专题栅格统计 |

---

## 后续演进参考

仓库内已有更进一步的去重与模块化重构方案设计文档，供后续第二步改造参考：[docs/整合设计与迁移方案.md](docs/整合设计与迁移方案.md)。
