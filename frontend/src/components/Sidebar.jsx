import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  Activity, 
  LayoutDashboard, 
  FolderKanban, 
  CheckSquare, 
  Calendar, 
  FileText, 
  Award, 
  Users, 
  Bell, 
  Settings, 
  LogOut,
  ShieldCheck,
  TrendingUp,
  BarChart3,
  GitPullRequest
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const Sidebar = ({ isOpen, onClose }) => {
  const { user, role, logout } = useAuth();

  const getNavItems = () => {
    switch (role) {
      case 'STUDENT':
        return [
          { to: '/student', label: 'My Dashboard', icon: <LayoutDashboard size={18} /> },
          { to: '/projects/my', label: 'My Project & Team', icon: <FolderKanban size={18} /> },
          { to: '/tasks', label: 'Task Board', icon: <CheckSquare size={18} /> },
          { to: '/milestones', label: 'Milestones', icon: <Calendar size={18} /> },
          { to: '/submissions', label: 'Document Submissions', icon: <FileText size={18} /> },
          { to: '/reviews', label: 'Review Schedules', icon: <Award size={18} /> },
          { to: '/notifications', label: 'Notifications', icon: <Bell size={18} /> },
        ];
      case 'PROJECT_GUIDE':
        return [
          { to: '/guide', label: 'Guide Dashboard', icon: <LayoutDashboard size={18} /> },
          { to: '/projects', label: 'Assigned Projects', icon: <FolderKanban size={18} /> },
          { to: '/submissions', label: 'Review Submissions', icon: <FileText size={18} /> },
          { to: '/reviews', label: 'Scheduled Reviews', icon: <Award size={18} /> },
          { to: '/tasks', label: 'Task Progress', icon: <CheckSquare size={18} /> },
          { to: '/notifications', label: 'Alerts & Notices', icon: <Bell size={18} /> },
        ];
      case 'COORDINATOR':
        return [
          { to: '/coordinator', label: 'Coordinator Dashboard', icon: <LayoutDashboard size={18} /> },
          { to: '/projects', label: 'All Projects', icon: <FolderKanban size={18} /> },
          { to: '/analytics', label: 'Department Analytics', icon: <BarChart3 size={18} /> },
          { to: '/reviews', label: 'Review Panels', icon: <Award size={18} /> },
          { to: '/submissions', label: 'Deliverable Audits', icon: <FileText size={18} /> },
          { to: '/users', label: 'Students & Faculty', icon: <Users size={18} /> },
          { to: '/notifications', label: 'Department Alerts', icon: <Bell size={18} /> },
        ];
      case 'DEPARTMENT_ADMIN':
      default:
        return [
          { to: '/admin', label: 'Admin Console', icon: <ShieldCheck size={18} /> },
          { to: '/coordinator', label: 'Coordinator View', icon: <LayoutDashboard size={18} /> },
          { to: '/projects', label: 'All Projects', icon: <FolderKanban size={18} /> },
          { to: '/users', label: 'User Directory', icon: <Users size={18} /> },
          { to: '/analytics', label: 'Department Analytics', icon: <BarChart3 size={18} /> },
          { to: '/settings', label: 'System Settings', icon: <Settings size={18} /> },
        ];
    }
  };

  const navItems = getNavItems();

  return (
    <aside className={`sidebar ${isOpen ? 'open' : ''}`}>
      <div className="sidebar-header">
        <div className="sidebar-logo-icon">
          <Activity size={22} strokeWidth={2.5} />
        </div>
        <div>
          <div className="sidebar-brand-title">ProjectPulse</div>
          <div className="sidebar-brand-subtitle">CSE / AIML Dept</div>
        </div>
      </div>

      <div className="sidebar-nav">
        <div className="sidebar-section-title">Navigation</div>
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={onClose}
            className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
          >
            {item.icon}
            <span>{item.label}</span>
          </NavLink>
        ))}
      </div>

      <div className="sidebar-footer">
        <div className="sidebar-user">
          <div className="user-avatar">
            {user?.full_name ? user.full_name.charAt(0) : 'U'}
          </div>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ fontSize: '0.85rem', fontWeight: 600, color: '#ffffff', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {user?.full_name || 'Logged User'}
            </div>
            <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>
              {role?.replace('_', ' ')}
            </div>
          </div>
          <button 
            onClick={logout} 
            title="Log Out"
            style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer', padding: '4px' }}
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </aside>
  );
};
