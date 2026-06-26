"""持仓与交易 API"""  # 模块文档字符串：本模块提供用户持仓管理和交易记录的API接口
from datetime import datetime  # 从datetime模块导入datetime类，用于处理日期时间
from fastapi import APIRouter, Depends, HTTPException, Query  # 从FastAPI导入路由、依赖注入、HTTP异常和查询参数
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理

from app.database import get_db  # 导入数据库会话获取函数
from app.models.portfolio import Portfolio  # 导入用户持仓ORM模型
from app.models.transaction import Transaction, TransactionStatus  # 导入交易记录ORM模型和交易状态枚举
from app.schemas.portfolio import (  # 从持仓交易Schema模块导入以下Pydantic模型
    PortfolioCreate, PortfolioUpdate, PortfolioResponse, PortfolioSummary,  # 持仓的创建、更新、响应和汇总模型
    TransactionCreate, TransactionResponse,  # 交易的创建和响应模型
)
from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.middleware.auth_middleware import get_current_user  # 从认证中间件导入获取当前登录用户的依赖

router = APIRouter(prefix="/portfolios", tags=["持仓管理"])  # 创建持仓APIRouter实例，设置路由前缀为/portfolios，标签为持仓管理
tx_router = APIRouter(prefix="/transactions", tags=["交易记录"])  # 创建交易APIRouter实例，设置路由前缀为/transactions，标签为交易记录


# ==================== 持仓 ====================  # 分隔线：以下是持仓管理相关接口

@router.get("", response_model=ApiResponse)  # 持仓列表GET路由：/portfolios，返回ApiResponse格式
def list_portfolios(  # 持仓列表视图函数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """我的持仓 + 资产总览"""  # 函数文档字符串：获取当前用户的持仓列表和资产总览统计
    holdings = db.query(Portfolio).filter(Portfolio.user_id == current_user.id).all()  # 查询当前用户的所有持仓记录

    total_mv = sum(float(h.market_value or h.hold_amount or 0) for h in holdings)  # 计算总市值：遍历持仓，累加市值（优先取市值字段，否则取持仓金额）
    total_cost = sum(float(h.cost_amount or h.hold_amount or 0) for h in holdings)  # 计算总成本：遍历持仓，累加成本（优先取成本字段，否则取持仓金额）
    total_return = total_mv - total_cost  # 计算总收益：总市值减去总成本
    total_return_rate = (total_return / total_cost * 100) if total_cost > 0 else 0  # 计算总收益率百分比，如果总成本为0则收益率为0

    # 估算日收益（简单按年化 4% 基准 / 365）  # 注释：日收益的简化估算方法，基于年化4%的基准
    daily_return = round(total_mv * 0.00011, 2)  # 日收益 = 总市值 * 0.00011（约4%年化/365），四舍五入到两位小数

    summary = PortfolioSummary(  # 创建PortfolioSummary汇总对象
        total_market_value=round(total_mv, 2),  # 总市值，四舍五入到两位小数
        total_cost=round(total_cost, 2),  # 总成本，四舍五入到两位小数
        total_return=round(total_return, 2),  # 总收益，四舍五入到两位小数
        total_return_rate=round(total_return_rate, 2),  # 总收益率百分比，四舍五入到两位小数
        daily_return=daily_return,  # 估算日收益
        daily_return_rate=round(daily_return / total_mv * 100, 2) if total_mv > 0 else 0,  # 日收益率百分比，如果总市值为0则返回0
        holdings_count=len(holdings),  # 持仓产品数量
    )

    items = [PortfolioResponse.model_validate(h) for h in holdings]  # 将持仓ORM模型列表转换为PortfolioResponse Pydantic模型列表

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "summary": summary.model_dump(),  # 资产汇总数据序列化为字典
        "holdings": [i.model_dump() for i in items],  # 持仓列表序列化为字典列表
    })


