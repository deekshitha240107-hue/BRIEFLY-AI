
import { useState } from 'react'
import './App.css'
import { jsPDF } from 'jspdf'
const API_URL = "https://briefly-ai-backend-id01.onrender.com";

function App() {
  const [idea, setIdea] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [answers, setAnswers] = useState({})

  async function handleAnalyze() {
    if (!idea.trim()) {
      alert('Please describe your project idea first!')
      return
    }

    setLoading(true)
    setResult(null)
    setAnswers({})

    try {
      const response = await fetch("https://briefly-ai-backend-id01.onrender.com/analyze",
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ idea })
        }
      )

      if (!response.ok) throw new Error('Analysis failed')

      const data = await response.json()
      setResult(data)

    } catch (error) {
      alert('Unable to analyze. Check your backend.')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  async function handleSubmitAnswers() {
    if (!result) return

    setLoading(true)

    try {
      const response = await fetch('https://briefly-ai-backend-id01.onrender.com/refine',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ idea, answers })
        }
      )

      if (!response.ok) throw new Error('Refinement failed')

      const data = await response.json()

      setResult({
        ...result,
        refined_brief: data.refined_brief
      })

    } catch (error) {
      console.error(error)
      alert('Unable to generate the refined brief!')
    } finally {
      setLoading(false)
    }
  }

  function downloadPDF() {
    const doc = new jsPDF()

    doc.setFontSize(20)
    doc.text('BRIEFLY AI - Project Brief', 20, 20)

    doc.setFontSize(12)

    const text = doc.splitTextToSize(
      result.refined_brief,
      170
    )

    doc.text(text, 20, 40)
    doc.save('BRIEFLY-AI-Project-Brief.pdf')
  }

  return (
    <div className="app">

      {/* Navigation */}
      <nav className="navbar">
        <img
          src="/briefly_AI.webp"
          alt="BRIEFLY AI Logo"
          className="logo"
        />

        <div className="nav-links">
          <a href="#home">Home</a>
          <a href="#features">Features</a>
          <a href="#how-it-works">How It Works</a>
        </div>

        <a href="#workspace" className="nav-button">
          Get Started →
        </a>
      </nav>

      {/* Hero Section */}
      <main id="home">

        <section className="hero">

          <p className="tagline">
            YOUR IDEAS, CLARIFIED BY AI
          </p>

          <h1>
            Turn Unclear Ideas Into
            <span> Clear Project Briefs.</span>
          </h1>

          <p className="description">
            BRIEFLY AI helps you clarify requirements,
            identify missing details and create structured
            project briefs with the power of AI.
          </p>

          <a href="#workspace" className="hero-button">
            Start Building Your Idea →
          </a>

        </section>

        {/* Project Workspace */}
        <section className="workspace" id="workspace">

          <h2>Let's understand your idea.</h2>

          <p>Describe your project in your own words.</p>

          <textarea
            value={idea}
            onChange={(e) => setIdea(e.target.value)}
            placeholder="Describe your project idea here..."
          />

          <button
            className="analyze-button"
            onClick={handleAnalyze}
            disabled={loading}
          >
            {loading ? 'Analyzing...' : 'Analyze My Idea →'}
          </button>

        </section>

        {/* AI Results */}
        {result && (
          <section className="results">

            <h2>AI Requirement Analysis</h2>

            <div className="result-card">
              <h3>✓ Explicit Requirements</h3>
              {result.explicit_requirements.map((item, index) => (
                <p key={index}>{item}</p>
              ))}
            </div>

            <div className="result-card">
              <h3>• Inferred Requirements</h3>
              {result.inferred_requirements.map((item, index) => (
                <p key={index}>{item}</p>
              ))}
            </div>

            <div className="result-card">
              <h3>? Unclear Requirements</h3>
              {result.unclear_requirements.map((item, index) => (
                <p key={index}>{item}</p>
              ))}
            </div>

            <div className="result-card">
              <h3>! Missing Requirements</h3>
              {result.missing_requirements.map((item, index) => (
                <p key={index}>{item}</p>
              ))}
            </div>

            <div className="result-card">
              <h2>Clarification Questions</h2>

              {result.clarification_questions.map((question, index) => (
                <div key={index}>
                  <p>
                    <strong>Q{index + 1}.</strong> {question}
                  </p>

                  <textarea
                    placeholder="Type your answer here..."
                    value={answers[index] || ''}
                    onChange={(e) =>
                      setAnswers({
                        ...answers,
                        [index]: e.target.value
                      })
                    }
                  />
                </div>
              ))}

              <button
                onClick={handleSubmitAnswers}
                disabled={loading}
              >
                {loading ? 'Generating Brief...' : 'Submit Answers'}
              </button>
            </div>

            {result.refined_brief && (
              <div className="result-card">
                <h2>Your Refined Project Brief</h2>

                <div className="refined-brief">
                  {result.refined_brief}
                </div>

                <button onClick={downloadPDF}>
                  Download Project Brief PDF
                </button>
              </div>
            )}

          </section>
        )}

        {/* Features Section */}
        <section className=" features" id="features">

          <p className="section-tag" align ="center" ><b>WHAT WE OFFER </b></p>
          <br></br>
          <h2 align="center">Everything You Need to Clarify Your Ideas</h2>

          <p className="section-description" align="center">
            Transform vague project thoughts into well-defined
            requirements with intelligent AI assistance.
          </p>

          <div className="feature-grid">

            <div className="feature-card">
              <div className="feature-icon" align="center">🔍</div>
              <h3 align="center">Requirement Analysis</h3>
              <p align="center">
                Identify explicit, inferred, unclear and
                missing project requirements.
              </p>
            </div>

            <div className="feature-card">
              <div className="feature-icon" align="center">💬</div>
              <h3 align="center">Smart Clarification</h3>
              <p align="center">
                Get relevant questions that help clarify
                your project expectations.
              </p>
            </div>

            <div className="feature-card">
              <div className="feature-icon" align="center">📄</div>
              <h3 align="center">Project Brief Generation</h3>
              <p align="center">
                Generate structured project briefs and
                download them as PDF documents.
              </p>
              <br></br>
            </div>

          </div>
        </section>

        {/* How It Works */}
        <section className=" how-it-works" id="how-it-works">
        <br></br>
          <p className="section-tag" align="center"><b>SIMPLE WORKFLOW</b></p>
          <br></br>

          <h2 align="center">How BRIEFLY AI Works</h2>

          <div className="steps-grid">

            <div className="step-card">
              <span>01</span>
              <h3 align="center">Describe Your Idea</h3>
              <p align="center">Enter your project idea in your own words.</p>
            </div>

            <div className="step-card">
              <span>02</span>
              <h3 align="center">Clarify Requirements</h3>
              <p align="center">Review AI-generated questions and provide answers.</p>
            </div>

            <div className="step-card">
              <span>03</span>
              <h3  align="center">Get Your Project Brief</h3>
              <p align="center">Generate and download your refined project brief.</p>
            </div>

          </div>
        </section>

      </main>

      {/* Footer */}
      <footer className="footer">
        <h3>BRIEFLY AI</h3>
        <p>Turn Unclear Ideas Into Clear Project Briefs.</p>
        <p>© 2027 BRIEFLY AI | Built by Team ClarityX</p>
      </footer>

    </div>
  )
}

export default App
