# -*- coding: utf-8 -*-
"""配置加载、路径解析与源数据只读保护。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Iterable

import yaml


def find_repo_root(start: Path | None = None) -> Path:
    """向上查找包含 pyproject.toml 或 .git 的仓库根目录。"""
    search_starts: list[Path] = []
    if start is not None:
        search_starts.append(Path(start).resolve())
    else:
        search_starts.append(Path.cwd().resolve())
        search_starts.append(Path(__file__).resolve().parent)

    for base in search_starts:
        cur = base if base.is_dir() else base.parent
        for candidate in (cur, *cur.parents):
            if (candidate / "pyproject.toml").is_file() or (candidate / ".git").exists():
                return candidate

    return Path(__file__).resolve().parent.parent


def load_config(
    config_path: str | Path | None = None,
    *,
    section: str | None = None,
) -> dict[str, Any]:
    """加载 YAML 配置文件，并可选按点号分隔路径提取子配置段。"""
    if config_path is not None:
        target = Path(os.path.expandvars(str(config_path))).expanduser().resolve()
        if not target.is_file():
            raise FileNotFoundError(
                f"未找到配置文件: {target}\n"
                "请先复制仓库根目录的 config.example.yaml 为 config.yaml 并填入真实路径。"
            )
    else:
        candidates = [
            Path.cwd().resolve() / "config.yaml",
            find_repo_root() / "config.yaml",
        ]
        target = next((p for p in candidates if p.is_file()), None)
        if target is None:
            raise FileNotFoundError(
                "未找到 config.yaml。请将仓库根目录的 config.example.yaml 复制为 config.yaml，"
                "填入本机真实路径后再运行。"
            )

    with target.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    if not isinstance(data, dict):
        raise ValueError(f"配置文件根节点必须为映射字典: {target}")

    if section is None:
        return data

    current: Any = data
    for part in section.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(f"配置文件 {target} 中不存在配置段: '{section}'（缺失键 '{part}'）")
        current = current[part]

    if not isinstance(current, dict):
        raise ValueError(f"配置段 '{section}' 必须为映射字典，实际类型为 {type(current).__name__}")

    return current


def resolve_path(
    path_value: str | Path,
    *,
    base_dir: Path | None = None,
    must_exist: bool = False,
) -> Path:
    """展开环境变量与用户目录并解析为绝对路径，可选校验存在性。"""
    expanded = os.path.expandvars(str(path_value))
    p = Path(expanded).expanduser()
    if not p.is_absolute():
        anchor = Path(base_dir).resolve() if base_dir is not None else Path.cwd().resolve()
        p = anchor / p
    resolved = p.resolve()

    if must_exist and not resolved.exists():
        raise FileNotFoundError(f"目标路径不存在: {resolved}")
    return resolved


def assert_not_inside(target: str | Path, readonly_dirs: Iterable[str | Path]) -> None:
    """防止向只读源数据目录（或其内部子路径）写入数据。"""
    target_resolved = Path(os.path.expandvars(str(target))).expanduser().resolve()
    for ro in readonly_dirs:
        ro_resolved = Path(os.path.expandvars(str(ro))).expanduser().resolve()
        if target_resolved == ro_resolved or target_resolved.is_relative_to(ro_resolved):
            raise ValueError(
                f"安全拦截：禁止向只读源路径写入！目标路径 {target_resolved} 位于只读目录 {ro_resolved} 内。"
            )
