'use client';

import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { ArrowLeftIcon, Square3Stack3DIcon } from '@heroicons/react/24/outline';
import { cn } from '@/lib/utils';
import toast from 'react-hot-toast';
import api from '@/services/api';

export default function NewProjectPage() {
  const router = useRouter();
  const [formData, setFormData] = useState({ name: '', description: '', template_id: '' });
  const [isCreating, setIsCreating] = useState(false);
  const [templates, setTemplates] = useState<any[]>([]);
  const [step, setStep] = useState(1);

  useEffect(() => {
    loadTemplates();
  }, []);

  const loadTemplates = async () => {
    try {
      const res = await api.get('/templates/system');
      setTemplates(res.data || []);
    } catch (error) {
      console.error('Failed to load templates');
    }
  };

  const handleCreate = async () => {
    if (!formData.name.trim()) {
      toast.error('Project name is required');
      return;
    }

    setIsCreating(true);
    try {
      const params: any = { name: formData.name, description: formData.description };
      if (formData.template_id) {
        params.template_id = formData.template_id;
      }
      
      const response = await api.post('/projects', null, { params });
      toast.success('Project created!');
      router.push(`/dashboard/projects/${response.data.id}`);
    } catch (error) {
      toast.error('Failed to create project');
      setIsCreating(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="flex items-center space-x-4">
          <button onClick={() => router.back()} className="p-2 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100">
            <ArrowLeftIcon className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Create New Project</h2>
            <p className="text-sm text-gray-500">Step {step} of 2</p>
          </div>
        </div>

        {/* Progress Steps */}
        <div className="flex items-center space-x-4">
          <div className={cn("flex-1 h-2 rounded-full transition-colors", step >= 1 ? "bg-primary-500" : "bg-gray-200")} />
          <div className={cn("flex-1 h-2 rounded-full transition-colors", step >= 2 ? "bg-primary-500" : "bg-gray-200")} />
        </div>

        {step === 1 && (
          <div className="bg-white rounded-xl border border-gray-200 p-8 space-y-6">
            <h3 className="text-lg font-semibold text-gray-900">Project Details</h3>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Project Name *</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="e.g., My Research Paper"
                className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Description (optional)</label>
              <textarea
                rows={4}
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                placeholder="Brief description of your project..."
                className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 resize-none"
              />
            </div>
            <div className="flex justify-end">
              <button onClick={() => setStep(2)} disabled={!formData.name.trim()} className="px-6 py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors">
                Next: Choose Template
              </button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="bg-white rounded-xl border border-gray-200 p-8 space-y-6">
            <h3 className="text-lg font-semibold text-gray-900">Choose a Template</h3>
            <p className="text-sm text-gray-500">Select a template for your document (optional)</p>

            {/* No Template Option */}
            <button
              onClick={() => setFormData({ ...formData, template_id: '' })}
              className={cn(
                "w-full p-4 rounded-xl border-2 text-left transition-all",
                !formData.template_id ? "border-primary-500 bg-primary-50" : "border-gray-200 hover:border-gray-300"
              )}
            >
              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 bg-gray-100 rounded-lg flex items-center justify-center">
                  <Square3Stack3DIcon className="w-5 h-5 text-gray-500" />
                </div>
                <div>
                  <h4 className="font-medium text-gray-900">No Template (Blank)</h4>
                  <p className="text-xs text-gray-500">Start with a basic LaTeX document structure</p>
                </div>
              </div>
            </button>

            {/* Template Grid */}
            <div className="grid grid-cols-1 gap-3">
              {templates.map((template) => (
                <button
                  key={template.id}
                  onClick={() => setFormData({ ...formData, template_id: template.id })}
                  className={cn(
                    "p-4 rounded-xl border-2 text-left transition-all hover:shadow-sm",
                    formData.template_id === template.id
                      ? "border-primary-500 bg-primary-50 shadow-md"
                      : "border-gray-200 hover:border-gray-300"
                  )}
                >
                  <div className="flex items-center space-x-3">
                    <div className={cn(
                      "w-10 h-10 rounded-lg flex items-center justify-center",
                      formData.template_id === template.id ? "bg-primary-100" : "bg-gray-100"
                    )}>
                      <Square3Stack3DIcon className={cn(
                        "w-5 h-5",
                        formData.template_id === template.id ? "text-primary-600" : "text-gray-500"
                      )} />
                    </div>
                    <div className="flex-1">
                      <h4 className="font-medium text-gray-900">{template.name}</h4>
                      <p className="text-xs text-gray-500">{template.description}</p>
                    </div>
                    <span className="text-xs text-gray-400 px-2 py-1 bg-gray-100 rounded-full">{template.category}</span>
                  </div>
                </button>
              ))}
            </div>

            <div className="flex justify-between pt-4 border-t border-gray-100">
              <button onClick={() => setStep(1)} className="px-6 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors">
                Back
              </button>
              <button onClick={handleCreate} disabled={isCreating} className="px-6 py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 disabled:opacity-50 transition-colors inline-flex items-center">
                {isCreating ? (
                  <>
                    <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                    </svg>
                    Creating...
                  </>
                ) : (
                  'Create Project'
                )}
              </button>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}