"""智能投顾 API — 多 Agent 架构 + 流式 + 记忆"""  # 模块文档字符串：本模块提供智能投顾API，支持多Agent并行处理、流式输出和对话记忆
from fastapi import APIRouter, Depends, HTTPException, Query  # 从FastAPI导入路由、依赖注入、HTTP异常和查询参数
from fastapi.responses import StreamingResponse  # 从FastAPI导入流式响应类，用于SSE推送
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理

from app.database import get_db  # 导入数据库会话获取函数
from app.models.risk_profile import RiskProfile  # 导入风险测评档案ORM模型
from app.models.advice_record import AdviceRecord  # 导入投顾建议记录ORM模型
from app.models.portfolio import Portfolio  # 导入用户持仓ORM模型
from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.schemas.risk_profile import RiskAssessmentRequest  # 导入风险测评请求Pydantic模型
from app.middleware.auth_middleware import get_current_user  # 从认证中间件导入获取当前登录用户的依赖
from app.services.risk_service import calculate_score, get_risk_level, get_questions  # 导入风险测评服务：计算分数、获取风险等级、获取测评题目
from app.services.agents.orchestrator import Orchestrator  # 导入多Agent协调器Orchestrator

router = APIRouter(prefix="/advisor", tags=["智能投顾"])  # 创建APIRouter实例，设置路由前缀为/advisor，标签为智能投顾

# 全局单例  # 注释：创建全局唯一的Orchestrator实例
_orchestrator = Orchestrator()  # 实例化Orchestrator协调器对象


@router.get("/risk-questions", response_model=ApiResponse)  # 风险测评题目GET路由：/advisor/risk-questions，返回ApiResponse格式
def list_risk_questions():  # 获取风险测评题目列表视图函数
    """获取风险测评题目"""  # 函数文档字符串：获取风险测评题目
    return ApiResponse.ok(data=get_questions())  # 调用get_questions服务函数，返回风险测评题目列表


