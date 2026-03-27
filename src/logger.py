"""
日志模块 - 诊断推理链逆向重建与偏离检测系统

提供统一的日志管理、错误处理和优雅降级功能
"""

import logging
import os
import sys
import traceback
from pathlib import Path
from typing import Optional, Callable, Any, TypeVar, Union
from functools import wraps

# 全局日志器
_logger: Optional[logging.Logger] = None
_log_level: str = "INFO"


def get_logger() -> logging.Logger:
    """
    获取全局日志器实例

    Returns:
        logging.Logger: 日志器实例
    """
    global _logger
    if _logger is None:
        _logger = logging.getLogger("diagnostic_reasoning_chain")
        configure_logging()
    return _logger


def configure_logging(level: Optional[str] = None, log_file: Optional[str] = None) -> None:
    """
    配置日志格式和级别

    Args:
        level: 日志级别（DEBUG/INFO/WARNING/ERROR），默认从环境变量读取
        log_file: 日志文件路径（可选），默认输出到控制台
    """
    global _logger, _log_level

    if level is None:
        level = os.environ.get("LOG_LEVEL", "INFO")

    _log_level = level.upper()
    numeric_level = getattr(logging, _log_level, logging.INFO)

    # 创建日志器
    logger = logging.getLogger("diagnostic_reasoning_chain")
    logger.setLevel(numeric_level)

    # 清除现有处理器
    logger.handlers.clear()

    # 创建格式化器
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件处理器（如果指定）
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    _logger = logger


def set_log_level(level: str) -> None:
    """
    动态设置日志级别

    Args:
        level: 日志级别（DEBUG/INFO/WARNING/ERROR）
    """
    global _log_level
    _log_level = level.upper()
    numeric_level = getattr(logging, _log_level, logging.INFO)

    logger = get_logger()
    logger.setLevel(numeric_level)

    for handler in logger.handlers:
        handler.setLevel(numeric_level)


def log_debug(message: str, exc_info: bool = False) -> None:
    """
    记录DEBUG级别日志

    Args:
        message: 日志消息
        exc_info: 是否包含异常堆栈
    """
    logger = get_logger()
    if exc_info:
        logger.debug(message, exc_info=True)
    else:
        logger.debug(message)


def log_info(message: str, exc_info: bool = False) -> None:
    """
    记录INFO级别日志

    Args:
        message: 日志消息
        exc_info: 是否包含异常堆栈
    """
    logger = get_logger()
    if exc_info:
        logger.info(message, exc_info=True)
    else:
        logger.info(message)


def log_warning(message: str, exc_info: bool = False) -> None:
    """
    记录WARNING级别日志

    Args:
        message: 日志消息
        exc_info: 是否包含异常堆栈
    """
    logger = get_logger()
    if exc_info:
        logger.warning(message, exc_info=True)
    else:
        logger.warning(message)


def log_error(message: str, exc_info: bool = True) -> None:
    """
    记录ERROR级别日志

    Args:
        message: 日志消息
        exc_info: 是否包含异常堆栈（默认True）
    """
    logger = get_logger()
    if exc_info:
        logger.error(message, exc_info=True)
    else:
        logger.error(message)


def log_critical(message: str, exc_info: bool = True) -> None:
    """
    记录CRITICAL级别日志

    Args:
        message: 日志消息
        exc_info: 是否包含异常堆栈（默认True）
    """
    logger = get_logger()
    if exc_info:
        logger.critical(message, exc_info=True)
    else:
        logger.critical(message)


class GracefulDegradation:
    """
    优雅降级上下文管理器

    用于包装可能失败的操作，当失败时提供有用的提示而不是崩溃
    """

    def __init__(self, operation_name: str, fallback_value: Any = None,
                 critical: bool = False, verbose: bool = False):
        """
        初始化优雅降级上下文

        Args:
            operation_name: 操作名称（用于日志和提示）
            fallback_value: 失败时返回的默认值
            critical: 是否为关键操作（关键操作失败会抛出异常）
            verbose: 是否输出详细错误信息
        """
        self.operation_name = operation_name
        self.fallback_value = fallback_value
        self.critical = critical
        self.verbose = verbose
        self.error: Optional[Exception] = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.error = exc_val

            if self.verbose:
                log_error(
                    f"{self.operation_name}失败: {exc_val}",
                    exc_info=True
                )
            else:
                log_error(f"{self.operation_name}失败: {exc_val}", exc_info=False)

            if self.critical:
                # 关键操作，抛出异常
                return False

            # 非关键操作，输出降级提示
            self._print_degradation_hint()
            return True  # 抑制异常

        return True

    def _print_degradation_hint(self) -> None:
        """打印降级处理提示"""
        hints = {
            "病历解析": "提示：请检查病历格式是否正确，或尝试使用JSON格式输入",
            "LLM推理链提取": "提示：系统将使用简化规则进行推理链提取，结果可能不完整",
            "指南加载": "提示：请检查指南文件是否存在或格式是否正确",
            "偏离检测": "提示：部分偏离可能未被检测到，建议检查输入数据完整性",
            "报告生成": "提示：系统将尝试生成简化版报告",
            "LLM叙述生成": "提示：将使用内置叙述模板生成分析说明",
        }

        hint = hints.get(self.operation_name, "请检查输入数据或联系技术支持")
        log_info(f"[降级] {hint}")


