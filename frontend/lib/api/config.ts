export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export const AUTH_LOGIN_URL = `${API_BASE_URL}/auth/login`;