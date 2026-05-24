import client from './authApi';

export const chatApi = {
  sendMessage: async (projectId: string, message: string) => {
    const response = await client.post('/chat/message', {
      project_id: projectId,
      message,
    });
    return response.data;
  },
};
