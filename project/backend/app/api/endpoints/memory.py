#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Memory管理API端点
提供Memory系统的REST API接口
作者：雨俊
日期：2025-01-27
"""

from typing import List, Dict, Optional, Any
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
from datetime import datetime

from app.core.memory_integration import get_memory_integration, store_project_entity, store_task_entity
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()

# Pydantic模型定义
class EntityCreate(BaseModel):
    """创建实体请求模型"""
    entity_id: str = Field(..., description="实体ID")
    name: str = Field(..., description="实体名称")
    entity_type: str = Field(..., description="实体类型")
    observations: List[str] = Field(default=[], description="观察记录列表")
    metadata: Dict[str, Any] = Field(default={}, description="元数据")

class RelationCreate(BaseModel):
    """创建关系请求模型"""
    from_id: str = Field(..., description="源实体ID")
    to_id: str = Field(..., description="目标实体ID")
    relation_type: str = Field(..., description="关系类型")
    metadata: Dict[str, Any] = Field(default={}, description="元数据")

class ObservationCreate(BaseModel):
    """创建观察记录请求模型"""
    entity_id: str = Field(..., description="实体ID")
    observation: str = Field(..., description="观察内容")
    observation_type: str = Field(default="general", description="观察类型")

class ProjectCreate(BaseModel):
    """创建项目请求模型"""
    project_name: str = Field(..., description="项目名称")
    description: str = Field(..., description="项目描述")
    metadata: Dict[str, Any] = Field(default={}, description="元数据")

class TaskCreate(BaseModel):
    """创建任务请求模型"""
    task_id: str = Field(..., description="任务ID")
    task_title: str = Field(..., description="任务标题")
    task_description: str = Field(..., description="任务描述")
    project_id: Optional[str] = Field(None, description="关联项目ID")
    metadata: Dict[str, Any] = Field(default={}, description="元数据")

class MemoryStats(BaseModel):
    """Memory统计信息模型"""
    file_exists: bool
    file_size: int
    total_entries: int
    entities: int
    relations: int
    observations: int
    last_modified: Optional[str]

class ApiResponse(BaseModel):
    """API响应模型"""
    success: bool
    message: str
    data: Optional[Any] = None

@router.get("/stats", response_model=MemoryStats, summary="获取Memory统计信息")
async def get_memory_stats():
    """
    获取Memory系统的统计信息
    
    Returns:
        Memory统计信息
    """
    try:
        memory = get_memory_integration()
        stats = await memory.get_memory_stats()
        
        logger.info("获取Memory统计信息成功")
    return MemoryStats(**stats)
except Exception as e:
    logger.error(f"获取Memory统计信息失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")

@router.post("/entities", response_model=ApiResponse, summary="创建实体")
async def create_entity(entity: EntityCreate):
    """
    创建新的实体
    
    Args:
        entity: 实体创建信息
        
    Returns:
        创建结果
    """
    try:
        memory = get_memory_integration()
        success = await memory.store_entity(
            entity_id=entity.entity_id,
            name=entity.name,
            entity_type=entity.entity_type,
            observations=entity.observations,
            metadata=entity.metadata
        )
        
        if success:
            logger.info(f"创建实体成功: {entity.entity_id}")
            return ApiResponse(
                success=True,
                message=f"实体 '{entity.name}' 创建成功",
                data={"entity_id": entity.entity_id}
            )
        else:
            raise HTTPException(status_code=400, detail="实体创建失败")
            
    except Exception as e:
        logger.error(f"创建实体失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建实体失败: {str(e)}")

@router.post("/relations", response_model=ApiResponse, summary="创建关系")
async def create_relation(relation: RelationCreate):
    """
    创建实体间的关系
    
    Args:
        relation: 关系创建信息
        
    Returns:
        创建结果
    """
    try:
        memory = get_memory_integration()
        success = await memory.store_relation(
            from_id=relation.from_id,
            to_id=relation.to_id,
            relation_type=relation.relation_type,
            metadata=relation.metadata
        )
        
        if success:
            logger.info(f"创建关系成功: {relation.from_id} -> {relation.to_id}")
            return ApiResponse(
                success=True,
                message=f"关系 '{relation.relation_type}' 创建成功",
                data={
                    "from_id": relation.from_id,
                    "to_id": relation.to_id,
                    "relation_type": relation.relation_type
                }
            )
        else:
            raise HTTPException(status_code=400, detail="关系创建失败")
            
    except Exception as e:
        logger.error(f"创建关系失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建关系失败: {str(e)}")

@router.post("/observations", response_model=ApiResponse, summary="添加观察记录")
async def create_observation(observation: ObservationCreate):
    """
    为实体添加观察记录
    
    Args:
        observation: 观察记录信息
        
    Returns:
        添加结果
    """
    try:
        memory = get_memory_integration()
        success = await memory.store_observation(
            entity_id=observation.entity_id,
            observation=observation.observation,
            observation_type=observation.observation_type
        )
        
        if success:
            logger.info(f"添加观察记录成功: {observation.entity_id}")
            return ApiResponse(
                success=True,
                message="观察记录添加成功",
                data={
                    "entity_id": observation.entity_id,
                    "observation_type": observation.observation_type
                }
            )
        else:
            raise HTTPException(status_code=400, detail="观察记录添加失败")
            
    except Exception as e:
        logger.error(f"添加观察记录失败: {e}")
        raise HTTPException(status_code=500, detail=f"添加观察记录失败: {str(e)}")

@router.get("/entities/search", response_model=ApiResponse, summary="搜索实体")
async def search_entities(
    query: str = Query(..., description="搜索查询"),
    entity_type: Optional[str] = Query(None, description="实体类型过滤")
):
    """
    搜索实体
    
    Args:
        query: 搜索查询字符串
        entity_type: 实体类型过滤（可选）
        
    Returns:
        搜索结果
    """
    try:
        memory = get_memory_integration()
        entities = await memory.search_entities(query=query, entity_type=entity_type)
        
        logger.info(f"搜索实体完成: 查询='{query}', 结果={len(entities)}个")
        return ApiResponse(
            success=True,
            message=f"找到 {len(entities)} 个匹配的实体",
            data={
                "query": query,
                "entity_type": entity_type,
                "count": len(entities),
                "entities": entities
            }
        )
        
    except Exception as e:
        logger.error(f"搜索实体失败: {e}")
        raise HTTPException(status_code=500, detail=f"搜索实体失败: {str(e)}")

@router.get("/entities/{entity_id}/relations", response_model=ApiResponse, summary="获取实体关系")
async def get_entity_relations(entity_id: str):
    """
    获取指定实体的所有关系
    
    Args:
        entity_id: 实体ID
        
    Returns:
        实体关系列表
    """
    try:
        memory = get_memory_integration()
        relations = await memory.get_entity_relations(entity_id)
        
        logger.info(f"获取实体关系完成: {entity_id}, 关系={len(relations)}个")
        return ApiResponse(
            success=True,
            message=f"实体 '{entity_id}' 有 {len(relations)} 个关系",
            data={
                "entity_id": entity_id,
                "count": len(relations),
                "relations": relations
            }
        )
        
    except Exception as e:
        logger.error(f"获取实体关系失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取实体关系失败: {str(e)}")

@router.post("/projects", response_model=ApiResponse, summary="创建项目")
async def create_project(project: ProjectCreate):
    """
    创建项目实体（便捷方法）
    
    Args:
        project: 项目创建信息
        
    Returns:
        创建结果
    """
    try:
        success = await store_project_entity(
            project_name=project.project_name,
            description=project.description,
            metadata=project.metadata
        )
        
        if success:
            entity_id = f"project_{project.project_name.lower().replace(' ', '_')}"
            logger.info(f"创建项目成功: {project.project_name}")
            return ApiResponse(
                success=True,
                message=f"项目 '{project.project_name}' 创建成功",
                data={
                    "project_name": project.project_name,
                    "entity_id": entity_id
                }
            )
        else:
            raise HTTPException(status_code=400, detail="项目创建失败")
            
    except Exception as e:
        logger.error(f"创建项目失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建项目失败: {str(e)}")

@router.post("/tasks", response_model=ApiResponse, summary="创建任务")
async def create_task(task: TaskCreate):
    """
    创建任务实体（便捷方法）
    
    Args:
        task: 任务创建信息
        
    Returns:
        创建结果
    """
    try:
        success = await store_task_entity(
            task_id=task.task_id,
            task_title=task.task_title,
            task_description=task.task_description,
            project_id=task.project_id,
            metadata=task.metadata
        )
        
        if success:
            logger.info(f"创建任务成功: {task.task_id}")
            return ApiResponse(
                success=True,
                message=f"任务 '{task.task_title}' 创建成功",
                data={
                    "task_id": task.task_id,
                    "task_title": task.task_title,
                    "project_id": task.project_id
                }
            )
        else:
            raise HTTPException(status_code=400, detail="任务创建失败")
            
    except Exception as e:
        logger.error(f"创建任务失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建任务失败: {str(e)}")

@router.post("/backup", response_model=ApiResponse, summary="创建备份")
async def create_backup():
    """
    创建Memory数据备份
    
    Returns:
        备份结果
    """
    try:
        memory = get_memory_integration()
        backup_file = await memory.create_backup()
        
        logger.info(f"创建备份成功: {backup_file}")
        return ApiResponse(
            success=True,
            message="Memory数据备份创建成功",
            data={
                "backup_file": backup_file,
                "created_at": datetime.now().isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"创建备份失败: {e}")
        raise HTTPException(status_code=500, detail=f"创建备份失败: {str(e)}")

@router.get("/health", response_model=ApiResponse, summary="Memory系统健康检查")
async def memory_health_check():
    """
    检查Memory系统的健康状态
    
    Returns:
        健康状态信息
    """
    try:
        memory = get_memory_integration()
        stats = await memory.get_memory_stats()
        
        health_status = {
            "status": "healthy" if stats.get('file_exists', False) else "warning",
            "memory_file_exists": stats.get('file_exists', False),
            "total_entries": stats.get('total_entries', 0),
            "file_size_mb": round(stats.get('file_size', 0) / 1024 / 1024, 2),
            "last_check": datetime.now().isoformat()
        }
        
        logger.info("Memory系统健康检查完成")
    return ApiResponse(
        success=True,
        message="Memory系统健康检查完成",
            data=health_status
        )
        
    except Exception as e:
        logger.error(f"Memory系统健康检查失败: {e}")
    return ApiResponse(
        success=False,
        message=f"Memory系统健康检查失败: {str(e)}",
            data={"status": "error", "last_check": datetime.now().isoformat()}
        )