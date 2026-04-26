"""命令行接口模块"""

import argparse
import sys
import json
from pathlib import Path
from typing import Optional

from .csv_reader import (
    CSVReader, CSVReadError, CSVFileNotFoundError,
    CSVEmptyFileError, CSVParseError, CSVEncodingError, CSVPermissionError
)
from .data_cleaner import DataCleaner, FillStrategy
from .data_analyzer import DataAnalyzer
from .data_visualizer import DataVisualizer, MATPLOTLIB_AVAILABLE
from .excel_exporter import ExcelExporter, OPENPYXL_AVAILABLE


def print_separator():
    """打印分隔线"""
    print("=" * 70)


def print_section(title: str):
    """打印章节标题"""
    print(f"\n{title}")
    print_separator()


def format_dict(data: dict, indent: int = 2) -> str:
    """格式化字典输出"""
    return json.dumps(data, ensure_ascii=False, indent=indent)


def print_version():
    """打印版本信息"""
    print("=" * 70)
    print("Python数据处理工具 v1.1.0")
    print("=" * 70)
    print("\n功能特性:")
    print("  [+] CSV文件读取与预览")
    print("  [+] 缺失值自动填充 (7种策略)")
    print("  [+] 数据去重")
    print("  [+] 基础统计分析")
    print("  [+] 相关性分析")
    print("  [+] 分布分析与异常值检测")
    print("  [+] 可视化图表生成 (柱状图/折线图/热力图)")
    print("  [+] Excel文件导出 (支持多工作表)")
    print("\n依赖库状态:")
    print(f"  [*] matplotlib: {'已安装' if MATPLOTLIB_AVAILABLE else '未安装 (图表功能不可用)'}")
    print(f"  [*] openpyxl: {'已安装' if OPENPYXL_AVAILABLE else '未安装 (Excel导出不可用)'}")
    print("\n安装依赖命令:")
    print("  pip install matplotlib openpyxl")
    print("=" * 70)


