#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PMC全流程管理系统 - 后端应用配置
简化的配置管理，使用.env文件和环境变量
"""

from typing import List, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """PMC全流程管理系统配置类"""
    
    # 项目基本信息
    PROJECT_NAME: str = "PMC全流程管理系统"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "PMC全流程管理系统 - 生产协调与项目管理平台"
    API_V1_STR: str = "/api/v1"
    
    # 服务器配置
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = "sqlite:///./pmc.db"
    
    # Redis配置
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_SOCKET_TIMEOUT: int = 5
    REDIS_SOCKET_CONNECT_TIMEOUT: int = 5
    
    # 安全配置
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS配置
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8080,http://127.0.0.1:3000,http://127.0.0.1:8080"
    
    # 文件上传配置
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE: int = 10485760  # 10MB
    ALLOWED_EXTENSIONS: str = ".jpg,.jpeg,.png,.gif,.bmp,.webp,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.json,.xml,.zip,.rar,.7z"
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/pmc.log"
    
    # 分页配置
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # SMTP邮件配置
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_TLS: bool = True
    EMAILS_FROM_EMAIL: str = "noreply@pmc.com"
    EMAILS_FROM_NAME: str = "PMC全流程管理系统"
    
    # 环境配置
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # 缓存配置
    CACHE_TIMEOUT: int = 300
    CACHE_TTL: int = 3600
    
    # 限流配置
    ENABLE_RATE_LIMIT: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60
    RATE_LIMIT_CALLS: int = 100
    RATE_LIMIT_PERIOD: int = 60
    
    # 认证配置
    ENABLE_AUTH: bool = True
    
    # 微信配置
    WECHAT_APP_ID: str = ""
    WECHAT_APP_SECRET: str = ""
    WECHAT_TOKEN: str = ""
    WECHAT_ENCODING_AES_KEY: str = ""
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
    
    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        """兼容性属性"""
        return self.DATABASE_URL
    
    @property
    def BACKEND_CORS_ORIGINS(self) -> List[str]:
        """解析CORS来源"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
    
    @property
    def ALLOWED_EXTENSIONS_LIST(self) -> List[str]:
        """解析允许的文件扩展名"""
        return [ext.strip() for ext in self.ALLOWED_EXTENSIONS.split(",") if ext.strip()]
    

    
    def is_development(self) -> bool:
        """是否为开发环境"""
        return self.ENVIRONMENT.lower() in ['development', 'dev', 'local']
    
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.ENVIRONMENT.lower() in ['production', 'prod']
    
    def is_testing(self) -> bool:
        """是否为测试环境"""
        return self.ENVIRONMENT.lower() in ['testing', 'test']


# 创建配置实例
settings = Settings()

# 确保必要的目录存在
def ensure_directories():
    """确保必要的目录存在"""
    directories = [
        settings.UPLOAD_DIR,
        Path(settings.LOG_FILE).parent,
        "static"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)

# 初始化目录
ensure_directories()

# 配置验证
def validate_config():
    """验证配置"""
    errors = []
    warnings = []
    
    # 检查必需配置
    if not settings.SECRET_KEY or settings.SECRET_KEY == "your-secret-key-here-change-in-production":
        if settings.is_production():
            errors.append("生产环境必须设置安全的SECRET_KEY")
        else:
            warnings.append("使用默认SECRET_KEY，生产环境请更改")
    
    if not settings.SQLALCHEMY_DATABASE_URI:
        errors.append("数据库URL未配置")
    
    # 检查上传目录
    upload_path = Path(settings.UPLOAD_DIR)
    if not upload_path.exists():
        warnings.append(f"上传目录不存在，将自动创建: {settings.UPLOAD_DIR}")
        upload_path.mkdir(parents=True, exist_ok=True)
    
    # 生产环境特殊检查
    if settings.is_production():
        if settings.DEBUG:
            errors.append("生产环境不应启用调试模式")
        
        if settings.LOG_LEVEL == 'DEBUG':
            warnings.append("生产环境建议使用INFO或更高日志级别")
    
    return {'errors': errors, 'warnings': warnings}

# 执行配置验证
validation_result = validate_config()
if validation_result['errors']:
    print("配置错误:")
    for error in validation_result['errors']:
        print(f"  - {error}")

if validation_result['warnings']:
    print("配置警告:")
    for warning in validation_result['warnings']:
        print(f"  - {warning}")

# 导出常用配置函数
def get_database_url() -> str:
    """获取数据库URL"""
    return settings.SQLALCHEMY_DATABASE_URI

def get_redis_url() -> str:
    """获取Redis URL"""
    return settings.REDIS_URL

def get_secret_key() -> str:
    """获取密钥"""
    return settings.SECRET_KEY

def is_debug() -> bool:
    """是否为调试模式"""
    return settings.DEBUG