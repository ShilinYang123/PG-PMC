import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.models.progress import ProgressRecord, StageRecord, QualityRecord, ProgressUpdate, ProgressStatus, QualityResult
from app.models.order import Order
from app.models.production_plan import ProductionPlan
from tests.conftest import test_db

client = TestClient(app)

@pytest.fixture
def sample_progress_data():
    """进度跟踪测试数据"""
    return {
        "record_no": "PROG20241201001",
        "order_no": "ORD20241201001",
        "product_name": "测试产品A",
        "product_model": "MODEL-A",
        "quantity": 100,
        "plan_start_date": datetime.now(),
        "plan_end_date": datetime.now() + timedelta(days=30),
        "current_stage": "生产准备",
        "progress": 0,
        "status": ProgressStatus.NOT_STARTED,
        "responsible_person": "张三",
        "workshop": "第一车间",
        "priority": "高"
    }

@pytest.fixture
def sample_stage_data():
    """阶段记录测试数据"""
    return {
        "stage_no": "STAGE001",
        "stage_name": "原料准备",
        "sequence": 1,
        "description": "准备生产所需原料",
        "plan_start_date": datetime.now(),
        "plan_end_date": datetime.now() + timedelta(days=5),
        "duration": 5,
        "progress": 0,
        "status": ProgressStatus.NOT_STARTED,
        "responsible_person": "李四",
        "workshop": "原料车间",
        "equipment": "原料处理设备",
        "process_requirements": "按照工艺要求处理原料",
        "quality_checkpoints": "原料质量检查"
    }

@pytest.fixture
def sample_quality_data():
    """质量记录测试数据"""
    return {
        "check_no": "QC20241201001",
        "order_no": "ORD20241201001",
        "stage_name": "原料准备",
        "check_date": datetime.now(),
        "check_type": "首检",
        "check_items": "原料规格、纯度检查",
        "check_standards": "符合国家标准",
        "check_result": QualityResult.PASS,
        "quality_score": 95.0,
        "pass_rate": 100.0,
        "defect_count": 0,
        "inspector": "王五",
        "reviewer": "赵六"
    }