class CLI:
    """命令行接口类"""

    def __init__(self):
        """初始化CLI"""
        self.parser = self._create_parser()
        self.reader: Optional[CSVReader] = None
        self.cleaner: Optional[DataCleaner] = None
        self.analyzer: Optional[DataAnalyzer] = None
        self.visualizer: Optional[DataVisualizer] = None
        self.exporter: Optional[ExcelExporter] = None
        self.data = None

    def _create_parser(self) -> argparse.ArgumentParser:
        """创建命令行参数解析器"""
        parser = argparse.ArgumentParser(
            prog="data-processor",
            description="""
======================================================================
                     Python数据处理工具 v1.1.0
======================================================================

一个功能完整的Python数据处理工具，支持：

  【数据读取】
    - 读取CSV文件，支持多种编码
    - 显示数据基本信息和预览

  【数据清理】
    - 缺失值检查与填充（7种策略）
    - 重复数据检查与删除

  【数据分析】
    - 基础统计分析（数值型/分类型列）
    - 相关性分析（Pearson/Spearman/Kendall）
    - 分布分析与异常值检测
    - 频次分析

  【数据可视化】
    - 柱状图（支持水平/垂直/堆叠）
    - 折线图（趋势分析）
    - 频次分布图
    - 相关性热力图

  【数据导出】
    - CSV格式导出
    - Excel格式导出（支持多工作表、样式美化）
======================================================================
            """,
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
【详细示例】

  1. 数据读取与预览:
     python -m data_processor read --file data.csv --info
     python -m data_processor read --file data.csv --preview 10

  2. 数据清理:
     python -m data_processor clean --file data.csv --check-missing --check-duplicates
     python -m data_processor clean --file data.csv --fill mean --remove-duplicates -o cleaned.csv
     python -m data_processor clean --file data.csv --fill mode --columns 城市 会员等级

  3. 数据分析:
     python -m data_processor analyze --file data.csv --stats
     python -m data_processor analyze --file data.csv --correlation --distribution
     python -m data_processor analyze --file data.csv --frequency 城市 会员等级
     python -m data_processor analyze --file data.csv --full

  4. 数据可视化:
     python -m data_processor visualize --file data.csv --bar 城市 收入 消费金额
     python -m data_processor visualize --file data.csv --line 购买日期 收入 消费金额
     python -m data_processor visualize --file data.csv --freq-bar 城市
     python -m data_processor visualize --file data.csv --heatmap -o heatmap.png

  5. 数据导出:
     python -m data_processor export --file data.csv --to-excel result.xlsx
     python -m data_processor export --file data.csv --to-excel result.xlsx --with-analysis

  6. 完整处理流程:
     python -m data_processor full --file data.csv --fill mode -o result.xlsx
     python -m data_processor full --file data.csv --fill mean --charts -o result.xlsx

【缺失值填充策略说明】
  mean     : 均值填充（仅适用于数值型列）
  median   : 中位数填充（仅适用于数值型列）
  mode     : 众数填充（适用于所有类型列）
  ffill    : 向前填充（使用前一个有效值）
  bfill    : 向后填充（使用后一个有效值）
  constant : 常数填充（需配合 --constant-value 参数）
  interpolate: 线性插值填充（仅适用于数值型列）
            """
        )

        parser.add_argument(
            "--version", "-v",
            action="store_true",
            help="显示版本信息和依赖状态"
        )

        subparsers = parser.add_subparsers(
            dest="command",
            title="可用命令",
            description="使用 'data-processor <command> --help' 查看详细帮助"
        )

        # ========== read 子命令 ==========
        read_parser = subparsers.add_parser(
            "read",
            help="读取CSV文件并查看基本信息",
            description="""
读取CSV文件，显示数据基本信息和预览内容。

功能包括：
- 读取指定路径的CSV文件
- 显示数据形状、列名、数据类型等基本信息
- 预览前N行数据

示例：
  python -m data_processor read --file data.csv --info
  python -m data_processor read --file data.csv --info --preview 5
  python -m data_processor read --file data.csv --encoding gbk --preview 20
            """,
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        read_parser.add_argument(
            "--file", "-f",
            required=True,
            metavar="FILE_PATH",
            help="【必填】CSV文件的完整路径或相对路径"
        )
        read_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            metavar="ENCODING",
            help="【可选】文件编码格式（默认: utf-8，可选: gbk, latin1 等）"
        )
        read_parser.add_argument(
            "--info", "-i",
            action="store_true",
            help="【可选】显示数据基本信息（行数、列数、列名、数据类型、内存占用）"
        )
        read_parser.add_argument(
            "--preview", "-p",
            type=int,
            default=0,
            metavar="N",
            help="【可选】预览前N行数据（如: -p 5 表示预览前5行）"
        )

        # ========== clean 子命令 ==========
        clean_parser = subparsers.add_parser(
            "clean",
            help="数据清理 - 缺失值填充和数据去重",
            description="""
数据清理功能，包括缺失值检查与填充、重复数据检查与删除。

【缺失值填充策略】
  mean     : 使用列的均值填充（仅数值型列）
  median   : 使用列的中位数填充（仅数值型列）
  mode     : 使用列的众数填充（所有类型列）
  ffill    : 向前填充（使用前一个有效值）
  bfill    : 向后填充（使用后一个有效值）
  constant : 使用指定常数值填充
  interpolate: 使用线性插值填充（仅数值型列）

示例：
  python -m data_processor clean --file data.csv --check-missing
  python -m data_processor clean --file data.csv --fill mean --remove-duplicates
  python -m data_processor clean --file data.csv --fill mode --output cleaned.csv
  python -m data_processor clean --file data.csv --fill constant --constant-value 0
            """,
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        clean_parser.add_argument(
            "--file", "-f",
            required=True,
            metavar="FILE_PATH",
            help="【必填】CSV文件路径"
        )
        clean_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            metavar="ENCODING",
            help="【可选】文件编码（默认: utf-8）"
        )

        # 填充缺失值参数组
        fill_group = clean_parser.add_argument_group("缺失值填充选项")
        fill_group.add_argument(
            "--fill",
            choices=["mean", "median", "mode", "ffill", "bfill", "constant", "interpolate"],
            metavar="STRATEGY",
            help="【可选】缺失值填充策略（选择其一: mean/median/mode/ffill/bfill/constant/interpolate）"
        )
        fill_group.add_argument(
            "--constant-value",
            type=str,
            metavar="VALUE",
            help="【可选】使用 constant 策略时的填充值（如: --constant-value 0）"
        )
        fill_group.add_argument(
            "--columns",
            nargs="+",
            metavar="COLUMN",
            help="【可选】指定要处理的列名（空格分隔，如: --columns 年龄 收入）"
        )

        # 去重参数组
        dedup_group = clean_parser.add_argument_group("数据去重选项")
        dedup_group.add_argument(
            "--remove-duplicates", "-d",
            action="store_true",
            help="【可选】删除重复数据行"
        )
        dedup_group.add_argument(
            "--dup-subset",
            nargs="+",
            metavar="COLUMN",
            help="【可选】指定用于判断重复的列（如: --dup-subset 姓名 城市）"
        )

        # 检查选项
        check_group = clean_parser.add_argument_group("数据检查选项")
        check_group.add_argument(
            "--check-missing", "-m",
            action="store_true",
            help="【可选】检查并报告各列缺失值数量和百分比"
        )
        check_group.add_argument(
            "--check-duplicates", "-c",
            action="store_true",
            help="【可选】检查并报告重复数据行数"
        )

        # 输出选项
        clean_parser.add_argument(
            "--output", "-o",
            metavar="OUTPUT_PATH",
            help="【可选】输出文件路径（支持 .csv 和 .xlsx 格式）"
        )

        # ========== analyze 子命令 ==========
        analyze_parser = subparsers.add_parser(
            "analyze",
            help="数据统计分析",
            description="""
数据统计分析功能，提供多种分析方式。

【分析类型】
  --stats      : 基础统计分析（数值型列：均值、中位数、标准差、偏度、峰度等；
                              分类型列：唯一值数量、众数、频次分布等）
  --correlation: 相关性分析（计算数值列之间的相关系数，识别高相关性对）
  --distribution: 分布分析（四分位数、异常值检测、偏态分析）
  --frequency  : 频次分析（统计指定列的值分布）
  --full       : 执行所有上述分析

示例：
  python -m data_processor analyze --file data.csv --stats
  python -m data_processor analyze --file data.csv --correlation
  python -m data_processor analyze --file data.csv --distribution
  python -m data_processor analyze --file data.csv --frequency 城市 会员等级
  python -m data_processor analyze --file data.csv --full
            """,
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        analyze_parser.add_argument(
            "--file", "-f",
            required=True,
            metavar="FILE_PATH",
            help="【必填】CSV文件路径"
        )
        analyze_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            metavar="ENCODING",
            help="【可选】文件编码（默认: utf-8）"
        )

        analysis_group = analyze_parser.add_argument_group("分析选项")
        analysis_group.add_argument(
            "--stats", "-s",
            action="store_true",
            help="【可选】基础统计分析"
        )
        analysis_group.add_argument(
            "--correlation", "-r",
            action="store_true",
            help="【可选】相关性分析（使用 Pearson 方法）"
        )
        analysis_group.add_argument(
            "--corr-method",
            choices=["pearson", "spearman", "kendall"],
            default="pearson",
            metavar="METHOD",
            help="【可选】相关性计算方法（默认: pearson，可选: spearman/kendall）"
        )
        analysis_group.add_argument(
            "--distribution", "-d",
            action="store_true",
            help="【可选】分布分析与异常值检测（基于 1.5*IQR 规则）"
        )
        analysis_group.add_argument(
            "--frequency", "-q",
            nargs="+",
            metavar="COLUMN",
            help="【可选】指定列的频次分析（如: --frequency 城市 会员等级）"
        )
        analysis_group.add_argument(
            "--full",
            action="store_true",
            help="【可选】执行完整分析（包含以上所有分析类型）"
        )

        # ========== visualize 子命令 ==========
        visualize_parser = subparsers.add_parser(
            "visualize",
            help="数据可视化 - 生成柱状图/折线图/热力图",
            description="""
数据可视化功能，生成各种类型的统计图表。

【图表类型】
  --bar      : 柱状图（比较不同类别间的数值）
  --line     : 折线图（展示趋势变化）
  --freq-bar : 频次柱状图（展示分类数据的分布）
  --heatmap  : 相关性热力图（展示数值列间的相关性）

【输出格式】
  支持 PNG、JPG、SVG、PDF 格式，根据输出文件扩展名自动识别。

示例：
  python -m data_processor visualize --file data.csv --bar 城市 收入 消费金额
  python -m data_processor visualize --file data.csv --line 购买日期 收入 -o trend.png
  python -m data_processor visualize --file data.csv --freq-bar 城市 -o city_dist.png
  python -m data_processor visualize --file data.csv --heatmap -o corr_heatmap.png
            """,
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        visualize_parser.add_argument(
            "--file", "-f",
            required=True,
            metavar="FILE_PATH",
            help="【必填】CSV文件路径"
        )
        visualize_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            metavar="ENCODING",
            help="【可选】文件编码（默认: utf-8）"
        )

        chart_group = visualize_parser.add_argument_group("图表类型选项")
        chart_group.add_argument(
            "--bar", "-b",
            nargs="+",
            metavar=("X_COL", "Y_COLS"),
            help="【可选】生成柱状图（格式: --bar X轴列 Y轴列1 Y轴列2 ...）"
        )
        chart_group.add_argument(
            "--bar-horizontal",
            action="store_true",
            help="【可选】使用水平柱状图（配合 --bar 使用）"
        )
        chart_group.add_argument(
            "--bar-stacked",
            action="store_true",
            help="【可选】使用堆叠柱状图（配合 --bar 使用）"
        )
        chart_group.add_argument(
            "--line", "-l",
            nargs="+",
            metavar=("X_COL", "Y_COLS"),
            help="【可选】生成折线图（格式: --line X轴列 Y轴列1 Y轴列2 ...）"
        )
        chart_group.add_argument(
            "--freq-bar",
            nargs="+",
            metavar="COLUMN",
            help="【可选】生成频次柱状图（统计指定列的值分布）"
        )
        chart_group.add_argument(
            "--freq-top",
            type=int,
            default=0,
            metavar="N",
            help="【可选】频次图仅显示前N个高频值（如: --freq-top 10）"
        )
        chart_group.add_argument(
            "--heatmap", "-t",
            action="store_true",
            help="【可选】生成相关性热力图（数值列之间的相关性可视化）"
        )

        style_group = visualize_parser.add_argument_group("图表样式选项")
        style_group.add_argument(
            "--title",
            metavar="TITLE",
            help="【可选】图表标题"
        )
        style_group.add_argument(
            "--xlabel",
            metavar="LABEL",
            help="【可选】X轴标签"
        )
        style_group.add_argument(
            "--ylabel",
            metavar="LABEL",
            help="【可选】Y轴标签"
        )
        style_group.add_argument(
            "--rotate-x",
            type=int,
            default=45,
            metavar="ANGLE",
            help="【可选】X轴标签旋转角度（默认: 45度）"
        )
        style_group.add_argument(
            "--figsize",
            nargs=2,
            type=int,
            default=[10, 6],
            metavar=("WIDTH", "HEIGHT"),
            help="【可选】图表尺寸（默认: 10 6，单位: 英寸）"
        )

        visualize_parser.add_argument(
            "--output", "-o",
            metavar="OUTPUT_PATH",
            help="【可选】输出文件路径（支持 .png/.jpg/.svg/.pdf 格式，默认: chart.png）"
        )

        # ========== export 子命令 ==========
        export_parser = subparsers.add_parser(
            "export",
            help="数据导出 - 导出为Excel文件",
            description="""
数据导出功能，支持将数据和分析结果导出为Excel文件。

【导出选项】
  --to-csv        : 导出为CSV格式（默认）
  --to-excel      : 导出为Excel格式（.xlsx），支持多工作表
  --with-analysis : 导出时包含分析结果（数值统计、相关性矩阵、分布分析等）

示例：
  python -m data_processor export --file data.csv --to-excel result.xlsx
  python -m data_processor export --file data.csv --to-excel result.xlsx --with-analysis
            """,
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        export_parser.add_argument(
            "--file", "-f",
            required=True,
            metavar="FILE_PATH",
            help="【必填】CSV文件路径"
        )
        export_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            metavar="ENCODING",
            help="【可选】文件编码（默认: utf-8）"
        )

        export_group = export_parser.add_argument_group("导出格式选项")
        export_group.add_argument(
            "--to-csv",
            action="store_true",
            help="【可选】导出为CSV格式（默认行为）"
        )
        export_group.add_argument(
            "--to-excel",
            action="store_true",
            help="【可选】导出为Excel格式（.xlsx），支持样式美化"
        )
        export_group.add_argument(
            "--with-analysis",
            action="store_true",
            help="【可选】导出时包含数据分析结果（多工作表）"
        )

        export_parser.add_argument(
            "--output", "-o",
            required=True,
            metavar="OUTPUT_PATH",
            help="【必填】输出文件路径"
        )

        # ========== full 子命令 ==========
        full_parser = subparsers.add_parser(
            "full",
            help="完整数据处理流程 (读取 + 清理 + 分析 + 导出)",
            description="""
完整的数据处理流程，一次性完成数据读取、清理、分析和导出。

处理步骤：
  1. 读取CSV文件
  2. 显示原始数据基本信息
  3. 检查并报告缺失值情况
  4. 检查并报告重复数据情况
  5. 使用指定策略填充缺失值
  6. 删除重复数据（可禁用）
  7. 执行完整数据分析
  8. 可选：生成可视化图表
  9. 导出处理后的数据

示例：
  python -m data_processor full --file data.csv --fill mode -o result.xlsx
  python -m data_processor full --file data.csv --fill mean --charts -o result.xlsx
  python -m data_processor full --file data.csv --fill median --no-remove-duplicates -o result.csv
            """,
            formatter_class=argparse.RawDescriptionHelpFormatter
        )
        full_parser.add_argument(
            "--file", "-f",
            required=True,
            metavar="FILE_PATH",
            help="【必填】CSV文件路径"
        )
        full_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            metavar="ENCODING",
            help="【可选】文件编码（默认: utf-8）"
        )

        process_group = full_parser.add_argument_group("数据处理选项")
        process_group.add_argument(
            "--fill",
            choices=["mean", "median", "mode", "ffill", "bfill", "constant", "interpolate"],
            default="mode",
            metavar="STRATEGY",
            help="【可选】缺失值填充策略（默认: mode，可选: mean/median/mode/ffill/bfill/constant/interpolate）"
        )
        process_group.add_argument(
            "--constant-value",
            type=str,
            metavar="VALUE",
            help="【可选】constant策略的填充值"
        )
        process_group.add_argument(
            "--no-remove-duplicates",
            action="store_true",
            help="【可选】不删除重复数据（默认删除）"
        )

        chart_group = full_parser.add_argument_group("可视化选项")
        chart_group.add_argument(
            "--charts",
            action="store_true",
            help="【可选】生成可视化图表（频次图和热力图）"
        )

        full_parser.add_argument(
            "--output", "-o",
            metavar="OUTPUT_PATH",
            help="【可选】输出文件路径（支持 .csv 和 .xlsx 格式）"
        )

        return parser

    def _read_file(self, file_path: str, encoding: str):
        """读取CSV文件"""
        print_section(f"读取文件: {file_path}")

        self.reader = CSVReader(encoding=encoding)
        self.data = self.reader.read(file_path)
        self.cleaner = DataCleaner(self.data)
        self.analyzer = DataAnalyzer(self.data)
        self.visualizer = DataVisualizer(self.data)

        print("文件读取成功!")
        print(f"数据形状: {self.data.shape[0]} 行 x {self.data.shape[1]} 列")

    def _handle_read(self, args):
        """处理 read 命令"""
        self._read_file(args.file, args.encoding)

        if args.info:
            print_section("数据基本信息")
            info = self.reader.get_basic_info()
            print(format_dict(info))

        if args.preview > 0:
            print_section(f"数据预览 (前{args.preview}行)")
            preview = self.reader.preview(args.preview)
            print(preview.to_string())

    def _handle_clean(self, args):
        """处理 clean 命令"""
        self._read_file(args.file, args.encoding)

        if args.check_missing:
            print_section("缺失值检查")
            missing_info = self.cleaner.check_missing_values()
            print(format_dict(missing_info))

        if args.check_duplicates:
            print_section("重复值检查")
            duplicate_info = self.cleaner.check_duplicates()
            print(format_dict(duplicate_info))

        if args.fill:
            print_section(f"填充缺失值 (策略: {args.fill})")

            constant_value = args.constant_value
            if args.fill == "constant" and constant_value is None:
                print("错误: 使用constant策略时必须指定 --constant-value")
                sys.exit(1)

            strategy = FillStrategy(args.fill)
            self.data = self.cleaner.fill_missing_values(
                strategy=strategy,
                columns=args.columns,
                constant_value=constant_value,
                inplace=False
            )
            self.cleaner.set_data(self.data)
            self.analyzer.set_data(self.data)
            self.visualizer.set_data(self.data)

            stats = self.cleaner.get_clean_stats()
            print(format_dict(stats.get("缺失值填充", {})))

        if args.remove_duplicates:
            print_section("删除重复数据")
            original_count = len(self.data)
            self.data = self.cleaner.remove_duplicates(
                subset=args.dup_subset,
                inplace=False
            )
            self.cleaner.set_data(self.data)
            self.analyzer.set_data(self.data)
            self.visualizer.set_data(self.data)

            stats = self.cleaner.get_clean_stats()
            print(format_dict(stats.get("重复数据删除", {})))

        if args.output:
            self._save_output(args.output)

    def _handle_analyze(self, args):
        """处理 analyze 命令"""
        self._read_file(args.file, args.encoding)

        if args.stats:
            print_section("基础统计分析")
            stats = self.analyzer.basic_statistics()
            print(format_dict(stats))

        if args.correlation:
            print_section("相关性分析")
            corr = self.analyzer.correlation_analysis(method=args.corr_method)
            print(format_dict(corr))

        if args.distribution:
            print_section("分布分析 (异常值检测)")
            dist = self.analyzer.distribution_analysis()
            print(format_dict(dist))

        if args.frequency:
            print_section(f"频次分析: {args.frequency}")
            freq = self.analyzer.frequency_analysis(columns=args.frequency)
            print(format_dict(freq))

        if args.full:
            print_section("完整数据分析")
            full = self.analyzer.full_analysis()
            print(format_dict(full))

    def _handle_visualize(self, args):
        """处理 visualize 命令"""
        if not MATPLOTLIB_AVAILABLE:
            print("错误: matplotlib未安装，图表功能不可用")
            print("请运行: pip install matplotlib")
            sys.exit(1)

        self._read_file(args.file, args.encoding)

        output_path = args.output if args.output else "chart.png"

        if args.bar:
            if len(args.bar) < 2:
                print("错误: --bar 参数需要至少2个列名（X轴列和Y轴列）")
                sys.exit(1)

            x_col = args.bar[0]
            y_cols = args.bar[1:]

            print_section(f"生成柱状图")
            print(f"X轴列: {x_col}")
            print(f"Y轴列: {', '.join(y_cols)}")

            fig = self.visualizer.bar_chart(
                x_column=x_col,
                y_columns=y_cols,
                title=args.title,
                x_label=args.xlabel,
                y_label=args.ylabel,
                rotate_x=args.rotate_x,
                horizontal=args.bar_horizontal,
                stacked=args.bar_stacked,
                figsize=tuple(args.figsize)
            )
            self.visualizer.save_chart(fig, output_path)

        if args.line:
            if len(args.line) < 2:
                print("错误: --line 参数需要至少2个列名（X轴列和Y轴列）")
                sys.exit(1)

            x_col = args.line[0]
            y_cols = args.line[1:]

            print_section(f"生成折线图")
            print(f"X轴列: {x_col}")
            print(f"Y轴列: {', '.join(y_cols)}")

            fig = self.visualizer.line_chart(
                x_column=x_col,
                y_columns=y_cols,
                title=args.title,
                x_label=args.xlabel,
                y_label=args.ylabel,
                rotate_x=args.rotate_x,
                figsize=tuple(args.figsize)
            )
            self.visualizer.save_chart(fig, output_path)

        if args.freq_bar:
            for col in args.freq_bar:
                print_section(f"生成频次柱状图: {col}")

                col_output = output_path
                if len(args.freq_bar) > 1:
                    path_obj = Path(output_path)
                    col_output = str(path_obj.parent / f"{path_obj.stem}_{col}{path_obj.suffix}")

                fig = self.visualizer.frequency_bar_chart(
                    column=col,
                    title=args.title if args.title else f"{col} 频次分布",
                    top_n=args.freq_top if args.freq_top > 0 else None,
                    figsize=tuple(args.figsize)
                )
                self.visualizer.save_chart(fig, col_output)

        if args.heatmap:
            print_section("生成相关性热力图")

            fig = self.visualizer.correlation_heatmap(
                title=args.title if args.title else "相关性热力图",
                figsize=tuple(args.figsize)
            )
            self.visualizer.save_chart(fig, output_path)

    def _handle_export(self, args):
        """处理 export 命令"""
        self._read_file(args.file, args.encoding)

        output_path = args.output
        output_ext = Path(output_path).suffix.lower()

        if args.to_excel or output_ext in ['.xlsx', '.xls']:
            if not OPENPYXL_AVAILABLE:
                print("错误: openpyxl未安装，Excel导出功能不可用")
                print("请运行: pip install openpyxl")
                sys.exit(1)

            self.exporter = ExcelExporter()

            if args.with_analysis:
                print_section("执行数据分析")
                analysis_results = self.analyzer.full_analysis()

                print_section("导出Excel（含分析结果）")
                self.exporter.export_analysis_results(
                    data=self.data,
                    analysis_results=analysis_results,
                    file_path=output_path
                )
            else:
                print_section("导出Excel")
                self.exporter.export_data(
                    data=self.data,
                    file_path=output_path,
                    sheet_name="数据"
                )
        else:
            self._save_output(output_path)

    def _handle_full(self, args):
        """处理 full 命令"""
        self._read_file(args.file, args.encoding)

        print_section("原始数据信息")
        info = self.reader.get_basic_info()
        print(format_dict(info))

        print_section("缺失值检查")
        missing_info = self.cleaner.check_missing_values()
        print(format_dict(missing_info))

        print_section("重复值检查")
        duplicate_info = self.cleaner.check_duplicates()
        print(format_dict(duplicate_info))

        print_section(f"填充缺失值 (策略: {args.fill})")
        constant_value = args.constant_value
        if args.fill == "constant" and constant_value is None:
            print("错误: 使用constant策略时必须指定 --constant-value")
            sys.exit(1)

        strategy = FillStrategy(args.fill)
        self.data = self.cleaner.fill_missing_values(
            strategy=strategy,
            constant_value=constant_value,
            inplace=False
        )
        self.cleaner.set_data(self.data)
        self.analyzer.set_data(self.data)
        self.visualizer.set_data(self.data)

        stats = self.cleaner.get_clean_stats()
        print(format_dict(stats.get("缺失值填充", {})))

        if not args.no_remove_duplicates:
            print_section("删除重复数据")
            self.data = self.cleaner.remove_duplicates(inplace=False)
            self.cleaner.set_data(self.data)
            self.analyzer.set_data(self.data)
            self.visualizer.set_data(self.data)

            stats = self.cleaner.get_clean_stats()
            print(format_dict(stats.get("重复数据删除", {})))

        print_section("数据统计分析")
        full_analysis = self.analyzer.full_analysis()
        print(format_dict(full_analysis))

        if args.charts:
            if not MATPLOTLIB_AVAILABLE:
                print("\n警告: matplotlib未安装，跳过图表生成")
            else:
                print_section("生成可视化图表")

                categorical_cols = self.data.select_dtypes(include=['object', 'category']).columns.tolist()
                if categorical_cols:
                    for col in categorical_cols[:2]:
                        try:
                            fig = self.visualizer.frequency_bar_chart(
                                column=col,
                                title=f"{col} 频次分布"
                            )
                            self.visualizer.save_chart(fig, f"chart_{col}_freq.png")
                        except Exception as e:
                            print(f"生成 {col} 频次图失败: {e}")

                try:
                    fig = self.visualizer.correlation_heatmap(title="相关性热力图")
                    self.visualizer.save_chart(fig, "chart_correlation_heatmap.png")
                except Exception as e:
                    print(f"生成热力图失败: {e}")

        if args.output:
            self._save_output(args.output)
        else:
            print_section("提示")
            print("使用 --output 参数可保存处理后的数据")

    def _save_output(self, output_path: str):
        """保存处理后的数据"""
        if self.data is None:
            print("错误: 没有可保存的数据")
            return

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        output_ext = output_file.suffix.lower()

        print_section(f"输出文件")

        if output_ext in ['.xlsx', '.xls']:
            if not OPENPYXL_AVAILABLE:
                print("警告: openpyxl未安装，自动导出为CSV格式")
                csv_path = str(output_file.with_suffix('.csv'))
                self.data.to_csv(csv_path, index=False, encoding="utf-8-sig")
                print(f"数据已保存到: {csv_path}")
            else:
                self.exporter = ExcelExporter()
                self.exporter.export_data(
                    data=self.data,
                    file_path=output_path,
                    sheet_name="处理后数据"
                )
        else:
            self.data.to_csv(output_path, index=False, encoding="utf-8-sig")
            print(f"数据已保存到: {output_path}")

        print(f"输出数据形状: {self.data.shape[0]} 行 x {self.data.shape[1]} 列")

    def run(self, argv=None):
        """运行命令行接口"""
        if argv is None:
            argv = sys.argv[1:]

        if "--version" in argv or "-v" in argv:
            print_version()
            return

        try:
            args = self.parser.parse_args(argv)
        except SystemExit as e:
            sys.exit(e.code)
        except Exception as e:
            print(f"参数解析错误: {e}")
            sys.exit(2)

        if not args.command:
            self.parser.print_help()
            sys.exit(0)

        try:
            if args.command == "read":
                self._handle_read(args)
            elif args.command == "clean":
                self._handle_clean(args)
            elif args.command == "analyze":
                self._handle_analyze(args)
            elif args.command == "visualize":
                self._handle_visualize(args)
            elif args.command == "export":
                self._handle_export(args)
            elif args.command == "full":
                self._handle_full(args)

        except CSVFileNotFoundError as e:
            print("\n" + "=" * 70)
            print("错误: CSV文件未找到")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 检查文件路径是否正确")
            print("  2. 确认文件是否存在于指定路径")
            print("  3. 检查文件扩展名是否正确")
            print("=" * 70)
            sys.exit(1)

        except CSVEmptyFileError as e:
            print("\n" + "=" * 70)
            print("错误: CSV文件为空")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 检查文件内容是否为空")
            print("  2. 确认文件格式是否正确")
            print("=" * 70)
            sys.exit(1)

        except CSVParseError as e:
            print("\n" + "=" * 70)
            print("错误: CSV文件解析错误")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 检查CSV文件格式是否正确")
            print("  2. 检查分隔符是否正确")
            print("  3. 检查是否有特殊字符导致解析错误")
            print("=" * 70)
            sys.exit(1)

        except CSVEncodingError as e:
            print("\n" + "=" * 70)
            print("错误: CSV文件编码错误")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 尝试使用 --encoding gbk 参数")
            print("  2. 尝试使用 --encoding latin1 参数")
            print("  3. 尝试使用 --encoding utf-8-sig 参数")
            print("  4. 确认文件实际编码格式")
            print("=" * 70)
            sys.exit(1)

        except CSVPermissionError as e:
            print("\n" + "=" * 70)
            print("错误: CSV文件权限不足")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 检查文件是否被其他程序占用")
            print("  2. 确认您有读取权限")
            print("  3. 尝试以管理员身份运行")
            print("=" * 70)
            sys.exit(1)

        except CSVReadError as e:
            print("\n" + "=" * 70)
            print("错误: CSV文件读取错误")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("=" * 70)
            sys.exit(1)

        except FileNotFoundError as e:
            print("\n" + "=" * 70)
            print("错误: 文件未找到")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 检查文件路径是否正确")
            print("  2. 确认文件是否存在")
            print("  3. 检查文件权限")
            print("=" * 70)
            sys.exit(1)

        except PermissionError as e:
            print("\n" + "=" * 70)
            print("错误: 权限不足")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 检查文件是否被其他程序占用")
            print("  2. 确认您有读取/写入权限")
            print("  3. 尝试以管理员身份运行")
            print("=" * 70)
            sys.exit(1)

        except UnicodeDecodeError as e:
            print("\n" + "=" * 70)
            print("错误: 编码问题")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 尝试使用 --encoding gbk 参数")
            print("  2. 尝试使用 --encoding latin1 参数")
            print("  3. 尝试使用 --encoding utf-8-sig 参数")
            print("=" * 70)
            sys.exit(1)

        except ValueError as e:
            print("\n" + "=" * 70)
            print("错误: 数据问题")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("=" * 70)
            sys.exit(1)

        except TypeError as e:
            print("\n" + "=" * 70)
            print("错误: 数据类型问题")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("=" * 70)
            sys.exit(1)

        except ImportError as e:
            print("\n" + "=" * 70)
            print("错误: 依赖库缺失")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  运行: pip install matplotlib openpyxl")
            print("=" * 70)
            sys.exit(1)

        except MemoryError as e:
            print("\n" + "=" * 70)
            print("错误: 内存不足")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 尝试处理较小的数据文件")
            print("  2. 关闭其他占用内存的程序")
            print("  3. 增加系统虚拟内存")
            print("=" * 70)
            sys.exit(1)

        except OSError as e:
            print("\n" + "=" * 70)
            print("错误: 系统错误")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("\n建议:")
            print("  1. 检查磁盘空间是否充足")
            print("  2. 检查文件路径是否过长")
            print("  3. 检查文件名是否包含特殊字符")
            print("=" * 70)
            sys.exit(1)

        except RuntimeError as e:
            print("\n" + "=" * 70)
            print("错误: 运行时错误")
            print("=" * 70)
            print(f"详细信息: {e}")
            print("=" * 70)
            sys.exit(1)

        except Exception as e:
            print("\n" + "=" * 70)
            print("错误: 意外错误")
            print("=" * 70)
            print(f"错误类型: {type(e).__name__}")
            print(f"详细信息: {e}")
            print("\n调试信息:")
            import traceback
            traceback.print_exc()
            print("=" * 70)
            sys.exit(1)


def main():
    """入口函数"""
    cli = CLI()
    cli.run()


if __name__ == "__main__":
    main()
