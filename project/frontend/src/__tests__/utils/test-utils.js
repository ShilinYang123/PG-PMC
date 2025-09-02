import React from 'react';
import { render } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import { AuthProvider } from '../../contexts/AuthContext';

// 自定义渲染函数，包含所有必要的Provider
const AllTheProviders = ({ children }) => {
  return (
    <BrowserRouter>
      <ConfigProvider locale={zhCN}>
        <AuthProvider>
          {children}
        </AuthProvider>
      </ConfigProvider>
    </BrowserRouter>
  );
};

const customRender = (ui, options) =>
  render(ui, { wrapper: AllTheProviders, ...options });

// 重新导出所有testing-library的功能
export * from '@testing-library/react';

// 覆盖render方法
export { customRender as render };

// 测试工具函数
export const createMockUser = (overrides = {}) => ({
  id: 1,
  username: 'testuser',
  email: 'test@example.com',
  role: 'user',
  is_active: true,
  ...overrides
});

export const createMockOrder = (overrides = {}) => ({
  id: 1,
  order_number: 'ORD-001',
  customer_name: '测试客户',
  product_name: '测试产品',
  quantity: 100,
  status: 'pending',
  created_at: '2024-01-01T00:00:00Z',
  ...overrides
});

export const createMockEquipment = (overrides = {}) => ({
  id: 1,
  equipment_code: 'EQ-001',
  name: '测试设备',
  type: 'production',
  status: 'running',
  location: '车间1',
  ...overrides
});

// 模拟localStorage
export const mockLocalStorage = {
  getItem: jest.fn(),
  setItem: jest.fn(),
  removeItem: jest.fn(),
  clear: jest.fn()
};

// 模拟API响应
export const mockApiResponse = (data, status = 200) => {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(data),
    text: () => Promise.resolve(JSON.stringify(data))
  });
};

// 模拟API错误
export const mockApiError = (message = 'API Error', status = 500) => {
  return Promise.reject({
    response: {
      status,
      data: { detail: message }
    }
  });
};

// 等待异步操作完成
export const waitForLoadingToFinish = () => {
  return new Promise(resolve => {
    setTimeout(resolve, 0);
  });
};

// 模拟文件上传
export const createMockFile = (name = 'test.txt', size = 1024, type = 'text/plain') => {
  const file = new File(['test content'], name, { type });
  Object.defineProperty(file, 'size', { value: size });
  return file;
};

// 模拟拖拽事件
export const createMockDragEvent = (files = []) => {
  return {
    preventDefault: jest.fn(),
    stopPropagation: jest.fn(),
    dataTransfer: {
      files,
      items: files.map(file => ({
        kind: 'file',
        type: file.type,
        getAsFile: () => file
      })),
      types: ['Files']
    }
  };
};