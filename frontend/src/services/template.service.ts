import api from './api';

export interface Template {
  id: string;
  name: string;
  description?: string;
  is_system: boolean;
  creator_id?: string;
  latex_skeleton: string;
  metadata?: Record<string, unknown>;
  thumbnail_url?: string;
  category?: string;
  is_active: boolean;
}

class TemplateService {
  async getAll(): Promise<Template[]> {
    const response = await api.get('/templates');
    return response.data;
  }

  async getById(id: string): Promise<Template> {
    const response = await api.get(`/templates/${id}`);
    return response.data;
  }

  async getSystemTemplates(): Promise<Template[]> {
    const response = await api.get('/templates/system');
    return response.data;
  }

  async create(data: Partial<Template>): Promise<Template> {
    const response = await api.post('/templates', data);
    return response.data;
  }

  async update(id: string, data: Partial<Template>): Promise<Template> {
    const response = await api.put(`/templates/${id}`, data);
    return response.data;
  }

  async delete(id: string): Promise<void> {
    await api.delete(`/templates/${id}`);
  }
}

const templateService = new TemplateService();
export default templateService;