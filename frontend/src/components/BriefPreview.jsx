import { useState } from 'react'
import { downloadServerPdf } from '../api'
import {
  buildBriefMarkdown,
  downloadBriefMarkdown,
  exportBriefClientPdf,
} from '../utils/pdfExport'

function BriefListBlock({ title, items, emptyText, full = false, caution = false, tag = null }) {
  return (
    <div className={`brief-block ${full ? 'full' : ''} ${caution ? 'caution' : ''}`}>
      <h4>
        <span>{title}</span>
        {tag && <span className="badge badge-neutral">{tag}</span>}
      </h4>
      {items && items.length > 0 ? (
        <ul className="brief-list">
          {items.map((item, idx) => (
            <li key={idx}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="brief-empty">{emptyText || 'None specified yet.'}</p>
      )}
    </div>
  )
}

export default function BriefPreview({ brief, onEditAnswers }) {
  const [copied, setCopied] = useState(false)
  const [pdfBusy, setPdfBusy] = useState(false)

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(buildBriefMarkdown(brief))
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      // Clipboard API fallback ignored silently
    }
  }

  const handlePdfExport = async () => {
    setPdfBusy(true)
    try {
      await downloadServerPdf(brief)
    } catch {
      // Instant paginated client-side PDF fallback (works offline/cold-start)
      exportBriefClientPdf(brief)
    } finally {
      setPdfBusy(false)
    }
  }

  const improvement = brief.clarity_score_after - brief.clarity_score_before

  return (
    <div className="surface-card" id="brief-preview">
      <div className="brief-toolbar">
        <div>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap', marginBottom: 8 }}>
            <span className="badge badge-unclear">{brief.status_label}</span>
            <span className="score-delta">
              Clarity {brief.clarity_score_before} → {brief.clarity_score_after}/100
              {improvement > 0 ? ` (+${improvement})` : ''}
            </span>
          </div>
          <h3 className="card-title">{brief.project_title}</h3>
          <p className="card-subtitle">Generated {brief.generated_at}</p>
        </div>

        <div className="brief-actions no-print">
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={handlePdfExport}
            disabled={pdfBusy}
            id="btn-download-pdf"
          >
            {pdfBusy ? 'Preparing PDF…' : 'Download PDF'}
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => downloadBriefMarkdown(brief)}
          >
            Download .md
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={handleCopy}
          >
            {copied ? '✓ Copied' : 'Copy Markdown'}
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={onEditAnswers}
          >
            Refine Further
          </button>
        </div>
      </div>

      <div className="brief-block full">
        <h4>1. Executive Overview</h4>
        <p style={{ fontSize: '0.94rem', color: 'var(--text)', lineHeight: 1.65 }}>
          {brief.executive_overview}
        </p>
      </div>

      <div className="brief-sections-grid">
        <BriefListBlock title="2. Objectives" items={brief.objectives} />
        <BriefListBlock title="3. Target Users & Roles" items={brief.target_users} />
        <BriefListBlock title="4. In-Scope Deliverables" items={brief.in_scope} />
        <BriefListBlock
          title="5. Out of Scope / Deferred"
          items={brief.out_of_scope}
          emptyText="No exclusions recorded yet."
        />
        <BriefListBlock
          title="6. Confirmed Functional Requirements"
          items={brief.confirmed_functional_requirements}
          full
        />
        <BriefListBlock
          title="7. Non-Functional Considerations"
          items={brief.non_functional_considerations}
        />
        <BriefListBlock title="8. Constraints" items={brief.constraints} />
        <BriefListBlock
          title="9. Assumptions Requiring Approval"
          items={brief.assumptions_requiring_approval}
          emptyText="No pending unapproved assumptions."
          caution={brief.assumptions_requiring_approval?.length > 0}
          tag="Needs sign-off"
        />
        <BriefListBlock
          title="10. Unresolved Questions & Open Items"
          items={brief.unresolved_questions}
          emptyText="All clarification questions addressed."
          caution={brief.unresolved_questions?.length > 0}
          tag="Open"
        />
        <BriefListBlock
          title="11. Suggested Technology Direction"
          items={brief.suggested_tech_direction}
          tag="AI Suggestion"
        />
        <BriefListBlock
          title="12. Expected Outcomes & Success Criteria"
          items={brief.expected_outcomes}
        />

        {brief.decision_history?.length > 0 && (
          <div className="brief-block full">
            <h4>
              <span>13. Review & Decision History</span>
              <span className="badge badge-neutral">
                {brief.decision_history.length} records
              </span>
            </h4>
            <div style={{ overflowX: 'auto' }}>
              <table className="history-table">
                <thead>
                  <tr>
                    <th>Action</th>
                    <th>Item</th>
                    <th>Decision / Note</th>
                  </tr>
                </thead>
                <tbody>
                  {brief.decision_history.map((entry, idx) => (
                    <tr key={idx}>
                      <td>
                        <span className="badge badge-neutral">{entry.action}</span>
                      </td>
                      <td style={{ fontWeight: 600, color: 'var(--navy)' }}>
                        {entry.item}
                      </td>
                      <td style={{ color: 'var(--text-muted)' }}>{entry.note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
