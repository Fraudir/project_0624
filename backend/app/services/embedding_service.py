# 向量嵌入服务模块文档字符串：说明使用DashScope text-embedding-v4模型进行向量化
"""向量嵌入服务 — 使用 DashScope text-embedding-v4"""

# 导入os模块，用于文件和目录操作
import os
# 导入chromadb库，用于向量数据库的存储和查询
import chromadb
# 从chromadb.config模块导入Settings类（别名为ChromaSettings以避免命名冲突）
from chromadb.config import Settings as ChromaSettings
# 从chromadb.utils模块导入embedding_functions，用于创建嵌入函数
from chromadb.utils import embedding_functions

# 从应用配置模块导入全局设置对象
from app.config import settings

from app.logger import get_logger

logger = get_logger(__name__)

# 初始化全局嵌入函数变量为None（单例模式，延迟初始化）
# Embedding 函数：通过 DashScope OpenAI 兼容接口
_embedding_function = None
# 初始化全局ChromaDB客户端变量为None（单例模式，延迟初始化）
_chroma_client = None


# 定义获取嵌入函数的工厂函数（单例模式）
def get_embedding_function():
    # 函数文档字符串：说明获取Embedding函数单例的功能
    """获取 Embedding 函数（单例）"""
    # 声明使用全局嵌入函数变量
    global _embedding_function
    # 如果嵌入函数尚未初始化
    if _embedding_function is None:
        # 创建OpenAI兼容的嵌入函数实例，配置API密钥、基础地址和模型名称
        _embedding_function = embedding_functions.OpenAIEmbeddingFunction(
            # 设置DashScope API密钥
            api_key=settings.DASHSCOPE_API_KEY,
            # 设置LLM API基础地址（DashScope兼容OpenAI接口）
            api_base=settings.LLM_API_BASE,
            # 设置嵌入模型名称
            model_name=settings.EMBEDDING_MODEL,
        )
    # 返回嵌入函数实例
    return _embedding_function


# 定义获取ChromaDB客户端的工厂函数（单例模式，懒加载）
def get_chroma_client() -> chromadb.PersistentClient:
    # 函数文档字符串：说明获取ChromaDB持久化客户端的单例功能
    """获取 ChromaDB 客户端（单例，懒加载）"""
    # 声明使用全局ChromaDB客户端变量
    global _chroma_client
    # 如果客户端尚未初始化
    if _chroma_client is None:
        # 从配置中获取ChromaDB持久化目录路径
        persist_dir = settings.CHROMADB_PERSIST_DIR
        # 创建持久化目录（如果不存在则递归创建）
        os.makedirs(persist_dir, exist_ok=True)
        # 创建ChromaDB持久化客户端实例
        _chroma_client = chromadb.PersistentClient(
            # 设置数据持久化路径
            path=persist_dir,
            # 配置ChromaDB设置参数
            settings=ChromaSettings(
                # 禁用匿名遥测数据上报
                anonymized_telemetry=False,
                # 允许重置数据库
                allow_reset=True,
            ),
        )
    # 返回ChromaDB客户端实例
    return _chroma_client


# 定义获取或创建向量集合的函数
def get_or_create_collection(name: str):
    # 函数文档字符串：说明获取或创建使用DashScope嵌入的向量集合
    """获取或创建向量集合（使用 DashScope embedding）"""
    # 获取ChromaDB客户端实例
    client = get_chroma_client()
    # 获取嵌入函数实例
    ef = get_embedding_function()
    # 尝试获取已存在的集合
    try:
        # 按名称获取集合并绑定嵌入函数
        collection = client.get_collection(name, embedding_function=ef)
    # 如果集合不存在，捕获异常并创建新集合
    except Exception:
        logger.warning("获取集合失败，尝试创建新集合", collection_name=name)
        # 创建新的向量集合
        collection = client.create_collection(
            # 集合名称
            name=name,
            # 绑定嵌入函数
            embedding_function=ef,
            # 设置集合元数据：使用余弦相似度作为距离度量
            metadata={"hnsw:space": "cosine"},
        )
    # 返回集合实例
    return collection


# 定义产品信息转文本的函数，将产品字典转换为可向量化的文本
def product_to_text(product: dict) -> str:
    # 函数文档字符串：说明将产品信息转为可向量化文本的功能
    """将产品信息转为可向量化的文本"""
    # 收集产品各项属性的文本列表
    parts = [
        # 产品名称
        product.get("name", ""),
        # 产品类型
        product.get("type", ""),
        # 产品分类
        product.get("category", ""),
        # 发行机构
        product.get("issuer", ""),
        # 产品描述
        product.get("description", ""),
        # 基金经理姓名
        product.get("manager_name", ""),
    ]
    # 如果产品包含标签信息
    if product.get("tags"):
        # 将标签统一转换为列表格式（兼容list和其他可迭代类型）
        tags = product["tags"] if isinstance(product["tags"], list) else list(product["tags"])
        # 将标签追加到文本片段列表
        parts.extend(tags)
    # 将所有非空片段用空格连接并返回
    return " ".join(str(p) for p in parts if p)


