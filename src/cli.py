"""
CLI入口 - 诊断推理链逆向重建与偏离检测系统

提供命令行界面，支持：
- 从文件或文本输入病历
- 与标准指南对比
- 生成偏离报告
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional, List

# 添加父目录到路径以便导入src模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import ClinicalRecord, ReasoningChain, GuidelinePath, AnalysisReport
from src.parser import parse_clinical_text
from src.llm_extractor import load_llm_provider, extract_reasoning_chain
from src.guideline import load_guideline, search_guideline, load_guidelines_from_directory
from src.comparator import compare_chain_to_guideline
from src.report_generator import (
    generate_structured_report,
    generate_text_report,
    format_report_as_markdown,
    export_report_json,
    save_report_to_file,
    generate_llm_narrative
)
from src.batch_processor import (
    aggregate_deviations,
    generate_department_report,
    find_common_deviations,
    rank_doctors_by_quality,
    export_department_report_json,
    export_department_report_markdown
)
from src.logger import (
    init_logger,
    log_info,
    log_error,
    log_warning,
    log_debug,
    setup_verbose_logging,
    GracefulDegradation,
    OperationContext,
    handle_exception
)


def parse_args() -> argparse.Namespace:
    """
    解析命令行参数

    Returns:
        argparse.Namespace: 解析后的参数
    """
    parser = argparse.ArgumentParser(
        prog="diagnostic-chain",
        description="诊断推理链逆向重建与偏离检测系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 从文件分析病历
  diagnostic-chain --input data/sample.json --guideline GL-001

  # 从文本分析病历
  diagnostic-chain --text "主诉：发热3天..." --guideline GL-001

  # 指定输出文件
  diagnostic-chain --input data/sample.json --output report.md

  # 指定LLM模型
  diagnostic-chain --input data/sample.json --model gpt-4

  # 批量处理
  diagnostic-chain --batch data/cases/
"""
    )

    # 输入模式：文件输入
    parser.add_argument(
        "-i", "--input",
        type=str,
        help="输入病历文件路径（JSON格式）"
    )

    # 输入模式：文本直接输入
    parser.add_argument(
        "-t", "--text",
        type=str,
        help="直接输入病历文本"
    )

    # 输入模式：批量处理
    parser.add_argument(
        "-b", "--batch",
        type=str,
        dest="batch",
        help="批量处理目录"
    )

    # 指南参数
    parser.add_argument(
        "-g", "--guideline",
        type=str,
        help="指南ID（如GL-001）或指南文件路径"
    )

    # 指南目录
    parser.add_argument(
        "--guideline-dir",
        type=str,
        default="data",
        help="指南文件目录（默认：data）"
    )

    # 输出参数
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=None,
        help="输出报告文件路径（默认：输出到stdout）"
    )

    # 输出格式
    parser.add_argument(
        "-f", "--format",
        type=str,
        choices=["text", "markdown", "json"],
        default="markdown",
        help="输出格式（默认：markdown）"
    )

    # LLM模型
    parser.add_argument(
        "-m", "--model",
        type=str,
        default=None,
        help="指定LLM模型（如gpt-4、claude-3-sonnet）"
    )

    # LLM提供商
    parser.add_argument(
        "-p", "--provider",
        type=str,
        choices=["openai", "anthropic", "dashscope", "zhipu", "mock"],
        default=None,
        help="指定LLM提供商"
    )

    # 跳过LLM分析（仅做规则对比）
    parser.add_argument(
        "--skip-llm",
        action="store_true",
        help="跳过LLM推理链提取，仅使用规则分析"
    )

    # 详细输出
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="显示详细输出"
    )

    # 静默模式
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="仅显示关键信息"
    )

    # 显示版本
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    return parser.parse_args()


