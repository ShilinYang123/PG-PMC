import { http, HttpResponse } from 'msw';

// 模拟用户数据
const mockUsers = [
  {
    id: 1,
    username: 'testuser',
    email: 'test@example.com',
    role: 'user',
    is_active: true
  },
  {
    id: 2,
    username: 'admin',
    email: 'admin@example.com',
    role: 'admin',
    is_active: true
  }
];

// 模拟订单数据
const mockOrders = [
  {
    id: 1,
    order_number: 'ORD-001',
    customer_name: '客户A',
    product_name: '产品A',
    quantity: 100,
    status: 'pending',
    created_at: '2024-01-01T00:00:00Z'
  },
  {
    id: 2,
    order_number: 'ORD-002',
    customer_name: '客户B',
    product_name: '产品B',
    quantity: 200,
    status: 'in_progress',
    created_at: '2024-01-02T00:00:00Z'
  }
];

// 模拟设备数据
const mockEquipment = [
  {
    id: 1,
    equipment_code: 'EQ-001',
    name: '设备A',
    type: 'production',
    status: 'running',
    location: '车间1'
  },
  {
    id: 2,
    equipment_code: 'EQ-002',
    name: '设备B',
    type: 'testing',
    status: 'idle',
    location: '车间2'
  }
];

export const handlers = [
  // 认证相关
  http.post('/api/auth/login', async ({ request }) => {
    const { username, password } = await request.json();
    
    if (username === 'testuser' && password === 'password') {
      return HttpResponse.json({
        access_token: 'mock-access-token',
        token_type: 'bearer',
        user: mockUsers[0]
      });
    }
    
    if (username === 'admin' && password === 'admin') {
      return HttpResponse.json({
        access_token: 'mock-admin-token',
        token_type: 'bearer',
        user: mockUsers[1]
      });
    }
    
    return HttpResponse.json(
      { detail: 'Invalid credentials' },
      { status: 401 }
    );
  }),

  http.post('/api/auth/register', async ({ request }) => {
    const userData = await request.json();
    const newUser = {
      id: mockUsers.length + 1,
      ...userData,
      role: 'user',
      is_active: true
    };
    mockUsers.push(newUser);
    
    return HttpResponse.json(newUser, { status: 201 });
  }),

  http.get('/api/auth/me', ({ request }) => {
    const authHeader = request.headers.get('Authorization');
    
    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return HttpResponse.json(
        { detail: 'Not authenticated' },
        { status: 401 }
      );
    }
    
    const token = authHeader.split(' ')[1];
    if (token === 'mock-access-token') {
      return HttpResponse.json(mockUsers[0]);
    }
    if (token === 'mock-admin-token') {
      return HttpResponse.json(mockUsers[1]);
    }
    
    return HttpResponse.json(
      { detail: 'Invalid token' },
      { status: 401 }
    );
  }),

  // 订单相关
  http.get('/api/orders', ({ request }) => {
    const url = new URL(request.url);
    const page = parseInt(url.searchParams.get('page') || '1');
    const size = parseInt(url.searchParams.get('size') || '10');
    const search = url.searchParams.get('search');
    
    let filteredOrders = mockOrders;
    
    if (search) {
      filteredOrders = mockOrders.filter(order => 
        order.order_number.includes(search) ||
        order.customer_name.includes(search) ||
        order.product_name.includes(search)
      );
    }
    
    const start = (page - 1) * size;
    const end = start + size;
    const paginatedOrders = filteredOrders.slice(start, end);
    
    return HttpResponse.json({
      items: paginatedOrders,
      total: filteredOrders.length,
      page,
      size,
      pages: Math.ceil(filteredOrders.length / size)
    });
  }),

  http.get('/api/orders/:id', ({ params }) => {
    const order = mockOrders.find(o => o.id === parseInt(params.id));
    
    if (!order) {
      return HttpResponse.json(
        { detail: 'Order not found' },
        { status: 404 }
      );
    }
    
    return HttpResponse.json(order);
  }),

  http.post('/api/orders', async ({ request }) => {
    const orderData = await request.json();
    const newOrder = {
      id: mockOrders.length + 1,
      order_number: `ORD-${String(mockOrders.length + 1).padStart(3, '0')}`,
      ...orderData,
      status: 'pending',
      created_at: new Date().toISOString()
    };
    mockOrders.push(newOrder);
    
    return HttpResponse.json(newOrder, { status: 201 });
  }),

  http.put('/api/orders/:id', async ({ params, request }) => {
    const orderIndex = mockOrders.findIndex(o => o.id === parseInt(params.id));
    
    if (orderIndex === -1) {
      return HttpResponse.json(
        { detail: 'Order not found' },
        { status: 404 }
      );
    }
    
    const updateData = await request.json();
    mockOrders[orderIndex] = { ...mockOrders[orderIndex], ...updateData };
    
    return HttpResponse.json(mockOrders[orderIndex]);
  }),

  http.delete('/api/orders/:id', ({ params }) => {
    const orderIndex = mockOrders.findIndex(o => o.id === parseInt(params.id));
    
    if (orderIndex === -1) {
      return HttpResponse.json(
        { detail: 'Order not found' },
        { status: 404 }
      );
    }
    
    mockOrders.splice(orderIndex, 1);
    return HttpResponse.json({ message: 'Order deleted successfully' });
  }),

  // 设备相关
  http.get('/api/equipment', ({ request }) => {
    const url = new URL(request.url);
    const type = url.searchParams.get('type');
    const status = url.searchParams.get('status');
    
    let filteredEquipment = mockEquipment;
    
    if (type) {
      filteredEquipment = filteredEquipment.filter(eq => eq.type === type);
    }
    
    if (status) {
      filteredEquipment = filteredEquipment.filter(eq => eq.status === status);
    }
    
    return HttpResponse.json({
      items: filteredEquipment,
      total: filteredEquipment.length
    });
  }),

  http.get('/api/equipment/:id', ({ params }) => {
    const equipment = mockEquipment.find(eq => eq.id === parseInt(params.id));
    
    if (!equipment) {
      return HttpResponse.json(
        { detail: 'Equipment not found' },
        { status: 404 }
      );
    }
    
    return HttpResponse.json(equipment);
  }),

  http.post('/api/equipment', async ({ request }) => {
    const equipmentData = await request.json();
    const newEquipment = {
      id: mockEquipment.length + 1,
      equipment_code: `EQ-${String(mockEquipment.length + 1).padStart(3, '0')}`,
      ...equipmentData,
      status: 'idle'
    };
    mockEquipment.push(newEquipment);
    
    return HttpResponse.json(newEquipment, { status: 201 });
  }),

  // 统计数据
  http.get('/api/dashboard/stats', () => {
    return HttpResponse.json({
      total_orders: mockOrders.length,
      pending_orders: mockOrders.filter(o => o.status === 'pending').length,
      total_equipment: mockEquipment.length,
      running_equipment: mockEquipment.filter(eq => eq.status === 'running').length
    });
  }),

  // 错误处理
  http.get('/api/error/500', () => {
    return HttpResponse.json(
      { detail: 'Internal server error' },
      { status: 500 }
    );
  }),

  http.get('/api/error/timeout', () => {
    return new Promise(() => {
      // 永不解析，模拟超时
    });
  })
];