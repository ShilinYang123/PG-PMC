#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理API端点
PMC全流程管理系统 - 配置接口
"""

from typing import Dict, Any
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse

from app.core.config import settings as app_settings

router = APIRouter()


@router.get("/frontend", summary="获取前端配置")
async def get_frontend_config() -> Dict[str, Any]:
    """
    获取前端应用配置
    
    Returns:
        Dict[str, Any]: 前端配置信息
    """
    try:
        frontend_config = {
            "project_name": app_settings.project_name,
            "version": app_settings.version,
            "description": app_settings.description,
            "environment": app_settings.environment,
            "debug": app_settings.debug,
            
            # API配置
            "api_v1_prefix": app_settings.api_v1_str,
            "host": app_settings.server_host,
            "port": app_settings.server_port,
            
            # 分页配置
            "default_page_size": app_settings.default_page_size,
            "max_page_size": app_settings.max_page_size,
            
            # 文件上传配置
            "max_file_size": app_settings.max_file_size,
            "allowed_file_types": app_settings.allowed_extensions_list,
            
            # CORS配置
            "cors_origins": app_settings.cors_origins_list,
            
            # JWT配置（仅公开部分）
            "access_token_expire_minutes": app_settings.access_token_expire_minutes,
        }
        
        return frontend_config
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取前端配置失败: {str(e)}"
        )


@router.get("/backend", summary="获取后端配置")
async def get_backend_config() -> Dict[str, Any]:
    """
    获取后端应用配置（管理员接口）
    
    Returns:
        Dict[str, Any]: 后端配置信息
    """
    try:
        backend_config = {
            "project_name": app_settings.project_name,
            "version": app_settings.version,
            "description": app_settings.description,
            "environment": app_settings.environment,
            "debug": app_settings.debug,
            
            # 服务器配置
            "server": {
                "host": app_settings.server_host,
                "port": app_settings.server_port,
                "api_v1_prefix": app_settings.api_v1_str,
            },
            
            # 数据库配置（不包含密码）
            "database": {
                "url_masked": "SQLite数据库" if "sqlite" in app_settings.database_url else "配置已隐藏",
            },
            
            # 文件配置
            "file": {
                "upload_dir": app_settings.upload_dir,
                "max_file_size": app_settings.max_file_size,
                "allowed_extensions": app_settings.allowed_extensions_list,
            },
            
            # 日志配置
            "logging": {
                "level": app_settings.log_level,
                "file": app_settings.log_file,
            },
            
            # 分页配置
            "pagination": {
                "default_page_size": app_settings.default_page_size,
                "max_page_size": app_settings.max_page_size,
            },
            
            # CORS配置
            "cors": {
                "origins": app_settings.cors_origins_list,
            },
            
            # JWT配置（不包含密钥）
            "jwt": {
                "algorithm": app_settings.algorithm,
                "access_token_expire_minutes": app_settings.access_token_expire_minutes,
            },
            
            # Redis配置（不包含密码）
            "redis": {
                "url_masked": "配置已隐藏" if app_settings.redis_url else "未配置",
            },
            
            # SMTP配置（不包含密码）
            "smtp": {
                "host": app_settings.smtp_host or "未配置",
                "port": app_settings.smtp_port,
                "use_tls": app_settings.smtp_tls,
                "from_email": app_settings.emails_from_email or "未配置",
            },
        }
        

        
        return backend_config
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取后端配置失败: {str(e)}"
        )


@router.get("/health", summary="配置健康检查")
async def config_health_check() -> Dict[str, Any]:
    """
    配置系统健康检查
    
    Returns:
        Dict[str, Any]: 健康检查结果
    """
    try:
        health_status = {
            "status": "healthy",
            "timestamp": None,
            "checks": {
                "app_settings": {
                    "status": "ok",
                    "details": "FastAPI配置正常"
                },
                "database": {
                    "status": "ok" if app_settings.database_url else "error",
                    "details": "数据库配置正常" if app_settings.database_url else "数据库未配置"
                },
                "upload_dir": {
                    "status": "ok" if Path(app_settings.upload_dir).exists() else "warning",
                    "details": "上传目录存在" if Path(app_settings.upload_dir).exists() else "上传目录不存在"
                },
                "log_dir": {
                    "status": "ok" if Path(app_settings.log_file).parent.exists() else "warning",
                    "details": "日志目录存在" if Path(app_settings.log_file).parent.exists() else "日志目录不存在"
                }
            }
        }
        
        # 检查是否有错误
        has_errors = any(check["status"] == "error" for check in health_status["checks"].values())
        has_warnings = any(check["status"] == "warning" for check in health_status["checks"].values())
        
        if has_errors:
            health_status["status"] = "unhealthy"
        elif has_warnings:
            health_status["status"] = "degraded"
        
        # 添加时间戳
        from datetime import datetime
        health_status["timestamp"] = datetime.now().isoformat()
        
        return health_status
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e),
            "checks": {}
        }


@router.get("/validation", summary="配置验证")
async def validate_config() -> Dict[str, Any]:
    """
    验证当前配置
    
    Returns:
        Dict[str, Any]: 验证结果
    """
    try:
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": [],
            "info": []
        }
        
        # 基础配置验证
        if not app_settings.project_name:
            validation_result["errors"].append("项目名称未配置")
        
        if not app_settings.secret_key or app_settings.secret_key == "your-secret-key-here-change-in-production":
            if app_settings.environment == "production":
                validation_result["errors"].append("生产环境必须设置安全的SECRET_KEY")
            else:
                validation_result["warnings"].append("使用默认SECRET_KEY，生产环境请更改")
        
        if not app_settings.database_url:
            validation_result["errors"].append("数据库URL未配置")
        
        # 目录验证
        upload_path = Path(app_settings.upload_dir)
        if not upload_path.exists():
            validation_result["warnings"].append(f"上传目录不存在: {app_settings.upload_dir}")
        
        log_path = Path(app_settings.log_file).parent
        if not log_path.exists():
            validation_result["warnings"].append(f"日志目录不存在: {log_path}")
        
        # 生产环境特殊检查
        if app_settings.environment == "production":
            if app_settings.debug:
                validation_result["errors"].append("生产环境不应启用调试模式")
            
            if app_settings.log_level == 'DEBUG':
                validation_result["warnings"].append("生产环境建议使用INFO或更高日志级别")
        
        validation_result["info"].append("配置验证完成")
        
        # 设置总体验证状态
        validation_result["valid"] = len(validation_result["errors"]) == 0
        
        return validation_result
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"配置验证失败: {str(e)}"
        )


@router.get("/env-vars", summary="获取环境变量配置")
async def get_env_vars() -> Dict[str, Any]:
    """
    获取环境变量配置（用于生成.env文件）
    
    Returns:
        Dict[str, Any]: 环境变量配置
    """
    try:
        env_vars = {
            "backend": {
                "DATABASE_URL": "postgresql://user:password@localhost:5432/pmc_db",
                "SECRET_KEY": "your-secret-key-here",
                "ENVIRONMENT": "development",
                "DEBUG": "true",
                "LOG_LEVEL": "INFO",
                "REDIS_URL": "redis://localhost:6379/0",
                "SMTP_HOST": "",
                "SMTP_PORT": "587",
                "SMTP_USER": "",
                "SMTP_PASSWORD": "",
                "EMAILS_FROM_EMAIL": "",
            },
            "frontend": {
                "REACT_APP_API_BASE_URL": "http://localhost:8000",
                "REACT_APP_API_VERSION": "/api/v1",
                "REACT_APP_API_TIMEOUT": "30000",
                "REACT_APP_ENABLE_MOCK": "false",
                "REACT_APP_ENABLE_ANALYTICS": "false",
                "REACT_APP_PRIMARY_COLOR": "#1890ff",
                "REACT_APP_LAYOUT": "side",
                "REACT_APP_PAGE_SIZE": "20",
                "REACT_APP_MAX_FILE_SIZE": "10485760",
            }
        }
        
        # 基于当前配置生成环境变量示例
        env_vars["note"] = "这些是环境变量的示例值，请根据实际需要修改"
        
        return env_vars
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取环境变量配置失败: {str(e)}"
        )