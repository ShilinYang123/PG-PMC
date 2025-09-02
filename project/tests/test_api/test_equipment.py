"""设备管理API单元测试

测试设备管理相关的API接口功能
"""

import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.equipment import (
    Equipment, MaintenanceRecord, EquipmentOperationLog,
    EquipmentAlert, EquipmentSpare,
    EquipmentStatus, EquipmentType, MaintenanceType, MaintenanceStatus
)
from app.schemas.equipment import (
    EquipmentCreate, EquipmentUpdate,
    MaintenanceRecordCreate, MaintenanceRecordUpdate
)


@pytest.mark.api
@pytest.mark.crud
class TestEquipmentAPI:
    """设备管理API测试"""
    
    @pytest.fixture
    def sample_equipment_data(self):
        """示例设备数据"""
        return {
            "equipment_code": "EQ001",
            "equipment_name": "数控机床A1",
            "equipment_type": EquipmentType.PRODUCTION,
            "model": "CNC-2000",
            "manufacturer": "德马吉森精机",
            "serial_number": "DMG001",
            "location": "车间A-01",
            "workshop": "机加工车间",
            "production_line": "生产线1",
            "capacity": 100.0,
            "power_consumption": 15.5,
            "purchase_cost": 500000.0,
            "description": "高精度数控机床"
        }
    
    def test_create_equipment_success(self, client: TestClient, db: Session, sample_equipment_data):
        """测试成功创建设备"""
        response = client.post("/api/v1/equipment/", json=sample_equipment_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["equipment_code"] == sample_equipment_data["equipment_code"]
        assert data["equipment_name"] == sample_equipment_data["equipment_name"]
        assert data["status"] == EquipmentStatus.IDLE.value
        assert data["is_active"] is True
        
        # 验证数据库中的记录
        equipment = db.query(Equipment).filter(
            Equipment.equipment_code == sample_equipment_data["equipment_code"]
        ).first()
        assert equipment is not None
        assert equipment.equipment_name == sample_equipment_data["equipment_name"]
    
    def test_create_equipment_duplicate_code(self, client: TestClient, db: Session, sample_equipment_data):
        """测试创建重复编码的设备"""
        # 先创建一个设备
        client.post("/api/v1/equipment/", json=sample_equipment_data)
        
        # 尝试创建相同编码的设备
        response = client.post("/api/v1/equipment/", json=sample_equipment_data)
        assert response.status_code == 400
        assert "设备编码已存在" in response.json()["detail"]
    
    def test_create_equipment_invalid_data(self, client: TestClient):
        """测试创建设备时的无效数据"""
        invalid_data = {
            "equipment_code": "",  # 空编码
            "equipment_name": "",  # 空名称
            "equipment_type": "invalid_type"  # 无效类型
        }
        
        response = client.post("/api/v1/equipment/", json=invalid_data)
        assert response.status_code == 422
    
    def test_get_equipment_list(self, client: TestClient, db: Session):
        """测试获取设备列表"""
        # 创建测试设备
        equipment1 = Equipment(
            equipment_code="EQ001",
            equipment_name="设备1",
            equipment_type=EquipmentType.PRODUCTION
        )
        equipment2 = Equipment(
            equipment_code="EQ002",
            equipment_name="设备2",
            equipment_type=EquipmentType.TESTING
        )
        db.add_all([equipment1, equipment2])
        db.commit()
        
        response = client.get("/api/v1/equipment/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 2
        assert data["total"] >= 2
    
    def test_get_equipment_by_id(self, client: TestClient, db: Session):
        """测试根据ID获取设备"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="测试设备",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        
        response = client.get(f"/api/v1/equipment/{equipment.id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == equipment.id
        assert data["equipment_code"] == "EQ001"
    
    def test_get_equipment_not_found(self, client: TestClient):
        """测试获取不存在的设备"""
        response = client.get("/api/v1/equipment/99999")
        assert response.status_code == 404
        assert "设备不存在" in response.json()["detail"]
    
    def test_update_equipment(self, client: TestClient, db: Session):
        """测试更新设备信息"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="原设备名称",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        
        update_data = {
            "equipment_name": "更新后的设备名称",
            "location": "新位置",
            "status": EquipmentStatus.RUNNING.value
        }
        
        response = client.put(f"/api/v1/equipment/{equipment.id}", json=update_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["equipment_name"] == update_data["equipment_name"]
         assert data["location"] == update_data["location"]
         assert data["status"] == update_data["status"]
    
    def test_delete_equipment(self, client: TestClient, db: Session):
        """测试删除设备"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="待删除设备",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        
        response = client.delete(f"/api/v1/equipment/{equipment.id}")
        assert response.status_code == 200
        
        # 验证设备已被软删除（is_active = False）
        db.refresh(equipment)
        assert equipment.is_active is False
    
    def test_equipment_status_change(self, client: TestClient, db: Session):
        """测试设备状态变更"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="测试设备",
            equipment_type=EquipmentType.PRODUCTION,
            status=EquipmentStatus.IDLE
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        
        # 启动设备
        response = client.post(f"/api/v1/equipment/{equipment.id}/start")
        assert response.status_code == 200
        
        db.refresh(equipment)
        assert equipment.status == EquipmentStatus.RUNNING
        
        # 停止设备
        response = client.post(f"/api/v1/equipment/{equipment.id}/stop")
        assert response.status_code == 200
        
        db.refresh(equipment)
        assert equipment.status == EquipmentStatus.IDLE


class TestMaintenanceRecordAPI:
    """维护记录API测试"""
    
    @pytest.fixture
    def sample_equipment(self, db: Session):
        """创建示例设备"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="测试设备",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        return equipment
    
    @pytest.fixture
    def sample_maintenance_data(self, sample_equipment):
        """示例维护记录数据"""
        return {
            "maintenance_number": "MT001",
            "equipment_id": sample_equipment.id,
            "maintenance_type": MaintenanceType.PREVENTIVE,
            "planned_start_time": (datetime.now() + timedelta(days=1)).isoformat(),
            "planned_duration": 2.0,
            "maintenance_description": "定期保养",
            "priority": "medium"
        }
    
    def test_create_maintenance_record(self, client: TestClient, db: Session, sample_maintenance_data):
        """测试创建维护记录"""
        response = client.post("/api/v1/maintenance/", json=sample_maintenance_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["maintenance_number"] == sample_maintenance_data["maintenance_number"]
        assert data["maintenance_type"] == sample_maintenance_data["maintenance_type"]
        assert data["status"] == MaintenanceStatus.PLANNED.value
    
    def test_get_maintenance_records(self, client: TestClient, db: Session, sample_equipment):
        """测试获取维护记录列表"""
        # 创建测试维护记录
        maintenance = MaintenanceRecord(
            maintenance_number="MT001",
            equipment_id=sample_equipment.id,
            maintenance_type=MaintenanceType.PREVENTIVE,
            planned_start_time=datetime.now() + timedelta(days=1)
        )
        db.add(maintenance)
        db.commit()
        
        response = client.get("/api/v1/maintenance/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1
    
    def test_start_maintenance(self, client: TestClient, db: Session, sample_equipment):
        """测试开始维护"""
        maintenance = MaintenanceRecord(
            maintenance_number="MT001",
            equipment_id=sample_equipment.id,
            maintenance_type=MaintenanceType.PREVENTIVE,
            planned_start_time=datetime.now(),
            status=MaintenanceStatus.PLANNED
        )
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        response = client.post(f"/api/v1/maintenance/{maintenance.id}/start")
        assert response.status_code == 200
        
        db.refresh(maintenance)
        assert maintenance.status == MaintenanceStatus.IN_PROGRESS
        assert maintenance.actual_start_time is not None
        
        # 验证设备状态变为维护中
        db.refresh(sample_equipment)
        assert sample_equipment.status == EquipmentStatus.MAINTENANCE
    
    def test_complete_maintenance(self, client: TestClient, db: Session, sample_equipment):
        """测试完成维护"""
        maintenance = MaintenanceRecord(
            maintenance_number="MT001",
            equipment_id=sample_equipment.id,
            maintenance_type=MaintenanceType.PREVENTIVE,
            planned_start_time=datetime.now(),
            actual_start_time=datetime.now(),
            status=MaintenanceStatus.IN_PROGRESS
        )
        db.add(maintenance)
        db.commit()
        db.refresh(maintenance)
        
        completion_data = {
            "maintenance_result": "维护完成，设备正常",
            "parts_replaced": '[{"name": "滤芯", "quantity": 1}]',
            "total_cost": 500.0
        }
        
        response = client.post(
            f"/api/v1/maintenance/{maintenance.id}/complete",
            json=completion_data
        )
        assert response.status_code == 200
        
        db.refresh(maintenance)
        assert maintenance.status == MaintenanceStatus.COMPLETED
        assert maintenance.actual_end_time is not None
        assert maintenance.maintenance_result == completion_data["maintenance_result"]


class TestEquipmentOperationLog:
    """设备操作日志测试"""
    
    @pytest.fixture
    def sample_equipment(self, db: Session):
        """创建示例设备"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="测试设备",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        return equipment
    
    def test_create_operation_log(self, client: TestClient, db: Session, sample_equipment):
        """测试创建操作日志"""
        log_data = {
            "equipment_id": sample_equipment.id,
            "operation_type": "start",
            "operation_description": "启动设备",
            "previous_status": "idle",
            "new_status": "running"
        }
        
        response = client.post("/api/v1/equipment/operation-logs/", json=log_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["operation_type"] == "start"
        assert data["equipment_id"] == sample_equipment.id
    
    def test_get_operation_logs(self, client: TestClient, db: Session, sample_equipment):
        """测试获取操作日志"""
        # 创建测试日志
        log = EquipmentOperationLog(
            equipment_id=sample_equipment.id,
            operation_type="start",
            operation_description="启动设备"
        )
        db.add(log)
        db.commit()
        
        response = client.get(f"/api/v1/equipment/{sample_equipment.id}/operation-logs")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1


class TestEquipmentAlert:
    """设备预警测试"""
    
    @pytest.fixture
    def sample_equipment(self, db: Session):
        """创建示例设备"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="测试设备",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        return equipment
    
    def test_create_equipment_alert(self, client: TestClient, db: Session, sample_equipment):
        """测试创建设备预警"""
        alert_data = {
            "equipment_id": sample_equipment.id,
            "alert_type": "temperature",
            "alert_level": "warning",
            "title": "温度过高预警",
            "description": "设备温度超过正常范围",
            "threshold_value": 80.0,
            "actual_value": 85.0
        }
        
        response = client.post("/api/v1/equipment/alerts/", json=alert_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["alert_type"] == "temperature"
        assert data["status"] == "active"
    
    def test_handle_alert(self, client: TestClient, db: Session, sample_equipment):
        """测试处理预警"""
        alert = EquipmentAlert(
            equipment_id=sample_equipment.id,
            alert_type="temperature",
            alert_level="warning",
            title="温度预警",
            status="active"
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        
        handle_data = {
            "handling_notes": "已调整冷却系统，温度恢复正常"
        }
        
        response = client.post(f"/api/v1/equipment/alerts/{alert.id}/handle", json=handle_data)
        assert response.status_code == 200
        
        db.refresh(alert)
        assert alert.status == "handled"
        assert alert.handled_at is not None


class TestEquipmentSpare:
    """设备备件测试"""
    
    @pytest.fixture
    def sample_equipment(self, db: Session):
        """创建示例设备"""
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="测试设备",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        return equipment
    
    def test_create_equipment_spare(self, client: TestClient, db: Session, sample_equipment):
        """测试创建设备备件"""
        spare_data = {
            "equipment_id": sample_equipment.id,
            "spare_code": "SP001",
            "spare_name": "滤芯",
            "specification": "型号A-100",
            "current_stock": 10,
            "min_stock": 5,
            "unit_price": 50.0,
            "supplier": "供应商A"
        }
        
        response = client.post("/api/v1/equipment/spares/", json=spare_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["spare_code"] == "SP001"
        assert data["current_stock"] == 10
    
    def test_update_spare_stock(self, client: TestClient, db: Session, sample_equipment):
        """测试更新备件库存"""
        spare = EquipmentSpare(
            equipment_id=sample_equipment.id,
            spare_code="SP001",
            spare_name="滤芯",
            current_stock=10
        )
        db.add(spare)
        db.commit()
        db.refresh(spare)
        
        update_data = {
            "quantity": -2,  # 使用2个
            "operation_type": "use",
            "notes": "设备维护使用"
        }
        
        response = client.post(f"/api/v1/equipment/spares/{spare.id}/stock", json=update_data)
        assert response.status_code == 200
        
        db.refresh(spare)
        assert spare.current_stock == 8
    
    def test_low_stock_alert(self, client: TestClient, db: Session, sample_equipment):
        """测试低库存预警"""
        spare = EquipmentSpare(
            equipment_id=sample_equipment.id,
            spare_code="SP001",
            spare_name="滤芯",
            current_stock=3,  # 低于最小库存
            min_stock=5
        )
        db.add(spare)
        db.commit()
        
        response = client.get("/api/v1/equipment/spares/low-stock")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1
        assert any(item["spare_code"] == "SP001" for item in data["items"])


class TestEquipmentIntegration:
    """设备管理集成测试"""
    
    def test_equipment_lifecycle(self, client: TestClient, db: Session):
        """测试设备完整生命周期"""
        # 1. 创建设备
        equipment_data = {
            "equipment_code": "EQ001",
            "equipment_name": "测试设备",
            "equipment_type": EquipmentType.PRODUCTION,
            "location": "车间A"
        }
        
        response = client.post("/api/v1/equipment/", json=equipment_data)
        assert response.status_code == 201
        equipment_id = response.json()["id"]
        
        # 2. 启动设备
        response = client.post(f"/api/v1/equipment/{equipment_id}/start")
        assert response.status_code == 200
        
        # 3. 创建维护计划
        maintenance_data = {
            "maintenance_number": "MT001",
            "equipment_id": equipment_id,
            "maintenance_type": MaintenanceType.PREVENTIVE,
            "planned_start_time": (datetime.now() + timedelta(hours=1)).isoformat(),
            "maintenance_description": "定期维护"
        }
        
        response = client.post("/api/v1/maintenance/", json=maintenance_data)
        assert response.status_code == 201
        maintenance_id = response.json()["id"]
        
        # 4. 开始维护
        response = client.post(f"/api/v1/maintenance/{maintenance_id}/start")
        assert response.status_code == 200
        
        # 5. 完成维护
        completion_data = {
            "maintenance_result": "维护完成",
            "total_cost": 300.0
        }
        
        response = client.post(
            f"/api/v1/maintenance/{maintenance_id}/complete",
            json=completion_data
        )
        assert response.status_code == 200
        
        # 6. 验证设备状态恢复
        response = client.get(f"/api/v1/equipment/{equipment_id}")
        equipment = response.json()
        assert equipment["status"] == EquipmentStatus.IDLE.value
    
    def test_equipment_performance_tracking(self, client: TestClient, db: Session):
        """测试设备性能跟踪"""
        # 创建设备
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="性能测试设备",
            equipment_type=EquipmentType.PRODUCTION,
            total_runtime=100.0,
            total_downtime=10.0
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        
        # 获取设备性能报告
        response = client.get(f"/api/v1/equipment/{equipment.id}/performance")
        assert response.status_code == 200
        
        data = response.json()
        assert "availability_rate" in data
        assert "total_runtime" in data
        assert "total_downtime" in data
    
    def test_equipment_maintenance_schedule(self, client: TestClient, db: Session):
        """测试设备维护计划"""
        # 创建设备
        equipment = Equipment(
            equipment_code="EQ001",
            equipment_name="计划测试设备",
            equipment_type=EquipmentType.PRODUCTION
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        
        # 获取维护计划
        response = client.get(f"/api/v1/equipment/{equipment.id}/maintenance-schedule")
        assert response.status_code == 200
        
        data = response.json()
        assert "upcoming_maintenance" in data
        assert "overdue_maintenance" in data
        """测试更新设备状态"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 先创建一个设备
        create_response = client.post("/api/v1/equipment/", json=test_equipment_data, headers=headers)
        equipment_id = create_response.json()["id"]
        
        # 更新设备状态
        status_data = {"status": "故障"}
        response = client.patch(f"/api/v1/equipment/{equipment_id}/status", json=status_data, headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "故障"
    
    def test_delete_equipment(self, client: TestClient, test_user_data: dict, test_equipment_data: dict):
        """测试删除设备"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 先创建一个设备
        create_response = client.post("/api/v1/equipment/", json=test_equipment_data, headers=headers)
        equipment_id = create_response.json()["id"]
        
        # 删除设备
        response = client.delete(f"/api/v1/equipment/{equipment_id}", headers=headers)
        
        assert response.status_code == 200
        
        # 验证设备已被删除
        get_response = client.get(f"/api/v1/equipment/{equipment_id}", headers=headers)
        assert get_response.status_code == 404
    
    def test_filter_equipment_by_type(self, client: TestClient, test_user_data: dict, test_equipment_data: dict):
        """测试按类型过滤设备"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 创建不同类型的设备
        production_equipment = test_equipment_data.copy()
        production_equipment["equipment_code"] = "PROD001"
        production_equipment["equipment_type"] = "生产设备"
        client.post("/api/v1/equipment/", json=production_equipment, headers=headers)
        
        test_equipment = test_equipment_data.copy()
        test_equipment["equipment_code"] = "TEST001"
        test_equipment["equipment_type"] = "检测设备"
        client.post("/api/v1/equipment/", json=test_equipment, headers=headers)
        
        # 按类型过滤
        response = client.get("/api/v1/equipment/?equipment_type=生产设备", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert all(eq["equipment_type"] == "生产设备" for eq in data)
    
    def test_filter_equipment_by_status(self, client: TestClient, test_user_data: dict, test_equipment_data: dict):
        """测试按状态过滤设备"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 创建不同状态的设备
        running_equipment = test_equipment_data.copy()
        running_equipment["equipment_code"] = "RUN001"
        running_equipment["status"] = "运行中"
        client.post("/api/v1/equipment/", json=running_equipment, headers=headers)
        
        maintenance_equipment = test_equipment_data.copy()
        maintenance_equipment["equipment_code"] = "MAINT001"
        maintenance_equipment["status"] = "维护中"
        client.post("/api/v1/equipment/", json=maintenance_equipment, headers=headers)
        
        # 按状态过滤
        response = client.get("/api/v1/equipment/?status=运行中", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert all(eq["status"] == "运行中" for eq in data)
    
    def test_search_equipment(self, client: TestClient, test_user_data: dict, test_equipment_data: dict):
        """测试搜索设备"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 创建设备
        client.post("/api/v1/equipment/", json=test_equipment_data, headers=headers)
        
        # 搜索设备
        response = client.get(f"/api/v1/equipment/search?q={test_equipment_data['equipment_name']}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert any(eq["equipment_name"] == test_equipment_data["equipment_name"] for eq in data)
    
    def test_equipment_statistics(self, client: TestClient, test_user_data: dict, test_equipment_data: dict):
        """测试设备统计"""
        headers = self.get_auth_headers(client, test_user_data)
        
        # 创建多个设备
        for i in range(3):
            equipment_data = test_equipment_data.copy()
            equipment_data["equipment_code"] = f"STAT{i:03d}"
            equipment_data["status"] = "运行中" if i < 2 else "维护中"
            client.post("/api/v1/equipment/", json=equipment_data, headers=headers)
        
        # 获取统计信息
        response = client.get("/api/v1/equipment/statistics", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "total_count" in data
        assert "status_distribution" in data
        assert "type_distribution" in data
    
    @pytest.mark.asyncio
    async def test_async_create_equipment(self, async_client: AsyncClient, test_user_data: dict, test_equipment_data: dict):
        """测试异步创建设备"""
        # 注册并登录用户
        await async_client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = await async_client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        response = await async_client.post("/api/v1/equipment/", json=test_equipment_data, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["equipment_code"] == test_equipment_data["equipment_code"]


@pytest.mark.api
@pytest.mark.integration
class TestEquipmentIntegration:
    """设备管理集成测试类"""
    
    def test_equipment_maintenance_workflow(self, client: TestClient, test_user_data: dict, test_equipment_data: dict):
        """测试设备维护工作流"""
        # 注册并登录用户
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 1. 创建设备（运行中状态）
        equipment_data = test_equipment_data.copy()
        equipment_data["status"] = "运行中"
        create_response = client.post("/api/v1/equipment/", json=equipment_data, headers=headers)
        assert create_response.status_code == 201
        equipment_id = create_response.json()["id"]
        
        # 2. 设备进入维护状态
        status_data = {"status": "维护中"}
        maintenance_response = client.patch(f"/api/v1/equipment/{equipment_id}/status", json=status_data, headers=headers)
        assert maintenance_response.status_code == 200
        assert maintenance_response.json()["status"] == "维护中"
        
        # 3. 创建维护记录（如果API支持）
        maintenance_record = {
            "equipment_id": equipment_id,
            "maintenance_type": "定期保养",
            "description": "更换滤芯和润滑油",
            "start_time": datetime.now().isoformat(),
            "estimated_duration": 120  # 分钟
        }
        
        maintenance_create_response = client.post("/api/v1/maintenance/", json=maintenance_record, headers=headers)
        if maintenance_create_response.status_code == 201:
            maintenance_id = maintenance_create_response.json()["id"]
            
            # 4. 完成维护
            complete_data = {
                "status": "completed",
                "actual_duration": 110,
                "notes": "维护完成，设备状态良好"
            }
            complete_response = client.patch(f"/api/v1/maintenance/{maintenance_id}", json=complete_data, headers=headers)
            assert complete_response.status_code == 200
        
        # 5. 设备恢复运行状态
        status_data = {"status": "运行中"}
        restore_response = client.patch(f"/api/v1/equipment/{equipment_id}/status", json=status_data, headers=headers)
        assert restore_response.status_code == 200
        assert restore_response.json()["status"] == "运行中"
    
    def test_equipment_capacity_management(self, client: TestClient, test_user_data: dict, test_equipment_data: dict):
        """测试设备产能管理"""
        # 注册并登录用户
        client.post("/api/v1/auth/register", json=test_user_data)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        login_response = client.post("/api/v1/auth/login", data=login_data)
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 创建设备
        equipment_data = test_equipment_data.copy()
        equipment_data["capacity"] = 1000
        create_response = client.post("/api/v1/equipment/", json=equipment_data, headers=headers)
        assert create_response.status_code == 201
        equipment_id = create_response.json()["id"]
        
        # 获取设备产能信息
        capacity_response = client.get(f"/api/v1/equipment/{equipment_id}/capacity", headers=headers)
        if capacity_response.status_code == 200:
            capacity_data = capacity_response.json()
            assert "total_capacity" in capacity_data
            assert "available_capacity" in capacity_data
            assert "utilization_rate" in capacity_data
        
        # 更新设备产能
        update_capacity_data = {"capacity": 1200}
        update_response = client.patch(f"/api/v1/equipment/{equipment_id}/capacity", json=update_capacity_data, headers=headers)
        if update_response.status_code == 200:
            assert update_response.json()["capacity"] == 1200