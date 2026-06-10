"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import DashboardLayout from "@/components/layout/DashboardLayout";
import {
  ArrowLeftIcon, PlusIcon, SparklesIcon, TrashIcon,
  DocumentTextIcon, XMarkIcon, FolderIcon, ClockIcon,
  Square3Stack3DIcon, ArrowDownTrayIcon, ClipboardIcon,
  CodeBracketIcon,
} from "@heroicons/react/24/outline";
import { cn } from "@/lib/utils";
import toast from "react-hot-toast";
import api from "@/services/api";

export default function ProjectDetailPage() {
  const params = useParams(); const router = useRouter(); const projectId = params.id as string;

  const [project, setProject] = useState<any>(null);
  const [resources, setResources] = useState<any[]>([]);
  const [templates, setTemplates] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"overview" | "resources">("overview");
  const [showAddResource, setShowAddResource] = useState(false);
  const [newResource, setNewResource] = useState({ title: "", content: "", type: "text" });
  const [showTemplateSelector, setShowTemplateSelector] = useState(false);
  const [selectedTemplateId, setSelectedTemplateId] = useState<string>("");
  const [isUpdatingTemplate, setIsUpdatingTemplate] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [files, setFiles] = useState<any[]>([]);

  useEffect(() => { if (projectId) { loadAllData(); loadTemplates(); loadFiles(); } }, [projectId]);

  const loadAllData = async () => {
    setIsLoading(true);
    try { await loadProjectData(); await loadResources(); }
    catch { console.error("Failed to load"); }
    finally { setIsLoading(false); }
  };

  const loadProjectData = async () => {
    try { const r = await api.get(`/projects/${projectId}`); setProject(r.data); setSelectedTemplateId(r.data.template_id || ""); }
    catch { toast.error("Failed to load project"); router.push("/dashboard/projects"); }
  };

  const loadResources = async () => {
    try { const r = await api.get(`/projects/${projectId}/resources`); setResources(r.data || []); }
    catch { setResources([]); }
  };

  const loadFiles = async () => {
    try { const r = await api.get(`/projects/${projectId}/files`); setFiles(r.data?.files || []); }
    catch { setFiles([]); }
  };

  const loadTemplates = async () => {
    try { const r = await api.get('/templates'); setTemplates(r.data || []); }
    catch { try { const r = await api.get('/templates/system'); setTemplates(r.data || []); } catch { setTemplates([]); } }
  };

  const handleExportToOverleaf = async () => {
    setIsExporting(true);
    toast.loading("Preparing ZIP...");
    try {
      const response = await api.post(`/generations/download-zip/${projectId}`, null, { responseType: 'blob' });
      const url = URL.createObjectURL(response.data);
      const a = document.createElement('a'); a.href = url;
      a.download = `${project?.name || 'project'}.zip`;
      a.click(); URL.revokeObjectURL(url);
      toast.dismiss();
      toast.success("ZIP downloaded! Opening Overleaf...");
      setTimeout(() => window.open('https://www.overleaf.com/project', '_blank'), 500);
    } catch { toast.dismiss(); toast.error("Export failed"); }
    finally { setIsExporting(false); }
  };

  const handleUpdateTemplate = async () => {
    setIsUpdatingTemplate(true);
    try { await api.put(`/projects/${projectId}`, null, { params: { template_id: selectedTemplateId || "" } }); toast.success('Template updated!'); setShowTemplateSelector(false); loadProjectData(); }
    catch { toast.error('Failed'); }
    finally { setIsUpdatingTemplate(false); }
  };

  const handleAddResource = async () => {
    if (!newResource.title.trim()) return;
    try { await api.post(`/projects/${projectId}/resources`, null, { params: newResource }); toast.success("Resource added!"); setNewResource({ title: "", content: "", type: "text" }); setShowAddResource(false); loadResources(); }
    catch { toast.error("Failed"); }
  };

  const handleDeleteResource = async (id: string) => {
    try { await api.delete(`/projects/${projectId}/resources/${id}`); toast.success("Deleted"); loadResources(); }
    catch { toast.error("Failed"); }
  };

  if (isLoading) return <DashboardLayout><div className="flex items-center justify-center min-h-[60vh]"><div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" /></div></DashboardLayout>;
  if (!project) return <DashboardLayout><div className="text-center py-16"><FolderIcon className="w-16 h-16 text-gray-300 mx-auto" /><h3 className="mt-4 text-lg font-semibold">Project not found</h3><button onClick={() => router.push('/dashboard/projects')} className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-lg text-sm">Back to Projects</button></div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="flex items-center space-x-4">
            <button onClick={() => router.push('/dashboard/projects')} className="p-2 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100"><ArrowLeftIcon className="w-5 h-5" /></button>
            <div>
              <h2 className="text-2xl font-bold text-gray-900">{project.name}</h2>
              <p className="text-sm text-gray-500">{project.description || "No description"} • {files.length} files</p>
            </div>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <Link href={`/dashboard/projects/${projectId}/editor`} className="inline-flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 shadow-sm">
              <CodeBracketIcon className="w-4 h-4 mr-1.5" />Open Editor
            </Link>
            <button onClick={handleExportToOverleaf} disabled={isExporting} className="inline-flex items-center px-3 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700 disabled:opacity-50">
              <svg className="w-4 h-4 mr-1.5" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>
              {isExporting ? 'Exporting...' : 'Export to Overleaf'}
            </button>
            <button onClick={() => setActiveTab('resources')} className="inline-flex items-center px-3 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50"><PlusIcon className="w-4 h-4 mr-1.5" />Resources</button>
          </div>
        </div>

        {/* Tabs */}
        <div className="border-b border-gray-200">
          <nav className="flex space-x-6">
            {[{ id: 'overview', label: 'Overview' }, { id: 'resources', label: `Resources (${resources.length})` }].map((tab) => (
              <button key={tab.id} onClick={() => setActiveTab(tab.id as any)} className={cn("pb-3 px-1 border-b-2 text-sm font-medium", activeTab === tab.id ? "border-primary-500 text-primary-600" : "border-transparent text-gray-500 hover:text-gray-700")}>{tab.label}</button>
            ))}
          </nav>
        </div>

        {/* Overview Tab */}
        {activeTab === "overview" && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl border p-6">
              <h3 className="text-lg font-semibold mb-4">Project Details</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {[{ label: "Name", value: project.name },{ label: "Files", value: files.length },{ label: "Resources", value: resources.length },{ label: "Status", value: "Active", color: "text-success-600" }].map((item) => (
                  <div key={item.label} className="p-4 bg-gray-50 rounded-lg"><p className="text-xs text-gray-500 uppercase">{item.label}</p><p className={`font-medium mt-1 ${item.color || "text-gray-900"}`}>{item.value}</p></div>
                ))}
              </div>
              {project.description && <div className="mt-4 p-4 bg-gray-50 rounded-lg"><p className="text-xs text-gray-500 uppercase mb-1">Description</p><p className="text-gray-900 text-sm">{project.description}</p></div>}
              <div className="mt-4 p-4 bg-gray-50 rounded-lg"><p className="text-xs text-gray-500 uppercase mb-1">Created</p><p className="text-gray-900 text-sm flex items-center"><ClockIcon className="w-4 h-4 mr-1" />{project.created_at ? new Date(project.created_at).toLocaleString() : "Unknown"}</p></div>

              {/* Template */}
              <div className="mt-6 p-4 bg-primary-50 rounded-lg border border-primary-100">
                <div className="flex items-center justify-between">
                  <div><p className="text-xs text-primary-600 uppercase font-medium mb-1">Template</p>{project.template ? <div className="flex items-center gap-2"><Square3Stack3DIcon className="w-5 h-5 text-primary-500" /><div><p className="font-medium text-gray-900">{project.template.name}</p><p className="text-xs text-gray-500">{project.template.category}</p></div></div> : <p className="text-sm text-gray-500">No template selected</p>}</div>
                  <button onClick={() => { setSelectedTemplateId(project.template_id || ""); setShowTemplateSelector(!showTemplateSelector); }} className="px-3 py-1.5 bg-white border rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50">{project.template ? 'Change' : 'Select'}</button>
                </div>
                {showTemplateSelector && (
                  <div className="mt-4 space-y-2 border-t border-primary-200 pt-4">
                    <div className="flex items-center justify-between"><p className="text-sm font-medium text-gray-700">Choose template:</p><button onClick={() => router.push('/dashboard/templates/upload')} className="text-xs text-primary-600">+ Upload Custom</button></div>
                    <button onClick={() => setSelectedTemplateId("")} className={cn("w-full p-3 rounded-lg border-2 text-left", !selectedTemplateId ? "border-primary-500 bg-white" : "border-gray-200")}><span className="text-sm font-medium">No Template (Default)</span></button>
                    <div className="max-h-48 overflow-y-auto space-y-1">{templates.map((t) => (<button key={t.id} onClick={() => setSelectedTemplateId(t.id)} className={cn("w-full p-3 rounded-lg border-2 text-left", selectedTemplateId === t.id ? "border-primary-500 bg-primary-50" : "border-gray-200 bg-white")}><div className="flex justify-between"><span className="text-sm font-medium">{t.name}</span><span className={cn("text-xs px-1.5 py-0.5 rounded", t.is_system ? "bg-gray-100" : "bg-primary-100 text-primary-600")}>{t.is_system ? "System" : "Custom"}</span></div></button>))}</div>
                    <div className="flex justify-end gap-2 pt-2 border-t"><button onClick={() => setShowTemplateSelector(false)} className="px-3 py-1.5 border rounded-lg text-sm">Cancel</button><button onClick={handleUpdateTemplate} disabled={isUpdatingTemplate} className="px-3 py-1.5 bg-primary-600 text-white rounded-lg text-sm">{isUpdatingTemplate ? 'Updating...' : 'Apply'}</button></div>
                  </div>
                )}
              </div>

              {/* Workflow */}
              <div className="mt-6 p-4 bg-gradient-to-r from-primary-50 to-blue-50 rounded-lg border border-primary-100">
                <h4 className="text-sm font-semibold text-primary-800 mb-2">🚀 Workflow</h4>
                <div className="grid grid-cols-3 gap-3 text-xs">
                  <div className="bg-white rounded-lg p-3 text-center">
                    <div className="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-1"><span className="text-primary-600 font-bold">1</span></div>
                    <p className="font-medium text-gray-800">Edit in Smotly</p>
                    <p className="text-gray-500">AI-powered editor</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 text-center">
                    <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-1"><span className="text-green-600 font-bold">2</span></div>
                    <p className="font-medium text-gray-800">Export ZIP</p>
                    <p className="text-gray-500">One click export</p>
                  </div>
                  <div className="bg-white rounded-lg p-3 text-center">
                    <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-1"><span className="text-blue-600 font-bold">3</span></div>
                    <p className="font-medium text-gray-800">Overleaf PDF</p>
                    <p className="text-gray-500">Perfect compilation</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Resources Tab */}
        {activeTab === "resources" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between"><h3 className="text-lg font-semibold">Resources ({resources.length})</h3><button onClick={() => setShowAddResource(!showAddResource)} className="inline-flex items-center px-3 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700"><PlusIcon className="w-4 h-4 mr-1.5" />Add Resource</button></div>
            {showAddResource && (
              <div className="bg-gray-50 rounded-xl p-4 space-y-3 border">
                <div className="flex justify-between"><h4 className="font-medium">New Resource</h4><button onClick={() => setShowAddResource(false)}><XMarkIcon className="w-5 h-5" /></button></div>
                <select value={newResource.type} onChange={(e) => setNewResource({ ...newResource, type: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm"><option value="text">Text Note</option><option value="data">Data</option><option value="reference">Reference</option></select>
                <input type="text" placeholder="Title" value={newResource.title} onChange={(e) => setNewResource({ ...newResource, title: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm" />
                <textarea rows={4} placeholder="Content..." value={newResource.content} onChange={(e) => setNewResource({ ...newResource, content: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm resize-none" />
                <div className="flex justify-end gap-2"><button onClick={() => setShowAddResource(false)} className="px-3 py-1.5 border rounded-lg text-sm">Cancel</button><button onClick={handleAddResource} className="px-3 py-1.5 bg-primary-600 text-white rounded-lg text-sm">Save</button></div>
              </div>
            )}
            {resources.length === 0 ? <div className="text-center py-12 bg-white rounded-xl border"><DocumentTextIcon className="w-12 h-12 text-gray-300 mx-auto" /><h3 className="mt-3 text-lg font-semibold">No resources yet</h3><button onClick={() => setShowAddResource(true)} className="mt-3 px-3 py-1.5 bg-primary-600 text-white rounded-lg text-sm">Add First Resource</button></div> : <div className="grid gap-3">{resources.map((r) => (<div key={r.id} className="bg-white rounded-xl border p-4 hover:shadow-md"><div className="flex justify-between"><div><h4 className="font-semibold">{r.title}</h4><p className="text-sm text-gray-600 mt-1 whitespace-pre-wrap">{r.content}</p></div><button onClick={() => handleDeleteResource(r.id)} className="text-gray-400 hover:text-red-500"><TrashIcon className="w-4 h-4" /></button></div></div>))}</div>}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}