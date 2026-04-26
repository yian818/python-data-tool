"""数据可视化模块，支持柱状图和折线图生成"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, List, Tuple
from pathlib import Path

try:
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


class DataVisualizer:
    """数据可视化器，支持柱状图和折线图生成"""

    def __init__(self, data: Optional[pd.DataFrame] = None):
        """
        初始化DataVisualizer

        Args:
            data: 可选的初始DataFrame
        """
        self.data = data
        self._setup_chinese_font()

    def _setup_chinese_font(self):
        """设置中文字体支持"""
        if not MATPLOTLIB_AVAILABLE:
            return

        font_names = [
            'SimHei', 'Microsoft YaHei', 'SimSun', 'KaiTi',
            'Arial Unicode MS', 'DejaVu Sans'
        ]

        font_found = False
        for font_name in font_names:
            try:
                font_manager.findfont(font_name, fallback_to_default=False)
                plt.rcParams['font.sans-serif'] = [font_name]
                font_found = True
                break
            except Exception:
                continue

        if not font_found:
            plt.rcParams['font.sans-serif'] = ['DejaVu Sans']

        plt.rcParams['axes.unicode_minus'] = False
        plt.rcParams['figure.dpi'] = 100
        plt.rcParams['figure.figsize'] = (10, 6)

    def set_data(self, data: pd.DataFrame):
        """
        设置要可视化的数据

        Args:
            data: pandas DataFrame
        """
        self.data = data.copy()

    def _check_dependencies(self):
        """检查依赖是否可用"""
        if not MATPLOTLIB_AVAILABLE:
            raise ImportError(
                "matplotlib未安装，请运行: pip install matplotlib"
            )
        if self.data is None:
            raise ValueError("请先设置数据")

    def bar_chart(
        self,
        x_column: str,
        y_columns: List[str],
        title: Optional[str] = None,
        x_label: Optional[str] = None,
        y_label: Optional[str] = None,
        rotate_x: int = 0,
        horizontal: bool = False,
        stacked: bool = False,
        figsize: Tuple[int, int] = (10, 6),
        colors: Optional[List[str]] = None,
        show_values: bool = True
    ) -> plt.Figure:
        """
        生成柱状图

        Args:
            x_column: X轴列名
            y_columns: Y轴列名列表（支持多列）
            title: 图表标题
            x_label: X轴标签
            y_label: Y轴标签
            rotate_x: X轴标签旋转角度
            horizontal: 是否使用水平柱状图
            stacked: 是否堆叠显示
            figsize: 图表大小 (宽, 高)
            colors: 自定义颜色列表
            show_values: 是否在柱状图上显示数值

        Returns:
            matplotlib Figure对象
        """
        self._check_dependencies()

        if x_column not in self.data.columns:
            raise ValueError(f"X轴列不存在: {x_column}")

        for col in y_columns:
            if col not in self.data.columns:
                raise ValueError(f"Y轴列不存在: {col}")

        fig, ax = plt.subplots(figsize=figsize)

        x_data = self.data[x_column].astype(str)
        x_pos = np.arange(len(x_data))

        if colors is None:
            colors = plt.cm.Set2(np.linspace(0, 1, len(y_columns)))

        bar_width = 0.8 / len(y_columns) if not stacked else 0.8

        if horizontal:
            bottoms = np.zeros(len(x_data)) if stacked else None
            for i, y_col in enumerate(y_columns):
                y_data = self.data[y_col].values
                if stacked:
                    ax.barh(x_pos, y_data, height=bar_width, left=bottoms,
                            label=y_col, color=colors[i] if len(colors) > i else None)
                    bottoms += y_data
                else:
                    ax.barh(x_pos + i * bar_width - bar_width * len(y_columns) / 2,
                            y_data, height=bar_width * 0.9, label=y_col,
                            color=colors[i] if len(colors) > i else None)
        else:
            bottoms = np.zeros(len(x_data)) if stacked else None
            for i, y_col in enumerate(y_columns):
                y_data = self.data[y_col].values
                if stacked:
                    ax.bar(x_pos, y_data, width=bar_width, bottom=bottoms,
                           label=y_col, color=colors[i] if len(colors) > i else None)
                    bottoms += y_data
                else:
                    ax.bar(x_pos + i * bar_width - bar_width * len(y_columns) / 2,
                           y_data, width=bar_width * 0.9, label=y_col,
                           color=colors[i] if len(colors) > i else None)

        if show_values:
            if horizontal:
                for container in ax.containers:
                    ax.bar_label(container, fmt='%g', padding=3)
            else:
                for container in ax.containers:
                    ax.bar_label(container, fmt='%g', padding=3)

        if horizontal:
            ax.set_yticks(x_pos)
            ax.set_yticklabels(x_data)
            ax.set_xlabel(y_label if y_label else "数值")
            ax.set_ylabel(x_label if x_label else x_column)
        else:
            ax.set_xticks(x_pos + bar_width * (len(y_columns) - 1) / 2 if not stacked else x_pos)
            ax.set_xticklabels(x_data, rotation=rotate_x, ha='right' if rotate_x != 0 else 'center')
            ax.set_xlabel(x_label if x_label else x_column)
            ax.set_ylabel(y_label if y_label else "数值")

        ax.set_title(title if title else f"{', '.join(y_columns)} 按 {x_column} 统计")
        ax.legend()
        ax.grid(axis='y' if not horizontal else 'x', alpha=0.3)

        plt.tight_layout()
        return fig

    def line_chart(
        self,
        x_column: str,
        y_columns: List[str],
        title: Optional[str] = None,
        x_label: Optional[str] = None,
        y_label: Optional[str] = None,
        rotate_x: int = 0,
        figsize: Tuple[int, int] = (10, 6),
        colors: Optional[List[str]] = None,
        markers: Optional[List[str]] = None,
        line_styles: Optional[List[str]] = None,
        show_grid: bool = True,
        show_legend: bool = True,
        sort_by_x: bool = True
    ) -> plt.Figure:
        """
        生成折线图

        Args:
            x_column: X轴列名
            y_columns: Y轴列名列表（支持多列）
            title: 图表标题
            x_label: X轴标签
            y_label: Y轴标签
            rotate_x: X轴标签旋转角度
            figsize: 图表大小 (宽, 高)
            colors: 自定义颜色列表
            markers: 自定义标记样式列表 (如 ['o', 's', '^'])
            line_styles: 自定义线条样式列表 (如 ['-', '--', '-.'])
            show_grid: 是否显示网格
            show_legend: 是否显示图例
            sort_by_x: 是否按X轴排序

        Returns:
            matplotlib Figure对象
        """
        self._check_dependencies()

        if x_column not in self.data.columns:
            raise ValueError(f"X轴列不存在: {x_column}")

        for col in y_columns:
            if col not in self.data.columns:
                raise ValueError(f"Y轴列不存在: {col}")

        plot_data = self.data.copy()
        if sort_by_x:
            plot_data = plot_data.sort_values(by=x_column)

        fig, ax = plt.subplots(figsize=figsize)

        x_data = plot_data[x_column].values
        x_pos = np.arange(len(x_data))

        if colors is None:
            colors = plt.cm.Set2(np.linspace(0, 1, len(y_columns)))
        if markers is None:
            markers = ['o', 's', '^', 'D', 'v', '*', 'p', 'h']
        if line_styles is None:
            line_styles = ['-', '--', '-.', ':']

        for i, y_col in enumerate(y_columns):
            y_data = plot_data[y_col].values
            ax.plot(
                x_pos,
                y_data,
                color=colors[i] if len(colors) > i else None,
                marker=markers[i % len(markers)],
                linestyle=line_styles[i % len(line_styles)],
                linewidth=2,
                markersize=6,
                label=y_col
            )

        ax.set_xticks(x_pos)
        ax.set_xticklabels([str(x) for x in x_data], rotation=rotate_x,
                           ha='right' if rotate_x != 0 else 'center')

        ax.set_xlabel(x_label if x_label else x_column)
        ax.set_ylabel(y_label if y_label else "数值")
        ax.set_title(title if title else f"{', '.join(y_columns)} 趋势图")

        if show_grid:
            ax.grid(True, alpha=0.3, linestyle='--')

        if show_legend:
            ax.legend()

        plt.tight_layout()
        return fig

    def frequency_bar_chart(
        self,
        column: str,
        title: Optional[str] = None,
        top_n: Optional[int] = None,
        horizontal: bool = True,
        figsize: Tuple[int, int] = (10, 6),
        color: str = '#4CAF50'
    ) -> plt.Figure:
        """
        生成频次统计柱状图

        Args:
            column: 要统计的列名
            title: 图表标题
            top_n: 仅显示前N个高频值
            horizontal: 是否使用水平柱状图
            figsize: 图表大小
            color: 柱状图颜色

        Returns:
            matplotlib Figure对象
        """
        self._check_dependencies()

        if column not in self.data.columns:
            raise ValueError(f"列不存在: {column}")

        value_counts = self.data[column].value_counts()

        if top_n and top_n > 0:
            value_counts = value_counts.head(top_n)

        freq_data = pd.DataFrame({
            '类别': value_counts.index.astype(str),
            '频次': value_counts.values
        })

        temp_visualizer = DataVisualizer(freq_data)
        temp_visualizer._check_dependencies = lambda: None
        temp_visualizer.data = freq_data

        return temp_visualizer.bar_chart(
            x_column='类别',
            y_columns=['频次'],
            title=title if title else f"{column} 频次分布",
            horizontal=horizontal,
            figsize=figsize,
            colors=[color],
            show_values=True,
            rotate_x=45 if not horizontal else 0
        )

    def correlation_heatmap(
        self,
        columns: Optional[List[str]] = None,
        title: Optional[str] = None,
        figsize: Tuple[int, int] = (8, 6),
        cmap: str = 'RdYlBu_r'
    ) -> plt.Figure:
        """
        生成相关性热力图

        Args:
            columns: 要计算相关性的列名列表，None表示所有数值型列
            title: 图表标题
            figsize: 图表大小
            cmap: 颜色映射

        Returns:
            matplotlib Figure对象
        """
        self._check_dependencies()

        numeric_cols = self.data.select_dtypes(include=[np.number]).columns.tolist()

        if columns:
            selected_cols = [col for col in columns if col in numeric_cols]
        else:
            selected_cols = numeric_cols

        if len(selected_cols) < 2:
            raise ValueError("需要至少2个数值型列才能生成热力图")

        corr_matrix = self.data[selected_cols].corr()

        fig, ax = plt.subplots(figsize=figsize)

        im = ax.imshow(corr_matrix, cmap=cmap, vmin=-1, vmax=1)

        ax.set_xticks(np.arange(len(selected_cols)))
        ax.set_yticks(np.arange(len(selected_cols)))
        ax.set_xticklabels(selected_cols, rotation=45, ha='right')
        ax.set_yticklabels(selected_cols)

        for i in range(len(selected_cols)):
            for j in range(len(selected_cols)):
                ax.text(j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                        ha='center', va='center',
                        color='white' if abs(corr_matrix.iloc[i, j]) > 0.5 else 'black')

        ax.set_title(title if title else "相关性热力图")
        fig.colorbar(im, ax=ax, shrink=0.8, label='相关系数')

        plt.tight_layout()
        return fig

    def save_chart(
        self,
        fig: plt.Figure,
        file_path: str,
        dpi: int = 150,
        format: Optional[str] = None
    ):
        """
        保存图表到文件

        Args:
            fig: matplotlib Figure对象
            file_path: 输出文件路径
            dpi: 分辨率
            format: 文件格式 (如 'png', 'jpg', 'svg', 'pdf')，默认根据文件扩展名判断
        """
        output_file = Path(file_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        fig.savefig(
            str(output_file),
            dpi=dpi,
            format=format,
            bbox_inches='tight',
            facecolor='white'
        )
        plt.close(fig)

        print(f"图表已保存到: {output_file}")
