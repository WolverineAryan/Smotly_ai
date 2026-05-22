"use client";

import React, { useEffect, useState, useCallback, useMemo } from "react";
import { useParams, useRouter } from "next/navigation";
import DashboardLayout from "@/components/layout/DashboardLayout";
import CodeMirror from "@uiw/react-codemirror";
import { oneDark } from "@codemirror/theme-one-dark";
import { StreamLanguage } from "@codemirror/language";
import { stex } from "@codemirror/legacy-modes/mode/stex";
import {
  PlayIcon, SparklesIcon, ArrowLeftIcon, DocumentTextIcon,
  PaperAirplaneIcon, ArrowPathIcon, EyeIcon, CodeBracketIcon,
  DocumentArrowDownIcon, FolderIcon, FolderOpenIcon,
  DocumentPlusIcon, TrashIcon, ChevronRightIcon, ChevronDownIcon,
  XMarkIcon, ArchiveBoxIcon, ArrowsPointingOutIcon, ArrowsPointingInIcon,
  ChevronDoubleRightIcon, ChevronDoubleLeftIcon, DocumentIcon,
} from "@heroicons/react/24/outline";
import { cn } from "@/lib/utils";
import toast from "react-hot-toast";
import api from "@/services/api";

const latexExtension = StreamLanguage.define(stex);

interface ProjectFile {
  id: string; filename: string; filepath: string; content: string; file_type: string;
}

// ============ HELPERS ============

function escapeHTML(s: string): string { return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

function cleanLatexText(t: string): string {
  let res = t;
  res = res.replace(/\$\$([\s\S]*?)\$\$/g, '$$$$$1$$$$');
  res = res.replace(/\$([^$]*?)\$/g, '$$$1$$');
  res = res.replace(/\\\[([\s\S]*?)\\\]/g, '$$$$$1$$$$');
  res = res.replace(/\\\(([\s\S]*?)\\\)/g, '$$$1$$');
  return res
    .replace(/\\textbf\{([^}]*)\}/g,'<strong>$1</strong>')
    .replace(/\\textit\{([^}]*)\}/g,'<em>$1</em>')
    .replace(/\\underline\{([^}]*)\}/g,'<u>$1</u>')
    .replace(/\\cite\{([^}]*)\}/g,'[$1]')
    .replace(/\\ref\{([^}]*)\}/g,'[ref]')
    .replace(/\\begin\{itemize\}/g,'<ul>')
    .replace(/\\end\{itemize\}/g,'</ul>')
    .replace(/\\begin\{enumerate\}/g,'<ol>')
    .replace(/\\end\{enumerate\}/g,'</ol>')
    .replace(/\\item\s+/g,'<li>')
    .replace(/\\begin\{center\}/g,'<div style="text-align:center">')
    .replace(/\\end\{center\}/g,'</div>')
    .replace(/\\begin\{quote\}/g,'<blockquote>')
    .replace(/\\end\{quote\}/g,'</blockquote>')
    .replace(/\\begin\{verbatim\}/g,'<pre>')
    .replace(/\\end\{verbatim\}/g,'</pre>')
    .replace(/\\LaTeX/g,'LaTeX')
    .replace(/\\TeX/g,'TeX')
    .replace(/\\newline/g,'<br/>')
    .replace(/\\[a-zA-Z]+\{([^}]*)\}/g,'$1')
    .replace(/\\[a-zA-Z]+/g,'')
    .trim();
}

function processTables(t: string): string {
  return t.replace(/\\begin\{tabular\}(?:\[[^\]]*\])?\{([^}]*)\}([\s\S]*?)\\end\{tabular\}/g,(_,f,c)=>{
    const r=c.split('\\\\').filter((x:string)=>x.trim());
    let h='\n<table class="latex-table">';
    r.forEach((rw:string,i:number)=>{
      if(!rw.includes('&') && rw.includes('hline')) return;
      const cl=rw.split('&');
      const tg=i===0?'th':'td';
      h+='<tr>'+cl.map((cll:string)=>`<${tg}>${cleanLatexText(cll.replace(/\\hline/g,'').trim())||'&nbsp;'}</${tg}>`).join('')+'</tr>';
    });
    return h+'</table>\n';
  });
}

function getFileBase64(fileId: string, projectFiles: ProjectFile[]): string | null {
  const found = projectFiles.find(f => f.id === fileId || f.filename === fileId || f.filepath === fileId || f.filepath?.endsWith('/' + fileId));
  if (found && found.content) {
    try {
      // Try to decode if it's base64
      if (found.content.startsWith('data:')) return found.content;
      const mime = found.file_type === 'png' ? 'image/png' : found.file_type === 'jpg' || found.file_type === 'jpeg' ? 'image/jpeg' : 'image/svg+xml';
      return `data:${mime};base64,${found.content}`;
    } catch {
      return null;
    }
  }
  return null;
}