@router.post("/risk-assessment", response_model=ApiResponse)  # 提交风险测评POST路由：/advisor/risk-assessment，返回ApiResponse格式
def submit_risk_assessment(  # 提交风险测评视图函数
    req: RiskAssessmentRequest,  # 接收RiskAssessmentRequest请求体，包含用户的答案列表
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """提交风险测评"""  # 函数文档字符串：提交风险测评
    answers = [a.model_dump() for a in req.answers]  # 将请求中的答案对象列表转换为字典列表
    score = calculate_score(answers)  # 调用calculate_score函数计算风险测评总分
    result = get_risk_level(score)  # 根据总分获取对应的风险等级和描述

    # 保存或更新风险档案  # 注释：将测评结果保存或更新到用户的风险档案中
    profile = db.query(RiskProfile).filter(RiskProfile.user_id == current_user.id).first()  # 查询当前用户是否已有风险测评档案
    if profile:  # 如果用户已有风险档案
        profile.risk_level = result["risk_level"]  # 更新风险等级字段
        profile.score = score  # 更新测评总分
        profile.answers = answers  # 更新答案列表
    else:  # 如果用户还没有风险档案
        profile = RiskProfile(  # 创建新的风险测评档案ORM实例
            user_id=current_user.id,  # 关联当前用户ID
            risk_level=result["risk_level"],  # 设置风险等级
            score=score,  # 设置测评总分
            answers=answers,  # 设置答案列表
        )
        db.add(profile)  # 将新档案添加到数据库会话
    db.commit()  # 提交事务，保存到数据库

    return ApiResponse.ok(data=result, message="测评完成")  # 返回测评结果数据


@router.get("/risk-profile", response_model=ApiResponse)  # 获取风险测评档案GET路由：/advisor/risk-profile，返回ApiResponse格式
def get_risk_profile(  # 获取风险测评档案视图函数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """获取当前用户的风险测评档案"""  # 函数文档字符串：获取当前用户的风险测评档案
    profile = db.query(RiskProfile).filter(RiskProfile.user_id == current_user.id).first()  # 查询当前用户的风险测评档案
    if not profile:  # 如果用户还没有风险档案
        return ApiResponse.ok(data=None, message="尚未测评")  # 返回空数据，提示尚未测评
    return ApiResponse.ok(data={  # 返回风险档案数据
        "risk_level": profile.risk_level.value if profile.risk_level else None,  # 风险等级枚举值，如果为空则返回None
        "score": profile.score,  # 测评总分
        "answers": profile.answers,  # 答案列表
        "tested_at": profile.tested_at.isoformat() if profile.tested_at else None,  # 测评时间ISO格式字符串，如果为空则返回None
    })


@router.post("/recommend", response_model=ApiResponse)  # 智能推荐POST路由：/advisor/recommend，返回ApiResponse格式
def get_recommendation(  # 智能产品推荐视图函数
    body: dict,  # 接收请求体字典
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """  # 函数文档字符串开始
    智能产品推荐（多Agent并行）  # 函数功能说明：多Agent并行进行智能产品推荐
    Body: { "query": "用户需求", "investment_amount": 100000, ... }  # 请求体示例
    """  # 函数文档字符串结束
    profile = db.query(RiskProfile).filter(RiskProfile.user_id == current_user.id).first()  # 查询当前用户的风险测评档案
    risk_level = profile.risk_level.value if profile else None  # 获取用户的风险等级，如果无档案则为None

    result = _orchestrator.run(  # 调用Orchestrator协调器的run方法，执行多Agent并行任务
        user_query=body.get("query", ""),  # 用户查询需求，从请求体中获取
        user_id=current_user.id,  # 当前用户ID
        risk_level=risk_level,  # 用户风险等级
        investment_amount=body.get("investment_amount"),  # 投资金额，从请求体中获取
        investment_horizon=body.get("investment_horizon"),  # 投资期限，从请求体中获取
        investment_goal=body.get("investment_goal"),  # 投资目标，从请求体中获取
    )

    _save_record(db, current_user.id, risk_level, body.get("query", ""), result)  # 将投顾建议保存到数据库记录
    return ApiResponse.ok(data=result)  # 返回推荐结果数据


@router.post("/chat", response_model=ApiResponse)  # 投顾对话POST路由：/advisor/chat，返回ApiResponse格式
def advisor_chat(  # 投顾对话视图函数
    body: dict,  # 接收请求体字典
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """  # 函数文档字符串开始
    投顾对话（多Agent并行 + 对话记忆）  # 函数功能说明：多Agent并行投顾对话，支持对话记忆
    Body: { "message": "用户消息" }  # 请求体示例
    """  # 函数文档字符串结束
    profile = db.query(RiskProfile).filter(RiskProfile.user_id == current_user.id).first()  # 查询当前用户的风险测评档案
    risk_level = profile.risk_level.value if profile else None  # 获取用户的风险等级，如果无档案则为None

    result = _orchestrator.run(  # 调用Orchestrator协调器的run方法，执行投顾对话的多Agent任务
        user_query=body.get("message", ""),  # 用户消息文本，从请求体中获取
        user_id=current_user.id,  # 当前用户ID
        risk_level=risk_level,  # 用户风险等级
    )

    _save_record(db, current_user.id, risk_level, body.get("message", ""), result)  # 将对话记录保存到数据库

    # 提取前端需要的字段  # 注释：从协调器返回结果中提取前端展示所需的数据字段
    portfolio_data = result.get("results", {}).get("PortfolioAgent", {})  # 获取PortfolioAgent（投资组合推荐代理）的结果
    retrieval_data = result.get("results", {}).get("RetrievalAgent", {})  # 获取RetrievalAgent（检索代理）的结果

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "reply": result.get("final_reply", ""),  # 协调器生成的最终回复文本
        "recommendations": portfolio_data.get("holdings", []),  # 推荐的持仓列表
        "search_info": {  # 搜索信息字典
            "search_method": retrieval_data.get("search_method", ""),  # 搜索方法（如语义搜索/关键词搜索）
            "refused": retrieval_data.get("refused", False),  # 是否拒绝回答该问题
            "top_score": retrieval_data.get("top_score", 0),  # 最高匹配分数
        },
        "agents_called": result.get("agents_called", []),  # 本次对话调用的Agent列表
        "intent": result.get("intent", ""),  # 识别出的用户意图
        "total_latency_ms": result.get("total_latency_ms", 0),  # 总耗时（毫秒）
    })


@router.post("/portfolio-check", response_model=ApiResponse)  # 持仓诊断POST路由：/advisor/portfolio-check，返回ApiResponse格式
def portfolio_check(  # 持仓诊断视图函数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """持仓诊断（DiagnosisAgent）"""  # 函数文档字符串：调用DiagnosisAgent进行持仓诊断分析
    profile = db.query(RiskProfile).filter(RiskProfile.user_id == current_user.id).first()  # 查询当前用户的风险测评档案
    risk_level = profile.risk_level.value if profile else "balanced"  # 获取风险等级，如果无档案则默认为balanced（平衡型）

    holdings = db.query(Portfolio).filter(Portfolio.user_id == current_user.id).all()  # 查询当前用户的所有持仓记录
    if not holdings:  # 如果用户没有任何持仓记录
        return ApiResponse.ok(data={"message": "暂无持仓记录"}, message="无持仓数据")  # 返回空持仓提示

    holdings_data = [  # 构建持仓数据列表，用于传递给诊断Agent
        {  # 单条持仓数据字典
            "product_code": h.product_code, "product_name": h.product_name,  # 产品代码和产品名称
            "product_type": h.product_type.value if hasattr(h.product_type, 'value') else str(h.product_type),  # 产品类型枚举值或字符串
            "hold_amount": float(h.hold_amount or 0),  # 持仓金额，转为浮点数
            "market_value": float(h.market_value or h.hold_amount or 0),  # 市值，优先用市值字段，否则用持仓金额
        }
        for h in holdings  # 遍历每个持仓记录
    ]

    result = _orchestrator.run(  # 调用Orchestrator协调器执行持仓诊断任务
        user_query="诊断我的持仓",  # 固定用户查询意图：诊断持仓
        user_id=current_user.id,  # 当前用户ID
        risk_level=risk_level,  # 用户风险等级
        holdings=holdings_data,  # 传入持仓数据列表
    )

    diag_data = result.get("results", {}).get("DiagnosisAgent", {})  # 获取DiagnosisAgent（诊断代理）的结果数据
    return ApiResponse.ok(data={  # 返回持仓诊断结果
        "total_value": sum(h["market_value"] for h in holdings_data),  # 计算持仓总市值
        "holdings_count": len(holdings),  # 持仓产品数量
        "risk_level": risk_level,  # 用户风险等级
        "diagnosis": diag_data,  # 诊断代理的完整分析结果
        "final_reply": result.get("final_reply", ""),  # 协调器生成的最终诊断回复
        "agents_called": result.get("agents_called", []),  # 本次诊断调用的Agent列表
    })


def _save_record(db: Session, user_id: int, risk_level: str | None,  # 保存投顾记录的函数：接收数据库会话、用户ID、风险等级
                 user_query: str, result: dict):  # 用户查询文本和协调器返回的结果字典
    """保存投顾记录到数据库"""  # 函数文档字符串：将投顾对话记录持久化到数据库
    record = AdviceRecord(  # 创建AdviceRecord ORM实例
        user_id=user_id,  # 关联用户ID
        risk_level=risk_level,  # 记录当时的风险等级
        user_query=user_query,  # 用户查询文本
        agent_analysis=result.get("final_reply", ""),  # 提取最终回复作为Agent分析结果
        recommended_products=result.get("results", {}).get("PortfolioAgent", {}).get("holdings"),  # 提取推荐产品列表
    )
    db.add(record)  # 将投顾记录添加到数据库会话
    db.commit()  # 提交事务，保存到数据库


@router.get("/history", response_model=ApiResponse)  # 投顾历史GET路由：/advisor/history，返回ApiResponse格式
def advisor_history(  # 投顾历史记录列表视图函数
    page: int = Query(1, ge=1),  # 页码查询参数，默认值为1，最小值为1
    page_size: int = Query(10, ge=1, le=50),  # 每页条数查询参数，默认值为10，最小为1，最大为50
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """投顾历史记录"""  # 函数文档字符串：分页获取当前用户的投顾历史记录
    q = db.query(AdviceRecord).filter(AdviceRecord.user_id == current_user.id)  # 创建Query对象，筛选当前用户的投顾记录
    total = q.count()  # 统计总记录数
    items = q.order_by(AdviceRecord.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()  # 按创建时间降序排序并分页查询

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "items": [  # 投顾记录列表
            {  # 单条记录字典
                "id": r.id,  # 记录ID
                "user_query": r.user_query,  # 用户查询文本
                "agent_analysis": r.agent_analysis[:300] if r.agent_analysis else None,  # Agent分析结果（截取前300字符展示摘要）
                "risk_level": r.risk_level,  # 风险等级
                "created_at": r.created_at.isoformat() if r.created_at else None,  # 创建时间ISO格式字符串
            }
            for r in items  # 遍历每条投顾记录
        ],
        "total": total,  # 总记录数
        "page": page,  # 当前页码
        "page_size": page_size,  # 每页条数
    })


@router.post("/stream")  # 流式投顾对话POST路由：/advisor/stream，返回SSE事件流
def advisor_stream(  # 流式投顾对话视图函数
    body: dict,  # 接收请求体字典
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """  # 函数文档字符串开始
    流式投顾对话（SSE）  # 函数功能说明：通过Server-Sent Events实现流式投顾对话

    Body: { "message": "用户消息", "investment_amount": 100000, ... }  # 请求体示例格式

    返回 SSE 事件流:  # SSE事件流格式说明
      data: {"type":"meta", "agents":[...], "risk_level":"balanced", ...}  # 元数据事件：包含调用的Agent列表和风险等级
      data: {"type":"chunk", "content":"**投资建议报告**..."}  # 内容块事件：逐块发送生成的回复文本
      data: {"type":"chunk", "content":"\n\n..."}  # 续接内容块事件
      data: {"type":"done", "total_latency_ms": 12345}  # 完成事件：包含总耗时
    """  # 函数文档字符串结束
    profile = db.query(RiskProfile).filter(RiskProfile.user_id == current_user.id).first()  # 查询当前用户的风险测评档案
    risk_level = profile.risk_level.value if profile else None  # 获取用户的风险等级，如果无档案则为None

    return StreamingResponse(  # 返回FastAPI的StreamingResponse流式响应对象
        _orchestrator.run_stream(  # 调用Orchestrator协调器的run_stream方法，返回异步生成器
            user_query=body.get("message", ""),  # 用户消息文本，从请求体中获取
            user_id=current_user.id,  # 当前用户ID
            risk_level=risk_level,  # 用户风险等级
            investment_amount=body.get("investment_amount"),  # 投资金额，从请求体中获取
            investment_horizon=body.get("investment_horizon"),  # 投资期限，从请求体中获取
            investment_goal=body.get("investment_goal"),  # 投资目标，从请求体中获取
        ),
        media_type="text/event-stream",  # 设置媒体类型为SSE事件流
        headers={  # 设置响应头字典
            "Cache-Control": "no-cache",  # 禁止缓存，确保每次请求都获取最新数据
            "Connection": "keep-alive",  # 保持连接，支持长连接推送
            "X-Accel-Buffering": "no",  # 禁用Nginx代理缓冲，确保事件实时推送
        },
    )
