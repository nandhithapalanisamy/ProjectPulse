import React, { useState, useEffect } from 'react';
import { Menu, Bell, LogOut, Shield } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';

export const Navbar = ({ onToggleSidebar }) => {
  const { user, role, logout } = useAuth();
  const navigate = useNavigate();
  const [unreadCount, setUnreadCount] = useState(0);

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
      const interval = setInterval(fetchUnread, 60000); // 60s background check
      return () => clearInterval(interval);
    }
  }, [user]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const getRoleDisplayName = (r) => {
    switch (r) {
      case 'STUDENT': return 'STUDENT';
      case 'PROJECT_GUIDE': return 'PROJECT GUIDE';
      case 'COORDINATOR':
      case 'PROJECT_COORDINATOR': return 'COORDINATOR';
      case 'HOD':
      case 'DEPARTMENT_ADMIN': return 'HEAD OF DEPARTMENT (HOD)';
      case 'CLASS_ADVISOR': return 'CLASS ADVISOR';
      case 'SUPER_ADMIN': return 'SUPER ADMIN';
      default: return r ? r.replace('_', ' ') : 'USER';
    }
  };

  const getRoleBadgeStyle = (r) => {
    switch (r) {
      case 'STUDENT':
        return { backgroundColor: '#eff6ff', color: '#1d4ed8', border: '1px solid #bfdbfe' };
      case 'PROJECT_GUIDE':
        return { backgroundColor: '#ecfdf5', color: '#047857', border: '1px solid #a7f3d0' };
      case 'COORDINATOR':
      case 'PROJECT_COORDINATOR':
        return { backgroundColor: '#fef3c7', color: '#b45309', border: '1px solid #fde68a' };
      case 'HOD':
      case 'DEPARTMENT_ADMIN':
        return { backgroundColor: '#f5f3ff', color: '#6d28d9', border: '1px solid #ddd6fe' };
      case 'CLASS_ADVISOR':
        return { backgroundColor: '#fdf4ff', color: '#a21caf', border: '1px solid #f5d0fe' };
      case 'SUPER_ADMIN':
        return { backgroundColor: '#fee2e2', color: '#b91c1c', border: '1px solid #fecaca' };
      default:
        return { backgroundColor: '#f1f5f9', color: '#475569', border: '1px solid #cbd5e1' };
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
          {user?.department ? `Department of ${user.department}` : 'Academic Project Management System'}
        </span>
      </div>

      <div className="navbar-right">
        {/* Simple Read-Only Role Indicator (NO SWITCHER) */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          padding: '5px 12px',
          borderRadius: '9999px',
          fontSize: '0.78rem',
          fontWeight: 800,
          letterSpacing: '0.04em',
          ...getRoleBadgeStyle(role)
        }}>
          <Shield size={13} strokeWidth={2.5} />
          <span>ROLE: {getRoleDisplayName(role)}</span>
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
              minWidth: '18px', 
              height: '18px', 
              backgroundColor: '#ef4444', 
              color: '#ffffff', 
              borderRadius: '50%', 
              fontSize: '0.7rem', 
              fontWeight: 700, 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center',
              padding: '0 4px'
            }}>
              {unreadCount}
            </span>
          )}
        </button>

        {/* User Profile Pill */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', paddingLeft: '8px', borderLeft: '1px solid var(--border-light)' }}>
          <div style={{ width: '32px', height: '32px', borderRadius: '50%', backgroundColor: '#2563eb', color: '#ffffff', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 700, fontSize: '0.82rem' }}>
            {user?.full_name ? user.full_name.charAt(0).toUpperCase() : 'U'}
          </div>
          <div style={{ display: 'flex', flexDirection: 'column' }}>
            <span style={{ fontSize: '0.86rem', fontWeight: 700, color: 'var(--text-main)', lineHeight: 1.2 }}>
              {user?.full_name || 'User'}
            </span>
            <span style={{ fontSize: '0.7rem', color: 'var(--text-soft)' }}>
              {user?.department?.split('&')[0] || 'CSE'}
            </span>
          </div>
        </div>

        {/* Logout Button */}
        <button 
          onClick={handleLogout}
          className="btn btn-secondary btn-sm"
          style={{ display: 'flex', alignItems: 'center', gap: '6px', marginLeft: '4px' }}
          title="Log out of portal"
        >
          <LogOut size={14} />
          <span>Logout</span>
        </button>
      </div>
    </header>
  );
};
