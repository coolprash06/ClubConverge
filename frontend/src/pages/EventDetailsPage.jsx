import React, { useEffect, useState, useContext } from 'react';
import { useParams, Link } from 'react-router-dom';
import { getEventById, getEventResponses, submitVote, submitAvailability, analyzeEvent, getEventVerdict } from '../services/eventService';
import { formatEnumLabel } from '../utils/formatters';
import { AuthContext } from '../context/AuthContext';

const EventDetailsPage = () => {
  const { user } = useContext(AuthContext);
  const { id } = useParams();
  const [event, setEvent] = useState(null);
  const [responses, setResponses] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  const [voteChoice, setVoteChoice] = useState('');
  const [availabilityStatus, setAvailabilityStatus] = useState('');
  const [submittingVote, setSubmittingVote] = useState(false);
  const [submittingAvailability, setSubmittingAvailability] = useState(false);
  const [voteMessage, setVoteMessage] = useState({ text: '', type: '' });
  const [availabilityMessage, setAvailabilityMessage] = useState({ text: '', type: '' });
  
  const [verdict, setVerdict] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analyzeMessage, setAnalyzeMessage] = useState({ text: '', type: '' });

  const loadData = async () => {
    try {
      const eventData = await getEventById(id);
      setEvent(eventData);
      const responsesData = await getEventResponses(id);
      setResponses(responsesData);
      
      if (responsesData.current_user_vote) {
        setVoteChoice(responsesData.current_user_vote.choice);
      }
      if (responsesData.current_user_availability) {
        setAvailabilityStatus(responsesData.current_user_availability.status);
      }
      
      try {
        const verdictData = await getEventVerdict(id);
        setVerdict(verdictData);
      } catch (err) {
        // Suppress 404s gracefully
        setVerdict(null);
      }
      
      setLoading(false);
    } catch (err) {
      setError('Failed to load event details or responses.');
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const handleVoteSubmit = async () => {
    if (!voteChoice) return;
    setSubmittingVote(true);
    setVoteMessage({ text: '', type: '' });
    try {
      await submitVote(id, voteChoice);
      setVoteMessage({ text: 'Vote saved successfully.', type: 'success' });
      const responsesData = await getEventResponses(id);
      setResponses(responsesData);
    } catch (err) {
      setVoteMessage({ text: 'Failed to save vote.', type: 'error' });
    } finally {
      setSubmittingVote(false);
    }
  };

  const handleAvailabilitySubmit = async () => {
    if (!availabilityStatus) return;
    setSubmittingAvailability(true);
    setAvailabilityMessage({ text: '', type: '' });
    try {
      await submitAvailability(id, availabilityStatus);
      setAvailabilityMessage({ text: 'Availability saved successfully.', type: 'success' });
      const responsesData = await getEventResponses(id);
      setResponses(responsesData);
    } catch (err) {
      setAvailabilityMessage({ text: 'Failed to save availability.', type: 'error' });
    } finally {
      setSubmittingAvailability(false);
    }
  };

  const handleAnalyze = async () => {
    setAnalyzing(true);
    setAnalyzeMessage({ text: '', type: '' });
    try {
      const verdictData = await analyzeEvent(id);
      setVerdict(verdictData);
      setAnalyzeMessage({ text: 'Analysis successful.', type: 'success' });
    } catch (err) {
      const msg = err.response?.data?.detail || 'Failed to analyze event.';
      setAnalyzeMessage({ text: msg, type: 'error' });
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <div className="page-container">Loading...</div>;
  if (error) return <div className="page-container" style={{color:'red'}}>{error}</div>;
  if (!event || !responses) return null;

  return (
    <div className="page-container">
      <Link to="/dashboard" style={{display:'inline-block', marginBottom:'16px', textDecoration:'none', color:'#00bcd4'}}>&larr; Back to Dashboard</Link>
      <h2>{event.title}</h2>
      <p><strong>Created by:</strong> {event.creator.full_name}</p>
      
      <div className="event-details-card">
        <div className="event-details-section">
          <p><strong>Description:</strong> {event.description}</p>
          <p><strong>Category:</strong> {formatEnumLabel(event.category)}</p>
          <p><strong>Start Date:</strong> {event.start_date}</p>
          <p><strong>End Date:</strong> {event.end_date}</p>
          <p><strong>Duration:</strong> {event.duration_display}</p>
          <p><strong>Mode:</strong> {event.mode.charAt(0).toUpperCase() + event.mode.slice(1)}</p>
          <p><strong>Scope:</strong> {formatEnumLabel(event.scope)}</p>
        </div>
        
        <div className="event-details-section">
          <p><strong>Total Estimated Cost:</strong> {event.estimated_total_cost} AED</p>
          <p><strong>Sponsor Funding:</strong> {event.sponsor_funding} AED ({event.sponsor_funding_confirmed ? 'Confirmed' : 'Unconfirmed'})</p>
          <p><strong>Net Club Cost:</strong> {event.net_club_cost} AED</p>
        </div>
        
        <div className="event-details-section">
          <p><strong>Venue Status:</strong> {formatEnumLabel(event.venue_status)}</p>
          <p><strong>Volunteers Required:</strong> {event.volunteers_required}</p>
          <p><strong>Expected Capacity:</strong> {event.expected_capacity}</p>
          <p><strong>Equipment Required:</strong> {event.equipment_required || 'None'}</p>
          <p><strong>Notes:</strong> {event.notes || 'None'}</p>
        </div>
      </div>

      <h3 style={{marginTop: '32px'}}>Council Responses</h3>
      
      <div className="responses-container">
        <div className="response-card">
          <h4>Event Vote</h4>
          <div className="radio-group">
            <label>
              <input 
                type="radio" 
                name="voteChoice" 
                value="good_idea" 
                checked={voteChoice === 'good_idea'} 
                onChange={(e) => setVoteChoice(e.target.value)}
              /> Good idea
            </label>
            <label>
              <input 
                type="radio" 
                name="voteChoice" 
                value="not_good_idea" 
                checked={voteChoice === 'not_good_idea'} 
                onChange={(e) => setVoteChoice(e.target.value)}
              /> Not a good idea
            </label>
          </div>
          <button 
            className="btn-submit" 
            onClick={handleVoteSubmit} 
            disabled={!voteChoice || submittingVote}
          >
            {submittingVote ? 'Saving...' : 'Save Vote'}
          </button>
          {voteMessage.text && (
            <p className={`message ${voteMessage.type}`}>{voteMessage.text}</p>
          )}

          <div className="summary-box">
            <h5>Voting Summary</h5>
            <p>Good idea votes: {responses.positive_votes}</p>
            <p>Not a good idea votes: {responses.negative_votes}</p>
            <p>Total vote responses: {responses.total_vote_responses}</p>
            <p>Members not voted: {responses.vote_non_responses}</p>
          </div>
        </div>

        <div className="response-card">
          <h4>Volunteer Availability</h4>
          <div className="radio-group">
            <label>
              <input 
                type="radio" 
                name="availabilityStatus" 
                value="available" 
                checked={availabilityStatus === 'available'} 
                onChange={(e) => setAvailabilityStatus(e.target.value)}
              /> Available
            </label>
            <label>
              <input 
                type="radio" 
                name="availabilityStatus" 
                value="unavailable" 
                checked={availabilityStatus === 'unavailable'} 
                onChange={(e) => setAvailabilityStatus(e.target.value)}
              /> Unavailable
            </label>
          </div>
          <button 
            className="btn-submit" 
            onClick={handleAvailabilitySubmit} 
            disabled={!availabilityStatus || submittingAvailability}
          >
            {submittingAvailability ? 'Saving...' : 'Save Availability'}
          </button>
          {availabilityMessage.text && (
            <p className={`message ${availabilityMessage.type}`}>{availabilityMessage.text}</p>
          )}

          <div className="summary-box">
            <h5>Volunteer Summary</h5>
            <p>Available volunteers: {responses.available_volunteers}</p>
            <p>Unavailable members: {responses.unavailable_members}</p>
            <p>Members not responded: {responses.availability_non_responses}</p>
            <p>Volunteers required: {responses.volunteers_required}</p>
            {responses.volunteer_shortage > 0 && (
              <p style={{color: '#c62828'}}>Volunteer shortage: {responses.volunteer_shortage}</p>
            )}
            {responses.volunteer_surplus > 0 && (
              <p style={{color: '#2e7d32'}}>Volunteer surplus: {responses.volunteer_surplus}</p>
            )}
            {responses.volunteer_shortage === 0 && responses.volunteer_surplus === 0 && (
              <p>Exact volunteers required met</p>
            )}
          </div>
        </div>
      </div>
      
      <h3 style={{marginTop: '32px'}}>Analysis Verdict</h3>
      
      {user?.role === 'president' && (
        <div className="analyze-actions" style={{ marginBottom: '20px' }}>
          <button 
            className="btn-analyze" 
            onClick={handleAnalyze} 
            disabled={analyzing}
          >
            {analyzing ? 'Analyzing...' : (verdict ? 'Reanalyze Event' : 'Analyze Event')}
          </button>
          {analyzeMessage.text && (
            <p className={`message ${analyzeMessage.type}`}>{analyzeMessage.text}</p>
          )}
        </div>
      )}
      
      {verdict ? (
        <div className="verdict-block">
          <p><strong>Analyzed by:</strong> {verdict.analyzed_by_name} on {new Date(verdict.analyzed_at).toLocaleString()}</p>
          <pre className="verdict-rendered">{verdict.rendered_verdict}</pre>
          
          <div className="ai-verdict-block" style={{ marginTop: '32px', padding: '16px', backgroundColor: '#f8f9fa', borderLeft: '4px solid #00bcd4', borderRadius: '4px' }}>
            <h4 style={{ marginTop: 0 }}>AI Verdict</h4>
            {verdict.ai_verdict_status === 'generated' && verdict.ai_verdict ? (
              <>
                <p className="ai-disclaimer" style={{ fontStyle: 'italic', color: '#666', fontSize: '0.9em', marginBottom: '12px' }}>
                  AI-generated advisory interpretation based on the deterministic analysis.
                </p>
                <pre className="verdict-rendered" style={{ backgroundColor: 'transparent', border: 'none', padding: 0 }}>{verdict.ai_verdict}</pre>
              </>
            ) : verdict.ai_verdict_status === 'disabled' ? (
              <p className="ai-fallback" style={{ fontStyle: 'italic', color: '#666', margin: 0 }}>
                AI Verdict is disabled. The deterministic analysis remains the official system result.
              </p>
            ) : verdict.ai_verdict_status === 'unavailable' ? (
              <p className="ai-fallback" style={{ fontStyle: 'italic', color: '#666', margin: 0 }}>
                AI Verdict is currently unavailable. The deterministic analysis remains available.
              </p>
            ) : verdict.ai_verdict_status === 'invalid_response' ? (
              <p className="ai-fallback" style={{ fontStyle: 'italic', color: '#666', margin: 0 }}>
                An AI response was rejected because it did not preserve the deterministic analysis.
              </p>
            ) : null}
          </div>
        </div>
      ) : (
        <div className="verdict-block">
          <p>This event has not been analyzed yet.</p>
        </div>
      )}
      
    </div>
  );
};

export default EventDetailsPage;
