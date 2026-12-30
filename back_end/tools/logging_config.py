import logging
import os
from logging.handlers import RotatingFileHandler
import gzip
import shutil
from pathlib import Path

# 全局配置状态
_logging_configured = False

# back_end/tools/logging_config.py → parents[2] = 仓库根（勿用 CWD 相对路径）
_REPO_ROOT = Path(__file__).resolve().parents[2]


def repo_workspace_log_dir() -> Path:
    """工程运行态日志目录：永远锚定仓库根/workspace/logs（D63-10）。"""
    return _REPO_ROOT / "workspace" / "logs"


def default_application_log_path() -> Path:
    return repo_workspace_log_dir() / "application.log"


def setup_logging(format: str = None, max_bytes: int = None, backup_count: int = None, force: bool = False):
    """
    Configure logging for the application with log rotation support.
    
    Args:
        format: Custom log format string
        max_bytes: Maximum size of log file before rotation (default: 50MB)
        backup_count: Number of backup log files to keep (default: 10)
        force: Force reconfiguration even if already configured (default: False)
    
    Reads LOG_LEVEL, LOG_FILE_PATH, LOG_MAX_BYTES, LOG_BACKUP_COUNT from environment.
    Defaults: INFO, <repo>/workspace/logs/application.log, 50MB, 10 files.
    Ensures log directory exists, and configures both rotating file and console handlers.
    """
    global _logging_configured
    
    # Check if already configured
    if _logging_configured and not force:
        print("Logging already configured, skipping setup. Use force=True to reconfigure.")
        return
    
    # 锚定仓库根，禁止 Path('workspace') 相对 CWD（leaf cwd=页/卡目录会污染业务盘）
    log_dir = repo_workspace_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)
    default_log_file = default_application_log_path()

    # Get log level and file path from environment
    log_level_str = os.environ.get("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_str, logging.INFO)
    log_file_path = Path(os.environ.get(
        "LOG_FILE_PATH", str(default_log_file)))

    # Get rotation settings from environment or use defaults
    max_bytes = max_bytes or int(os.environ.get("LOG_MAX_BYTES", 50 * 1024 * 1024))  # 50MB default
    backup_count = backup_count or int(os.environ.get("LOG_BACKUP_COUNT", 10))  # 10 files default

    # ensure log_file_path is within the project's logs directory to prevent path traversal
    log_dir_resolved = log_dir.resolve()
    resolved_path = log_file_path.resolve()
    if not str(resolved_path).startswith(str(log_dir_resolved) + os.sep):
        raise ValueError(
            f"LOG_FILE_PATH '{log_file_path}' is outside the trusted log directory '{log_dir_resolved}'"
        )
    # Ensure parent dirs exist for the log file
    resolved_path.parent.mkdir(parents=True, exist_ok=True)

    # Clear existing handlers to avoid duplicates
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Configure rotating file handler
    rotating_file_handler = RotatingFileHandler(
        resolved_path,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    
    # Configure console handler
    console_handler = logging.StreamHandler()
    
    # Set formatter
    formatter = logging.Formatter(
        format or "%(asctime)s - %(levelname)s - %(name)s - %(filename)s:%(lineno)d - %(message)s"
    )
    rotating_file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Set log level for handlers
    rotating_file_handler.setLevel(log_level)
    console_handler.setLevel(log_level)
    
    # Configure root logger
    root_logger.setLevel(log_level)
    root_logger.addHandler(rotating_file_handler)
    root_logger.addHandler(console_handler)

    # Mark as configured
    _logging_configured = True

    # Initial debug message to confirm configuration
    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured - Level: {log_level_str}, File: {resolved_path}")
    logger.info(f"Log rotation - Max size: {max_bytes // (1024*1024)}MB, Backup count: {backup_count}")
    
    # Log rotation info
    logger.debug(f"Log file will rotate when size exceeds {max_bytes // (1024*1024)}MB")
    logger.debug(f"Will keep up to {backup_count} backup log files")


def is_logging_configured():
    """
    Check if logging is already configured.
    
    Returns:
        bool: True if logging is configured, False otherwise
    """
    return _logging_configured


def reset_logging_config():
    """
    Reset logging configuration state, allowing setup_logging to be called again.
    """
    global _logging_configured
    _logging_configured = False
    
    # Clear existing handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    print("Logging configuration reset.")


def ensure_logging_configured():
    """
    Ensure logging is configured, setup if needed.
    Useful for debugging individual files.
    """
    if not _logging_configured:
        print("Setting up logging for debugging...")
        setup_logging()
    else:
        print("Logging already configured.")


def setup_debug_logging():
    """
    Setup logging specifically for debugging with console output only.
    """
    # 清除现有处理器
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # 只设置控制台处理器，便于调试
    console_handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    )
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.DEBUG)
    
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    
    print("Debug logging configured (console only)")


