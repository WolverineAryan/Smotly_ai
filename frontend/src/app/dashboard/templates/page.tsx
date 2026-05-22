'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { 
  Square3Stack3DIcon, 
  CloudArrowUpIcon, 
  TrashIcon,
  DocumentArrowUpIcon,
  CodeBracketIcon,
} from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';
import api from '@/services/api';

export default function TemplatesPage() {
  const [templates, setTemplates] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadTemplates();
  }, []);

  const loadTemplates = async () => {
    setIsLoading(true);
    try {
      // Load ALL templates (system + custom)
      const response = await api.get('/templates');
      setTemplates(response.data || []);
    } catch (error: any) {
      console.error('Failed to load templates:', error);
      // Fallback: try loading just system templates
      try {
        const systemRes = await api.get('/templates/system');
        setTemplates(systemRes.data || []);
      } catch (e) {
        toast.error('Failed to load templates');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleSeed = async () => {
    try {
      await api.post('/templates/seed');
      toast.success('Templates seeded!');
      loadTemplates();
    } catch (error) {
      toast.error('Failed to seed templates');
    }
  };

  const handleDeleteCustom = async (templateId: string) => {
    if (!confirm('Are you sure you want to delete this template?')) return;
    try {
      await api.delete(`/templates/${templateId}`);
      toast.success('Template deleted');
      loadTemplates();
    } catch (error) {
      toast.error('Failed to delete template');
    }
  };

  const systemTemplates = templates.filter(t => t.is_system);
  const customTemplates = templates.filter(t => !t.is_system);

  return (
    <DashboardLayout>
      <div className="space-y-8">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Template Library</h2>
            <p className="mt-1 text-sm text-gray-500">Manage your LaTeX templates</p>
          </div>
          <div className="flex items-center space-x-3">
            {systemTemplates.length === 0 && (
              <button onClick={handleSeed} className="inline-flex items-center px-4 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors">
                Load Default Templates
              </button>
            )}
            <Link href="/dashboard/templates/upload" className="inline-flex items-center px-4 py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 transition-colors shadow-sm">
              <CloudArrowUpIcon className="w-5 h-5 mr-2" />Upload Template
            </Link>
          </div>
        </div>

        {isLoading ? (
          <div className="text-center py-16">
            <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto" />
            <p className="mt-4 text-sm text-gray-500">Loading templates...</p>
          </div>
        ) : templates.length === 0 ? (
          /* Empty State */
          <div className="text-center py-16">
            <Square3Stack3DIcon className="w-20 h-20 text-gray-300 mx-auto" />
            <h3 className="mt-4 text-lg font-semibold text-gray-900">No templates yet</h3>
            <p className="mt-2 text-sm text-gray-500 max-w-md mx-auto">
              Load default templates or upload your own custom template to get started.
            </p>
            <div className="mt-6 flex items-center justify-center space-x-3">
              <button onClick={handleSeed} className="inline-flex items-center px-4 py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 transition-colors">
                Load Default Templates
              </button>
              <Link href="/dashboard/templates/upload" className="inline-flex items-center px-4 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors">
                <CloudArrowUpIcon className="w-5 h-5 mr-2" />Upload Template
              </Link>
            </div>
          </div>
        ) : (
          <>
            {/* All Templates Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {templates.map((template) => (
                <div
                  key={template.id}
                  className={cn(
                    "bg-white rounded-xl border p-6 hover:shadow-md transition-all group relative",
                    template.is_system ? "border-gray-200" : "border-primary-300"
                  )}
                >
                  {/* Delete Button (only for custom templates) */}
                  {!template.is_system && (
                    <button
                      onClick={() => handleDeleteCustom(template.id)}
                      className="absolute top-3 right-3 p-1.5 rounded-lg text-gray-400 hover:text-error-500 hover:bg-error-50 opacity-0 group-hover:opacity-100 transition-all"
                      title="Delete template"
                    >
                      <TrashIcon className="w-4 h-4" />
                    </button>
                  )}

                  <div className="flex items-start justify-between mb-3">
                    <div className={cn(
                      "w-10 h-10 rounded-lg flex items-center justify-center",
                      template.is_system ? "bg-accent-50" : "bg-primary-50"
                    )}>
                      {template.is_system ? (
                        <Square3Stack3DIcon className="w-5 h-5 text-accent-600" />
                      ) : (
                        <CodeBracketIcon className="w-5 h-5 text-primary-600" />
                      )}
                    </div>
                    <span className={cn(
                      "px-2 py-0.5 rounded text-xs font-medium",
                      template.is_system ? "bg-accent-50 text-accent-700" : "bg-primary-50 text-primary-700"
                    )}>
                      {template.is_system ? 'System' : 'Custom'}
                    </span>
                  </div>
                  
                  <h4 className="font-semibold text-gray-900">{template.name}</h4>
                  <p className="text-sm text-gray-500 mt-1 line-clamp-2">{template.description || 'No description'}</p>
                  
                  <div className="flex items-center justify-between mt-4 pt-4 border-t border-gray-100">
                    <span className="text-xs text-gray-400 capitalize">{template.category}</span>
                    {template.created_at && (
                      <span className="text-xs text-gray-400">
                        {new Date(template.created_at).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>

            {/* Upload More CTA */}
            <div className="bg-gradient-to-r from-primary-50 to-accent-50 rounded-2xl p-8 text-center border border-primary-100">
              <DocumentArrowUpIcon className="w-12 h-12 text-primary-500 mx-auto" />
              <h3 className="mt-4 text-lg font-semibold text-gray-900">Need a Custom Template?</h3>
              <p className="mt-2 text-sm text-gray-500 max-w-md mx-auto">
                Upload your own LaTeX project as ZIP, .tex file, or paste code directly.
              </p>
              <Link href="/dashboard/templates/upload" className="mt-4 inline-flex items-center px-6 py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 transition-colors shadow-sm">
                <CloudArrowUpIcon className="w-4 h-4 mr-2" />Upload Template
              </Link>
            </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
}

// Helper for conditional classes
function cn(...classes: (string | boolean | undefined)[]) {
  return classes.filter(Boolean).join(' ');
}