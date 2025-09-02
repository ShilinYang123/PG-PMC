#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Memory系统集成测试脚本
测试PMC项目与mcp-knowledge-graph的集成功能
作者：雨俊
日期：2025-01-27
"""

import asyncio
import json
import requests
import sys
import os
from datetime import datetime
from pathlib import Path

# 添加项目路径
sys.path.append(str(Path(__file__).parent / "project" / "backend"))

from app.core.memory_integration import get_memory_integration, store_project_entity, store_task_entity
from app.core.logging import get_logger

logger = get_logger(__name__)

# API基础URL
API_BASE_URL = "http://localhost:8000/api/v1"

class MemoryIntegrationTester:
    """Memory系统集成测试器"""
    
    def __init__(self):
        self.test_results = []
        self.memory = None
    
    async def setup(self):
        """测试环境设置"""
        try:
            self.memory = get_memory_integration()
            logger.info("Memory集成测试环境设置完成")
            return True
        except Exception as e:
            logger.error(f"测试环境设置失败: {e}")
            return False
    
    def log_test_result(self, test_name: str, success: bool, message: str, data=None):
        """记录测试结果"""
        result = {
            "test_name": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        self.test_results.append(result)
        
        status = "✅ 通过" if success else "❌ 失败"
        print(f"{status} {test_name}: {message}")
        
        if data:
            print(f"   数据: {json.dumps(data, ensure_ascii=False, indent=2)}")
    
    async def test_memory_stats(self):
        """测试Memory统计信息"""
        try:
            stats = await self.memory.get_memory_stats()
            self.log_test_result(
                "Memory统计信息",
                True,
                f"获取统计信息成功，文件存在: {stats.get('file_exists', False)}",
                stats
            )
            return True
        except Exception as e:
            self.log_test_result("Memory统计信息", False, f"获取统计信息失败: {e}")
            return False
    
    async def test_store_project_entity(self):
        """测试存储项目实体"""
        try:
            success = await store_project_entity(
                project_name="PMC测试项目",
                description="这是一个用于测试Memory集成的PMC项目",
                metadata={
                    "version": "1.0.0",
                    "created_by": "雨俊",
                    "test_mode": True
                }
            )
            
            self.log_test_result(
                "存储项目实体",
                success,
                "项目实体存储成功" if success else "项目实体存储失败",
                {"project_name": "PMC测试项目"}
            )
            return success
        except Exception as e:
            self.log_test_result("存储项目实体", False, f"存储项目实体失败: {e}")
            return False
    
    async def test_store_task_entity(self):
        """测试存储任务实体"""
        try:
            success = await store_task_entity(
                task_id="test-task-001",
                task_title="Memory集成测试任务",
                task_description="测试PMC项目与mcp-knowledge-graph的集成功能",
                project_id="project_pmc测试项目",
                metadata={
                    "priority": "high",
                    "assigned_to": "雨俊",
                    "test_mode": True
                }
            )
            
            self.log_test_result(
                "存储任务实体",
                success,
                "任务实体存储成功" if success else "任务实体存储失败",
                {"task_id": "test-task-001"}
            )
            return success
        except Exception as e:
            self.log_test_result("存储任务实体", False, f"存储任务实体失败: {e}")
            return False
    
    async def test_search_entities(self):
        """测试搜索实体"""
        try:
            # 搜索项目实体
            projects = await self.memory.search_entities(query="PMC", entity_type="project")
            
            # 搜索任务实体
            tasks = await self.memory.search_entities(query="测试", entity_type="task")
            
            self.log_test_result(
                "搜索实体",
                True,
                f"搜索完成，找到 {len(projects)} 个项目，{len(tasks)} 个任务",
                {
                    "projects_count": len(projects),
                    "tasks_count": len(tasks),
                    "projects": projects[:2],  # 只显示前2个
                    "tasks": tasks[:2]  # 只显示前2个
                }
            )
            return True
        except Exception as e:
            self.log_test_result("搜索实体", False, f"搜索实体失败: {e}")
            return False
    
    async def test_store_observation(self):
        """测试存储观察记录"""
        try:
            success = await self.memory.store_observation(
                entity_id="test-task-001",
                observation="任务进展顺利，Memory集成功能正常工作",
                observation_type="progress_update"
            )
            
            self.log_test_result(
                "存储观察记录",
                success,
                "观察记录存储成功" if success else "观察记录存储失败",
                {"entity_id": "test-task-001"}
            )
            return success
        except Exception as e:
            self.log_test_result("存储观察记录", False, f"存储观察记录失败: {e}")
            return False
    
    def test_api_health_check(self):
        """测试API健康检查"""
        try:
            response = requests.get(f"{API_BASE_URL}/Memory/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.log_test_result(
                    "API健康检查",
                    data.get('success', False),
                    data.get('message', '未知状态'),
                    data.get('data')
                )
                return data.get('success', False)
            else:
                self.log_test_result(
                    "API健康检查",
                    False,
                    f"HTTP状态码: {response.status_code}"
                )
                return False
        except Exception as e:
            self.log_test_result("API健康检查", False, f"API请求失败: {e}")
            return False
    
    def test_api_memory_stats(self):
        """测试API Memory统计"""
        try:
            response = requests.get(f"{API_BASE_URL}/Memory/stats", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.log_test_result(
                    "API Memory统计",
                    True,
                    f"获取统计信息成功，总条目: {data.get('total_entries', 0)}",
                    data
                )
                return True
            else:
                self.log_test_result(
                    "API Memory统计",
                    False,
                    f"HTTP状态码: {response.status_code}"
                )
                return False
        except Exception as e:
            self.log_test_result("API Memory统计", False, f"API请求失败: {e}")
            return False
    
    def test_api_create_project(self):
        """测试API创建项目"""
        try:
            project_data = {
                "project_name": "API测试项目",
                "description": "通过API创建的测试项目",
                "metadata": {
                    "created_via": "api",
                    "test_mode": True
                }
            }
            
            response = requests.post(
                f"{API_BASE_URL}/Memory/projects",
                json=project_data,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.log_test_result(
                    "API创建项目",
                    data.get('success', False),
                    data.get('message', '未知状态'),
                    data.get('data')
                )
                return data.get('success', False)
            else:
                self.log_test_result(
                    "API创建项目",
                    False,
                    f"HTTP状态码: {response.status_code}"
                )
                return False
        except Exception as e:
            self.log_test_result("API创建项目", False, f"API请求失败: {e}")
            return False
    
    async def test_backup_functionality(self):
        """测试备份功能"""
        try:
            backup_file = await self.memory.create_backup()
            
            # 检查备份文件是否存在
            backup_exists = os.path.exists(backup_file)
            
            self.log_test_result(
                "备份功能",
                backup_exists,
                f"备份创建成功: {backup_file}" if backup_exists else "备份文件不存在",
                {"backup_file": backup_file}
            )
            return backup_exists
        except Exception as e:
            self.log_test_result("备份功能", False, f"备份创建失败: {e}")
            return False
    
    async def run_all_tests(self):
        """运行所有测试"""
        print("\n" + "="*60)
        print("🚀 开始Memory系统集成测试")
        print("="*60)
        
        # 设置测试环境
        if not await self.setup():
            print("❌ 测试环境设置失败，终止测试")
            return
        
        # 核心功能测试
        print("\n📋 核心功能测试:")
        await self.test_memory_stats()
        await self.test_store_project_entity()
        await self.test_store_task_entity()
        await self.test_search_entities()
        await self.test_store_observation()
        await self.test_backup_functionality()
        
        # API接口测试
        print("\n🌐 API接口测试:")
        self.test_api_health_check()
        self.test_api_memory_stats()
        self.test_api_create_project()
        
        # 生成测试报告
        self.generate_test_report()
    
    def generate_test_report(self):
        """生成测试报告"""
        print("\n" + "="*60)
        print("📊 测试报告")
        print("="*60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"总测试数: {total_tests}")
        print(f"通过: {passed_tests} ✅")
        print(f"失败: {failed_tests} ❌")
        print(f"成功率: {(passed_tests/total_tests*100):.1f}%")
        
        if failed_tests > 0:
            print("\n❌ 失败的测试:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['test_name']}: {result['message']}")
        
        # 保存详细报告
        report_file = f"memory_integration_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump({
                "summary": {
                    "total_tests": total_tests,
                    "passed_tests": passed_tests,
                    "failed_tests": failed_tests,
                    "success_rate": round(passed_tests/total_tests*100, 1)
                },
                "test_results": self.test_results,
                "generated_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
        
        print(f"\n📄 详细报告已保存到: {report_file}")
        print("="*60)

async def main():
    """主函数"""
    tester = MemoryIntegrationTester()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())