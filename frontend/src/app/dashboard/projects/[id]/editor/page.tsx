"use client";

import React, { useEffect, useState, useRef, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import DashboardLayout from "@/components/layout/DashboardLayout";
import Editor from "@monaco-editor/react";
import {
  PlayIcon, SparklesIcon, ArrowLeftIcon, DocumentTextIcon,
  PaperAirplaneIcon, ArrowPathIcon, EyeIcon, CodeBracketIcon,
  DocumentArrowDownIcon, FolderIcon, FolderOpenIcon,
  DocumentPlusIcon, TrashIcon, ChevronRightIcon, ChevronDownIcon,
  XMarkIcon, ArchiveBoxIcon, DocumentIcon,
  ArrowsPointingOutIcon, ArrowsPointingInIcon,
  ChevronDoubleLeftIcon, ChevronDoubleRightIcon,
} from "@heroicons/react/24/outline";
import { cn } from "@/lib/utils";
import toast from "react-hot-toast";
import api from "@/services/api";

interface ProjectFile {
  id: string; filename: string; filepath: string; content: string; file_type: string;
}

export default function EditorPage() {
  const params = useParams(); const router = useRouter(); const projectId = params.id as string;

  const [project, setProject] = useState<any>(null);
  const [files, setFiles] = useState<ProjectFile[]>([]);
  const [activeFile, setActiveFile] = useState<ProjectFile | null>(null);
  const [fileContent, setFileContent] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [viewMode, setViewMode] = useState<"code" | "preview" | "split">("split");
  const [isCompiling, setIsCompiling] = useState(false);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [showFileBrowser, setShowFileBrowser] = useState(true);
  const [showNewFileInput, setShowNewFileInput] = useState(false);
  const [newFileName, setNewFileName] = useState("");
  const [newFileFolder, setNewFileFolder] = useState("");
  const [showTemplateModal, setShowTemplateModal] = useState(false);
  const [templates, setTemplates] = useState<any[]>([]);
  const [isSaving, setIsSaving] = useState(false);
  const [expandedFolders, setExpandedFolders] = useState<Set<string>>(new Set());
  const [showAIPanel, setShowAIPanel] = useState(false);
  const [aiPrompt, setAiPrompt] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [chatHistory, setChatHistory] = useState<{ role: string; content: string }[]>([]);
  const [showDownloadMenu, setShowDownloadMenu] = useState(false);

  const saveTimerRef = useRef<NodeJS.Timeout | null>(null);

  // Load project
  useEffect(() => { if (projectId) { loadProject(); loadFiles(); loadTemplates(); } }, [projectId]);

  const loadProject = async () => { try { const r = await api.get(`/projects/${projectId}`); setProject(r.data); } catch {} };
  
  const loadFiles = async () => {
    try {
      const r = await api.get(`/projects/${projectId}/files`);
      const fl = r.data.files || [];
      setFiles(fl);
      if (fl.length === 0) { setShowTemplateModal(true); }
      else if (!activeFile) {
        const main = fl.find((f: ProjectFile) => f.filepath === "main.tex") || fl[0];
        setActiveFile(main); setFileContent(main.content || "");
      }
    } catch { setShowTemplateModal(true); }
    finally { setIsLoading(false); }
  };

  const loadTemplates = async () => { try { const r = await api.get('/templates'); setTemplates(r.data || []); } catch {} };

  // File handling
  const handleFileSelect = async (file: ProjectFile) => {
    if (activeFile && fileContent !== activeFile.content) await saveFile(activeFile.id, fileContent);
    setActiveFile(file); setFileContent(file.content || "");
  };

  const saveFile = async (fileId: string, content: string) => {
    try { await api.put(`/projects/${projectId}/files/${fileId}`, null, { params: { content } }); setIsSaving(false); } catch {}
  };

  const handleContentChange = (value: string | undefined) => {
    if (value === undefined) return;
    setFileContent(value); setIsSaving(true);
    if (saveTimerRef.current) clearTimeout(saveTimerRef.current);
    saveTimerRef.current = setTimeout(async () => { if (activeFile) await saveFile(activeFile.id, value); }, 2000);
  };

  // Create/Delete files
  const handleCreateFile = async () => {
    if (!newFileName.trim()) return;
    const ext = newFileName.includes('.') ? newFileName.split('.').pop() || 'tex' : 'tex';
    const fp = newFileFolder ? `${newFileFolder}/${newFileName}` : newFileName;
    try {
      const r = await api.post(`/projects/${projectId}/files`, null, { params: { filename: newFileName, filepath: fp, content: ext === 'tex' ? '% New file\n' : '', file_type: ext } });
      setFiles([...files, r.data]); setNewFileName(""); setNewFileFolder(""); setShowNewFileInput(false);
      toast.success("File created!");
    } catch { toast.error("Failed"); }
  };

  const handleDeleteFile = async (fileId: string) => {
    if (!confirm("Delete this file?")) return;
    try {
      await api.delete(`/projects/${projectId}/files/${fileId}`);
      const updated = files.filter(f => f.id !== fileId); setFiles(updated);
      if (activeFile?.id === fileId) {
        if (updated.length > 0) { setActiveFile(updated[0]); setFileContent(updated[0].content || ""); }
        else { setActiveFile(null); setFileContent(""); }
      }
      toast.success("Deleted");
    } catch { toast.error("Failed"); }
  };

  // Template
  const handleInitFromTemplate = async (templateId: string) => {
    try {
      await api.post(`/projects/${projectId}/init-from-template`, null, { params: { template_id: templateId } });
      setShowTemplateModal(false); setFiles([]); setActiveFile(null); setFileContent("");
      await loadFiles(); toast.success("Template applied!");
    } catch { toast.error("Failed"); }
  };

  // ============ REAL PDF COMPILATION ============
  const handleCompile = async () => {
  setIsCompiling(true);
  toast.loading("Compiling PDF...");
  
  try {
    // Save current file
    if (activeFile && fileContent !== activeFile.content) {
      await saveFile(activeFile.id, fileContent);
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    
    // Directly download PDF - NO generate call!
    const response = await api.post(`/generations/download-pdf/${projectId}`, null, {
      responseType: 'blob'
    });
    
    if (response.data && response.data.size > 100) {
      if (pdfUrl) URL.revokeObjectURL(pdfUrl);
      setPdfUrl(URL.createObjectURL(response.data));
      toast.dismiss();
      toast.success("PDF compiled!");
      if (viewMode === "code") setViewMode("split");
    } else {
      toast.dismiss();
      toast.error("PDF is empty");
    }
  } catch (error: any) {
    toast.dismiss();
    // Try to read error from response
    if (error.response?.data) {
      const reader = new FileReader();
      reader.onload = () => toast.error(String(reader.result).substring(0, 200));
      reader.readAsText(error.response.data);
    } else {
      toast.error("Compilation failed");
    }
  } finally {
    setIsCompiling(false);
  }
};

  // ============ DOWNLOAD ============
  const handleDownload = async (format: string = 'tex') => {
    if (!activeFile) return;
    setShowDownloadMenu(false);
    
    if (format === 'tex') {
      const blob = new Blob([fileContent], { type: "text/plain" });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = activeFile.filename; a.click();
      toast.success("Downloaded!");
    } else {
      toast.loading(`Preparing ${format.toUpperCase()}...`);
      try {
        const endpoint = format === 'zip' ? 'download-zip' : 'download-pdf';
        const r = await api.post(`/generations/${endpoint}/${projectId}`, null, { responseType: 'blob' });
        const ext = format === 'zip' ? 'zip' : 'pdf';
        const a = document.createElement('a'); a.href = URL.createObjectURL(r.data); a.download = `${project?.name || 'document'}.${ext}`; a.click();
        toast.dismiss(); toast.success(`${format.toUpperCase()} downloaded!`);
      } catch { toast.dismiss(); toast.error("Failed"); }
    }
  };

  // ============ AI GENERATION ============
const handleAIGenerate = async () => {
  if (!aiPrompt.trim()) { toast.error("Enter a prompt"); return; }
  setIsGenerating(true);
  setChatHistory(p => [...p, { role: "user", content: aiPrompt }]);
  
  try {
    // Step 1: Get full project context
    const projectContext = {
      files: files.map(f => ({
        filename: f.filename,
        filepath: f.filepath,
        file_type: f.file_type,
        content: f.content || ""
      })),
      resources: [],
      project_name: project?.name || "Untitled"
    };
    
    // Get resources
    try {
      const res = await api.get(`/projects/${projectId}/resources`);
      projectContext.resources = res.data || [];
    } catch {}
    
    // Step 2: Analyze project first
    const analysisResponse = await api.post(`/generations/analyze/${projectId}`, projectContext);
    const analysis = analysisResponse.data;
    
    // Show issues to user
    if (analysis.issues?.length > 0) {
      setChatHistory(p => [...p, { 
        role: "assistant", 
        content: `📋 Project Analysis:\n${analysis.issues.map((i: string) => `• ${i}`).join('\n')}\n\n${analysis.suggestions?.map((s: string) => `💡 ${s}`).join('\n') || ''}` 
      }]);
    }
    
    // Step 3: Generate with AI Agent
    const instructionType = detectInstructionType(aiPrompt);

    const lp = aiPrompt.toLowerCase();

    if (lp.includes("find image") || lp.includes("search image") || lp.includes("add image") || lp.includes("download image")) {
  const query = aiPrompt.replace(/find image|search image|add image|download image|for:/gi, '').trim();
  
  setChatHistory(p => [...p, { role: "user", content: `Searching for image: "${query}"` }]);
  
  const imageResponse = await api.post(`/generations/search-image/${projectId}`, null, {
    params: { query }
  });
  
  if (imageResponse.data.success) {
    await loadFiles(); // Reload to show new file
    setChatHistory(p => [...p, { role: "assistant", content: `✅ Image added: ${imageResponse.data.filename}` }]);
    toast.success(`Image downloaded: ${imageResponse.data.filename}`);
  } else {
    setChatHistory(p => [...p, { role: "assistant", content: `❌ ${imageResponse.data.message}` }]);
  }
  
  setAiPrompt("");
  return;
}

    const response = await api.post(`/generations/agent-generate/${projectId}`, {
      prompt: aiPrompt,
      instruction_type: instructionType,
      current_content: fileContent,
      conversation_history: chatHistory.slice(-10),
      project_context: projectContext
    });
    
    let gen = (response.data.tex_content || "").trim();
    
    // Step 4: Clean and format
    gen = cleanGeneratedContent(gen);
    
    if (!gen) {
      toast.error("AI returned empty content");
      return;
    }
    
    // Step 5: Check if creating a new file
    const createFileMatch = gen.match(/CREATE_FILE:\s*([^\n]+)/);
    if (createFileMatch) {
      const newFileName = createFileMatch[1].trim();
      const fileContent = gen.replace(/CREATE_FILE:.*\n?/, '').trim();
      
      await api.post(`/projects/${projectId}/files`, null, {
        params: { filename: newFileName, filepath: newFileName, content: fileContent, file_type: newFileName.split('.').pop() || 'tex' }
      });
      await loadFiles();
      toast.success(`Created: ${newFileName}`);
      setChatHistory(p => [...p, { role: "assistant", content: `✅ Created file: ${newFileName}` }]);
      setAiPrompt("");
      return;
    }
    
    // Step 6: Smart insert into document
    const newContent = insertContentSmartly(fileContent, gen);
    setFileContent(newContent);
    if (activeFile) await saveFile(activeFile.id, newContent);
    
    setChatHistory(p => [...p, { 
      role: "assistant", 
      content: `✅ Content added!\nType: ${instructionType}\n~${gen.split('\n').length} lines` 
    }]);
    setAiPrompt("");
    toast.success("Document updated!");
    
  } catch (error) {
    toast.error("Generation failed");
    setChatHistory(p => [...p, { role: "assistant", content: "❌ Failed" }]);
  } finally {
    setIsGenerating(false);
  }
};

// Helper functions
function detectInstructionType(prompt: string): string {
  const lp = prompt.toLowerCase();
  if (lp.includes("create file") || lp.includes("new file")) return "create_file";
  if (lp.includes("delete") || lp.includes("remove")) return "delete_file";
  if (lp.includes("change") || lp.includes("modify") || lp.includes("update")) return "modify";
  if (lp.includes("fix") || lp.includes("error") || lp.includes("format")) return "fix";
  if (lp.includes("expand") || lp.includes("add more")) return "expand";
  return "generate";
}

function cleanGeneratedContent(gen: string): string {
  return gen
    .replace(/\\documentclass\{[^}]*\}/g, "")
    .replace(/\\usepackage(\[.*?\])?\{[^}]*\}/g, "")
    .replace(/\\begin\{document\}/g, "")
    .replace(/\\end\{document\}/g, "")
    .replace(/\\maketitle/g, "")
    .replace(/^\s*[\r\n]+/gm, '\n')
    .trim();
}

function insertContentSmartly(current: string, newContent: string): string {
  if (current.includes("\\end{document}")) {
    return current.replace("\\end{document}", newContent + "\n\n\\end{document}");
  }
  return current + "\n\n" + newContent;
}
  // Quick actions
  const quickActions = [
  { label: "📝 Write Introduction", prompt: "Write a comprehensive introduction for this document" },
  { label: "✏️ Change Title", prompt: "Change the title to a more professional one" },
  { label: "📄 Create Chapter File", prompt: "Create a new file called chapter2.tex with content about methodology" },
  { label: "🗑️ Delete Unused File", prompt: "Delete file unused.tex" },
  { label: "🔧 Fix Formatting", prompt: "Fix the LaTeX formatting and remove duplicate content" },
  { label: "📚 Add References", prompt: "Add 5 relevant references in \\bibitem format" },
  { label: "📊 Add Results Section", prompt: "Write a results section with a sample table" },
  { label: "✅ Write Conclusion", prompt: "Write a strong conclusion summarizing findings" },
  { label: "🖼️ Find Image", prompt: "Search and add an image for: AI neural network diagram" },
];
  // Folder toggle
  const toggleFolder = (f: string) => setExpandedFolders(p => { const n = new Set(p); n.has(f) ? n.delete(f) : n.add(f); return n; });

  // File structure
  const fileStructure = React.useMemo(() => {
    const root: { folders: Record<string, any>; files: ProjectFile[] } = { folders: {}, files: [] };
    files.forEach(f => {
      if (f.filepath?.includes('/')) {
        const fn = f.filepath.split('/')[0];
        if (!root.folders[fn]) root.folders[fn] = [];
        root.folders[fn].push({ ...f, filename: f.filepath.split('/').slice(1).join('/') || f.filename });
      } else { root.files.push(f); }
    });
    return root;
  }, [files]);

  const folderNames = [...new Set(files.filter(f => f.filepath?.includes('/')).map(f => f.filepath.split('/')[0]))];
  const getFileIcon = (ft: string) => {
    if (ft === 'tex') return '📄'; if (ft === 'bib') return '📚'; if (ft === 'cls' || ft === 'sty') return '⚙️';
    if (ft === 'img' || ft === 'png' || ft === 'jpg') return '🖼️'; return '📎';
  };

  if (isLoading) return <DashboardLayout><div className="flex items-center justify-center h-screen"><div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" /></div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="h-[calc(100vh-80px)] flex flex-col">
        {/* Toolbar */}
        <div className="flex items-center justify-between px-4 py-2 bg-white border-b shrink-0">
          <div className="flex items-center space-x-3">
            <button onClick={() => router.push(`/dashboard/projects/${projectId}`)} className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100"><ArrowLeftIcon className="w-5 h-5" /></button>
            <button onClick={() => setShowFileBrowser(!showFileBrowser)} className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100" title={showFileBrowser ? "Hide files" : "Show files"}>
              {showFileBrowser ? <ChevronDoubleLeftIcon className="w-4 h-4" /> : <ChevronDoubleRightIcon className="w-4 h-4" />}
            </button>
            <div><h2 className="text-sm font-semibold text-gray-900">{project?.name || "Editor"}</h2><p className="text-xs text-gray-400">{activeFile?.filename || "No file"} • {isSaving ? "Saving..." : "✓ Saved"}</p></div>
          </div>

          <div className="flex items-center space-x-2">
            <button onClick={() => setShowTemplateModal(true)} className="px-3 py-1.5 text-xs border rounded-lg hover:bg-gray-50"><FolderIcon className="w-3.5 h-3.5 inline mr-1" />Template</button>

            {/* View modes */}
            <div className="flex bg-gray-100 rounded-lg p-0.5">
              {[{ mode: "code", icon: CodeBracketIcon }, { mode: "split", icon: null }, { mode: "preview", icon: EyeIcon }].map(({ mode, icon: Icon }) => (
                <button key={mode} onClick={() => setViewMode(mode as any)} className={cn("px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1", viewMode === mode ? "bg-white shadow-sm" : "text-gray-500")}>
                  {mode === "split" ? <><div className="w-1.5 h-3 bg-current rounded-sm" /><div className="w-1.5 h-3 bg-current rounded-sm" /></> : Icon && <Icon className="w-3.5 h-3.5" />}
                  {mode === "code" ? "Code" : mode === "split" ? "Split" : "PDF"}
                </button>
              ))}
            </div>

            <button onClick={handleCompile} disabled={isCompiling} className="px-3 py-1.5 bg-emerald-600 text-white rounded-lg text-xs font-medium hover:bg-emerald-700 disabled:opacity-50 flex items-center gap-1">
              {isCompiling ? <ArrowPathIcon className="w-3.5 h-3.5 animate-spin" /> : <PlayIcon className="w-3.5 h-3.5" />}Compile
            </button>

            {/* Download */}
            <div className="relative">
              <button onClick={() => setShowDownloadMenu(!showDownloadMenu)} className="px-3 py-1.5 bg-primary-600 text-white rounded-lg text-xs font-medium hover:bg-primary-700 flex items-center gap-1"><DocumentArrowDownIcon className="w-3.5 h-3.5" />Download</button>
              {showDownloadMenu && (
                <>
                  <div className="fixed inset-0 z-10" onClick={() => setShowDownloadMenu(false)} />
                  <div className="absolute right-0 mt-2 w-44 bg-white rounded-xl shadow-xl border py-1 z-20">
                    {[{ format: 'tex', icon: DocumentTextIcon, label: 'LaTeX (.tex)' }, { format: 'pdf', icon: DocumentIcon, label: 'PDF (.pdf)' }, { format: 'zip', icon: ArchiveBoxIcon, label: 'ZIP (.zip)' }].map(({ format, icon: I, label }) => (
                      <button key={format} onClick={() => handleDownload(format)} className="w-full px-3 py-2 text-left text-xs hover:bg-gray-50 flex items-center gap-2"><I className="w-4 h-4 text-gray-500" />{label}</button>
                    ))}
                  </div>
                </>
              )}
            </div>

            <button onClick={() => setShowAIPanel(!showAIPanel)} className={cn("px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1", showAIPanel ? "bg-accent-600 text-white" : "border text-gray-600 hover:bg-gray-50")}><SparklesIcon className="w-3.5 h-3.5" />AI</button>
          </div>
        </div>

        {/* Main Content */}
        <div className="flex flex-1 overflow-hidden">
          {/* File Browser */}
          {showFileBrowser && (
            <div className="w-56 border-r bg-gray-50 flex flex-col shrink-0">
              <div className="px-3 py-2 border-b bg-white flex items-center justify-between">
                <span className="text-xs font-semibold text-gray-700 uppercase">Files</span>
                <button onClick={() => { setShowNewFileInput(true); setNewFileFolder(""); }} className="p-1 rounded hover:bg-gray-100"><DocumentPlusIcon className="w-4 h-4 text-gray-500" /></button>
              </div>
              {showNewFileInput && (
                <div className="p-2 border-b bg-white space-y-1.5">
                  <input type="text" value={newFileName} onChange={e => setNewFileName(e.target.value)} onKeyDown={e => { if (e.key === "Enter") handleCreateFile(); if (e.key === "Escape") setShowNewFileInput(false); }} placeholder="filename.tex" className="w-full px-2 py-1.5 border rounded-md text-xs" autoFocus />
                  <div className="flex gap-1">
                    <select value={newFileFolder} onChange={e => setNewFileFolder(e.target.value)} className="flex-1 px-2 py-1 border rounded-md text-xs"><option value="">Root</option>{folderNames.map(f => <option key={f} value={f}>{f}/</option>)}</select>
                    <button onClick={handleCreateFile} className="px-2 py-1 bg-primary-600 text-white rounded-md text-xs">Add</button>
                    <button onClick={() => setShowNewFileInput(false)} className="p-1 text-gray-400"><XMarkIcon className="w-3.5 h-3.5" /></button>
                  </div>
                </div>
              )}
              <div className="flex-1 overflow-y-auto py-1">
                {files.length === 0 ? (
                  <div className="text-center py-8 px-4"><FolderIcon className="w-8 h-8 text-gray-300 mx-auto" /><p className="text-xs text-gray-400 mt-2">No files</p><button onClick={() => setShowTemplateModal(true)} className="mt-2 text-xs text-primary-600 font-medium">Initialize →</button></div>
                ) : (
                  <>
                    {fileStructure.files.map(file => (
                      <div key={file.id} onClick={() => handleFileSelect(file)} className={cn("flex items-center px-3 py-1.5 mx-1 rounded-md cursor-pointer group text-xs", activeFile?.id === file.id ? "bg-primary-100 text-primary-700 font-medium" : "text-gray-600 hover:bg-gray-100")}>
                        <span className="truncate flex-1">{getFileIcon(file.file_type)} {file.filename}</span>
                        <button onClick={e => { e.stopPropagation(); handleDeleteFile(file.id); }} className="opacity-0 group-hover:opacity-100 p-0.5 rounded hover:bg-red-100 text-gray-400 hover:text-red-500"><TrashIcon className="w-3 h-3" /></button>
                      </div>
                    ))}
                    {Object.entries(fileStructure.folders).map(([fn, fl]: [string, any]) => (
                      <div key={fn}>
                        <button onClick={() => toggleFolder(fn)} className="flex items-center w-full px-3 py-1.5 text-xs font-medium text-gray-600 hover:bg-gray-100">
                          {expandedFolders.has(fn) ? <ChevronDownIcon className="w-3 h-3 mr-1" /> : <ChevronRightIcon className="w-3 h-3 mr-1" />}
                          {expandedFolders.has(fn) ? <FolderOpenIcon className="w-4 h-4 mr-1.5 text-yellow-500" /> : <FolderIcon className="w-4 h-4 mr-1.5 text-yellow-500" />}
                          {fn}
                        </button>
                        {expandedFolders.has(fn) && fl.map((file: ProjectFile) => (
                          <div key={file.id} onClick={() => handleFileSelect(file)} className={cn("flex items-center pl-8 pr-3 py-1.5 mx-1 rounded-md cursor-pointer text-xs", activeFile?.id === file.id ? "bg-primary-100 text-primary-700" : "text-gray-600 hover:bg-gray-100")}>
                            <span className="truncate flex-1">{getFileIcon(file.file_type)} {file.filename}</span>
                            <button onClick={e => { e.stopPropagation(); handleDeleteFile(file.id); }} className="opacity-0 group-hover:opacity-100 p-0.5 rounded hover:bg-red-100 text-gray-400 hover:text-red-500"><TrashIcon className="w-3 h-3" /></button>
                          </div>
                        ))}
                      </div>
                    ))}
                  </>
                )}
              </div>
              <div className="px-3 py-1.5 border-t bg-white text-xs text-gray-400">{files.length} file{files.length !== 1 ? 's' : ''}</div>
            </div>
          )}

          {/* Editor / PDF */}
          <div className="flex-1 flex overflow-hidden">
            {(viewMode === "code" || viewMode === "split") && (
              <div className={cn("flex-1 overflow-hidden", viewMode === "split" ? "border-r border-gray-300" : "")}>
                {activeFile ? (
                  <Editor height="100%" language="latex" theme="vs-dark" value={fileContent} onChange={handleContentChange}
                    options={{ fontSize: 14, fontFamily: "'JetBrains Mono', 'Consolas', monospace", minimap: { enabled: false }, lineNumbers: "on", wordWrap: "on", automaticLayout: true, scrollBeyondLastLine: false, padding: { top: 8 } }} />
                ) : (
                  <div className="flex items-center justify-center h-full bg-gray-800 text-gray-400"><div className="text-center"><FolderIcon className="w-12 h-12 mx-auto mb-2 opacity-30" /><p className="text-sm">Select a file to edit</p></div></div>
                )}
              </div>
            )}

            {(viewMode === "preview" || viewMode === "split") && (
              <div className={cn("flex-1 bg-gray-400", viewMode === "split" ? "" : "")}>
                {pdfUrl ? (
                  <iframe src={pdfUrl} className="w-full h-full border-0" title="PDF Preview" />
                ) : (
                  <div className="flex items-center justify-center h-full"><div className="text-center"><DocumentTextIcon className="w-16 h-16 text-gray-500 mx-auto mb-4" /><p className="text-sm text-gray-600">Click <strong>Compile</strong> to generate PDF</p><button onClick={handleCompile} disabled={isCompiling} className="mt-4 px-6 py-2.5 bg-emerald-600 text-white rounded-lg text-sm font-medium hover:bg-emerald-700 disabled:opacity-50">{isCompiling ? "Compiling..." : "Compile PDF"}</button></div></div>
                )}
              </div>
            )}
          </div>

          {/* AI Panel */}
          {showAIPanel && (
            <div className="w-72 border-l bg-white flex flex-col shrink-0">
              <div className="px-4 py-3 border-b flex items-center justify-between"><h3 className="text-sm font-semibold"><SparklesIcon className="w-4 h-4 inline mr-2 text-accent-500" />AI Assistant</h3><button onClick={() => setShowAIPanel(false)} className="p-1 rounded hover:bg-gray-100"><XMarkIcon className="w-4 h-4" /></button></div>
              <div className="p-3 border-b"><p className="text-xs font-medium text-gray-500 mb-2 uppercase">Quick Actions</p><div className="space-y-0.5">{quickActions.map(a => <button key={a.label} onClick={() => setAiPrompt(a.prompt)} className="w-full text-left px-2 py-1.5 text-xs text-gray-600 hover:bg-gray-50 hover:text-primary-600 rounded-md">{a.label}</button>)}</div></div>
              <div className="flex-1 overflow-y-auto p-3 space-y-2">{chatHistory.map((m, i) => <div key={i} className={cn("p-2.5 rounded-xl text-xs max-w-[85%]", m.role === "user" ? "bg-primary-100 ml-auto" : "bg-gray-100")}>{m.content}</div>)}{chatHistory.length === 0 && <div className="text-center py-12"><SparklesIcon className="w-8 h-8 text-gray-200 mx-auto" /><p className="text-xs text-gray-400 mt-2">Ask AI to write sections for your document</p></div>}</div>
              <div className="p-3 border-t"><div className="flex gap-2"><textarea value={aiPrompt} onChange={e => setAiPrompt(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleAIGenerate(); } }} placeholder="Write introduction..." rows={2} className="flex-1 px-3 py-2 border rounded-xl text-xs resize-none" /><button onClick={handleAIGenerate} disabled={isGenerating} className="p-2.5 bg-accent-600 text-white rounded-xl disabled:opacity-50">{isGenerating ? <ArrowPathIcon className="w-4 h-4 animate-spin" /> : <PaperAirplaneIcon className="w-4 h-4" />}</button></div></div>
            </div>
          )}
        </div>

        {/* Template Modal */}
        {showTemplateModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={() => setShowTemplateModal(false)}>
            <div className="bg-white rounded-2xl shadow-2xl p-6 w-full max-w-lg max-h-[70vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
              <div className="flex items-center justify-between mb-4"><h3 className="text-lg font-semibold">Choose Template</h3><button onClick={() => setShowTemplateModal(false)} className="p-1 rounded-lg hover:bg-gray-100"><XMarkIcon className="w-5 h-5" /></button></div>
              <div className="space-y-2">
                <button onClick={() => handleInitFromTemplate("")} className="w-full p-4 text-left border-2 border-dashed border-gray-300 rounded-xl hover:border-primary-300"><p className="font-medium">Blank Project</p><p className="text-xs text-gray-500">Start with basic article</p></button>
                {templates.map(t => (<button key={t.id} onClick={() => handleInitFromTemplate(t.id)} className="w-full p-4 text-left border rounded-xl hover:border-primary-300"><div className="flex justify-between"><div><p className="font-medium">{t.name}</p><p className="text-xs text-gray-500">{t.description}</p></div><span className="text-xs px-2 py-0.5 bg-gray-100 rounded-full">{t.category}</span></div></button>))}
              </div>
            </div>
          </div>
        )}

        {/* Status Bar */}
        <div className="flex items-center justify-between px-4 py-1.5 bg-gray-900 text-gray-400 text-xs shrink-0">
          <span>{activeFile?.filename || "No file"} | {fileContent.split('\n').length} lines</span>
          <span className={cn(isSaving ? "text-yellow-400" : "text-green-400")}>{isSaving ? "Saving..." : "✓ Saved"}</span>
        </div>
      </div>
    </DashboardLayout>
  );
}