# 定义更新基金向量索引的函数
def upsert_fund_embedding(fund_id: int, fund_data: dict) -> str:
    # 函数文档字符串：说明更新基金产品向量索引的功能
    """更新基金产品的向量索引"""
    # 获取或创建基金产品的向量集合
    collection = get_or_create_collection("fund_products")
    # 将基金数据字典转换为可向量化的文本
    text = product_to_text(fund_data)
    # 构造向量索引的唯一ID（fund_前缀 + 基金ID）
    embedding_id = f"fund_{fund_id}"

    # 执行向量索引的upsert操作（存在则更新，不存在则插入）
    collection.upsert(
        # 设置文档ID列表
        ids=[embedding_id],
        # 设置待向量化的文档文本列表
        documents=[text],
        # 设置元数据列表，包含类型、产品ID、代码和名称
        metadatas=[{
            # 元数据类型标记为fund
            "type": "fund",
            # 产品ID（转为字符串存储）
            "product_id": str(fund_id),
            # 基金代码
            "code": fund_data.get("code", ""),
            # 基金名称
            "name": fund_data.get("name", ""),
        }],
    )
    # 返回向量索引的唯一ID
    return embedding_id


# 定义更新理财产品向量索引的函数
def upsert_product_embedding(product_id: int, product_data: dict) -> str:
    # 函数文档字符串：说明更新理财产品向量索引的功能
    """更新理财产品的向量索引"""
    # 获取或创建理财产品的向量集合
    collection = get_or_create_collection("wealth_products")
    # 将产品数据字典转换为可向量化的文本
    text = product_to_text(product_data)
    # 构造向量索引的唯一ID（product_前缀 + 产品ID）
    embedding_id = f"product_{product_id}"

    # 执行向量索引的upsert操作
    collection.upsert(
        # 设置文档ID列表
        ids=[embedding_id],
        # 设置待向量化的文档文本列表
        documents=[text],
        # 设置元数据列表
        metadatas=[{
            # 元数据类型标记为wealth_product
            "type": "wealth_product",
            # 产品ID（转为字符串存储）
            "product_id": str(product_id),
            # 产品代码
            "code": product_data.get("code", ""),
            # 产品名称
            "name": product_data.get("name", ""),
        }],
    )
    # 返回向量索引的唯一ID
    return embedding_id


# 定义删除向量索引的函数
def delete_embedding(collection_name: str, embedding_id: str):
    # 函数文档字符串：说明删除指定向量索引的功能
    """删除向量索引"""
    # 尝试执行删除操作
    try:
        # 获取或创建指定名称的向量集合
        collection = get_or_create_collection(collection_name)
        # 从集合中删除指定ID的向量索引
        collection.delete(ids=[embedding_id])
    # 捕获删除过程中可能发生的任何异常
    except Exception:
        logger.warning("删除向量索引失败", collection_name=collection_name, embedding_id=embedding_id)
        # 索引可能已不存在，忽略异常


# 定义语义搜索基金产品的函数
def search_funds(query: str, top_k: int = 5) -> list[dict]:
    # 函数文档字符串：说明语义搜索基金产品的功能
    """语义搜索基金产品"""
    # 获取或创建基金产品的向量集合
    collection = get_or_create_collection("fund_products")
    # 执行向量相似度查询，返回top_k个结果（不超过集合中的文档总数）
    results = collection.query(query_texts=[query], n_results=min(top_k, collection.count()))
    # 如果查询结果为空或没有返回任何文档ID
    if not results or not results["ids"] or not results["ids"][0]:
        # 返回空列表
        return []
    # 初始化输出结果列表
    out = []
    # 遍历查询返回的每个文档ID及其索引
    for i, doc_id in enumerate(results["ids"][0]):
        # 将搜索结果格式化为字典并追加到输出列表
        out.append({
            # 从文档ID中提取数字部分的基金ID（去除fund_前缀）
            "id": int(doc_id.replace("fund_", "")),
            # 向量距离分数（距离越小越相似），如果存在distances字段则取对应值
            "score": float(results["distances"][0][i]) if results.get("distances") else None,
            # 从元数据中提取产品名称，如果存在metadatas字段则取对应值
            "name": results["metadatas"][0][i].get("name", "") if results.get("metadatas") else "",
        })
    # 返回搜索结果列表
    return out


# 定义语义搜索理财产品的函数
def search_products(query: str, top_k: int = 5) -> list[dict]:
    # 函数文档字符串：说明语义搜索理财产品的功能
    """语义搜索理财产品"""
    # 获取或创建理财产品的向量集合
    collection = get_or_create_collection("wealth_products")
    # 执行向量相似度查询
    results = collection.query(query_texts=[query], n_results=min(top_k, collection.count()))
    # 如果查询结果为空或没有返回任何文档ID
    if not results or not results["ids"] or not results["ids"][0]:
        # 返回空列表
        return []
    # 初始化输出结果列表
    out = []
    # 遍历查询返回的每个文档ID及其索引
    for i, doc_id in enumerate(results["ids"][0]):
        # 将搜索结果格式化为字典并追加到输出列表
        out.append({
            # 从文档ID中提取数字部分的产品ID（去除product_前缀）
            "id": int(doc_id.replace("product_", "")),
            # 向量距离分数
            "score": float(results["distances"][0][i]) if results.get("distances") else None,
            # 从元数据中提取产品名称
            "name": results["metadatas"][0][i].get("name", "") if results.get("metadatas") else "",
        })
    # 返回搜索结果列表
    return out


# 定义联合搜索函数，同时搜索基金和理财产品
def search_all(query: str, top_k: int = 5) -> dict:
    # 函数文档字符串：说明联合搜索基金和理财产品的功能
    """联合搜索基金和理财产品"""
    # 返回包含基金和理财产品搜索结果的字典
    return {
        # 调用基金语义搜索并获取结果
        "funds": search_funds(query, top_k),
        # 调用理财产品语义搜索并获取结果
        "products": search_products(query, top_k),
    }
