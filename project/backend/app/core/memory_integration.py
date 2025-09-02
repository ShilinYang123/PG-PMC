#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PMC项目Memory集成模块
与mcp-knowledge-graph的集成配置
作者：雨俊
日期：2025-01-27
"""

import json
import os
import logging
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

# 配置日志
logger = logging.getLogger(__name__)

class MemoryIntegration:
    """
    PMC项目Memory集成类
    负责与mcp-knowledge-graph的数据交互
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        初始化Memory集成
        
        Args:
            config: 配置字典
        """
        self.config = config or self._load_default_config()
        self.memory_path = Path(self.config['memory_path'])
        self.backup_path = Path(self.config['backup_path'])
        
        # 确保目录存在
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        self.backup_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Memory集成初始化完成: {self.memory_path}")
    
    def _load_default_config(self) -> Dict:
        """
        加载默认配置
        
        Returns:
            默认配置字典
        """
        return {
            'memory_path': 'S:/PG-PMC/tools/MCP/servers/mcp-knowledge-graph/.aim/memory.jsonl',
            'backup_path': 'S:/PG-PMC/data/database/Memory-backup',
            'max_memory_size': 50 * 1024 * 1024,  # 50MB
            'backup_interval': 24 * 60 * 60,  # 24小时
            'enable_auto_backup': True,
            'enable_compression': False
        }
    
    def _create_aim_entry(self, entry_type: str, data: Dict) -> Dict:
        """
        创建符合mcp-knowledge-graph格式的条目
        
        Args:
            entry_type: 条目类型 ('entity', 'relation', 'observation')
            data: 数据字典
            
        Returns:
            格式化的条目
        """
        base_entry = {
            'type': entry_type,
            'timestamp': datetime.now().isoformat(),
            'source': 'PMC-backend',
            '_aim': True
        }
        
        base_entry.update(data)
        return base_entry
    
    async def store_entity(self, entity_id: str, name: str, entity_type: str, 
                          observations: List[str] = None, metadata: Dict = None) -> bool:
        """
        存储实体到Memory
        
        Args:
            entity_id: 实体ID
            name: 实体名称
            entity_type: 实体类型
            observations: 观察记录列表
            metadata: 元数据
            
        Returns:
            是否成功存储
        """
        try:
            entity_data = {
                'id': entity_id,
                'name': name,
                'entityType': entity_type,
                'observations': observations or [],
                'metadata': metadata or {}
            }
            
            entry = self._create_aim_entry('entity', entity_data)
            await self._append_to_memory(entry)
            
            logger.info(f"成功存储实体: {entity_id} ({name})")
            return True
            
        except Exception as e:
            logger.error(f"存储实体失败 {entity_id}: {e}")
            return False
    
    async def store_relation(self, from_id: str, to_id: str, relation_type: str, 
                           metadata: Dict = None) -> bool:
        """
        存储关系到Memory
        
        Args:
            from_id: 源实体ID
            to_id: 目标实体ID
            relation_type: 关系类型
            metadata: 元数据
            
        Returns:
            是否成功存储
        """
        try:
            relation_data = {
                'from': from_id,
                'to': to_id,
                'relationType': relation_type,
                'metadata': metadata or {}
            }
            
            entry = self._create_aim_entry('relation', relation_data)
            await self._append_to_memory(entry)
            
            logger.info(f"成功存储关系: {from_id} -> {to_id} ({relation_type})")
            return True
            
        except Exception as e:
            logger.error(f"存储关系失败 {from_id}->{to_id}: {e}")
            return False
    
    async def store_observation(self, entity_id: str, observation: str, 
                              observation_type: str = 'general') -> bool:
        """
        存储观察记录到Memory
        
        Args:
            entity_id: 实体ID
            observation: 观察内容
            observation_type: 观察类型
            
        Returns:
            是否成功存储
        """
        try:
            observation_data = {
                'entityId': entity_id,
                'observation': observation,
                'observationType': observation_type
            }
            
            entry = self._create_aim_entry('observation', observation_data)
            await self._append_to_memory(entry)
            
            logger.info(f"成功存储观察记录: {entity_id}")
            return True
            
        except Exception as e:
            logger.error(f"存储观察记录失败 {entity_id}: {e}")
            return False
    
    async def _append_to_memory(self, entry: Dict) -> None:
        """
        追加条目到Memory文件
        
        Args:
            entry: 要追加的条目
        """
        try:
            # 检查文件大小
            if self.memory_path.exists():
                file_size = self.memory_path.stat().st_size
                if file_size > self.config['max_memory_size']:
                    await self._rotate_memory_file()
            
            # 追加到文件
            with open(self.memory_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
                
        except Exception as e:
            logger.error(f"追加到Memory文件失败: {e}")
            raise
    
    async def _rotate_memory_file(self) -> None:
        """
        轮转Memory文件
        """
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = self.backup_path / f"Memory_backup_{timestamp}.jsonl"
            
            # 移动当前文件到备份目录
            self.memory_path.rename(backup_file)
            
            # 创建新的Memory文件头
            header = self._create_aim_entry('_aim', {
                'source': 'mcp-knowledge-graph',
                'rotated_from': str(backup_file),
                'rotation_date': datetime.now().isoformat()
            })
            
            with open(self.memory_path, 'w', encoding='utf-8') as f:
                f.write(json.dumps(header, ensure_ascii=False) + '\n')
            
            logger.info(f"Memory文件轮转完成: {backup_file}")
            
        except Exception as e:
            logger.error(f"Memory文件轮转失败: {e}")
            raise
    
    async def search_entities(self, query: str, entity_type: str = None) -> List[Dict]:
        """
        搜索实体
        
        Args:
            query: 搜索查询
            entity_type: 实体类型过滤
            
        Returns:
            匹配的实体列表
        """
        try:
            entities = []
            
            if not self.memory_path.exists():
                return entities
            
            with open(self.memory_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        
                        if entry.get('type') == 'entity':
                            # 检查实体类型过滤
                            if entity_type and entry.get('entityType') != entity_type:
                                continue
                            
                            # 检查查询匹配
                            name = entry.get('name', '').lower()
                            observations = ' '.join(entry.get('observations', [])).lower()
                            
                            if (query.lower() in name or 
                                query.lower() in observations or
                                query.lower() in entry.get('id', '').lower()):
                                entities.append(entry)
                                
                    except json.JSONDecodeError:
                        continue
            
            logger.info(f"搜索实体完成: 查询='{query}', 结果={len(entities)}个")
            return entities
            
        except Exception as e:
            logger.error(f"搜索实体失败: {e}")
            return []
    
    async def get_entity_relations(self, entity_id: str) -> List[Dict]:
        """
        获取实体的所有关系
        
        Args:
            entity_id: 实体ID
            
        Returns:
            关系列表
        """
        try:
            relations = []
            
            if not self.memory_path.exists():
                return relations
            
            with open(self.memory_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        
                        if (entry.get('type') == 'relation' and 
                            (entry.get('from') == entity_id or entry.get('to') == entity_id)):
                            relations.append(entry)
                            
                    except json.JSONDecodeError:
                        continue
            
            logger.info(f"获取实体关系完成: {entity_id}, 关系={len(relations)}个")
            return relations
            
        except Exception as e:
            logger.error(f"获取实体关系失败: {e}")
            return []
    
    async def get_memory_stats(self) -> Dict:
        """
        获取Memory统计信息
        
        Returns:
            统计信息字典
        """
        try:
            stats = {
                'file_exists': self.memory_path.exists(),
                'file_size': 0,
                'total_entries': 0,
                'entities': 0,
                'relations': 0,
                'observations': 0,
                'last_modified': None
            }
            
            if self.memory_path.exists():
                file_stat = self.memory_path.stat()
                stats['file_size'] = file_stat.st_size
                stats['last_modified'] = datetime.fromtimestamp(file_stat.st_mtime).isoformat()
                
                with open(self.memory_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            entry = json.loads(line.strip())
                            stats['total_entries'] += 1
                            
                            entry_type = entry.get('type')
                            if entry_type == 'entity':
                                stats['entities'] += 1
                            elif entry_type == 'relation':
                                stats['relations'] += 1
                            elif entry_type == 'observation':
                                stats['observations'] += 1
                                
                        except json.JSONDecodeError:
                            continue
            
            return stats
            
        except Exception as e:
            logger.error(f"获取Memory统计失败: {e}")
            return {}
    
    async def create_backup(self) -> str:
        """
        创建Memory备份
        
        Returns:
            备份文件路径
        """
        try:
            if not self.memory_path.exists():
                raise FileNotFoundError("Memory文件不存在")
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = self.backup_path / f"Memory_manual_backup_{timestamp}.jsonl"
            
            # 复制文件
            import shutil
            shutil.copy2(self.memory_path, backup_file)
            
            logger.info(f"创建Memory备份完成: {backup_file}")
            return str(backup_file)
            
        except Exception as e:
            logger.error(f"创建Memory备份失败: {e}")
            raise


# 全局Memory集成实例
_memory_integration = None

def get_memory_integration() -> MemoryIntegration:
    """
    获取全局Memory集成实例
    
    Returns:
        MemoryIntegration实例
    """
    global _memory_integration
    if _memory_integration is None:
        _memory_integration = MemoryIntegration()
    return _memory_integration


# 便捷函数
async def store_project_entity(project_name: str, description: str, 
                              metadata: Dict = None) -> bool:
    """
    存储项目实体
    
    Args:
        project_name: 项目名称
        description: 项目描述
        metadata: 元数据
        
    Returns:
        是否成功存储
    """
    memory = get_memory_integration()
    entity_id = f"project_{project_name.lower().replace(' ', '_')}"
    
    return await memory.store_entity(
        entity_id=entity_id,
        name=project_name,
        entity_type='project',
        observations=[description],
        metadata=metadata
    )


async def store_task_entity(task_id: str, task_title: str, task_description: str,
                           project_id: str = None, metadata: Dict = None) -> bool:
    """
    存储任务实体
    
    Args:
        task_id: 任务ID
        task_title: 任务标题
        task_description: 任务描述
        project_id: 关联项目ID
        metadata: 元数据
        
    Returns:
        是否成功存储
    """
    memory = get_memory_integration()
    
    # 存储任务实体
    success = await memory.store_entity(
        entity_id=task_id,
        name=task_title,
        entity_type='task',
        observations=[task_description],
        metadata=metadata
    )
    
    # 如果有项目ID，创建关系
    if success and project_id:
        await memory.store_relation(
            from_id=project_id,
            to_id=task_id,
            relation_type='contains'
        )
    
    return success


if __name__ == '__main__':
    # 测试代码
    async def test_memory_integration():
        memory = MemoryIntegration()
        
        # 测试存储实体
        await memory.store_entity(
            entity_id='test_entity_1',
            name='测试实体',
            entity_type='test',
            observations=['这是一个测试实体'],
            metadata={'created_by': 'test'}
        )
        
        # 测试搜索
        results = await memory.search_entities('测试')
        print(f"搜索结果: {len(results)}个")
        
        # 测试统计
        stats = await memory.get_memory_stats()
        print(f"Memory统计: {stats}")
    
    asyncio.run(test_memory_integration())