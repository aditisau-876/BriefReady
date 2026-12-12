import React, { useEffect, useMemo, useState } from "react";
import {
  Activity, ArrowDown, ArrowRight, BadgeCheck, BookOpen, Check, CheckCircle2, Download,
  ChevronDown, CircleHelp, Clipboard, ClipboardCheck, Clock3, Copy, FileText,
  Fingerprint, Flag, HelpCircle, Layers3, LockKeyhole, MessageCircle, PanelLeft,
  Plus, RefreshCw, Send, ShieldCheck, Sparkles, Target, Upload, WandSparkles, Save, FolderOpen,
  X, AlertCircle, Menu, Settings2, ExternalLink, ListChecks, Zap
} from "lucide-react";
import { api } from "./api";
import WorkspaceDialog from "./WorkspaceDialog";
import { deleteProject, exportWorkspace, importWorkspace, listSavedProjects, saveProject } from "./workspaceStore";

const SAMPLE = "I need a modern website for my bakery. It should be quick and look premium. I want customers to see our products and contact us. We already have a logo.";
const statusLabel = { confirmed: "Confirmed", unclear: "Unclear", missing: "Missing" };
const typeLabel = (s="") => s.replaceAll("_"," ").replace(/\b\w/g, c => c.toUpperCase());
const safe = (v) => String(v ?? "");
const fmt = (v) => safe(v).replaceAll("_"," ");

