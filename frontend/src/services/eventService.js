import api from './api';

export const createEvent = async (eventData) => {
  const response = await api.post('/events', eventData);
  return response.data;
};

export const getEvents = async () => {
  const response = await api.get('/events');
  return response.data;
};

export const getEventById = async (id) => {
  const response = await api.get(`/events/${id}`);
  return response.data;
};

export const submitVote = async (eventId, choice) => {
  const response = await api.put(`/events/${eventId}/vote`, { choice });
  return response.data;
};

export const submitAvailability = async (eventId, status) => {
  const response = await api.put(`/events/${eventId}/availability`, { status });
  return response.data;
};

export const getEventResponses = async (eventId) => {
  const response = await api.get(`/events/${eventId}/responses`);
  return response.data;
};

export const analyzeEvent = async (eventId) => {
  const response = await api.post(`/events/${eventId}/analyze`);
  return response.data;
};

export const getEventVerdict = async (eventId) => {
  const response = await api.get(`/events/${eventId}/verdict`);
  return response.data;
};

export const getRankedVerdicts = async () => {
  const response = await api.get('/verdicts');
  return response.data;
};
