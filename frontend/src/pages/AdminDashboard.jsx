import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { 
  ShieldCheck, 
  Users, 
  Settings, 
  RefreshCw, 
  Plus, 
  Sliders, 
  Check, 
  FolderKanban,
  Award
} from 'lucide-react';
import { Modal } from '../components/Modal';

export const AdminDashboard = () => {
  const [users, setUsers] = useState([]);
  const [stats, setStats] = useState(null);
  const [config, setConfig] = useState(null);
  const [healthConfig, setHealthConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('users');

  const [isAddUserModalOpen, setIsAddUserModalOpen] = useState(false);
  const [newUser, setNewUser] = useState({
    email: '',
    password: 'Pulse@123',
    full_name: '',
    role: 'STUDENT',
    department: 'Computer Science & Engineering',
    phone: '',
    roll_number: '',
    designation: ''
  });

  const [seeding, setSeeding] = useState(false);
  const [seedMessage, setSeedMessage] = useState('');

  useEffect(() => {
    fetchAdminData();
  }, []);

  const fetchAdminData = async () => {
    try {
      setLoading(true);
      const [uRes, sRes, cRes, hRes] = await Promise.all([
        api.get('/users/'),
        api.get('/admin/system-stats'),
        api.get('/admin/config'),
        api.get('/health/config')
      ]);
      setUsers(uRes.data);
      setStats(sRes.data);
      setConfig(cRes.data);
      setHealthConfig(hRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    try {
      await api.post('/users/', newUser);
      setIsAddUserModalOpen(false);
      setNewUser({
        email: '',
        password: 'Pulse@123',
        full_name: '',
        role: 'STUDENT',
        department: 'Computer Science & Engineering',
        phone: '',
        roll_number: '',
        designation: ''
      });
      fetchAdminData();
    } catch (err) {
      alert("Failed to create user: " + (err.response?.data?.detail || err.message));
    }
  };

  const handleTriggerSeed = async () => {
    if (!confirm("This will reset and re-seed clean demonstration department data. Continue?")) return;
    setSeeding(true);
    setSeedMessage('');
    try {
      const res = await api.post('/admin/seed');
      setSeedMessage(res.data.message);
      fetchAdminData();
    } catch (err) {
      setSeedMessage("Seed failed: " + (err.response?.data?.detail || err.message));
    } finally {
      setSeeding(false);
    }
  };

  const handleSaveHealthConfig = async (e) => {
    e.preventDefault();
    try {
      await api.put('/health/config', healthConfig);
      alert("AI Health configuration weights and thresholds updated successfully!");
    } catch (err) {
      alert("Update failed: " + (err.response?.data?.detail || err.message));
    }
  };

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Department Administrator Console</h1>
          <p className="page-subtitle">User roles, academic cycles, AI health parameters, and system database management.</p>
        </div>

        <button 
          onClick={handleTriggerSeed} 
          className="btn btn-secondary btn-sm"
          disabled={seeding}
        >
          <RefreshCw size={14} className={seeding ? 'spin' : ''} />
          {seeding ? 'Seeding MongoDB...' : 'Re-Seed Demo Data'}
        </button>
      </div>

      {seedMessage && (
        <div style={{ padding: '12px 16px', backgroundColor: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: '8px', color: '#166534', marginBottom: '20px', fontSize: '0.88rem' }}>
          {seedMessage}
        </div>
      )}

      {/* Admin KPIs */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Total Users</span>
            <Users size={18} color="#2563eb" />
          </div>
          <div className="kpi-value">{stats?.users_count || users.length}</div>
          <div className="kpi-footer">{stats?.students_count} students • {stats?.guides_count} guides</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Registered Projects</span>
            <FolderKanban size={18} color="#10b981" />
          </div>
          <div className="kpi-value">{stats?.projects_count || 0}</div>
          <div className="kpi-footer">Across {stats?.teams_count || 0} teams</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Deliverable Submissions</span>
            <Check size={18} color="#f59e0b" />
          </div>
          <div className="kpi-value">{stats?.submissions_count || 0}</div>
          <div className="kpi-footer">Document versions tracked</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Reviews Conducted</span>
            <Award size={18} color="#8b5cf6" />
          </div>
          <div className="kpi-value">{stats?.reviews_count || 0}</div>
          <div className="kpi-footer">Evaluations recorded</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="tabs">
        <button 
          onClick={() => setActiveTab('users')} 
          className={`tab-btn ${activeTab === 'users' ? 'active' : ''}`}
        >
          <Users size={16} /> User Directory ({users.length})
        </button>

        <button 
          onClick={() => setActiveTab('health_config')} 
          className={`tab-btn ${activeTab === 'health_config' ? 'active' : ''}`}
        >
          <Sliders size={16} /> AI Health Weights & Thresholds
        </button>

        <button 
          onClick={() => setActiveTab('system_settings')} 
          className={`tab-btn ${activeTab === 'system_settings' ? 'active' : ''}`}
        >
          <Settings size={16} /> Academic Cycle Settings
        </button>
      </div>

      {/* TAB 1: USERS */}
      {activeTab === 'users' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Department Users Registry</h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Students, Project Guides, Coordinators, and Department Administrators
              </p>
            </div>
            <button onClick={() => setIsAddUserModalOpen(true)} className="btn btn-primary btn-sm">
              <Plus size={14} /> Add User Account
            </button>
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Full Name</th>
                  <th>Role</th>
                  <th>Email</th>
                  <th>Roll / Designation</th>
                  <th>Department</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>
                      <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{u.full_name}</div>
                    </td>
                    <td>
                      <span className="badge badge-blue">{u.role}</span>
                    </td>
                    <td>{u.email}</td>
                    <td>{u.roll_number || u.designation || '—'}</td>
                    <td>{u.department}</td>
                    <td>
                      <span className="badge badge-healthy">Active</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: AI HEALTH WEIGHTS & CONFIG */}
      {activeTab === 'health_config' && healthConfig && (
        <div className="card" style={{ maxWidth: '750px' }}>
          <div className="card-header">
            <div>
              <h3 className="card-title">Configurable AI Health Engine Weights & Thresholds</h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Adjust academic health formula weights and category cutoff thresholds.
              </p>
            </div>
          </div>

          <form onSubmit={handleSaveHealthConfig}>
            <h4 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px' }}>Category Cutoff Thresholds</h4>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px', marginBottom: '20px' }}>
              <div className="form-group">
                <label className="form-label">Healthy Minimum Cutoff (Score &ge;)</label>
                <input 
                  type="number" 
                  step="0.5" 
                  className="form-input" 
                  value={healthConfig.threshold_healthy}
                  onChange={(e) => setHealthConfig({ ...healthConfig, threshold_healthy: parseFloat(e.target.value) })}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Needs Attention Minimum Cutoff (Score &ge;)</label>
                <input 
                  type="number" 
                  step="0.5" 
                  className="form-input" 
                  value={healthConfig.threshold_needs_attention}
                  onChange={(e) => setHealthConfig({ ...healthConfig, threshold_needs_attention: parseFloat(e.target.value) })}
                />
              </div>
            </div>

            <h4 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px' }}>Factor Scoring Weights (Must sum to 1.0)</h4>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
              <div className="form-group">
                <label className="form-label">Milestone Weight (Default: 0.25)</label>
                <input 
                  type="number" 
                  step="0.05" 
                  className="form-input" 
                  value={healthConfig.weight_milestone}
                  onChange={(e) => setHealthConfig({ ...healthConfig, weight_milestone: parseFloat(e.target.value) })}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Task Weight (Default: 0.15)</label>
                <input 
                  type="number" 
                  step="0.05" 
                  className="form-input" 
                  value={healthConfig.weight_task}
                  onChange={(e) => setHealthConfig({ ...healthConfig, weight_task: parseFloat(e.target.value) })}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Timeliness Weight (Default: 0.15)</label>
                <input 
                  type="number" 
                  step="0.05" 
                  className="form-input" 
                  value={healthConfig.weight_timeliness}
                  onChange={(e) => setHealthConfig({ ...healthConfig, weight_timeliness: parseFloat(e.target.value) })}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Review Marks Weight (Default: 0.15)</label>
                <input 
                  type="number" 
                  step="0.05" 
                  className="form-input" 
                  value={healthConfig.weight_review}
                  onChange={(e) => setHealthConfig({ ...healthConfig, weight_review: parseFloat(e.target.value) })}
                />
              </div>

              <div className="form-group">
                <label className="form-label">GitHub Activity Weight (Default: 0.15)</label>
                <input 
                  type="number" 
                  step="0.05" 
                  className="form-input" 
                  value={healthConfig.weight_github}
                  onChange={(e) => setHealthConfig({ ...healthConfig, weight_github: parseFloat(e.target.value) })}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Guide Feedback Weight (Default: 0.10)</label>
                <input 
                  type="number" 
                  step="0.05" 
                  className="form-input" 
                  value={healthConfig.weight_feedback}
                  onChange={(e) => setHealthConfig({ ...healthConfig, weight_feedback: parseFloat(e.target.value) })}
                />
              </div>
            </div>

            <button type="submit" className="btn btn-primary" style={{ marginTop: '14px' }}>
              Save Formula Configuration
            </button>
          </form>
        </div>
      )}

      {/* TAB 3: SYSTEM SETTINGS */}
      {activeTab === 'system_settings' && config && (
        <div className="card" style={{ maxWidth: '650px' }}>
          <div className="card-header">
            <h3 className="card-title">Academic Year & Cycle Settings</h3>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div className="form-group">
              <label className="form-label">Department Name</label>
              <input type="text" className="form-input" value={config.department_name} readOnly />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
              <div className="form-group">
                <label className="form-label">Academic Year</label>
                <input type="text" className="form-input" value={config.academic_year} readOnly />
              </div>

              <div className="form-group">
                <label className="form-label">Current Semester</label>
                <input type="text" className="form-input" value={`Semester ${config.current_semester}`} readOnly />
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Project Cycle Status</label>
              <input type="text" className="form-input" value={config.project_cycle_status} readOnly />
            </div>
          </div>
        </div>
      )}

      {/* MODAL: ADD USER */}
      <Modal isOpen={isAddUserModalOpen} onClose={() => setIsAddUserModalOpen(false)} title="Create User Account">
        <form onSubmit={handleCreateUser}>
          <div className="form-group">
            <label className="form-label">Full Name</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Dr. Ramesh Kumar" 
              value={newUser.full_name} 
              onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input 
              type="email" 
              className="form-input" 
              placeholder="e.g. ramesh.kumar@pulse.edu" 
              value={newUser.email} 
              onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} 
              required 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">User Role</label>
              <select 
                className="form-select" 
                value={newUser.role} 
                onChange={(e) => setNewUser({ ...newUser, role: e.target.value })}
              >
                <option value="STUDENT">Student</option>
                <option value="PROJECT_GUIDE">Project Guide (Faculty)</option>
                <option value="COORDINATOR">Project Coordinator</option>
                <option value="DEPARTMENT_ADMIN">Department Administrator</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Roll Number / Designation</label>
              <input 
                type="text" 
                className="form-input" 
                placeholder="22CS0109 or Assoc. Prof" 
                value={newUser.role === 'STUDENT' ? newUser.roll_number : newUser.designation} 
                onChange={(e) => {
                  if (newUser.role === 'STUDENT') setNewUser({ ...newUser, roll_number: e.target.value });
                  else setNewUser({ ...newUser, designation: e.target.value });
                }} 
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Initial Password</label>
            <input 
              type="password" 
              className="form-input" 
              value={newUser.password} 
              onChange={(e) => setNewUser({ ...newUser, password: e.target.value })} 
              required 
            />
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: '100%', marginTop: '8px' }}>
            Create Account
          </button>
        </form>
      </Modal>

    </div>
  );
};