T = TypeVar('T')


def safe_execute(func: Callable[..., T], default: T = None,
                 operation_name: str = "操作",
                 verbose: bool = False,
                 exc_info: bool = False) -> T:
    """
    安全执行函数，失败时返回默认值

    Args:
        func: 要执行的函数
        default: 执行失败时返回的默认值
        operation_name: 操作名称（用于日志）
        verbose: 是否输出详细错误信息
        exc_info: 是否记录异常堆栈

    Returns:
        T: 函数执行结果或默认值
    """
    try:
        return func()
    except Exception as e:
        if verbose:
            log_error(f"{operation_name}失败: {e}", exc_info=exc_info)
        else:
            log_error(f"{operation_name}失败: {e}", exc_info=False)
        return default


def with_graceful_degradation(operation_name: str = "操作",
                               fallback_value: Any = None,
                               critical: bool = False):
    """
    装饰器：为函数添加优雅降级功能

    Args:
        operation_name: 操作名称
        fallback_value: 失败时返回的默认值
        critical: 是否为关键操作

    Returns:
        装饰后的函数
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            with GracefulDegradation(
                operation_name=operation_name,
                fallback_value=fallback_value,
                critical=critical
            ):
                return func(*args, **kwargs)
        return wrapper
    return decorator


def handle_exception(e: Exception, context: str = "",
                     show_traceback: bool = True,
                     exit_on_critical: bool = True) -> None:
    """
    统一异常处理函数

    Args:
        e: 异常对象
        context: 异常上下文描述
        show_traceback: 是否显示完整堆栈跟踪
        exit_on_critical: 关键异常是否退出程序
    """
    error_type = type(e).__name__

    if context:
        error_msg = f"{context}时发生{error_type}: {e}"
    else:
        error_msg = f"发生{error_type}: {e}"

    if show_traceback:
        log_critical(error_msg, exc_info=True)
    else:
        log_critical(error_msg, exc_info=False)

    # 检查是否为关键异常
    critical_exceptions = (
        FileNotFoundError,
        PermissionError,
        ValueError,  # 输入验证错误
        KeyError,    # 配置缺失错误
    )

    if exit_on_critical and isinstance(e, critical_exceptions):
        log_critical("关键错误，程序即将退出")
        sys.exit(1)


def setup_verbose_logging(verbose: bool = True) -> None:
    """
    设置详细日志输出

    Args:
        verbose: 是否启用详细日志
    """
    if verbose:
        set_log_level("DEBUG")
        log_info("详细日志模式已启用")
    else:
        set_log_level(_log_level)  # 恢复到之前设置的级别


class OperationContext:
    """
    操作上下文管理器，用于追踪操作执行过程

    Usage:
        with OperationContext("加载病历") as ctx:
            ctx.log_info("开始解析")
            # ... 操作代码
            ctx.log_success("完成")
    """

    def __init__(self, operation_name: str, verbose: bool = False):
        """
        初始化操作上下文

        Args:
            operation_name: 操作名称
            verbose: 是否输出详细日志
        """
        self.operation_name = operation_name
        self.verbose = verbose
        self.success = False

    def __enter__(self):
        if self.verbose:
            log_info(f"[开始] {self.operation_name}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.success = True
            if self.verbose:
                log_info(f"[完成] {self.operation_name}")
        else:
            if self.verbose:
                log_error(f"[失败] {self.operation_name}: {exc_val}", exc_info=True)
            else:
                log_error(f"[失败] {self.operation_name}: {exc_val}", exc_info=False)
        return False  # 不抑制异常

    def log_debug(self, message: str) -> None:
        """记录调试日志"""
        if self.verbose:
            log_debug(f"[{self.operation_name}] {message}")

    def log_info(self, message: str) -> None:
        """记录信息日志"""
        log_info(f"[{self.operation_name}] {message}")

    def log_warning(self, message: str) -> None:
        """记录警告日志"""
        log_warning(f"[{self.operation_name}] {message}")

    def log_error(self, message: str, exc_info: bool = False) -> None:
        """记录错误日志"""
        log_error(f"[{self.operation_name}] {message}", exc_info=exc_info)

    def log_success(self, message: str = "成功") -> None:
        """记录成功日志"""
        log_info(f"[{self.operation_name}] {message}")

    def is_verbose(self) -> bool:
        """检查是否启用详细日志"""
        return self.verbose


def init_logger(verbose: bool = False, log_file: Optional[str] = None) -> None:
    """
    初始化日志系统（便捷函数）

    Args:
        verbose: 是否启用详细日志
        log_file: 日志文件路径（可选）
    """
    level = "DEBUG" if verbose else os.environ.get("LOG_LEVEL", "INFO")
    configure_logging(level=level, log_file=log_file)
    log_info("诊断推理链系统日志已初始化")


# 便捷的异常捕获装饰器
def catch_and_log(operation_name: str = "操作",
                  default_return: Any = None,
                  log_traceback: bool = True):
    """
    异常捕获装饰器

    Args:
        operation_name: 操作名称
        default_return: 默认返回值
        log_traceback: 是否记录堆栈跟踪

    Usage:
        @catch_and_log("加载病历", default_return=None)
        def load_clinical_record(path):
            ...
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs) -> T:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                log_error(
                    f"{operation_name}失败: {e}",
                    exc_info=log_traceback
                )
                return default_return
        return wrapper
    return decorator