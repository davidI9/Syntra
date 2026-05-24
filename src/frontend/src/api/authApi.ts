import axios from 'axios';

const API_BASE = '/api';

const client = axios.create({
  baseURL: API_BASE,
});

// Interceptor para agregar token
client.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('sessionToken');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  validateKey: async (key: string) => {
    const response = await client.post('/auth/validate-key', { key });
    return response.data;
  },
};

export default client;
