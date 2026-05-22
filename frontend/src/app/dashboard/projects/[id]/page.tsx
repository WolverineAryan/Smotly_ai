"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import DashboardLayout from "@/components/layout/DashboardLayout";
import {
  ArrowLeftIcon,
  PlusIcon,
  SparklesIcon,
  TrashIcon,
  DocumentTextIcon,
  XMarkIcon,
  FolderIcon,
  ClockIcon,
  Square3Stack3DIcon,
  ArrowDownTrayIcon,
  ClipboardIcon,
  CodeBracketIcon,
} from "@heroicons/react/24/outline";
import { cn } from "@/lib/utils";
import toast from "react-hot-toast";
import api from "@/services/api";

export default function ProjectDetailPage() {
  const params = useParams();
  const router = useRouter();
  const projectId = params.id as string;

  const [project, setProject] = useState<any>(null);
  const [generations, setGenerations] = useState<any[]>([]);
  const [resources, setResources] = useState<any[]>([]);
  const [templates, setTemplates] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"overview" | "resources" | "generate" | "history">("overview");

  const [prompt, setPrompt] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);

  const [showAddResource, setShowAddResource] = useState(false);
  const [newResource, setNewResource] = useState({ title: "", content: "", type: "text" });

  const [showTemplateSelector, setShowTemplateSelector] = useState(false);
  const [selectedTemplateId, setSelectedTemplateId] = useState<string>("");
  const [isUpdatingTemplate, setIsUpdatingTemplate] = useState(false);

  const [showDownloadOptions, setShowDownloadOptions] = useState<string | null>(null);

  useEffect(() => {
    if (projectId) {
      loadAllData();
      loadTemplates();
    }
  }, [projectId]);

  const loadAllData = async () => {
    setIsLoading(true);
    try {
      await loadProjectData();
      await Promise.allSettled([loadResources(), loadGenerations()]);
    } catch (error) {
      console.error("Failed to load project data");
    } finally {
      setIsLoading(false);
    }
  };

  const loadProjectData = async () => {
    try {
      const res = await api.get(`/projects/${projectId}`);
      setProject(res.data);
      setSelectedTemplateId(res.data.template_id || "");
    } catch (error) {
      toast.error("Failed to load project");
      router.push("/dashboard/projects");
    }
  };

  const loadResources = async () => {
    try {
      const res = await api.get(`/projects/${projectId}/resources`);
      setResources(res.data || []);
    } catch (error: any) {
      if (error.response?.status !== 404) console.error("Failed to load resources");
      setResources([]);
    }
  };

  const loadGenerations = async () => {
    try {
      const res = await api.get(`/generations/project/${projectId}`);
      setGenerations(res.data || []);
    } catch (error: any) {
      if (error.response?.status !== 404) console.error("Failed to load generations");
      setGenerations([]);
    }
  };

  const loadTemplates = async () => {
    try {
      const res = await api.get('/templates');
      setTemplates(res.data || []);
    } catch (error) {
      try {
        const res = await api.get('/templates/system');
        setTemplates(res.data || []);
      } catch (e) { setTemplates([]); }
    }
  };

  const handleDownload = async (gen: any, format: string = "tex") => {
    try {
      if (!gen?.id) { toast.error('Invalid data'); return; }
      const loadingToast = toast.loading(`Preparing ${format.toUpperCase()}...`);
      const response = await api.get(`/generations/download/${gen.id}`, { params: { format }, responseType: 'blob' });
      toast.dismiss(loadingToast);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a'); link.href = url;
      const ext: Record<string, string> = { tex: 'tex', pdf: 'pdf', docx: 'docx', zip: 'zip' };
      const name = (project?.name || 'document').replace(/[^a-zA-Z0-9]/g, '_').substring(0, 50);
      link.download = `${name}-v${gen.version || 1}.${ext[format] || format}`;
      document.body.appendChild(link); link.click(); document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
      toast.success(`Downloaded!`);
    } catch (error: any) {
      toast.error(error.response?.status === 404 ? 'Not found' : 'Download failed');
    }
  };

  const handleUpdateTemplate = async () => {
    setIsUpdatingTemplate(true);
    try {
      await api.put(`/projects/${projectId}`, null, { params: { template_id: selectedTemplateId || "" } });
      toast.success('Template updated!');
      setShowTemplateSelector(false);
      loadProjectData();
    } catch (error) { toast.error('Failed to update template'); }
    finally { setIsUpdatingTemplate(false); }
  };

  const handleAddResource = async () => {
    if (!newResource.title.trim()) { toast.error("Title required"); return; }
    try {
      await api.post(`/projects/${projectId}/resources`, null, { params: newResource });
      toast.success("Resource added!");
      setNewResource({ title: "", content: "", type: "text" });
      setShowAddResource(false);
      loadResources();
    } catch (error) { toast.error("Failed to add resource"); }
  };

  const handleDeleteResource = async (resourceId: string) => {
    try {
      await api.delete(`/projects/${projectId}/resources/${resourceId}`);
      toast.success("Resource deleted");
      loadResources();
    } catch (error) { toast.error("Failed to delete resource"); }
  };

  const handleGenerate = async () => {
    if (!prompt.trim()) { toast.error("Please enter a prompt"); return; }
    setIsGenerating(true);
    try {
      const response = await api.post(`/generations/generate/${projectId}`, null, { params: { prompt } });
      setGenerations([response.data, ...generations]);
      setPrompt("");
      toast.success("Document generated!");
      setActiveTab("history");
    } catch (error) { toast.error("Generation failed"); }
    finally { setIsGenerating(false); }
  };

  if (isLoading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
        </div>
      </DashboardLayout>
    );
  }

  if (!project) {
    return (
      <DashboardLayout>
        <div className="text-center py-16">
          <FolderIcon className="w-16 h-16 text-gray-300 mx-auto" />
          <h3 className="mt-4 text-lg font-semibold text-gray-900">Project not found</h3>
          <button onClick={() => router.push('/dashboard/projects')} className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-lg text-sm hover:bg-primary-700">Back to Projects</button>
        </div>
      </DashboardLayout>
    );
  }

  const tabs = [
    { id: 'overview', label: 'Overview', count: null },
    { id: 'resources', label: 'Resources', count: resources.length },
    { id: 'generate', label: 'Generate', count: null },
    { id: 'history', label: 'History', count: generations.length },
  ];

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center space-x-4">
            <button onClick={() => router.push('/dashboard/projects')} className="p-2 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100">
              <ArrowLeftIcon className="w-5 h-5" />
            </button>
            <div>
              <h2 className="text-2xl font-bold text-gray-900">{project.name}</h2>
              <p className="text-sm text-gray-500">{project.description || "No description"}</p>
            </div>
          </div>
          <div className="flex items-center space-x-3">
            <Link href={`/dashboard/projects/${projectId}/editor`} className="inline-flex items-center px-4 py-2 bg-gray-900 text-white rounded-lg text-sm font-medium hover:bg-gray-800 transition-colors">
              <CodeBracketIcon className="w-4 h-4 mr-2" />Open Editor
            </Link>
            <button onClick={() => setActiveTab('resources')} className="inline-flex items-center px-4 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors">
              <PlusIcon className="w-4 h-4 mr-2" />Add Resource
            </button>
            <button onClick={() => setActiveTab('generate')} className="inline-flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 transition-colors">
              <SparklesIcon className="w-4 h-4 mr-2" />Generate
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="border-b border-gray-200">
          <nav className="flex space-x-8 overflow-x-auto">
            {tabs.map((tab) => (
              <button key={tab.id} onClick={() => setActiveTab(tab.id as any)} className={cn("pb-4 px-1 border-b-2 text-sm font-medium transition-colors whitespace-nowrap", activeTab === tab.id ? "border-primary-500 text-primary-600" : "border-transparent text-gray-500 hover:text-gray-700")}>
                {tab.label}
                {tab.count !== null && tab.count > 0 && (
                  <span className={cn("ml-2 px-2 py-0.5 rounded-full text-xs", activeTab === tab.id ? "bg-primary-100 text-primary-600" : "bg-gray-100 text-gray-600")}>{tab.count}</span>
                )}
              </button>
            ))}
          </nav>
        </div>

        {/* Overview Tab */}
        {activeTab === "overview" && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl border border-gray-200 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Project Details</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {[
                  { label: "Name", value: project.name },
                  { label: "Resources", value: resources.length },
                  { label: "Documents", value: generations.length },
                  { label: "Status", value: "Active", color: "text-success-600" },
                ].map((item) => (
                  <div key={item.label} className="p-4 bg-gray-50 rounded-lg">
                    <p className="text-xs text-gray-500 uppercase">{item.label}</p>
                    <p className={`font-medium mt-1 ${item.color || "text-gray-900"}`}>{item.value}</p>
                  </div>
                ))}
              </div>
              {project.description && (
                <div className="mt-4 p-4 bg-gray-50 rounded-lg">
                  <p className="text-xs text-gray-500 uppercase mb-1">Description</p>
                  <p className="text-gray-900 text-sm">{project.description}</p>
                </div>
              )}
              <div className="mt-4 p-4 bg-gray-50 rounded-lg">
                <p className="text-xs text-gray-500 uppercase mb-1">Created</p>
                <p className="text-gray-900 text-sm flex items-center">
                  <ClockIcon className="w-4 h-4 mr-1" />
                  {project.created_at ? new Date(project.created_at).toLocaleString() : "Unknown"}
                </p>
              </div>

              {/* Template Section */}
              <div className="mt-6 p-4 bg-primary-50 rounded-lg border border-primary-100">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-primary-600 uppercase font-medium mb-1">Template</p>
                    {project.template ? (
                      <div className="flex items-center space-x-2">
                        <Square3Stack3DIcon className="w-5 h-5 text-primary-500" />
                        <div>
                          <p className="font-medium text-gray-900">{project.template.name}</p>
                          <p className="text-xs text-gray-500">{project.template.category} • {project.template.description}</p>
                        </div>
                      </div>
                    ) : <p className="text-sm text-gray-500">No template selected</p>}
                  </div>
                  <button onClick={() => { setSelectedTemplateId(project.template_id || ""); setShowTemplateSelector(!showTemplateSelector); }} className="px-4 py-2 bg-white border border-gray-200 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 transition-all shadow-sm">
                    {project.template ? 'Change Template' : 'Select Template'}
                  </button>
                </div>

                {showTemplateSelector && (
                  <div className="mt-4 space-y-3 border-t border-primary-200 pt-4">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-medium text-gray-700">Choose a template:</p>
                      <button onClick={() => router.push('/dashboard/templates/upload')} className="text-xs text-primary-600 hover:text-primary-700 font-medium">+ Upload Custom</button>
                    </div>
                    <button onClick={() => setSelectedTemplateId("")} className={cn("w-full p-3 rounded-lg border-2 text-left", !selectedTemplateId ? "border-primary-500 bg-white" : "border-gray-200 bg-white")}>
                      <span className="text-sm font-medium text-gray-900">No Template (Default)</span>
                    </button>
                    <div className="max-h-64 overflow-y-auto space-y-2">
                      {templates.map((template) => (
                        <button key={template.id} onClick={() => setSelectedTemplateId(template.id)} className={cn("w-full p-3 rounded-lg border-2 text-left", selectedTemplateId === template.id ? "border-primary-500 bg-primary-50" : "border-gray-200 bg-white")}>
                          <div className="flex items-center justify-between">
                            <span className="text-sm font-medium text-gray-900">{template.name}</span>
                            <span className={cn("text-xs px-1.5 py-0.5 rounded", template.is_system ? "bg-gray-100" : "bg-primary-100 text-primary-600")}>{template.is_system ? "System" : "Custom"}</span>
                          </div>
                        </button>
                      ))}
                    </div>
                    <div className="flex justify-end space-x-2 pt-2 border-t border-gray-200">
                      <button onClick={() => setShowTemplateSelector(false)} className="px-4 py-2 border border-gray-300 rounded-lg text-sm">Cancel</button>
                      <button onClick={handleUpdateTemplate} disabled={isUpdatingTemplate} className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm">{isUpdatingTemplate ? 'Updating...' : 'Apply'}</button>
                    </div>
                  </div>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {[
                { tab: 'resources', icon: DocumentTextIcon, label: 'Resources', value: resources.length, color: 'primary' },
                { tab: 'history', icon: SparklesIcon, label: 'Generations', value: generations.length, color: 'accent' },
                { tab: 'generate', icon: PlusIcon, label: 'New Document', value: 'Generate', color: 'success' },
              ].map((item) => (
                <button key={item.tab} onClick={() => setActiveTab(item.tab as any)} className="bg-white rounded-xl border border-gray-200 p-6 text-left hover:shadow-md transition-all group">
                  <div className={`w-10 h-10 bg-${item.color}-50 rounded-lg flex items-center justify-center`}>
                    <item.icon className={`w-5 h-5 text-${item.color}-600`} />
                  </div>
                  <p className="mt-3 text-lg font-semibold text-gray-900">{item.value}</p>
                  <p className="text-sm text-gray-500">{item.label}</p>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Resources Tab */}
        {activeTab === "resources" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-gray-900">Resources ({resources.length})</h3>
              <button onClick={() => setShowAddResource(!showAddResource)} className="inline-flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700">
                <PlusIcon className="w-4 h-4 mr-2" />Add Resource
              </button>
            </div>
            {showAddResource && (
              <div className="bg-gray-50 rounded-xl p-5 space-y-4 border border-gray-200">
                <div className="flex items-center justify-between">
                  <h4 className="font-medium text-gray-900">New Resource</h4>
                  <button onClick={() => setShowAddResource(false)}><XMarkIcon className="w-5 h-5" /></button>
                </div>
                <select value={newResource.type} onChange={(e) => setNewResource({ ...newResource, type: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm">
                  <option value="text">Text Note</option><option value="data">Data / Results</option><option value="reference">Reference</option>
                </select>
                <input type="text" placeholder="Title" value={newResource.title} onChange={(e) => setNewResource({ ...newResource, title: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
                <textarea rows={5} placeholder="Content..." value={newResource.content} onChange={(e) => setNewResource({ ...newResource, content: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm resize-none" />
                <div className="flex justify-end space-x-3">
                  <button onClick={() => setShowAddResource(false)} className="px-4 py-2 border rounded-lg text-sm">Cancel</button>
                  <button onClick={handleAddResource} className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm">Save</button>
                </div>
              </div>
            )}
            {resources.length === 0 ? (
              <div className="text-center py-16 bg-white rounded-xl border">
                <DocumentTextIcon className="w-16 h-16 text-gray-300 mx-auto" />
                <h3 className="mt-4 text-lg font-semibold">No resources yet</h3>
                <button onClick={() => setShowAddResource(true)} className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-lg text-sm"><PlusIcon className="w-4 h-4 mr-2 inline" />Add First Resource</button>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-4">
                {resources.map((r) => (
                  <div key={r.id} className="bg-white rounded-xl border p-5 hover:shadow-md">
                    <div className="flex justify-between">
                      <div>
                        <h4 className="font-semibold">{r.title}</h4>
                        <p className="text-sm text-gray-600 whitespace-pre-wrap">{r.content}</p>
                      </div>
                      <button onClick={() => handleDeleteResource(r.id)} className="text-gray-400 hover:text-error-500"><TrashIcon className="w-4 h-4" /></button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Generate Tab */}
        {activeTab === "generate" && (
          <div className="space-y-6">
            {resources.length > 0 && (
              <div className="bg-white rounded-xl border p-6">
                <h3 className="text-sm font-semibold mb-3">Resources ({resources.length})</h3>
                {resources.slice(0, 5).map((r) => (
                  <div key={r.id} className="text-xs text-gray-500"><DocumentTextIcon className="w-3 h-3 inline mr-1" />{r.title}</div>
                ))}
              </div>
            )}
            {project.template && (
              <div className="bg-white rounded-xl border p-6">
                <h3 className="text-sm font-semibold">Template: {project.template.name}</h3>
              </div>
            )}
            <div className="bg-white rounded-xl border p-6">
              <h3 className="text-lg font-semibold mb-4">AI Generation Prompt</h3>
              <textarea rows={6} value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Describe what you want to generate..." className="w-full px-4 py-3 border rounded-lg text-sm resize-none" />
              <div className="flex justify-between mt-4">
                <span className="text-xs text-gray-400">{prompt.length} chars</span>
                <button onClick={handleGenerate} disabled={isGenerating || !prompt.trim()} className="px-6 py-2.5 bg-primary-600 text-white rounded-lg text-sm font-medium disabled:opacity-50">
                  {isGenerating ? 'Generating...' : <><SparklesIcon className="w-5 h-5 mr-2 inline" />Generate LaTeX</>}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* History Tab */}
        {activeTab === "history" && (
          <div className="space-y-4">
            {generations.length === 0 ? (
              <div className="text-center py-16 bg-white rounded-xl border">
                <SparklesIcon className="w-16 h-16 text-gray-300 mx-auto" />
                <h3 className="mt-4 text-lg font-semibold">No generations yet</h3>
                <button onClick={() => setActiveTab('generate')} className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-lg text-sm">
                  <SparklesIcon className="w-4 h-4 mr-2 inline" />Start Generating
                </button>
              </div>
            ) : (
              generations.map((gen) => (
                <div key={gen.id} className="bg-white rounded-xl border overflow-hidden">
                  <div className="p-6">
                    <div className="flex items-center justify-between mb-4">
                      <div>
                        <h4 className="font-semibold">Version {gen.version}</h4>
                        <p className="text-xs text-gray-500">{gen.created_at ? new Date(gen.created_at).toLocaleString() : ""}</p>
                      </div>
                      <span className={cn("px-2.5 py-0.5 rounded-full text-xs font-medium", gen.status === "completed" ? "bg-success-50 text-success-700" : "bg-warning-50 text-warning-700")}>{gen.status}</span>
                    </div>
                    {gen.tex_content && (
                      <pre className="bg-gray-900 text-green-400 rounded-lg p-4 text-xs overflow-x-auto max-h-64 font-mono">
                        {gen.tex_content.slice(0, 3000)}{gen.tex_content.length > 3000 ? "..." : ""}
                      </pre>
                    )}
                    <div className="flex items-center space-x-3 mt-4 pt-4 border-t">
                      <div className="relative">
                        <button onClick={() => setShowDownloadOptions(showDownloadOptions === gen.id ? null : gen.id)} className="inline-flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg text-sm hover:bg-primary-700">
                          <ArrowDownTrayIcon className="w-4 h-4 mr-2" />Download
                        </button>
                        {showDownloadOptions === gen.id && (
                          <div className="absolute bottom-full left-0 mb-2 bg-white rounded-lg shadow-lg border py-2 min-w-[160px] z-10">
                            {['tex', 'pdf', 'docx', 'zip'].map((f) => (
                              <button key={f} onClick={() => { handleDownload(gen, f); setShowDownloadOptions(null); }} className="w-full px-4 py-2 text-left text-sm hover:bg-gray-50">
                                Download .{f.toUpperCase()}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                      <button onClick={() => { navigator.clipboard.writeText(gen.tex_content || ''); toast.success('Copied!'); }} className="inline-flex items-center px-4 py-2 border rounded-lg text-sm hover:bg-gray-50">
                        <ClipboardIcon className="w-4 h-4 mr-2" />Copy
                      </button>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}