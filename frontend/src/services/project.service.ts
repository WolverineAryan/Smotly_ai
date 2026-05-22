import api from './api';

export interface Project {
  id: string;
  name: string;
  description?: string;
  user_id: string;
  template_id?: string;
  status: 'active' | 'draft' | 'completed' | 'archived';
  created_at: string;
  updated_at: string;
}

export interface Resource {
  id: string;
  project_id: string;
  type: 'text' | 'data_note' | 'attachment';
  title: string;
  content?: string;
  file_path?: string;
  file_name?: string;
  file_size?: number;
  order_index: number;
  created_at: string;
}

export interface Generation {
  id: string;
  project_id: string;
  template_id?: string;
  prompt?: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  tex_content?: string;
  tex_file_path?: string;
  pdf_file_path?: string;
  error_message?: string;
  compilation_log?: string;
  token_count?: number;
  version: number;
  created_at: string;
}

class ProjectService {
  async getAll(): Promise<Project[]> {
    const response = await api.get('/projects');
    return response.data;
  }

  async getById(id: string): Promise<Project> {
    const response = await api.get(`/projects/${id}`);
    return response.data;
  }

  async create(data: { name: string; description?: string; template_id?: string }): Promise<Project> {
    const response = await api.post('/projects', data);
    return response.data;
  }

  async update(id: string, data: Partial<Project>): Promise<Project> {
    const response = await api.put(`/projects/${id}`, data);
    return response.data;
  }

  async delete(id: string): Promise<void> {
    await api.delete(`/projects/${id}`);
  }

  async getResources(projectId: string): Promise<Resource[]> {
    const response = await api.get(`/projects/${projectId}/resources`);
    return response.data;
  }

  async addResource(projectId: string, data: Partial<Resource>): Promise<Resource> {
    const response = await api.post(`/projects/${projectId}/resources`, data);
    return response.data;
  }

  async deleteResource(projectId: string, resourceId: string): Promise<void> {
    await api.delete(`/projects/${projectId}/resources/${resourceId}`);
  }

  async generateLatex(projectId: string, data: { template_id?: string; prompt?: string }): Promise<Generation> {
    const response = await api.post(`/generations/generate/${projectId}`, data);
    return response.data;
  }

  async getGenerations(projectId: string): Promise<Generation[]> {
    const response = await api.get(`/generations/project/${projectId}`);
    return response.data;
  }

  async compileLatex(generationId: string): Promise<Generation> {
    const response = await api.post(`/generations/compile/${generationId}`);
    return response.data;
  }

  async downloadPdf(generationId: string): Promise<Blob> {
    const response = await api.get(`/generations/download/${generationId}`, {
      responseType: 'blob',
    });
    return response.data;
  }
}

export default new ProjectService();