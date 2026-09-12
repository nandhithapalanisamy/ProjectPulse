import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Activity, ShieldCheck, GraduationCap, Award, Lock, Mail, ArrowRight } from 'lucide-react';

export const LoginPage = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login, quickLoginAs } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const user = await login(email, password);
      redirectUser(user.role);
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid email or password');
    } finally {
      setLoading(false);
    }
  };

  const handleDemoLogin = async (roleType) => {
    setError('');
    setLoading(true);
    try {
      const user = await quickLoginAs(roleType);
      redirectUser(user.role);
    } catch (err) {
      setError('Demo login failed. Make sure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  const redirectUser = (userRole) => {
    if (userRole === 'STUDENT') navigate('/student');
    else if (userRole === 'PROJECT_GUIDE') navigate('/guide');
    else if (userRole === 'COORDINATOR') navigate('/coordinator');
    else if (userRole === 'DEPARTMENT_ADMIN') navigate('/admin');
    else navigate('/projects');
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
          {error && (
            <div style={{ padding: '12px 14px', backgroundColor: '#fef2f2', border: '1px solid #fecaca', borderRadius: '8px', color: '#991b1b', fontSize: '0.85rem', marginBottom: '18px' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label" style={{ fontSize: '0.82rem' }}>Department Email</label>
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

          {/* Quick Evaluator Role Demo Logins */}
          <div style={{ marginTop: '28px', paddingTop: '20px', borderTop: '1px solid #e2e8f0' }}>
            <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#64748b', textTransform: 'uppercase', letterSpacing: '0.05em', textAlign: 'center', marginBottom: '12px' }}>
              Quick Evaluator Demo Access
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '8px' }}>
              <button 
                type="button"
                onClick={() => handleDemoLogin('COORDINATOR')}
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'flex-start', padding: '8px 10px', fontSize: '0.78rem' }}
              >
                <Award size={14} color="#2563eb" />
                Coordinator
              </button>

              <button 
                type="button"
                onClick={() => handleDemoLogin('PROJECT_GUIDE')}
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'flex-start', padding: '8px 10px', fontSize: '0.78rem' }}
              >
                <GraduationCap size={14} color="#10b981" />
                Guide (Faculty)
              </button>

              <button 
                type="button"
                onClick={() => handleDemoLogin('STUDENT')}
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'flex-start', padding: '8px 10px', fontSize: '0.78rem' }}
              >
                <Activity size={14} color="#f59e0b" />
                Student (Aarav)
              </button>

              <button 
                type="button"
                onClick={() => handleDemoLogin('DEPARTMENT_ADMIN')}
                className="btn btn-secondary btn-sm"
                style={{ justifyContent: 'flex-start', padding: '8px 10px', fontSize: '0.78rem' }}
              >
                <ShieldCheck size={14} color="#8b5cf6" />
                Dept Admin (HOD)
              </button>
            </div>
            <p style={{ textAlign: 'center', fontSize: '0.72rem', color: '#94a3b8', marginTop: '10px' }}>
              Default demo password for all accounts: <code>Pulse@123</code>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
