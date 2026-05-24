import client from './authApi';

export const contactApi = {
  register: async (data: {
    full_name: string;
    phone_number: string;
    email: string;
    address: string;
  }) => {
    const response = await client.post('/contacts/register', data);
    return response.data;
  },
};
