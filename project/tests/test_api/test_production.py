import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json

from app.models.production_plan import ProductionPlan, ProductionStage, PlanStatus, PlanPriority, StageStatus
from app.models.scheduling import ProductionOrder, Equipment, Material, ScheduleLog, Priority, OrderStatus, EquipmentStatus
from app.models.order import Order


class TestProductionPlanAPI:
    """生产计划API测试"""
    
    @pytest.fixture
    def sample_order(self, db: Session):
        """创建示例订单"""
        order = Order(
            order_no="ORD001",
            customer_name="测试客户",
            product_name="测试产品",
            quantity=100,
            delivery_date=datetime.now() + timedelta(days=30)
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        return order
    
    @pytest.fixture
    def sample_plan_data(self, sample_order):
        """示例生产计划数据"""
        return {
            "plan_no": "PLAN001",
            "plan_name": "测试生产计划",
            "order_id": sample_order.id,
            "order_no": sample_order.order_no,
            "product_name": "测试产品",
            "product_model": "MODEL-A",
            "quantity": 100,
            "unit": "件",
            "plan_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "plan_end_date": (datetime.now() + timedelta(days=15)).isoformat(),
            "workshop": "车间A",
            "production_line": "生产线1",
            "responsible_person": "张三",
            "priority": PlanPriority.MEDIUM,
            "process_flow": "原料准备->加工->组装->检验->包装",
            "technical_requirements": "按照技术标准执行",
            "quality_standards": "符合ISO9001标准"
        }
    
    def test_create_production_plan(self, client: TestClient, db: Session, sample_plan_data):
        """测试创建生产计划"""
        response = client.post("/api/v1/production/plans/", json=sample_plan_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["plan_no"] == sample_plan_data["plan_no"]
        assert data["plan_name"] == sample_plan_data["plan_name"]
        assert data["status"] == PlanStatus.DRAFT.value
        assert data["progress"] == 0
    
    def test_get_production_plans(self, client: TestClient, db: Session, sample_order):
        """测试获取生产计划列表"""
        # 创建测试计划
        plan = ProductionPlan(
            plan_no="PLAN001",
            plan_name="测试计划",
            order_id=sample_order.id,
            product_name="测试产品",
            quantity=100,
            unit="件",
            plan_start_date=datetime.now() + timedelta(days=1),
            plan_end_date=datetime.now() + timedelta(days=15)
        )
        db.add(plan)
        db.commit()
        
        response = client.get("/api/v1/production/plans/")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1
        assert data["total"] >= 1
    
    def test_get_production_plan_by_id(self, client: TestClient, db: Session, sample_order):
        """测试通过ID获取生产计划"""
        plan = ProductionPlan(
            plan_no="PLAN001",
            plan_name="测试计划",
            order_id=sample_order.id,
            product_name="测试产品",
            quantity=100,
            unit="件",
            plan_start_date=datetime.now() + timedelta(days=1),
            plan_end_date=datetime.now() + timedelta(days=15)
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        
        response = client.get(f"/api/v1/production/plans/{plan.id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["plan_no"] == "PLAN001"
        assert data["id"] == plan.id
    
    def test_update_production_plan(self, client: TestClient, db: Session, sample_order):
        """测试更新生产计划"""
        plan = ProductionPlan(
            plan_no="PLAN001",
            plan_name="测试计划",
            order_id=sample_order.id,
            product_name="测试产品",
            quantity=100,
            unit="件",
            plan_start_date=datetime.now() + timedelta(days=1),
            plan_end_date=datetime.now() + timedelta(days=15)
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        
        update_data = {
            "plan_name": "更新后的计划",
            "quantity": 150,
            "priority": PlanPriority.HIGH,
            "responsible_person": "李四"
        }
        
        response = client.put(f"/api/v1/production/plans/{plan.id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["plan_name"] == update_data["plan_name"]
        assert data["quantity"] == update_data["quantity"]
        assert data["priority"] == update_data["priority"]
    
    def test_confirm_production_plan(self, client: TestClient, db: Session, sample_order):
        """测试确认生产计划"""
        plan = ProductionPlan(
            plan_no="PLAN001",
            plan_name="测试计划",
            order_id=sample_order.id,
            product_name="测试产品",
            quantity=100,
            unit="件",
            plan_start_date=datetime.now() + timedelta(days=1),
            plan_end_date=datetime.now() + timedelta(days=15),
            status=PlanStatus.DRAFT
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        
        response = client.post(f"/api/v1/production/plans/{plan.id}/confirm")
        assert response.status_code == 200
        
        db.refresh(plan)
        assert plan.status == PlanStatus.CONFIRMED
    
    def test_start_production_plan(self, client: TestClient, db: Session, sample_order):
        """测试启动生产计划"""
        plan = ProductionPlan(
            plan_no="PLAN001",
            plan_name="测试计划",
            order_id=sample_order.id,
            product_name="测试产品",
            quantity=100,
            unit="件",
            plan_start_date=datetime.now(),
            plan_end_date=datetime.now() + timedelta(days=15),
            status=PlanStatus.CONFIRMED
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        
        response = client.post(f"/api/v1/production/plans/{plan.id}/start")
        assert response.status_code == 200
        
        db.refresh(plan)
        assert plan.status == PlanStatus.IN_PROGRESS
        assert plan.actual_start_date is not None


class TestProductionStageAPI:
    """生产阶段API测试"""
    
    @pytest.fixture
    def sample_production_plan(self, db: Session):
        """创建示例生产计划"""
        plan = ProductionPlan(
            plan_no="PLAN001",
            plan_name="测试计划",
            product_name="测试产品",
            quantity=100,
            unit="件",
            plan_start_date=datetime.now() + timedelta(days=1),
            plan_end_date=datetime.now() + timedelta(days=15)
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
        return plan
    
    @pytest.fixture
    def sample_stage_data(self, sample_production_plan):
        """示例生产阶段数据"""
        return {
            "stage_no": "STAGE001",
            "stage_name": "原料准备",
            "plan_id": sample_production_plan.id,
            "sequence": 1,
            "description": "准备生产所需原料",
            "plan_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "plan_end_date": (datetime.now() + timedelta(days=3)).isoformat(),
            "workshop": "仓库",
            "responsible_person": "王五",
            "required_skills": "物料管理",
            "quality_checkpoints": "原料质量检查",
            "acceptance_criteria": "原料符合规格要求"
        }
    
    def test_create_production_stage(self, client: TestClient, db: Session, sample_stage_data):
        """测试创建生产阶段"""
        response = client.post("/api/v1/production/stages/", json=sample_stage_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["stage_no"] == sample_stage_data["stage_no"]
        assert data["stage_name"] == sample_stage_data["stage_name"]
        assert data["sequence"] == sample_stage_data["sequence"]
        assert data["status"] == StageStatus.PENDING.value
    
    def test_get_production_stages(self, client: TestClient, db: Session, sample_production_plan):
        """测试获取生产阶段列表"""
        # 创建测试阶段
        stage = ProductionStage(
            stage_no="STAGE001",
            stage_name="测试阶段",
            plan_id=sample_production_plan.id,
            sequence=1,
            plan_start_date=datetime.now() + timedelta(days=1),
            plan_end_date=datetime.now() + timedelta(days=3)
        )
        db.add(stage)
        db.commit()
        
        response = client.get(f"/api/v1/production/plans/{sample_production_plan.id}/stages")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["items"]) >= 1
    
    def test_start_production_stage(self, client: TestClient, db: Session, sample_production_plan):
        """测试启动生产阶段"""
        stage = ProductionStage(
            stage_no="STAGE001",
            stage_name="测试阶段",
            plan_id=sample_production_plan.id,
            sequence=1,
            plan_start_date=datetime.now(),
            plan_end_date=datetime.now() + timedelta(days=3),
            status=StageStatus.PENDING
        )
        db.add(stage)
        db.commit()
        db.refresh(stage)
        
        response = client.post(f"/api/v1/production/stages/{stage.id}/start")
        assert response.status_code == 200
        
        db.refresh(stage)
        assert stage.status == StageStatus.IN_PROGRESS
        assert stage.actual_start_date is not None
    
    def test_complete_production_stage(self, client: TestClient, db: Session, sample_production_plan):
        """测试完成生产阶段"""
        stage = ProductionStage(
            stage_no="STAGE001",
            stage_name="测试阶段",
            plan_id=sample_production_plan.id,
            sequence=1,
            plan_start_date=datetime.now(),
            plan_end_date=datetime.now() + timedelta(days=3),
            actual_start_date=datetime.now(),
            status=StageStatus.IN_PROGRESS
        )
        db.add(stage)
        db.commit()
        db.refresh(stage)
        
        completion_data = {
            "completion_notes": "阶段顺利完成",
            "quality_result": "合格"
        }
        
        response = client.post(
            f"/api/v1/production/stages/{stage.id}/complete",
            json=completion_data
        )
        assert response.status_code == 200
        
        db.refresh(stage)
        assert stage.status == StageStatus.COMPLETED
        assert stage.actual_end_date is not None


class TestProductionOrderAPI:
    """生产订单API测试"""
    
    @pytest.fixture
    def sample_equipment(self, db: Session):
        """创建示例设备"""
        equipment = Equipment(
            equipment_id="EQ001",
            name="测试设备",
            type="生产设备",
            capacity=10.0,
            status=EquipmentStatus.AVAILABLE
        )
        db.add(equipment)
        db.commit()
        db.refresh(equipment)
        return equipment
    
    @pytest.fixture
    def sample_order_data(self, sample_equipment):
        """示例生产订单数据"""
        return {
            "order_id": "PO001",
            "product_name": "测试产品",
            "quantity": 100,
            "priority": Priority.NORMAL,
            "due_date": (datetime.now() + timedelta(days=7)).isoformat(),
            "estimated_duration": 8.0,
            "equipment_id": sample_equipment.id,
            "customer": "测试客户",
            "notes": "测试订单"
        }
    
    def test_create_production_order(self, client: TestClient, db: Session, sample_order_data):
        """测试创建生产订单"""
        response = client.post("/api/v1/production/orders/", json=sample_order_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["order_id"] == sample_order_data["order_id"]
        assert data["product_name"] == sample_order_data["product_name"]
        assert data["status"] == OrderStatus.PENDING.value
    
    def test_schedule_production_order(self, client: TestClient, db: Session, sample_equipment):
        """测试排产生产订单"""
        order = ProductionOrder(
            order_id="PO001",
            product_name="测试产品",
            quantity=100,
            due_date=datetime.now() + timedelta(days=7),
            estimated_duration=8.0,
            equipment_id=sample_equipment.id,
            status=OrderStatus.PENDING
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        
        schedule_data = {
            "scheduled_start": (datetime.now() + timedelta(hours=1)).isoformat(),
            "scheduled_end": (datetime.now() + timedelta(hours=9)).isoformat()
        }
        
        response = client.post(
            f"/api/v1/production/orders/{order.id}/schedule",
            json=schedule_data
        )
        assert response.status_code == 200
        
        db.refresh(order)
        assert order.status == OrderStatus.SCHEDULED
        assert order.scheduled_start is not None
        assert order.scheduled_end is not None
    
    def test_start_production_order(self, client: TestClient, db: Session, sample_equipment):
        """测试开始生产订单"""
        order = ProductionOrder(
            order_id="PO001",
            product_name="测试产品",
            quantity=100,
            due_date=datetime.now() + timedelta(days=7),
            estimated_duration=8.0,
            equipment_id=sample_equipment.id,
            scheduled_start=datetime.now(),
            scheduled_end=datetime.now() + timedelta(hours=8),
            status=OrderStatus.SCHEDULED
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        
        response = client.post(f"/api/v1/production/orders/{order.id}/start")
        assert response.status_code == 200
        
        db.refresh(order)
        assert order.status == OrderStatus.IN_PROGRESS
        assert order.actual_start is not None
        
        # 验证设备状态变为忙碌
        db.refresh(sample_equipment)
        assert sample_equipment.status == EquipmentStatus.BUSY
    
    def test_complete_production_order(self, client: TestClient, db: Session, sample_equipment):
        """测试完成生产订单"""
        order = ProductionOrder(
            order_id="PO001",
            product_name="测试产品",
            quantity=100,
            due_date=datetime.now() + timedelta(days=7),
            estimated_duration=8.0,
            equipment_id=sample_equipment.id,
            actual_start=datetime.now(),
            status=OrderStatus.IN_PROGRESS
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        
        completion_data = {
            "actual_quantity": 98,
            "quality_result": "合格",
            "notes": "生产完成，2件次品"
        }
        
        response = client.post(
            f"/api/v1/production/orders/{order.id}/complete",
            json=completion_data
        )
        assert response.status_code == 200
        
        db.refresh(order)
        assert order.status == OrderStatus.COMPLETED
        assert order.actual_end is not None
        assert order.progress == 100.0
        
        # 验证设备状态恢复为可用
        db.refresh(sample_equipment)
        assert sample_equipment.status == EquipmentStatus.AVAILABLE


class TestSchedulingAPI:
    """排产调度API测试"""
    
    @pytest.fixture
    def sample_equipment_list(self, db: Session):
        """创建示例设备列表"""
        equipment_list = [
            Equipment(
                equipment_id="EQ001",
                name="设备1",
                type="生产设备",
                capacity=10.0,
                status=EquipmentStatus.AVAILABLE
            ),
            Equipment(
                equipment_id="EQ002",
                name="设备2",
                type="生产设备",
                capacity=15.0,
                status=EquipmentStatus.AVAILABLE
            )
        ]
        
        for equipment in equipment_list:
            db.add(equipment)
        db.commit()
        
        for equipment in equipment_list:
            db.refresh(equipment)
        
        return equipment_list
    
    @pytest.fixture
    def sample_orders_list(self, db: Session, sample_equipment_list):
        """创建示例订单列表"""
        orders_list = [
            ProductionOrder(
                order_id="PO001",
                product_name="产品A",
                quantity=100,
                priority=Priority.HIGH,
                due_date=datetime.now() + timedelta(days=3),
                estimated_duration=6.0,
                status=OrderStatus.PENDING
            ),
            ProductionOrder(
                order_id="PO002",
                product_name="产品B",
                quantity=50,
                priority=Priority.NORMAL,
                due_date=datetime.now() + timedelta(days=5),
                estimated_duration=4.0,
                status=OrderStatus.PENDING
            ),
            ProductionOrder(
                order_id="PO003",
                product_name="产品C",
                quantity=200,
                priority=Priority.URGENT,
                due_date=datetime.now() + timedelta(days=2),
                estimated_duration=10.0,
                status=OrderStatus.PENDING
            )
        ]
        
        for order in orders_list:
            db.add(order)
        db.commit()
        
        for order in orders_list:
            db.refresh(order)
        
        return orders_list
    
    def test_auto_schedule_orders(self, client: TestClient, db: Session, sample_equipment_list, sample_orders_list):
        """测试自动排产"""
        schedule_params = {
            "algorithm": "priority_first",
            "start_time": datetime.now().isoformat(),
            "consider_maintenance": True
        }
        
        response = client.post("/api/v1/scheduling/auto-schedule", json=schedule_params)
        assert response.status_code == 200
        
        data = response.json()
        assert "scheduled_orders" in data
        assert "optimization_result" in data
        assert len(data["scheduled_orders"]) > 0
    
    def test_get_schedule_gantt(self, client: TestClient, db: Session, sample_equipment_list):
        """测试获取甘特图数据"""
        # 创建已排产的订单
        order = ProductionOrder(
            order_id="PO001",
            product_name="测试产品",
            quantity=100,
            due_date=datetime.now() + timedelta(days=7),
            estimated_duration=8.0,
            equipment_id=sample_equipment_list[0].id,
            scheduled_start=datetime.now() + timedelta(hours=1),
            scheduled_end=datetime.now() + timedelta(hours=9),
            status=OrderStatus.SCHEDULED
        )
        db.add(order)
        db.commit()
        
        response = client.get("/api/v1/scheduling/gantt")
        assert response.status_code == 200
        
        data = response.json()
        assert "equipment_schedules" in data
        assert len(data["equipment_schedules"]) > 0
    
    def test_reschedule_order(self, client: TestClient, db: Session, sample_equipment_list):
        """测试重新排产"""
        order = ProductionOrder(
            order_id="PO001",
            product_name="测试产品",
            quantity=100,
            due_date=datetime.now() + timedelta(days=7),
            estimated_duration=8.0,
            equipment_id=sample_equipment_list[0].id,
            scheduled_start=datetime.now() + timedelta(hours=1),
            scheduled_end=datetime.now() + timedelta(hours=9),
            status=OrderStatus.SCHEDULED
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        
        reschedule_data = {
            "new_equipment_id": sample_equipment_list[1].id,
            "new_start_time": (datetime.now() + timedelta(hours=2)).isoformat(),
            "reason": "设备维护"
        }
        
        response = client.post(
            f"/api/v1/scheduling/orders/{order.id}/reschedule",
            json=reschedule_data
        )
        assert response.status_code == 200
        
        db.refresh(order)
        assert order.equipment_id == sample_equipment_list[1].id
    
    def test_get_equipment_utilization(self, client: TestClient, db: Session, sample_equipment_list):
        """测试获取设备利用率"""
        # 创建一些历史订单数据
        order = ProductionOrder(
            order_id="PO001",
            product_name="测试产品",
            quantity=100,
            due_date=datetime.now(),
            estimated_duration=8.0,
            actual_duration=7.5,
            equipment_id=sample_equipment_list[0].id,
            actual_start=datetime.now() - timedelta(hours=8),
            actual_end=datetime.now() - timedelta(minutes=30),
            status=OrderStatus.COMPLETED
        )
        db.add(order)
        db.commit()
        
        response = client.get("/api/v1/scheduling/equipment-utilization")
        assert response.status_code == 200
        
        data = response.json()
        assert "equipment_utilization" in data
        assert len(data["equipment_utilization"]) > 0


class TestProductionIntegration:
    """生产管理集成测试"""
    
    def test_complete_production_workflow(self, client: TestClient, db: Session):
        """测试完整的生产工作流程"""
        # 1. 创建订单
        order = Order(
            order_no="ORD001",
            customer_name="测试客户",
            product_name="测试产品",
            quantity=100,
            delivery_date=datetime.now() + timedelta(days=30)
        )
        db.add(order)
        db.commit()
        db.refresh(order)
        
        # 2. 创建生产计划
        plan_data = {
            "plan_no": "PLAN001",
            "plan_name": "测试生产计划",
            "order_id": order.id,
            "product_name": "测试产品",
            "quantity": 100,
            "unit": "件",
            "plan_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "plan_end_date": (datetime.now() + timedelta(days=15)).isoformat(),
            "workshop": "车间A"
        }
        
        response = client.post("/api/v1/production/plans/", json=plan_data)
        assert response.status_code == 201
        plan_id = response.json()["id"]
        
        # 3. 添加生产阶段
        stage_data = {
            "stage_no": "STAGE001",
            "stage_name": "原料准备",
            "plan_id": plan_id,
            "sequence": 1,
            "plan_start_date": (datetime.now() + timedelta(days=1)).isoformat(),
            "plan_end_date": (datetime.now() + timedelta(days=3)).isoformat()
        }
        
        response = client.post("/api/v1/production/stages/", json=stage_data)
        assert response.status_code == 201
        stage_id = response.json()["id"]
        
        # 4. 确认生产计划
        response = client.post(f"/api/v1/production/plans/{plan_id}/confirm")
        assert response.status_code == 200
        
        # 5. 启动生产计划
        response = client.post(f"/api/v1/production/plans/{plan_id}/start")
        assert response.status_code == 200
        
        # 6. 启动生产阶段
        response = client.post(f"/api/v1/production/stages/{stage_id}/start")
        assert response.status_code == 200
        
        # 7. 完成生产阶段
        completion_data = {"completion_notes": "阶段完成"}
        response = client.post(
            f"/api/v1/production/stages/{stage_id}/complete",
            json=completion_data
        )
        assert response.status_code == 200
        
        # 8. 验证计划状态
        response = client.get(f"/api/v1/production/plans/{plan_id}")
        plan = response.json()
        assert plan["status"] == PlanStatus.IN_PROGRESS.value
    
    def test_production_monitoring_dashboard(self, client: TestClient, db: Session):
        """测试生产监控仪表板"""
        # 创建一些测试数据
        plan = ProductionPlan(
            plan_no="PLAN001",
            plan_name="测试计划",
            product_name="测试产品",
            quantity=100,
            unit="件",
            plan_start_date=datetime.now(),
            plan_end_date=datetime.now() + timedelta(days=15),
            status=PlanStatus.IN_PROGRESS,
            progress=60
        )
        db.add(plan)
        db.commit()
        
        response = client.get("/api/v1/production/dashboard")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_plans" in data
        assert "active_plans" in data
        assert "completion_rate" in data
        assert "production_efficiency" in data
    
    def test_production_capacity_analysis(self, client: TestClient, db: Session):
        """测试生产产能分析"""
        # 创建设备数据
        equipment = Equipment(
            equipment_id="EQ001",
            name="测试设备",
            type="生产设备",
            capacity=10.0,
            utilization_rate=0.8
        )
        db.add(equipment)
        db.commit()
        
        response = client.get("/api/v1/production/capacity-analysis")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_capacity" in data
        assert "current_utilization" in data
        assert "bottlenecks" in data
        assert "recommendations" in data