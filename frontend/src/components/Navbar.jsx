export default function Navbar({ savedCount, onOpenHistory }) {
  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <a href="#home" className="brand-link" aria-label="Briefly AI Home">
          <img
            src="/briefly_AI.webp"
            alt="Briefly AI"
            className="brand-logo"
          />
        </a>

        <nav className="nav-links" aria-label="Main navigation">
          <a href="#workspace">Workspace</a>
          <a href="#features">Features</a>
          <a href="#how-it-works">Workflow</a>
        </nav>

        <div className="nav-actions">
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onOpenHistory}
            id="btn-open-history"
          >
            Saved ({savedCount})
          </button>
          <a href="#workspace" className="btn btn-primary btn-sm">
            Start Analysis
          </a>
        </div>
      </div>
    </header>
  )
}
