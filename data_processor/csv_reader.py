"""CSV文件读取模块"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any
from pathlib import Path


class CSVReadError(Exception):
    """CSV文件读取异常基类"""
    pass


class CSVFileNotFoundError(CSVReadError):
    """CSV文件不存在异常"""
    pass


class CSVEmptyFileError(CSVReadError):
    """CSV文件为空异常"""
    pass


class CSVParseError(CSVReadError):
    """CSV文件解析异常"""
    pass


class CSVEncodingError(CSVReadError):
    """CSV文件编码异常"""
    pass


class CSVPermissionError(CSVReadError):
    """CSV文件权限异常"""
    pass


class CSVReader:
    """CSV文件读取器，负责读取和基本验证CSV文件"""

    def __init__(self, encoding: str = "utf-8"):
        """
        初始化CSVReader

        Args:
            encoding: 文件编码，默认utf-8
        """
        self.encoding = encoding
        self.data: Optional[pd.DataFrame] = None

    def _validate_file_path(self, file_path: str) -> Path:
        """
        验证文件路径有效性

        Args:
            file_path: 文件路径

        Returns:
            Path对象

        Raises:
            CSVFileNotFoundError: 文件不存在
            CSVPermissionError: 权限不足
            ValueError: 路径无效
        """
        if not file_path or not file_path.strip():
            raise ValueError("文件路径不能为空")

        try:
            file_path_obj = Path(file_path)
        except Exception as e:
            raise ValueError(f"文件路径格式无效: {file_path}") from e

        if not file_path_obj.exists():
            raise CSVFileNotFoundError(f"文件不存在: {file_path}")

        if not file_path_obj.is_file():
            raise ValueError(f"路径不是文件: {file_path}")

        try:
            with open(file_path_obj, 'rb') as f:
                f.read(1)
        except PermissionError as e:
            raise CSVPermissionError(f"没有权限访问文件: {file_path}") from e
        except OSError as e:
            raise CSVReadError(f"无法访问文件: {str(e)}") from e

        return file_path_obj

    def read(self, file_path: str, **kwargs) -> pd.DataFrame:
        """
        读取CSV文件

        Args:
            file_path: CSV文件路径
            **kwargs: 传递给pd.read_csv的额外参数

        Returns:
            pandas DataFrame

        Raises:
            CSVFileNotFoundError: 文件不存在
            CSVEmptyFileError: 文件为空
            CSVParseError: 文件解析错误
            CSVEncodingError: 编码错误
            CSVPermissionError: 权限不足
            CSVReadError: 其他读取错误
        """
        file_path_obj = self._validate_file_path(file_path)

        try:
            self.data = pd.read_csv(
                str(file_path_obj),
                encoding=self.encoding,
                **kwargs
            )

            if self.data is None or self.data.empty:
                raise CSVEmptyFileError(f"文件为空或无有效数据: {file_path}")

            if len(self.data.columns) == 0:
                raise CSVParseError(f"文件没有有效列: {file_path}")

            return self.data

        except pd.errors.EmptyDataError:
            raise CSVEmptyFileError(f"文件为空: {file_path}")
        except pd.errors.ParserError as e:
            raise CSVParseError(f"文件解析错误，请检查文件格式。错误: {str(e)}") from e
        except UnicodeDecodeError as e:
            raise CSVEncodingError(
                f"编码错误，尝试使用其他编码。当前编码: {self.encoding}。"
                f"建议尝试的编码: gbk, latin1, utf-8-sig。"
                f"错误详情: {str(e)}"
            ) from e
        except pd.errors.DtypeWarning as e:
            import warnings
            warnings.warn(f"数据类型警告: {str(e)}")
        except PermissionError as e:
            raise CSVPermissionError(f"没有权限读取文件: {file_path}") from e
        except OSError as e:
            raise CSVReadError(f"文件读取错误: {str(e)}") from e
        except Exception as e:
            raise CSVReadError(f"读取文件时发生未知错误: {str(e)}") from e

    def get_basic_info(self) -> Dict[str, Any]:
        """
        获取数据基本信息

        Returns:
            包含基本信息的字典

        Raises:
            ValueError: 数据未读取
        """
        if self.data is None:
            raise ValueError("请先读取数据")

        if self.data.empty:
            raise ValueError("数据为空")

        try:
            memory_usage = self.data.memory_usage(deep=True).sum()
            memory_kb = memory_usage / 1024
            memory_mb = memory_usage / (1024 * 1024)

            if memory_mb >= 1:
                memory_str = f"{memory_mb:.2f} MB"
            else:
                memory_str = f"{memory_kb:.2f} KB"

            return {
                "行数": int(self.data.shape[0]),
                "列数": int(self.data.shape[1]),
                "列名": list(self.data.columns),
                "数据类型": {col: str(dtype) for col, dtype in self.data.dtypes.items()},
                "内存占用": memory_str,
                "缺失值总数": int(self.data.isnull().sum().sum()),
                "重复行数": int(self.data.duplicated().sum())
            }
        except Exception as e:
            raise ValueError(f"获取基本信息失败: {str(e)}") from e

    def preview(self, rows: int = 5) -> pd.DataFrame:
        """
        预览数据前N行

        Args:
            rows: 预览行数，默认5行

        Returns:
            数据前N行

        Raises:
            ValueError: 数据未读取或为空
        """
        if self.data is None:
            raise ValueError("请先读取数据")

        if self.data.empty:
            raise ValueError("数据为空，无法预览")

        if rows <= 0:
            raise ValueError("预览行数必须大于0")

        try:
            preview_rows = min(rows, len(self.data))
            return self.data.head(preview_rows)
        except Exception as e:
            raise ValueError(f"预览数据失败: {str(e)}") from e

    def get_column_info(self, column_name: str) -> Dict[str, Any]:
        """
        获取指定列的详细信息

        Args:
            column_name: 列名

        Returns:
            列信息字典

        Raises:
            ValueError: 数据未读取或列不存在
        """
        if self.data is None:
            raise ValueError("请先读取数据")

        if column_name not in self.data.columns:
            raise ValueError(f"列不存在: {column_name}，可用列: {list(self.data.columns)}")

        try:
            col_data = self.data[column_name]
            col_dtype = str(col_data.dtype)

            info = {
                "列名": column_name,
                "数据类型": col_dtype,
                "非空值数量": int(col_data.notnull().sum()),
                "缺失值数量": int(col_data.isnull().sum()),
                "缺失值百分比": f"{(col_data.isnull().sum() / len(col_data)) * 100:.2f}%",
                "唯一值数量": int(col_data.nunique())
            }

            if np.issubdtype(col_data.dtype, np.number):
                info.update({
                    "最小值": float(col_data.min()) if not col_data.isnull().all() else None,
                    "最大值": float(col_data.max()) if not col_data.isnull().all() else None,
                    "均值": float(col_data.mean()) if not col_data.isnull().all() else None,
                    "中位数": float(col_data.median()) if not col_data.isnull().all() else None
                })
            else:
                value_counts = col_data.value_counts()
                if len(value_counts) > 0:
                    info["众数"] = str(value_counts.index[0])
                    info["众数频次"] = int(value_counts.iloc[0])

            return info
        except Exception as e:
            raise ValueError(f"获取列信息失败: {str(e)}") from e
