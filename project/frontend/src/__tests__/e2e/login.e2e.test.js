import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { render } from '../utils/test-utils';
import App from '../../App';
import { server } from '../../mocks/server';
import { http, HttpResponse } from 'msw';

describe('登录流程 E2E 测试', () => {
  const user = userEvent.setup();

  beforeEach(() => {
    // 清除localStorage
    localStorage.clear();
    
    // 重置MSW处理程序
    server.resetHandlers();
  });

  it('应该完成完整的登录流程', async () => {
    render(<App />);

    // 1. 验证初始状态 - 应该显示登录页面
    expect(screen.getByText(/登录/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/用户名/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/密码/i)).toBeInTheDocument();

    // 2. 输入登录凭据
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });

    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');

    // 3. 提交登录表单
    await user.click(loginButton);

    // 4. 验证登录成功后跳转到仪表板
    await waitFor(() => {
      expect(screen.getByText(/仪表板/i)).toBeInTheDocument();
    }, { timeout: 5000 });

    // 5. 验证用户信息显示
    expect(screen.getByText(/testuser/i)).toBeInTheDocument();

    // 6. 验证导航菜单可用
    expect(screen.getByText(/订单管理/i)).toBeInTheDocument();
    expect(screen.getByText(/设备管理/i)).toBeInTheDocument();
  });

  it('应该处理登录失败的情况', async () => {
    // 模拟登录失败
    server.use(
      http.post('/api/auth/login', () => {
        return HttpResponse.json(
          { detail: '用户名或密码错误' },
          { status: 401 }
        );
      })
    );

    render(<App />);

    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });

    await user.type(usernameInput, 'wronguser');
    await user.type(passwordInput, 'wrongpassword');
    await user.click(loginButton);

    // 验证错误消息显示
    await waitFor(() => {
      expect(screen.getByText(/用户名或密码错误/i)).toBeInTheDocument();
    });

    // 验证仍在登录页面
    expect(screen.getByLabelText(/用户名/i)).toBeInTheDocument();
  });

  it('应该完成登录后的导航流程', async () => {
    render(<App />);

    // 登录
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });

    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    await user.click(loginButton);

    // 等待登录完成
    await waitFor(() => {
      expect(screen.getByText(/仪表板/i)).toBeInTheDocument();
    });

    // 导航到订单管理
    const orderMenuItem = screen.getByText(/订单管理/i);
    await user.click(orderMenuItem);

    await waitFor(() => {
      expect(screen.getByText(/订单列表/i)).toBeInTheDocument();
    });

    // 导航到设备管理
    const equipmentMenuItem = screen.getByText(/设备管理/i);
    await user.click(equipmentMenuItem);

    await waitFor(() => {
      expect(screen.getByText(/设备列表/i)).toBeInTheDocument();
    });
  });

  it('应该完成登出流程', async () => {
    render(<App />);

    // 先登录
    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });

    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    await user.click(loginButton);

    await waitFor(() => {
      expect(screen.getByText(/仪表板/i)).toBeInTheDocument();
    });

    // 点击用户菜单
    const userMenu = screen.getByText(/testuser/i);
    await user.click(userMenu);

    // 点击登出
    const logoutButton = screen.getByText(/登出/i);
    await user.click(logoutButton);

    // 验证返回登录页面
    await waitFor(() => {
      expect(screen.getByText(/登录/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/用户名/i)).toBeInTheDocument();
    });

    // 验证localStorage被清除
    expect(localStorage.getItem('access_token')).toBeNull();
    expect(localStorage.getItem('user')).toBeNull();
  });

  it('应该处理会话过期的情况', async () => {
    // 先设置一个过期的token
    localStorage.setItem('access_token', 'expired-token');
    localStorage.setItem('user', JSON.stringify({ id: 1, username: 'testuser' }));

    // 模拟API返回401错误
    server.use(
      http.get('/api/auth/me', () => {
        return HttpResponse.json(
          { detail: 'Token expired' },
          { status: 401 }
        );
      })
    );

    render(<App />);

    // 应该自动跳转到登录页面
    await waitFor(() => {
      expect(screen.getByText(/登录/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/用户名/i)).toBeInTheDocument();
    });

    // 验证localStorage被清除
    expect(localStorage.getItem('access_token')).toBeNull();
  });

  it('应该处理网络错误', async () => {
    // 模拟网络错误
    server.use(
      http.post('/api/auth/login', () => {
        return HttpResponse.error();
      })
    );

    render(<App />);

    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });

    await user.type(usernameInput, 'testuser');
    await user.type(passwordInput, 'password');
    await user.click(loginButton);

    // 验证网络错误消息
    await waitFor(() => {
      expect(screen.getByText(/网络错误/i)).toBeInTheDocument();
    });
  });

  it('应该支持管理员登录和权限验证', async () => {
    render(<App />);

    const usernameInput = screen.getByLabelText(/用户名/i);
    const passwordInput = screen.getByLabelText(/密码/i);
    const loginButton = screen.getByRole('button', { name: /登录/i });

    // 使用管理员凭据登录
    await user.type(usernameInput, 'admin');
    await user.type(passwordInput, 'admin');
    await user.click(loginButton);

    await waitFor(() => {
      expect(screen.getByText(/仪表板/i)).toBeInTheDocument();
    });

    // 验证管理员特有的菜单项
    expect(screen.getByText(/用户管理/i)).toBeInTheDocument();
    expect(screen.getByText(/系统设置/i)).toBeInTheDocument();

    // 验证管理员标识
    expect(screen.getByText(/管理员/i)).toBeInTheDocument();
  });
});