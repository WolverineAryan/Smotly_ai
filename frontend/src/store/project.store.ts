import { create } from 'zustand';
import ProjectService, { Project, Resource, Generation } from '@/services/project.service';
import toast from 'react-hot-toast';

interface ProjectState {
  projects: Project[];
  currentProject: Project | null;
  resources: Resource[];
  generations: Generation[];
  isLoading: boolean;
  error: string | null;

  fetchProjects: () => Promise<void>;
  fetchProject: (id: string) => Promise<void>;
  createProject: (data: { name: string; description?: string; template_id?: string }) => Promise<Project>;
  deleteProject: (id: string) => Promise<void>;
  fetchResources: (projectId: string) => Promise<void>;
  addResource: (projectId: string, data: Partial<Resource>) => Promise<void>;
  deleteResource: (projectId: string, resourceId: string) => Promise<void>;
  generateLatex: (projectId: string, data: { template_id?: string; prompt?: string }) => Promise<void>;
  fetchGenerations: (projectId: string) => Promise<void>;
  clearError: () => void;
}

export const useProjectStore = create<ProjectState>((set, get) => ({
  projects: [],
  currentProject: null,
  resources: [],
  generations: [],
  isLoading: false,
  error: null,

  fetchProjects: async () => {
    set({ isLoading: true, error: null });
    try {
      const projects = await ProjectService.getAll();
      set({ projects, isLoading: false });
    } catch (error: unknown) {
      set({ error: (error as Error).message, isLoading: false });
      toast.error('Failed to load projects');
    }
  },

  fetchProject: async (id: string) => {
    set({ isLoading: true, error: null });
    try {
      const project = await ProjectService.getById(id);
      set({ currentProject: project, isLoading: false });
    } catch (error: unknown) {
      set({ error: (error as Error).message, isLoading: false });
    }
  },

  createProject: async (data) => {
    set({ isLoading: true });
    try {
      const project = await ProjectService.create(data);
      set((state) => ({
        projects: [project, ...state.projects],
        isLoading: false,
      }));
      toast.success('Project created!');
      return project;
    } catch (error: unknown) {
      set({ isLoading: false });
      toast.error('Failed to create project');
      throw error;
    }
  },

  deleteProject: async (id: string) => {
    try {
      await ProjectService.delete(id);
      set((state) => ({
        projects: state.projects.filter((p) => p.id !== id),
      }));
      toast.success('Project deleted');
    } catch (error: unknown) {
      toast.error('Failed to delete project');
    }
  },

  fetchResources: async (projectId: string) => {
    try {
      const resources = await ProjectService.getResources(projectId);
      set({ resources });
    } catch (error: unknown) {
      toast.error('Failed to load resources');
    }
  },

  addResource: async (projectId: string, data: Partial<Resource>) => {
    try {
      const resource = await ProjectService.addResource(projectId, data);
      set((state) => ({
        resources: [...state.resources, resource],
      }));
      toast.success('Resource added');
    } catch (error: unknown) {
      toast.error('Failed to add resource');
    }
  },

  deleteResource: async (projectId: string, resourceId: string) => {
    try {
      await ProjectService.deleteResource(projectId, resourceId);
      set((state) => ({
        resources: state.resources.filter((r) => r.id !== resourceId),
      }));
      toast.success('Resource deleted');
    } catch (error: unknown) {
      toast.error('Failed to delete resource');
    }
  },

  generateLatex: async (projectId: string, data: { template_id?: string; prompt?: string }) => {
    try {
      const generation = await ProjectService.generateLatex(projectId, data);
      set((state) => ({
        generations: [generation, ...state.generations],
      }));
      toast.success('LaTeX generated!');
    } catch (error: unknown) {
      toast.error('Generation failed');
    }
  },

  fetchGenerations: async (projectId: string) => {
    try {
      const generations = await ProjectService.getGenerations(projectId);
      set({ generations });
    } catch (error: unknown) {
      toast.error('Failed to load generations');
    }
  },

  clearError: () => set({ error: null }),
}));