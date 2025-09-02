from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from datetime import datetime
import uvicorn

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.core.middleware import setup_middleware
from app.core.exceptions import setup_exception_handlers
from app.core.database import init_database, close_database, db_manager
from app.core.memory_integration import get_memory_integration, store_project_entity
from app.db.database import Base
from app.api.api import api_router
from app.services.reminder_scheduler import ReminderScheduler
from app.services.task_service import task_service

# 设置日志
setup_logging(log_level=settings.LOG_LEVEL, debug=settings.DEBUG)
logger = get_logger(__name__)

# 全局调度器实例
scheduler = None
# 全局Memory系统集成实例
memory_integration = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info("PMC系统启动中...")
    
    try:
        # 初始化数据库连接
        await init_database()
        logger.info("数据库连接初始化完成")
        
        # 创建数据库表
        if db_manager.sync_engine:
            Base.metadata.create_all(bind=db_manager.sync_engine)
            logger.info("数据库表创建完成")
        else:
            logger.warning("同步引擎未初始化，跳过表创建")
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
        raise
    
    # 根据配置设置日志级别
    if settings.LOG_LEVEL:
        import logging
        logging.getLogger().setLevel(settings.LOG_LEVEL)
    
    # 设置调试模式
    if settings.DEBUG:
        logger.info("调试模式已启用")
    
    # 启动催办调度器
    try:
        global scheduler
        scheduler = ReminderScheduler()
        await scheduler.start()
        logger.info("催办调度器启动完成")
    except Exception as e:
        logger.error(f"催办调度器启动失败: {e}")
    
    # 启动任务服务
    try:
        await task_service.start()
        logger.info("任务服务启动完成")
    except Exception as e:
        logger.error(f"任务服务启动失败: {e}")
    
    # 初始化Memory系统
    try:
        global memory_integration
        memory_integration = get_memory_integration()
        
        # 存储PMC项目信息到Memory系统
        await store_project_entity(
            project_name="PMC全流程管理系统",
            description="生产管理与控制系统，集成了任务管理、催办调度、数据分析等功能",
            metadata={
                "version": "1.0.0",
                "startup_time": str(datetime.now()),
                "features": ["任务管理", "催办调度", "数据分析", "API服务"],
                "technology_stack": ["FastAPI", "SQLAlchemy", "Redis", "PostgreSQL"]
            }
        )
        
        # 获取Memory系统统计信息
        stats = await memory_integration.get_memory_stats()
        logger.info(f"Memory系统启动完成: {stats}")
        
    except Exception as e:
        logger.error(f"Memory系统启动失败: {e}")
    
    logger.info("PMC系统启动完成")
    
    yield
    
    # 关闭时
    logger.info("PMC系统关闭中...")
    
    try:
        # 停止催办调度器
        if scheduler:
            await scheduler.stop()
            logger.info("催办调度器已停止")
    except Exception as e:
        logger.error(f"催办调度器停止失败: {e}")
    
    try:
        # 停止任务服务
        await task_service.stop()
        logger.info("任务服务已停止")
    except Exception as e:
        logger.error(f"任务服务停止失败: {e}")
    
    try:
        # Memory系统关闭处理
        if memory_integration:
            # 记录系统关闭信息
            await memory_integration.store_observation(
                entity_id="project_pmc全流程管理系统",
                observation=f"系统正常关闭于 {datetime.now().isoformat()}",
                observation_type="system_shutdown"
            )
            logger.info("Memory系统关闭记录完成")
    except Exception as e:
        logger.error(f"Memory系统关闭处理失败: {e}")
    
    try:
        # 关闭数据库连接
        await close_database()
        logger.info("数据库连接已关闭")
    except Exception as e:
        logger.error(f"数据库关闭失败: {e}")
    
    logger.info("PMC系统已关闭")

# 创建FastAPI应用
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="PMC全流程图表界面应用 - 生产管理与控制系统",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan
)

# 设置中间件
setup_middleware(app)

# 设置异常处理器
setup_exception_handlers(app)

# 注册API路由
app.include_router(api_router, prefix=settings.API_V1_STR)

# 静态文件服务
try:
    app.mount("/static", StaticFiles(directory="static"), name="static")
except RuntimeError:
    # 静态目录不存在时创建
    import os
    os.makedirs("static", exist_ok=True)
    app.mount("/static", StaticFiles(directory="static"), name="static")
    logger.info("创建静态文件目录")

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "PMC全流程管理系统API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": "PMC Backend API",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )