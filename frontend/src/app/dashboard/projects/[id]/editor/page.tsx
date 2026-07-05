'use client';
import { useState, useEffect, useRef } from 'react';
import { useParams, useRouter } from 'next/navigation';
import MonacoEditor from '@monaco-editor/react';
import api from '@/lib/api';
import toast from 'react-hot-toast';
import Link from 'next/link';

interface ProjectFile {
  id: string;
  filename: string;
  filepath: string;
  content: string;
  is_binary: boolean;
  file_type: string;
}

interface CitationResult {
  title: string;
  authors: string;
  year: string;
  venue: string;
  bibtex: string;
  citation_key: string;
}

export default function EditorPage() {
  const router = useRouter();
  const { id: projectId } = useParams() as { id: string };
  const [project, setProject] = useState<any>(null);
  const [files, setFiles] = useState<ProjectFile[]>([]);
  const [activeFile, setActiveFile] = useState<ProjectFile | null>(null);
  const [editorContent, setEditorContent] = useState('');
  
  // Compiler state
  const [isCompiling, setIsCompiling] = useState(false);
  const [compiledPdf, setCompiledPdf] = useState<string | null>(null);
  const [compileLogs, setCompileLogs] = useState<string>('');
  const [compileSuccess, setCompileSuccess] = useState<boolean | null>(null);
  
  // AI Panel states
  const [activeTab, setActiveTab] = useState<'ai' | 'citations'>('ai');
  const [aiPrompt, setAiPrompt] = useState('');
  const [isAiGenerating, setIsAiGenerating] = useState(false);
  const [chatHistory, setChatHistory] = useState<Array<{ role: 'user' | 'assistant'; content: string }>>([]);
  
  // Citation search states
  const [citationQuery, setCitationQuery] = useState('');
  const [citationResults, setCitationResults] = useState<CitationResult[]>([]);
  const [isSearchingCitations, setIsSearchingCitations] = useState(false);
  
  // File creation states
  const [isCreatingFile, setIsCreatingFile] = useState(false);
  const [newFileName, setNewFileName] = useState('');

  const editorRef = useRef<any>(null);

  useEffect(() => {
    fetchProjectDetails();
    fetchProjectFiles();
  }, [projectId]);

  const fetchProjectDetails = async () => {
    try {
      const res = await api.get(`/projects/${projectId}`);
      setProject(res.data);
    } catch (err) {
      toast.error('Failed to load project details');
      router.push('/dashboard/projects');
    }
  };

  const fetchProjectFiles = async (selectFilepath?: string) => {
    try {
      const res = await api.get(`/projects/${projectId}/files`);
      const allFiles = res.data;
      setFiles(allFiles);
      
      // Auto-select active file
      if (allFiles.length > 0) {
        let active = allFiles.find((f: any) => f.filepath === 'main.tex');
        if (selectFilepath) {
          active = allFiles.find((f: any) => f.filepath === selectFilepath);
        }
        if (!active) active = allFiles[0];
        
        setActiveFile(active);
        setEditorContent(active.content || '');
      }
    } catch (err) {
      toast.error('Failed to load project files');
    }
  };

  const handleEditorChange = (value: string | undefined) => {
    const updated = value || '';
    setEditorContent(updated);
    
    // Auto-save logic (local state update, save to db on compile or blur)
    if (activeFile) {
      activeFile.content = updated;
    }
  };

  const saveCurrentFile = async () => {
    if (!activeFile) return;
    try {
      await api.put(`/projects/${projectId}/files/${activeFile.id}`, {
        filename: activeFile.filename,
        filepath: activeFile.filepath,
        content: editorContent,
        is_binary: activeFile.is_binary,
        file_type: activeFile.file_type
      });
    } catch (err) {
      toast.error('Failed to save file');
    }
  };

  const handleCompile = async () => {
    setIsCompiling(true);
    setCompileLogs('Compiling project...');
    setCompileSuccess(null);
    
    // First, save the active file content
    await saveCurrentFile();

    try {
      const res = await api.post(`/projects/${projectId}/compile`);
      const { success, logs, pdf } = res.data;
      setCompileSuccess(success);
      setCompileLogs(logs || '');
      
      if (success && pdf) {
        setCompiledPdf(`data:application/pdf;base64,${pdf}`);
        toast.success('Compiled successfully!');
      } else {
        toast.error('Compilation failed. Check logs.');
      }
    } catch (err) {
      setCompileSuccess(false);
      setCompileLogs('Compilation request failed.');
      toast.error('Compilation failed');
    } finally {
      setIsCompiling(false);
    }
  };

  const handleAutoHeal = async () => {
    if (!activeFile) return;
    const toastId = toast.loading('AI is repairing your LaTeX document...');
    
    try {
      const res = await api.post('/generations/auto-heal', {
        filename: activeFile.filename,
        content: editorContent,
        error_logs: compileLogs
      });
      
      const fixedCode = res.data.tex_content;
      setEditorContent(fixedCode);
      if (activeFile) {
        activeFile.content = fixedCode;
      }
      toast.success('AI successfully repaired the errors!', { id: toastId });
      
      // Auto compile after healing
      setTimeout(handleCompile, 500);
    } catch (err) {
      toast.error('AI could not repair this error.', { id: toastId });
    }
  };

  const handleAiAction = async () => {
    if (!aiPrompt.trim()) return;
    setIsAiGenerating(true);
    
    const userPrompt = aiPrompt;
    setAiPrompt('');
    setChatHistory(prev => [...prev, { role: 'user', content: userPrompt }]);
    
    // Check if user has selected text in Monaco Editor
    let selectedText = '';
    let instructionType = 'generate';
    
    if (editorRef.current) {
      const selection = editorRef.current.getSelection();
      if (selection && !selection.isEmpty()) {
        selectedText = editorRef.current.getModel().getValueInRange(selection);
        instructionType = 'modify';
      }
    }

    try {
      const res = await api.post(`/generations/generate/${projectId}`, {
        prompt: userPrompt,
        document_type: activeFile?.file_type === 'bib' ? 'bibliography' : 'section',
        instruction_type: instructionType,
        current_content: selectedText || editorContent,
        active_file_name: activeFile?.filename || 'main.tex'
      });

      const responseText = res.data.tex_content;
      setChatHistory(prev => [...prev, { role: 'assistant', content: responseText }]);
      
      // If user had selected text, replace the selection. Otherwise insert at cursor.
      if (editorRef.current) {
        const editor = editorRef.current;
        if (instructionType === 'modify') {
          const selection = editor.getSelection();
          editor.executeEdits('ai-generate', [
            { range: selection, text: responseText, forceMoveMarkers: true }
          ]);
        } else {
          const position = editor.getPosition();
          editor.executeEdits('ai-generate', [
            {
              range: {
                startLineNumber: position.lineNumber,
                startColumn: position.column,
                endLineNumber: position.lineNumber,
                endColumn: position.column
              },
              text: responseText,
              forceMoveMarkers: true
            }
          ]);
        }
      }
    } catch (err) {
      toast.error('AI generation failed');
    } finally {
      setIsAiGenerating(false);
    }
  };

  const handleSearchCitations = async () => {
    if (!citationQuery.trim()) return;
    setIsSearchingCitations(true);
    try {
      const res = await api.post('/generations/citations/search', {
        query: citationQuery
      });
      setCitationResults(res.data);
    } catch (err) {
      toast.error('Citation search failed');
    } finally {
      setIsSearchingCitations(false);
    }
  };

  const handleInsertCitation = async (citation: CitationResult) => {
    try {
      // Append citation to references.bib in DB
      const res = await api.post(`/generations/citations/append/${projectId}`, citation);
      const { citation_key } = res.data;
      
      // Re-fetch project files so that references.bib has latest in state
      await fetchProjectFiles(activeFile?.filepath);

      // Insert \cite{key} at Monaco Editor cursor
      if (editorRef.current) {
        const editor = editorRef.current;
        const position = editor.getPosition();
        editor.executeEdits('citation-insert', [
          {
            range: {
              startLineNumber: position.lineNumber,
              startColumn: position.column,
              endLineNumber: position.lineNumber,
              endColumn: position.column
            },
            text: `\\cite{${citation_key}}`,
            forceMoveMarkers: true
          }
        ]);
        toast.success(`Inserted \\cite{${citation_key}}`);
      }
    } catch (err) {
      toast.error('Failed to append citation to references.bib');
    }
  };

  const handleCreateFile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newFileName.trim()) return;

    try {
      const fileType = newFileName.split('.').pop() || 'tex';
      await api.post(`/projects/${projectId}/files`, {
        filename: newFileName,
        filepath: newFileName,
        content: '',
        is_binary: false,
        file_type: fileType
      });
      
      setIsCreatingFile(false);
      setNewFileName('');
      fetchProjectFiles(newFileName);
      toast.success('File created successfully');
    } catch (err) {
      toast.error('Failed to create file');
    }
  };

  const handleFileChange = async (file: ProjectFile) => {
    await saveCurrentFile();
    setActiveFile(file);
    setEditorContent(file.content || '');
  };

  return (
    <div className="h-screen flex flex-col bg-slate-900 text-slate-100">
      {/* Top Header */}
      <header className="h-14 bg-slate-950 border-b border-slate-800 flex items-center justify-between px-6">
        <div className="flex items-center gap-3">
          <Link href="/dashboard/projects" className="text-slate-400 hover:text-white transition-colors">
            <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-5 h-5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M10.5 19.5 3 12m0 0 7.5-7.5M3 12h18" />
            </svg>
          </Link>
          <div>
            <span className="font-bold text-sm tracking-tight text-white">{project?.name || 'Loading Editor...'}</span>
            <span className="text-xs text-slate-500 block">Editing: {activeFile?.filepath}</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={saveCurrentFile}
            className="px-3.5 py-1.5 border border-slate-800 text-xs font-semibold rounded-md text-slate-400 hover:text-white hover:bg-slate-900 transition-colors"
          >
            Save
          </button>
          <button
            onClick={handleCompile}
            disabled={isCompiling}
            className="px-4 py-1.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-xs font-bold text-white rounded-md transition-colors shadow-sm"
          >
            {isCompiling ? 'Compiling...' : 'Compile PDF'}
          </button>
        </div>
      </header>

      {/* Main Workspace split */}
      <div className="flex-grow flex overflow-hidden">
        
        {/* Left Explorer Panel */}
        <aside className="w-60 bg-slate-950 border-r border-slate-800 flex flex-col justify-between">
          <div className="p-4">
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Project Files</span>
              <button onClick={() => setIsCreatingFile(true)} className="text-slate-400 hover:text-white transition-colors">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-4 h-4">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
                </svg>
              </button>
            </div>

            {isCreatingFile && (
              <form onSubmit={handleCreateFile} className="mb-3 flex gap-2">
                <input
                  type="text"
                  required
                  placeholder="name.tex"
                  value={newFileName}
                  onChange={(e) => setNewFileName(e.target.value)}
                  className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-xs text-white focus:outline-none w-full"
                />
                <button type="submit" className="text-blue-500 hover:text-blue-400 text-xs font-bold">Add</button>
              </form>
            )}

            <div className="space-y-1">
              {files.map((f) => {
                const isActive = activeFile?.id === f.id;
                return (
                  <button
                    key={f.id}
                    onClick={() => handleFileChange(f)}
                    className={`flex items-center gap-2 w-full text-left px-3 py-1.5 rounded text-xs transition-colors ${
                      isActive ? 'bg-slate-900 text-blue-400 font-semibold' : 'text-slate-400 hover:bg-slate-900/50 hover:text-slate-200'
                    }`}
                  >
                    <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-3.5 h-3.5">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
                    </svg>
                    {f.filepath}
                  </button>
                );
              })}
            </div>
          </div>
        </aside>

        {/* Center Monaco Editor Pane */}
        <section className="flex-grow flex flex-col h-full bg-slate-900">
          <div className="flex-grow relative h-1/2">
            <MonacoEditor
              theme="vs-dark"
              language="latex"
              value={editorContent}
              onChange={handleEditorChange}
              onMount={(editor) => {
                editorRef.current = editor;
              }}
              options={{
                minimap: { enabled: false },
                fontSize: 14,
                lineNumbers: 'on',
                wordWrap: 'on',
                automaticLayout: true
              }}
            />
          </div>

          {/* Bottom Compiler Log Console */}
          <div className="h-44 bg-slate-950 border-t border-slate-800 flex flex-col">
            <div className="h-9 px-4 border-b border-slate-800 flex items-center justify-between text-xs font-bold text-slate-500">
              <span className="flex items-center gap-1.5">
                Compiler Terminal
                {compileSuccess === true && <span className="h-2 w-2 rounded-full bg-green-500"></span>}
                {compileSuccess === false && <span className="h-2 w-2 rounded-full bg-red-500 animate-pulse"></span>}
              </span>
              
              {compileSuccess === false && (
                <button
                  onClick={handleAutoHeal}
                  className="px-2 py-0.5 bg-red-950/55 text-red-400 border border-red-900 rounded text-[10px] font-extrabold hover:bg-red-900/40 hover:text-white transition-colors"
                >
                  ✨ AI Auto-Heal Error
                </button>
              )}
            </div>
            <pre className="flex-grow p-4 overflow-y-auto font-mono text-[11px] text-slate-400 leading-relaxed select-text">
              {compileLogs || 'Click "Compile PDF" to compile your document...'}
            </pre>
          </div>
        </section>

        {/* Right Preview & AI Slide out Panel */}
        <section className="w-[500px] border-l border-slate-800 flex flex-col bg-slate-950">
          {/* Tabs header */}
          <div className="h-12 border-b border-slate-800 flex">
            <button
              onClick={() => setActiveTab('ai')}
              className={`flex-1 text-xs font-bold transition-colors ${
                activeTab === 'ai' ? 'border-b-2 border-blue-500 text-blue-400' : 'text-slate-500 hover:text-slate-300'
              }`}
            >
              AI Assistant
            </button>
            <button
              onClick={() => setActiveTab('citations')}
              className={`flex-1 text-xs font-bold transition-colors ${
                activeTab === 'citations' ? 'border-b-2 border-blue-500 text-blue-400' : 'text-slate-500 hover:text-slate-300'
              }`}
            >
              Academic Citations
            </button>
          </div>

          {/* PDF Live Previewer Frame */}
          <div className="h-64 border-b border-slate-800 bg-slate-900 relative">
            {compiledPdf ? (
              <iframe src={compiledPdf} className="w-full h-full border-none" />
            ) : (
              <div className="absolute inset-0 flex flex-col items-center justify-center text-slate-500 text-xs">
                <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor" className="w-8 h-8 mb-2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
                </svg>
                Compile PDF to preview
              </div>
            )}
          </div>

          {/* Active Tab Panel */}
          <div className="flex-grow flex flex-col overflow-hidden">
            {activeTab === 'ai' ? (
              /* AI Chat assistant */
              <div className="flex flex-col h-full justify-between">
                <div className="flex-grow overflow-y-auto p-4 space-y-3">
                  {chatHistory.length === 0 ? (
                    <div className="text-slate-500 text-xs text-center py-10 leading-relaxed">
                      Select text in the editor to modify it, or ask the AI to write something.
                    </div>
                  ) : (
                    chatHistory.map((chat, idx) => (
                      <div
                        key={idx}
                        className={`p-3 rounded text-xs leading-relaxed ${
                          chat.role === 'user' ? 'bg-slate-900 border border-slate-800 text-white ml-6' : 'bg-blue-950/20 border border-blue-900/30 text-blue-200 mr-6'
                        }`}
                      >
                        <div className="font-bold text-[10px] text-slate-500 uppercase tracking-wider mb-1">
                          {chat.role === 'user' ? 'You' : 'Smotly AI'}
                        </div>
                        {chat.content}
                      </div>
                    ))
                  )}
                </div>

                <div className="p-4 border-t border-slate-800 bg-slate-950 flex gap-2">
                  <input
                    type="text"
                    placeholder="Ask AI to write, restructure, or insert LaTeX..."
                    value={aiPrompt}
                    onChange={(e) => setAiPrompt(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleAiAction();
                    }}
                    className="flex-grow bg-slate-900 border border-slate-800 rounded-md px-3 py-2 text-xs text-white focus:outline-none"
                  />
                  <button
                    onClick={handleAiAction}
                    disabled={isAiGenerating}
                    className="px-3 bg-blue-600 hover:bg-blue-700 text-xs font-bold text-white rounded-md transition-colors disabled:opacity-50"
                  >
                    Send
                  </button>
                </div>
              </div>
            ) : (
              /* Citation Engine */
              <div className="flex flex-col h-full">
                <div className="p-4 border-b border-slate-800 flex gap-2">
                  <input
                    type="text"
                    placeholder="Search paper title, author, topic..."
                    value={citationQuery}
                    onChange={(e) => setCitationQuery(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleSearchCitations();
                    }}
                    className="flex-grow bg-slate-900 border border-slate-800 rounded-md px-3 py-2 text-xs text-white focus:outline-none"
                  />
                  <button
                    onClick={handleSearchCitations}
                    disabled={isSearchingCitations}
                    className="px-3 bg-blue-600 hover:bg-blue-700 text-xs font-bold text-white rounded-md transition-colors"
                  >
                    Search
                  </button>
                </div>

                <div className="flex-grow overflow-y-auto p-4 space-y-3">
                  {citationResults.length === 0 ? (
                    <div className="text-slate-500 text-xs text-center py-10 leading-relaxed">
                      Search and append verified citation structures directly to your document.
                    </div>
                  ) : (
                    citationResults.map((cite, idx) => (
                      <div key={idx} className="bg-slate-900/60 border border-slate-850 p-3 rounded flex flex-col justify-between gap-3">
                        <div>
                          <h4 className="text-xs font-bold text-white">{cite.title}</h4>
                          <p className="text-[11px] text-slate-500 mt-1">{cite.authors}</p>
                          <p className="text-[10px] text-slate-400 mt-0.5">{cite.venue} ({cite.year})</p>
                        </div>
                        <button
                          onClick={() => handleInsertCitation(cite)}
                          className="self-end px-3 py-1 bg-blue-950/60 hover:bg-blue-900 text-[10px] font-bold text-blue-400 border border-blue-900 rounded transition-colors"
                        >
                          Cite Paper
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </section>

      </div>
    </div>
  );
}