class TestProgressRecordAPI:
    """进度记录API测试"""
    
    def test_create_progress_record_success(self, test_db: Session, sample_progress_data):
        """测试成功创建进度记录"""
        response = client.post("/api/progress/records", json=sample_progress_data)
        assert response.status_code == 201
        data = response.json()
        assert data["record_no"] == sample_progress_data["record_no"]
        assert data["product_name"] == sample_progress_data["product_name"]
        assert data["status"] == sample_progress_data["status"]
    
    def test_create_progress_record_duplicate_no(self, test_db: Session, sample_progress_data):
        """测试创建重复编号的进度记录"""
        # 创建第一个记录
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        
        # 尝试创建重复编号的记录
        response = client.post("/api/progress/records", json=sample_progress_data)
        assert response.status_code == 400
        assert "已存在" in response.json()["detail"]
    
    def test_create_progress_record_invalid_data(self, test_db: Session):
        """测试创建进度记录时的无效数据"""
        invalid_data = {
            "record_no": "",  # 空编号
            "product_name": "",  # 空产品名称
            "quantity": -1  # 负数量
        }
        response = client.post("/api/progress/records", json=invalid_data)
        assert response.status_code == 422
    
    def test_get_progress_record_list(self, test_db: Session, sample_progress_data):
        """测试获取进度记录列表"""
        # 创建测试数据
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        
        response = client.get("/api/progress/records")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert len(data["items"]) > 0
    
    def test_get_progress_record_by_id(self, test_db: Session, sample_progress_data):
        """测试通过ID获取进度记录"""
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        response = client.get(f"/api/progress/records/{progress_record.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == progress_record.id
        assert data["record_no"] == sample_progress_data["record_no"]
    
    def test_get_progress_record_not_found(self, test_db: Session):
        """测试获取不存在的进度记录"""
        response = client.get("/api/progress/records/99999")
        assert response.status_code == 404
    
    def test_update_progress_record(self, test_db: Session, sample_progress_data):
        """测试更新进度记录"""
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        update_data = {
            "progress": 50,
            "status": ProgressStatus.IN_PROGRESS,
            "current_stage": "生产中",
            "actual_start_date": datetime.now().isoformat()
        }
        
        response = client.put(f"/api/progress/records/{progress_record.id}", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["progress"] == 50
        assert data["status"] == ProgressStatus.IN_PROGRESS
        assert data["current_stage"] == "生产中"
    
    def test_delete_progress_record(self, test_db: Session, sample_progress_data):
        """测试删除进度记录"""
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        response = client.delete(f"/api/progress/records/{progress_record.id}")
        assert response.status_code == 204
        
        # 验证记录已被删除
        response = client.get(f"/api/progress/records/{progress_record.id}")
        assert response.status_code == 404
    
    def test_progress_record_status_change(self, test_db: Session, sample_progress_data):
        """测试进度记录状态变更"""
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        # 开始进度
        response = client.post(f"/api/progress/records/{progress_record.id}/start")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ProgressStatus.IN_PROGRESS
        assert data["actual_start_date"] is not None
        
        # 暂停进度
        response = client.post(f"/api/progress/records/{progress_record.id}/pause")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ProgressStatus.PAUSED
        
        # 完成进度
        response = client.post(f"/api/progress/records/{progress_record.id}/complete")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ProgressStatus.COMPLETED
        assert data["actual_end_date"] is not None

class TestStageRecordAPI:
    """阶段记录API测试"""
    
    def test_create_stage_record_success(self, test_db: Session, sample_progress_data, sample_stage_data):
        """测试成功创建阶段记录"""
        # 先创建进度记录
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        sample_stage_data["progress_id"] = progress_record.id
        response = client.post("/api/progress/stages", json=sample_stage_data)
        assert response.status_code == 201
        data = response.json()
        assert data["stage_no"] == sample_stage_data["stage_no"]
        assert data["stage_name"] == sample_stage_data["stage_name"]
        assert data["progress_id"] == progress_record.id
    
    def test_get_stage_records_by_progress(self, test_db: Session, sample_progress_data, sample_stage_data):
        """测试获取指定进度的阶段记录"""
        # 创建进度记录
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        # 创建阶段记录
        sample_stage_data["progress_id"] = progress_record.id
        stage_record = StageRecord(**sample_stage_data)
        test_db.add(stage_record)
        test_db.commit()
        
        response = client.get(f"/api/progress/records/{progress_record.id}/stages")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert data[0]["progress_id"] == progress_record.id
    
    def test_start_stage(self, test_db: Session, sample_progress_data, sample_stage_data):
        """测试开始阶段"""
        # 创建进度记录和阶段记录
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        sample_stage_data["progress_id"] = progress_record.id
        stage_record = StageRecord(**sample_stage_data)
        test_db.add(stage_record)
        test_db.commit()
        test_db.refresh(stage_record)
        
        response = client.post(f"/api/progress/stages/{stage_record.id}/start")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ProgressStatus.IN_PROGRESS
        assert data["actual_start_date"] is not None
    
    def test_complete_stage(self, test_db: Session, sample_progress_data, sample_stage_data):
        """测试完成阶段"""
        # 创建进度记录和阶段记录
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        sample_stage_data["progress_id"] = progress_record.id
        sample_stage_data["status"] = ProgressStatus.IN_PROGRESS
        sample_stage_data["actual_start_date"] = datetime.now()
        stage_record = StageRecord(**sample_stage_data)
        test_db.add(stage_record)
        test_db.commit()
        test_db.refresh(stage_record)
        
        complete_data = {
            "quality_score": 95.0,
            "defect_count": 0,
            "rework_count": 0,
            "material_consumption": "原料100kg",
            "labor_hours": 8.0,
            "equipment_hours": 6.0
        }
        
        response = client.post(f"/api/progress/stages/{stage_record.id}/complete", json=complete_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ProgressStatus.COMPLETED
        assert data["actual_end_date"] is not None
        assert data["quality_score"] == 95.0

class TestQualityRecordAPI:
    """质量记录API测试"""
    
    def test_create_quality_record_success(self, test_db: Session, sample_quality_data):
        """测试成功创建质量记录"""
        response = client.post("/api/progress/quality", json=sample_quality_data)
        assert response.status_code == 201
        data = response.json()
        assert data["check_no"] == sample_quality_data["check_no"]
        assert data["check_result"] == sample_quality_data["check_result"]
        assert data["quality_score"] == sample_quality_data["quality_score"]
    
    def test_get_quality_records_by_order(self, test_db: Session, sample_quality_data):
        """测试获取指定订单的质量记录"""
        quality_record = QualityRecord(**sample_quality_data)
        test_db.add(quality_record)
        test_db.commit()
        
        response = client.get(f"/api/progress/quality/order/{sample_quality_data['order_no']}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert data[0]["order_no"] == sample_quality_data["order_no"]
    
    def test_quality_record_fail_handling(self, test_db: Session, sample_quality_data):
        """测试质量检查不合格处理"""
        sample_quality_data["check_result"] = QualityResult.FAIL
        sample_quality_data["defect_count"] = 5
        sample_quality_data["defect_types"] = "尺寸偏差"
        sample_quality_data["defect_description"] = "产品尺寸超出允许范围"
        sample_quality_data["corrective_actions"] = "重新加工"
        sample_quality_data["follow_up_required"] = True
        
        response = client.post("/api/progress/quality", json=sample_quality_data)
        assert response.status_code == 201
        data = response.json()
        assert data["check_result"] == QualityResult.FAIL
        assert data["defect_count"] == 5
        assert data["follow_up_required"] is True
    
    def test_quality_record_rework(self, test_db: Session, sample_quality_data):
        """测试质量记录返工处理"""
        # 创建不合格记录
        sample_quality_data["check_result"] = QualityResult.FAIL
        quality_record = QualityRecord(**sample_quality_data)
        test_db.add(quality_record)
        test_db.commit()
        test_db.refresh(quality_record)
        
        # 返工处理
        rework_data = {
            "check_result": QualityResult.REWORK,
            "corrective_actions": "返工重新加工",
            "follow_up_date": (datetime.now() + timedelta(days=3)).isoformat()
        }
        
        response = client.put(f"/api/progress/quality/{quality_record.id}/rework", json=rework_data)
        assert response.status_code == 200
        data = response.json()
        assert data["check_result"] == QualityResult.REWORK

class TestProgressUpdateAPI:
    """进度更新API测试"""
    
    def test_create_progress_update(self, test_db: Session, sample_progress_data):
        """测试创建进度更新"""
        # 创建进度记录
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        update_data = {
            "progress_id": progress_record.id,
            "update_date": datetime.now().isoformat(),
            "update_type": "进度更新",
            "previous_progress": 0,
            "current_progress": 30,
            "progress_change": 30,
            "previous_status": ProgressStatus.NOT_STARTED,
            "current_status": ProgressStatus.IN_PROGRESS,
            "update_content": "开始生产准备工作",
            "achievements": "完成原料采购和设备检查",
            "next_plans": "开始正式生产",
            "updated_by": "张三",
            "time_spent": 4.0,
            "cost_incurred": 1000.0
        }
        
        response = client.post("/api/progress/updates", json=update_data)
        assert response.status_code == 201
        data = response.json()
        assert data["progress_id"] == progress_record.id
        assert data["current_progress"] == 30
        assert data["progress_change"] == 30
    
    def test_get_progress_updates_by_record(self, test_db: Session, sample_progress_data):
        """测试获取指定进度记录的更新历史"""
        # 创建进度记录
        progress_record = ProgressRecord(**sample_progress_data)
        test_db.add(progress_record)
        test_db.commit()
        test_db.refresh(progress_record)
        
        # 创建进度更新
        update_data = {
            "progress_id": progress_record.id,
            "update_date": datetime.now(),
            "update_type": "进度更新",
            "current_progress": 30,
            "current_status": ProgressStatus.IN_PROGRESS,
            "updated_by": "张三"
        }
        progress_update = ProgressUpdate(**update_data)
        test_db.add(progress_update)
        test_db.commit()
        
        response = client.get(f"/api/progress/records/{progress_record.id}/updates")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0
        assert data[0]["progress_id"] == progress_record.id

class TestProgressIntegration:
    """进度跟踪集成测试"""
    
    def test_complete_progress_workflow(self, test_db: Session, sample_progress_data, sample_stage_data, sample_quality_data):
        """测试完整的进度跟踪工作流程"""
        # 1. 创建进度记录
        response = client.post("/api/progress/records", json=sample_progress_data)
        assert response.status_code == 201
        progress_data = response.json()
        progress_id = progress_data["id"]
        
        # 2. 创建阶段记录
        sample_stage_data["progress_id"] = progress_id
        response = client.post("/api/progress/stages", json=sample_stage_data)
        assert response.status_code == 201
        stage_data = response.json()
        stage_id = stage_data["id"]
        
        # 3. 开始进度
        response = client.post(f"/api/progress/records/{progress_id}/start")
        assert response.status_code == 200
        
        # 4. 开始阶段
        response = client.post(f"/api/progress/stages/{stage_id}/start")
        assert response.status_code == 200
        
        # 5. 创建质量记录
        sample_quality_data["stage_id"] = stage_id
        response = client.post("/api/progress/quality", json=sample_quality_data)
        assert response.status_code == 201
        
        # 6. 完成阶段
        complete_data = {
            "quality_score": 95.0,
            "defect_count": 0,
            "labor_hours": 8.0
        }
        response = client.post(f"/api/progress/stages/{stage_id}/complete", json=complete_data)
        assert response.status_code == 200
        
        # 7. 完成进度
        response = client.post(f"/api/progress/records/{progress_id}/complete")
        assert response.status_code == 200
        
        # 验证最终状态
        response = client.get(f"/api/progress/records/{progress_id}")
        assert response.status_code == 200
        final_data = response.json()
        assert final_data["status"] == ProgressStatus.COMPLETED
    
    def test_progress_dashboard(self, test_db: Session, sample_progress_data):
        """测试进度跟踪仪表板"""
        # 创建多个进度记录
        for i in range(3):
            data = sample_progress_data.copy()
            data["record_no"] = f"PROG2024120100{i+1}"
            data["order_no"] = f"ORD2024120100{i+1}"
            data["status"] = [ProgressStatus.NOT_STARTED, ProgressStatus.IN_PROGRESS, ProgressStatus.COMPLETED][i]
            data["progress"] = [0, 50, 100][i]
            
            progress_record = ProgressRecord(**data)
            test_db.add(progress_record)
        test_db.commit()
        
        response = client.get("/api/progress/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert "total_records" in data
        assert "status_distribution" in data
        assert "average_progress" in data
        assert "delayed_count" in data
    
    def test_progress_analytics(self, test_db: Session, sample_progress_data):
        """测试进度分析"""
        # 创建测试数据
        progress_record = ProgressRecord(**sample_progress_data)
        progress_record.status = ProgressStatus.COMPLETED
        progress_record.actual_start_date = datetime.now() - timedelta(days=10)
        progress_record.actual_end_date = datetime.now()
        test_db.add(progress_record)
        test_db.commit()
        
        response = client.get("/api/progress/analytics")
        assert response.status_code == 200
        data = response.json()
        assert "completion_rate" in data
        assert "average_duration" in data
        assert "efficiency_metrics" in data
        assert "trend_analysis" in data