function App() {
  const [source, setSource] = useState(SAMPLE);
  const [projectType, setProjectType] = useState("auto");
  const [mode, setMode] = useState("ml");
  const [tone, setTone] = useState("professional");
  const [analysis, setAnalysis] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("confirmed");
  const [activeView, setActiveView] = useState("overview");
  const [reply, setReply] = useState("");
  const [mergeResult, setMergeResult] = useState(null);
  const [merging, setMerging] = useState(false);
  const [copied, setCopied] = useState("");
  const [editedTitle, setEditedTitle] = useState("");
  const [briefEdits, setBriefEdits] = useState({});
  const [mobileNav, setMobileNav] = useState(false);
  const [savedProjects, setSavedProjects] = useState([]);
  const [currentProjectId, setCurrentProjectId] = useState(null);
  const [showProjects, setShowProjects] = useState(false);

  useEffect(() => { setSavedProjects(listSavedProjects()); }, []);

  const projectSnapshot = (id, name) => ({
    id, name, source, projectType, mode, tone, analysis, reply, mergeResult,
    editedTitle, briefEdits,
  });

  const saveCurrentProject = () => {
    if (!source.trim() && !analysis) {
      setError("Add a client request before saving a project.");
      return;
    }
    const proposedName = analysis?.brief?.title || "Untitled project";
    const name = currentProjectId
      ? (savedProjects.find((project) => project.id === currentProjectId)?.name || proposedName)
      : (window.prompt("Name this project", proposedName) || "").trim();
    if (!name) return;
    const id = currentProjectId || (window.crypto?.randomUUID?.() || `br_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`);
    try {
      saveProject(projectSnapshot(id, name));
      setCurrentProjectId(id);
      setSavedProjects(listSavedProjects());
      setError("");
      setCopied("saved");
      window.setTimeout(() => setCopied(""), 1600);
    } catch (e) { setError(e.message); }
  };

  const openSavedProject = (project) => {
    if ((analysis || (source.trim() && source !== SAMPLE)) && !window.confirm("Open another project? Save your current changes first if you want to keep them.")) return;
    setCurrentProjectId(project.id);
    setSource(project.source || "");
    setProjectType(project.projectType || "auto");
    setMode(project.mode || "ml");
    setTone(project.tone || "professional");
    setAnalysis(project.analysis || null);
    setReply(project.reply || "");
    setMergeResult(project.mergeResult || null);
    setEditedTitle(project.editedTitle || project.analysis?.brief?.title || "");
    setBriefEdits(project.briefEdits || {});
    setError("");
    setActiveView("overview");
    setShowProjects(false);
  };

  const startNewProject = () => {
    if ((analysis || (source.trim() && source !== SAMPLE)) && !window.confirm("Start a new project? Save your current changes first if you want to keep them.")) return;
    setCurrentProjectId(null);
    setSource(""); setProjectType("auto"); setMode("ml"); setTone("professional");
    setAnalysis(null); setReply(""); setMergeResult(null); setEditedTitle("");
    setBriefEdits({}); setError(""); setActiveView("overview"); setActiveTab("confirmed");
    setShowProjects(false);
  };

  const removeSavedProject = (project) => {
    if (!window.confirm(`Delete saved project “${project.name}” from this browser?`)) return;
    deleteProject(project.id);
    setSavedProjects(listSavedProjects());
    if (currentProjectId === project.id) setCurrentProjectId(null);
  };

  const exportSavedWorkspace = () => {
    downloadText(JSON.stringify(exportWorkspace(), null, 2), "briefready-workspace-backup.json", "application/json;charset=utf-8");
  };

  const importSavedWorkspace = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) {
      setError("Workspace backup is too large. Maximum supported size is 10 MB.");
      event.target.value = "";
      return;
    }
    try {
      const parsed = JSON.parse(await file.text());
      const merged = importWorkspace(parsed);
      setSavedProjects(merged);
      setError("");
    } catch (e) { setError(e.message || "Could not import this workspace backup."); }
    finally { event.target.value = ""; }
  };

  useEffect(() => { api.health().then(setHealth).catch(() => setHealth(null)); }, []);

  const items = analysis?.items || [];
  const confirmed = items.filter(x => x.status === "confirmed" && x.validation === "passed");
  const unclear = items.filter(x => x.status !== "confirmed" || x.validation !== "passed");
  const missing = analysis?.gaps?.filter(x => x.status === "missing") || [];
  const blocking = analysis?.gaps?.filter(x => x.blocking) || [];
  const settled = analysis?.readiness?.settled ?? 0;
  const total = analysis?.readiness?.total ?? 0;
  const percent = analysis?.readiness?.percentage ?? 0;
  const questions = analysis?.questions || [];
  const blockingQuestions = questions.filter(q => q.blocking);
  const otherQuestions = questions.filter(q => !q.blocking);
  const briefTitle = editedTitle || analysis?.brief?.title || "Project brief";

  const runAnalysis = async () => {
    if (!source.trim()) { setError("Paste the client's request first."); return; }
    setLoading(true); setError(""); setMergeResult(null); setReply("");
    try {
      const result = await api.analyze({ text: source, project_type: projectType, mode, tone });
      setAnalysis(result); setEditedTitle(result.brief?.title || ""); setBriefEdits({});
      setActiveView("overview"); setActiveTab("confirmed");
    } catch (e) { setError(e.message); }
    finally { setLoading(false); }
  };

  const mergeReply = async () => {
    if (!reply.trim() || !analysis) return;
    setMerging(true); setError("");
    try {
      const extractedUnresolved = [
        ...(analysis.brief?.to_be_confirmed || []),
        ...(analysis.items || []).filter(x => x.status !== "confirmed" || x.validation !== "passed")
      ];
      const gapPlaceholders = (analysis.gaps || [])
        .filter(g => g.status !== "settled")
        .map(g => ({
          id: `gap_${g.field}`,
          category: "gap",
          field: g.field,
          value: `${g.label} not specified`,
          status: "missing",
          evidence: { quote: "", source: "none" },
          validation: "missing_evidence",
          blocking: Boolean(g.blocking)
        }));
      const unique = [...new Map(
        [...extractedUnresolved, ...gapPlaceholders].map(x => [x.id, x])
      ).values()];
      const result = await api.merge({
        original_text: source,
        reply_text: reply,
        unresolved_items: unique,
        existing_items: analysis.items || [],
        tone, mode
      });
      setMergeResult(result);
      setBriefEdits({});
      setAnalysis(prev => ({
        ...prev,
        items: result.items || prev.items,
        gaps: result.gaps || prev.gaps,
        questions: result.questions || prev.questions,
        readiness: result.readiness || prev.readiness,
        brief: result.brief || prev.brief
      }));
      setActiveView("changes");
    } catch (e) { setError(e.message); }
    finally { setMerging(false); }
  };

  const makeBriefText = () => {
    if (!analysis) return "";
    const lines = [`# ${briefTitle}`, "", `**Project type:** ${typeLabel(analysis.project_type)}`, "", "## Confirmed requirements"];
    (analysis.brief?.confirmed_requirements || confirmed).forEach(x => {
      const edited = briefEdits[x.id] !== undefined && briefEdits[x.id] !== x.value;
      lines.push(`- **${typeLabel(x.field)}:** ${briefEdits[x.id] ?? x.value}${edited ? " (manually edited; not source-verified)" : ""} — Evidence: “${x.evidence?.quote || ""}”`);
    });
    lines.push("", "## To be confirmed");
    (analysis.brief?.to_be_confirmed || unclear).forEach(x => lines.push(`- **${typeLabel(x.field)}:** To be confirmed${x.evidence?.quote ? ` — Context: “${x.evidence.quote}”` : ""}`));
    lines.push("", "## Open decisions");
    (analysis.gaps || []).filter(g => g.status !== "settled").forEach(g => lines.push(`- [ ] ${g.label}${g.blocking ? " (Blocking)" : ""}`));
    lines.push("", "_Machine-assisted. Verify all details with the client before sending._");
    return lines.join("\n");
  };
  const makeQuestionsText = () => {
    const all = [...blockingQuestions, ...otherQuestions];
    return all.map((q,i) => `${i+1}. ${q.question}\n${(q.options || []).map((o,j)=>`   ${String.fromCharCode(65+j)}) ${o}`).join("\n")}`).join("\n\n");
  };
  const copyText = async (text, label) => {
    try { await navigator.clipboard.writeText(text); setCopied(label); setTimeout(() => setCopied(""), 1800); }
    catch { setError("Clipboard access was blocked by your browser."); }
  };
  const downloadText = (text, filename, mime = "text/markdown;charset=utf-8") => {
    const blob = new Blob([text], { type: mime });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  };
  const formatQuestions = () => {
    const q = makeQuestionsText();
    if (tone === "whatsapp") return `Hi! Just wanted to confirm a few things before we get started 😊\n\n${q}\n\nThanks!`;
    if (tone === "casual") return `Hey! A few quick questions so I can get the brief right:\n\n${q}\n\nThanks!`;
    if (tone === "hinglish") return `Hi! Kaam start karne se pehle kuch details confirm karni thi:\n\n${q}\n\nThanks!`;
    return `Hello,\n\nTo make sure the project brief is accurate, could you please clarify the following points?\n\n${q}\n\nThank you.`;
  };
  const selectedItems = activeTab === "confirmed" ? confirmed : activeTab === "unclear" ? unclear : missing;
  const nav = [
    ["overview","Overview",Layers3], ["brief","Project brief",FileText],
    ["questions","Questions",MessageCircle], ["changes","Reply merge",RefreshCw]
  ];

  return <div className="app-shell">
    <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>
      <div className="brand"><div className="brand-mark"><Fingerprint size={21}/></div><div><strong>BriefReady</strong><span>CLIENT BRIEF WORKSPACE</span></div><button className="mobile-close" onClick={()=>setMobileNav(false)}><X size={18}/></button></div>
      <div className="workspace-label">WORKSPACE</div>
      <nav className="side-nav">{nav.map(([id,label,Icon])=><button key={id} className={activeView===id?"nav-item active":"nav-item"} onClick={()=>{setActiveView(id);setMobileNav(false)}}><Icon size={17}/><span>{label}</span>{id==="changes" && mergeResult && <i className="nav-dot"/>}</button>)}</nav>
      <div className="sidebar-bottom">
        <div className="privacy-card"><div className="privacy-icon"><ShieldCheck size={17}/></div><div><b>Evidence-first by design</b><p>Facts stay tied to client words. No silent assumptions.</p></div></div>
        <div className="backend-status"><span className={`status-dot ${health?.status==="ok"?"online":""}`}/><span>{health?.status==="ok"?"Backend connected":"Backend not connected"}</span><button title="Refresh connection" onClick={()=>api.health().then(setHealth).catch(()=>setHealth(null))}><RefreshCw size={13}/></button></div>
        <div className="sidebar-foot">BRIEFREADY <span>•</span> PRIVATE SESSION</div>
      </div>
    </aside>
    {mobileNav && <div className="mobile-scrim" onClick={()=>setMobileNav(false)}/>}
    <main className="main-area">
      <header className="topbar"><button className="menu-button" onClick={()=>setMobileNav(true)}><Menu size={19}/></button><div className="crumb">Workspace <span>/</span> <b>{nav.find(x=>x[0]===activeView)?.[1] || "Overview"}</b></div><div className="topbar-right"><span className="session-pill"><span/> Local workspace</span><button className="secondary-button topbar-action" onClick={()=>setShowProjects(true)}><FolderOpen size={14}/> Projects ({savedProjects.length})</button><button className="secondary-button topbar-action" onClick={saveCurrentProject}><Save size={14}/> {copied==="saved"?"Saved":"Save project"}</button><div className="avatar">BR</div></div></header>
      <div className="page-wrap">
        <section className="page-heading"><div><div className="eyebrow"><Sparkles size={13}/> EVIDENCE-LED PROJECT CLARITY</div><h1>{activeView==="overview"?"Turn vague requests into clear briefs.":activeView==="brief"?"Your project brief.":activeView==="questions"?"Close the decision gaps.":"Keep every client decision traceable."}</h1><p>{activeView==="overview"?"Extract only what the client actually said. Identify what is unclear, what is missing, and what to ask next.":activeView==="brief"?"A shareable brief built from verified client statements—not assumptions.":activeView==="questions"?"Prioritised questions help you get the answers before work begins.":"Paste the client's reply to update unresolved decisions and record what changed."}</p></div><div className="heading-badge"><ShieldCheck size={15}/> No invented facts</div></section>

        {error && <div className="error-banner"><AlertCircle size={17}/><span>{error}</span><button onClick={()=>setError("")}><X size={16}/></button></div>}
        {analysis?.warnings?.length>0 && <div className="warning-banner"><AlertCircle size={16}/><div>{analysis.warnings.map((w,i)=><p key={i}>{w}</p>)}</div></div>}

        {activeView==="overview" && <div className="workspace-grid">
          <section className="panel source-panel">
            <div className="panel-head"><div className="panel-title"><div className="panel-icon purple"><FileText size={17}/></div><div><h2>Client's original request</h2><p>Source text · read-only evidence reference</p></div></div><span className="source-lock"><LockKeyhole size={12}/> Source</span></div>
            <div className="source-body"><textarea value={source} onChange={e=>{setSource(e.target.value);setReply("");if(analysis){setAnalysis(null);setMergeResult(null);setBriefEdits({});setEditedTitle("");}}} placeholder="Paste the client's WhatsApp message, email, or project request here..." spellCheck="false"/><div className="source-meta"><span>{source.length.toLocaleString()} characters</span><span>Max 15,000 characters (backend limit)</span></div></div>
            <div className="analysis-controls"><div className="control-row"><label>Project type</label><select value={projectType} onChange={e=>{setProjectType(e.target.value);setAnalysis(null);setMergeResult(null);setReply("");setBriefEdits({});}}><option value="auto">Auto-detect</option><option value="website">Website</option><option value="mobile_app">Mobile app</option><option value="logo">Logo / Branding</option><option value="video">Video</option><option value="content_writing">Content writing</option><option value="general">Other / General</option></select></div>
              <div className="control-row"><label>Analysis mode</label><select value={mode} onChange={e=>{setMode(e.target.value);setAnalysis(null);setMergeResult(null);setReply("");}}><option value="ml">Hybrid ML + Rules</option><option value="rules">Rules-only fallback</option><option value="ai">Optional AI provider</option></select></div>
              <div className="control-row"><label>Question tone</label><select value={tone} onChange={e=>setTone(e.target.value)}><option value="professional">Professional</option><option value="casual">Casual</option><option value="whatsapp">WhatsApp</option><option value="hinglish">Hinglish intro</option></select></div>
            </div>
            <button className="primary-button analyze-button" onClick={runAnalysis} disabled={loading || !source.trim()}>{loading?<><span className="spinner"/> Analysing request...</>:<><WandSparkles size={17}/> Analyse client request <ArrowRight size={16}/></>}</button>
            <div className="source-foot"><LockKeyhole size={12}/> Analysis is sent to your backend. Projects are saved locally only when you choose Save project.</div>
          </section>

          <section className="results-column">
            {!analysis ? <div className="empty-state"><div className="empty-art"><div className="empty-art-circle"><Target size={31}/></div><span className="spark s1">✦</span><span className="spark s2">✧</span></div><h2>Your evidence workspace is ready</h2><p>Paste a client request and run analysis. BriefReady will validate source quotes, surface missing decisions, and prepare the questions you need to ask.</p><div className="empty-steps"><div><span>01</span> Extract client-stated details</div><div><span>02</span> Validate every evidence quote</div><div><span>03</span> Find gaps and prioritise questions</div></div><button className="text-button" onClick={()=>setSource(SAMPLE)}>Load sample request <ArrowRight size={14}/></button></div> :
            <>
              <div className="readiness-card"><div className="readiness-top"><div><div className="eyebrow">START-READINESS GATE</div><h2>{settled} of {total} <span>blocking decisions settled</span></h2></div><div className="readiness-ring" style={{"--progress":`${percent*3.6}deg`}}><div><b>{percent}%</b><small>ready</small></div></div></div><div className="progress-track"><div style={{width:`${percent}%`}}/></div><div className="readiness-foot"><span><span className="tiny-dot green"/> {settled} settled</span><span><span className="tiny-dot amber"/> {Math.max(total-settled,0)} still open</span><span className="readiness-label">{analysis.readiness?.label || "Needs clarification"}</span></div></div>
              <div className="stats-grid"><button className={`stat-card stat-confirmed ${activeTab==="confirmed"?"chosen":""}`} onClick={()=>setActiveTab("confirmed")}><span className="stat-top"><CheckCircle2 size={16}/> CONFIRMED</span><b>{confirmed.length}</b><small>Evidence validated</small></button><button className={`stat-card stat-unclear ${activeTab==="unclear"?"chosen":""}`} onClick={()=>setActiveTab("unclear")}><span className="stat-top"><CircleHelp size={16}/> UNCLEAR</span><b>{unclear.length}</b><small>Needs review</small></button><button className={`stat-card stat-missing ${activeTab==="missing"?"chosen":""}`} onClick={()=>setActiveTab("missing")}><span className="stat-top"><Flag size={16}/> MISSING</span><b>{missing.length}</b><small>Not specified</small></button></div>
              <div className="panel findings-panel"><div className="findings-head"><div><h2>Evidence findings</h2><p>Every confirmed item must pass literal quote validation.</p></div><div className="tab-switch">{["confirmed","unclear","missing"].map(t=><button key={t} className={activeTab===t?"selected":""} onClick={()=>setActiveTab(t)}>{statusLabel[t]}</button>)}</div></div>
                {selectedItems.length===0?<div className="no-items"><Check size={17}/>{activeTab==="confirmed"?"No confirmed items yet.":activeTab==="unclear"?"No unclear items found.":"No missing checklist items found."}</div>:<div className="finding-list">{selectedItems.map((item,i)=>{const isGap=activeTab==="missing";return <div className="finding" key={item.id || item.field+i}><div className={`finding-mark ${activeTab}`}>{isGap?<Flag size={14}/>:activeTab==="confirmed"?<Check size={14}/>:<CircleHelp size={14}/>}</div><div className="finding-content"><div className="finding-title"><b>{typeLabel(item.field || item.label)}</b><span className={`mini-status ${activeTab}`}>{statusLabel[activeTab]}</span>{item.blocking && <span className="blocking-tag">Blocking</span>}</div><p>{isGap?"Not specified in the original request.":item.value}</p>{item.evidence?.quote && <blockquote><span>“</span>{item.evidence.quote}<span>”</span><small><BadgeCheck size={11}/> Exact source quote · {item.validation==="passed"?"Validated":"Needs validation"}</small></blockquote>}{isGap && <small className="gap-hint">Decision gap detected by the project checklist</small>}</div></div>})}</div>}
              </div>
              <div className="next-actions"><div><b>Next step</b><p>{questions.length?`${questions.length} clarification questions are ready to send.`:"Review your brief and confirm the remaining details."}</p></div><button className="secondary-button" onClick={()=>setActiveView("questions")}>View questions <ArrowRight size={15}/></button></div>
            </>}
          </section>
        </div>}

        {activeView==="brief" && <section className="panel full-panel">
          {!analysis?<div className="empty-inline"><FileText size={25}/><h3>No brief generated yet</h3><p>Analyse a client request first to create an evidence-backed brief.</p><button className="primary-button" onClick={()=>setActiveView("overview")}>Go to analysis</button></div>:<>
            <div className="panel-head"><div className="panel-title"><div className="panel-icon purple"><BookOpen size={17}/></div><div><h2>Editable project brief</h2><p>Only validated confirmed items appear as facts.</p></div></div><div className="button-row"><button className="secondary-button" onClick={()=>copyText(makeBriefText(),"brief")}>{copied==="brief"?<Check size={15}/>:<Copy size={15}/>} {copied==="brief"?"Copied":"Copy Markdown"}</button><button className="secondary-button" onClick={()=>downloadText(makeBriefText(), "briefready-project-brief.md")}><Download size={15}/> Download .md</button></div></div>
            <div className="brief-editor"><div className="brief-document"><div className="doc-kicker">BRIEFREADY · PROJECT DOCUMENT</div><input className="brief-title-input" value={briefTitle} onChange={e=>setEditedTitle(e.target.value)}/><div className="doc-meta"><span>{typeLabel(analysis.project_type)}</span><span>Evidence-led brief</span><span>{new Date().toLocaleDateString()}</span></div>
              <div className="doc-section"><h3><span className="section-dot green"/> Confirmed requirements</h3>{(analysis.brief?.confirmed_requirements || confirmed).length===0?<p className="doc-muted">No confirmed requirements. Do not treat unclear items as facts.</p>:(analysis.brief?.confirmed_requirements || confirmed).map((x,i)=><div className="doc-requirement" key={x.id}><b>{typeLabel(x.field)}</b><textarea className="brief-edit-field" rows="2" value={briefEdits[x.id] ?? x.value} onChange={e=>setBriefEdits(v=>({...v,[x.id]:e.target.value}))}/>{briefEdits[x.id] !== undefined && briefEdits[x.id] !== x.value && <small className="gap-hint">Manually edited — this wording is not verified against the client source.</small>}<blockquote>“{x.evidence?.quote}”</blockquote></div>)}</div>
              <div className="doc-section"><h3><span className="section-dot amber"/> To be confirmed</h3>{(analysis.brief?.to_be_confirmed || unclear).length===0?<p className="doc-muted">No unresolved extracted items.</p>:(analysis.brief?.to_be_confirmed || unclear).map(x=><div className="todo-row" key={x.id}><CircleHelp size={15}/><div><b>{typeLabel(x.field)}</b><p>{x.value}</p></div><span>To be confirmed</span></div>)}</div>
              <div className="doc-section"><h3><span className="section-dot grey"/> Decision checklist</h3>{(analysis.gaps || []).map(g=><div className="check-row" key={g.field}><span className={g.status==="settled"?"check-square done":"check-square"}>{g.status==="settled"&&<Check size={11}/>}</span><span>{g.label}</span>{g.blocking&&<small>Blocking</small>}</div>)}</div>
              <div className="doc-disclaimer"><ShieldCheck size={15}/> Machine-assisted. Verify all details with the client before sending.</div></div>
              <aside className="brief-side"><div className="side-note"><ShieldCheck size={18}/><b>Assumption Firewall</b><p>Unverified details are kept separate. Proposed options are never silently added to the brief.</p></div><div className="side-note"><Fingerprint size={18}/><b>Evidence traceability</b><p>Each confirmed requirement includes the exact client quote used to support it.</p></div><button className="primary-button block-button" onClick={()=>copyText(makeBriefText(),"brief")}>{copied==="brief"?<Check size={16}/>:<Clipboard size={16}/>} Copy brief</button></aside>
            </div>
          </>}
        </section>}

        {activeView==="questions" && <section className="panel full-panel">
          {!analysis?<div className="empty-inline"><MessageCircle size={25}/><h3>Questions appear after analysis</h3><p>Run an analysis to generate prioritised clarification questions.</p><button className="primary-button" onClick={()=>setActiveView("overview")}>Go to analysis</button></div>:<>
            <div className="panel-head"><div className="panel-title"><div className="panel-icon amber"><MessageCircle size={17}/></div><div><h2>Client clarification questions</h2><p>Blocking decisions first · generated from gaps and vague terms</p></div></div><button className="secondary-button" onClick={()=>copyText(formatQuestions(),"questions")}>{copied==="questions"?<Check size={15}/>:<Copy size={15}/>} {copied==="questions"?"Copied":"Copy questions"}</button></div>
            <div className="question-summary"><div><b>{blockingQuestions.length} blocking</b><span>Must clarify before starting</span></div><div><b>{otherQuestions.length} non-blocking</b><span>Can be confirmed later</span></div><div><b>{questions.length} total</b><span>Questions to send</span></div></div>
            {questions.length===0?<div className="no-items"><CheckCircle2 size={17}/>No clarification questions returned by the backend.</div>:<div className="question-list">{[...blockingQuestions,...otherQuestions].map((q,i)=><div className="question-card" key={q.id}><div className="q-number">{String(i+1).padStart(2,"0")}</div><div className="q-body"><div className="q-tags"><span className={q.blocking?"blocking-tag":"optional-tag"}>{q.blocking?"Blocking":"Non-blocking"}</span><span>{typeLabel(q.field)}</span></div><h3>{q.question}</h3>{q.options?.length>0&&<div className="option-list">{q.options.map((o,j)=><div key={j}><b>{String.fromCharCode(65+j)}</b>{o}</div>)}</div>}</div></div>)}</div>}
            <div className="message-composer"><div className="composer-head"><div><b><Send size={15}/> Ready-to-send message</b><p>Question tone: {typeLabel(tone)}</p></div><button className="secondary-button" onClick={()=>copyText(formatQuestions(),"message")}>{copied==="message"?<Check size={14}/>:<Copy size={14}/>} Copy message</button></div><pre>{formatQuestions() || "Your questions will appear here after analysis."}</pre></div>
          </>}
        </section>}

        {activeView==="changes" && <section className="panel full-panel">
          {!analysis?<div className="empty-inline"><RefreshCw size={25}/><h3>Reply Merge workspace</h3><p>Analyse the original client request first. Then paste their answers here.</p><button className="primary-button" onClick={()=>setActiveView("overview")}>Go to analysis</button></div>:<>
            <div className="panel-head"><div className="panel-title"><div className="panel-icon blue"><RefreshCw size={17}/></div><div><h2>Reply Merge</h2><p>Paste the client's response to update open decisions—no integrations needed.</p></div></div><span className="source-lock"><LockKeyhole size={12}/> Manual review</span></div>
            <div className="merge-flow"><div className="merge-step done"><span>1</span><b>Original request</b><small>Analysed</small></div><ArrowRight size={16}/><div className="merge-step active"><span>2</span><b>Client reply</b><small>Paste response</small></div><ArrowRight size={16}/><div className="merge-step"><span>3</span><b>Brief v2</b><small>Review changes</small></div></div>
            <label className="field-label">Client's reply</label><textarea className="reply-input" value={reply} onChange={e=>setReply(e.target.value)} placeholder="Paste the client's answers here... Example: We need 5 pages. Our team will provide all text and images."/>
            <div className="merge-actions"><span>Only explicit answers with matching evidence can update an open item.</span><button className="primary-button" onClick={mergeReply} disabled={merging||!reply.trim()}>{merging?<><span className="spinner"/> Merging...</>:<><RefreshCw size={16}/> Merge client reply</>}</button></div>
            {mergeResult && <div className="merge-result"><div className="merge-result-head"><div><CheckCircle2 size={18}/><b>Reply processed</b></div><span>Change log · v2</span></div><div className="merge-stats"><div><b>{mergeResult.updated_items?.length||0}</b><small>Updated items</small></div><div><b>{mergeResult.unchanged_items?.length||0}</b><small>Still unresolved</small></div><div><b>{mergeResult.change_log?.length||0}</b><small>Recorded changes</small></div></div>{mergeResult.change_log?.length>0&&<div className="change-list">{mergeResult.change_log.map((c,i)=><div key={i}><span className="change-check"><Check size={13}/></span><div><b>{typeLabel(c.field)}</b><p>{c.before?`${c.before} → `:""}{c.after}</p><small>Source: client reply</small></div></div>)}</div>}{mergeResult.unchanged_items?.length>0&&<div className="still-open"><b>Still needs clarification</b>{mergeResult.unchanged_items.map((x,i)=><p key={i}>{x.item?.value || x.reason}: {x.reason}</p>)}</div>}{mergeResult.warnings?.map((w,i)=><p className="doc-muted" key={i}>{w}</p>)}<button className="secondary-button" onClick={()=>setActiveView("brief")}>Review updated brief <ArrowRight size={14}/></button></div>}
          </>}
        </section>}

        <footer className="page-footer"><span>© 2026 BriefReady</span><span><ShieldCheck size={13}/> Evidence first. Human approved.</span><span>Built for freelancers & small teams</span></footer>
      </div>
    </main>
    {showProjects && <WorkspaceDialog projects={savedProjects} onClose={()=>setShowProjects(false)} onNew={startNewProject} onOpen={openSavedProject} onDelete={removeSavedProject} onExport={exportSavedWorkspace} onImport={importSavedWorkspace}/>}
  </div>;
}
export default App;
