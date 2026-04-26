"""Excel导出模块，支持将处理后的数据和分析结果导出为Excel文件"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, Any, List
from pathlib import Path

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
    from openpyxl.utils.dataframe import dataframe_to_rows
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class ExcelExporter:
    """Excel导出器，支持数据和分析结果导出"""

    def __init__(self):
        """初始化ExcelExporter"""
        self._check_dependencies()

    def _check_dependencies(self):
        """检查依赖是否可用"""
        if not OPENPYXL_AVAILABLE:
            raise ImportError(
                "openpyxl未安装，请运行: pip install openpyxl"
            )

    def _apply_cell_styles(self, ws):
        """
        应用单元格样式

        Args:
            ws: openpyxl Worksheet对象
        """
        header_font = Font(bold=True, size=11, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        thin_border = Border(
            left=Side(style='thin', color='D9D9D9'),
            right=Side(style='thin', color='D9D9D9'),
            top=Side(style='thin', color='D9D9D9'),
            bottom=Side(style='thin', color='D9D9D9')
        )

        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.border = thin_border
                cell.alignment = Alignment(vertical="center")

        for column_idx, column in enumerate(ws.columns, 1):
            max_length = 0
            column_letter = get_column_letter(column_idx)
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except Exception:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    def export_data(
        self,
        data: pd.DataFrame,
        file_path: str,
        sheet_name: str = "数据",
        include_index: bool = False
    ):
        """
        导出数据到Excel

        Args:
            data: pandas DataFrame
            file_path: 输出文件路径
            sheet_name: 工作表名称
            include_index: 是否包含索引
        """
        output_file = Path(file_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet_name

        for r_idx, row in enumerate(dataframe_to_rows(data, index=include_index, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                ws.cell(row=r_idx, column=c_idx, value=value)

        self._apply_cell_styles(ws)

        wb.save(str(output_file))
        print(f"数据已导出到: {output_file}")
        print(f"工作表: {sheet_name}")
        print(f"数据形状: {data.shape[0]} 行 x {data.shape[1]} 列")

    def export_multiple_sheets(
        self,
        sheets_data: Dict[str, pd.DataFrame],
        file_path: str
    ):
        """
        导出多个工作表到Excel

        Args:
            sheets_data: 字典，键为工作表名，值为DataFrame
            file_path: 输出文件路径
        """
        output_file = Path(file_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        for sheet_name, data in sheets_data.items():
            if data is None or data.empty:
                continue

            ws = wb.create_sheet(title=sheet_name)

            for r_idx, row in enumerate(dataframe_to_rows(data, index=False, header=True), 1):
                for c_idx, value in enumerate(row, 1):
                    ws.cell(row=r_idx, column=c_idx, value=value)

            self._apply_cell_styles(ws)

        if len(wb.sheetnames) == 0:
            raise ValueError("没有有效的数据可导出")

        wb.save(str(output_file))
        print(f"多工作表数据已导出到: {output_file}")
        print(f"工作表: {', '.join(wb.sheetnames)}")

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
        """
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

        self.export_multiple_sheets(sheets_data, file_path)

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
            chart_configs: 图表配置列表，每个配置包含:
                - type: 'bar', 'line', 'pie'
                - x_column: X轴列名
                - y_columns: Y轴列名列表
                - title: 图表标题
        """
        output_file = Path(file_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "数据"

        for r_idx, row in enumerate(dataframe_to_rows(data, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                ws.cell(row=r_idx, column=c_idx, value=value)

        self._apply_cell_styles(ws)

        if chart_configs:
            from openpyxl.chart import BarChart, LineChart, Reference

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
                        data = Reference(ws, min_col=y_col_idx, min_row=1, max_row=max_row)
                        chart.add_data(data, titles_from_data=True)

                if x_col and x_col_idx:
                    cats = Reference(ws, min_col=x_col_idx, min_row=2, max_row=max_row)
                    chart.set_categories(cats)

                chart_ws.add_chart(chart, "A1")

        wb.save(str(output_file))
        print(f"数据已导出到: {output_file}")
