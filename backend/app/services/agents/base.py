"""Agent 抽象基类"""  # 模块文档字符串：Agent 抽象基类
from abc import ABC, abstractmethod  # 从 abc 模块导入抽象基类和抽象方法装饰器
from collections.abc import Generator  # 从 collections.abc 导入 Generator 类型
from dataclasses import dataclass, field  # 从 dataclasses 导入数据类装饰器和字段函数
from typing import Any  # 从 typing 导入 Any 类型

import requests  # 导入 HTTP 请求库
from app.config import settings  # 从应用配置模块导入全局设置
from app.logger import get_logger

logger = get_logger(__name__)


@dataclass  # 使用 dataclass 装饰器自动生成 __init__ 等方法
class AgentResult:  # 定义 Agent 返回结果数据类
    """Agent 返回结果"""  # Agent 返回结果类文档字符串
    agent_name: str  # Agent 名称字段
    success: bool  # 执行是否成功字段
    data: dict = field(default_factory=dict)  # 返回数据字典，默认为空字典
    error: str = ""  # 错误信息字段，默认为空字符串
    latency_ms: float = 0.0  # 延迟毫秒数字段，默认为 0.0


class BaseAgent(ABC):  # 定义 Agent 抽象基类，继承自 ABC
    """Agent 抽象基类"""  # Agent 抽象基类文档字符串

    def __init__(self, name: str, system_prompt: str, model: str | None = None):  # 构造函数：接收名称、系统提示词、可选模型
        self.name = name  # 保存 Agent 名称
        self.system_prompt = system_prompt  # 保存系统提示词
        self.model = model or settings.LLM_MODEL  # 设置模型，优先使用传入参数，否则使用全局配置

    @abstractmethod  # 抽象方法装饰器，子类必须实现
    def run(self, **kwargs) -> AgentResult:  # 定义抽象运行方法，接收任意关键字参数，返回 AgentResult
        """执行 Agent 任务"""  # 执行 Agent 任务文档字符串
        ...  # 占位符，不实现具体逻辑

    def call_llm(self, user_message: str, temperature: float = 0.3,  # 调用 LLM 方法：接收用户消息、温度参数
                 max_tokens: int = 800, response_format: str | None = None,  # 最大 token 数、响应格式参数
                 history: list[dict] | None = None) -> str:  # 对话历史参数，返回字符串
        """  # 开始多行文档字符串
        调用 LLM（支持对话历史注入）  # 主标题：调用 LLM

        Args:  # 参数说明区块
            user_message: 当前用户消息  # 用户消息参数说明
            history: 对话历史 [{"role": "user", "content": "..."}, ...]  # 对话历史参数格式说明
        """  # 结束文档字符串
        if not settings.DASHSCOPE_API_KEY:  # 检查 API 密钥是否已配置
            return ""  # 未配置则返回空字符串

        messages = [{"role": "system", "content": self.system_prompt}]  # 初始化消息列表，首先加入系统提示词
        if history:  # 如果提供了对话历史
            messages.extend(history[-20:])  # 最多注入 20 条历史消息
        messages.append({"role": "user", "content": user_message})  # 添加当前用户消息到列表末尾

        payload: dict[str, Any] = {  # 构建 API 请求载荷字典
            "model": self.model,  # 指定使用的模型
            "messages": messages,  # 传入消息列表
            "temperature": temperature,  # 设置采样温度
            "max_tokens": max_tokens,  # 设置最大生成 token 数
        }
        if response_format == "json_object":  # 如果需要 JSON 格式输出
            payload["response_format"] = {"type": "json_object"}  # 设置响应格式为 JSON 对象

        logger.info("call_llm", model=self.model, message_length=len(user_message), max_tokens=max_tokens)
        try:  # 开始异常捕获
            resp = requests.post(  # 发送 POST 请求
                f"{settings.LLM_API_BASE}/chat/completions",  # API 端点地址
                headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},  # 设置认证头
                json=payload,  # 传入 JSON 载荷
                timeout=30,  # 设置 30 秒超时
            )
            return resp.json()["choices"][0]["message"]["content"]  # 解析响应，提取 LLM 返回的文本内容
        except Exception as e:  # 捕获所有异常
            logger.error("call_llm failed", error=str(e))
            return f"LLM_ERROR: {e}"  # 返回包含错误信息的字符串

    def call_llm_stream(self, user_message: str, temperature: float = 0.3,  # 流式调用 LLM 方法：接收用户消息、温度参数
                        max_tokens: int = 800,  # 最大 token 数参数
                        history: list[dict] | None = None) -> Generator[str, None, None]:  # 对话历史参数，返回字符串生成器
        """  # 开始多行文档字符串
        流式调用 LLM，逐 token 返回  # 主标题：流式调用

        用法:  # 用法说明
            for chunk in agent.call_llm_stream("你好"):  # 示例用法
                yield chunk  # 每次返回一段增量文本
        """  # 结束文档字符串
        if not settings.DASHSCOPE_API_KEY:  # 检查 API 密钥是否已配置
            yield ""  # 返回空字符串（生成器必须用 yield）
            return  # 提前返回

        messages = [{"role": "system", "content": self.system_prompt}]  # 初始化消息列表，加入系统提示词
        if history:  # 如果提供了对话历史
            messages.extend(history[-20:])  # 最多注入 20 条历史消息
        messages.append({"role": "user", "content": user_message})  # 添加当前用户消息

        logger.info("call_llm_stream", model=self.model, message_length=len(user_message), max_tokens=max_tokens)
        try:  # 开始异常捕获
            resp = requests.post(  # 发送 POST 请求
                f"{settings.LLM_API_BASE}/chat/completions",  # API 端点地址
                headers={"Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}"},  # 设置认证头
                json={  # 传入 JSON 载荷
                    "model": self.model,  # 指定模型
                    "messages": messages,  # 传入消息列表
                    "temperature": temperature,  # 设置采样温度
                    "max_tokens": max_tokens,  # 设置最大 token 数
                    "stream": True,  # 启用流式输出
                },
                stream=True,  # 设置 requests 库的流式模式
                timeout=60,  # 设置 60 秒超时
            )
            for line in resp.iter_lines():  # 逐行迭代响应内容
                if line and line.startswith(b"data: "):  # 检查行是否以 "data: " 开头
                    data_str = line[6:].decode("utf-8", errors="ignore")  # 去除 "data: " 前缀并解码
                    if data_str == "[DONE]":  # 检查是否为流结束标记
                        break  # 流结束，退出循环
                    import json  # 在循环内导入 json（延迟导入）
                    try:  # 开始 JSON 解析异常捕获
                        delta = json.loads(data_str).get("choices", [{}])[0].get("delta", {})  # 解析 SSE 数据，提取 delta 增量
                        content = delta.get("content", "")  # 从 delta 中提取内容
                        if content:  # 如果有内容
                            yield content  # 生成增量内容
                    except json.JSONDecodeError:  # 捕获 JSON 解析错误
                        continue  # 跳过异常行，继续处理下一行
        except Exception as e:  # 捕获请求异常
            logger.error("call_llm_stream failed", error=str(e))
            yield f"[STREAM_ERROR: {e}]"  # 返回流错误信息

    def ok(self, data: dict, latency_ms: float = 0) -> AgentResult:  # 便捷方法：创建成功结果
        return AgentResult(agent_name=self.name, success=True, data=data, latency_ms=latency_ms)  # 返回成功状态的 AgentResult

    def fail(self, error: str) -> AgentResult:  # 便捷方法：创建失败结果
        return AgentResult(agent_name=self.name, success=False, error=error)  # 返回失败状态的 AgentResult
