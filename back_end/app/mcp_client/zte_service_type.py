"""
ZTE MCP 服务参数类型 — 仅保留认证相关类型。
链路位置：ZteServiceClient.login() → LoginPara
裁剪范围：仅 LoginPara + MethodName，不含 ICenter/Git/PID 类型。
"""
from pydantic import BaseModel
from enum import Enum


class MethodName(str, Enum):
    login = "login"


class LoginPara(BaseModel):
    user_id: str
    password: str
