"""CSV文件读取模块"""

import pandas as pd
from typing import Optional, Dict, Any
import os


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

    def read(self, file_path: str, **kwargs) -> pd.DataFrame:
        """
        读取CSV文件

        Args:
            file_path: CSV文件路径
            **kwargs: 传递给pd.read_csv的额外参数

        Returns:
            pandas DataFrame

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式错误
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        try:
            self.data = pd.read_csv(
                file_path,
                encoding=self.encoding,
                **kwargs
            )
            return self.data
        except pd.errors.EmptyDataError:
            raise ValueError(f"文件为空: {file_path}")
        except pd.errors.ParserError as e:
            raise ValueError(f"文件解析错误: {str(e)}")
        except UnicodeDecodeError:
            raise ValueError(
                f"编码错误，尝试使用其他编码。当前编码: {self.encoding}"
            )

    def get_basic_info(self) -> Dict[str, Any]:
        """
        获取数据基本信息

        Returns:
            包含基本信息的字典
        """
        if self.data is None:
            raise ValueError("请先读取数据")

        return {
            "行数": self.data.shape[0],
            "列数": self.data.shape[1],
            "列名": list(self.data.columns),
            "数据类型": {col: str(dtype) for col, dtype in self.data.dtypes.items()},
            "内存占用": f"{self.data.memory_usage(deep=True).sum() / 1024:.2f} KB"
        }

    def preview(self, rows: int = 5) -> pd.DataFrame:
        """
        预览数据前N行

        Args:
            rows: 预览行数，默认5行

        Returns:
            数据前N行
        """
        if self.data is None:
            raise ValueError("请先读取数据")
        return self.data.head(rows)
