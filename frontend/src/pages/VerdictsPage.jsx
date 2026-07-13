import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getRankedVerdicts } from '../services/eventService';

const VerdictsPage = () => {
  const [verdicts, setVerdicts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    const fetchVerdicts = async () => {
      try {
        const data = await getRankedVerdicts();
        setVerdicts(data);
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to load verdicts. Please try again.');
      } finally {
        setLoading(false);
      }
    };
    fetchVerdicts();
  }, []);

  const formatText = (text) => {
    return text.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
  };

  if (loading) {
    return (
      <div className="page-container">
        <h1>Verdicts</h1>
        <div className="state-message">Loading ranked verdicts...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-container">
        <h1>Verdicts</h1>
        <div className="state-message error">{error}</div>
      </div>
    );
  }

  if (verdicts.length === 0) {
    return (
      <div className="page-container">
        <h1>Verdicts</h1>
        <div className="state-message empty">
          <p>No verdicts have been recorded yet.</p>
          <p>Event verdicts will appear here once the President analyzes them.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      <h1>Event Rankings</h1>
      <p style={{ color: '#666', marginBottom: '24px' }}>
        Advisory ranking of analyzed events. The President makes the final decision.
      </p>

      <div className="verdict-list">
        {verdicts.map((v) => (
          <div key={v.verdict_id} className="verdict-rank-card">
            <div className="verdict-rank-header">
              <div className="rank-badge">#{v.rank}</div>
              <div className="verdict-title-section">
                <h2>{v.event_title}</h2>
                <div className="verdict-meta">
                  <span className="badge category">{formatText(v.event_category)}</span>
                  <span className="badge mode">{formatText(v.event_mode)}</span>
                  <span className="badge scope">{formatText(v.event_scope)}</span>
                </div>
              </div>
              <div className="verdict-score-section">
                <div className="final-score">Score: {v.final_score.toFixed(2)} / 100</div>
                <div className="feasibility-level">{v.feasibility_level}</div>
              </div>
            </div>

            {v.tie_breaker_used !== 'None' && (
              <div className="tie-break-alert">
                <strong>Tie-breaker applied:</strong> {v.tie_breaker_used}
              </div>
            )}

            <div className="score-grid">
              <div className="score-item">
                <label>Council Support</label>
                <div className="score-val">{v.council_support_score.toFixed(2)}/25</div>
              </div>
              <div className="score-item">
                <label>Volunteer Coverage</label>
                <div className="score-val">{v.volunteer_score.toFixed(2)}/25</div>
              </div>
              <div className="score-item">
                <label>Calendar Suitability</label>
                <div className="score-val">{v.calendar_score.toFixed(2)}/20</div>
              </div>
              <div className="score-item">
                <label>Venue Readiness</label>
                <div className="score-val">{v.venue_score.toFixed(2)}/15</div>
              </div>
              <div className="score-item">
                <label>Cost Practicality</label>
                <div className="score-val">{v.cost_score.toFixed(2)}/15</div>
              </div>
            </div>

            <div className="verdict-sections">
              {v.positive_factors?.length > 0 && (
                <div className="section positive">
                  <h4>Positive Factors</h4>
                  <ul>
                    {v.positive_factors.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                </div>
              )}
              {v.concerns?.length > 0 && (
                <div className="section concerns">
                  <h4>Concerns</h4>
                  <ul>
                    {v.concerns.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
              )}
              {v.missing_requirements?.length > 0 && (
                <div className="section missing">
                  <h4>Missing Requirements</h4>
                  <ul>
                    {v.missing_requirements.map((m, i) => <li key={i}>{m}</li>)}
                  </ul>
                </div>
              )}
              {v.suggestions?.length > 0 && (
                <div className="section suggestions">
                  <h4>Suggestions</h4>
                  <ul>
                    {v.suggestions.map((s, i) => <li key={i}>{s}</li>)}
                  </ul>
                </div>
              )}
            </div>

            <div className="verdict-footer">
              <div className="analysis-info">
                <p>{v.advisory_conclusion}</p>
                <small>Analyzed by {v.analyzed_by_name} on {new Date(v.analyzed_at).toLocaleDateString()} (Rule v{v.rule_version})</small>
                
                <div className="ai-verdict-section" style={{ marginTop: '16px', padding: '12px', backgroundColor: '#f9f9f9', borderRadius: '4px', borderLeft: '3px solid #00bcd4' }}>
                  <h5 style={{ margin: '0 0 8px 0', color: '#333' }}>AI Verdict</h5>
                  {v.ai_verdict_status === 'generated' && v.ai_verdict ? (
                    <>
                      <p style={{ margin: '0 0 8px 0', fontStyle: 'italic', fontSize: '0.85em', color: '#666' }}>
                        AI-generated advisory interpretation based on the deterministic analysis.
                      </p>
                      <p style={{ margin: 0, whiteSpace: 'pre-wrap', fontSize: '0.9em', color: '#444' }}>{v.ai_verdict}</p>
                    </>
                  ) : v.ai_verdict_status === 'disabled' ? (
                    <p style={{ margin: 0, fontStyle: 'italic', fontSize: '0.85em', color: '#888' }}>AI Verdict is disabled. The deterministic analysis remains the official system result.</p>
                  ) : v.ai_verdict_status === 'unavailable' ? (
                    <p style={{ margin: 0, fontStyle: 'italic', fontSize: '0.85em', color: '#888' }}>AI Verdict is currently unavailable. The deterministic analysis remains available.</p>
                  ) : v.ai_verdict_status === 'invalid_response' ? (
                    <p style={{ margin: 0, fontStyle: 'italic', fontSize: '0.85em', color: '#888' }}>An AI response was rejected because it did not preserve the deterministic analysis.</p>
                  ) : null}
                </div>
              </div>
              <button 
                className="btn-view-details"
                onClick={() => navigate(`/events/${v.event_id}`)}
              >
                View Event Details
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default VerdictsPage;
