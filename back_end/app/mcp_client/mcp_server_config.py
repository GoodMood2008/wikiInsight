"""
MCP 服务配置 — 从 YAML 读取 ZTE 认证 MCP 服务地址。
链路位置：AuthService._get_mcp_config() → MCPConfig.from_yaml()
裁剪范围：仅 zte_service_mcp_server_ip，不含 code_operation 配置。
"""
import os
import yaml
from pydantic import BaseModel


class MCPConfig(BaseModel):
    zte_service_mcp_server_ip: str = '127.0.0.1'

    @classmethod
    def from_yaml(cls) -> 'MCPConfig':
        """从 config/mcp_config.yaml 读取配置，读取失败则返回默认值。"""
        file_path = os.path.join('config', 'mcp_config.yaml')
        try:
            with open(file_path, 'r') as file:
                mcp_config = yaml.safe_load(file)
                if mcp_config is None or 'mcp_config' not in mcp_config:
                    return cls()
                return cls(**mcp_config['mcp_config'])
        except FileNotFoundError:
            return cls()
        except Exception:
            return cls()
