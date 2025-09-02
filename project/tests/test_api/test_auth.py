#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
认证API测试
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from httpx import AsyncClient


@pytest.mark.api
@pytest.mark.auth
class TestAuthAPI:
    """认证API测试类"""
    
    def test_register_user(self, client: TestClient, test_user_data: dict):
        """测试用户注册"""
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == test_user_data["username"]
        assert data["email"] == test_user_data["email"]
        assert "id" in data
        assert "password" not in data  # 确保密码不在响应中
    
    def test_register_duplicate_user(self, client: TestClient, test_user_data: dict):
        """测试重复用户注册"""
        # 第一次注册
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # 第二次注册相同用户
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()
    
    def test_login_success(self, client: TestClient, test_user_data: dict):
        """测试成功登录"""
        # 先注册用户
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # 登录
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        response = client.post("/api/v1/auth/login", data=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_credentials(self, client: TestClient, test_user_data: dict):
        """测试无效凭据登录"""
        # 先注册用户
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # 使用错误密码登录
        login_data = {
            "username": test_user_data["username"],
            "password": "wrongpassword"
        }
        response = client.post("/api/v1/auth/login", data=login_data)
        
        assert response.status_code == 401
        assert "incorrect" in response.json()["detail"].lower()
    
    def test_login_nonexistent_user(self, client: TestClient):
        """测试不存在用户登录"""
        login_data = {
            "username": "nonexistent",
            "password": "password"
        }
        response = client.post("/api/v1/auth/login", data=login_data)
        
        assert response.status_code == 401
    
    def test_get_current_user(self, client: TestClient, test_user_data: dict):
        """测试获取当前用户信息"""
        # 注册并登录
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # 获取用户信息
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == test_user_data["username"]
        assert data["email"] == test_user_data["email"]
    
    def test_get_current_user_invalid_token(self, client: TestClient):
        """测试无效token获取用户信息"""
        headers = {"Authorization": "Bearer invalid_token"}
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == 401
    
    def test_get_current_user_no_token(self, client: TestClient):
        """测试无token获取用户信息"""
        response = client.get("/api/v1/auth/me")
        
        assert response.status_code == 401
    
    def test_refresh_token(self, client: TestClient, test_user_data: dict):
        """测试刷新token"""
        # 注册并登录
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # 刷新token
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post("/api/v1/auth/refresh", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
    
    def test_logout(self, client: TestClient, test_user_data: dict):
        """测试登出"""
        # 注册并登录
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # 登出
        headers = {"Authorization": f"Bearer {token}"}
        response = client.post("/api/v1/auth/logout", headers=headers)
        
        assert response.status_code == 200
        assert "successfully" in response.json()["message"].lower()
    
    @pytest.mark.asyncio
    async def test_async_register_user(self, async_client: AsyncClient, test_user_data: dict):
        """测试异步用户注册"""
        response = await async_client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == test_user_data["username"]
        assert data["email"] == test_user_data["email"]
    
    @pytest.mark.asyncio
    async def test_async_login_success(self, async_client: AsyncClient, test_user_data: dict):
        """测试异步成功登录"""
        # 先注册用户
        await async_client.post("/api/v1/auth/register", json=test_user_data)
        
        # 登录
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        response = await async_client.post("/api/v1/auth/login", data=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data


@pytest.mark.api
@pytest.mark.auth
@pytest.mark.integration
class TestAuthIntegration:
    """认证集成测试类"""
    
    def test_protected_endpoint_access(self, client: TestClient, test_user_data: dict):
        """测试受保护端点访问"""
        # 注册并登录
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # 访问受保护的端点
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/orders/", headers=headers)
        
        # 应该能够访问（即使返回空列表）
        assert response.status_code in [200, 404]  # 根据实际API设计调整
    
    def test_admin_only_endpoint_access(self, client: TestClient, test_admin_data: dict):
        """测试管理员专用端点访问"""
        # 注册并登录管理员
        client.post("/api/v1/auth/register", json=test_admin_data)
        login_data = {
            "username": test_admin_data["username"],
            "password": test_admin_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # 访问管理员端点
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/admin/users/", headers=headers)
        
        # 应该能够访问
        assert response.status_code in [200, 404]  # 根据实际API设计调整
    
    def test_user_role_restriction(self, client: TestClient, test_user_data: dict):
        """测试普通用户角色限制"""
        # 注册并登录普通用户
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        
        # 尝试访问管理员端点
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/api/v1/admin/users/", headers=headers)
        
        # 应该被拒绝访问
        assert response.status_code == 403