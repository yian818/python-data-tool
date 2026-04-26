"""数据统计分析模块，提供基础统计分析功能"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, List, Union
from collections import Counter


class DataAnalyzer:
    """数据分析器，提供基础统计分析功能"""

    def __init__(self, data: Optional[pd.DataFrame] = None):
        """
        初始化DataAnalyzer

        Args:
            data: 可选的初始DataFrame
        """
        self.data = data

    def set_data(self, data: pd.DataFrame):
        """
        设置要分析的数据

        Args:
            data: pandas DataFrame
        """
        self.data = data.copy()

    def basic_statistics(self) -> Dict[str, Any]:
        """
        计算基础统计信息

        Returns:
            包含基础统计信息的字典
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        numeric_columns = self.data.select_dtypes(include=[np.number]).columns.tolist()
        categorical_columns = self.data.select_dtypes(include=['object', 'category']).columns.tolist()

        stats = {
            "数值型列统计": {},
            "分类型列统计": {},
            "整体信息": {
                "总行数": len(self.data),
                "总列数": len(self.data.columns),
                "数值型列数": len(numeric_columns),
                "分类型列数": len(categorical_columns)
            }
        }

        for col in numeric_columns:
            col_data = self.data[col].dropna()
            if len(col_data) > 0:
                stats["数值型列统计"][col] = {
                    "计数": int(len(col_data)),
                    "均值": float(col_data.mean()),
                    "标准差": float(col_data.std()),
                    "最小值": float(col_data.min()),
                    "25分位数": float(col_data.quantile(0.25)),
                    "中位数": float(col_data.median()),
                    "75分位数": float(col_data.quantile(0.75)),
                    "最大值": float(col_data.max()),
                    "极差": float(col_data.max() - col_data.min()),
                    "偏度": float(col_data.skew()) if len(col_data) > 1 else None,
                    "峰度": float(col_data.kurtosis()) if len(col_data) > 3 else None
                }

        for col in categorical_columns:
            col_data = self.data[col].dropna()
            if len(col_data) > 0:
                value_counts = col_data.value_counts()
                stats["分类型列统计"][col] = {
                    "计数": int(len(col_data)),
                    "唯一值数量": int(col_data.nunique()),
                    "众数": str(value_counts.index[0]) if len(value_counts) > 0 else None,
                    "众数频率": int(value_counts.iloc[0]) if len(value_counts) > 0 else None,
                    "值分布": {str(k): int(v) for k, v in value_counts.head(10).items()}
                }

        return stats

    def correlation_analysis(
        self,
        method: str = "pearson"
    ) -> Dict[str, Any]:
        """
        相关性分析

        Args:
            method: 相关性计算方法
                - pearson: 皮尔逊相关系数（默认）
                - spearman: 斯皮尔曼等级相关系数
                - kendall: 肯德尔等级相关系数

        Returns:
            包含相关性分析结果的字典
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        numeric_columns = self.data.select_dtypes(include=[np.number]).columns.tolist()

        if len(numeric_columns) < 2:
            return {
                "警告": "数值型列不足2列，无法进行相关性分析",
                "数值型列": numeric_columns
            }

        numeric_data = self.data[numeric_columns].dropna()

        if len(numeric_data) < 2:
            return {
                "警告": "有效数据行数不足2行，无法进行相关性分析"
            }

        corr_matrix = numeric_data.corr(method=method)

        high_corr_pairs = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                col1 = corr_matrix.columns[i]
                col2 = corr_matrix.columns[j]
                corr_value = corr_matrix.iloc[i, j]

                if abs(corr_value) >= 0.7:
                    high_corr_pairs.append({
                        "列1": col1,
                        "列2": col2,
                        "相关系数": float(corr_value),
                        "相关性强度": "强正相关" if corr_value > 0 else "强负相关"
                    })

        return {
            "方法": method,
            "相关性矩阵": corr_matrix.to_dict(),
            "高相关性对": high_corr_pairs
        }

    def frequency_analysis(
        self,
        columns: Optional[List[str]] = None,
        top_n: int = 10
    ) -> Dict[str, Any]:
        """
        频次分析

        Args:
            columns: 要分析的列名列表，None表示分析所有分类型列
            top_n: 返回前N个高频值

        Returns:
            包含频次分析结果的字典
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        if columns is None:
            columns = self.data.select_dtypes(include=['object', 'category']).columns.tolist()

        results = {}

        for col in columns:
            if col not in self.data.columns:
                continue

            col_data = self.data[col].dropna()

            if len(col_data) == 0:
                results[col] = {"警告": "该列无有效数据"}
                continue

            value_counts = col_data.value_counts()
            total_count = len(col_data)

            results[col] = {
                "总计数": int(total_count),
                "唯一值数量": int(col_data.nunique()),
                "频次分布": {}
            }

            for idx, (value, count) in enumerate(value_counts.head(top_n).items()):
                results[col]["频次分布"][str(value)] = {
                    "频次": int(count),
                    "百分比": f"{(count / total_count) * 100:.2f}%"
                }

        return results

    def distribution_analysis(self) -> Dict[str, Any]:
        """
        分布分析

        Returns:
            包含分布分析结果的字典
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        numeric_columns = self.data.select_dtypes(include=[np.number]).columns.tolist()

        results = {}

        for col in numeric_columns:
            col_data = self.data[col].dropna()

            if len(col_data) < 10:
                continue

            try:
                q1 = col_data.quantile(0.25)
                q3 = col_data.quantile(0.75)
                iqr = q3 - q1
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr

                outliers = col_data[(col_data < lower_bound) | (col_data > upper_bound)]

                results[col] = {
                    "四分位数范围": float(iqr),
                    "异常值检测": {
                        "下界": float(lower_bound),
                        "上界": float(upper_bound),
                        "异常值数量": int(len(outliers)),
                        "异常值百分比": f"{(len(outliers) / len(col_data)) * 100:.2f}%"
                    },
                    "数据分布": {
                        "均值": float(col_data.mean()),
                        "中位数": float(col_data.median()),
                        "是否右偏": bool(col_data.mean() > col_data.median())
                    }
                }
            except Exception:
                continue

        return results

    def full_analysis(self) -> Dict[str, Any]:
        """
        执行完整分析

        Returns:
            包含所有分析结果的字典
        """
        if self.data is None:
            raise ValueError("请先设置数据")

        return {
            "基础统计": self.basic_statistics(),
            "相关性分析": self.correlation_analysis(),
            "分布分析": self.distribution_analysis()
        }
