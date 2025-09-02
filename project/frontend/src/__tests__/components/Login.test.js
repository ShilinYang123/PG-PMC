import React from 'react';
import { screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { render, mockApiResponse, mockApiError } from '../utils/test-utils';
import Login from '../../components/Login';
import * as authService from '../../services/authService';

// 模拟authService
jest.mock('../../services/authService');

// 模拟react-router-dom
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate
}));

describe('Login Component', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    jest.clearAllMocks();
    mockNavigate.mockClear();
  });

  it('应该渲染登录表单', () => {
    render(<Login />);
    
    expect(screen.getByLabelText(/用户名/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/密码/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /登录/i })).toBeInTheDocument();
  });

  it('应该显示必填字段验证错误', async () => {
    render(<Login />);
    
    const loginButton = screen.getByRole('button', { name: /登录/i });
    await user.click(loginButton);
    
    await waitFor(() => {
      expect(screen.getByText(/请输入用户名/i)).toBeInTheDocument();
      expect(screen.getByText(/请输入密码/i)).toBeInTheDocument();
    });
  });

  it('应该在输入有效凭据时成功登录', async () => {
    const mockLoginResponse = {
      access_token: 'mock-token',
      token_type: 'bearer',
      user: {
        id: 1,
        username: 'testuser',
        email: 'test@example.com',
        role: 'user'
      }
    };
    
    authService.login.mockResolvedValue(mockLoginResponse);
    
    render(<Login />);
    
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });
    
    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    await user.click(loginButton);
    
    await waitFor(() => {
      expect(authService.login).toHaveBeenCalledWith({
        username: 'testuser',
        password: 'password'
      });
      expect(mockNavigate).toHaveBeenCalledWith('/dashboard');
    });
  });

  it('应该在登录失败时显示错误消息', async () => {
    authService.login.mockRejectedValue({
      response: {
        status: 401,
        data: { detail: '用户名或密码错误' }
      }
    });
    
    render(<Login />);
    
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });
    
    await user.type(usernameInput, 'wronguser');
    await user.type(passwordInput, 'wrongpassword');
    await user.click(loginButton);
    
    await waitFor(() => {
      expect(screen.getByText(/用户名或密码错误/i)).toBeInTheDocument();
    });
  });

  it('应该在登录过程中显示加载状态', async () => {
    // 创建一个永不解析的Promise来模拟加载状态
    authService.login.mockImplementation(() => new Promise(() => {}));
    
    render(<Login />);
    
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });
    
    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    await user.click(loginButton);
    
    // 检查按钮是否显示加载状态
    expect(loginButton).toBeDisabled();
    expect(screen.getByText(/登录中.../i)).toBeInTheDocument();
  });

  it('应该支持回车键提交表单', async () => {
    const mockLoginResponse = {
      access_token: 'mock-token',
      token_type: 'bearer',
      user: { id: 1, username: 'testuser' }
    };
    
    authService.login.mockResolvedValue(mockLoginResponse);
    
    render(<Login />);
    
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    
    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    
    // 在密码输入框中按回车
    fireEvent.keyDown(passwordInput, { key: 'Enter', code: 'Enter' });
    
    await waitFor(() => {
      expect(authService.login).toHaveBeenCalled();
    });
  });

  it('应该清除之前的错误消息', async () => {
    // 首先触发一个错误
    authService.login.mockRejectedValueOnce({
      response: {
        status: 401,
        data: { detail: '用户名或密码错误' }
      }
    });
    
    render(<Login />);
    
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });
    
    // 第一次登录失败
    await user.type(usernameInput, 'wronguser');
    await user.type(passwordInput, 'wrongpassword');
    await user.click(loginButton);
    
    await waitFor(() => {
      expect(screen.getByText(/用户名或密码错误/i)).toBeInTheDocument();
    });
    
    // 清空输入并重新输入
    await user.clear(usernameInput);
    await user.clear(passwordInput);
    
    // 模拟成功登录
    authService.login.mockResolvedValue({
      access_token: 'mock-token',
      user: { id: 1, username: 'testuser' }
    });
    
    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    await user.click(loginButton);
    
    // 错误消息应该被清除
    await waitFor(() => {
      expect(screen.queryByText(/用户名或密码错误/i)).not.toBeInTheDocument();
    });
  });

  it('应该处理网络错误', async () => {
    authService.login.mockRejectedValue(new Error('Network Error'));
    
    render(<Login />);
    
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });
    
    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    await user.click(loginButton);
    
    await waitFor(() => {
      expect(screen.getByText(/网络错误，请稍后重试/i)).toBeInTheDocument();
    });
  });
});