def validate_inputs(args: argparse.Namespace) -> tuple[bool, Optional[str]]:
    """
    验证输入参数

    Args:
        args: 解析后的参数

    Returns:
        tuple[bool, Optional[str]]: (是否有效, 错误信息)
    """
    # 检查输入模式
    input_count = sum([
        bool(args.input),
        bool(args.text),
        bool(args.batch)
    ])

    if input_count == 0:
        return False, "请指定输入病历：使用 --input、--text 或 --batch"
    if input_count > 1:
        return False, "只能选择一种输入模式：--input、--text 或 --batch"

    # 验证文件输入
    if args.input:
        if not os.path.exists(args.input):
            return False, f"输入文件不存在：{args.input}"
        if not args.input.endswith('.json'):
            return False, "输入文件必须是JSON格式（.json）"

    # 验证批量处理目录
    if args.batch:
        if not os.path.exists(args.batch):
            return False, f"批量处理目录不存在：{args.batch}"
        if not os.path.isdir(args.batch):
            return False, f"批量处理路径不是目录：{args.batch}"

    # 验证指南
    if args.guideline:
        # 检查是否是文件路径（直接指定了文件）
        if os.path.exists(args.guideline) and os.path.isfile(args.guideline):
            pass  # 文件路径由load_guideline处理
        # 否则认为是指南ID，不在这里验证，find_guideline会处理搜索

    # 验证输出格式
    if args.output and not args.output.endswith(('.txt', '.md', '.json')):
        return False, "输出文件必须是 .txt、.md 或 .json 格式"

    return True, None


