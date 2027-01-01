import { useEffect, useMemo, useState } from 'react'
import { analyzeProjectIdea, refineProjectBrief } from './api'
import AnalysisPanel from './components/AnalysisPanel'
import BriefPreview from './components/BriefPreview'
import HistoryDrawer from './components/HistoryDrawer'
import Navbar from './components/Navbar'
import QuestionsPanel from './components/QuestionsPanel'
import { TEST_SCENARIOS } from './data/scenarios'

const STORAGE_KEY = 'briefly_ai_projects_v2'

function flattenItems(analysis) {
  return [
    ...analysis.explicit_requirements,
    ...analysis.inferred_requirements,
    ...analysis.unclear_requirements,
    ...analysis.missing_requirements,
  ]
}

function loadSavedProjects() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

export default function App() {
  const [idea, setIdea] = useState('')
  const [activeProjectId, setActiveProjectId] = useState(null)
  const [analysis, setAnalysis] = useState(null)
  const [items, setItems] = useState([])
  const [questions, setQuestions] = useState([])
  const [brief, setBrief] = useState(null)

  const [analyzing, setAnalyzing] = useState(false)
  const [refining, setRefining] = useState(false)
  const [error, setError] = useState('')

  const [savedProjects, setSavedProjects] = useState(loadSavedProjects)
  const [historyOpen, setHistoryOpen] = useState(false)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(savedProjects.slice(0, 20)))
    } catch {
      // Ignore storage quota errors
    }
  }, [savedProjects])

  const currentStep = useMemo(() => {
    if (brief) return 4
    if (analysis) return 2
    return 1
  }, [analysis, brief])

  const persistProject = (id, nextIdea, nextAnalysis, nextItems, nextQuestions, nextBrief) => {
    const entry = {
      id,
      title: nextAnalysis?.project_title || 'Untitled Project',
      idea: nextIdea,
      analysis: nextAnalysis,
      items: nextItems,
      questions: nextQuestions,
      brief: nextBrief,
      updatedAt: new Date().toLocaleDateString(undefined, {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      }),
    }
    setSavedProjects((prev) => [entry, ...prev.filter((p) => p.id !== id)].slice(0, 20))
  }

  async function handleAnalyze() {
    const cleaned = idea.trim()
    if (cleaned.length < 10) {
      setError('Please describe your project idea in at least 10 characters.')
      return
    }

    setError('')
    setAnalyzing(true)
    setBrief(null)

    try {
      const data = await analyzeProjectIdea(cleaned)
      const nextItems = flattenItems(data)
      const nextQuestions = data.clarification_questions.map((q) => ({
        ...q,
        answer: '',
        deferred: false,
      }))
      const projectId = `proj-${Date.now()}`

      setActiveProjectId(projectId)
      setAnalysis(data)
      setItems(nextItems)
      setQuestions(nextQuestions)
      persistProject(projectId, cleaned, data, nextItems, nextQuestions, null)

      setTimeout(() => {
        document.getElementById('analysis-panel')?.scrollIntoView({ behavior: 'smooth' })
      }, 100)
    } catch (err) {
      setError(err.message || 'Unable to analyze your project right now.')
    } finally {
      setAnalyzing(false)
    }
  }

  function handleUpdateItem(id, patch) {
    setItems((prev) => {
      const updated = prev.map((item) =>
        item.id === id ? { ...item, ...patch } : item
      )
      if (analysis && activeProjectId) {
        persistProject(activeProjectId, idea, analysis, updated, questions, brief)
      }
      return updated
    })
  }

  function handleAddItem({ title, category, status }) {
    const newItem = {
      id: `user-${Date.now()}`,
      title,
      detail: 'Added manually during human review.',
      category,
      status,
      evidence_quote: null,
      evidence_verified: status === 'explicit',
      validation_note: 'Manually entered by reviewer.',
      source: 'user',
      review_state: 'confirmed',
    }
    setItems((prev) => {
      const updated = [newItem, ...prev]
      if (analysis && activeProjectId) {
        persistProject(activeProjectId, idea, analysis, updated, questions, brief)
      }
      return updated
    })
  }

  function handleUpdateQuestion(id, patch) {
    setQuestions((prev) => {
      const updated = prev.map((q) => (q.id === id ? { ...q, ...patch } : q))
      if (analysis && activeProjectId) {
        persistProject(activeProjectId, idea, analysis, items, updated, brief)
      }
      return updated
    })
  }

  async function handleGenerateBrief() {
    if (!analysis) return
    setError('')
    setRefining(true)

    try {
      const payload = {
        idea: idea.trim(),
        project_title: analysis.project_title,
        initial_clarity_score: analysis.clarity_score,
        reviewed_items: items.map((item) => ({
          id: item.id,
          title: item.title,
          detail: item.detail || '',
          category: item.category || 'General',
          status: item.status,
          evidence_quote: item.evidence_quote || null,
          review_state: item.review_state || 'pending',
        })),
        questions: questions.map((q) => ({
          id: q.id,
          question: q.question,
          linked_gap: q.linked_gap || '',
          priority: q.priority,
          answer: q.answer || '',
          deferred: Boolean(q.deferred),
        })),
      }

      const data = await refineProjectBrief(payload)
      setBrief(data)
      if (activeProjectId) {
        persistProject(activeProjectId, idea, analysis, items, questions, data)
      }

      setTimeout(() => {
        document.getElementById('brief-preview')?.scrollIntoView({ behavior: 'smooth' })
      }, 100)
    } catch (err) {
      setError(err.message || 'Unable to generate the refined project brief.')
    } finally {
      setRefining(false)
    }
  }

  function handleLoadProject(proj) {
    setActiveProjectId(proj.id)
    setIdea(proj.idea)
    setAnalysis(proj.analysis)
    setItems(proj.items || flattenItems(proj.analysis))
    setQuestions(proj.questions || [])
    setBrief(proj.brief || null)
    setError('')
    setHistoryOpen(false)
    setTimeout(() => {
      document.getElementById('workspace')?.scrollIntoView({ behavior: 'smooth' })
    }, 80)
  }

  function handleDeleteProject(id) {
    setSavedProjects((prev) => prev.filter((p) => p.id !== id))
    if (activeProjectId === id) {
      setActiveProjectId(null)
    }
  }

  function handleReset() {
    setIdea('')
    setActiveProjectId(null)
    setAnalysis(null)
    setItems([])
    setQuestions([])
    setBrief(null)
    setError('')
  }

  return (
    <div className="app-shell">
      <Navbar
        savedCount={savedProjects.length}
        onOpenHistory={() => setHistoryOpen(true)}
      />

      <main id="home">
        {/* Hero */}
        <section className="hero">
          <div className="container">
            <p className="hero-eyebrow">Team ClarityX · Briefly AI</p>
            <h1>Turn unclear ideas into traceable project briefs.</h1>
            <p className="hero-subtitle">
              Do not let an AI guess what a client means. Briefly AI separates
              confirmed facts from assumptions, flags ambiguous wording, asks
              prioritized questions, and turns approved answers into a structured
              brief.
            </p>
            <div className="hero-actions">
              <a href="#workspace" className="btn btn-primary">
                Analyze a Project Idea →
              </a>
              <a href="#how-it-works" className="btn btn-secondary">
                See How It Works
              </a>
            </div>
            <div className="promise-strip">
              <span className="promise-item">
                <span className="promise-dot" /> Evidence-linked requirements
              </span>
              <span className="promise-item">
                <span className="promise-dot" /> Deterministic ambiguity checks
              </span>
              <span className="promise-item">
                <span className="promise-dot" /> Human-approved brief & PDF export
              </span>
            </div>
          </div>
        </section>

        {/* Guided Workspace */}
        <section className="workspace-section" id="workspace">
          <div className="container">
            <div className="stepper" aria-label="Workflow progress">
              <div className={`step-node ${currentStep === 1 ? 'active' : 'done'}`}>
                <span className="step-num">{currentStep > 1 ? '✓' : '1'}</span>
                <span>Submit Request</span>
              </div>
              <div className="step-divider" />
              <div
                className={`step-node ${
                  currentStep === 2 ? 'active' : currentStep > 2 ? 'done' : ''
                }`}
              >
                <span className="step-num">{currentStep > 2 ? '✓' : '2'}</span>
                <span>Review & Classify</span>
              </div>
              <div className="step-divider" />
              <div
                className={`step-node ${
                  currentStep === 2 ? 'active' : currentStep > 2 ? 'done' : ''
                }`}
              >
                <span className="step-num">{currentStep > 2 ? '✓' : '3'}</span>
                <span>Answer Questions</span>
              </div>
              <div className="step-divider" />
              <div className={`step-node ${currentStep === 4 ? 'active' : ''}`}>
                <span className="step-num">4</span>
                <span>Draft Brief & PDF</span>
              </div>
            </div>

            <div className="surface-card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Describe your project request</h2>
                  <p className="card-subtitle">
                    Paste a client message or rough idea in plain language.
                    Missing details will be surfaced instead of guessed.
                  </p>
                </div>
                {(idea || analysis) && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={handleReset}
                  >
                    Start New
                  </button>
                )}
              </div>

              <label htmlFor="idea-input" className="field-label">
                <span>Project description</span>
                <span className="char-count">{idea.length} / 6000</span>
              </label>

              <textarea
                id="idea-input"
                className="idea-textarea"
                maxLength={6000}
                value={idea}
                onChange={(e) => setIdea(e.target.value)}
                placeholder="Example: I need a modern food-delivery app for local restaurants and customers with easy ordering and live updates..."
              />

              <div className="scenarios-row">
                <div className="scenarios-label">
                  Try a sample scenario (5 domains):
                </div>
                <div className="scenario-chips">
                  {TEST_SCENARIOS.map((scenario) => (
                    <button
                      key={scenario.id}
                      type="button"
                      className="scenario-chip"
                      onClick={() => {
                        setIdea(scenario.prompt)
                        setError('')
                      }}
                    >
                      <span>{scenario.label}</span>
                      <span className="scenario-domain">{scenario.domain}</span>
                    </button>
                  ))}
                </div>
              </div>

              <div className="privacy-note">
                <span aria-hidden="true">🔒</span>
                <span>
                  <strong>Privacy reminder:</strong> Please do not paste API
                  keys, passwords, personal IDs, or confidential client secrets.
                  AI outputs are labeled as drafts until reviewed by a human.
                </span>
              </div>

              {error && (
                <div className="status-banner error" role="alert">
                  <span>⚠</span>
                  <span>{error}</span>
                </div>
              )}

              <div className="workspace-actions">
                <div className="loading-hint">
                  {analyzing ? (
                    <>
                      <span className="spinner" />
                      <span>
                        Extracting requirements & verifying quotes (may take a
                        moment if the server is waking up)…
                      </span>
                    </>
                  ) : (
                    <span>
                      Output separates explicit facts, assumptions, unclear
                      terms, and missing details.
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleAnalyze}
                  disabled={analyzing}
                  id="btn-analyze"
                >
                  {analyzing ? 'Analyzing…' : 'Analyze Request →'}
                </button>
              </div>
            </div>

            {analysis && (
              <div className="results-stack">
                <AnalysisPanel
                  analysis={analysis}
                  items={items}
                  onUpdateItem={handleUpdateItem}
                  onAddItem={handleAddItem}
                />

                <QuestionsPanel
                  questions={questions}
                  onUpdateQuestion={handleUpdateQuestion}
                  onGenerateBrief={handleGenerateBrief}
                  refining={refining}
                />

                {brief && (
                  <BriefPreview
                    brief={brief}
                    onEditAnswers={() =>
                      document
                        .getElementById('questions-panel')
                        ?.scrollIntoView({ behavior: 'smooth' })
                    }
                  />
                )}
              </div>
            )}
          </div>
        </section>

        {/* Features */}
        <section className="info-section" id="features">
          <div className="container">
            <div className="section-header">
              <p className="section-eyebrow">Built for Trust</p>
              <h2>Why teams use Briefly AI instead of generic chat</h2>
              <p>
                A structured, repeatable requirement-discovery workflow that
                keeps uncertainty visible before engineering begins.
              </p>
            </div>
            <div className="three-col-grid">
              <div className="info-card">
                <span className="step-index">01 · GROUNDING</span>
                <h3>Evidence-linked requirements</h3>
                <p>
                  Every explicit item is verified against a verbatim phrase in
                  the original request. Ungrounded items are automatically
                  downgraded to assumptions.
                </p>
              </div>
              <div className="info-card">
                <span className="step-index">02 · CLARITY</span>
                <h3>Deterministic ambiguity checks</h3>
                <p>
                  Vague words like “modern”, “fast”, or “scalable” are flagged
                  alongside missing dimensions such as roles, platform,
                  payments, and timeline.
                </p>
              </div>
              <div className="info-card">
                <span className="step-index">03 · ACCOUNTABILITY</span>
                <h3>Human-in-the-loop sign-off</h3>
                <p>
                  Confirm, edit, or reject every suggestion, answer prioritized
                  questions, and export a formatted draft PDF with full decision
                  history.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* How It Works */}
        <section className="info-section alt" id="how-it-works">
          <div className="container">
            <div className="section-header">
              <p className="section-eyebrow">End-to-End Workflow</p>
              <h2>From raw message to agreed project brief</h2>
              <p>
                Seven transparent steps condensed into one focused discovery
                workspace.
              </p>
            </div>
            <div className="three-col-grid">
              <div className="info-card">
                <span className="step-index">STEP 1</span>
                <h3>Submit & Validate</h3>
                <p>
                  Enter the project idea in everyday language. Rules check
                  coverage across seven core project dimensions and flag vague
                  phrasing.
                </p>
              </div>
              <div className="info-card">
                <span className="step-index">STEP 2</span>
                <h3>Review & Clarify</h3>
                <p>
                  Verify explicit statements, approve or reject AI assumptions,
                  and answer prioritized questions ranked by scope and delivery
                  risk.
                </p>
              </div>
              <div className="info-card">
                <span className="step-index">STEP 3</span>
                <h3>Export & Share</h3>
                <p>
                  Generate a structured draft brief preserving unresolved items,
                  view your clarity score jump, and export as PDF or Markdown.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="footer">
        <div className="container footer-inner">
          <div>
            <h3>BRIEFLY AI</h3>
            <p>From ambiguity to clarity · Turn unclear ideas into agreed briefs.</p>
          </div>
          <p>© 2027 Briefly AI · Built by Team ClarityX</p>
        </div>
      </footer>

      <HistoryDrawer
        open={historyOpen}
        projects={savedProjects}
        onClose={() => setHistoryOpen(false)}
        onLoadProject={handleLoadProject}
        onDeleteProject={handleDeleteProject}
      />
    </div>
  )
}
