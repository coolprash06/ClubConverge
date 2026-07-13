import api from './api';

export const login = async (memberId, password) => {
  const response = await api.post('/auth/login', { member_id: memberId, password });
  if (response.data.access_token) {
    localStorage.setItem('token', response.data.access_token);
  }
  return response.data;
};

export const logout = () => {
  localStorage.removeItem('token');
};

export const getMe = async () => {
  const response = await api.get('/auth/me');
  return response.data;
};
