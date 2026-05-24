import client from './authApi';

export const projectApi = {
  list: async () => {
    const response = await client.get('/projects');
    return response.data;
  },

  create: async (name: string) => {
    const response = await client.post('/projects', { name });
    return response.data;
  },

  delete: async (projectId: string) => {
    const response = await client.delete(`/projects/${projectId}`);
    return response.data;
  },
};
