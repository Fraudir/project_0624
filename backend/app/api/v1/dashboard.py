"""数据看板 API"""  # 模块文档字符串：本模块提供用户个人数据看板的API接口
from fastapi import APIRouter, Depends  # 从FastAPI导入路由和依赖注入
from sqlalchemy.orm import Session  # 从SQLAlchemy导入Session类型，用于数据库会话管理
from sqlalchemy import func  # 从SQLAlchemy导入func函数，用于聚合查询（如count）

from app.database import get_db  # 导入数据库会话获取函数
from app.models.portfolio import Portfolio  # 导入用户持仓ORM模型
from app.models.transaction import Transaction  # 导入交易记录ORM模型
from app.models.fund import Fund  # 导入基金ORM模型
from app.models.wealth_product import WealthProduct  # 导入理财产品ORM模型
from app.models.advice_record import AdviceRecord  # 导入投顾记录ORM模型
from app.models.article import Article  # 导入文章ORM模型
from app.schemas.common import ApiResponse  # 导入统一API响应模型
from app.middleware.auth_middleware import get_current_user  # 从认证中间件导入获取当前登录用户的依赖

router = APIRouter(prefix="/dashboard", tags=["数据看板"])  # 创建APIRouter实例，设置路由前缀为/dashboard，标签为数据看板


