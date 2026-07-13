import React, { useContext, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AuthContext } from '../context/AuthContext';
import { getEvents } from '../services/eventService';
import { formatEnumLabel } from '../utils/formatters';

const DashboardPage = () => {
  const { user } = useContext(AuthContext);
  const navigate = useNavigate();
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchEvents = () => {
    setLoading(true);
    getEvents()
      .then(data => {
        setEvents(data);
        setLoading(false);
      })
      .catch(err => {
        setError('Failed to load events.');
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  return (
    <div className="page-container">
      <div style={{display:'flex', justifyContent:'space-between', alignItems:'center'}}>
        <h1>Dashboard</h1>
        <button 
          onClick={() => navigate('/events/new')}
          style={{padding:'10px 20px', background:'#00bcd4', color:'#000', border:'none', borderRadius:'4px', fontWeight:'bold', cursor:'pointer'}}
        >
          Create Event
        </button>
      </div>
      
      <p>Welcome, {user.full_name}</p>
      
      <div style={{ marginTop: '32px' }}>
        {loading ? (
          <p>Loading events...</p>
        ) : error ? (
          <p style={{color:'red'}}>{error}</p>
        ) : events.length === 0 ? (
          <p>No event proposals have been created yet.</p>
        ) : (
          <div style={{display:'grid', gap:'16px', gridTemplateColumns:'repeat(auto-fill, minmax(300px, 1fr))'}}>
            {events.map(ev => (
              <div 
                key={ev.id} 
                className="event-card"
                tabIndex="0"
                onClick={() => navigate(`/events/${ev.id}`)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    navigate(`/events/${ev.id}`);
                  }
                }}
              >
                <div className="event-card-header">
                  <h3 className="event-card-title">{ev.title}</h3>
                  <span className="event-card-badge">{formatEnumLabel(ev.category)}</span>
                </div>
                <div className="event-card-body">
                  <p style={{margin:'4px 0'}}>
                    <strong>Date:</strong> {ev.start_date === ev.end_date ? ev.start_date : `${ev.start_date} to ${ev.end_date}`}
                  </p>
                  <p style={{margin:'4px 0', color: 'var(--text)'}}>
                    {ev.mode.charAt(0).toUpperCase() + ev.mode.slice(1)} &middot; {formatEnumLabel(ev.scope)}
                  </p>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
                  <div className="event-card-status">Analysis: {ev.analysis_status || 'Not analyzed'}</div>
                  <button 
                    className="btn-view-details"
                    onClick={(e) => {
                      e.stopPropagation();
                      navigate(`/events/${ev.id}`);
                    }}
                  >
                    View Details
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default DashboardPage;
