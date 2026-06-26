"""模式定义模块 - 通用响应模型，包括统一 API 响应和分页响应"""
from typing import Any, Generic, TypeVar  # 导入类型标注工具：Any（任意类型）、Generic（泛型基类）、TypeVar（类型变量）

from pydantic import BaseModel  # 从 Pydantic 导入 BaseModel 作为所有数据模型的基类

T = TypeVar("T")  # 定义一个泛型类型变量 T，用于表示任意数据类型


class ApiResponse(BaseModel):
    """统一 API 响应模型，用于标准化所有接口的返回格式"""
    code: int = 200  # HTTP 状态码，默认为 200 表示请求成功
    message: str = "success"  # 响应提示信息，默认为 "success"（成功）
    data: Any = None  # 响应携带的数据负载，可以是任意类型，默认为 None（无数据）

    @classmethod
    def ok(cls, data: Any = None, message: str = "success") -> "ApiResponse":
        """构建一个表示操作成功的标准 API 响应对象"""
        return cls(code=200, message=message, data=data)  # 返回 code=200 的成功响应实例

    @classmethod
    def error(cls, code: int = 400, message: str = "error") -> "ApiResponse":
        """构建一个表示操作失败的标准 API 响应对象"""
        return cls(code=code, message=message, data=None)  # 返回指定错误码的失败响应实例，不携带数据


class PaginatedResponse(BaseModel):
    """分页响应模型，用于返回带分页信息的列表数据"""
    items: list[Any]  # 当前页的数据项列表，列表中元素为任意类型
    total: int  # 符合条件的总记录数，用于前端计算总页数
    page: int  # 当前的页码编号，从 1 开始计数
    page_size: int  # 每页展示的记录数量，即分页大小
