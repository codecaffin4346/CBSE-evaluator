import React, { useState, useEffect } from 'react'

const GRADES = ['6', '7', '8', '9', '10', '11', '12']
const SUBJECTS = ['Science', 'Maths', 'Physics', 'Chemistry', 'Social Science']

function App() {
  const [selectedGrade, setSelectedGrade] = useState('10')
  const [selectedSubject, setSelectedSubject] = useState('Science')
  const [questions, setQuestions] = useState([])
  const [currentQuestion, setCurrentQuestion] = useState(null)
  const [answer, setAnswer] = useState('')
  const [customQuestion, setCustomQuestion] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [isTeacherMode, setIsTeacherMode] = useState(false)
  const [manualMarks, setManualMarks] = useState({})

  useEffect(() => {
    fetchQuestions()
  }, [selectedGrade, selectedSubject])

  useEffect(() => {
    if (result && result.step_breakdown) {
      const initialMarks = {}
      result.step_breakdown.forEach((s, idx) => {
        initialMarks[idx] = s.marks_awarded
      })
      setManualMarks(initialMarks)
    }
  }, [result])

  const fetchQuestions = async () => {
    try {
      const response = await fetch(`http://localhost:5000/questions/${selectedGrade}/${selectedSubject}`)
      const data = await response.json()
      setQuestions(data)
      if (data.length > 0) setCurrentQuestion(data[0])
    } catch (err) {
      console.error("Failed to fetch questions:", err)
    }
  }

  const handleEvaluate = async () => {
    if (!currentQuestion || !answer) return
    setLoading(true)
    try {
      const response = await fetch('http://localhost:5000/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          grade: selectedGrade,
          subject: selectedSubject,
          q_id: currentQuestion.id,
          answer: answer,
          custom_question: currentQuestion.id === 'custom' ? customQuestion : null
        })
      })
      const data = await response.json()
      setResult(data)
    } catch (err) {
      console.error("Evaluation failed:", err)
    } finally {
      setLoading(false)
    }
  }

  const handleSaveToFlywheel = () => {
    alert("Success: This corrected evaluation has been saved to the training queue for LoRA refinement.")
    // In production, this would POST to a /flywheel/collect endpoint
  }

  const totalManualMarks = Object.values(manualMarks).reduce((a, b) => parseFloat(a) + parseFloat(b), 0)

  return (
    <div className="app-container">
      <header style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', textAlign: 'left'}}>
        <div>
          <h1>AI CBSE Evaluator</h1>
          <p style={{color: 'var(--text-muted)'}}>Smart assessment for Grades 6-12 based on NCERT guidelines.</p>
        </div>
        <div className="toggle-container">
          <span style={{fontSize: '0.8rem', fontWeight: 600, color: isTeacherMode ? 'var(--text-muted)' : 'var(--text-main)'}}>STUDENT</span>
          <label className="switch">
            <input type="checkbox" checked={isTeacherMode} onChange={(e) => setIsTeacherMode(e.target.checked)} />
            <span className="slider"></span>
          </label>
          <span style={{fontSize: '0.8rem', fontWeight: 600, color: isTeacherMode ? 'var(--text-main)' : 'var(--text-muted)'}}>TEACHER</span>
        </div>
      </header>

      <div className="picker-grid">
        <div className="glass-card">
          <div className="input-group">
            <label>Select Grade</label>
            <select value={selectedGrade} onChange={(e) => setSelectedGrade(e.target.value)}>
              {GRADES.map(g => <option key={g} value={g}>Grade {g}</option>)}
            </select>
          </div>
          <div className="input-group">
            <label>Select Subject</label>
            <select value={selectedSubject} onChange={(e) => setSelectedSubject(e.target.value)}>
              {SUBJECTS.map(s => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
        </div>

        <div className="glass-card">
          <div className="input-group">
            <label>Select Question {isTeacherMode && <span className="teacher-tag">Review Mode</span>}</label>
            <select 
              value={currentQuestion?.id || ''} 
              onChange={(e) => {
                if(e.target.value === 'custom') {
                  setCurrentQuestion({id: 'custom', question: 'Custom Question'})
                } else {
                  setCurrentQuestion(questions.find(q => q.id === e.target.value))
                }
              }}
            >
              {questions.map(q => <option key={q.id} value={q.id}>{q.question.substring(0, 50)}...</option>)}
              <option value="custom">➕ Type Your Own Question...</option>
              {questions.length === 0 && <option value="">No questions available</option>}
            </select>
          </div>
          {currentQuestion && currentQuestion.id !== 'custom' && (
            <div style={{marginTop: '1rem', fontStyle: 'italic', color: 'var(--text-main)'}}>
              "{currentQuestion.question}"
            </div>
          )}
          {currentQuestion?.id === 'custom' && (
            <div style={{marginTop: '1.5rem'}}>
              <label style={{fontSize: '0.8rem', opacity: 0.8}}>Enter Custom Question</label>
              <textarea 
                rows="3"
                placeholder="E.g. What is the role of hydrochloric acid in our stomach?"
                style={{marginTop: '0.5rem', minHeight: '60px', fontSize: '0.9rem'}}
                value={customQuestion}
                onChange={(e) => setCustomQuestion(e.target.value)}
              />
            </div>
          )}
        </div>
      </div>

      <div className="glass-card" style={{marginBottom: '3rem'}}>
        <label>Student Answer</label>
        <textarea 
          rows="8" 
          placeholder="Student input would appear here or be typed..."
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
        />
        <button 
          className="btn" 
          style={{marginTop: '1.5rem'}}
          onClick={handleEvaluate}
          disabled={loading || !answer}
        >
          {loading ? 'Evaluating...' : 'Run AI Evaluation'}
        </button>
      </div>

      {result && (
        <div className="result-section">
          <div className="glass-card">
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
              <h2 style={{fontFamily: 'Outfit'}}>
                {isTeacherMode ? 'Teacher Review Panel' : 'Evaluation Result'}
              </h2>
              {isTeacherMode && <span className="teacher-tag">Human-in-the-Loop</span>}
            </div>

            <div className="marks-badge">
              {isTeacherMode ? totalManualMarks.toFixed(1) : result.marks_obtained} 
              <span style={{fontSize: '1rem', color: 'var(--text-muted)'}}> / {result.total_marks || '5'}</span>
            </div>
            
            <div className="feedback-box">
              <strong>{isTeacherMode ? 'AI Generated Feedback:' : 'Examiner Feedback:'}</strong>
              <p style={{marginTop: '0.5rem'}}>{result.feedback}</p>
            </div>

            <div style={{marginTop: '2rem'}}>
              <h3 style={{fontSize: '1.1rem', marginBottom: '1rem'}}>Step-Wise Breakdown</h3>
              {result.step_breakdown?.map((step, idx) => (
                <div key={idx} className="step-item">
                  <div style={{flex: 1}}>
                    <div className="criteria">{step.criteria}</div>
                    <div style={{fontSize: '0.8rem', color: 'var(--text-muted)'}}>{step.comment}</div>
                  </div>
                  {isTeacherMode ? (
                    <input 
                      type="number" 
                      className="mark-input" 
                      step="0.5"
                      value={manualMarks[idx] || 0}
                      onChange={(e) => setManualMarks({...manualMarks, [idx]: e.target.value})}
                    />
                  ) : (
                    <div className="marks-pill">{step.marks_awarded}</div>
                  )}
                </div>
              ))}
            </div>

            {isTeacherMode && (
              <>
                <div className="ideal-answer-box">
                  <strong style={{color: 'var(--secondary)'}}>NCERT Ground Truth / Ideal Answer:</strong>
                  <p style={{marginTop: '0.5rem', fontSize: '0.9rem', whiteSpace: 'pre-line', color: 'var(--text-main)'}}>
                    {currentQuestion?.ideal_answer || "Consult NCERT textbook for ideal response."}
                  </p>
                </div>

                <div style={{marginTop: '1.5rem'}}>
                  <strong style={{color: 'var(--primary)', fontSize: '0.9rem'}}>Required Technical Keywords:</strong>
                  <div className="keywords-container">
                    {currentQuestion?.marking_scheme?.keywords?.map((word, idx) => (
                      <span key={idx} className="keyword-chip">{word}</span>
                    ))}
                    {(!currentQuestion?.marking_scheme?.keywords || currentQuestion.marking_scheme.keywords.length === 0) && (
                      <span style={{fontSize: '0.8rem', color: 'var(--text-muted)'}}>No specific keywords defined.</span>
                    )}
                  </div>
                </div>
              </>
            )}

            {!isTeacherMode && result.improvement_suggestions && (
              <div style={{marginTop: '2rem', padding: '1rem', background: 'rgba(16, 185, 129, 0.05)', borderRadius: '0.75rem', border: '1px solid rgba(16, 185, 129, 0.2)'}}>
                <strong style={{color: 'var(--success)'}}>How to Improve:</strong>
                <p style={{marginTop: '0.5rem', fontSize: '0.9rem'}}>{result.improvement_suggestions}</p>
              </div>
            )}

            {isTeacherMode && (
              <button className="btn save-btn" onClick={handleSaveToFlywheel}>
                Confirm Marks & Save to Training Flywheel
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default App
