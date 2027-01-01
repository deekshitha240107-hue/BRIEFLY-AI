import { useState } from 'react'

const TAB_CONFIG = [
  {
    key: 'explicit',
    label: 'Explicit',
    desc: 'Directly stated & verified',
    badgeClass: 'badge-explicit',
  },
  {
    key: 'inferred',
    label: 'Assumptions',
    desc: 'AI suggestions to confirm',
    badgeClass: 'badge-inferred',
  },
  {
    key: 'unclear',
    label: 'Unclear',
    desc: 'Ambiguous wording flagged',
    badgeClass: 'badge-unclear',
  },
  {
    key: 'missing',
    label: 'Missing',
    desc: 'Gaps absent from request',
    badgeClass: 'badge-missing',
  },
]

export default function AnalysisPanel({
  analysis,
  items,
  onUpdateItem,
  onAddItem,
}) {
  const [activeTab, setActiveTab] = useState('explicit')
  const [editingId, setEditingId] = useState(null)
  const [editTitle, setEditTitle] = useState('')
  const [editDetail, setEditDetail] = useState('')

  const [newTitle, setNewTitle] = useState('')
  const [newCategory, setNewCategory] = useState('Feature')
  const [newStatus, setNewStatus] = useState('explicit')

  const counts = {
    explicit: items.filter((i) => i.status === 'explicit').length,
    inferred: items.filter((i) => i.status === 'inferred').length,
    unclear: items.filter((i) => i.status === 'unclear').length,
    missing: items.filter((i) => i.status === 'missing').length,
  }

  const reviewedCount = items.filter((i) => i.review_state !== 'pending').length
  const visibleItems = items.filter((i) => i.status === activeTab)

  const startEdit = (item) => {
    setEditingId(item.id)
    setEditTitle(item.title)
    setEditDetail(item.detail || '')
  }

  const saveEdit = (item) => {
    if (!editTitle.trim()) return
    onUpdateItem(item.id, {
      title: editTitle.trim(),
      detail: editDetail.trim(),
      review_state: 'edited',
    })
    setEditingId(null)
  }

  const handleAdd = (e) => {
    e.preventDefault()
    if (!newTitle.trim()) return
    onAddItem({
      title: newTitle.trim(),
      category: newCategory.trim() || 'General',
      status: newStatus,
    })
    setNewTitle('')
    setActiveTab(newStatus)
  }

  const scoreClass =
    analysis.clarity_score >= 70
      ? 'high'
      : analysis.clarity_score < 45
        ? 'low'
        : ''

  return (
    <div className="surface-card" id="analysis-panel">
      <div className="summary-grid">
        <div>
          <span className="badge badge-neutral" style={{ marginBottom: 10 }}>
            AI First-Pass Analysis — Review Required
          </span>
          <h3 className="card-title">{analysis.project_title}</h3>
          <p className="card-subtitle" style={{ marginBottom: 12 }}>
            {analysis.summary}
          </p>
          <p style={{ fontSize: '0.84rem', color: 'var(--text-subtle)' }}>
            Human review progress: <strong>{reviewedCount}</strong> of{' '}
            <strong>{items.length}</strong> items reviewed. Confirm, edit, or
            reject suggestions before generating the brief.
          </p>
        </div>

        <div className="clarity-meter-box">
          <div className="clarity-meter-top">
            <span className="clarity-label">Initial Clarity Score</span>
            <span className="clarity-value">
              {analysis.clarity_score}
              <span>/100</span>
            </span>
          </div>
          <div className="progress-track">
            <div
              className={`progress-fill ${scoreClass}`}
              style={{ width: `${analysis.clarity_score}%` }}
            />
          </div>
          <div className="dimension-pills">
            {analysis.dimension_coverage.map((dim) => (
              <span
                key={dim.dimension}
                className={`dim-pill ${dim.covered ? 'covered' : 'missing'}`}
              >
                {dim.covered ? '✓' : '○'} {dim.dimension}
              </span>
            ))}
          </div>
        </div>
      </div>

      {analysis.validation_warnings?.length > 0 && (
        <div className="status-banner warning" style={{ marginTop: 18 }}>
          <div>
            <strong>Anti-hallucination check triggered:</strong>{' '}
            {analysis.validation_warnings.join(' ')}
          </div>
        </div>
      )}

      <div className="stats-row" style={{ marginTop: 22 }} role="tablist">
        {TAB_CONFIG.map((tab) => (
          <button
            key={tab.key}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.key}
            className={`stat-tab ${activeTab === tab.key ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.key)}
            id={`tab-${tab.key}`}
          >
            <div className="stat-tab-label">
              <span>{tab.label}</span>
              <span className={`badge ${tab.badgeClass}`}>{tab.key}</span>
            </div>
            <div className="stat-tab-count">{counts[tab.key]}</div>
            <div className="stat-tab-desc">{tab.desc}</div>
          </button>
        ))}
      </div>

      <div className="req-list">
        {visibleItems.length === 0 ? (
          <div className="empty-state">
            No items currently classified as <strong>{activeTab}</strong>.
          </div>
        ) : (
          visibleItems.map((item) => {
            const isEditing = editingId === item.id
            const rowStateClass =
              item.review_state === 'rejected'
                ? 'rejected'
                : item.review_state === 'confirmed' ||
                    item.review_state === 'edited'
                  ? 'confirmed'
                  : ''

            return (
              <div key={item.id} className={`req-row ${rowStateClass}`}>
                <div className="req-body">
                  <div className="req-meta">
                    <span className="badge badge-neutral">{item.category}</span>
                    {item.source === 'rule' && (
                      <span className="badge badge-unclear">Rule Check</span>
                    )}
                    {item.source === 'user' && (
                      <span className="badge badge-explicit">Added by You</span>
                    )}
                    {item.evidence_verified && item.status === 'explicit' && (
                      <span className="badge badge-explicit">
                        ✓ Quote Verified
                      </span>
                    )}
                    {item.review_state !== 'pending' && (
                      <span
                        className={`badge ${
                          item.review_state === 'rejected'
                            ? 'badge-missing'
                            : 'badge-explicit'
                        }`}
                      >
                        {item.review_state === 'confirmed'
                          ? 'Confirmed'
                          : item.review_state === 'edited'
                            ? 'Edited & Confirmed'
                            : 'Rejected'}
                      </span>
                    )}
                  </div>

                  {isEditing ? (
                    <div className="inline-edit-form">
                      <input
                        className="text-input"
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        placeholder="Requirement title"
                      />
                      <input
                        className="text-input"
                        value={editDetail}
                        onChange={(e) => setEditDetail(e.target.value)}
                        placeholder="Additional detail (optional)"
                      />
                      <div style={{ display: 'flex', gap: 8 }}>
                        <button
                          type="button"
                          className="btn btn-primary btn-xs"
                          onClick={() => saveEdit(item)}
                        >
                          Save & Confirm
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-xs"
                          onClick={() => setEditingId(null)}
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  ) : (
                    <>
                      <div className="req-title">{item.title}</div>
                      {item.detail && (
                        <div className="req-detail">{item.detail}</div>
                      )}
                      {item.evidence_quote && (
                        <div className="evidence-quote">
                          “{item.evidence_quote}”
                        </div>
                      )}
                      {item.validation_note && (
                        <div className="validation-note">
                          {item.validation_note}
                        </div>
                      )}
                    </>
                  )}
                </div>

                {!isEditing && (
                  <div className="req-actions no-print">
                    <button
                      type="button"
                      className={`btn btn-xs ${
                        item.review_state === 'confirmed' ||
                        item.review_state === 'edited'
                          ? 'btn-success-active'
                          : 'btn-secondary'
                      }`}
                      onClick={() =>
                        onUpdateItem(item.id, {
                          review_state:
                            item.review_state === 'confirmed'
                              ? 'pending'
                              : 'confirmed',
                        })
                      }
                    >
                      {item.review_state === 'confirmed'
                        ? '✓ Confirmed'
                        : 'Confirm'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary btn-xs"
                      onClick={() => startEdit(item)}
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      className={`btn btn-xs ${
                        item.review_state === 'rejected'
                          ? 'btn-danger-active'
                          : 'btn-danger-ghost'
                      }`}
                      onClick={() =>
                        onUpdateItem(item.id, {
                          review_state:
                            item.review_state === 'rejected'
                              ? 'pending'
                              : 'rejected',
                        })
                      }
                    >
                      {item.review_state === 'rejected' ? 'Restore' : 'Reject'}
                    </button>
                  </div>
                )}
              </div>
            )
          })
        )}
      </div>

      <form className="add-req-bar no-print" onSubmit={handleAdd}>
        <input
          className="text-input"
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          placeholder="Add a missing requirement manually..."
          aria-label="New requirement title"
        />
        <select
          className="text-input"
          value={newCategory}
          onChange={(e) => setNewCategory(e.target.value)}
          aria-label="Requirement category"
        >
          <option value="Feature">Feature</option>
          <option value="User Role">User Role</option>
          <option value="Platform">Platform</option>
          <option value="Security">Security</option>
          <option value="Payment">Payment</option>
          <option value="Constraint">Constraint</option>
          <option value="Goal">Goal</option>
        </select>
        <select
          className="text-input"
          value={newStatus}
          onChange={(e) => setNewStatus(e.target.value)}
          aria-label="Requirement status"
        >
          <option value="explicit">Explicit</option>
          <option value="inferred">Assumption</option>
          <option value="unclear">Unclear</option>
          <option value="missing">Missing</option>
        </select>
        <button type="submit" className="btn btn-secondary btn-sm">
          + Add Item
        </button>
      </form>
    </div>
  )
}
