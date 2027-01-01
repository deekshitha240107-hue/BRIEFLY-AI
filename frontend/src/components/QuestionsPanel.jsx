export default function QuestionsPanel({
  questions,
  onUpdateQuestion,
  onGenerateBrief,
  refining,
}) {
  const answeredCount = questions.filter(
    (q) => q.answer.trim().length > 0 && !q.deferred
  ).length
  const deferredCount = questions.filter((q) => q.deferred).length

  return (
    <div className="surface-card" id="questions-panel">
      <div className="card-header">
        <div>
          <h3 className="card-title">Prioritized Clarification Questions</h3>
          <p className="card-subtitle">
            Sorted by impact on scope, cost, architecture, and delivery risk.
            Answer what you know, or defer items to keep them visibly open.
          </p>
        </div>
        <span className="badge badge-neutral">
          {answeredCount}/{questions.length} answered
          {deferredCount > 0 ? ` · ${deferredCount} deferred` : ''}
        </span>
      </div>

      {questions.length === 0 ? (
        <div className="empty-state">
          No open clarification questions were returned. You can proceed
          directly to generating the draft brief.
        </div>
      ) : (
        <div className="questions-list">
          {questions.map((q, index) => (
            <div
              key={q.id}
              className={`question-row ${q.deferred ? 'deferred' : ''}`}
            >
              <div className="question-header">
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  <span className="badge badge-neutral">Q{index + 1}</span>
                  <span className={`badge priority-${q.priority}`}>
                    {q.priority.toUpperCase()} IMPACT
                  </span>
                  <span className="badge badge-inferred">{q.linked_gap}</span>
                </div>
                <button
                  type="button"
                  className="btn btn-ghost btn-xs"
                  onClick={() =>
                    onUpdateQuestion(q.id, { deferred: !q.deferred })
                  }
                >
                  {q.deferred ? 'Resume Question' : 'Decide Later'}
                </button>
              </div>

              <div className="question-text">{q.question}</div>
              {q.why_it_matters && (
                <div className="question-why">
                  <strong>Why this matters:</strong> {q.why_it_matters}
                </div>
              )}

              {!q.deferred && (
                <textarea
                  className="answer-textarea"
                  value={q.answer}
                  onChange={(e) =>
                    onUpdateQuestion(q.id, { answer: e.target.value })
                  }
                  placeholder="Write your clarification here (leave blank if still unknown)..."
                  aria-label={`Answer to question ${index + 1}`}
                />
              )}
            </div>
          ))}
        </div>
      )}

      <div className="workspace-actions no-print">
        <div className="loading-hint">
          {refining ? (
            <>
              <span className="spinner" />
              <span>Assembling traceable draft brief…</span>
            </>
          ) : (
            <span>
              Unanswered and deferred questions stay visible inside the brief.
            </span>
          )}
        </div>
        <button
          type="button"
          className="btn btn-primary"
          onClick={onGenerateBrief}
          disabled={refining}
          id="btn-generate-brief"
        >
          {refining ? 'Generating Brief…' : 'Generate Refined Brief →'}
        </button>
      </div>
    </div>
  )
}