@router.get("/overview", response_model=ApiResponse)  # 看板总览GET路由：/dashboard/overview，返回ApiResponse格式
def dashboard_overview(  # 个人数据看板总览视图函数
    db: Session = Depends(get_db),  # 数据库会话依赖注入
    current_user=Depends(get_current_user),  # 获取当前登录用户的依赖注入
):
    """个人数据看板总览"""  # 函数文档字符串：获取当前用户的个人数据看板总览信息
    # 持仓汇总  # 注释：统计用户的持仓总市值、成本、收益等资产指标
    holdings = db.query(Portfolio).filter(Portfolio.user_id == current_user.id).all()  # 查询当前用户的所有持仓记录

    total_mv = sum(float(h.market_value or h.hold_amount or 0) for h in holdings)  # 计算总市值：遍历持仓累加
    total_cost = sum(float(h.cost_amount or h.hold_amount or 0) for h in holdings)  # 计算总成本：遍历持仓累加
    total_return = total_mv - total_cost  # 计算总收益：总市值减去总成本
    return_rate = (total_return / total_cost * 100) if total_cost > 0 else 0  # 计算总收益率百分比，如果总成本为0则收益率为0

    # 资产配置（按类型）  # 注释：按产品类型（基金/理财）统计资产分布
    type_allocation = {}  # 初始化类型分配字典
    for h in holdings:  # 遍历每个持仓记录
        ptype = "基金" if h.product_type == "fund" else "理财"  # 判断产品类型：如果是fund则为"基金"，否则为"理财"
        val = float(h.market_value or h.hold_amount or 0)  # 获取持仓市值
        type_allocation[ptype] = type_allocation.get(ptype, 0) + val  # 按类型累加市值

    allocation_chart = [  # 构建资产配置饼图数据
        {"name": k, "value": round(v, 2), "ratio": round(v / total_mv * 100, 1) if total_mv > 0 else 0}  # 每个类型的名称、金额和占比
        for k, v in type_allocation.items()  # 遍历类型分配字典
    ]

    # 近12个月资产趋势（模拟：基于交易记录）  # 注释：通过交易记录模拟资产增长趋势线
    trend_data = []  # 初始化趋势数据列表
    tx_list = db.query(Transaction).filter(  # 查询当前用户的申购交易记录
        Transaction.user_id == current_user.id,  # 按用户ID过滤
        Transaction.type == "subscribe",  # 只取申购类型的交易
    ).order_by(Transaction.trade_time.asc()).all()  # 按交易时间升序排列

    running_total = 0  # 初始化累计投资金额
    for tx in tx_list[:12]:  # 遍历前12条交易记录
        running_total += float(tx.amount)  # 累计交易金额
        trend_data.append({  # 添加趋势数据点
            "date": tx.trade_time.strftime("%Y-%m") if tx.trade_time else "",  # 格式化日期为年月格式
            "value": round(running_total, 2),  # 当前累计金额
        })
    # 确保至少有一个数据点  # 注释：如果没有交易记录，补充一个当前市值的数据点
    if not trend_data:  # 如果趋势数据为空
        trend_data.append({"date": "2026-06", "value": total_mv})  # 添加当前月份和总市值作为默认数据点

    # 风险雷达（基于持仓组合计算）—— 批量查询避免 N+1  # 注释：先一次性查出所有关联基金，再内存匹配
    fund_codes = [h.product_code for h in holdings if h.product_type == "fund"]  # 收集所有持仓中的基金代码
    fund_map = {}  # 初始化基金代码→基金对象的内存字典
    if fund_codes:  # 如果有基金持仓
        fund_map = {f.code: f for f in db.query(Fund).filter(Fund.code.in_(fund_codes)).all()}  # 一条 IN 查询批量获取

    stock_ratio = 0  # 初始化权益类资产比例
    for h in holdings:  # 遍历每个持仓记录
        if h.product_type == "fund":  # 如果持仓类型是基金
            fund = fund_map.get(h.product_code)  # 从内存字典 O(1) 查找，避免循环查 DB
            if fund and fund.type and fund.type.value in ("stock", "hybrid"):  # 如果基金类型是股票型或混合型
                stock_ratio += float(h.market_value or h.hold_amount or 0) / total_mv if total_mv > 0 else 0  # 累加该基金占总市值的比例

    risk_radar = [  # 构建风险雷达图数据
        {"name": "市场风险", "value": min(100, int(stock_ratio * 100)), "max": 100},  # 市场风险：基于权益类资产比例，上限100
        {"name": "信用风险", "value": 15, "max": 100},  # 信用风险：固定值15（占位值）
        {"name": "流动性风险", "value": 10, "max": 100},  # 流动性风险：固定值10（占位值）
        {"name": "集中度风险", "value": min(100, len(holdings) * 15), "max": 100},  # 集中度风险：基于持仓数量乘以15，上限100
        {"name": "通胀风险", "value": 30, "max": 100},  # 通胀风险：固定值30（占位值）
    ]

    # 投顾统计  # 注释：统计用户的投顾咨询次数
    advice_count = db.query(func.count(AdviceRecord.id)).filter(  # 使用聚合函数count统计投顾记录数
        AdviceRecord.user_id == current_user.id  # 按当前用户ID过滤
    ).scalar() or 0  # 获取标量结果，如果为None则默认为0

    return ApiResponse.ok(data={  # 返回统一格式的成功响应
        "asset_overview": {  # 资产概览数据
            "total_asset": round(total_mv, 2),  # 总资产（总市值）
            "total_return": round(total_return, 2),  # 总收益
            "return_rate": round(return_rate, 2),  # 总收益率百分比
            "daily_return": round(total_mv * 0.00011, 2),  # 估算日收益（年化4%基准/365）
            "holdings_count": len(holdings),  # 持仓产品数量
        },
        "allocation_chart": allocation_chart,  # 资产配置饼图数据
        "trend_data": trend_data[-12:],  # 最近12个月的资产趋势数据
        "risk_radar": risk_radar,  # 风险雷达图数据
        "activity": {  # 用户活跃度统计
            "advice_count": advice_count,  # 投顾咨询次数
            "transaction_count": tx_count(db, current_user.id),  # 交易次数（调用tx_count函数计算）
        },
    })


def tx_count(db: Session, user_id: int) -> int:  # 交易次数统计辅助函数：接收数据库会话和用户ID，返回交易总数
    return db.query(func.count(Transaction.id)).filter(  # 使用聚合函数count统计交易记录数
        Transaction.user_id == user_id  # 按用户ID过滤
    ).scalar() or 0  # 获取标量结果，如果为None则默认为0
