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
  Award,
  Building2,
  Edit2,
  Trash2,
  Search,
  Filter,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';
import { Modal } from '../components/Modal';

export const AdminDashboard = () => {
  const [users, setUsers] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [stats, setStats] = useState(null);
  const [config, setConfig] = useState(null);
  const [healthConfig, setHealthConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('users'); // 'users' | 'departments' | 'health_config' | 'system_settings'

  // User filters & search
  const [userSearch, setUserSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('ALL');

  // Modals: Users
  const [isAddUserModalOpen, setIsAddUserModalOpen] = useState(false);
  const [isEditUserModalOpen, setIsEditUserModalOpen] = useState(false);
  const [selectedUser, setSelectedUser] = useState(null);
  const [newUser, setNewUser] = useState({
    email: '',
    password: 'Pulse@123',
    full_name: '',
    role: 'STUDENT',
    department: 'Computer Science & Engineering',
    phone: '',
    roll_number: '',
    designation: '',
    max_guide_capacity: 6
  });
  const [editUserData, setEditUserData] = useState({
    full_name: '',
    email: '',
    role: 'STUDENT',
    department: 'Computer Science & Engineering',
    phone: '',
    roll_number: '',
    designation: '',
    max_guide_capacity: 6
  });

  // Modals: Departments
  const [isAddDeptModalOpen, setIsAddDeptModalOpen] = useState(false);
  const [isEditDeptModalOpen, setIsEditDeptModalOpen] = useState(false);
  const [selectedDept, setSelectedDept] = useState(null);
  const [newDept, setNewDept] = useState({
    name: '',
    code: '',
    academic_year: '2025-2026',
    hod_name: '',
    is_active: true
  });
  const [editDeptData, setEditDeptData] = useState({
    name: '',
    code: '',
    academic_year: '2025-2026',
    hod_name: '',
    is_active: true
  });

  const [seeding, setSeeding] = useState(false);
  const [seedMessage, setSeedMessage] = useState('');

  useEffect(() => {
    fetchAdminData();
  }, []);

  const fetchAdminData = async () => {
    try {
      setLoading(true);
      const [uRes, dRes, sRes, cRes, hRes] = await Promise.all([
        api.get('/users/'),
        api.get('/departments/').catch(() => ({ data: [] })),
        api.get('/admin/system-stats'),
        api.get('/admin/config'),
        api.get('/health/config')
      ]);
      setUsers(uRes.data);
      setDepartments(dRes.data);
      setStats(sRes.data);
      setConfig(cRes.data);
      setHealthConfig(hRes.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  // USER CRUD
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
        designation: '',
        max_guide_capacity: 6
      });
      fetchAdminData();
      alert('User account created successfully!');
    } catch (err) {
      alert("Failed to create user: " + (err.response?.data?.detail || err.message));
    }
  };

  const openEditUser = (user) => {
    setSelectedUser(user);
    setEditUserData({
      full_name: user.full_name || '',
      email: user.email || '',
      role: user.role || 'STUDENT',
      department: user.department || 'Computer Science & Engineering',
      phone: user.phone || '',
      roll_number: user.roll_number || '',
      designation: user.designation || '',
      max_guide_capacity: user.max_guide_capacity || 6
    });
    setIsEditUserModalOpen(true);
  };

  const handleUpdateUser = async (e) => {
    e.preventDefault();
    if (!selectedUser) return;
    try {
      await api.put(`/users/${selectedUser.id}`, editUserData);
      setIsEditUserModalOpen(false);
      setSelectedUser(null);
      fetchAdminData();
      alert('User details updated successfully!');
    } catch (err) {
      alert("Failed to update user: " + (err.response?.data?.detail || err.message));
    }
  };

  const handleDeleteUser = async (userId) => {
    if (!confirm("Are you sure you want to permanently delete this user? This cannot be undone.")) return;
    try {
      await api.delete(`/users/${userId}`);
      fetchAdminData();
      alert("User deleted successfully.");
    } catch (err) {
      alert("Delete failed: " + (err.response?.data?.detail || err.message));
    }
  };

  // DEPARTMENT CRUD
  const handleCreateDept = async (e) => {
    e.preventDefault();
    try {
      await api.post('/departments/', newDept);
      setIsAddDeptModalOpen(false);
      setNewDept({
        name: '',
        code: '',
        academic_year: '2025-2026',
        hod_name: '',
        is_active: true
      });
      fetchAdminData();
      alert('Department created successfully!');
    } catch (err) {
      alert("Failed to create department: " + (err.response?.data?.detail || err.message));
    }
  };

  const openEditDept = (dept) => {
    setSelectedDept(dept);
    setEditDeptData({
      name: dept.name,
      code: dept.code,
      academic_year: dept.academic_year || '2025-2026',
      hod_name: dept.hod_name || '',
      is_active: dept.is_active !== undefined ? dept.is_active : true
    });
    setIsEditDeptModalOpen(true);
  };

  const handleUpdateDept = async (e) => {
    e.preventDefault();
    if (!selectedDept) return;
    try {
      await api.put(`/departments/${selectedDept.id || selectedDept.department_id}`, editDeptData);
      setIsEditDeptModalOpen(false);
      setSelectedDept(null);
      fetchAdminData();
      alert('Department updated successfully!');
    } catch (err) {
      alert("Failed to update department: " + (err.response?.data?.detail || err.message));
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

  // Filter users
  const filteredUsers = users.filter(u => {
    if (roleFilter !== 'ALL' && u.role !== roleFilter) return false;
    if (userSearch) {
      const q = userSearch.toLowerCase();
      const matchName = u.full_name?.toLowerCase().includes(q);
      const matchEmail = u.email?.toLowerCase().includes(q);
      const matchRoll = u.roll_number?.toLowerCase().includes(q);
      const matchDept = u.department?.toLowerCase().includes(q);
      if (!matchName && !matchEmail && !matchRoll && !matchDept) return false;
    }
    return true;
  });

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Department Administrator Console</h1>
          <p className="page-subtitle">User roles, academic departments, AI health parameters, and system database management.</p>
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
            <span className="kpi-title">Departments</span>
            <Building2 size={18} color="#6366f1" />
          </div>
          <div className="kpi-value">{departments.length}</div>
          <div className="kpi-footer">Active academic divisions</div>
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
          onClick={() => setActiveTab('departments')} 
          className={`tab-btn ${activeTab === 'departments' ? 'active' : ''}`}
        >
          <Building2 size={16} /> Academic Departments ({departments.length})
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
          <div className="card-header" style={{ flexWrap: 'wrap', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flex: 1, minWidth: '220px' }}>
              <Search size={16} color="var(--text-soft)" />
              <input 
                type="text" 
                placeholder="Search user by name, email, roll number, or department..." 
                className="form-input" 
                style={{ padding: '6px 12px', fontSize: '0.85rem' }}
                value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)}
              />
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                <Filter size={15} color="var(--text-soft)" />
                <select 
                  className="form-select" 
                  style={{ width: 'auto', padding: '6px 12px', fontSize: '0.85rem' }}
                  value={roleFilter}
                  onChange={(e) => setRoleFilter(e.target.value)}
                >
                  <option value="ALL">All Roles</option>
                  <option value="STUDENT">Student</option>
                  <option value="PROJECT_GUIDE">Project Guide</option>
                  <option value="COORDINATOR">Coordinator</option>
                  <option value="CLASS_ADVISOR">Class Advisor</option>
                  <option value="HOD">HOD</option>
                  <option value="DEPARTMENT_ADMIN">Department Admin</option>
                </select>
              </div>

              <button onClick={() => setIsAddUserModalOpen(true)} className="btn btn-primary btn-sm">
                <Plus size={14} /> Add User
              </button>
            </div>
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
                  <th>Capacity / Stats</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredUsers.map((u) => (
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
                      {u.role === 'PROJECT_GUIDE' ? (
                        <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>
                          {u.current_projects || 0}/{u.max_guide_capacity || 6} projects ({u.available_slots || 0} slots left)
                        </span>
                      ) : (
                        <span className="badge badge-healthy">Active</span>
                      )}
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '6px' }}>
                        <button 
                          onClick={() => openEditUser(u)} 
                          className="btn btn-secondary btn-sm"
                          style={{ padding: '4px 8px' }}
                          title="Edit User"
                        >
                          <Edit2 size={13} />
                        </button>
                        <button 
                          onClick={() => handleDeleteUser(u.id)} 
                          className="btn btn-secondary btn-sm"
                          style={{ padding: '4px 8px', color: '#ef4444' }}
                          title="Delete User"
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
                {filteredUsers.length === 0 && (
                  <tr>
                    <td colSpan="7" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                      No users match the search criteria.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: DEPARTMENTS */}
      {activeTab === 'departments' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Academic Departments Management</h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                Engineering divisions, departmental codes, coordinators, and project quotas
              </p>
            </div>
            <button onClick={() => setIsAddDeptModalOpen(true)} className="btn btn-primary btn-sm">
              <Plus size={14} /> Add Department
            </button>
          </div>

          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Department Code</th>
                  <th>Department Name</th>
                  <th>Academic Year</th>
                  <th>HOD</th>
                  <th>Projects Count</th>
                  <th>Students</th>
                  <th>Faculty</th>
                  <th>Status</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {departments.map((d) => (
                  <tr key={d.id || d.department_id}>
                    <td>
                      <span className="badge badge-gray" style={{ fontWeight: 800, fontSize: '0.85rem' }}>
                        {d.code}
                      </span>
                    </td>
                    <td>
                      <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{d.name}</div>
                    </td>
                    <td>{d.academic_year}</td>
                    <td>{d.hod_name || 'Unassigned'}</td>
                    <td>
                      <span style={{ fontWeight: 700, color: 'var(--primary)' }}>{d.total_projects || 0}</span>
                    </td>
                    <td>{d.total_students || 0}</td>
                    <td>{d.total_faculty || 0}</td>
                    <td>
                      <span className={`badge ${d.is_active ? 'badge-healthy' : 'badge-gray'}`}>
                        {d.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <button 
                        onClick={() => openEditDept(d)} 
                        className="btn btn-secondary btn-sm"
                        style={{ padding: '4px 8px' }}
                        title="Edit Department"
                      >
                        <Edit2 size={13} />
                      </button>
                    </td>
                  </tr>
                ))}
                {departments.length === 0 && (
                  <tr>
                    <td colSpan="9" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                      No academic departments found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: AI HEALTH WEIGHTS & CONFIG */}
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

      {/* TAB 4: SYSTEM SETTINGS */}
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
        <form onSubmit={handleCreateUser} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="form-group">
            <label className="form-label">Full Name *</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Dr. Ramesh Kumar or Aarav Patel" 
              value={newUser.full_name} 
              onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Email Address *</label>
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
                <option value="CLASS_ADVISOR">Class Advisor</option>
                <option value="HOD">Head of Department (HOD)</option>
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

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Department</label>
              <input 
                type="text" 
                className="form-input" 
                value={newUser.department} 
                onChange={(e) => setNewUser({ ...newUser, department: e.target.value })} 
              />
            </div>

            {newUser.role === 'PROJECT_GUIDE' && (
              <div className="form-group">
                <label className="form-label">Max Mentorship Capacity</label>
                <input 
                  type="number" 
                  className="form-input" 
                  min="1"
                  max="15"
                  value={newUser.max_guide_capacity} 
                  onChange={(e) => setNewUser({ ...newUser, max_guide_capacity: parseInt(e.target.value) })} 
                />
              </div>
            )}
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

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
            <button type="button" onClick={() => setIsAddUserModalOpen(false)} className="btn btn-secondary btn-sm">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary btn-sm">
              Create Account
            </button>
          </div>
        </form>
      </Modal>

      {/* MODAL: EDIT USER */}
      <Modal isOpen={isEditUserModalOpen} onClose={() => setIsEditUserModalOpen(false)} title="Edit User Account">
        <form onSubmit={handleUpdateUser} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="form-group">
            <label className="form-label">Full Name *</label>
            <input 
              type="text" 
              className="form-input" 
              value={editUserData.full_name} 
              onChange={(e) => setEditUserData({ ...editUserData, full_name: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Email Address *</label>
            <input 
              type="email" 
              className="form-input" 
              value={editUserData.email} 
              onChange={(e) => setEditUserData({ ...editUserData, email: e.target.value })} 
              required 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">User Role</label>
              <select 
                className="form-select" 
                value={editUserData.role} 
                onChange={(e) => setEditUserData({ ...editUserData, role: e.target.value })}
              >
                <option value="STUDENT">Student</option>
                <option value="PROJECT_GUIDE">Project Guide (Faculty)</option>
                <option value="COORDINATOR">Project Coordinator</option>
                <option value="CLASS_ADVISOR">Class Advisor</option>
                <option value="HOD">Head of Department (HOD)</option>
                <option value="DEPARTMENT_ADMIN">Department Administrator</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Roll Number / Designation</label>
              <input 
                type="text" 
                className="form-input" 
                value={editUserData.role === 'STUDENT' ? editUserData.roll_number : editUserData.designation} 
                onChange={(e) => {
                  if (editUserData.role === 'STUDENT') setEditUserData({ ...editUserData, roll_number: e.target.value });
                  else setEditUserData({ ...editUserData, designation: e.target.value });
                }} 
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Department</label>
              <input 
                type="text" 
                className="form-input" 
                value={editUserData.department} 
                onChange={(e) => setEditUserData({ ...editUserData, department: e.target.value })} 
              />
            </div>

            {editUserData.role === 'PROJECT_GUIDE' && (
              <div className="form-group">
                <label className="form-label">Max Mentorship Capacity</label>
                <input 
                  type="number" 
                  className="form-input" 
                  min="1"
                  max="15"
                  value={editUserData.max_guide_capacity} 
                  onChange={(e) => setEditUserData({ ...editUserData, max_guide_capacity: parseInt(e.target.value) })} 
                />
              </div>
            )}
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
            <button type="button" onClick={() => setIsEditUserModalOpen(false)} className="btn btn-secondary btn-sm">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary btn-sm">
              Save Changes
            </button>
          </div>
        </form>
      </Modal>

      {/* MODAL: ADD DEPARTMENT */}
      <Modal isOpen={isAddDeptModalOpen} onClose={() => setIsAddDeptModalOpen(false)} title="Add Academic Department">
        <form onSubmit={handleCreateDept} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="form-group">
            <label className="form-label">Department Name *</label>
            <input 
              type="text" 
              required
              className="form-input" 
              placeholder="e.g. Information Technology" 
              value={newDept.name} 
              onChange={(e) => setNewDept({ ...newDept, name: e.target.value })} 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Department Code *</label>
              <input 
                type="text" 
                required
                className="form-input" 
                placeholder="e.g. IT" 
                value={newDept.code} 
                onChange={(e) => setNewDept({ ...newDept, code: e.target.value })} 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Academic Year</label>
              <input 
                type="text" 
                className="form-input" 
                value={newDept.academic_year} 
                onChange={(e) => setNewDept({ ...newDept, academic_year: e.target.value })} 
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">HOD Name</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. Dr. K. Ramanathan" 
              value={newDept.hod_name} 
              onChange={(e) => setNewDept({ ...newDept, hod_name: e.target.value })} 
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
            <button type="button" onClick={() => setIsAddDeptModalOpen(false)} className="btn btn-secondary btn-sm">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary btn-sm">
              Create Department
            </button>
          </div>
        </form>
      </Modal>

      {/* MODAL: EDIT DEPARTMENT */}
      <Modal isOpen={isEditDeptModalOpen} onClose={() => setIsEditDeptModalOpen(false)} title="Edit Academic Department">
        <form onSubmit={handleUpdateDept} style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
          <div className="form-group">
            <label className="form-label">Department Name *</label>
            <input 
              type="text" 
              required
              className="form-input" 
              value={editDeptData.name} 
              onChange={(e) => setEditDeptData({ ...editDeptData, name: e.target.value })} 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Department Code</label>
              <input 
                type="text" 
                className="form-input" 
                value={editDeptData.code} 
                readOnly
              />
            </div>

            <div className="form-group">
              <label className="form-label">Academic Year</label>
              <input 
                type="text" 
                className="form-input" 
                value={editDeptData.academic_year} 
                onChange={(e) => setEditDeptData({ ...editDeptData, academic_year: e.target.value })} 
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">HOD Name</label>
            <input 
              type="text" 
              className="form-input" 
              value={editDeptData.hod_name} 
              onChange={(e) => setEditDeptData({ ...editDeptData, hod_name: e.target.value })} 
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px', marginTop: '8px' }}>
            <button type="button" onClick={() => setIsEditDeptModalOpen(false)} className="btn btn-secondary btn-sm">
              Cancel
            </button>
            <button type="submit" className="btn btn-primary btn-sm">
              Save Changes
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
