import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Activity, Lock, Mail, UserPlus, Info } from 'lucide-react';

export const LoginPage = () => {
  const location = useLocation();
  const [email, setEmail] = useState(location.state?.registeredEmail || '');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (location.state?.registeredEmail) {
      setEmail(location.state.registeredEmail);
    }
  }, [location.state]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      redirectUser(user.role);
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid email or password. Please verify your credentials.');
    } finally {
      setLoading(false);
    }
  };

  const redirectUser = (userRole) => {
    if (userRole === 'STUDENT') navigate('/student');
    else if (userRole === 'PROJECT_GUIDE') navigate('/guide');
    else if (userRole === 'COORDINATOR' || userRole === 'PROJECT_COORDINATOR') navigate('/coordinator');
    else if (userRole === 'DEPARTMENT_ADMIN' || userRole === 'HOD' || userRole === 'SUPER_ADMIN') navigate('/admin');
    else if (userRole === 'CLASS_ADVISOR') navigate('/coordinator');
    else navigate('/projects');
  };

  const fillTestCredentials = (testEmail) => {
    setEmail(testEmail);
    setPassword('Pulse@123');
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', backgroundColor: '#0f172a', padding: '24px' }}>
      <div style={{ maxWidth: '460px', width: '100%' }}>
        {/* Logo & Header */}
        <div style={{ textAlign: 'center', marginBottom: '32px' }}>
          <div style={{ 
            width: '56px', 
            height: '56px', 
            background: 'linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)', 
            borderRadius: '16px', 
            display: 'inline-flex', 
            alignItems: 'center', 
            justifyContent: 'center', 
            color: '#ffffff',
            boxShadow: '0 8px 24px rgba(37, 99, 235, 0.4)',
            marginBottom: '16px'
          }}>
            <Activity size={32} strokeWidth={2.5} />
          </div>
          <h1 style={{ fontSize: '1.85rem', fontWeight: 800, color: '#ffffff', letterSpacing: '-0.02em' }}>
            ProjectPulse
          </h1>
          <p style={{ fontSize: '0.9rem', color: '#94a3b8', marginTop: '6px' }}>
            Department Project Lifecycle & Student Contribution Management
          </p>
        </div>

        {/* Card */}
        <div style={{ backgroundColor: '#ffffff', borderRadius: '16px', padding: '32px', boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.3)' }}>
          {location.state?.registeredEmail && (
            <div style={{ padding: '12px 14px', backgroundColor: '#ecfdf5', border: '1px solid #a7f3d0', borderRadius: '8px', color: '#065f46', fontSize: '0.85rem', marginBottom: '18px', fontWeight: 600 }}>
              Registration successful! Please enter your password to sign in.
            </div>
          )}

          {error && (
            <div style={{ padding: '12px 14px', backgroundColor: '#fef2f2', border: '1px solid #fecaca', borderRadius: '8px', color: '#991b1b', fontSize: '0.85rem', marginBottom: '18px' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Institutional Email</label>
              <div style={{ position: 'relative' }}>
                <Mail size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                <input 
                  type="email" 
                  className="form-input" 
                  style={{ paddingLeft: '40px' }}
                  placeholder="e.g. coordinator@pulse.edu"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Password</label>
              <div style={{ position: 'relative' }}>
                <Lock size={18} color="#94a3b8" style={{ position: 'absolute', left: '12px', top: '12px' }} />
                <input 
                  type="password" 
                  className="form-input" 
                  style={{ paddingLeft: '40px' }}
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
              </div>
            </div>

            <button 
              type="submit" 
              className="btn btn-primary" 
              style={{ width: '100%', padding: '12px', marginTop: '8px' }}
              disabled={loading}
            >
              {loading ? 'Authenticating...' : 'Sign In to Portal'}
            </button>
          </form>

          {/* Create an Account Section */}
          <div style={{ marginTop: '24px', paddingTop: '20px', borderTop: '1px solid #e2e8f0', textAlign: 'center' }}>
            <p style={{ fontSize: '0.86rem', color: '#64748b', marginBottom: '10px' }}>
              Don't have an institutional account yet?
            </p>
            <Link 
              to="/signup" 
              className="btn btn-secondary"
              style={{ width: '100%', padding: '11px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', textDecoration: 'none', fontWeight: 700 }}
            >
              <UserPlus size={16} />
              Create an Account
            </Link>
          </div>

          {/* Seed Test Accounts Reference */}
          <div style={{ marginTop: '20px', padding: '12px', backgroundColor: '#f8fafc', borderRadius: '8px', border: '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.76rem', fontWeight: 700, color: '#475569', marginBottom: '6px' }}>
              <Info size={14} color="#2563eb" />
              <span>Pre-seeded Department Accounts (Password: <code>Pulse@123</code>):</span>
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
              <button 
                type="button" 
                onClick={() => fillTestCredentials('aarav.patel@student.pulse.edu')}
                style={{ background: '#eff6ff', border: '1px solid #bfdbfe', borderRadius: '4px', padding: '3px 6px', fontSize: '0.72rem', color: '#1d4ed8', cursor: 'pointer', fontWeight: 600 }}
              >
                Student (Aarav)
              </button>
              <button 
                type="button" 
                onClick={() => fillTestCredentials('guide.sharma@pulse.edu')}
                style={{ background: '#ecfdf5', border: '1px solid #a7f3d0', borderRadius: '4px', padding: '3px 6px', fontSize: '0.72rem', color: '#047857', cursor: 'pointer', fontWeight: 600 }}
              >
                Guide (Dr. Sharma)
              </button>
              <button 
                type="button" 
                onClick={() => fillTestCredentials('coordinator@pulse.edu')}
                style={{ background: '#fef3c7', border: '1px solid #fde68a', borderRadius: '4px', padding: '3px 6px', fontSize: '0.72rem', color: '#b45309', cursor: 'pointer', fontWeight: 600 }}
              >
                Coordinator (Dr. Verma)
              </button>
              <button 
                type="button" 
                onClick={() => fillTestCredentials('admin@pulse.edu')}
                style={{ background: '#f5f3ff', border: '1px solid #ddd6fe', borderRadius: '4px', padding: '3px 6px', fontSize: '0.72rem', color: '#6d28d9', cursor: 'pointer', fontWeight: 600 }}
              >
                Admin (Dr. Anita)
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
