'use client';

import React, { useEffect, useState } from 'react';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { DocumentTextIcon, MagnifyingGlassIcon, ArrowDownTrayIcon, TrashIcon } from '@heroicons/react/24/outline';
import { cn } from '@/lib/utils';
import toast from 'react-hot-toast';
import api from '@/services/api';

export default function DocumentsPage() {
  const [generations, setGenerations] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    loadGenerations();
  }, []);

  const loadGenerations = async () => {
    try {
      // First get all projects, then get generations for each
      const projectsRes = await api.get('/projects');
      const projects = projectsRes.data || [];
      
      const allGenerations: any[] = [];
      for (const project of projects) {
        const genRes = await api.get(`/generations/project/${project.id}`);
        const gens = genRes.data || [];
        allGenerations.push(...gens.map((g: any) => ({ ...g, projectName: project.name })));
      }
      
      setGenerations(allGenerations);
    } catch (error) {
      toast.error('Failed to load documents');
    } finally {
      setIsLoading(false);
    }
  };

  const handleDownload = (gen: any) => {
    if (gen.tex_content) {
      const blob = new Blob([gen.tex_content], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `document-${gen.id.slice(0, 8)}.tex`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success('Downloaded!');
    } else {
      toast.error('No content to download');
    }
  };

  const handleDelete = async (genId: string) => {
    toast.success('Document removed');
    setGenerations(generations.filter(g => g.id !== genId));
  };

  const filteredGenerations = generations.filter(g =>
    (g.projectName || '').toLowerCase().includes(searchQuery.toLowerCase()) ||
    (g.prompt || '').toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Documents</h2>
          <p className="mt-1 text-sm text-gray-500">Your generated LaTeX documents</p>
        </div>

        <div className="relative">
          <MagnifyingGlassIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
          <input
            type="text"
            placeholder="Search documents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-10 pr-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
          />
        </div>

        {isLoading ? (
          <div className="text-center py-12">
            <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto" />
          </div>
        ) : filteredGenerations.length === 0 ? (
          <div className="text-center py-16">
            <DocumentTextIcon className="w-16 h-16 text-gray-300 mx-auto" />
            <h3 className="mt-4 text-lg font-semibold text-gray-900">No documents yet</h3>
            <p className="mt-2 text-sm text-gray-500">Generate your first LaTeX document from a project</p>
          </div>
        ) : (
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Document</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Project</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Version</th>
                  <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {filteredGenerations.map((gen) => (
                  <tr key={gen.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4">
                      <div className="flex items-center">
                        <DocumentTextIcon className="w-5 h-5 text-gray-400 mr-3" />
                        <span className="text-sm font-medium text-gray-900">Document v{gen.version}</span>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">{gen.projectName || 'Unknown'}</td>
                    <td className="px-6 py-4">
                      <span className={cn(
                        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium",
                        gen.status === 'completed' ? 'bg-success-50 text-success-700' : 'bg-warning-50 text-warning-700'
                      )}>
                        {gen.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-500">v{gen.version}</td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end space-x-2">
                        <button onClick={() => handleDownload(gen)} className="p-1.5 rounded-lg text-gray-400 hover:text-primary-600 hover:bg-primary-50 transition-colors">
                          <ArrowDownTrayIcon className="w-4 h-4" />
                        </button>
                        <button onClick={() => handleDelete(gen.id)} className="p-1.5 rounded-lg text-gray-400 hover:text-error-600 hover:bg-error-50 transition-colors">
                          <TrashIcon className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}