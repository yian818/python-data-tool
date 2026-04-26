"""Excel导出模块，支持将处理后的数据和分析结果导出为Excel文件"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import (
        Font, Alignment, Border, Side, PatternFill,
        NamedStyle, numbers
    )
    from openpyxl.utils.dataframe import dataframe_to_rows
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.filters import AutoFilter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class ExcelExporter:
    """Excel导出器，支持数据和分析结果导出"""

    HEADER_FILL = PatternFill(start_color="FF4472C4", end_color="FF4472C4", fill_type="solid")
    HEADER_FONT = Font(bold=True, size=11, color="FFFFFFFF")
    HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ALT_ROW_FILL_EVEN = PatternFill(start_color="FFF2F2F2", end_color="FFF2F2F2", fill_type="solid")
    ALT_ROW_FILL_ODD = PatternFill(start_color="FFFFFFFF", end_color="FFFFFFFF", fill_type="solid")

    THIN_BORDER = Border(
        left=Side(style='thin', color='FFD9D9D9'),
        right=Side(style='thin', color='FFD9D9D9'),
        top=Side(style='thin', color='FFD9D9D9'),
        bottom=Side(style='thin', color='FFD9D9D9')
    )

    MEDIUM_BORDER = Border(
        left=Side(style='medium', color='FF4472C4'),
        right=Side(style='medium', color='FF4472C4'),
        top=Side(style='medium', color='FF4472C4'),
        bottom=Side(style='medium', color='FF4472C4')
    )

    TITLE_FONT = Font(bold=True, size=16, color="FF4472C4")
    SUBTITLE_FONT = Font(bold=True, size=12, color="FF666666")

    HIGHLIGHT_FILL_GREEN = PatternFill(start_color="FFE2EFDA", end_color="FFE2EFDA", fill_type="solid")
    HIGHLIGHT_FILL_YELLOW = PatternFill(start_color="FFFFF2CC", end_color="FFFFF2CC", fill_type="solid")
    HIGHLIGHT_FILL_RED = PatternFill(start_color="FFFCE4D6", end_color="FFFCE4D6", fill_type="solid")

    def __init__(self):
        """初始化ExcelExporter"""
        self._check_dependencies()

    def _check_dependencies(self):
        """检查依赖是否可用"""
        if not OPENPYXL_AVAILABLE:
            raise ImportError(
                "openpyxl未安装，请运行: pip install openpyxl"
            )

    def _validate_data(self, data: pd.DataFrame, context: str = "数据"):
        """
        验证数据有效性

        Args:
            data: 要验证的DataFrame
            context: 上下文描述，用于错误信息

        Raises:
            ValueError: 数据无效
            TypeError: 数据类型错误
        """
        if data is None:
            raise ValueError(f"{context}不能为空")

        if not isinstance(data, pd.DataFrame):
            raise TypeError(f"{context}必须是pandas DataFrame类型")

        if data.empty:
            raise ValueError(f"{context}不能为空")

    def _validate_file_path(self, file_path: str, context: str = "输出") -> Path:
        """
        验证文件路径有效性

        Args:
            file_path: 文件路径
            context: 上下文描述

        Returns:
            Path对象

        Raises:
            ValueError: 路径无效
            PermissionError: 权限不足
        """
        if not file_path or not file_path.strip():
            raise ValueError(f"{context}文件路径不能为空")

        try:
            output_file = Path(file_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            return output_file
        except PermissionError as e:
            raise PermissionError(f"无法创建目录，权限不足: {file_path}") from e
        except OSError as e:
            raise OSError(f"文件路径无效: {str(e)}") from e

    def _apply_advanced_styles(self, ws, has_header: bool = True, alternate_rows: bool = True,
                                freeze_header: bool = True, auto_filter: bool = True):
        """
        应用高级样式

        Args:
            ws: Worksheet对象
            has_header: 是否有表头
            alternate_rows: 是否交替行颜色
            freeze_header: 是否冻结表头
            auto_filter: 是否启用自动筛选
        """
        max_row = ws.max_row
        max_col = ws.max_column

        if max_row == 0 or max_col == 0:
            return

        start_row = 2 if has_header else 1

        if has_header:
            for cell in ws[1]:
                cell.font = self.HEADER_FONT
                cell.fill = self.HEADER_FILL
                cell.alignment = self.HEADER_ALIGNMENT
                cell.border = self.THIN_BORDER

        if alternate_rows and max_row > start_row:
            for row_idx in range(start_row, max_row + 1):
                for col_idx in range(1, max_col + 1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.border = self.THIN_BORDER
                    cell.alignment = Alignment(vertical="center")

                    if (row_idx - start_row) % 2 == 0:
                        cell.fill = self.ALT_ROW_FILL_ODD
                    else:
                        cell.fill = self.ALT_ROW_FILL_EVEN

        if freeze_header and max_row >= 2:
            ws.freeze_panes = 'A2'

        if auto_filter and has_header and max_row >= 2:
            ws.auto_filter.ref = f"A1:{get_column_letter(max_col)}{max_row}"

        for column_idx in range(1, max_col + 1):
            max_length = 0
            column_letter = get_column_letter(column_idx)
            for row_idx in range(1, max_row + 1):
                cell = ws.cell(row=row_idx, column=column_idx)
                if cell.value:
                    try:
                        cell_length = len(str(cell.value))
                        if cell_length > max_length:
                            max_length = cell_length
                    except Exception:
                        pass

            adjusted_width = min(max_length + 3, 60)
            ws.column_dimensions[column_letter].width = max(adjusted_width, 10)

    def _add_summary_sheet(self, wb, original_data: pd.DataFrame, analysis_results: Dict[str, Any] = None):
        """
        添加汇总工作表

        Args:
            wb: Workbook对象
            original_data: 原始数据
            analysis_results: 分析结果
        """
        ws = wb.create_sheet(title="数据摘要", index=0)

        ws.merge_cells('A1:F1')
        ws['A1'] = "数据处理报告"
        ws['A1'].font = self.TITLE_FONT
        ws['A1'].alignment = Alignment(horizontal='center', vertical='center')

        ws.merge_cells('A2:F2')
        ws['A2'] = f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ws['A2'].font = self.SUBTITLE_FONT
        ws['A2'].alignment = Alignment(horizontal='center', vertical='center')

        row_idx = 4

        ws.cell(row=row_idx, column=1, value="【数据基本信息】")
        ws.cell(row=row_idx, column=1).font = Font(bold=True, size=12)
        row_idx += 1

        info_rows = [
            ("数据行数", original_data.shape[0]),
            ("数据列数", original_data.shape[1]),
            ("列名", ", ".join(original_data.columns.tolist())),
        ]

        for label, value in info_rows:
            ws.cell(row=row_idx, column=2, value=label)
            ws.cell(row=row_idx, column=3, value=str(value))
            row_idx += 1

        row_idx += 1

        if analysis_results:
            ws.cell(row=row_idx, column=1, value="【分析摘要】")
            ws.cell(row=row_idx, column=1).font = Font(bold=True, size=12)
            row_idx += 1

            basic_stats = analysis_results.get("基础统计", {})
            if basic_stats:
                numeric_count = len(basic_stats.get("数值型列统计", {}))
                categorical_count = len(basic_stats.get("分类型列统计", {}))
                ws.cell(row=row_idx, column=2, value="数值型列数")
                ws.cell(row=row_idx, column=3, value=numeric_count)
                row_idx += 1
                ws.cell(row=row_idx, column=2, value="分类型列数")
                ws.cell(row=row_idx, column=3, value=categorical_count)
                row_idx += 1

            correlation = analysis_results.get("相关性分析", {})
            high_corr = correlation.get("高相关性对", [])
            if high_corr:
                row_idx += 1
                ws.cell(row=row_idx, column=1, value="【高相关性对】")
                ws.cell(row=row_idx, column=1).font = Font(bold=True, size=11)
                row_idx += 1
                for pair in high_corr:
                    corr_str = f"{pair.get('列1')} 与 {pair.get('列2')}: {pair.get('相关系数'):.3f} ({pair.get('相关性强度')})"
                    ws.cell(row=row_idx, column=2, value=corr_str)
                    row_idx += 1

        for col in range(1, 7):
            ws.column_dimensions[get_column_letter(col)].width = 20

        for row in ws.iter_rows(max_row=row_idx):
            for cell in row:
                cell.alignment = Alignment(vertical='center')

    def export_data(
        self,
        data: pd.DataFrame,
        file_path: str,
        sheet_name: str = "数据",
        include_index: bool = False,
        add_summary: bool = False,
        alternate_rows: bool = True,
        freeze_header: bool = True,
        auto_filter: bool = True
    ):
        """
        导出数据到Excel

        Args:
            data: pandas DataFrame
            file_path: 输出文件路径
            sheet_name: 工作表名称
            include_index: 是否包含索引
            add_summary: 是否添加摘要工作表
            alternate_rows: 是否交替行颜色
            freeze_header: 是否冻结表头
            auto_filter: 是否启用自动筛选

        Raises:
            ValueError: 数据或路径无效
            TypeError: 数据类型错误
            PermissionError: 权限不足
            RuntimeError: 导出失败
        """
        try:
            self._validate_data(data, "导出数据")
            output_file = self._validate_file_path(file_path, "Excel导出")

            wb = openpyxl.Workbook()

            if add_summary:
                self._add_summary_sheet(wb, data)

            ws = wb.active if not add_summary else wb.create_sheet(title=sheet_name)
            ws.title = sheet_name

            for r_idx, row in enumerate(dataframe_to_rows(data, index=include_index, header=True), 1):
                for c_idx, value in enumerate(row, 1):
                    ws.cell(row=r_idx, column=c_idx, value=value)

            self._apply_advanced_styles(
                ws,
                has_header=True,
                alternate_rows=alternate_rows,
                freeze_header=freeze_header,
                auto_filter=auto_filter
            )

            try:
                wb.save(str(output_file))
            except PermissionError as e:
                raise PermissionError(f"无法保存Excel文件，权限不足: {output_file}") from e
            except OSError as e:
                raise OSError(f"保存Excel文件失败: {str(e)}") from e
            except Exception as e:
                raise RuntimeError(f"保存Excel文件时发生未知错误: {str(e)}") from e

            print(f"数据已成功导出到: {output_file.resolve()}")
            print(f"工作表: {', '.join(wb.sheetnames)}")
            print(f"数据形状: {data.shape[0]} 行 x {data.shape[1]} 列")

        except (ValueError, TypeError, PermissionError, OSError):
            raise
        except Exception as e:
            raise RuntimeError(f"导出Excel失败: {str(e)}") from e

    def export_multiple_sheets(
        self,
        sheets_data: Dict[str, pd.DataFrame],
        file_path: str,
        add_summary: bool = False,
        alternate_rows: bool = True,
        freeze_header: bool = True,
        auto_filter: bool = True
    ):
        """
        导出多个工作表到Excel

        Args:
            sheets_data: 字典，键为工作表名，值为DataFrame
            file_path: 输出文件路径
            add_summary: 是否添加摘要工作表
            alternate_rows: 是否交替行颜色
            freeze_header: 是否冻结表头
            auto_filter: 是否启用自动筛选

        Raises:
            ValueError: 数据或路径无效
            TypeError: 数据类型错误
            PermissionError: 权限不足
            RuntimeError: 导出失败
        """
        try:
            if not sheets_data:
                raise ValueError("工作表数据不能为空")

            valid_sheets = {}
            for sheet_name, data in sheets_data.items():
                if data is not None and not data.empty and isinstance(data, pd.DataFrame):
                    valid_sheets[sheet_name] = data

            if len(valid_sheets) == 0:
                raise ValueError("没有有效的数据可导出")

            output_file = self._validate_file_path(file_path, "多工作表Excel导出")

            wb = openpyxl.Workbook()
            wb.remove(wb.active)

            if add_summary and valid_sheets:
                first_data = list(valid_sheets.values())[0]
                self._add_summary_sheet(wb, first_data)

            for sheet_name, data in valid_sheets.items():
                ws = wb.create_sheet(title=sheet_name)

                for r_idx, row in enumerate(dataframe_to_rows(data, index=False, header=True), 1):
                    for c_idx, value in enumerate(row, 1):
                        ws.cell(row=r_idx, column=c_idx, value=value)

                self._apply_advanced_styles(
                    ws,
                    has_header=True,
                    alternate_rows=alternate_rows,
                    freeze_header=freeze_header,
                    auto_filter=auto_filter
                )

            try:
                wb.save(str(output_file))
            except PermissionError as e:
                raise PermissionError(f"无法保存Excel文件，权限不足: {output_file}") from e
            except OSError as e:
                raise OSError(f"保存Excel文件失败: {str(e)}") from e
            except Exception as e:
                raise RuntimeError(f"保存Excel文件时发生未知错误: {str(e)}") from e

            print(f"多工作表数据已成功导出到: {output_file.resolve()}")
            print(f"工作表: {', '.join(wb.sheetnames)}")

        except (ValueError, TypeError, PermissionError, OSError):
            raise
        except Exception as e:
            raise RuntimeError(f"导出多工作表Excel失败: {str(e)}") from e

    def export_analysis_results(
        self,
        data: pd.DataFrame,
        analysis_results: Dict[str, Any],
        file_path: str
    ):
        """
        导出数据和分析结果到Excel

        Args:
            data: 原始数据
            analysis_results: 分析结果字典
            file_path: 输出文件路径

        Raises:
            ValueError: 数据或路径无效
            TypeError: 数据类型错误
            PermissionError: 权限不足
            RuntimeError: 导出失败
        """
        try:
            self._validate_data(data, "原始数据")
            output_file = self._validate_file_path(file_path, "分析结果Excel导出")

            sheets_data = {}
            sheets_data["原始数据"] = data

            basic_stats = analysis_results.get("基础统计", {})
            if basic_stats:
                numeric_stats = basic_stats.get("数值型列统计", {})
                if numeric_stats:
                    rows = []
                    for col_name, stats in numeric_stats.items():
                        row = {"列名": col_name}
                        row.update(stats)
                        rows.append(row)
                    if rows:
                        sheets_data["数值统计"] = pd.DataFrame(rows)

                categorical_stats = basic_stats.get("分类型列统计", {})
                if categorical_stats:
                    rows = []
                    for col_name, stats in categorical_stats.items():
                        row = {"列名": col_name}
                        row.update({k: v for k, v in stats.items() if k != "值分布"})
                        rows.append(row)
                    if rows:
                        sheets_data["分类统计"] = pd.DataFrame(rows)

            correlation = analysis_results.get("相关性分析", {})
            corr_matrix = correlation.get("相关性矩阵", {})
            if corr_matrix:
                sheets_data["相关性矩阵"] = pd.DataFrame(corr_matrix)

                high_corr = correlation.get("高相关性对", [])
                if high_corr:
                    sheets_data["高相关性对"] = pd.DataFrame(high_corr)

            distribution = analysis_results.get("分布分析", {})
            if distribution:
                rows = []
                for col_name, dist_data in distribution.items():
                    row = {"列名": col_name}
                    row["四分位数范围"] = dist_data.get("四分位数范围")
                    outlier = dist_data.get("异常值检测", {})
                    row["异常值下界"] = outlier.get("下界")
                    row["异常值上界"] = outlier.get("上界")
                    row["异常值数量"] = outlier.get("异常值数量")
                    row["异常值百分比"] = outlier.get("异常值百分比")
                    dist = dist_data.get("数据分布", {})
                    row["均值"] = dist.get("均值")
                    row["中位数"] = dist.get("中位数")
                    row["是否右偏"] = dist.get("是否右偏")
                    rows.append(row)
                if rows:
                    sheets_data["分布分析"] = pd.DataFrame(rows)

            self.export_multiple_sheets(
                sheets_data,
                file_path,
                add_summary=True
            )

        except (ValueError, TypeError, PermissionError, OSError):
            raise
        except Exception as e:
            raise RuntimeError(f"导出分析结果Excel失败: {str(e)}") from e

    def export_with_charts(
        self,
        data: pd.DataFrame,
        file_path: str,
        chart_configs: Optional[List[Dict[str, Any]]] = None
    ):
        """
        导出数据并在Excel中生成图表

        Args:
            data: 数据DataFrame
            file_path: 输出文件路径
            chart_configs: 图表配置列表

        Raises:
            ValueError: 数据或路径无效
            TypeError: 数据类型错误
            PermissionError: 权限不足
            RuntimeError: 导出失败
        """
        try:
            self._validate_data(data, "导出数据")
            output_file = self._validate_file_path(file_path, "带图表Excel导出")

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "数据"

            for r_idx, row in enumerate(dataframe_to_rows(data, index=False, header=True), 1):
                for c_idx, value in enumerate(row, 1):
                    ws.cell(row=r_idx, column=c_idx, value=value)

            self._apply_advanced_styles(ws)

            if chart_configs:
                from openpyxl.chart import BarChart, LineChart, Reference, PieChart

                for idx, config in enumerate(chart_configs):
                    chart_type = config.get("type", "bar")
                    x_col = config.get("x_column")
                    y_cols = config.get("y_columns", [])
                    title = config.get("title", f"图表 {idx + 1}")

                    if not y_cols:
                        continue

                    chart_ws = wb.create_sheet(title=f"图表_{idx + 1}")

                    if chart_type == "bar":
                        chart = BarChart()
                        chart.type = "col"
                        chart.style = 10
                    elif chart_type == "line":
                        chart = LineChart()
                        chart.style = 10
                    elif chart_type == "pie":
                        chart = PieChart()
                        chart.style = 10
                    else:
                        continue

                    chart.title = title
                    chart.y_axis.title = "数值"
                    chart.x_axis.title = x_col if x_col else "类别"

                    max_row = ws.max_row
                    max_col = ws.max_column

                    x_col_idx = None
                    if x_col:
                        for c in range(1, max_col + 1):
                            if ws.cell(row=1, column=c).value == x_col:
                                x_col_idx = c
                                break

                    for y_col in y_cols:
                        y_col_idx = None
                        for c in range(1, max_col + 1):
                            if ws.cell(row=1, column=c).value == y_col:
                                y_col_idx = c
                                break

                        if y_col_idx:
                            data_ref = Reference(ws, min_col=y_col_idx, min_row=1, max_row=max_row)
                            chart.add_data(data_ref, titles_from_data=True)

                    if x_col and x_col_idx:
                        cats = Reference(ws, min_col=x_col_idx, min_row=2, max_row=max_row)
                        chart.set_categories(cats)

                    chart_ws.add_chart(chart, "A1")

            try:
                wb.save(str(output_file))
            except PermissionError as e:
                raise PermissionError(f"无法保存Excel文件，权限不足: {output_file}") from e
            except OSError as e:
                raise OSError(f"保存Excel文件失败: {str(e)}") from e
            except Exception as e:
                raise RuntimeError(f"保存Excel文件时发生未知错误: {str(e)}") from e

            print(f"数据已成功导出到: {output_file.resolve()}")
            print(f"工作表: {', '.join(wb.sheetnames)}")

        except (ValueError, TypeError, PermissionError, OSError):
            raise
        except Exception as e:
            raise RuntimeError(f"导出带图表Excel失败: {str(e)}") from e
