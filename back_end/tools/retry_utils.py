import asyncio
import logging
from typing import Callable, Any, Optional
from functools import wraps

logger = logging.getLogger(__name__)

class NetworkRetryMixin:
    """网络重试混入类 - 全面的错误类型覆盖"""
    
    @staticmethod
    async def with_network_retry(
        func: Callable,
        *args,
        max_retries: int = -1,
        base_delay: float = 2.0,
        error_context: str = "操作",
        **kwargs
    ) -> Any:
        attempt = 0
        
        while True:
            try:
                return await func(*args, **kwargs)
                
            except Exception as e:
                error_str = str(e)
                error_type = type(e).__name__
                
                # 1. OpenAI特定错误（可重试）
                openai_retryable_errors = [
                    "InternalServerError",      # 500错误
                    "APITimeoutError",          # 超时
                    "APIConnectionError",       # 连接错误
                    "RateLimitError",           # 速率限制
                    "ServiceUnavailableError",  # 服务不可用
                ]
                
                # 2. HTTP状态码错误（可重试）
                http_retryable_errors = [
                    "500", "502", "503", "504",  # 5xx服务器错误
                    "429",                       # 速率限制
                    "408",                       # 请求超时
                    "Internal Server Error",
                    "Bad Gateway", 
                    "Service Unavailable",
                    "Gateway Timeout",
                    "Too Many Requests",
                    "Request Timeout",
                ]
                
                # 3. 网络连接错误（可重试）
                network_errors = [
                    "ConnectionError",
                    "ConnectTimeout", 
                    "ReadTimeout",
                    "WriteTimeout",
                    "TimeoutError",
                    "RemoteProtocolError",
                    "RequestError",
                    "ConnectError", 
                    "ReadError",
                    "WriteError",
                    "peer closed connection",
                    "Connection reset",
                    "Connection refused", 
                    "Connection aborted",
                    "Connection timed out",
                    "timeout",
                    "Timeout",
                ]
                
                # 4. SSL/TLS错误（可重试）
                ssl_errors = [
                    "SSLError",
                    "CertificateError", 
                    "ssl.SSLError",
                    "SSL handshake failed",
                ]
                
                # 检查是否是可重试的错误
                should_retry = (
                    error_type in openai_retryable_errors or
                    any(err in error_str for err in openai_retryable_errors) or
                    any(err in error_str for err in http_retryable_errors) or
                    any(err in error_str for err in network_errors) or
                    any(err in error_str for err in ssl_errors)
                )
                
                if should_retry:
                    attempt += 1
                    
                    # 根据错误类型调整等待时间
                    if "RateLimitError" in error_str or "429" in error_str:
                        # 速率限制：固定等待时间
                        wait_time = 60
                        error_category = "速率限制"
                    elif any(err in error_str for err in ["500", "502", "503", "504", "InternalServerError"]):
                        # 服务器错误：较长等待
                        wait_time = min(base_delay * (2 ** min(attempt-1, 6)), 120)
                        error_category = "服务器错误"
                    else:
                        # 网络错误：标准等待
                        wait_time = min(base_delay * (1.5 ** min(attempt-1, 8)), 60)
                        error_category = "网络错误"
                    
                    logger.warning(
                        f"{error_category}({error_type})，第{attempt}次重试，等待{wait_time:.1f}秒... "
                        f"{error_context}: {error_str[:150]}"
                    )
                    
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    # 不可重试的错误（认证、权限、请求格式等）
                    logger.error(f"{error_context}发生不可重试错误({error_type}): {error_str}")
                    raise e

def network_retry(max_retries: int = -1, base_delay: float = 2.0, error_context: str = "操作"):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            return await NetworkRetryMixin.with_network_retry(
                func, *args,
                max_retries=max_retries,
                base_delay=base_delay, 
                error_context=error_context,
                **kwargs
            )
        return wrapper
    return decorator 