@router.post("", response_model=ApiResponse, status_code=201)  # 添加持仓POST路由：/portfolios，返回ApiResponse格式，成功状态码201
def create_portfolio(  # 添加持仓视图函数
    req: PortfolioCreate,  # 接收PortfolioCreate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """添加持仓（手动记账）"""  # 函数文档字符串：手动添加持仓记录
    # 自动计算市值和收益  # 注释：根据输入数据自动计算市值和收益相关字段
    market_value = req.market_value or req.hold_amount  # 市值优先取请求中的市值字段，否则用持仓金额代替
    cost = req.cost_amount or req.hold_amount  # 成本优先取请求中的成本字段，否则用持仓金额代替
    total_return = market_value - cost  # 计算总收益：市值减去成本
    return_rate = (total_return / cost * 100) if cost > 0 else 0  # 计算收益百分比，如果成本为0则收益率为0

    holding = Portfolio(  # 创建Portfolio持仓ORM实例
        user_id=current_user.id,  # 关联当前用户ID
        product_type=req.product_type,  # 产品类型（基金或理财）
        product_id=req.product_id,  # 产品ID
        product_code=req.product_code,  # 产品代码
        product_name=req.product_name,  # 产品名称
        hold_shares=req.hold_shares,  # 持有份额
        hold_amount=req.hold_amount,  # 持仓金额
        cost_amount=cost,  # 成本金额（自动计算）
        current_nav=req.current_nav,  # 当前净值
        market_value=market_value,  # 市值（自动计算）
        total_return=round(total_return, 2),  # 总收益，四舍五入到两位小数
        return_rate=round(return_rate, 2),  # 收益率百分比，四舍五入到两位小数
    )
    db.add(holding)  # 将新持仓添加到数据库会话
    db.commit()  # 提交事务，保存到数据库
    db.refresh(holding)  # 刷新对象，获取数据库生成的值

    return ApiResponse.ok(data=PortfolioResponse.model_validate(holding).model_dump(), message="添加成功")  # 返回成功响应


@router.put("/{holding_id}", response_model=ApiResponse)  # 更新持仓PUT路由：/portfolios/{holding_id}，返回ApiResponse格式
def update_portfolio(  # 更新持仓视图函数
    holding_id: int,  # 持仓记录ID路径参数
    req: PortfolioUpdate,  # 接收PortfolioUpdate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """更新持仓"""  # 函数文档字符串：更新持仓记录
    holding = db.query(Portfolio).filter(  # 查询持仓记录，同时验证记录属于当前用户
        Portfolio.id == holding_id,  # 按持仓ID匹配
        Portfolio.user_id == current_user.id,  # 按用户ID匹配，确保用户只能修改自己的持仓
    ).first()  # 获取第一条匹配记录
    if not holding:  # 如果持仓记录不存在
        raise HTTPException(status_code=404, detail="持仓记录不存在")  # 抛出404异常，提示持仓记录不存在

    update_data = req.model_dump(exclude_unset=True, exclude_none=True)  # 将请求体转为字典，排除未设置和值为None的字段
    for k, v in update_data.items():  # 遍历需要更新的字段
        setattr(holding, k, v)  # 使用setattr动态设置持仓对象的属性值

    # 重算收益  # 注释：更新完成后重新计算收益指标
    mv = holding.market_value or holding.hold_amount  # 市值优先取市值字段，否则用持仓金额
    cost = holding.cost_amount or holding.hold_amount  # 成本优先取成本字段，否则用持仓金额
    holding.total_return = round(mv - cost, 2)  # 重新计算总收益，四舍五入到两位小数
    holding.return_rate = round((mv - cost) / cost * 100, 2) if cost > 0 else 0  # 重新计算收益率百分比，如果成本为0则返回0

    db.commit()  # 提交事务，保存更新到数据库
    db.refresh(holding)  # 刷新对象，获取最新的数据库值
    return ApiResponse.ok(data=PortfolioResponse.model_validate(holding).model_dump(), message="更新成功")  # 返回成功响应


@router.delete("/{holding_id}", response_model=ApiResponse)  # 删除持仓DELETE路由：/portfolios/{holding_id}，返回ApiResponse格式
def delete_portfolio(  # 删除持仓视图函数
    holding_id: int,  # 持仓记录ID路径参数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """删除持仓"""  # 函数文档字符串：删除持仓记录
    holding = db.query(Portfolio).filter(  # 查询持仓记录，同时验证记录属于当前用户
        Portfolio.id == holding_id,  # 按持仓ID匹配
        Portfolio.user_id == current_user.id,  # 按用户ID匹配，确保用户只能删除自己的持仓
    ).first()  # 获取第一条匹配记录
    if not holding:  # 如果持仓记录不存在
        raise HTTPException(status_code=404, detail="持仓记录不存在")  # 抛出404异常，提示持仓记录不存在

    db.delete(holding)  # 从数据库中删除该持仓记录
    db.commit()  # 提交事务，确认删除
    return ApiResponse.ok(message="删除成功")  # 返回成功响应


# ==================== 交易记录 ====================  # 分隔线：以下是交易记录相关接口

@tx_router.get("", response_model=ApiResponse)  # 交易记录列表GET路由：/transactions，返回ApiResponse格式
def list_transactions(  # 交易记录列表视图函数
    page: int = Query(1, ge=1),  # 页码查询参数，默认值为1，最小值为1
    page_size: int = Query(20, ge=1, le=100),  # 每页条数查询参数，默认值为20，最小为1，最大为100
    type: str | None = None,  # 交易类型筛选参数（可选），如subscribe/redeem
    start_date: str | None = None,  # 开始日期筛选参数（可选），ISO格式字符串
    end_date: str | None = None,  # 结束日期筛选参数（可选），ISO格式字符串
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """交易记录列表"""  # 函数文档字符串：分页获取当前用户的交易记录列表
    q = db.query(Transaction).filter(Transaction.user_id == current_user.id)  # 创建Query对象，筛选当前用户的交易记录
    if type:  # 如果传入了交易类型筛选参数
        q = q.filter(Transaction.type == type)  # 添加按交易类型筛选的条件
    if start_date:  # 如果传入了开始日期参数
        q = q.filter(Transaction.trade_time >= datetime.fromisoformat(start_date))  # 添加交易时间大于等于开始日期的筛选条件
    if end_date:  # 如果传入了结束日期参数
        q = q.filter(Transaction.trade_time <= datetime.fromisoformat(end_date))  # 添加交易时间小于等于结束日期的筛选条件

    total = q.count()  # 统计符合条件的总记录数
    items = q.order_by(Transaction.trade_time.desc()).offset((page - 1) * page_size).limit(page_size).all()  # 按交易时间降序排序并分页查询

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "items": [TransactionResponse.model_validate(t).model_dump() for t in items],  # 将ORM模型列表序列化为字典列表
        "total": total,  # 总记录数
        "page": page,  # 当前页码
        "page_size": page_size,  # 每页条数
    })


@tx_router.post("", response_model=ApiResponse, status_code=201)  # 创建交易记录POST路由：/transactions，返回ApiResponse格式，成功状态码201
def create_transaction(  # 创建交易记录视图函数
    req: TransactionCreate,  # 接收TransactionCreate请求体
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """记录交易"""  # 函数文档字符串：记录一笔交易并同步更新持仓
    try:  # 尝试解析交易时间ISO格式字符串
        trade_time = datetime.fromisoformat(req.trade_time)  # 将ISO格式交易时间字符串解析为datetime对象
    except ValueError:  # 如果解析失败（格式不正确）
        trade_time = datetime.now()  # 使用当前时间作为交易时间

    tx = Transaction(  # 创建Transaction交易记录ORM实例
        user_id=current_user.id,  # 关联当前用户ID
        type=req.type,  # 交易类型（申购subscribe或赎回redeem）
        product_type=req.product_type,  # 产品类型（基金或理财）
        product_code=req.product_code,  # 产品代码
        product_name=req.product_name,  # 产品名称
        amount=req.amount,  # 交易金额
        nav_at_transaction=req.nav_at_transaction,  # 交易时的净值
        trade_time=trade_time,  # 交易时间
        status=TransactionStatus.confirmed,  # 交易状态设为已确认
        remarks=req.remarks,  # 交易备注
    )
    db.add(tx)  # 将新交易记录添加到数据库会话
    db.commit()  # 提交事务，保存交易记录
    db.refresh(tx)  # 刷新对象，获取数据库生成的值

    # 同时更新或创建持仓  # 注释：创建交易后同步更新用户的持仓数据
    portfolio = db.query(Portfolio).filter(  # 查询当前用户是否已有该产品的持仓记录
        Portfolio.user_id == current_user.id,  # 按用户ID匹配
        Portfolio.product_code == req.product_code,  # 按产品代码匹配
    ).first()  # 获取第一条匹配记录

    if req.type == "subscribe":  # 如果交易类型为申购（买入）
        if portfolio:  # 如果已有该产品的持仓
            portfolio.hold_amount = float(portfolio.hold_amount) + req.amount  # 持仓金额增加交易金额
            if portfolio.hold_shares and req.nav_at_transaction:  # 如果有份额字段且传入了交易净值
                portfolio.hold_shares = float(portfolio.hold_shares) + req.amount / req.nav_at_transaction  # 份额增加：交易金额/净值
        else:  # 如果还没有该产品的持仓
            portfolio = Portfolio(  # 创建新的持仓记录
                user_id=current_user.id,  # 关联当前用户ID
                product_type=req.product_type,  # 产品类型
                product_id=0,  # 产品ID暂设为0（后续可关联）
                product_code=req.product_code,  # 产品代码
                product_name=req.product_name,  # 产品名称
                hold_amount=req.amount,  # 持仓金额等于交易金额
                cost_amount=req.amount,  # 成本金额等于交易金额
                market_value=req.amount,  # 市值等于交易金额
                hold_shares=req.amount / req.nav_at_transaction if req.nav_at_transaction else None,  # 份额 = 金额/净值，如果无净值则为None
                current_nav=req.nav_at_transaction,  # 当前净值
            )
            db.add(portfolio)  # 将新持仓添加到数据库会话
    elif req.type == "redeem" and portfolio:  # 如果交易类型为赎回（卖出）且已有持仓
        portfolio.hold_amount = max(0, float(portfolio.hold_amount) - req.amount)  # 持仓金额减去赎回金额（不低于0）
        portfolio.market_value = portfolio.hold_amount  # 更新市值等于新的持仓金额
        if portfolio.hold_amount <= 0:  # 如果持仓金额变为0或负数
            db.delete(portfolio)  # 删除该持仓记录

    tx.portfolio_id = portfolio.id if portfolio and portfolio.id else None  # 将交易记录关联到持仓记录ID
    db.commit()  # 提交事务，保存持仓更新

    return ApiResponse.ok(data=TransactionResponse.model_validate(tx).model_dump(), message="记录成功")  # 返回成功响应
