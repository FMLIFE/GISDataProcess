# -*- coding: utf-8 -*-
"""统一运行日志与结构化 CSV 报告工具。"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


class RunLogger:
    """带时间戳的标准输出与文件日志记录器。"""

    def __init__(self, log_file: str | Path | None = None, *, echo: bool = True) -> None:
        self.log_file: Path | None = Path(log_file).resolve() if log_file is not None else None
        self.echo = echo
        if self.log_file is not None:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def _write(self, level: str, msg: str) -> None:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] [{level}] {msg}"
        if self.echo:
            print(line, flush=True)
        if self.log_file is not None:
            with self.log_file.open("a", encoding="utf-8") as f:
                f.write(line + "\n")

    def info(self, msg: str) -> None:
        """记录一般运行信息。"""
        self._write("INFO", msg)

    def warn(self, msg: str) -> None:
        """记录警告信息。"""
        self._write("WARN", msg)

    def error(self, msg: str) -> None:
        """记录错误信息。"""
        self._write("ERROR", msg)

    def section(self, title: str) -> None:
        """记录阶段分隔标题。"""
        bar = "=" * 60
        self._write("INFO", bar)
        self._write("INFO", title)
        self._write("INFO", bar)


class RunReport:
    """收集处理记录并导出 UTF-8-SIG 编码 CSV 报告。"""

    def __init__(self) -> None:
        self._rows: list[dict[str, Any]] = []

    @property
    def rows(self) -> list[dict[str, Any]]:
        """返回已记录行的浅拷贝列表。"""
        return list(self._rows)

    def __len__(self) -> int:
        return len(self._rows)

    def add(self, row: Mapping[str, Any]) -> None:
        """追加单条报告记录。"""
        self._rows.append(dict(row))

    def extend(self, rows: Iterable[Mapping[str, Any]]) -> None:
        """批量追加多条报告记录。"""
        for row in rows:
            self._rows.append(dict(row))

    def write_csv(
        self,
        csv_path: str | Path,
        fieldnames: Sequence[str] | None = None,
    ) -> Path:
        """将报告写入 UTF-8 with BOM (utf-8-sig) CSV 文件，便于 Excel 直接打开。"""
        target = Path(csv_path).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)

        if fieldnames is not None:
            cols = list(fieldnames)
        else:
            seen: dict[str, None] = {}
            for row in self._rows:
                for key in row.keys():
                    seen.setdefault(key, None)
            cols = list(seen.keys())

        with target.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            if cols:
                writer.writeheader()
                writer.writerows(self._rows)

        return target
