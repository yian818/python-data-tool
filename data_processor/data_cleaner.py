"""数据清理模块，包含缺失值填充和数据去重功能"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, List, Union
from enum import Enum


class FillStrategy(Enum):
    """缺失值填充策略枚举"""
    MEAN = "mean"
    MEDIAN = "median"
    MODE = "mode"
    FORWARD = "ffill"
    BACKWARD = "bfill"
    CONSTANT = "constant"
    INTERPOLATE = "interpolate"


class DataCleaner:
    """数据清理器，负责处理缺失值和重复数据"""

    def __init__(self, data: Optional[pd.DataFrame] = None):
        """
        初始化DataCleaner

        Args:
            data: 可选的初始DataFrame
        """
        self.data = data
        self.clean_stats: Dict[str, Any] = {}

    def set_data(self, data: pd.DataFrame):
        """
        设置要处理的数据

        Args:
            data: pandas DataFrame
        """
        self.data = data.copy()

    def check_missing_values(self) -> Dict[str, Any]:
        """
        检查缺失值情况

        Returns:
            包含缺失值统计信息的字典
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        missing_count = self.data.isnull().sum()
        missing_percent = (missing_count / len(self.data)) * 100

        missing_info = {
            "总缺失值数量": int(missing_count.sum()),
            "总缺失值百分比": f"{missing_percent.sum():.2f}%",
            "各列缺失值": {
                col: {
                    "数量": int(missing_count[col]),
                    "百分比": f"{missing_percent[col]:.2f}%"
                }
                for col in self.data.columns
                if missing_count[col] > 0
            }
        }

        return missing_info

    def fill_missing_values(
        self,
        strategy: Union[str, FillStrategy] = FillStrategy.MEAN,
        columns: Optional[List[str]] = None,
        constant_value: Any = None,
        inplace: bool = False
    ) -> pd.DataFrame:
        """
        填充缺失值

        Args:
            strategy: 填充策略
                - mean: 均值填充（数值型）
                - median: 中位数填充（数值型）
                - mode: 众数填充（所有类型）
                - ffill: 向前填充
                - bfill: 向后填充
                - constant: 常数填充
                - interpolate: 插值填充（数值型）
            columns: 要处理的列名列表，None表示处理所有列
            constant_value: 常数填充时使用的值
            inplace: 是否直接修改原数据

        Returns:
            处理后的DataFrame
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        if isinstance(strategy, str):
            try:
                strategy = FillStrategy(strategy)
            except ValueError:
                raise ValueError(f"未知的填充策略: {strategy}")

        target_columns = columns if columns else self.data.columns.tolist()
        numeric_columns = self.data[target_columns].select_dtypes(include=[np.number]).columns.tolist()
        object_columns = self.data[target_columns].select_dtypes(include=['object', 'category']).columns.tolist()

        if not inplace:
            data = self.data.copy()
        else:
            data = self.data

        filled_count = 0
        original_missing = data.isnull().sum().sum()

        if strategy == FillStrategy.MEAN:
            for col in numeric_columns:
                if col in target_columns:
                    col_mean = data[col].mean()
                    data[col] = data[col].fillna(col_mean)

        elif strategy == FillStrategy.MEDIAN:
            for col in numeric_columns:
                if col in target_columns:
                    col_median = data[col].median()
                    data[col] = data[col].fillna(col_median)

        elif strategy == FillStrategy.MODE:
            for col in target_columns:
                if not data[col].mode().empty:
                    col_mode = data[col].mode()[0]
                    data[col] = data[col].fillna(col_mode)

        elif strategy == FillStrategy.FORWARD:
            data[target_columns] = data[target_columns].ffill()

        elif strategy == FillStrategy.BACKWARD:
            data[target_columns] = data[target_columns].bfill()

        elif strategy == FillStrategy.CONSTANT:
            if constant_value is None:
                raise ValueError("使用常数填充时必须指定constant_value")
            data[target_columns] = data[target_columns].fillna(constant_value)

        elif strategy == FillStrategy.INTERPOLATE:
            for col in numeric_columns:
                if col in target_columns:
                    data[col] = data[col].interpolate(method='linear')

        filled_count = original_missing - data.isnull().sum().sum()

        self.clean_stats["缺失值填充"] = {
            "策略": strategy.value,
            "填充数量": int(filled_count),
            "剩余缺失值": int(data.isnull().sum().sum())
        }

        if not inplace:
            return data
        return self.data

    def check_duplicates(self) -> Dict[str, Any]:
        """
        检查重复数据

        Returns:
            包含重复数据统计信息的字典
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        duplicate_count = self.data.duplicated().sum()
        duplicate_percent = (duplicate_count / len(self.data)) * 100

        return {
            "重复行数": int(duplicate_count),
            "重复百分比": f"{duplicate_percent:.2f}%",
            "总行数": len(self.data)
        }

    def remove_duplicates(
        self,
        subset: Optional[List[str]] = None,
        keep: str = "first",
        inplace: bool = False
    ) -> pd.DataFrame:
        """
        删除重复数据

        Args:
            subset: 用于判断重复的列名列表，None表示所有列
            keep: 保留的重复项
                - first: 保留第一个（默认）
                - last: 保留最后一个
                - False: 删除所有重复项
            inplace: 是否直接修改原数据

        Returns:
            处理后的DataFrame
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        original_count = len(self.data)

        data = self.data.drop_duplicates(subset=subset, keep=keep)

        removed_count = original_count - len(data)

        self.clean_stats["重复数据删除"] = {
            "删除数量": int(removed_count),
            "剩余行数": len(data),
            "判断列": subset if subset else "所有列"
        }

        if inplace:
            self.data = data
            return self.data
        return data

    def get_clean_stats(self) -> Dict[str, Any]:
        """
        获取清理统计信息

        Returns:
            清理统计信息字典
        """
        return self.clean_stats.copy()
