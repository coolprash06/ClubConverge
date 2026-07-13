import React, { useContext } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Link } from 'react-router-dom';
import { AuthProvider, AuthContext } from './context/AuthContext';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import VerdictsPage from './pages/VerdictsPage';
import CreateEventPage from './pages/CreateEventPage';
import EventDetailsPage from './pages/EventDetailsPage';
import './styles/layout.css';

const ProtectedRoute = ({ children }) => {
  const { user, loading } = useContext(AuthContext);
  
  if (loading) {
    return <div>Loading...</div>;
  }
  
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  
  return children;
};

const Layout = ({ children }) => {
  const { user, logout } = useContext(AuthContext);
  
  if (!user) return children;

  return (
    <div>
      <nav className="navbar">
        <div className="nav-links">
          <strong style={{ fontSize: '18px' }}>ClubConverge</strong>
          <Link to="/dashboard">Dashboard</Link>
          <Link to="/verdicts">Verdicts</Link>
        </div>
        <div className="user-info">
          <span>{user.full_name}</span>
          <span className={`role-badge ${user.role === 'president' ? 'president' : ''}`}>
            {user.role === 'president' ? 'Club President' : 'Council Member'}
          </span>
          <button onClick={logout} className="logout-btn">Logout</button>
        </div>
      </nav>
      {children}
    </div>
  );
};

function App() {
  return (
    <AuthProvider>
      <Router>
        <Layout>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/dashboard" element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            } />
            <Route path="/verdicts" element={
              <ProtectedRoute>
                <VerdictsPage />
              </ProtectedRoute>
            } />
            <Route path="/events/new" element={
              <ProtectedRoute>
                <CreateEventPage />
              </ProtectedRoute>
            } />
            <Route path="/events/:id" element={
              <ProtectedRoute>
                <EventDetailsPage />
              </ProtectedRoute>
            } />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </Layout>
      </Router>
    </AuthProvider>
  );
}

export default App;
