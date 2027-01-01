export default function HistoryDrawer({
  open,
  projects,
  onClose,
  onLoadProject,
  onDeleteProject,
}) {
  if (!open) return null

  return (
    <div
      className="drawer-backdrop no-print"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Saved project briefs"
    >
      <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h3 className="card-title" style={{ fontSize: '1.1rem' }}>
              Saved Projects
            </h3>
            <p className="card-subtitle" style={{ fontSize: '0.8rem' }}>
              Stored locally in your browser
            </p>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={onClose}
            aria-label="Close drawer"
          >
            ✕
          </button>
        </div>

        <div className="drawer-body">
          {projects.length === 0 ? (
            <div className="empty-state">
              No saved analyses yet. Analyze a project request and it will
              appear here automatically.
            </div>
          ) : (
            projects.map((proj) => (
              <div key={proj.id} className="history-item">
                <div className="history-item-title">
                  {proj.title || 'Untitled Project'}
                </div>
                <div className="history-item-meta">
                  {proj.updatedAt} · Clarity{' '}
                  {proj.brief
                    ? `${proj.analysis.clarity_score} → ${proj.brief.clarity_score_after}`
                    : proj.analysis.clarity_score}
                  /100
                  {proj.brief ? ' · Brief ready' : ' · In review'}
                </div>
                <div className="history-item-actions">
                  <button
                    type="button"
                    className="btn btn-primary btn-xs"
                    onClick={() => onLoadProject(proj)}
                  >
                    Open
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger-ghost btn-xs"
                    onClick={() => onDeleteProject(proj.id)}
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
