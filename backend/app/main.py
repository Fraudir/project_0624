"""FastAPI 应用入口"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.v1 import auth, funds, products, knowledge, advisor, portfolios, articles, dashboard, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时建表，关闭时清理"""
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS 中间件 — 使用配置中的域名白名单（不再使用 * 通配符）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# ==================== 注册路由 ====================
app.include_router(auth.router, prefix="/api/v1")
app.include_router(funds.router, prefix="/api/v1")
app.include_router(products.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(advisor.router, prefix="/api/v1")
app.include_router(portfolios.router, prefix="/api/v1")
app.include_router(portfolios.tx_router, prefix="/api/v1")
app.include_router(articles.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")


@app.get("/")
def root():
    """根路径 — 返回应用信息"""
    return {"name": settings.APP_NAME, "version": settings.APP_VERSION}


@app.get("/health")
def health_check():
    """健康检查端点 — 由负载均衡器调用"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8080, reload=True)
