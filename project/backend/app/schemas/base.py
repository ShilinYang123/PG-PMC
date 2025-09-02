from typing import Any, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar('T')

class BaseResponse(BaseModel, Generic[T]):
    """基础响应模型"""
    success: bool = Field(True, description="请求是否成功")
    message: str = Field("", description="响应消息")
    code: int = Field(200, description="响应状态码")
    data: Optional[T] = Field(None, description="响应数据")
    
    class Config:
        from_attributes = True
        json_encoders = {
            # 可以在这里添加自定义编码器
        }

class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应模型"""
    items: List[T] = Field([], description="数据列表")
    total: int = Field(0, description="总数量")
    page: int = Field(1, description="当前页码")
    size: int = Field(10, description="每页大小")
    pages: int = Field(0, description="总页数")
    has_next: bool = Field(False, description="是否有下一页")
    has_prev: bool = Field(False, description="是否有上一页")
    
    class Config:
        from_attributes = True

class ErrorResponse(BaseModel):
    """错误响应模型"""
    success: bool = Field(False, description="请求是否成功")
    message: str = Field("", description="错误消息")
    code: int = Field(400, description="错误状态码")
    error_type: Optional[str] = Field(None, description="错误类型")
    details: Optional[Any] = Field(None, description="错误详情")
    
    class Config:
        from_attributes = True

class SuccessResponse(BaseModel):
    """成功响应模型"""
    success: bool = Field(True, description="请求是否成功")
    message: str = Field("操作成功", description="成功消息")
    code: int = Field(200, description="响应状态码")
    data: Optional[Any] = Field(None, description="响应数据")
    
    class Config:
        from_attributes = True

class StatusResponse(BaseModel):
    """状态响应模型"""
    status: str = Field("", description="状态")
    message: str = Field("", description="状态消息")
    timestamp: Optional[str] = Field(None, description="时间戳")
    
    class Config:
        from_attributes = True

class ValidationErrorResponse(BaseModel):
    """验证错误响应模型"""
    success: bool = Field(False, description="请求是否成功")
    message: str = Field("验证失败", description="错误消息")
    code: int = Field(422, description="错误状态码")
    errors: List[dict] = Field([], description="验证错误详情")
    
    class Config:
        from_attributes = True

class ListResponse(BaseModel, Generic[T]):
    """列表响应模型"""
    items: List[T] = Field([], description="数据列表")
    count: int = Field(0, description="数据数量")
    
    class Config:
        from_attributes = True

class CreateResponse(BaseModel):
    """创建响应模型"""
    success: bool = Field(True, description="创建是否成功")
    message: str = Field("创建成功", description="响应消息")
    id: Optional[int] = Field(None, description="创建的记录ID")
    data: Optional[Any] = Field(None, description="创建的数据")
    
    class Config:
        from_attributes = True

class UpdateResponse(BaseModel):
    """更新响应模型"""
    success: bool = Field(True, description="更新是否成功")
    message: str = Field("更新成功", description="响应消息")
    data: Optional[Any] = Field(None, description="更新后的数据")
    
    class Config:
        from_attributes = True

class DeleteResponse(BaseModel):
    """删除响应模型"""
    success: bool = Field(True, description="删除是否成功")
    message: str = Field("删除成功", description="响应消息")
    
    class Config:
        from_attributes = True