import { login, register, getCurrentUser, logout, refreshToken } from '../../services/authService';
import { mockApiResponse, mockApiError } from '../utils/test-utils';

// 模拟axios
jest.mock('axios', () => ({
  create: jest.fn(() => ({
    post: jest.fn(),
    get: jest.fn(),
    put: jest.fn(),
    delete: jest.fn(),
    interceptors: {
      request: { use: jest.fn() },
      response: { use: jest.fn() }
    }
  })),
  post: jest.fn(),
  get: jest.fn()
}));

import axios from 'axios';

describe('AuthService', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    localStorage.clear();
  });

  describe('login', () => {
    it('应该成功登录并返回用户数据', async () => {
      const mockResponse = {
        access_token: 'mock-token',
        token_type: 'bearer',
        user: {
          id: 1,
          username: 'testuser',
          email: 'test@example.com',
          role: 'user'
        }
      };

      axios.post.mockResolvedValue({ data: mockResponse });

      const credentials = {
        username: 'testuser',
        password: 'password'
      };

      const result = await login(credentials);

      expect(axios.post).toHaveBeenCalledWith('/api/auth/login', credentials);
      expect(result).toEqual(mockResponse);
      expect(localStorage.getItem('access_token')).toBe('mock-token');
      expect(localStorage.getItem('user')).toBe(JSON.stringify(mockResponse.user));
    });

    it('应该在登录失败时抛出错误', async () => {
      const errorResponse = {
        response: {
          status: 401,
          data: { detail: '用户名或密码错误' }
        }
      };

      axios.post.mockRejectedValue(errorResponse);

      const credentials = {
        username: 'wronguser',
        password: 'wrongpassword'
      };

      await expect(login(credentials)).rejects.toEqual(errorResponse);
      expect(localStorage.getItem('access_token')).toBeNull();
    });

    it('应该处理网络错误', async () => {
      const networkError = new Error('Network Error');
      axios.post.mockRejectedValue(networkError);

      const credentials = {
        username: 'testuser',
        password: 'password'
      };

      await expect(login(credentials)).rejects.toThrow('Network Error');
    });
  });

  describe('register', () => {
    it('应该成功注册新用户', async () => {
      const mockResponse = {
        id: 1,
        username: 'newuser',
        email: 'newuser@example.com',
        role: 'user',
        is_active: true
      };

      axios.post.mockResolvedValue({ data: mockResponse });

      const userData = {
        username: 'newuser',
        email: 'newuser@example.com',
        password: 'password'
      };

      const result = await register(userData);

      expect(axios.post).toHaveBeenCalledWith('/api/auth/register', userData);
      expect(result).toEqual(mockResponse);
    });

    it('应该在用户名已存在时抛出错误', async () => {
      const errorResponse = {
        response: {
          status: 400,
          data: { detail: '用户名已存在' }
        }
      };

      axios.post.mockRejectedValue(errorResponse);

      const userData = {
        username: 'existinguser',
        email: 'existing@example.com',
        password: 'password'
      };

      await expect(register(userData)).rejects.toEqual(errorResponse);
    });
  });

  describe('getCurrentUser', () => {
    it('应该返回当前用户信息', async () => {
      const mockUser = {
        id: 1,
        username: 'testuser',
        email: 'test@example.com',
        role: 'user'
      };

      // 设置token
      localStorage.setItem('access_token', 'mock-token');
      axios.get.mockResolvedValue({ data: mockUser });

      const result = await getCurrentUser();

      expect(axios.get).toHaveBeenCalledWith('/api/auth/me');
      expect(result).toEqual(mockUser);
    });

    it('应该在没有token时抛出错误', async () => {
      const errorResponse = {
        response: {
          status: 401,
          data: { detail: 'Not authenticated' }
        }
      };

      axios.get.mockRejectedValue(errorResponse);

      await expect(getCurrentUser()).rejects.toEqual(errorResponse);
    });

    it('应该在token无效时抛出错误', async () => {
      localStorage.setItem('access_token', 'invalid-token');
      
      const errorResponse = {
        response: {
          status: 401,
          data: { detail: 'Invalid token' }
        }
      };

      axios.get.mockRejectedValue(errorResponse);

      await expect(getCurrentUser()).rejects.toEqual(errorResponse);
    });
  });

  describe('logout', () => {
    it('应该清除本地存储的认证信息', () => {
      // 设置初始数据
      localStorage.setItem('access_token', 'mock-token');
      localStorage.setItem('refresh_token', 'mock-refresh-token');
      localStorage.setItem('user', JSON.stringify({ id: 1, username: 'testuser' }));

      logout();

      expect(localStorage.getItem('access_token')).toBeNull();
      expect(localStorage.getItem('refresh_token')).toBeNull();
      expect(localStorage.getItem('user')).toBeNull();
    });

    it('应该在没有存储数据时正常工作', () => {
      expect(() => logout()).not.toThrow();
    });
  });

  describe('refreshToken', () => {
    it('应该成功刷新token', async () => {
      const mockResponse = {
        access_token: 'new-mock-token',
        token_type: 'bearer'
      };

      localStorage.setItem('refresh_token', 'mock-refresh-token');
      axios.post.mockResolvedValue({ data: mockResponse });

      const result = await refreshToken();

      expect(axios.post).toHaveBeenCalledWith('/api/auth/refresh', {
        refresh_token: 'mock-refresh-token'
      });
      expect(result).toEqual(mockResponse);
      expect(localStorage.getItem('access_token')).toBe('new-mock-token');
    });

    it('应该在没有refresh token时抛出错误', async () => {
      await expect(refreshToken()).rejects.toThrow('No refresh token available');
    });

    it('应该在refresh token无效时抛出错误', async () => {
      localStorage.setItem('refresh_token', 'invalid-refresh-token');
      
      const errorResponse = {
        response: {
          status: 401,
          data: { detail: 'Invalid refresh token' }
        }
      };

      axios.post.mockRejectedValue(errorResponse);

      await expect(refreshToken()).rejects.toEqual(errorResponse);
    });
  });

  describe('token管理', () => {
    it('应该正确存储和检索token', () => {
      const token = 'test-token';
      const user = { id: 1, username: 'testuser' };

      // 模拟登录成功后的存储
      localStorage.setItem('access_token', token);
      localStorage.setItem('user', JSON.stringify(user));

      expect(localStorage.getItem('access_token')).toBe(token);
      expect(JSON.parse(localStorage.getItem('user'))).toEqual(user);
    });

    it('应该处理损坏的用户数据', () => {
      localStorage.setItem('user', 'invalid-json');

      expect(() => {
        JSON.parse(localStorage.getItem('user'));
      }).toThrow();
    });
  });
});