def load_input_file(file_path: str) -> ClinicalRecord:
    """
    从JSON文件加载病历记录

    Args:
        file_path: 文件路径

    Returns:
        ClinicalRecord: 病历记录
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 如果是字符串，尝试解析为JSON
    if isinstance(data, str):
        data = json.loads(data)

    return ClinicalRecord.from_dict(data)


def load_clinical_record_from_text(text: str) -> ClinicalRecord:
    """
    从文本加载病历记录

    Args:
        text: 病历文本

    Returns:
        ClinicalRecord: 病历记录
    """
    return parse_clinical_text(text)


def load_input_files_from_directory(directory: str) -> List[str]:
    """
    获取目录中的所有JSON文件

    Args:
        directory: 目录路径

    Returns:
        List[str]: JSON文件路径列表
    """
    json_files = []
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.json'):
                json_files.append(os.path.join(root, file))
    return sorted(json_files)


def find_guideline(guideline_id: str, guideline_dir: str = "data") -> Optional[GuidelinePath]:
    """
    根据ID或路径查找指南

    Args:
        guideline_id: 指南ID或文件路径
        guideline_dir: 指南目录

    Returns:
        Optional[GuidelinePath]: 找到的指南，未找到返回None
    """
    # 直接是文件路径
    if os.path.exists(guideline_id) and os.path.isfile(guideline_id):
        return load_guideline(guideline_id)

    # 在目录中查找
    possible_paths = [
        os.path.join(guideline_dir, f"{guideline_id}.json"),
        os.path.join(guideline_dir, f"{guideline_id}.yaml"),
        os.path.join(guideline_dir, guideline_id),
    ]

    for path in possible_paths:
        if os.path.exists(path):
            return load_guideline(path)

    # 尝试作为ID搜索 - 先加载目录中的所有指南
    guidelines = _load_all_guidelines(guideline_dir)

    # 首先按guideline_id搜索
    for guideline in guidelines:
        if guideline.guideline_id.lower() == guideline_id.lower():
            return guideline

    # 然后按疾病名称/编码搜索
    result = search_guideline(guideline_id, guidelines)
    if result:
        return result

    return None


def _load_all_guidelines(directory: str) -> List[GuidelinePath]:
    """
    从目录加载所有指南，处理各种格式

    Args:
        directory: 指南目录

    Returns:
        List[GuidelinePath]: 指南列表
    """
    from src.guideline import load_guideline
    guidelines = []
    directory_path = Path(directory)

    if not directory_path.exists():
        return guidelines

    for file_path in directory_path.glob('*.json'):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 处理 {"guidelines": [...]} 格式
            if isinstance(data, dict) and 'guidelines' in data:
                for guideline_data in data['guidelines']:
                    try:
                        from src.guideline import parse_guideline_text
                        guideline = parse_guideline_text(guideline_data)
                        guidelines.append(guideline)
                    except Exception:
                        continue
            # 处理单个指南格式
            else:
                try:
                    guideline = load_guideline(file_path)
                    guidelines.append(guideline)
                except Exception:
                    continue
        except Exception:
            continue

    for file_path in directory_path.glob('*.yaml'):
        try:
            guideline = load_guideline(file_path)
            guidelines.append(guideline)
        except Exception:
            continue

    for file_path in directory_path.glob('*.yml'):
        try:
            guideline = load_guideline(file_path)
            guidelines.append(guideline)
        except Exception:
            continue

    return guidelines


def save_report(report: AnalysisReport, output_path: str, format: str = "markdown") -> None:
    """
    保存报告到文件

    Args:
        report: 分析报告
        output_path: 输出文件路径
        format: 输出格式
    """
    # 根据文件扩展名确定格式
    if output_path.endswith('.json'):
        format = 'json'
    elif output_path.endswith('.txt'):
        format = 'text'
    else:
        format = 'markdown'

    save_report_to_file(report, output_path, format)


def process_single_case(
    input_path: str,
    guideline_id: Optional[str],
    guideline_dir: str,
    skip_llm: bool = False,
    verbose: bool = False
) -> Optional[AnalysisReport]:
    """
    处理单个病历

    Args:
        input_path: 输入文件路径
        guideline_id: 指南ID
        guideline_dir: 指南目录
        skip_llm: 是否跳过LLM
        verbose: 详细输出

    Returns:
        Optional[AnalysisReport]: 分析报告
    """
    if verbose:
        print(f"正在处理病历文件：{input_path}")

    # 加载病历
    clinical_record = load_input_file(input_path)

    # 加载指南
    guideline = None
    if guideline_id:
        guideline = find_guideline(guideline_id, guideline_dir)
        if not guideline:
            print(f"警告：未找到指南 {guideline_id}，将使用规则分析")
    else:
        # 自动根据诊断搜索指南
        if clinical_record.diagnosis:
            guidelines = load_guidelines_from_directory(guideline_dir)
            for diag in clinical_record.diagnosis:
                guideline = search_guideline(diag, guidelines)
                if guideline:
                    if verbose:
                        print(f"自动匹配到指南：{guideline.disease_name}")
                    break

    # 提取推理链
    reasoning_chain = None
    if skip_llm:
        # 使用mock模式
        from src.llm_extractor import generate_mock_response
        mock_response = generate_mock_response("")
        reasoning_chain = load_clinical_record_from_text(input_path)
        # 从文件加载推理链
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if 'reasoning_chain' in data:
            from src.models import ReasoningChain
            reasoning_chain = ReasoningChain.from_dict(data['reasoning_chain'])
    else:
        provider = load_llm_provider()
        if verbose:
            print(f"使用 LLM 提供商：{provider.get('type', 'unknown')}")
        reasoning_chain = extract_reasoning_chain(clinical_record, provider)

    if not reasoning_chain:
        print("错误：无法提取推理链")
        return None

    # 对比指南
    deviations = []
    if guideline:
        deviations = compare_chain_to_guideline(reasoning_chain, guideline)
        if verbose:
            print(f"发现 {len(deviations)} 处偏离")

    # 生成报告
    llm_narrative = None
    if not skip_llm and deviations:
        try:
            llm_narrative = generate_llm_narrative(reasoning_chain, deviations)
        except Exception as e:
            if verbose:
                print(f"LLM叙述生成失败：{e}")

    report = generate_structured_report(
        chain=reasoning_chain,
        guideline=guideline,
        deviations=deviations,
        clinical_record=clinical_record,
        llm_narrative=llm_narrative
    )

    return report


def process_batch_cases(
    batch_dir: str,
    guideline_id: Optional[str],
    guideline_dir: str,
    skip_llm: bool = False,
    verbose: bool = False
) -> List[AnalysisReport]:
    """
    批量处理病历

    Args:
        batch_dir: 批量处理目录
        guideline_id: 指南ID
        guideline_dir: 指南目录
        skip_llm: 是否跳过LLM
        verbose: 详细输出

    Returns:
        List[AnalysisReport]: 分析报告列表
    """
    json_files = load_input_files_from_directory(batch_dir)

    if not json_files:
        log_warning(f"目录 {batch_dir} 中没有找到JSON文件")
        return []

    log_info(f"找到 {len(json_files)} 个病历文件")

    reports = []
    for file_path in json_files:
        try:
            with OperationContext(f"处理病历 {Path(file_path).name}", verbose=verbose):
                report = process_single_case(
                    file_path, guideline_id, guideline_dir, skip_llm, verbose
                )
                if report:
                    reports.append(report)
        except Exception as e:
            log_error(f"处理文件 {file_path} 时出错", exc_info=True)
            if verbose:
                log_debug(f"异常详情: {type(e).__name__}: {e}")
            continue

    log_info(f"批量处理完成: 成功 {len(reports)}/{len(json_files)} 个病历")
    return reports


def main() -> int:
    """
    CLI主入口函数

    Returns:
        int: 退出码（0表示成功，非0表示失败）
    """
    args = parse_args()

    # 初始化日志系统
    init_logger(verbose=args.verbose)

    # 验证输入
    is_valid, error_msg = validate_inputs(args)
    if not is_valid:
        log_error(f"输入验证失败: {error_msg}")
        print(f"错误：{error_msg}", file=sys.stderr)
        return 1

    log_info("诊断推理链逆向重建与偏离检测系统启动")
    if args.verbose:
        log_info(f"命令行参数: {vars(args)}")

    # 设置环境变量
    if args.model:
        os.environ["LLM_MODEL"] = args.model
        log_debug(f"设置LLM模型: {args.model}")

    # 处理批量模式
    if args.batch:
        log_info(f"批量处理模式: {args.batch}")
        log_debug(f"指南目录: {args.guideline_dir}, 指南ID: {args.guideline}")

        reports = process_batch_cases(
            args.batch,
            args.guideline,
            args.guideline_dir,
            args.skip_llm,
            args.verbose
        )

        if not reports:
            log_warning("没有成功处理的病历")
            return 1

        # 生成汇总报告
        log_info(f"成功处理 {len(reports)} 个病历")

        # 汇总偏离信息
        aggregated = aggregate_deviations(reports)

        # 生成科室级报告
        department_report = generate_department_report(aggregated)

        # 如果指定了输出文件，保存汇总
        if args.output:
            # 保存每个单独报告
            for i, report in enumerate(reports):
                base, ext = os.path.splitext(args.output)
                output_path = f"{base}_{i+1}{ext}"
                save_report(report, output_path, args.format)

            # 保存科室汇总报告
            base, ext = os.path.splitext(args.output)
            if ext == ".json":
                dept_output = f"{base}_department_report.json"
                with open(dept_output, "w", encoding="utf-8") as f:
                    f.write(export_department_report_json(department_report))
            else:
                dept_output = f"{base}_department_report.md"
                with open(dept_output, "w", encoding="utf-8") as f:
                    f.write(export_department_report_markdown(department_report))

            log_info(f"单独报告已保存: {args.output}")
            log_info(f"科室汇总报告已保存: {dept_output}")
        else:
            # 输出到stdout - 显示科室汇总报告
            print("\n" + "=" * 60)
            print("科室诊断推理质量汇总报告")
            print("=" * 60)
            print(f"\n{department_report['summary']}\n")
            print("【统计数据】")
            stats = department_report["statistics"]
            print(f"  分析病历数: {stats['total_cases']}")
            print(f"  偏离总数: {stats['total_deviations']}")
            print(f"  平均偏离评分: {stats['avg_deviation_score']}")
            print(f"  合格率: {stats['qualification_rate']}%")
            print(f"  严重偏离数: {stats['severe_count']}")
            print()

            if department_report["conclusions"]:
                print("【结论】")
                for c in department_report["conclusions"]:
                    print(f"  - {c}")
                print()

            if department_report["recommendations"]:
                print("【改进建议】")
                for i, r in enumerate(department_report["recommendations"], 1):
                    print(f"  {i}. {r}")
                print()

            # 显示常见偏离排行
            if aggregated["most_common_deviations"]:
                print("【常见偏离排行】")
                for i, item in enumerate(aggregated["most_common_deviations"][:5], 1):
                    print(f"  {i}. {item['deviation_type']} @ {item['location']} ({item['count']}次)")
                print()

            print("=" * 60)
            print("\n如需查看完整报告，请指定 --output 参数")

        return 0

    # 处理单个病历
    clinical_record = None
    with OperationContext("加载病历", verbose=args.verbose) as ctx:
        if args.input:
            clinical_record = load_input_file(args.input)
        elif args.text:
            clinical_record = load_clinical_record_from_text(args.text)

        if not clinical_record:
            log_error("无法加载病历记录")
            print("错误：无法加载病历记录", file=sys.stderr)
            return 1

        ctx.log_success(f"病历加载成功: {clinical_record.patient_id}")

    log_info(f"患者ID: {clinical_record.patient_id}")
    log_debug(f"主诉: {clinical_record.chief_complaint[:50]}...")

    # 加载指南
    guideline = None
    with OperationContext("加载指南", verbose=args.verbose) as ctx:
        if args.guideline:
            guideline = find_guideline(args.guideline, args.guideline_dir)
            if guideline:
                ctx.log_success(f"指南加载成功: {guideline.disease_name}")
                log_info(f"加载指南: {guideline.disease_name}")
            else:
                log_warning(f"未找到指南 {args.guideline}，将使用规则分析")

    # 提取推理链
    reasoning_chain = None
    with OperationContext("提取推理链", verbose=args.verbose) as ctx:
        if args.skip_llm:
            # 尝试从输入JSON中加载已有的推理链
            if args.input:
                with open(args.input, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if 'reasoning_chain' in data:
                    reasoning_chain = ReasoningChain.from_dict(data['reasoning_chain'])

            if not reasoning_chain:
                log_error("--skip-llm 模式需要输入文件包含 reasoning_chain")
                print("错误：--skip-llm 模式需要输入文件包含 reasoning_chain", file=sys.stderr)
                return 1

            ctx.log_info("使用 skip-llm 模式，从文件加载已有推理链")
        else:
            provider = load_llm_provider()
            log_info(f"使用 LLM 提供商: {provider.get('type', 'unknown')}")

            reasoning_chain = extract_reasoning_chain(clinical_record)
            if not reasoning_chain:
                log_error("无法提取推理链")
                print("错误：无法提取推理链", file=sys.stderr)
                return 1

            ctx.log_success(f"推理链提取成功，包含 {len(reasoning_chain.nodes)} 个节点")

    log_info(f"推理链包含 {len(reasoning_chain.nodes)} 个节点")

    # 对比指南
    deviations = []
    with OperationContext("偏离检测", verbose=args.verbose) as ctx:
        if guideline:
            deviations = compare_chain_to_guideline(reasoning_chain, guideline)
            ctx.log_success(f"发现 {len(deviations)} 处偏离")
            log_info(f"发现 {len(deviations)} 处偏离")
        else:
            ctx.log_info("未指定指南，跳过偏离检测")
            log_info("未指定指南，跳过偏离检测")

    # 生成报告
    llm_narrative = None
    with OperationContext("生成报告", verbose=args.verbose) as ctx:
        if not args.skip_llm and deviations:
            try:
                llm_narrative = generate_llm_narrative(reasoning_chain, deviations)
                ctx.log_success("LLM叙述生成成功")
            except Exception as e:
                ctx.log_warning(f"LLM叙述生成失败: {e}")

        report = generate_structured_report(
            chain=reasoning_chain,
            guideline=guideline,
            deviations=deviations,
            clinical_record=clinical_record,
            llm_narrative=llm_narrative
        )
        ctx.log_success("报告生成成功")

    # 输出报告
    with OperationContext("保存报告", verbose=args.verbose) as ctx:
        if args.output:
            save_report(report, args.output, args.format)
            ctx.log_success(f"报告已保存: {args.output}")
            log_info(f"报告已保存到: {args.output}")
        else:
            if args.format == "json":
                print(export_report_json(report))
            elif args.format == "text":
                if guideline:
                    print(generate_text_report(reasoning_chain, guideline, deviations))
                else:
                    print("错误：text格式需要指定指南", file=sys.stderr)
                    return 1
            else:  # markdown
                if guideline:
                    print(format_report_as_markdown(
                        reasoning_chain,
                        guideline,
                        deviations,
                        clinical_record,
                        llm_narrative
                    ))
                else:
                    print("错误：markdown格式需要指定指南", file=sys.stderr)
                    return 1

    log_info("诊断推理链逆向重建与偏离检测系统执行完成")
    return 0


if __name__ == "__main__":
    sys.exit(main())