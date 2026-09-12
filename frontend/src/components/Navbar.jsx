import React, { useState, useEffect } from 'react';
import { Menu, Bell, User, Check, RefreshCw } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';

export const Navbar = ({ onToggleSidebar }) => {
  const { user, role, quickLoginAs } = useAuth();
  const navigate = useNavigate();
  const [unreadCount, setUnreadCount] = useState(0);
  const [switching, setSwitching] = useState(false);

  useEffect(() => {
    const fetchUnread = async () => {
      try {
        const res = await api.get('/notifications/');
        const unread = res.data.filter(n => !n.is_read).length;
        setUnreadCount(unread);
      } catch (err) {
        // quiet catch
      }
    };
    if (user) {
      fetchUnread();
      const interval = setInterval(fetchUnread, 30000);
      return () => clearInterval(interval);
    }
  }, [user]);

  const handleQuickSwitch = async (e) => {
    const newRole = e.target.value;
    if (newRole === role) return;
    setSwitching(true);
    try {
      await quickLoginAs(newRole);
      if (newRole === 'STUDENT') navigate('/student');
      else if (newRole === 'PROJECT_GUIDE') navigate('/guide');
      else if (newRole === 'COORDINATOR') navigate('/coordinator');
      else if (newRole === 'DEPARTMENT_ADMIN') navigate('/admin');
    } catch (err) {
      console.error("Role switch failed:", err);
    } finally {
      setSwitching(false);
    }
  };

  return (
    <header className="navbar">
      <div className="navbar-left">
        <button 
          onClick={onToggleSidebar}
          style={{ background: 'none', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', color: 'var(--text-soft)' }}
          aria-label="Toggle Sidebar"
        >
          <Menu size={22} />
        </button>

        <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-soft)', display: 'none', md: 'inline' }}>
          Department of Computer Science & Engineering
        </span>
      </div>

      <div className="navbar-right">
        {/* Evaluator Quick Role Switcher */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '4px 10px', backgroundColor: 'var(--bg-subtle)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-light)' }}>
          <span style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--text-soft)', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
            Demo Role:
          </span>
          <select 
            value={role || ''} 
            onChange={handleQuickSwitch}
            disabled={switching}
            style={{ 
              border: 'none', 
              background: 'transparent', 
              fontWeight: 700, 
              fontSize: '0.85rem', 
              color: '#2563eb',
              cursor: 'pointer',
              outline: 'none'
            }}
          >
            <option value="STUDENT">Student (Aarav Patel)</option>
            <option value="PROJECT_GUIDE">Project Guide (Dr. K. Sharma)</option>
            <option value="COORDINATOR">Coordinator (Dr. Rajesh Verma)</option>
            <option value="DEPARTMENT_ADMIN">Dept Admin (Dr. Anita Sharma)</option>
          </select>
        </div>

        {/* Notifications */}
        <button 
          onClick={() => navigate('/notifications')}
          style={{ position: 'relative', background: 'none', border: 'none', cursor: 'pointer', padding: '8px', color: 'var(--text-soft)' }}
          title="Notifications"
        >
          <Bell size={20} />
          {unreadCount > 0 && (
            <span style={{ 
              position: 'absolute', 
              top: '4px', 
              right: '4px', 
              width: '18px', 
              height: '18px', 
              backgroundColor: '#ef4444', 
              color: '#ffffff', 
              borderRadius: '50%', 
              fontSize: '0.7rem', 
              fontWeight: 700, 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center' 
            }}>
              {unreadCount}
            </span>
          )}
        </button>

        {/* User Pill */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', paddingLeft: '8px', borderLeft: '1px solid var(--border-light)' }}>
          <div style={{ width: '32px', height: '32px', borderRadius: '50%', backgroundColor: '#2563eb', color: '#ffffff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: '0.82rem' }}>
            {user?.full_name ? user.full_name.charAt(0) : 'U'}
          </div>
          <span style={{ fontSize: '0.88rem', fontWeight: 600, color: 'var(--text-main)' }}>
            {user?.full_name?.split(' ')[0] || 'User'}
          </span>
        </div>
      </div>
    </header>
  );
};
