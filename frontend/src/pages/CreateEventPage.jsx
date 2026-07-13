import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { createEvent } from '../services/eventService';
import { formatEnumLabel } from '../utils/formatters';

const CreateEventPage = () => {
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    category: 'hackathon',
    start_date: '',
    end_date: '',
    mode: 'online',
    scope: 'intra_university',
    estimated_total_cost: 0,
    sponsor_status: false,
    sponsor_name: '',
    sponsor_funding: 0,
    sponsor_funding_confirmed: false,
    volunteers_required: 0,
    venue_status: 'not_applicable',
    expected_capacity: 10,
    equipment_required: '',
    notes: ''
  });

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const validateForm = () => {
    if (!formData.title.trim() || !formData.description.trim()) {
      return "Title and Description are required";
    }
    if (!formData.start_date || !formData.end_date) {
      return "Start and End dates are required";
    }
    const start = new Date(formData.start_date);
    const end = new Date(formData.end_date);
    if (end < start) {
      return "End date cannot be before start date";
    }
    const diffTime = Math.abs(end - start);
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24)); 
    if (diffDays > 1) {
      return "Event cannot be longer than two days";
    }
    if (formData.estimated_total_cost < 0) return "Cost cannot be negative";
    if (formData.sponsor_funding < 0) return "Sponsor funding cannot be negative";
    if (formData.sponsor_status && !formData.sponsor_name.trim()) return "Sponsor name is required when sponsor is yes";
    if (formData.mode === 'offline' && formData.volunteers_required < 1) return "Offline event requires at least one volunteer";
    if (formData.mode === 'offline' && (!formData.venue_status || formData.venue_status === 'not_applicable')) {
      return "Offline event requires a valid venue status";
    }
    if (formData.expected_capacity < 1) return "Expected capacity must be at least 1";
    return null;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const validationError = validateForm();
    if (validationError) {
      setError(validationError);
      return;
    }

    try {
      // Ensure numeric fields are numbers
      const payload = {
        ...formData,
        estimated_total_cost: Number(formData.estimated_total_cost),
        sponsor_funding: Number(formData.sponsor_funding),
        volunteers_required: Number(formData.volunteers_required),
        expected_capacity: Number(formData.expected_capacity),
      };

      if (payload.mode === 'online') {
        payload.venue_required = false;
        payload.venue_status = 'not_applicable';
      } else {
        payload.venue_required = true;
      }

      await createEvent(payload);
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail?.[0]?.msg || err.response?.data?.detail || "Failed to create event");
    }
  };

  return (
    <div className="page-container">
      <h2>Create Event Proposal</h2>
      {error && <div className="error-message" style={{color:'red'}}>{error}</div>}
      <form onSubmit={handleSubmit} style={{display:'flex', flexDirection:'column', gap:'16px', maxWidth:'600px'}}>
        <div>
          <label>Event title</label>
          <input name="title" value={formData.title} onChange={handleChange} required style={{width:'100%'}}/>
        </div>
        <div>
          <label>Description</label>
          <textarea name="description" value={formData.description} onChange={handleChange} required style={{width:'100%', height:'80px'}}/>
        </div>
        <div>
          <label>Category</label>
          <select name="category" value={formData.category} onChange={handleChange} style={{width:'100%'}}>
            {['hackathon', 'workshop', 'competition', 'design_challenge', 'coding_challenge', 'member_learning_session', 'guest_session', 'project_showcase', 'networking_event', 'other'].map(val => (
              <option key={val} value={val}>{formatEnumLabel(val)}</option>
            ))}
          </select>
        </div>
        <div style={{display:'flex', gap:'16px'}}>
          <div style={{flex:1}}>
            <label>Start Date</label>
            <input type="date" name="start_date" value={formData.start_date} onChange={handleChange} required style={{width:'100%'}}/>
          </div>
          <div style={{flex:1}}>
            <label>End Date</label>
            <input type="date" name="end_date" value={formData.end_date} onChange={handleChange} required style={{width:'100%'}}/>
          </div>
        </div>
        <div style={{display:'flex', gap:'16px'}}>
          <div style={{flex:1}}>
            <label>Mode</label>
            <select name="mode" value={formData.mode} onChange={handleChange} style={{width:'100%'}}>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </div>
          <div style={{flex:1}}>
            <label>Scope</label>
            <select name="scope" value={formData.scope} onChange={handleChange} style={{width:'100%'}}>
            {['intra_university', 'inter_university', 'public'].map(val => (
              <option key={val} value={val}>{formatEnumLabel(val)}</option>
            ))}
            </select>
          </div>
        </div>
        <div>
          <label>Estimated total cost in AED</label>
          <input type="number" name="estimated_total_cost" value={formData.estimated_total_cost} onChange={handleChange} min="0" style={{width:'100%'}}/>
        </div>
        
        <div style={{border:'1px solid #ccc', padding:'16px', borderRadius:'4px'}}>
          <label>
            <input type="checkbox" name="sponsor_status" checked={formData.sponsor_status} onChange={handleChange} />
            Sponsor? (Yes/No)
          </label>
          {formData.sponsor_status && (
            <div style={{marginTop:'16px', display:'flex', flexDirection:'column', gap:'16px'}}>
              <div>
                <label>Sponsor Name</label>
                <input type="text" name="sponsor_name" value={formData.sponsor_name} onChange={handleChange} style={{width:'100%'}}/>
              </div>
              <div>
                <label>Sponsor Funding in AED</label>
                <input type="number" name="sponsor_funding" value={formData.sponsor_funding} onChange={handleChange} min="0" style={{width:'100%'}}/>
              </div>
              <div>
                <label>
                  <input type="checkbox" name="sponsor_funding_confirmed" checked={formData.sponsor_funding_confirmed} onChange={handleChange} />
                  Sponsor funding confirmed?
                </label>
              </div>
            </div>
          )}
        </div>

        <div style={{display:'flex', gap:'16px'}}>
          <div style={{flex:1}}>
            <label>Volunteers Required</label>
            <input type="number" name="volunteers_required" value={formData.volunteers_required} onChange={handleChange} min="0" style={{width:'100%'}}/>
          </div>
          <div style={{flex:1}}>
            <label>Expected Capacity</label>
            <input type="number" name="expected_capacity" value={formData.expected_capacity} onChange={handleChange} min="1" style={{width:'100%'}}/>
          </div>
        </div>

        {formData.mode === 'offline' && (
          <div>
            <label>Venue Status</label>
            <select name="venue_status" value={formData.venue_status} onChange={handleChange} style={{width:'100%'}}>
              <option value="not_applicable" disabled>{formatEnumLabel("not_applicable")}</option>
              {['confirmed', 'member_can_reserve', 'available_not_reserved', 'approval_required', 'no_venue_identified'].map(val => (
                <option key={val} value={val}>{formatEnumLabel(val)}</option>
              ))}
            </select>
          </div>
        )}

        <div>
          <label>Equipment Required</label>
          <input type="text" name="equipment_required" value={formData.equipment_required} onChange={handleChange} style={{width:'100%'}}/>
        </div>
        <div>
          <label>Additional Notes</label>
          <textarea name="notes" value={formData.notes} onChange={handleChange} style={{width:'100%', height:'80px'}}/>
        </div>

        <button type="submit" style={{padding:'12px', background:'#00bcd4', color:'#000', border:'none', borderRadius:'4px', fontWeight:'bold', cursor:'pointer'}}>
          Create Event
        </button>
      </form>
    </div>
  );
};

export default CreateEventPage;
