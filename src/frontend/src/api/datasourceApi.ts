import client from './authApi';

export const datasourceApi = {
  saveGdriveCredentials: async (clientId: string, clientSecret: string) => {
    const response = await client.post('/datasources/gdrive/credentials', {
      client_id: clientId,
      client_secret: clientSecret,
    });
    return response.data;
  },

  getGdriveCredentials: async () => {
    const response = await client.get('/datasources/gdrive/credentials');
    return response.data;
  },

  importGdrive: async (projectId: string) => {
    const response = await client.post('/datasources/gdrive/import', {
      project_id: projectId,
    });
    return response.data;
  },

  addGdrive: async (projectId: string, clientId: string, clientSecret: string) => {
    const response = await client.post('/datasources/gdrive', {
      project_id: projectId,
      client_id: clientId,
      client_secret: clientSecret,
    });
    return response.data;
  },

  addGmaps: async (projectId: string, mapsUrl: string) => {
    const response = await client.post('/datasources/gmaps', {
      project_id: projectId,
      maps_url: mapsUrl,
    });
    return response.data;
  },

  uploadDocument: async (projectId: string, file: File) => {
    const formData = new FormData();
    formData.append('project_id', projectId);
    formData.append('file', file);
    const response = await client.post('/datasources/document', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  saveContext: async (
    projectId: string,
    payload: {
      title: string;
      content: string;
      source_type: string;
      source_identifier?: string;
      metadata?: Record<string, unknown>;
    },
  ) => {
    const response = await client.post(`/projects/${projectId}/context`, payload);
    return response.data;
  },

  listContext: async (projectId: string) => {
    const response = await client.get(`/projects/${projectId}/context`);
    return response.data;
  },

  deleteContext: async (projectId: string, chunkId: string) => {
    const response = await client.delete(`/projects/${projectId}/context/${chunkId}`);
    return response.data;
  },
};
