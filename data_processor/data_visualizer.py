"""数据可视化模块，支持柱状图和折线图生成"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, List, Tuple
from pathlib import Path
import platform
import warnings

warnings.filterwarnings('ignore', category=UserWarning)

try:
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    from matplotlib import rcParams
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False


class DataVisualizer:
    """数据可视化器，支持柱状图和折线图生成"""

    _chinese_font_configured = False
    _chinese_font_name = None

    def __init__(self, data: Optional[pd.DataFrame] = None):
        """
        初始化DataVisualizer

        Args:
            data: 可选的初始DataFrame
        """
        self.data = data
        self._ensure_chinese_font()

    @classmethod
    def _ensure_chinese_font(cls):
        """确保中文字体已配置（类方法，只执行一次）"""
        if cls._chinese_font_configured:
            return

        if not MATPLOTLIB_AVAILABLE:
            return

        system = platform.system()
        font_candidates = []

        if system == 'Windows':
            font_candidates = [
                ('Microsoft YaHei', 'C:/Windows/Fonts/msyh.ttc'),
                ('Microsoft YaHei UI', 'C:/Windows/Fonts/msyh.ttc'),
                ('SimHei', 'C:/Windows/Fonts/simhei.ttf'),
                ('SimSun', 'C:/Windows/Fonts/simsun.ttc'),
                ('KaiTi', 'C:/Windows/Fonts/simkai.ttf'),
                ('FangSong', 'C:/Windows/Fonts/simfang.ttf'),
            ]
        elif system == 'Darwin':
            font_candidates = [
                ('Heiti TC', '/Library/Fonts/SIMHEI.TTF'),
                ('PingFang SC', '/System/Library/Fonts/PingFang.ttc'),
                ('STHeiti', '/Library/Fonts/SimHei.ttf'),
            ]
        else:
            font_candidates = [
                ('WenQuanYi Micro Hei', '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'),
                ('Noto Sans CJK SC', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
            ]

        font_found = False
        used_font_name = None
        used_font_path = None

        for font_name, font_path in font_candidates:
            try:
                font_file = Path(font_path)
                if font_file.exists():
                    fm.fontManager.addfont(str(font_file))
                    used_font_name = font_name
                    used_font_path = font_path
                    font_found = True
                    break
            except Exception:
                continue

        if not font_found:
            try:
                font_names = [
                    'SimHei', 'Microsoft YaHei', 'SimSun', 'KaiTi',
                    'FangSong', 'Heiti TC', 'PingFang SC', 'STHeiti',
                    'WenQuanYi Micro Hei', 'Noto Sans CJK SC',
                    'Arial Unicode MS', 'DejaVu Sans'
                ]
                for font_name in font_names:
                    try:
                        font_path = fm.findfont(font_name, fallback_to_default=False)
                        if font_path and 'DejaVuSans' not in font_path:
                            used_font_name = font_name
                            used_font_path = font_path
                            font_found = True
                            break
                    except Exception:
                        continue
            except Exception:
                pass

        if font_found and used_font_name:
            rcParams['font.family'] = 'sans-serif'
            rcParams['font.sans-serif'] = [used_font_name] + rcParams['font.sans-serif']
            rcParams['axes.unicode_minus'] = False
            cls._chinese_font_name = used_font_name
        else:
            rcParams['font.family'] = 'sans-serif'
            rcParams['axes.unicode_minus'] = False

        rcParams['figure.dpi'] = 120
        rcParams['figure.figsize'] = (10, 6)
        rcParams['axes.titlesize'] = 14
        rcParams['axes.labelsize'] = 12
        rcParams['xtick.labelsize'] = 10
        rcParams['ytick.labelsize'] = 10
        rcParams['legend.fontsize'] = 10

        cls._chinese_font_configured = True

    def set_data(self, data: pd.DataFrame):
        """
        设置要可视化的数据

        Args:
            data: pandas DataFrame
        """
        if data is None:
            raise ValueError("数据不能为空")
        if not isinstance(data, pd.DataFrame):
            raise TypeError("数据必须是pandas DataFrame类型")
        if data.empty:
            raise ValueError("数据不能为空")
        self.data = data.copy()

    def _check_dependencies(self):
        """检查依赖是否可用"""
        if not MATPLOTLIB_AVAILABLE:
            raise ImportError(
                "matplotlib未安装，请运行: pip install matplotlib"
            )
        if self.data is None:
            raise ValueError("请先设置数据")

    def _validate_columns(self, x_column: str = None, y_columns: List[str] = None):
        """验证列是否存在"""
        if x_column and x_column not in self.data.columns:
            raise ValueError(f"X轴列不存在: {x_column}，可用列: {list(self.data.columns)}")

        if y_columns:
            for col in y_columns:
                if col not in self.data.columns:
                    raise ValueError(f"Y轴列不存在: {col}，可用列: {list(self.data.columns)}")

    def bar_chart(
        self,
        x_column: str,
        y_columns: List[str],
        title: Optional[str] = None,
        x_label: Optional[str] = None,
        y_label: Optional[str] = None,
        rotate_x: int = 45,
        horizontal: bool = False,
        stacked: bool = False,
        figsize: Tuple[int, int] = (12, 7),
        colors: Optional[List[str]] = None,
        show_values: bool = True,
        value_format: str = '{:g}'
    ) -> plt.Figure:
        """
        生成柱状图

        Args:
            x_column: X轴列名
            y_columns: Y轴列名列表（支持多列）
            title: 图表标题
            x_label: X轴标签
            y_label: Y轴标签
            rotate_x: X轴标签旋转角度（默认45度）
            horizontal: 是否使用水平柱状图
            stacked: 是否堆叠显示
            figsize: 图表大小 (宽, 高)，默认(12, 7)
            colors: 自定义颜色列表
            show_values: 是否在柱状图上显示数值
            value_format: 数值显示格式

        Returns:
            matplotlib Figure对象

        Raises:
            ValueError: 列不存在或数据无效
            TypeError: 数据类型错误
        """
        try:
            self._check_dependencies()
            self._validate_columns(x_column, y_columns)

            if len(y_columns) == 0:
                raise ValueError("必须指定至少一个Y轴列")

            fig, ax = plt.subplots(figsize=figsize)

            x_data = self.data[x_column].astype(str)
            x_pos = np.arange(len(x_data))

            if colors is None:
                colors = plt.cm.tab10(np.linspace(0, 1, max(len(y_columns), 10)))

            bar_width = 0.8 / len(y_columns) if not stacked else 0.8

            if horizontal:
                bottoms = np.zeros(len(x_data)) if stacked else None
                for i, y_col in enumerate(y_columns):
                    y_data = pd.to_numeric(self.data[y_col], errors='coerce').fillna(0).values
                    if stacked:
                        bars = ax.barh(x_pos, y_data, height=bar_width, left=bottoms,
                                      label=y_col, color=colors[i] if len(colors) > i else None,
                                      edgecolor='white', linewidth=0.5)
                        bottoms += y_data
                    else:
                        bars = ax.barh(x_pos + i * bar_width - bar_width * len(y_columns) / 2,
                                      y_data, height=bar_width * 0.9, label=y_col,
                                      color=colors[i] if len(colors) > i else None,
                                      edgecolor='white', linewidth=0.5)

                    if show_values:
                        for bar in bars:
                            width = bar.get_width()
                            if width > 0:
                                ax.text(width + max(plt.xlim()[1] * 0.01, 0.5),
                                       bar.get_y() + bar.get_height() / 2,
                                       value_format.format(width),
                                       va='center', fontsize=9)
            else:
                bottoms = np.zeros(len(x_data)) if stacked else None
                for i, y_col in enumerate(y_columns):
                    y_data = pd.to_numeric(self.data[y_col], errors='coerce').fillna(0).values
                    if stacked:
                        bars = ax.bar(x_pos, y_data, width=bar_width, bottom=bottoms,
                                     label=y_col, color=colors[i] if len(colors) > i else None,
                                     edgecolor='white', linewidth=0.5)
                        bottoms += y_data
                    else:
                        bars = ax.bar(x_pos + i * bar_width - bar_width * len(y_columns) / 2,
                                     y_data, width=bar_width * 0.9, label=y_col,
                                     color=colors[i] if len(colors) > i else None,
                                     edgecolor='white', linewidth=0.5)

                    if show_values:
                        for bar in bars:
                            height = bar.get_height()
                            if height > 0:
                                ax.text(bar.get_x() + bar.get_width() / 2,
                                       height + max(plt.ylim()[1] * 0.01, 0.5),
                                       value_format.format(height),
                                       ha='center', va='bottom', fontsize=9)

            if horizontal:
                ax.set_yticks(x_pos)
                ax.set_yticklabels(x_data, fontsize=10)
                ax.set_xlabel(y_label if y_label else "数值", fontsize=11)
                ax.set_ylabel(x_label if x_label else x_column, fontsize=11)
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)
            else:
                ax.set_xticks(x_pos + bar_width * (len(y_columns) - 1) / 2 if not stacked else x_pos)
                ax.set_xticklabels(x_data, rotation=rotate_x, ha='right', fontsize=10)
                ax.set_xlabel(x_label if x_label else x_column, fontsize=11)
                ax.set_ylabel(y_label if y_label else "数值", fontsize=11)
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)

            if title:
                ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
            else:
                ax.set_title(f"{', '.join(y_columns)} 按 {x_column} 统计",
                           fontsize=14, fontweight='bold', pad=20)

            if len(y_columns) > 1:
                ax.legend(loc='best', frameon=True, framealpha=0.9)

            ax.grid(axis='y' if not horizontal else 'x', alpha=0.3, linestyle='--')

            plt.tight_layout()
            return fig

        except Exception as e:
            if 'fig' in locals():
                plt.close(fig)
            raise RuntimeError(f"生成柱状图失败: {str(e)}") from e

    def line_chart(
        self,
        x_column: str,
        y_columns: List[str],
        title: Optional[str] = None,
        x_label: Optional[str] = None,
        y_label: Optional[str] = None,
        rotate_x: int = 45,
        figsize: Tuple[int, int] = (12, 7),
        colors: Optional[List[str]] = None,
        markers: Optional[List[str]] = None,
        line_styles: Optional[List[str]] = None,
        show_grid: bool = True,
        show_legend: bool = True,
        sort_by_x: bool = True,
        show_values: bool = False,
        value_format: str = '{:g}'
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
            figsize: 图表大小
            colors: 自定义颜色列表
            markers: 自定义标记样式列表
            line_styles: 自定义线条样式列表
            show_grid: 是否显示网格
            show_legend: 是否显示图例
            sort_by_x: 是否按X轴排序
            show_values: 是否在数据点上显示数值
            value_format: 数值显示格式

        Returns:
            matplotlib Figure对象
        """
        try:
            self._check_dependencies()
            self._validate_columns(x_column, y_columns)

            if len(y_columns) == 0:
                raise ValueError("必须指定至少一个Y轴列")

            plot_data = self.data.copy()
            if sort_by_x:
                plot_data = plot_data.sort_values(by=x_column)

            fig, ax = plt.subplots(figsize=figsize)

            x_data = plot_data[x_column].values
            x_pos = np.arange(len(x_data))

            if colors is None:
                colors = plt.cm.tab10(np.linspace(0, 1, max(len(y_columns), 10)))
            if markers is None:
                markers = ['o', 's', '^', 'D', 'v', '*', 'p', 'h', '8', 'H']
            if line_styles is None:
                line_styles = ['-', '--', '-.', ':']

            for i, y_col in enumerate(y_columns):
                y_data = pd.to_numeric(plot_data[y_col], errors='coerce').values

                line, = ax.plot(
                    x_pos,
                    y_data,
                    color=colors[i] if len(colors) > i else None,
                    marker=markers[i % len(markers)],
                    linestyle=line_styles[i % len(line_styles)],
                    linewidth=2.5,
                    markersize=7,
                    markeredgecolor='white',
                    markeredgewidth=1,
                    label=y_col
                )

                if show_values:
                    for j, val in enumerate(y_data):
                        if not np.isnan(val):
                            ax.text(x_pos[j], val + (max(plt.ylim()[1] if plt.ylim()[1] != 0 else 1) * 0.02),
                                   value_format.format(val),
                                   ha='center', va='bottom', fontsize=8,
                                   color=line.get_color())

            ax.set_xticks(x_pos)
            ax.set_xticklabels([str(x) for x in x_data], rotation=rotate_x,
                              ha='right', fontsize=10)

            ax.set_xlabel(x_label if x_label else x_column, fontsize=11)
            ax.set_ylabel(y_label if y_label else "数值", fontsize=11)

            if title:
                ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
            else:
                ax.set_title(f"{', '.join(y_columns)} 趋势图",
                           fontsize=14, fontweight='bold', pad=20)

            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)

            if show_grid:
                ax.grid(True, alpha=0.3, linestyle='--')

            if show_legend and len(y_columns) > 1:
                ax.legend(loc='best', frameon=True, framealpha=0.9)

            plt.tight_layout()
            return fig

        except Exception as e:
            if 'fig' in locals():
                plt.close(fig)
            raise RuntimeError(f"生成折线图失败: {str(e)}") from e

    def frequency_bar_chart(
        self,
        column: str,
        title: Optional[str] = None,
        top_n: Optional[int] = None,
        horizontal: bool = True,
        figsize: Tuple[int, int] = (10, 8),
        color: str = '#2E86AB',
        show_values: bool = True,
        sort_by_count: bool = True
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
            show_values: 是否显示数值
            sort_by_count: 是否按频次排序

        Returns:
            matplotlib Figure对象
        """
        try:
            self._check_dependencies()
            self._validate_columns(column)

            value_counts = self.data[column].value_counts()

            if sort_by_count:
                value_counts = value_counts.sort_values(ascending=not horizontal)

            if top_n and top_n > 0:
                value_counts = value_counts.head(top_n)

            if len(value_counts) == 0:
                raise ValueError(f"列 {column} 没有有效数据")

            freq_data = pd.DataFrame({
                '类别': value_counts.index.astype(str),
                '频次': value_counts.values
            })

            temp_visualizer = DataVisualizer(freq_data)
            temp_visualizer.data = freq_data

            return temp_visualizer.bar_chart(
                x_column='类别',
                y_columns=['频次'],
                title=title if title else f"{column} 频次分布",
                horizontal=horizontal,
                figsize=figsize,
                colors=[color],
                show_values=show_values,
                rotate_x=0 if horizontal else 45
            )

        except Exception as e:
            raise RuntimeError(f"生成频次柱状图失败: {str(e)}") from e

    def correlation_heatmap(
        self,
        columns: Optional[List[str]] = None,
        title: Optional[str] = None,
        figsize: Tuple[int, int] = (10, 8),
        cmap: str = 'RdYlBu_r',
        show_annotations: bool = True,
        annotation_format: str = '.2f'
    ) -> plt.Figure:
        """
        生成相关性热力图

        Args:
            columns: 要计算相关性的列名列表，None表示所有数值型列
            title: 图表标题
            figsize: 图表大小
            cmap: 颜色映射
            show_annotations: 是否显示数值标注
            annotation_format: 数值标注格式

        Returns:
            matplotlib Figure对象
        """
        try:
            self._check_dependencies()

            numeric_cols = self.data.select_dtypes(include=[np.number]).columns.tolist()

            if columns:
                selected_cols = [col for col in columns if col in numeric_cols]
            else:
                selected_cols = numeric_cols

            if len(selected_cols) < 2:
                raise ValueError(f"需要至少2个数值型列才能生成热力图，当前数值型列: {numeric_cols}")

            corr_matrix = self.data[selected_cols].corr()

            fig, ax = plt.subplots(figsize=figsize)

            im = ax.imshow(corr_matrix, cmap=cmap, vmin=-1, vmax=1, aspect='auto')

            ax.set_xticks(np.arange(len(selected_cols)))
            ax.set_yticks(np.arange(len(selected_cols)))
            ax.set_xticklabels(selected_cols, rotation=45, ha='right', fontsize=11)
            ax.set_yticklabels(selected_cols, fontsize=11)

            if show_annotations:
                for i in range(len(selected_cols)):
                    for j in range(len(selected_cols)):
                        value = corr_matrix.iloc[i, j]
                        ax.text(j, i, f'{value:{annotation_format}}',
                               ha='center', va='center',
                               color='white' if abs(value) > 0.5 else 'black',
                               fontsize=10, fontweight='medium')

            if title:
                ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
            else:
                ax.set_title("相关性热力图", fontsize=14, fontweight='bold', pad=20)

            cbar = fig.colorbar(im, ax=ax, shrink=0.8, pad=0.02)
            cbar.set_label('相关系数', fontsize=11)
            cbar.ax.tick_params(labelsize=10)

            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_visible(False)
            ax.spines['bottom'].set_visible(False)

            plt.tight_layout()
            return fig

        except Exception as e:
            if 'fig' in locals():
                plt.close(fig)
            raise RuntimeError(f"生成热力图失败: {str(e)}") from e

    def save_chart(
        self,
        fig: plt.Figure,
        file_path: str,
        dpi: int = 150,
        format: Optional[str] = None,
        facecolor: str = 'white'
    ):
        """
        保存图表到文件

        Args:
            fig: matplotlib Figure对象
            file_path: 输出文件路径
            dpi: 分辨率（默认150）
            format: 文件格式，默认根据文件扩展名判断
            facecolor: 背景颜色

        Raises:
            ValueError: 文件路径无效
            RuntimeError: 保存失败
        """
        try:
            if fig is None:
                raise ValueError("Figure对象不能为空")

            output_file = Path(file_path)

            if not output_file.parent.exists():
                try:
                    output_file.parent.mkdir(parents=True, exist_ok=True)
                except PermissionError as e:
                    raise PermissionError(f"无法创建目录，权限不足: {output_file.parent}") from e
                except OSError as e:
                    raise OSError(f"创建目录失败: {str(e)}") from e

            try:
                fig.savefig(
                    str(output_file),
                    dpi=dpi,
                    format=format,
                    bbox_inches='tight',
                    facecolor=facecolor,
                    edgecolor='none',
                    pad_inches=0.1
                )
            except PermissionError as e:
                raise PermissionError(f"无法保存文件，权限不足: {output_file}") from e
            except OSError as e:
                raise OSError(f"保存文件失败: {str(e)}") from e
            except Exception as e:
                raise RuntimeError(f"保存图表失败: {str(e)}") from e
            finally:
                plt.close(fig)

            print(f"图表已成功保存到: {output_file.resolve()}")

        except Exception as e:
            if 'fig' in locals() and fig:
                try:
                    plt.close(fig)
                except Exception:
                    pass
            raise