function processFigures(t: string, allFiles: ProjectFile[]): string {
  return t.replace(/\\begin\{figure\}(?:\[[^\]]*\])?([\s\S]*?)\\end\{figure\}/gi, (_, innerContent) => {
    const imgMatch = innerContent.match(/\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}/i);
    const capMatch = innerContent.match(/\\caption\{([^}]+)\}/i);
    
    let imgHtml = '';
    if (imgMatch) {
      const imgPath = imgMatch[1].trim();
      // Try to find image in project files
      const imgName = imgPath.split('/').pop() || imgPath;
      const base64 = getFileBase64(imgName, allFiles);
      
      if (base64) {
        imgHtml = `<img src="${base64}" alt="${escapeHTML(capMatch?.[1] || 'Figure')}" style="max-width:100%;height:auto;border-radius:4px;" />`;
      } else {
        imgHtml = `<div class="fig-placeholder">📷 ${escapeHTML(imgName)}<br/><small style="color:#888;">Image not available in project</small></div>`;
      }
    } else {
      imgHtml = `<div class="fig-placeholder">📷 Figure</div>`;
    }
    
    const cap = capMatch ? capMatch[1].replace(/\\label\{[^}]*\}/g, '').trim() : "Figure";
    
    return `\n<div class="latex-figure">${imgHtml}<div class="fig-caption">${cleanLatexText(cap)}</div></div>\n`;
  });
}

function resolveInputs(latex: string, allFiles: ProjectFile[]): string {
  let res = latex; const rg = /\\(input|include)\{([^}]+)\}/g; let m;
  while((m=rg.exec(latex))!==null){
    let fn=m[2].trim(); if(!fn.endsWith('.tex')) fn+='.tex';
    const f=allFiles.find(x=>x.filename===fn||x.filepath?.endsWith('/'+fn)||x.filepath?.endsWith('\\'+fn));
    if(f?.content){
      let fc=f.content.replace(/\\documentclass\{[^}]*\}/g,'').replace(/\\usepackage\{[^}]*\}/g,'').replace(/\\begin\{document\}/g,'').replace(/\\end\{document\}/g,'');
      res=res.replace(m[0],fc);
    }
  }
  return res;
}

function processSections(t: string, allFiles: ProjectFile[]): string {
  let h=''; const s=t.split(/\\section\{/);
  for(let i=1;i<s.length;i++){
    const sec=s[i]; const ei=sec.indexOf('}');
    if(ei>0){
      const mt = sec.substring(0,ei).replace(/\\label\{[^}]*\}/g, '').trim();
      let sb = sec.substring(ei+1);
      sb = sb.replace(/\\titleformat[^]*?\}\s*\{/g, '')
             .replace(/\\titlespacing[^]*?\}\s*\{/g, '')
             .replace(/\[display\]\s*\{[^}]*\}\s*\{[^}]*\}\s*\{[^}]*\}\s*\{[^}]*\}/gi, '')
             .replace(/\\toc\{\w+\}\{[^}]*\}/gi, '');
      sb = sb.replace(/\\subsection\{([^}]*)\}/g,(_,x)=>`\n<h3 class="subsection">${x}</h3>\n`);
      sb = processTables(sb);
      sb = processFigures(sb, allFiles);
      const blocks = sb.split(/\n\n+/);
      const processedBlocks = blocks.map(b => {
        const trimmed = b.trim();
        if(!trimmed) return '';
        if(trimmed.startsWith('<table') || trimmed.startsWith('<div') || trimmed.startsWith('<h3') || trimmed.startsWith('<ul') || trimmed.startsWith('<ol') || trimmed.startsWith('<pre') || trimmed.startsWith('<blockquote')) return trimmed;
        return `<p>${cleanLatexText(trimmed)}</p>`;
      });
      h+=`<div class="section"><h2 class="section-title">${i}. ${mt}</h2><div class="section-body">${processedBlocks.filter(Boolean).join('\n')}</div></div>`;
    }
  }
  return h;
}

