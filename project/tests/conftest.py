#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pytest配置文件
提供测试的全局配置和fixture
"""

import os
import sys
import pytest
import asyncio
from pathlib import Path
from typing import Generator, AsyncGenerator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from fastapi.testclient import TestClient
from httpx import AsyncClient

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "backend"))

# 设置测试环境变量
os.environ["ENVIRONMENT"] = "testing"
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["SECRET_KEY"] = "test-secret-key"

try:
    from backend.app.main import app
    from backend.app.database import get_db, Base
    from backend.app.core.config import settings
    from backend.app.models import *  # 导入所有模型
except ImportError as e:
    print(f"导入失败: {e}")
    sys.exit(1)

# 测试数据库配置
TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    """创建测试数据库会话"""
    # 创建所有表
    Base.metadata.create_all(bind=engine)
    
    # 创建会话
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        # 清理数据库
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]:
    """创建测试客户端"""
    def override_get_db():
        try:
            yield db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
async def async_client(db: Session) -> AsyncGenerator[AsyncClient, None]:
    """创建异步测试客户端"""
    def override_get_db():
        try:
            yield db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    
    app.dependency_overrides.clear()


@pytest.fixture
def test_user_data():
    """测试用户数据"""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpassword123",
        "full_name": "测试用户",
        "role": "user"
    }


@pytest.fixture
def test_admin_data():
    """测试管理员数据"""
    return {
        "username": "admin",
        "email": "admin@example.com",
        "password": "adminpassword123",
        "full_name": "管理员",
        "role": "admin"
    }


@pytest.fixture
def test_order_data():
    """测试订单数据"""
    return {
        "order_number": "TEST001",
        "customer_name": "测试客户",
        "product_name": "测试产品",
        "quantity": 100,
        "unit_price": 10.50,
        "delivery_date": "2024-02-01",
        "status": "pending"
    }


@pytest.fixture
def test_equipment_data():
    """测试设备数据"""
    return {
        "equipment_code": "EQ001",
        "equipment_name": "测试设备",
        "equipment_type": "生产设备",
        "status": "运行中",
        "location": "车间A",
        "capacity": 1000
    }


@pytest.fixture
def test_material_data():
    """测试物料数据"""
    return {
        "material_code": "MAT001",
        "material_name": "测试物料",
        "material_type": "原材料",
        "unit": "kg",
        "stock_quantity": 500,
        "min_stock": 100,
        "max_stock": 1000
    }


@pytest.fixture
def test_production_plan_data():
    """测试生产计划数据"""
    return {
        "plan_number": "PLAN001",
        "product_name": "测试产品",
        "planned_quantity": 200,
        "start_date": "2024-01-15",
        "end_date": "2024-01-30",
        "status": "计划中",
        "priority": "高"
    }


# 测试标记
pytest_plugins = []

# 测试配置
def pytest_configure(config):
    """Pytest配置"""
    config.addinivalue_line(
        "markers", "unit: 标记单元测试"
    )
    config.addinivalue_line(
        "markers", "integration: 标记集成测试"
    )
    config.addinivalue_line(
        "markers", "e2e: 标记端到端测试"
    )
    config.addinivalue_line(
        "markers", "slow: 标记慢速测试"
    )
    config.addinivalue_line(
        "markers", "api: 标记API测试"
    )
    config.addinivalue_line(
        "markers", "database: 标记数据库测试"
    )


# 测试收集配置
def pytest_collection_modifyitems(config, items):
    """修改测试收集"""
    for item in items:
        # 为所有异步测试添加asyncio标记
        if asyncio.iscoroutinefunction(item.function):
            item.add_marker(pytest.mark.asyncio)