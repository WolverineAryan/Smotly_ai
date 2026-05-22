'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { 
  ArrowLeftIcon, 
  DocumentArrowUpIcon, 
  CodeBracketIcon, 
  CloudArrowUpIcon,
  FolderIcon,
} from '@heroicons/react/24/outline';
import { cn } from '@/lib/utils';
import toast from 'react-hot-toast';
import api from '@/services/api';

export default function UploadTemplatePage() {
  const router = useRouter();
  const [uploadMode, setUploadMode] = useState<'zip' | 'file' | 'paste'>('zip');
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    category: 'Custom',
    latexContent: '',
  });
  const [file, setFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile) {
      setFile(selectedFile);
      if (!formData.name) {
        const fileName = selectedFile.name.replace(/\.(zip|tex|cls|sty|txt)$/i, '');
        setFormData({ ...formData, name: fileName });
      }
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!formData.name.trim()) {
      toast.error('Template name is required');
      return;
    }

    if (uploadMode === 'paste' && !formData.latexContent.trim()) {
      toast.error('Please paste your LaTeX template code');
      return;
    }

    if ((uploadMode === 'zip' || uploadMode === 'file') && !file) {
      toast.error('Please select a file');
      return;
    }

    setIsUploading(true);

    try {
      const formDataObj = new FormData();
      formDataObj.append('name', formData.name);
      formDataObj.append('description', formData.description);
      formDataObj.append('category', formData.category);

      if (uploadMode === 'zip') {
        formDataObj.append('file', file!);
        await api.post('/templates/upload-zip', formDataObj, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
      } else if (uploadMode === 'file') {
        formDataObj.append('file', file!);
        await api.post('/templates/upload', formDataObj, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
      } else {
        await api.post('/templates/create', null, {
          params: {
            name: formData.name,
            description: formData.description,
            category: formData.category,
            latex_skeleton: formData.latexContent,
          },
        });
      }

      toast.success('Template uploaded successfully!');
      router.push('/dashboard/templates');
    } catch (error: any) {
      const msg = error.response?.data?.detail || 'Failed to upload template';
      toast.error(msg);
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex items-center space-x-4">
          <button onClick={() => router.back()} className="p-2 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100">
            <ArrowLeftIcon className="w-5 h-5" />
          </button>
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Upload Template</h2>
            <p className="text-sm text-gray-500">Upload your LaTeX template - ZIP, .tex file, or paste code</p>
          </div>
        </div>

        {/* Upload Mode Selector */}
        <div className="bg-white rounded-xl border border-gray-200 p-6">
          <div className="grid grid-cols-3 gap-4 mb-6">
            <button
              type="button"
              onClick={() => setUploadMode('zip')}
              className={cn(
                "p-4 rounded-xl border-2 text-center transition-all",
                uploadMode === 'zip' ? "border-primary-500 bg-primary-50" : "border-gray-200 hover:border-gray-300"
              )}
            >
              <FolderIcon className={cn("w-8 h-8 mx-auto mb-2", uploadMode === 'zip' ? "text-primary-500" : "text-gray-400")} />
              <h3 className="font-medium text-gray-900 text-sm">Upload ZIP</h3>
              <p className="text-xs text-gray-500 mt-1">Full LaTeX project</p>
            </button>
            <button
              type="button"
              onClick={() => setUploadMode('file')}
              className={cn(
                "p-4 rounded-xl border-2 text-center transition-all",
                uploadMode === 'file' ? "border-primary-500 bg-primary-50" : "border-gray-200 hover:border-gray-300"
              )}
            >
              <DocumentArrowUpIcon className={cn("w-8 h-8 mx-auto mb-2", uploadMode === 'file' ? "text-primary-500" : "text-gray-400")} />
              <h3 className="font-medium text-gray-900 text-sm">Upload .tex File</h3>
              <p className="text-xs text-gray-500 mt-1">Single template file</p>
            </button>
            <button
              type="button"
              onClick={() => setUploadMode('paste')}
              className={cn(
                "p-4 rounded-xl border-2 text-center transition-all",
                uploadMode === 'paste' ? "border-primary-500 bg-primary-50" : "border-gray-200 hover:border-gray-300"
              )}
            >
              <CodeBracketIcon className={cn("w-8 h-8 mx-auto mb-2", uploadMode === 'paste' ? "text-primary-500" : "text-gray-400")} />
              <h3 className="font-medium text-gray-900 text-sm">Paste Code</h3>
              <p className="text-xs text-gray-500 mt-1">Copy & paste LaTeX</p>
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Template Name */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Template Name *</label>
                <input
                  type="text"
                  required
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  placeholder="e.g., My Research Template"
                  className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Category</label>
                <select
                  value={formData.category}
                  onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                  className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
                >
                  <option value="Custom">Custom</option>
                  <option value="Academic">Academic</option>
                  <option value="Business">Business</option>
                  <option value="Technical">Technical</option>
                  <option value="Thesis">Thesis</option>
                  <option value="Other">Other</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Description</label>
              <input
                type="text"
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                placeholder="Brief description of your template"
                className="w-full px-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
              />
            </div>

            {/* Content Area */}
            {(uploadMode === 'zip' || uploadMode === 'file') ? (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">
                  {uploadMode === 'zip' ? 'Upload ZIP File' : 'Upload .tex File'}
                </label>
                <div className="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center hover:border-primary-400 transition-colors">
                  {file ? (
                    <div>
                      <DocumentArrowUpIcon className="w-12 h-12 text-primary-500 mx-auto" />
                      <p className="mt-2 font-medium text-gray-900">{file.name}</p>
                      <p className="text-xs text-gray-500">{(file.size / 1024).toFixed(1)} KB</p>
                      <button type="button" onClick={() => setFile(null)} className="mt-2 text-sm text-error-500 hover:text-error-700">
                        Remove file
                      </button>
                    </div>
                  ) : (
                    <div>
                      <DocumentArrowUpIcon className="w-12 h-12 text-gray-400 mx-auto" />
                      <p className="mt-2 text-sm text-gray-600">
                        {uploadMode === 'zip' 
                          ? 'Upload your complete LaTeX project as a ZIP file' 
                          : 'Upload your .tex template file'}
                      </p>
                      <p className="text-xs text-gray-400 mt-1">
                        {uploadMode === 'zip' 
                          ? 'The system will automatically find the main .tex file' 
                          : 'Supports .tex, .cls, .sty files'}
                      </p>
                      <input
                        type="file"
                        accept={uploadMode === 'zip' ? '.zip' : '.tex,.cls,.sty,.txt'}
                        onChange={handleFileChange}
                        className="mt-4 text-sm file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-primary-50 file:text-primary-700 hover:file:bg-primary-100"
                      />
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">LaTeX Template Code *</label>
                <textarea
                  rows={16}
                  required
                  value={formData.latexContent}
                  onChange={(e) => setFormData({ ...formData, latexContent: e.target.value })}
                  placeholder={`Paste your LaTeX template code here...\n\nThe system will automatically detect where to insert content.`}
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg text-sm font-mono focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 resize-y"
                  spellCheck={false}
                />
              </div>
            )}

            {/* Info Box */}
            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <p className="text-sm font-medium text-green-800">✅ Smart Template Detection:</p>
              <ul className="mt-2 space-y-1 text-xs text-green-700">
                <li>• For ZIP files: System automatically finds the main .tex file</li>
                <li>• Placeholders like <code className="bg-green-100 px-1 rounded">##CONTENT##</code> are auto-inserted if missing</li>
                <li>• Images, bibliography files, and styles are preserved</li>
                <li>• Your template structure stays intact</li>
              </ul>
            </div>

            {/* Submit */}
            <div className="flex justify-end space-x-3 pt-4 border-t border-gray-100">
              <button type="button" onClick={() => router.back()} className="px-6 py-2.5 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors">
                Cancel
              </button>
              <button type="submit" disabled={isUploading} className="px-6 py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 disabled:opacity-50 transition-colors inline-flex items-center shadow-sm">
                {isUploading ? (
                  <>
                    <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                    </svg>
                    Uploading...
                  </>
                ) : (
                  <>
                    <CloudArrowUpIcon className="w-4 h-4 mr-2" />Upload Template
                  </>
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </DashboardLayout>
  );
}