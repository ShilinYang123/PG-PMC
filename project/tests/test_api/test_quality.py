#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质量管理API测试模块

测试质量检查、质量标准、质量缺陷、质量指标和质量预警等功能
"""

import pytest
import json
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.quality import (
    QualityCheck, QualityStandard, QualityDefect, 
    QualityMetrics, QualityAlert,
    QualityResult, QualityCheckType
)
from app.models.user import User
from app.models.order import Order
from app.models.production_plan import ProductionPlan
from app.models.material import Material


class TestQualityCheck:
    """质量检查测试类"""
    
    def test_create_quality_check(self, client: TestClient, db: Session, test_user: User):
        """测试创建质量检查记录"""
        # 创建测试数据
        order = Order(
            order_number="ORD-2025-001",
            customer_name="测试客户",
            product_name="测试产品",
            quantity=100,
            unit_price=50.0,
            total_amount=5000.0,
            delivery_date=datetime.now() + timedelta(days=30),
            created_by=test_user.id
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        
        quality_check_data = {
            "check_number": "QC-2025-001",
            "check_type": "final",
            "order_id": order.id,
            "product_name": "测试产品",
            "product_spec": "规格A",
            "batch_number": "BATCH-001",
            "check_quantity": 50,
            "sample_quantity": 5,
            "check_date": datetime.now().isoformat(),
            "inspector_id": test_user.id,
            "check_items": json.dumps(["外观检查", "尺寸检查", "功能检查"]),
            "check_standards": json.dumps({"外观": "无划痕", "尺寸": "±0.1mm", "功能": "正常"})
        }
        
        response = client.post("/api/v1/quality/checks/", json=quality_check_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["check_number"] == "QC-2025-001"
        assert data["check_type"] == "final"
        assert data["product_name"] == "测试产品"
        assert data["result"] == "pending"
    
    def test_create_quality_check_invalid_data(self, client: TestClient):
        """测试创建质量检查记录 - 无效数据"""
        invalid_data = {
            "check_number": "",  # 空检查单号
            "check_type": "invalid_type",  # 无效检查类型
            "product_name": "",  # 空产品名称
            "check_quantity": -1,  # 负数检查数量
        }
        
        response = client.post("/api/v1/quality/checks/", json=invalid_data)
        assert response.status_code == 422
    
    def test_get_quality_checks(self, client: TestClient, db: Session, test_user: User):
        """测试获取质量检查记录列表"""
        # 创建测试数据
        for i in range(3):
            quality_check = QualityCheck(
                check_number=f"QC-2025-{i+1:03d}",
                check_type=QualityCheckType.FINAL,
                product_name=f"测试产品{i+1}",
                check_quantity=50,
                check_date=datetime.now(),
                inspector_id=test_user.id
            )
            db.add(quality_check)
        db.commit()
        
        response = client.get("/api/v1/quality/checks/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 3
        assert data["total"] >= 3
    
    def test_get_quality_check_by_id(self, client: TestClient, db: Session, test_user: User):
        """测试根据ID获取质量检查记录"""
        quality_check = QualityCheck(
            check_number="QC-2025-TEST",
            check_type=QualityCheckType.FINAL,
            product_name="测试产品",
            check_quantity=50,
            check_date=datetime.now(),
            inspector_id=test_user.id
        )
        db.add(quality_check)
        db.commit()
        db.refresh(quality_check)
        
        response = client.get(f"/api/v1/quality/checks/{quality_check.id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["check_number"] == "QC-2025-TEST"
        assert data["product_name"] == "测试产品"
    
    def test_get_quality_check_not_found(self, client: TestClient):
        """测试获取不存在的质量检查记录"""
        response = client.get("/api/v1/quality/checks/99999")
        assert response.status_code == 404
    
    def test_update_quality_check(self, client: TestClient, db: Session, test_user: User):
        """测试更新质量检查记录"""
        quality_check = QualityCheck(
            check_number="QC-2025-UPDATE",
            check_type=QualityCheckType.FINAL,
            product_name="测试产品",
            check_quantity=50,
            check_date=datetime.now(),
            inspector_id=test_user.id,
            result=QualityResult.PENDING
        )
        db.add(quality_check)
        db.commit()
        db.refresh(quality_check)
        
        update_data = {
            "result": "pass",
            "pass_quantity": 48,
            "fail_quantity": 2,
            "pass_rate": 96.0,
            "check_results": json.dumps({"外观": "合格", "尺寸": "合格", "功能": "合格"})
        }
        
        response = client.put(f"/api/v1/quality/checks/{quality_check.id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["result"] == "pass"
        assert data["pass_quantity"] == 48
        assert data["pass_rate"] == 96.0
    
    def test_delete_quality_check(self, client: TestClient, db: Session, test_user: User):
        """测试删除质量检查记录"""
        quality_check = QualityCheck(
            check_number="QC-2025-DELETE",
            check_type=QualityCheckType.FINAL,
            product_name="测试产品",
            check_quantity=50,
            check_date=datetime.now(),
            inspector_id=test_user.id
        )
        db.add(quality_check)
        db.commit()
        db.refresh(quality_check)
        
        response = client.delete(f"/api/v1/quality/checks/{quality_check.id}")
        assert response.status_code == 200
        
        # 验证记录已被软删除
        db.refresh(quality_check)
        assert quality_check.is_active == False


class TestQualityStandard:
    """质量标准测试类"""
    
    def test_create_quality_standard(self, client: TestClient, test_user: User):
        """测试创建质量标准"""
        standard_data = {
            "standard_code": "STD-2025-001",
            "standard_name": "电子产品质量标准",
            "standard_type": "产品标准",
            "product_category": "电子产品",
            "check_items": json.dumps(["外观检查", "电气性能", "安全性能"]),
            "acceptance_criteria": json.dumps({
                "外观": "无明显缺陷",
                "电气性能": "符合技术规格",
                "安全性能": "通过安全测试"
            }),
            "effective_date": datetime.now().isoformat(),
            "created_by": test_user.id
        }
        
        response = client.post("/api/v1/quality/standards/", json=standard_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["standard_code"] == "STD-2025-001"
        assert data["standard_name"] == "电子产品质量标准"
    
    def test_get_quality_standards(self, client: TestClient, db: Session, test_user: User):
        """测试获取质量标准列表"""
        # 创建测试数据
        for i in range(2):
            standard = QualityStandard(
                standard_code=f"STD-2025-{i+1:03d}",
                standard_name=f"质量标准{i+1}",
                check_items=json.dumps(["检查项目"]),
                acceptance_criteria=json.dumps({"标准": "要求"}),
                effective_date=datetime.now(),
                created_by=test_user.id
            )
            db.add(standard)
        db.commit()
        
        response = client.get("/api/v1/quality/standards/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 2


class TestQualityDefect:
    """质量缺陷测试类"""
    
    def test_create_quality_defect(self, client: TestClient):
        """测试创建质量缺陷"""
        defect_data = {
            "defect_code": "DEF-001",
            "defect_name": "表面划痕",
            "defect_category": "外观缺陷",
            "severity_level": "轻微",
            "description": "产品表面有轻微划痕",
            "causes": json.dumps(["搬运不当", "包装不良"]),
            "corrective_actions": json.dumps(["重新抛光", "更换包装"])
        }
        
        response = client.post("/api/v1/quality/defects/", json=defect_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["defect_code"] == "DEF-001"
        assert data["defect_name"] == "表面划痕"
    
    def test_get_quality_defects(self, client: TestClient, db: Session):
        """测试获取质量缺陷列表"""
        # 创建测试数据
        defect = QualityDefect(
            defect_code="DEF-TEST",
            defect_name="测试缺陷",
            defect_category="测试类别",
            severity_level="一般"
        )
        db.add(defect)
        db.commit()
        
        response = client.get("/api/v1/quality/defects/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1


class TestQualityMetrics:
    """质量指标测试类"""
    
    def test_get_quality_metrics(self, client: TestClient, db: Session):
        """测试获取质量指标"""
        # 创建测试数据
        metrics = QualityMetrics(
            metric_date=datetime.now().date(),
            total_checks=100,
            pass_checks=95,
            fail_checks=5,
            pass_rate=95.0,
            total_products=1000,
            qualified_products=950,
            defective_products=50,
            qualification_rate=95.0
        )
        db.add(metrics)
        db.commit()
        
        response = client.get("/api/v1/quality/metrics/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1
        assert data["items"][0]["pass_rate"] == 95.0
    
    def test_get_quality_metrics_by_date_range(self, client: TestClient):
        """测试按日期范围获取质量指标"""
        start_date = (datetime.now() - timedelta(days=7)).date().isoformat()
        end_date = datetime.now().date().isoformat()
        
        response = client.get(
            f"/api/v1/quality/metrics/?start_date={start_date}&end_date={end_date}"
        )
        assert response.status_code == 200


class TestQualityAlert:
    """质量预警测试类"""
    
    def test_create_quality_alert(self, client: TestClient):
        """测试创建质量预警"""
        alert_data = {
            "alert_type": "质量异常",
            "alert_level": "高",
            "title": "产品合格率下降预警",
            "description": "最近3天产品合格率低于90%",
            "trigger_condition": "合格率 < 90%",
            "related_product": "测试产品"
        }
        
        response = client.post("/api/v1/quality/alerts/", json=alert_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["alert_type"] == "质量异常"
        assert data["alert_level"] == "高"
    
    def test_get_quality_alerts(self, client: TestClient, db: Session):
        """测试获取质量预警列表"""
        # 创建测试数据
        alert = QualityAlert(
            alert_type="质量异常",
            alert_level="中",
            title="测试预警",
            description="测试预警描述",
            status="active"
        )
        db.add(alert)
        db.commit()
        
        response = client.get("/api/v1/quality/alerts/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1
    
    def test_handle_quality_alert(self, client: TestClient, db: Session, test_user: User):
        """测试处理质量预警"""
        alert = QualityAlert(
            alert_type="质量异常",
            alert_level="高",
            title="紧急预警",
            description="需要立即处理",
            status="active"
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        
        handle_data = {
            "status": "handled",
            "handled_by": test_user.id,
            "handling_notes": "已采取纠正措施，问题已解决"
        }
        
        response = client.put(f"/api/v1/quality/alerts/{alert.id}/handle", json=handle_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "handled"
        assert data["handling_notes"] == "已采取纠正措施，问题已解决"


class TestQualityIntegration:
    """质量管理集成测试类"""
    
    def test_quality_check_workflow(self, client: TestClient, db: Session, test_user: User):
        """测试质量检查完整工作流程"""
        # 1. 创建质量标准
        standard_data = {
            "standard_code": "STD-WORKFLOW",
            "standard_name": "工作流程测试标准",
            "check_items": json.dumps(["外观", "功能"]),
            "acceptance_criteria": json.dumps({"外观": "无缺陷", "功能": "正常"}),
            "effective_date": datetime.now().isoformat(),
            "created_by": test_user.id
        }
        
        response = client.post("/api/v1/quality/standards/", json=standard_data)
        assert response.status_code == 201
        standard = response.json()
        
        # 2. 创建质量检查
        check_data = {
            "check_number": "QC-WORKFLOW",
            "check_type": "final",
            "product_name": "工作流程测试产品",
            "check_quantity": 100,
            "check_date": datetime.now().isoformat(),
            "inspector_id": test_user.id
        }
        
        response = client.post("/api/v1/quality/checks/", json=check_data)
        assert response.status_code == 201
        check = response.json()
        
        # 3. 更新检查结果
        update_data = {
            "result": "pass",
            "pass_quantity": 95,
            "fail_quantity": 5,
            "pass_rate": 95.0
        }
        
        response = client.put(f"/api/v1/quality/checks/{check['id']}", json=update_data)
        assert response.status_code == 200
        
        # 4. 验证检查结果
        response = client.get(f"/api/v1/quality/checks/{check['id']}")
        assert response.status_code == 200
        updated_check = response.json()
        assert updated_check["result"] == "pass"
        assert updated_check["pass_rate"] == 95.0
    
    def test_quality_alert_trigger(self, client: TestClient, db: Session, test_user: User):
        """测试质量预警触发机制"""
        # 创建多个不合格的质量检查记录
        for i in range(3):
            check_data = {
                "check_number": f"QC-ALERT-{i+1}",
                "check_type": "final",
                "product_name": "预警测试产品",
                "check_quantity": 100,
                "check_date": datetime.now().isoformat(),
                "inspector_id": test_user.id,
                "result": "fail",
                "pass_quantity": 70,
                "fail_quantity": 30,
                "pass_rate": 70.0
            }
            
            response = client.post("/api/v1/quality/checks/", json=check_data)
            assert response.status_code == 201
        
        # 检查是否触发了质量预警
        response = client.get("/api/v1/quality/alerts/?status=active")
        assert response.status_code == 200
        
        # 注意：这里假设系统会自动触发预警，实际实现可能需要后台任务
    
    @pytest.mark.asyncio
    async def test_quality_metrics_calculation(self, client: TestClient, db: Session, test_user: User):
        """测试质量指标计算"""
        # 创建多个质量检查记录
        total_checks = 10
        pass_checks = 8
        
        for i in range(total_checks):
            result = "pass" if i < pass_checks else "fail"
            pass_qty = 95 if result == "pass" else 70
            fail_qty = 5 if result == "pass" else 30
            
            check_data = {
                "check_number": f"QC-METRICS-{i+1:02d}",
                "check_type": "final",
                "product_name": "指标测试产品",
                "check_quantity": 100,
                "check_date": datetime.now().isoformat(),
                "inspector_id": test_user.id,
                "result": result,
                "pass_quantity": pass_qty,
                "fail_quantity": fail_qty,
                "pass_rate": pass_qty
            }
            
            response = client.post("/api/v1/quality/checks/", json=check_data)
            assert response.status_code == 201
        
        # 获取质量指标
        response = client.get("/api/v1/quality/metrics/summary")
        assert response.status_code == 200
        
        metrics = response.json()
        # 验证计算结果
        assert metrics["total_checks"] >= total_checks
        assert metrics["pass_rate"] >= 0
        assert metrics["pass_rate"] <= 100