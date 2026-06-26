# 对话记忆模块文档字符串：描述轻量级会话历史管理功能
"""对话记忆模块 — 轻量级会话历史管理"""

# 定义最大保留对话轮数常量（每轮包含用户和助手各一条消息）
MAX_HISTORY = 10       # 每个用户最多保留 10 轮对话
# 定义上下文最大字符数常量（粗略估算：1 token ≈ 2 字符）
MAX_CONTEXT_TOKENS = 2000  # 上下文最大字符数（估算 1 token ≈ 2 字符）


# 定义对话记忆类，提供内存级别的会话存储和管理
class ConversationMemory:
    # 类文档字符串：说明内存级存储的特性及生产环境可替换方案
    """内存级会话存储（重启清空，生产环境可换 Redis）"""

    # 构造函数：初始化会话存储字典
    def __init__(self):
        # 初始化内部存储字典，键为用户ID（int），值为消息列表（list[dict]）
        self._store: dict[int, list[dict]] = {}

    # 定义添加消息方法，向指定用户的会话历史中追加一条消息
    def add(self, user_id: int, role: str, content: str):
        # 方法文档字符串：说明添加一条消息到会话历史的功能
        """添加一条消息"""
        # 如果用户ID尚未在存储字典中，初始化为空列表
        if user_id not in self._store:
            # 为该用户创建空的消息列表
            self._store[user_id] = []
        # 将消息字典（包含角色和内容）追加到该用户的消息列表末尾
        self._store[user_id].append({"role": role, "content": content})
        # 检查消息数量是否超过最大保留轮数（每轮user+assistant共2条）
        # 超过 MAX_HISTORY 轮（每轮 user+assistant 共 2 条）
        if len(self._store[user_id]) > MAX_HISTORY * 2:
            # 截断消息列表，只保留最近的MAX_HISTORY轮对话
            self._store[user_id] = self._store[user_id][-(MAX_HISTORY * 2):]

    # 定义获取格式化对话上下文的方法
    def get_context(self, user_id: int, max_chars: int = MAX_CONTEXT_TOKENS) -> str:
        # 方法文档字符串：说明获取格式化的对话历史，并按最大字符数裁剪
        """获取格式化的对话历史上下文，裁剪到 max_chars"""
        # 从存储字典中获取该用户的消息历史，不存在则返回空列表
        history = self._store.get(user_id, [])
        # 如果历史消息为空
        if not history:
            # 返回空字符串
            return ""

        # 初始化格式化行列表和字符计数变量
        lines = []
        # 初始化已使用字符总数计数器
        total = 0
        # 从最新往旧取消息，构建反转顺序的上下文
        # 从最新往旧取，反序
        for msg in reversed(history):
            # 将消息角色转换为中文标签：用户或助手
            role = "用户" if msg["role"] == "user" else "助手"
            # 格式化单条消息为"角色: 内容"格式
            line = f"{role}: {msg['content']}"
            # 检查添加当前行后是否超过最大字符限制
            if total + len(line) > max_chars:
                # 在列表开头插入省略提示信息
                lines.insert(0, f"(更早的对话已省略，共 {len(history)} 轮)")
                # 达到字符限制，停止继续添加历史消息
                break
            # 将当前行插入到列表开头（保持时间顺序）
            lines.insert(0, line)
            # 累加当前行的字符数
            total += len(line)

        # 用换行符连接所有行并返回格式化的上下文字符串
        return "\n".join(lines)

    # 定义获取原始消息列表的方法（用于LLM messages格式）
    def get_raw(self, user_id: int) -> list[dict]:
        # 方法文档字符串：说明获取原始消息列表供LLM API直接使用
        """获取原始消息列表（用于 LLM messages 格式）"""
        # 返回指定用户的消息列表，不存在则返回空列表
        return self._store.get(user_id, [])

    # 定义清空用户会话的方法
    def clear(self, user_id: int):
        # 方法文档字符串：说明清空指定用户的会话历史
        """清空某用户会话"""
        # 从存储字典中移除指定用户的会话记录（不存在则静默忽略）
        self._store.pop(user_id, None)


# 创建全局单例实例，供整个应用共享使用
# 全局单例
memory = ConversationMemory()
