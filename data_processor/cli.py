"""命令行接口模块"""

import argparse
import sys
import json
from pathlib import Path
from typing import Optional

from .csv_reader import CSVReader
from .data_cleaner import DataCleaner, FillStrategy
from .data_analyzer import DataAnalyzer


def print_separator():
    """打印分隔线"""
    print("=" * 60)


def print_section(title: str):
    """打印章节标题"""
    print(f"\n{title}")
    print_separator()


def format_dict(data: dict, indent: int = 2) -> str:
    """格式化字典输出"""
    return json.dumps(data, ensure_ascii=False, indent=indent)


class CLI:
    """命令行接口类"""

    def __init__(self):
        """初始化CLI"""
        self.parser = self._create_parser()
        self.reader: Optional[CSVReader] = None
        self.cleaner: Optional[DataCleaner] = None
        self.analyzer: Optional[DataAnalyzer] = None
        self.data = None

    def _create_parser(self) -> argparse.ArgumentParser:
        """创建命令行参数解析器"""
        parser = argparse.ArgumentParser(
            prog="data-processor",
            description="Python数据处理工具 - 支持CSV读取、缺失值填充、数据去重、统计分析",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
示例用法:
  python -m data_processor read --file data.csv --info
  python -m data_processor clean --file data.csv --fill mean --remove-duplicates
  python -m data_processor analyze --file data.csv --stats --correlation
  python -m data_processor full --file data.csv --output result.csv
            """
        )

        subparsers = parser.add_subparsers(
            dest="command",
            help="可用命令"
        )

        # read 子命令
        read_parser = subparsers.add_parser(
            "read",
            help="读取CSV文件并查看基本信息"
        )
        read_parser.add_argument(
            "--file", "-f",
            required=True,
            help="CSV文件路径"
        )
        read_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            help="文件编码 (默认: utf-8)"
        )
        read_parser.add_argument(
            "--info", "-i",
            action="store_true",
            help="显示基本信息"
        )
        read_parser.add_argument(
            "--preview", "-p",
            type=int,
            default=0,
            metavar="N",
            help="预览前N行数据"
        )

        # clean 子命令
        clean_parser = subparsers.add_parser(
            "clean",
            help="数据清理 - 缺失值填充和去重"
        )
        clean_parser.add_argument(
            "--file", "-f",
            required=True,
            help="CSV文件路径"
        )
        clean_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            help="文件编码 (默认: utf-8)"
        )
        clean_parser.add_argument(
            "--fill",
            choices=["mean", "median", "mode", "ffill", "bfill", "constant"],
            help="缺失值填充策略"
        )
        clean_parser.add_argument(
            "--constant-value",
            type=str,
            help="常数填充时的值"
        )
        clean_parser.add_argument(
            "--columns",
            nargs="+",
            help="指定要处理的列名 (空格分隔)"
        )
        clean_parser.add_argument(
            "--remove-duplicates", "-d",
            action="store_true",
            help="删除重复数据"
        )
        clean_parser.add_argument(
            "--check-missing", "-m",
            action="store_true",
            help="检查缺失值情况"
        )
        clean_parser.add_argument(
            "--check-duplicates", "-c",
            action="store_true",
            help="检查重复数据情况"
        )
        clean_parser.add_argument(
            "--output", "-o",
            help="输出文件路径"
        )

        # analyze 子命令
        analyze_parser = subparsers.add_parser(
            "analyze",
            help="数据统计分析"
        )
        analyze_parser.add_argument(
            "--file", "-f",
            required=True,
            help="CSV文件路径"
        )
        analyze_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            help="文件编码 (默认: utf-8)"
        )
        analyze_parser.add_argument(
            "--stats", "-s",
            action="store_true",
            help="基础统计分析"
        )
        analyze_parser.add_argument(
            "--correlation", "-r",
            action="store_true",
            help="相关性分析"
        )
        analyze_parser.add_argument(
            "--distribution", "-d",
            action="store_true",
            help="分布分析 (异常值检测)"
        )
        analyze_parser.add_argument(
            "--frequency", "-q",
            nargs="+",
            metavar="COLUMN",
            help="指定列的频次分析"
        )
        analyze_parser.add_argument(
            "--full",
            action="store_true",
            help="执行完整分析"
        )

        # full 子命令
        full_parser = subparsers.add_parser(
            "full",
            help="完整数据处理流程 (读取 + 清理 + 分析)"
        )
        full_parser.add_argument(
            "--file", "-f",
            required=True,
            help="CSV文件路径"
        )
        full_parser.add_argument(
            "--encoding", "-e",
            default="utf-8",
            help="文件编码 (默认: utf-8)"
        )
        full_parser.add_argument(
            "--fill",
            choices=["mean", "median", "mode", "ffill", "bfill", "constant"],
            default="mean",
            help="缺失值填充策略 (默认: mean)"
        )
        full_parser.add_argument(
            "--constant-value",
            type=str,
            help="常数填充时的值"
        )
        full_parser.add_argument(
            "--no-remove-duplicates",
            action="store_true",
            help="不删除重复数据 (默认删除)"
        )
        full_parser.add_argument(
            "--output", "-o",
            help="输出文件路径"
        )

        return parser

    def _read_file(self, file_path: str, encoding: str):
        """读取CSV文件"""
        print_section(f"读取文件: {file_path}")

        self.reader = CSVReader(encoding=encoding)
        self.data = self.reader.read(file_path)
        self.cleaner = DataCleaner(self.data)
        self.analyzer = DataAnalyzer(self.data)

        print("文件读取成功!")
        print(f"数据形状: {self.data.shape[0]} 行 x {self.data.shape[1]} 列")

    def _handle_read(self, args):
        """处理 read 命令"""
        self._read_file(args.file, args.encoding)

        if args.info:
            print_section("基本信息")
            info = self.reader.get_basic_info()
            print(format_dict(info))

        if args.preview > 0:
            print_section(f"数据预览 (前{args.preview}行)")
            preview = self.reader.preview(args.preview)
            print(preview.to_string())

    def _handle_clean(self, args):
        """处理 clean 命令"""
        self._read_file(args.file, args.encoding)

        # 检查缺失值
        if args.check_missing:
            print_section("缺失值检查")
            missing_info = self.cleaner.check_missing_values()
            print(format_dict(missing_info))

        # 检查重复值
        if args.check_duplicates:
            print_section("重复值检查")
            duplicate_info = self.cleaner.check_duplicates()
            print(format_dict(duplicate_info))

        # 填充缺失值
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

            stats = self.cleaner.get_clean_stats()
            print(format_dict(stats.get("缺失值填充", {})))

        # 删除重复值
        if args.remove_duplicates:
            print_section("删除重复数据")
            original_count = len(self.data)
            self.data = self.cleaner.remove_duplicates(inplace=False)
            self.cleaner.set_data(self.data)
            self.analyzer.set_data(self.data)

            stats = self.cleaner.get_clean_stats()
            print(format_dict(stats.get("重复数据删除", {})))

        # 输出处理后的数据
        if args.output:
            self._save_output(args.output)

    def _handle_analyze(self, args):
        """处理 analyze 命令"""
        self._read_file(args.file, args.encoding)

        # 基础统计
        if args.stats:
            print_section("基础统计分析")
            stats = self.analyzer.basic_statistics()
            print(format_dict(stats))

        # 相关性分析
        if args.correlation:
            print_section("相关性分析")
            corr = self.analyzer.correlation_analysis()
            print(format_dict(corr))

        # 分布分析
        if args.distribution:
            print_section("分布分析 (异常值检测)")
            dist = self.analyzer.distribution_analysis()
            print(format_dict(dist))

        # 频次分析
        if args.frequency:
            print_section(f"频次分析: {args.frequency}")
            freq = self.analyzer.frequency_analysis(columns=args.frequency)
            print(format_dict(freq))

        # 完整分析
        if args.full:
            print_section("完整数据分析")
            full = self.analyzer.full_analysis()
            print(format_dict(full))

    def _handle_full(self, args):
        """处理 full 命令"""
        self._read_file(args.file, args.encoding)

        # 显示原始数据信息
        print_section("原始数据信息")
        info = self.reader.get_basic_info()
        print(format_dict(info))

        # 检查缺失值
        print_section("缺失值检查")
        missing_info = self.cleaner.check_missing_values()
        print(format_dict(missing_info))

        # 检查重复值
        print_section("重复值检查")
        duplicate_info = self.cleaner.check_duplicates()
        print(format_dict(duplicate_info))

        # 填充缺失值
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

        stats = self.cleaner.get_clean_stats()
        print(format_dict(stats.get("缺失值填充", {})))

        # 删除重复值
        if not args.no_remove_duplicates:
            print_section("删除重复数据")
            self.data = self.cleaner.remove_duplicates(inplace=False)
            self.cleaner.set_data(self.data)
            self.analyzer.set_data(self.data)

            stats = self.cleaner.get_clean_stats()
            print(format_dict(stats.get("重复数据删除", {})))

        # 数据分析
        print_section("数据统计分析")
        full_analysis = self.analyzer.full_analysis()
        print(format_dict(full_analysis))

        # 输出处理后的数据
        if args.output:
            self._save_output(args.output)
        else:
            print_section("提示")
            print("使用 --output 参数可保存处理后的数据到CSV文件")

    def _save_output(self, output_path: str):
        """保存处理后的数据到CSV文件"""
        if self.data is None:
            print("错误: 没有可保存的数据")
            return

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        self.data.to_csv(output_path, index=False, encoding="utf-8-sig")
        print_section(f"输出文件")
        print(f"数据已保存到: {output_path}")
        print(f"输出数据形状: {self.data.shape[0]} 行 x {self.data.shape[1]} 列")

    def run(self, argv=None):
        """运行命令行接口"""
        if argv is None:
            argv = sys.argv[1:]

        args = self.parser.parse_args(argv)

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
            elif args.command == "full":
                self._handle_full(args)
        except FileNotFoundError as e:
            print(f"错误: {e}")
            sys.exit(1)
        except ValueError as e:
            print(f"错误: {e}")
            sys.exit(1)
        except Exception as e:
            print(f"意外错误: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)


def main():
    """入口函数"""
    cli = CLI()
    cli.run()


if __name__ == "__main__":
    main()