def get_logger(name: str = None, ensure_configured: bool = True):
    """
    Get a logger, ensuring logging is configured if needed.
    
    Args:
        name: Logger name (default: __name__)
        ensure_configured: Auto-setup logging if not configured (default: True)
    
    Returns:
        logging.Logger: Configured logger
    """
    if ensure_configured and not _logging_configured:
        print("Auto-setting up logging...")
        setup_logging()
    
    return logging.getLogger(name or __name__)


def compress_old_logs(log_file_path: str, backup_count: int = 10):
    """
    Compress old log files to save disk space.
    
    Args:
        log_file_path: Path to the main log file
        backup_count: Number of backup files to check
    """
    try:
        log_path = Path(log_file_path)
        log_dir = log_path.parent
        
        # Compress backup log files that aren't already compressed
        for i in range(1, backup_count + 1):
            backup_file = log_path.with_suffix(f'.{i}')
            compressed_file = log_path.with_suffix(f'.{i}.gz')
            
            if backup_file.exists() and not compressed_file.exists():
                with open(backup_file, 'rb') as f_in:
                    with gzip.open(compressed_file, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                
                # Remove uncompressed backup file
                backup_file.unlink()
                print(f"Compressed {backup_file} to {compressed_file}")
                
    except Exception as e:
        print(f"Error compressing old logs: {e}")


def cleanup_old_logs(log_file_path: str, backup_count: int = 10, max_age_days: int = 30):
    """
    Clean up old log files beyond the backup count and age limit.
    
    Args:
        log_file_path: Path to the main log file
        backup_count: Number of backup files to keep
        max_age_days: Maximum age of log files in days
    """
    try:
        import time
        from datetime import datetime, timedelta
        
        log_path = Path(log_file_path)
        log_dir = log_path.parent
        current_time = time.time()
        max_age_seconds = max_age_days * 24 * 3600
        
        # Get all backup files
        backup_files = []
        for i in range(1, backup_count + 1):
            backup_file = log_path.with_suffix(f'.{i}')
            compressed_file = log_path.with_suffix(f'.{i}.gz')
            
            if backup_file.exists():
                backup_files.append((backup_file, backup_file.stat().st_mtime))
            elif compressed_file.exists():
                backup_files.append((compressed_file, compressed_file.stat().st_mtime))
        
        # Sort by modification time (oldest first)
        backup_files.sort(key=lambda x: x[1])
        
        # Remove files beyond backup count
        if len(backup_files) > backup_count:
            for file_path, _ in backup_files[:-backup_count]:
                file_path.unlink()
                print(f"Removed old backup log: {file_path}")
        
        # Remove files beyond age limit
        for file_path, mtime in backup_files:
            if current_time - mtime > max_age_seconds:
                file_path.unlink()
                print(f"Removed expired log: {file_path} (age: {(current_time - mtime) // 86400} days)")
                
    except Exception as e:
        print(f"Error cleaning up old logs: {e}")


# Convenience function for quick setup with defaults
def setup_logging_simple():
    """
    Quick setup with default configuration.
    """
    return setup_logging()


if __name__ == "__main__":
    # Test the logging configuration
    setup_logging()
    logger = logging.getLogger(__name__)
    
    # Test log messages
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    
    # Test duplicate call prevention
    print("\nTesting duplicate call prevention...")
    setup_logging()  # This should be skipped
    
    # Test reset functionality
    print("\nTesting reset functionality...")
    reset_logging_config()
    setup_logging()  # This should work again
    
    # Test debug logging
    print("\nTesting debug logging...")
    reset_logging_config()
    setup_debug_logging()
    logger = logging.getLogger(__name__)
    logger.debug("Debug message to console only")
    
    print(f"\nLogging configuration test completed!")
    print(f"Log file: workspace/logs/application.log")
    print(f"Max size: 50MB, Backup count: 10")
    print(f"Use LOG_MAX_BYTES and LOG_BACKUP_COUNT environment variables to customize")
