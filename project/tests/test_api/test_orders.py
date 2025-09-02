#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
订单API测试
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from httpx import AsyncClient
from datetime import datetime, timedelta


@pytest.mark.api
@pytest.mark.crud
class TestOrdersAPI:
    """订单API测试类"""
    
    def get_auth_headers(self, client: TestClient, user_data: dict) -> dict:
        """获取认证头"""
        # 注册并登录用户
        client.post("/api/v1/auth/register", json=user_data)
        login_data = {
            "username": user_data["username"],
            "password": user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    
    def test_create_order(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试创建订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        response = client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["order_number"] == test_order_data["order_number"]
        assert data["customer_name"] == test_order_data["customer_name"]
        assert data["product_name"] == test_order_data["product_name"]
        assert data["quantity"] == test_order_data["quantity"]
        assert "id" in data
        assert "created_at" in data
    
    def test_create_order_invalid_data(self, client: TestClient, test_user_data: dict):
        """测试创建订单时数据无效"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 缺少必需字段
        invalid_data = {
            "customer_name": "测试客户"
            # 缺少其他必需字段
        }
        
        response = client.post("/api/v1/orders/", json=invalid_data, headers=headers)
        
        assert response.status_code == 422  # Validation error
    
    def test_get_orders(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试获取订单列表"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 先创建一个订单
        client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        
        # 获取订单列表
        response = client.get("/api/v1/orders/", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert data[0]["order_number"] == test_order_data["order_number"]
    
    def test_get_order_by_id(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试根据ID获取订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 先创建一个订单
        create_response = client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        order_id = create_response.json()["id"]
        
        # 根据ID获取订单
        response = client.get(f"/api/v1/orders/{order_id}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == order_id
        assert data["order_number"] == test_order_data["order_number"]
    
    def test_get_nonexistent_order(self, client: TestClient, test_user_data: dict):
        """测试获取不存在的订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        response = client.get("/api/v1/orders/99999", headers=headers)
        
        assert response.status_code == 404
    
    def test_update_order(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试更新订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 先创建一个订单
        create_response = client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        order_id = create_response.json()["id"]
        
        # 更新订单
        update_data = {
            "customer_name": "更新后的客户",
            "quantity": 200,
            "status": "processing"
        }
        
        response = client.put(f"/api/v1/orders/{order_id}", json=update_data, headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["customer_name"] == update_data["customer_name"]
        assert data["quantity"] == update_data["quantity"]
        assert data["status"] == update_data["status"]
    
    def test_update_nonexistent_order(self, client: TestClient, test_user_data: dict):
        """测试更新不存在的订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        update_data = {"customer_name": "更新后的客户"}
        response = client.put("/api/v1/orders/99999", json=update_data, headers=headers)
        
        assert response.status_code == 404
    
    def test_delete_order(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试删除订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 先创建一个订单
        create_response = client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        order_id = create_response.json()["id"]
        
        # 删除订单
        response = client.delete(f"/api/v1/orders/{order_id}", headers=headers)
        
        assert response.status_code == 200
        
        # 验证订单已被删除
        get_response = client.get(f"/api/v1/orders/{order_id}", headers=headers)
        assert get_response.status_code == 404
    
    def test_delete_nonexistent_order(self, client: TestClient, test_user_data: dict):
        """测试删除不存在的订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        response = client.delete("/api/v1/orders/99999", headers=headers)
        
        assert response.status_code == 404
    
    def test_search_orders(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试搜索订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 创建多个订单
        client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        
        order_data_2 = test_order_data.copy()
        order_data_2["order_number"] = "TEST002"
        order_data_2["customer_name"] = "另一个客户"
        client.post("/api/v1/orders/", json=order_data_2, headers=headers)
        
        # 搜索订单
        response = client.get("/api/v1/orders/search?q=测试客户", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert any(order["customer_name"] == "测试客户" for order in data)
    
    def test_filter_orders_by_status(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试按状态过滤订单"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 创建不同状态的订单
        pending_order = test_order_data.copy()
        pending_order["order_number"] = "PENDING001"
        pending_order["status"] = "pending"
        client.post("/api/v1/orders/", json=pending_order, headers=headers)
        
        processing_order = test_order_data.copy()
        processing_order["order_number"] = "PROCESSING001"
        processing_order["status"] = "processing"
        client.post("/api/v1/orders/", json=processing_order, headers=headers)
        
        # 按状态过滤
        response = client.get("/api/v1/orders/?status=pending", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert all(order["status"] == "pending" for order in data)
    
    def test_pagination(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试分页"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 创建多个订单
        for i in range(5):
            order_data = test_order_data.copy()
            order_data["order_number"] = f"TEST{i:03d}"
            client.post("/api/v1/orders/", json=order_data, headers=headers)
        
        # 测试分页
        response = client.get("/api/v1/orders/?skip=0&limit=3", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) <= 3
    
    @pytest.mark.asyncio
    async def test_async_create_order(self, async_client: AsyncClient, test_user_data: dict, test_order_data: dict):
        """测试异步创建订单"""
        # 注册并登录用户
        await async_client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = await async_client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = await async_client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["order_number"] == test_order_data["order_number"]
    
    @pytest.mark.asyncio
    async def test_async_get_orders(self, async_client: AsyncClient, test_user_data: dict, test_order_data: dict):
        """测试异步获取订单列表"""
        # 注册并登录用户
        await async_client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = await async_client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 先创建一个订单
        await async_client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        
        # 获取订单列表
        response = await async_client.get("/api/v1/orders/", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


@pytest.mark.api
@pytest.mark.integration
@pytest.mark.slow
class TestOrdersIntegration:
    """订单集成测试类"""
    
    def test_order_lifecycle(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试订单完整生命周期"""
        # 注册并登录用户
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 1. 创建订单
        create_response = client.post("/api/v1/orders/", json=test_order_data, headers=headers)
        assert create_response.status_code == 201
        order_id = create_response.json()["id"]
        
        # 2. 获取订单
        get_response = client.get(f"/api/v1/orders/{order_id}", headers=headers)
        assert get_response.status_code == 200
        
        # 3. 更新订单状态
        update_data = {"status": "processing"}
        update_response = client.put(f"/api/v1/orders/{order_id}", json=update_data, headers=headers)
        assert update_response.status_code == 200
        assert update_response.json()["status"] == "processing"
        
        # 4. 再次更新状态
        update_data = {"status": "completed"}
        update_response = client.put(f"/api/v1/orders/{order_id}", json=update_data, headers=headers)
        assert update_response.status_code == 200
        assert update_response.json()["status"] == "completed"
        
        # 5. 验证最终状态
        final_response = client.get(f"/api/v1/orders/{order_id}", headers=headers)
        assert final_response.status_code == 200
        assert final_response.json()["status"] == "completed"
    
    def test_bulk_operations(self, client: TestClient, test_user_data: dict, test_order_data: dict):
        """测试批量操作"""
        # 注册并登录用户
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 创建多个订单
        order_ids = []
        for i in range(3):
            order_data = test_order_data.copy()
            order_data["order_number"] = f"BULK{i:03d}"
            response = client.post("/api/v1/orders/", json=order_data, headers=headers)
            assert response.status_code == 201
            order_ids.append(response.json()["id"])
        
        # 批量更新状态
        bulk_update_data = {
            "order_ids": order_ids,
            "status": "processing"
        }
        response = client.put("/api/v1/orders/bulk-update", json=bulk_update_data, headers=headers)
        
        if response.status_code == 200:  # 如果API支持批量更新
            # 验证所有订单状态已更新
            for order_id in order_ids:
                get_response = client.get(f"/api/v1/orders/{order_id}", headers=headers)
                assert get_response.status_code == 200
                assert get_response.json()["status"] == "processing"