function convertLatexToHTML(latex: string, allFiles: ProjectFile[]): string {
  let content = resolveInputs(latex, allFiles);
  const bodyMatch = content.match(/\\begin\{document\}([\s\S]*?)\\end\{document\}/);
  let body = bodyMatch ? bodyMatch[1] : content;
  
  const getArg = (cmd: string) => { const m = content.match(new RegExp(`\\\\${cmd}\\{([^}]*)\\}`)); return m ? m[1].replace(/\\\\/g,'<br/>') : ''; };
  const title = getArg('title') || 'Untitled Document';
  const author = getArg('author') || '';
  const date = getArg('date') || new Date().toLocaleDateString('en-US',{year:'numeric',month:'long',day:'numeric'});
  
  body = body.replace(/\\maketitle/g,'').replace(/\\tableofcontents/g,'');
  body = body.replace(/\\intro\b/g,'\\chapter{Introduction}').replace(/\\conclusion\b/g,'\\chapter{Conclusion}').replace(/\\systemdevelopment\b/g,'\\chapter{System Development}').replace(/\\Systemdesign\b/g,'\\chapter{System Design}');
  body = body.replace(/\\{([^}]*)\}/g,'');
  body = body.replace(/\[RO\]\{[^}]*\}/g,'').replace(/\[LO\]\{[^}]*\}/g,'');
  
  let abstract = '';
  const absMatch = body.match(/\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}/);
  if (absMatch) { abstract = cleanLatexText(absMatch[1]); body = body.replace(absMatch[0],''); }
  
  body = body.replace(/\\newpage/g,'<div class="page-break"></div>');
  body = body.replace(/\\clearpage/g,'<div class="page-break"></div>');
  body = body.replace(/\\cleardoublepage/g,'<div class="page-break"></div>');
  
  let bodyHTML = '';
  const chapters = body.split(/\\chapter\{/);
  
  if (chapters.length > 1) {
    for (let i = 1; i < chapters.length; i++) {
      const chap = chapters[i]; const endIdx = chap.indexOf('}');
      if (endIdx > 0) {
        const chapterTitle = chap.substring(0, endIdx).replace(/\\label\{[^}]*\}/g, '').trim();
        const chapterBody = chap.substring(endIdx + 1);
        const sectionsHTML = processSections(chapterBody, allFiles);
        
        bodyHTML += `
          <div class="page-break"></div>
          <div class="chapter-page">
            <div class="chapter-header">
              <div class="chapter-number">Chapter ${i}</div>
              <h1 class="chapter-title">${escapeHTML(chapterTitle)}</h1>
              <div class="chapter-divider"></div>
            </div>
            <div class="chapter-content">${sectionsHTML}</div>
          </div>`;
      }
    }
  } else {
    bodyHTML = `<div class="chapter-page"><div class="chapter-content">${processSections(body, allFiles)}</div></div>`;
  }
  
  let bibHTML = '';
  const bibMatch = body.match(/\\begin\{thebibliography\}\{(\d+)\}([\s\S]*?)\\end\{thebibliography\}/);
  if (bibMatch) {
    const refs = bibMatch[2].split(/\\bibitem\{[^}]*\}/);
    const refItems = refs.filter((r: string) => r.trim()).map((r: string, i: number) => `<li>[${i + 1}] ${cleanLatexText(r.trim())}</li>`).join('');
    bibHTML = `<div class="page-break"></div><div class="chapter-page"><div class="chapter-header"><h1 class="chapter-title">References</h1><div class="chapter-divider"></div></div><div class="chapter-content"><ol class="references">${refItems}</ol></div></div>`;
  }
  
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>${escapeHTML(title)}</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.10/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.10/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.10/dist/contrib/auto-render.min.js" onload="renderMathInElement(document.body,{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}]});"></script>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Georgia','Times New Roman',serif;font-size:12pt;line-height:1.6;color:#1a1a1a;background:#e8e8e8}
.document-container{max-width:210mm;margin:20px auto;background:#fff;box-shadow:0 4px 24px rgba(0,0,0,0.12)}
.chapter-page{min-height:297mm;padding:25.4mm;page-break-after:always;position:relative}
.chapter-page:last-child{page-break-after:auto}
.page-break{page-break-before:always;height:2px;background:linear-gradient(to right,transparent,#ccc 20%,#ccc 80%,transparent);margin:0 25.4mm}
.title-page{min-height:297mm;padding:25.4mm;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;page-break-after:always}
.title-area{max-width:80%}
.document-title{font-size:28pt;font-weight:700;color:#1a1a2e;margin-bottom:16px;line-height:1.25;letter-spacing:-0.5px}
.document-author{font-size:14pt;color:#555;font-style:italic;margin-bottom:8px}
.document-date{font-size:11pt;color:#888;text-transform:uppercase;letter-spacing:3px;margin-top:12px}
.title-divider{width:80px;height:3px;background:#1a1a2e;margin:24px auto}
.abstract-box{background:#fafbfc;border-left:4px solid #3b82f6;padding:20px 24px;margin:30px 0 0 0;border-radius:0 8px 8px 0}
.abstract-label{font-size:10pt;font-weight:700;color:#3b82f6;text-transform:uppercase;letter-spacing:2px;margin-bottom:12px}
.abstract-text{font-size:11pt;color:#475569;line-height:1.8;text-align:justify}
.chapter-header{text-align:center;margin-bottom:40px;padding-bottom:30px}
.chapter-number{font-size:12pt;font-weight:600;color:#3b82f6;text-transform:uppercase;letter-spacing:3px;margin-bottom:12px}
.chapter-title{font-size:24pt;font-weight:700;color:#1a1a2e;line-height:1.3;margin-bottom:20px;letter-spacing:-0.5px}
.chapter-divider{width:60px;height:2px;background:#1a1a2e;margin:0 auto}
.section{margin-bottom:24px;padding-top:8px}
.section-title{font-size:15pt;font-weight:700;color:#1a1a2e;margin-bottom:12px;padding-bottom:6px;border-bottom:1px solid #e2e8f0;display:flex;align-items:baseline;gap:8px}
.subsection{font-size:13pt;font-weight:600;color:#334155;margin:18px 0 10px}
.section-body p{margin-bottom:12px;text-align:justify}
.latex-table{width:100%;border-collapse:collapse;margin:20px 0;font-size:10.5pt}
.latex-table th{background:#1a1a2e;color:#fff;font-weight:600;padding:10px 14px;text-align:left;border:1px solid #1a1a2e}
.latex-table td{padding:8px 14px;border:1px solid #d1d5db}
.latex-table tr:nth-child(even){background:#f8fafc}
.latex-figure{text-align:center;margin:24px 0;padding:16px;border:1px solid #e2e8f0;border-radius:8px;background:#fafafa}
.latex-figure img{max-width:100%;height:auto;border-radius:4px}
.fig-placeholder{width:100%;height:160px;background:linear-gradient(135deg,#e2e8f0 0%,#f1f5f9 100%);display:flex;align-items:center;justify-content:center;color:#64748b;font-size:11pt;border-radius:6px;border:2px dashed #cbd5e1;flex-direction:column;gap:8px}
.fig-caption{font-size:10pt;color:#475569;margin-top:10px;font-style:italic}
.references{font-size:10.5pt;color:#475569;padding-left:24px;line-height:1.8}
.references li{margin-bottom:8px}
@media print{body{background:#fff}.document-container{box-shadow:none;margin:0;max-width:100%}.page-break{height:0;margin:0;background:none}.chapter-page,.title-page{padding:20mm;min-height:auto}}
html{scroll-behavior:smooth}
</style>
</head>
<body>
<div class="document-container">
<div class="title-page">
<div class="title-area">
<h1 class="document-title">${escapeHTML(title)}</h1>
${author ? `<p class="document-author">${escapeHTML(author)}</p>` : ''}
<div class="title-divider"></div>
<p class="document-date">${escapeHTML(date)}</p>
</div>
${abstract ? `<div class="abstract-box"><div class="abstract-label">Abstract</div><div class="abstract-text">${abstract}</div></div>` : ''}
</div>
${bodyHTML}
${bibHTML}
${!bodyHTML.trim() && !abstract ? `<div class="chapter-page"><div style="text-align:center;color:#999;padding-top:100px"><p style="font-size:14pt">No structured content found</p><p style="font-size:10pt;margin-top:8px">Write sections using \\section{Title} or \\chapter{Title} commands</p></div></div>` : ''}
</div>
</body>
</html>`;
}

function buildFileStructure(files: ProjectFile[]) {
  const root: { folders: Record<string,any>; files: ProjectFile[] } = { folders:{}, files:[] };
  files.forEach(f => {
    if(f.filepath && f.filepath.includes('/')){
      const fn=f.filepath.split('/')[0];
      if(!root.folders[fn]) root.folders[fn]=[];
      root.folders[fn].push({...f,filename:f.filepath.split('/').slice(1).join('/')||f.filename});
    } else {
      root.files.push(f);
    }
  });
  return root;
}

function getFileIcon(ft: string) {
  if(ft==='tex') return '📄';
  if(ft==='bib') return '📚';
  if(ft==='cls'||ft==='sty') return '⚙️';
  if(ft==='img'||ft==='png'||ft==='jpg'||ft==='jpeg') return '🖼️';
  return '📎';
}

// ============ MAIN COMPONENT ============
export default function EditorPage() {
  const params = useParams(); const router = useRouter(); const projectId = params.id as string;
  const [project, setProject] = useState<any>(null);
  const [files, setFiles] = useState<ProjectFile[]>([]);
  const [activeFile, setActiveFile] = useState<ProjectFile | null>(null);
  const [fileContent, setFileContent] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [viewMode, setViewMode] = useState<"code"|"preview">("code");
  const [isCompiling, setIsCompiling] = useState(false);
  const [pdfUrl, setPdfUrl] = useState<string|null>(null);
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
  const [chatHistory, setChatHistory] = useState<{role:string;content:string}[]>([]);
  const [showDownloadMenu, setShowDownloadMenu] = useState(false);
  const [showFileBrowser, setShowFileBrowser] = useState(true);
  const [isFullscreenPreview, setIsFullscreenPreview] = useState(false);

  const fileStructure = useMemo(()=>buildFileStructure(files),[files]);
  const folderNames = [...new Set(files.filter(f=>f.filepath?.includes('/')).map(f=>f.filepath.split('/')[0]))];

  useEffect(()=>{if(projectId){loadProject();loadFiles();loadTemplates();}},[projectId]);

  const loadProject=async()=>{try{const r=await api.get(`/projects/${projectId}`);setProject(r.data)}catch{}};
  const loadFiles=async()=>{
    try{
      const r=await api.get(`/projects/${projectId}/files`);
      const fl=r.data.files||[];
      setFiles(fl);
      if(fl.length===0){setShowTemplateModal(true)}
      else if(!activeFile){
        const m=fl.find((f:ProjectFile)=>f.filepath==="main.tex")||fl[0];
        setActiveFile(m);setFileContent(m.content||"");
      }
    }catch{setShowTemplateModal(true)}
    finally{setIsLoading(false)}
  };
  const loadTemplates=async()=>{try{const r=await api.get('/templates');setTemplates(r.data||[])}catch{}};

  const handleFileSelect=async(file:ProjectFile)=>{
    if(activeFile&&fileContent!==activeFile.content)await saveFile(activeFile.id,fileContent);
    setActiveFile(file);setFileContent(file.content||"");
  };
  const saveFile=async(fid:string,c:string)=>{try{await api.put(`/projects/${projectId}/files/${fid}`,null,{params:{content:c}})}catch{}};
  const handleContentChange=useCallback((v:string)=>{
    setFileContent(v);setIsSaving(true);
    const t=setTimeout(async()=>{if(activeFile){await saveFile(activeFile.id,v);setIsSaving(false)}},2000);
    return()=>clearTimeout(t);
  },[activeFile]);

  const handleCreateFile=async()=>{
    if(!newFileName.trim())return;
    const ext=newFileName.includes('.')?newFileName.split('.').pop()||'tex':'tex';
    const fp=newFileFolder?`${newFileFolder}/${newFileName}`:newFileName;
    try{
      const r=await api.post(`/projects/${projectId}/files`,null,{params:{filename:newFileName,filepath:fp,content:ext==='tex'?'% New file\n':'',file_type:ext}});
      setFiles([...files,r.data]);setNewFileName("");setNewFileFolder("");setShowNewFileInput(false);
      toast.success("File created!");
    }catch{toast.error("Failed")}
  };
  const handleDeleteFile=async(fid:string)=>{
    if(!confirm("Delete?"))return;
    try{
      await api.delete(`/projects/${projectId}/files/${fid}`);
      const u=files.filter(f=>f.id!==fid);setFiles(u);
      if(activeFile?.id===fid){
        if(u.length>0){setActiveFile(u[0]);setFileContent(u[0].content||"")}
        else{setActiveFile(null);setFileContent("")}
      }
      toast.success("Deleted");
    }catch{toast.error("Failed")}
  };
  const handleInitFromTemplate=async(tid:string)=>{
    try{
      await api.post(`/projects/${projectId}/init-from-template`,null,{params:{template_id:tid}});
      setShowTemplateModal(false);setFiles([]);setActiveFile(null);setFileContent("");
      await loadFiles();
      toast.success("Template applied!");
    }catch{toast.error("Failed")}
  };
  const toggleFolder=(f:string)=>setExpandedFolders(p=>{const n=new Set(p);n.has(f)?n.delete(f):n.add(f);return n});

  const handleCompile = async () => {
  setIsCompiling(true);
  toast.loading("Compiling document...");
  
  try {
    if (activeFile) await saveFile(activeFile.id, fileContent);
    
    const mf = files.find(f => f.filepath === "main.tex") || activeFile;
    const tex = mf?.content || fileContent;
    const resolved = resolveInputs(tex, files);
    const html = convertLatexToHTML(resolved, files);
    const dataUrl = 'data:text/html;charset=utf-8,' + encodeURIComponent(html);
    
    setPdfUrl(dataUrl);
    setViewMode("preview");
    toast.dismiss();
    toast.success("Preview ready!");
  } catch (error) {
    console.error("Compile error:", error);
    toast.dismiss();
    toast.error("Compilation failed");
  } finally {
    setIsCompiling(false);
  }
};

  const handleDownload = async (format: string = 'tex') => {
    if (!activeFile) return;
    setShowDownloadMenu(false);
    if (format === 'tex') {
      const blob = new Blob([fileContent], { type: "text/plain" });
      const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = activeFile.filename; a.click();
      URL.revokeObjectURL(a.href);
      toast.success(`Downloaded ${activeFile.filename}`);
    } else {
      const loadingToast = toast.loading(`Preparing ${format.toUpperCase()}...`);
      try {
        const endpoint = format === 'zip' ? 'download-zip' : format === 'pdf' ? 'download-pdf' : 'download-docx';
        const response = await api.post(`/generations/${endpoint}/${projectId}`, null, { responseType: 'blob' });
        const ext = format === 'zip' ? 'zip' : format === 'pdf' ? 'pdf' : 'docx';
        const a = document.createElement('a'); a.href = URL.createObjectURL(response.data); a.download = `${project?.name || 'document'}.${ext}`; a.click();
        URL.revokeObjectURL(a.href);
        toast.dismiss(loadingToast);
        toast.success(`${format.toUpperCase()} downloaded!`);
      } catch {
        toast.dismiss(loadingToast);
        toast.error(`${format.toUpperCase()} failed. Try .tex instead.`);
      }
    }
  };

  const handleAIGenerate=async()=>{
    if(!aiPrompt.trim()){toast.error("Enter prompt");return}
    setIsGenerating(true);setChatHistory(p=>[...p,{role:"user",content:aiPrompt}]);
    try{
      const r=await api.post(`/generations/generate/${projectId}`,null,{params:{prompt:aiPrompt,document_type:"section"}});
      const gen=(r.data.tex_content||"").replace(/\\documentclass\{[^}]*\}/g,"").replace(/\\begin\{document\}/g,"").replace(/\\end\{document\}/g,"").trim();
      const nc=fileContent+"\n\n"+gen;setFileContent(nc);
      if(activeFile)await saveFile(activeFile.id,nc);
      setChatHistory(p=>[...p,{role:"assistant",content:`✅ Done! Added ~${gen.split('\n').length} lines to ${activeFile?.filename||'file'}`}]);
      setAiPrompt("");toast.success("AI content added!");
    }catch{toast.error("Generation failed")}
    finally{setIsGenerating(false)}
  };

  const quickActions=[{label:"📝 Introduction",prompt:"Write a comprehensive introduction"},{label:"🔬 Methodology",prompt:"Write a detailed methodology section"},{label:"📚 Literature",prompt:"Write a literature review"},{label:"📊 Results",prompt:"Write results with sample table"},{label:"💬 Discussion",prompt:"Write discussion analyzing results"},{label:"✅ Conclusion",prompt:"Write a strong conclusion"}];

  if(isLoading)return<DashboardLayout><div className="flex items-center justify-center h-screen"><div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin"/></div></DashboardLayout>;

  return (
    <DashboardLayout>
      <div className="h-[calc(100vh-80px)] flex flex-col">
        {/* Toolbar */}
        <div className="flex items-center justify-between px-4 py-2.5 bg-white border-b shrink-0">
          <div className="flex items-center space-x-3">
            <button onClick={()=>router.push(`/dashboard/projects/${projectId}`)} className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100"><ArrowLeftIcon className="w-5 h-5"/></button>
            <button onClick={()=>setShowFileBrowser(!showFileBrowser)} className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-100" title={showFileBrowser?"Hide files":"Show files"}>{showFileBrowser?<ChevronDoubleLeftIcon className="w-4 h-4"/>:<ChevronDoubleRightIcon className="w-4 h-4"/>}</button>
            <div><h2 className="text-sm font-semibold text-gray-900">{project?.name||"Editor"}</h2><p className="text-xs text-gray-400">{activeFile?.filename||"No file"} • {isSaving?"Saving...":"✓ Saved"}</p></div>
          </div>
          <div className="flex items-center space-x-2">
            <button onClick={()=>setShowTemplateModal(true)} className="px-3 py-1.5 text-xs border rounded-lg hover:bg-gray-50"><FolderIcon className="w-3.5 h-3.5 inline mr-1"/>Template</button>
            <div className="flex bg-gray-100 rounded-lg p-0.5">
              <button onClick={()=>{setViewMode("code");setIsFullscreenPreview(false)}} className={cn("px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1",viewMode==="code"?"bg-white shadow-sm text-gray-900":"text-gray-500")}><CodeBracketIcon className="w-3.5 h-3.5"/>Code</button>
              <button onClick={()=>setViewMode("preview")} className={cn("px-3 py-1.5 rounded-md text-xs font-medium flex items-center gap-1",viewMode==="preview"?"bg-white shadow-sm text-gray-900":"text-gray-500")}><EyeIcon className="w-3.5 h-3.5"/>Preview</button>
            </div>
            {viewMode==="preview"&&<button onClick={()=>setIsFullscreenPreview(!isFullscreenPreview)} className="p-1.5 rounded-lg text-gray-400 hover:text-gray-600" title={isFullscreenPreview?"Exit fullscreen":"Fullscreen"}>{isFullscreenPreview?<ArrowsPointingInIcon className="w-4 h-4"/>:<ArrowsPointingOutIcon className="w-4 h-4"/>}</button>}
            <button onClick={handleCompile} disabled={isCompiling} className="px-3 py-1.5 bg-emerald-600 text-white rounded-lg text-xs font-medium hover:bg-emerald-700 disabled:opacity-50 flex items-center gap-1">{isCompiling?<ArrowPathIcon className="w-3.5 h-3.5 animate-spin"/>:<PlayIcon className="w-3.5 h-3.5"/>}Compile</button>
            <div className="relative">
              <button onClick={()=>setShowDownloadMenu(!showDownloadMenu)} className="px-3 py-1.5 bg-primary-600 text-white rounded-lg text-xs font-medium hover:bg-primary-700 flex items-center gap-1"><DocumentArrowDownIcon className="w-3.5 h-3.5"/>Download</button>
              {showDownloadMenu&&(
                <>
                  <div className="fixed inset-0 z-10" onClick={()=>setShowDownloadMenu(false)}/>
                  <div className="absolute right-0 mt-2 w-52 bg-white rounded-xl shadow-xl border py-2 z-20">
                    <div className="px-3 py-1.5 text-xs text-gray-400 font-medium uppercase">Download Format</div>
                    <button onClick={()=>handleDownload('tex')} className="w-full px-3 py-2.5 text-left text-xs hover:bg-gray-50 flex items-center gap-3"><DocumentTextIcon className="w-4 h-4 text-gray-500"/><div><p className="font-medium text-gray-900">LaTeX Source (.tex)</p><p className="text-gray-400">Editable source code</p></div></button>
                    <button onClick={()=>handleDownload('pdf')} className="w-full px-3 py-2.5 text-left text-xs hover:bg-gray-50 flex items-center gap-3"><DocumentIcon className="w-4 h-4 text-red-500"/><div><p className="font-medium text-gray-900">PDF Document (.pdf)</p><p className="text-gray-400">Ready to print & share</p></div></button>
                    <button onClick={()=>handleDownload('docx')} className="w-full px-3 py-2.5 text-left text-xs hover:bg-gray-50 flex items-center gap-3"><DocumentIcon className="w-4 h-4 text-blue-500"/><div><p className="font-medium text-gray-900">Word Document (.docx)</p><p className="text-gray-400">Edit in Microsoft Word</p></div></button>
                    <div className="border-t border-gray-100 my-1"/>
                    <button onClick={()=>handleDownload('zip')} className="w-full px-3 py-2.5 text-left text-xs hover:bg-gray-50 flex items-center gap-3"><ArchiveBoxIcon className="w-4 h-4 text-yellow-500"/><div><p className="font-medium text-gray-900">ZIP Package (.zip)</p><p className="text-gray-400">All project files</p></div></button>
                  </div>
                </>
              )}
            </div>
            <button onClick={()=>setShowAIPanel(!showAIPanel)} className={cn("px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1",showAIPanel?"bg-accent-600 text-white":"border text-gray-600 hover:bg-gray-50")}><SparklesIcon className="w-3.5 h-3.5"/>AI</button>
          </div>
        </div>

        {/* Main */}
        <div className="flex flex-1 overflow-hidden">
          {showFileBrowser&&(
            <div className="w-60 border-r bg-gray-50/50 flex flex-col shrink-0">
              <div className="px-3 py-2.5 border-b bg-white flex items-center justify-between"><span className="text-xs font-semibold text-gray-700 uppercase">Files</span><button onClick={()=>{setShowNewFileInput(true);setNewFileFolder("")}} className="p-1 rounded-md hover:bg-gray-100"><DocumentPlusIcon className="w-4 h-4 text-gray-500"/></button></div>
              {showNewFileInput&&(<div className="p-2 border-b bg-white space-y-1.5"><input type="text" value={newFileName} onChange={e=>setNewFileName(e.target.value)} onKeyDown={e=>{if(e.key==="Enter")handleCreateFile();if(e.key==="Escape")setShowNewFileInput(false)}} placeholder="filename.tex" className="w-full px-2 py-1.5 border rounded-md text-xs" autoFocus/><div className="flex items-center gap-1"><select value={newFileFolder} onChange={e=>setNewFileFolder(e.target.value)} className="flex-1 px-2 py-1 border rounded-md text-xs"><option value="">Root</option>{folderNames.map(f=><option key={f} value={f}>{f}/</option>)}</select><button onClick={handleCreateFile} className="px-2 py-1 bg-primary-600 text-white rounded-md text-xs">Add</button><button onClick={()=>setShowNewFileInput(false)} className="p-1 text-gray-400"><XMarkIcon className="w-3.5 h-3.5"/></button></div></div>)}
              <div className="flex-1 overflow-y-auto py-1">
                {files.length===0?<div className="text-center py-12 px-4"><FolderIcon className="w-10 h-10 text-gray-300 mx-auto"/><p className="text-xs text-gray-400 mt-2">No files</p><button onClick={()=>setShowTemplateModal(true)} className="mt-3 text-xs text-primary-600 font-medium">Initialize →</button></div>:<>
                  {fileStructure.files.map(file=><div key={file.id} onClick={()=>handleFileSelect(file)} className={cn("flex items-center px-3 py-1.5 mx-1 rounded-md cursor-pointer group text-xs",activeFile?.id===file.id?"bg-primary-100 text-primary-700 font-medium":"text-gray-600 hover:bg-gray-100")}><span className="truncate flex-1">{getFileIcon(file.file_type)} {file.filename}</span><button onClick={e=>{e.stopPropagation();handleDeleteFile(file.id)}} className="opacity-0 group-hover:opacity-100 p-0.5 rounded hover:bg-red-100 text-gray-400 hover:text-red-500"><TrashIcon className="w-3 h-3"/></button></div>)}
                  {Object.entries(fileStructure.folders).map(([fn,fl]:[string,any])=><div key={fn}><button onClick={()=>toggleFolder(fn)} className="flex items-center w-full px-3 py-1.5 text-xs font-medium text-gray-600 hover:bg-gray-100">{expandedFolders.has(fn)?<ChevronDownIcon className="w-3 h-3 mr-1"/>:<ChevronRightIcon className="w-3 h-3 mr-1"/>}{expandedFolders.has(fn)?<FolderOpenIcon className="w-4 h-4 mr-1.5 text-yellow-500"/>:<FolderIcon className="w-4 h-4 mr-1.5 text-yellow-500"/>}{fn}<span className="ml-auto text-gray-400 text-xs">{fl.length}</span></button>{expandedFolders.has(fn)&&fl.map((file:ProjectFile)=><div key={file.id} onClick={()=>handleFileSelect(file)} className={cn("flex items-center pl-8 pr-3 py-1.5 mx-1 rounded-md cursor-pointer group text-xs",activeFile?.id===file.id?"bg-primary-100 text-primary-700":"text-gray-600 hover:bg-gray-100")}><span className="truncate flex-1">{getFileIcon(file.file_type)} {file.filename}</span><button onClick={e=>{e.stopPropagation();handleDeleteFile(file.id)}} className="opacity-0 group-hover:opacity-100 p-0.5 rounded hover:bg-red-100 text-gray-400 hover:text-red-500"><TrashIcon className="w-3 h-3"/></button></div>)}</div>)}</>}
              </div>
              <div className="px-3 py-1.5 border-t bg-white text-xs text-gray-400">{files.length} file{files.length!==1?'s':''}</div>
            </div>
          )}

          <div className="flex-1 overflow-hidden">
            {viewMode==="code"?activeFile?<CodeMirror value={fileContent} onChange={handleContentChange} extensions={[latexExtension]} theme={oneDark} height="100%" className="h-full text-sm" basicSetup={{lineNumbers:true,foldGutter:true,autocompletion:true,bracketMatching:true,closeBrackets:true,tabSize:2}}/>:<div className="flex items-center justify-center h-full bg-gray-50"><div className="text-center"><FolderIcon className="w-16 h-16 text-gray-300 mx-auto"/><h3 className="text-lg font-semibold text-gray-700 mt-4">No File Selected</h3><button onClick={()=>setShowTemplateModal(true)} className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-lg text-sm">Choose Template</button></div></div>:<div className={cn("h-full flex justify-center",isFullscreenPreview?"p-0 bg-white":"bg-gray-300 p-4")}><div className={cn("bg-white shadow-2xl flex-1 rounded-lg overflow-hidden",isFullscreenPreview?"max-w-full shadow-none rounded-none":"max-w-4xl")}>{pdfUrl?<iframe src={pdfUrl} className="w-full h-full border-0" title="Preview" sandbox="allow-same-origin allow-scripts"/>:<div className="flex items-center justify-center h-full"><div className="text-center"><DocumentTextIcon className="w-20 h-20 text-gray-300 mx-auto"/><h3 className="text-lg font-semibold text-gray-600 mt-4">No Preview</h3><p className="text-sm text-gray-400 mt-1">Click Compile to generate preview</p><button onClick={handleCompile} disabled={isCompiling} className="mt-4 px-6 py-2.5 bg-emerald-600 text-white rounded-lg text-sm font-medium hover:bg-emerald-700 disabled:opacity-50 flex items-center gap-2 mx-auto">{isCompiling?<ArrowPathIcon className="w-4 h-4 animate-spin"/>:<PlayIcon className="w-4 h-4"/>}{isCompiling?"Compiling...":"Compile Preview"}</button></div></div>}</div></div>}
          </div>

          {showAIPanel&&<div className="w-72 border-l bg-white flex flex-col shrink-0"><div className="px-4 py-3 border-b flex items-center justify-between"><h3 className="text-sm font-semibold"><SparklesIcon className="w-4 h-4 inline mr-2 text-accent-500"/>AI Assistant</h3><button onClick={()=>setShowAIPanel(false)} className="p-1 rounded hover:bg-gray-100 text-gray-400"><XMarkIcon className="w-4 h-4"/></button></div><div className="p-3 border-b"><p className="text-xs font-medium text-gray-500 mb-2 uppercase">Quick Actions</p><div className="space-y-0.5">{quickActions.map(a=><button key={a.label} onClick={()=>setAiPrompt(a.prompt)} className="w-full text-left px-2 py-1.5 text-xs text-gray-600 hover:bg-gray-50 hover:text-primary-600 rounded-md">{a.label}</button>)}</div></div><div className="flex-1 overflow-y-auto p-3 space-y-2">{chatHistory.map((m,i)=><div key={i} className={cn("p-2.5 rounded-xl text-xs max-w-[85%]",m.role==="user"?"bg-primary-100 ml-auto":"bg-gray-100")}>{m.content}</div>)}{chatHistory.length===0&&<div className="text-center py-16"><SparklesIcon className="w-8 h-8 text-gray-200 mx-auto"/><p className="text-xs text-gray-400 mt-3">Ask AI to write sections...</p></div>}</div><div className="p-3 border-t bg-gray-50/50"><div className="flex items-center gap-2"><textarea value={aiPrompt} onChange={e=>setAiPrompt(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();handleAIGenerate()}}} placeholder="Write introduction..." rows={2} className="flex-1 px-3 py-2 border rounded-xl text-xs resize-none bg-white"/><button onClick={handleAIGenerate} disabled={isGenerating||!aiPrompt.trim()} className="p-2.5 bg-accent-600 text-white rounded-xl disabled:opacity-50">{isGenerating?<ArrowPathIcon className="w-4 h-4 animate-spin"/>:<PaperAirplaneIcon className="w-4 h-4"/>}</button></div></div></div>}
        </div>

        {showTemplateModal&&<div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50" onClick={()=>setShowTemplateModal(false)}><div className="bg-white rounded-2xl shadow-2xl p-6 w-full max-w-lg max-h-[70vh] overflow-y-auto" onClick={e=>e.stopPropagation()}><div className="flex items-center justify-between mb-4"><h3 className="text-lg font-semibold">Choose Template</h3><button onClick={()=>setShowTemplateModal(false)} className="p-1 rounded-lg hover:bg-gray-100"><XMarkIcon className="w-5 h-5"/></button></div><div className="space-y-2"><button onClick={()=>handleInitFromTemplate("")} className="w-full p-4 text-left border-2 border-dashed border-gray-300 rounded-xl hover:border-primary-300"><p className="font-medium">Blank Project</p><p className="text-xs text-gray-500">Start with basic article</p></button>{templates.map(t=><button key={t.id} onClick={()=>handleInitFromTemplate(t.id)} className="w-full p-4 text-left border rounded-xl hover:border-primary-300"><div className="flex justify-between"><div><p className="font-medium">{t.name}</p><p className="text-xs text-gray-500">{t.description}</p></div><span className="text-xs px-2 py-0.5 bg-gray-100 rounded-full">{t.category}</span></div></button>)}</div></div></div>}

        <div className="flex items-center justify-between px-4 py-1.5 bg-gray-900 text-gray-400 text-xs shrink-0"><span>{activeFile?.filename||"No file"} | {fileContent.split('\n').length} lines</span><span className={cn(isSaving?"text-yellow-400":"text-green-400")}>{isSaving?"Saving...":"✓ Saved"}</span></div>
      </div>
    </DashboardLayout>
  );
}