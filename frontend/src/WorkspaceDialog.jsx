import React, { useRef } from "react";
import { Download, FolderOpen, Plus, Trash2, Upload, X } from "lucide-react";

function formatDate(timestamp) {
  try { return new Date(timestamp).toLocaleString(); }
  catch { return "Unknown date"; }
}

export default function WorkspaceDialog({
  projects, onClose, onNew, onOpen, onDelete, onExport, onImport,
}) {
  const fileInput = useRef(null);

  return <div className="workspace-modal-backdrop" role="presentation" onMouseDown={(event) => {
    if (event.target === event.currentTarget) onClose();
  }}>
    <section className="workspace-modal" role="dialog" aria-modal="true" aria-labelledby="workspace-modal-title">
      <header className="workspace-modal-head">
        <div><span className="workspace-modal-kicker">LOCAL WORKSPACE</span><h2 id="workspace-modal-title">Your saved projects</h2><p>Projects are stored in this browser. No account is required.</p></div>
        <button className="icon-button" onClick={onClose} aria-label="Close projects"><X size={18}/></button>
      </header>
      <div className="workspace-modal-actions">
        <button className="primary-button" onClick={onNew}><Plus size={15}/> New project</button>
        <button className="secondary-button" onClick={onExport}><Download size={15}/> Export backup</button>
        <button className="secondary-button" onClick={() => fileInput.current?.click()}><Upload size={15}/> Import backup</button>
        <input ref={fileInput} type="file" accept="application/json,.json" hidden onChange={onImport}/>
      </div>
      {projects.length === 0 ? <div className="workspace-empty"><FolderOpen size={27}/><b>No saved projects yet</b><span>Save an analysis to find it here later.</span></div> :
        <div className="saved-project-list">{projects.map((project) => <article className="saved-project-card" key={project.id}>
          <div className="saved-project-main"><span className="saved-project-icon"><FolderOpen size={17}/></span><div><b>{project.name}</b><p>{project.analysis ? `${project.analysis.items?.length || 0} extracted items · ${project.analysis.readiness?.percentage ?? 0}% readiness` : "Draft · not analysed yet"}</p><small>Updated {formatDate(project.updatedAt)}</small></div></div>
          <div className="saved-project-actions"><button className="secondary-button" onClick={() => onOpen(project)}><FolderOpen size={14}/> Open</button><button className="icon-button danger-icon" title="Delete project" aria-label={`Delete ${project.name}`} onClick={() => onDelete(project)}><Trash2 size={15}/></button></div>
        </article>)}</div>}
      <footer className="workspace-modal-foot">Privacy note: saved projects remain in this browser's local storage. Export a backup before clearing browser data or switching devices.</footer>
    </section>
  </div>;
}
