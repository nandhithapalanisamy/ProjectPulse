import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { Modal } from '../components/Modal';
import { 
  CheckSquare, 
  Clock, 
  Filter, 
  AlertCircle, 
  Plus, 
  Edit2, 
  Trash2, 
  Columns, 
  List, 
  User, 
  Calendar, 
  ArrowRight, 
  ArrowLeft,
  CheckCircle2,
  PieChart as PieIcon,
  BarChart2
} from 'lucide-react';
import { 
  PieChart, 
  Pie, 
  Cell, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Legend 
} from 'recharts';
import { useAuth } from '../context/AuthContext';

export const TaskBoardPage = () => {
  const [searchParams] = useSearchParams();
  const urlProjectId = searchParams.get('project_id');

  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [tasks, setTasks] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [teamMembers, setTeamMembers] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters & Views
  const [viewMode, setViewMode] = useState('kanban'); // 'kanban' | 'table'
  const [showCharts, setShowCharts] = useState(true);
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [priorityFilter, setPriorityFilter] = useState('ALL');
  const [assigneeFilter, setAssigneeFilter] = useState('ALL');

  // Modals
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [selectedTask, setSelectedTask] = useState(null);

  // Form State
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    milestone_id: '',
    assigned_student_id: '',
    priority: 'MEDIUM',
    due_date: new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0],
    status: 'TODO'
  });

  const { user, role } = useAuth();
  const navigate = useNavigate();

  const isStudent = role === 'STUDENT';
  const isFacultyOrAdmin = ['PROJECT_GUIDE', 'COORDINATOR', 'PROJECT_COORDINATOR', 'HOD', 'DEPARTMENT_ADMIN', 'SUPER_ADMIN'].includes(role);

  useEffect(() => {
    fetchInitialProjects();
  }, []);

  const fetchInitialProjects = async () => {
    try {
      setLoading(true);
      const res = await api.get('/projects/');
      setProjects(res.data);
      if (res.data.length > 0) {
        const targetId = urlProjectId || res.data[0].project_id;
        setSelectedProjectId(targetId);
        loadProjectContext(targetId);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const loadProjectContext = async (pId) => {
    try {
      const [tRes, mRes, teamRes] = await Promise.all([
        api.get(`/tasks/project/${pId}`),
        api.get(`/milestones/project/${pId}`).catch(() => ({ data: [] })),
        api.get(`/teams/${pId}`).catch(() => ({ data: { members: [] } }))
      ]);
      setTasks(tRes.data);
      setMilestones(mRes.data);
      setTeamMembers(teamRes.data?.members || []);
    } catch (err) {
      console.error(err);
    }
  };

  const handleProjectSelect = (e) => {
    const pId = e.target.value;
    setSelectedProjectId(pId);
    loadProjectContext(pId);
  };

  const openCreateModal = () => {
    if (isStudent) {
      alert("Faculty assigns tasks. Students update only their assigned tasks.");
      return;
    }
    setFormData({
      title: '',
      description: '',
      milestone_id: milestones[0]?.id || '',
      assigned_student_id: teamMembers[0]?.student_id || '',
      priority: 'MEDIUM',
      due_date: new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0],
      status: 'TODO'
    });
    setIsCreateModalOpen(true);
  };

  const openEditModal = (task) => {
    setSelectedTask(task);
    setFormData({
      title: task.title,
      description: task.description || '',
      milestone_id: task.milestone_id || '',
      assigned_student_id: task.assigned_student_id || '',
      priority: task.priority || 'MEDIUM',
      due_date: task.due_date || '',
      status: task.status || 'TODO'
    });
    setIsEditModalOpen(true);
  };

  const handleCreateTask = async (e) => {
    e.preventDefault();
    try {
      await api.post('/tasks/', {
        project_id: selectedProjectId,
        title: formData.title,
        description: formData.description,
        milestone_id: formData.milestone_id || null,
        assigned_student_id: formData.assigned_student_id || null,
        priority: formData.priority,
        due_date: formData.due_date
      });
      setIsCreateModalOpen(false);
      loadProjectContext(selectedProjectId);
    } catch (err) {
      alert('Failed to create task: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleUpdateTask = async (e) => {
    e.preventDefault();
    if (!selectedTask) return;
    try {
      const payload = isStudent 
        ? { status: formData.status } 
        : {
            title: formData.title,
            description: formData.description,
            milestone_id: formData.milestone_id || null,
            assigned_student_id: formData.assigned_student_id || null,
            priority: formData.priority,
            status: formData.status,
            due_date: formData.due_date
          };

      await api.put(`/tasks/${selectedTask.id}`, payload);
      setIsEditModalOpen(false);
      setSelectedTask(null);
      loadProjectContext(selectedProjectId);
    } catch (err) {
      alert('Failed to update task: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleDeleteTask = async (taskId) => {
    if (isStudent) {
      alert("Students cannot delete tasks assigned by faculty.");
      return;
    }
    if (!confirm('Are you sure you want to delete this task?')) return;
    try {
      await api.delete(`/tasks/${taskId}`);
      loadProjectContext(selectedProjectId);
    } catch (err) {
      alert('Failed to delete task: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleStatusChange = async (task, newStatus) => {
    // Check student ownership rule
    if (isStudent && task.assigned_student_id !== user?.id) {
      alert(`Permission restricted: You can only update tasks assigned to you. This task is assigned to ${task.assigned_student_name || 'another member'}.`);
      return;
    }
    try {
      await api.put(`/tasks/${task.id}`, { status: newStatus });
      loadProjectContext(selectedProjectId);
    } catch (err) {
      alert(err.response?.data?.detail || 'Status update failed');
    }
  };

  const handleFastToggle = async (t) => {
    const nextStatus = t.status === 'COMPLETED' ? 'TODO' : 'COMPLETED';
    handleStatusChange(t, nextStatus);
  };

  // Filter tasks
  const filteredTasks = tasks.filter(t => {
    if (statusFilter !== 'ALL' && t.status !== statusFilter) return false;
    if (priorityFilter !== 'ALL' && t.priority !== priorityFilter) return false;
    if (assigneeFilter !== 'ALL' && t.assigned_student_id !== assigneeFilter) return false;
    return true;
  });

  // Calculate Metrics
  const totalTasks = tasks.length;
  const completedTasks = tasks.filter(t => t.status === 'COMPLETED').length;
  const inProgressTasks = tasks.filter(t => t.status === 'IN_PROGRESS').length;
  const todoTasks = tasks.filter(t => t.status === 'TODO').length;
  const completionRate = totalTasks > 0 ? Math.round((completedTasks / totalTasks) * 100) : 0;
  
  const todayStr = new Date().toISOString().split('T')[0];
  const overdueTasks = tasks.filter(t => t.status !== 'COMPLETED' && t.due_date && t.due_date < todayStr).length;

  // Chart Data: Status Distribution
  const statusChartData = [
    { name: 'To Do', count: todoTasks, color: '#64748b' },
    { name: 'In Progress', count: inProgressTasks, color: '#3b82f6' },
    { name: 'Completed', count: completedTasks, color: '#10b981' }
  ];

  // Chart Data: Priority Distribution
  const priorityChartData = [
    { name: 'Critical', count: tasks.filter(t => t.priority === 'CRITICAL').length, color: '#ef4444' },
    { name: 'High', count: tasks.filter(t => t.priority === 'HIGH').length, color: '#f59e0b' },
    { name: 'Medium', count: tasks.filter(t => t.priority === 'MEDIUM').length, color: '#3b82f6' },
    { name: 'Low', count: tasks.filter(t => t.priority === 'LOW').length, color: '#94a3b8' }
  ];

  const getPriorityColor = (pri) => {
    switch (pri) {
      case 'CRITICAL': return { bg: '#fef2f2', text: '#ef4444', border: '#fca5a5' };
      case 'HIGH': return { bg: '#fffbeb', text: '#f59e0b', border: '#fcd34d' };
      case 'MEDIUM': return { bg: '#eff6ff', text: '#3b82f6', border: '#93c5fd' };
      default: return { bg: '#f8fafc', text: '#64748b', border: '#e2e8f0' };
    }
  };

  return (
    <div className="page-body">
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Project Tasks Management</h1>
          <p className="page-subtitle">
            {isStudent 
              ? 'View milestones and update status of your individually assigned tasks.' 
              : 'Faculty task assignments, priorities, deadlines, and milestone deliverables.'}
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-soft)' }}>Select Project:</span>
            <select 
              className="form-select" 
              style={{ width: 'auto', fontWeight: 600 }}
              value={selectedProjectId}
              onChange={handleProjectSelect}
            >
              {projects.map((p) => (
                <option key={p.id} value={p.project_id}>{p.project_id} - {p.title.slice(0, 32)}...</option>
              ))}
            </select>
          </div>

          {isFacultyOrAdmin && (
            <button onClick={openCreateModal} className="btn btn-primary btn-sm">
              <Plus size={16} /> Assign Task
            </button>
          )}
        </div>
      </div>

      {/* KPI Stats */}
      <div className="kpi-grid" style={{ marginBottom: '20px' }}>
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Total Tasks</span>
            <CheckSquare size={18} color="#3b82f6" />
          </div>
          <div className="kpi-value">{totalTasks}</div>
          <div className="kpi-footer">{inProgressTasks} in progress • {todoTasks} queued</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Task Completion</span>
            <CheckCircle2 size={18} color="#10b981" />
          </div>
          <div className="kpi-value">{completionRate}%</div>
          <div className="kpi-footer">{completedTasks} of {totalTasks} finished</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Active Work</span>
            <Clock size={18} color="#f59e0b" />
          </div>
          <div className="kpi-value">{inProgressTasks}</div>
          <div className="kpi-footer">Currently being executed</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Overdue Deliverables</span>
            <AlertCircle size={18} color={overdueTasks > 0 ? '#ef4444' : '#10b981'} />
          </div>
          <div className="kpi-value" style={{ color: overdueTasks > 0 ? '#ef4444' : 'inherit' }}>
            {overdueTasks}
          </div>
          <div className="kpi-footer">{overdueTasks > 0 ? 'Requires immediate attention' : 'All deadlines met'}</div>
        </div>
      </div>

      {/* VISUALIZATIONS ROW */}
      {showCharts && totalTasks > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px', marginBottom: '20px' }}>
          {/* Status Breakdown Pie */}
          <div className="card" style={{ padding: '16px 20px' }}>
            <h3 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px' }}>
              Task Status Distribution
            </h3>
            <div style={{ width: '100%', height: 200 }}>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie
                    data={statusChartData}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={65}
                    label={({ name, count }) => count > 0 ? `${name}: ${count}` : ''}
                    fontSize={11}
                  >
                    {statusChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.8rem' }} />
                  <Legend wrapperStyle={{ fontSize: '0.8rem' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Priority Breakdown Bar */}
          <div className="card" style={{ padding: '16px 20px' }}>
            <h3 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px' }}>
              Priority Velocity Breakdown
            </h3>
            <div style={{ width: '100%', height: 200 }}>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={priorityChartData} margin={{ top: 10, right: 10, left: -20, bottom: 5 }}>
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.8rem' }} />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {priorityChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Filter and View Bar */}
      <div className="card" style={{ padding: '14px 20px', marginBottom: '20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <Filter size={15} color="var(--text-soft)" />
            <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-soft)' }}>Status:</span>
            <select 
              className="form-select" 
              style={{ width: 'auto', padding: '4px 10px', fontSize: '0.82rem' }}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="ALL">All Statuses</option>
              <option value="TODO">To Do</option>
              <option value="IN_PROGRESS">In Progress</option>
              <option value="COMPLETED">Completed</option>
            </select>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-soft)' }}>Priority:</span>
            <select 
              className="form-select" 
              style={{ width: 'auto', padding: '4px 10px', fontSize: '0.82rem' }}
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
            >
              <option value="ALL">All Priorities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
              <option value="LOW">Low</option>
            </select>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.82rem', fontWeight: 600, color: 'var(--text-soft)' }}>Assignee:</span>
            <select 
              className="form-select" 
              style={{ width: 'auto', padding: '4px 10px', fontSize: '0.82rem' }}
              value={assigneeFilter}
              onChange={(e) => setAssigneeFilter(e.target.value)}
            >
              <option value="ALL">All Members</option>
              {teamMembers.map((m) => (
                <option key={m.student_id} value={m.student_id}>{m.student_name} ({m.role})</option>
              ))}
            </select>
          </div>
        </div>

        {/* View Switcher */}
        <div style={{ display: 'flex', backgroundColor: '#f1f5f9', borderRadius: '6px', padding: '3px' }}>
          <button 
            onClick={() => setViewMode('kanban')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 12px',
              fontSize: '0.82rem',
              fontWeight: 600,
              borderRadius: '4px',
              border: 'none',
              cursor: 'pointer',
              backgroundColor: viewMode === 'kanban' ? '#ffffff' : 'transparent',
              color: viewMode === 'kanban' ? 'var(--text-main)' : 'var(--text-soft)',
              boxShadow: viewMode === 'kanban' ? '0 1px 2px rgba(0,0,0,0.05)' : 'none'
            }}
          >
            <Columns size={15} /> Kanban Board
          </button>
          <button 
            onClick={() => setViewMode('table')}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              padding: '6px 12px',
              fontSize: '0.82rem',
              fontWeight: 600,
              borderRadius: '4px',
              border: 'none',
              cursor: 'pointer',
              backgroundColor: viewMode === 'table' ? '#ffffff' : 'transparent',
              color: viewMode === 'table' ? 'var(--text-main)' : 'var(--text-soft)',
              boxShadow: viewMode === 'table' ? '0 1px 2px rgba(0,0,0,0.05)' : 'none'
            }}
          >
            <List size={15} /> Table View
          </button>
        </div>
      </div>

      {/* KANBAN BOARD VIEW */}
      {viewMode === 'kanban' && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '20px', alignItems: 'start' }}>
          {/* Column 1: TO DO */}
          <div style={{ backgroundColor: '#f8fafc', borderRadius: '10px', padding: '16px', border: '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#64748b' }}></span>
                <h3 style={{ fontSize: '0.95rem', fontWeight: 700, margin: 0 }}>To Do</h3>
              </div>
              <span className="badge badge-gray">
                {filteredTasks.filter(t => t.status === 'TODO').length}
              </span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {filteredTasks.filter(t => t.status === 'TODO').map(task => renderTaskCard(task))}
              {filteredTasks.filter(t => t.status === 'TODO').length === 0 && (
                <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
                  No tasks to do
                </div>
              )}
            </div>
          </div>

          {/* Column 2: IN PROGRESS */}
          <div style={{ backgroundColor: '#f8fafc', borderRadius: '10px', padding: '16px', border: '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#3b82f6' }}></span>
                <h3 style={{ fontSize: '0.95rem', fontWeight: 700, margin: 0 }}>In Progress</h3>
              </div>
              <span className="badge badge-blue">
                {filteredTasks.filter(t => t.status === 'IN_PROGRESS').length}
              </span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {filteredTasks.filter(t => t.status === 'IN_PROGRESS').map(task => renderTaskCard(task))}
              {filteredTasks.filter(t => t.status === 'IN_PROGRESS').length === 0 && (
                <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
                  No tasks in progress
                </div>
              )}
            </div>
          </div>

          {/* Column 3: COMPLETED */}
          <div style={{ backgroundColor: '#f8fafc', borderRadius: '10px', padding: '16px', border: '1px solid #e2e8f0' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span style={{ width: '10px', height: '10px', borderRadius: '50%', backgroundColor: '#10b981' }}></span>
                <h3 style={{ fontSize: '0.95rem', fontWeight: 700, margin: 0 }}>Completed</h3>
              </div>
              <span className="badge badge-healthy">
                {filteredTasks.filter(t => t.status === 'COMPLETED').length}
              </span>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {filteredTasks.filter(t => t.status === 'COMPLETED').map(task => renderTaskCard(task))}
              {filteredTasks.filter(t => t.status === 'COMPLETED').length === 0 && (
                <div style={{ padding: '24px', textAlign: 'center', color: '#94a3b8', fontSize: '0.85rem' }}>
                  No completed tasks
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TABLE VIEW */}
      {viewMode === 'table' && (
        <div className="card">
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th style={{ width: '40px' }}>Done</th>
                  <th>Task Title & Scope</th>
                  <th>Milestone Link</th>
                  <th>Assigned Student</th>
                  <th>Priority</th>
                  <th>Due Date</th>
                  <th>Status</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredTasks.map((t) => {
                  const pri = getPriorityColor(t.priority);
                  const isOverdue = t.status !== 'COMPLETED' && t.due_date && t.due_date < todayStr;
                  const canModify = !isStudent || t.assigned_student_id === user?.id;
                  return (
                    <tr key={t.id}>
                      <td>
                        <input 
                          type="checkbox" 
                          checked={t.status === 'COMPLETED'} 
                          disabled={!canModify}
                          onChange={() => handleFastToggle(t)}
                          style={{ cursor: canModify ? 'pointer' : 'not-allowed', width: '16px', height: '16px', opacity: canModify ? 1 : 0.5 }}
                          title={canModify ? 'Toggle status' : 'Only assigned student or faculty can modify'}
                        />
                      </td>
                      <td>
                        <div style={{ 
                          fontWeight: 700, 
                          color: t.status === 'COMPLETED' ? '#94a3b8' : 'var(--text-main)', 
                          textDecoration: t.status === 'COMPLETED' ? 'line-through' : 'none' 
                        }}>
                          {t.title}
                        </div>
                        {t.description && (
                          <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)', marginTop: '2px' }}>{t.description}</div>
                        )}
                      </td>
                      <td>
                        <span style={{ fontSize: '0.8rem', color: 'var(--text-soft)' }}>
                          {t.milestone_title?.split(':')[0] || 'General'}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <User size={14} color="var(--text-soft)" />
                          <span style={{ fontWeight: 600, fontSize: '0.85rem' }}>{t.assigned_student_name || 'Unassigned'}</span>
                        </div>
                      </td>
                      <td>
                        <span style={{ 
                          fontSize: '0.75rem', 
                          fontWeight: 700, 
                          color: pri.text,
                          backgroundColor: pri.bg,
                          border: `1px solid ${pri.border}`,
                          padding: '2px 8px',
                          borderRadius: '4px'
                        }}>
                          {t.priority}
                        </span>
                      </td>
                      <td>
                        <div style={{ 
                          fontSize: '0.85rem', 
                          fontWeight: isOverdue ? 700 : 500,
                          color: isOverdue ? '#ef4444' : 'var(--text-soft)',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '4px'
                        }}>
                          {isOverdue && <AlertCircle size={14} />}
                          {t.due_date}
                        </div>
                      </td>
                      <td>
                        <StatusBadge status={t.status} />
                      </td>
                      <td style={{ textAlign: 'right' }}>
                        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '6px' }}>
                          {canModify && (
                            <button 
                              onClick={() => openEditModal(t)}
                              className="btn btn-secondary btn-sm"
                              style={{ padding: '4px 8px' }}
                              title="Edit Task"
                            >
                              <Edit2 size={13} />
                            </button>
                          )}
                          {isFacultyOrAdmin && (
                            <button 
                              onClick={() => handleDeleteTask(t.id)}
                              className="btn btn-secondary btn-sm"
                              style={{ padding: '4px 8px', color: '#ef4444' }}
                              title="Delete Task"
                            >
                              <Trash2 size={13} />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
                {filteredTasks.length === 0 && (
                  <tr>
                    <td colSpan="8" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                      No tasks match the active filters for this project.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* CREATE TASK MODAL */}
      <Modal 
        isOpen={isCreateModalOpen} 
        onClose={() => setIsCreateModalOpen(false)} 
        title="Faculty Task Assignment"
        maxWidth="550px"
      >
        <form onSubmit={handleCreateTask} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Task Title *
            </label>
            <input 
              type="text" 
              required
              className="form-input" 
              placeholder="e.g. Design Database Schema for Patient Records"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Description & Acceptance Criteria
            </label>
            <textarea 
              rows="3"
              className="form-input" 
              placeholder="Detailed description of what needs to be implemented..."
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Milestone Target
              </label>
              <select 
                className="form-select"
                value={formData.milestone_id}
                onChange={(e) => setFormData({ ...formData, milestone_id: e.target.value })}
              >
                <option value="">General (No Milestone)</option>
                {milestones.map((m) => (
                  <option key={m.id} value={m.id}>{m.title}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Assigned Student Member *
              </label>
              <select 
                className="form-select"
                required
                value={formData.assigned_student_id}
                onChange={(e) => setFormData({ ...formData, assigned_student_id: e.target.value })}
              >
                <option value="">Select Student...</option>
                {teamMembers.map((m) => (
                  <option key={m.student_id} value={m.student_id}>{m.student_name} ({m.role})</option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Priority
              </label>
              <select 
                className="form-select"
                value={formData.priority}
                onChange={(e) => setFormData({ ...formData, priority: e.target.value })}
              >
                <option value="LOW">Low</option>
                <option value="MEDIUM">Medium</option>
                <option value="HIGH">High</option>
                <option value="CRITICAL">Critical</option>
              </select>
            </div>

            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Due Date *
              </label>
              <input 
                type="date" 
                required
                className="form-input"
                value={formData.due_date}
                onChange={(e) => setFormData({ ...formData, due_date: e.target.value })}
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
            <button 
              type="button" 
              onClick={() => setIsCreateModalOpen(false)} 
              className="btn btn-secondary btn-sm"
            >
              Cancel
            </button>
            <button 
              type="submit" 
              className="btn btn-primary btn-sm"
            >
              Assign Task
            </button>
          </div>
        </form>
      </Modal>

      {/* EDIT TASK MODAL */}
      <Modal 
        isOpen={isEditModalOpen} 
        onClose={() => setIsEditModalOpen(false)} 
        title={isStudent ? "Update Task Status" : "Edit Project Task"}
        maxWidth="550px"
      >
        <form onSubmit={handleUpdateTask} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Task Title
            </label>
            <input 
              type="text" 
              required
              disabled={isStudent}
              className="form-input" 
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Description & Scope
            </label>
            <textarea 
              rows="3"
              disabled={isStudent}
              className="form-input" 
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: isStudent ? '1fr' : '1fr 1fr', gap: '12px' }}>
            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Status *
              </label>
              <select 
                className="form-select"
                value={formData.status}
                onChange={(e) => setFormData({ ...formData, status: e.target.value })}
              >
                <option value="TODO">To Do</option>
                <option value="IN_PROGRESS">In Progress</option>
                <option value="COMPLETED">Completed</option>
              </select>
            </div>

            {!isStudent && (
              <div>
                <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                  Assigned Student
                </label>
                <select 
                  className="form-select"
                  value={formData.assigned_student_id}
                  onChange={(e) => setFormData({ ...formData, assigned_student_id: e.target.value })}
                >
                  <option value="">Unassigned</option>
                  {teamMembers.map((m) => (
                    <option key={m.student_id} value={m.student_id}>{m.student_name} ({m.role})</option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {!isStudent && (
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <div>
                <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                  Priority
                </label>
                <select 
                  className="form-select"
                  value={formData.priority}
                  onChange={(e) => setFormData({ ...formData, priority: e.target.value })}
                >
                  <option value="LOW">Low</option>
                  <option value="MEDIUM">Medium</option>
                  <option value="HIGH">High</option>
                  <option value="CRITICAL">Critical</option>
                </select>
              </div>

              <div>
                <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                  Due Date
                </label>
                <input 
                  type="date" 
                  className="form-input"
                  value={formData.due_date}
                  onChange={(e) => setFormData({ ...formData, due_date: e.target.value })}
                />
              </div>
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
            <button 
              type="button" 
              onClick={() => setIsEditModalOpen(false)} 
              className="btn btn-secondary btn-sm"
            >
              Cancel
            </button>
            <button 
              type="submit" 
              className="btn btn-primary btn-sm"
            >
              {isStudent ? 'Update Status' : 'Save Changes'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );

  function renderTaskCard(task) {
    const pri = getPriorityColor(task.priority);
    const isOverdue = task.status !== 'COMPLETED' && task.due_date && task.due_date < todayStr;
    const canModify = !isStudent || task.assigned_student_id === user?.id;

    return (
      <div 
        key={task.id} 
        style={{ 
          backgroundColor: '#ffffff', 
          borderRadius: '8px', 
          padding: '14px', 
          boxShadow: '0 1px 3px rgba(0,0,0,0.06)', 
          border: '1px solid #e2e8f0',
          display: 'flex',
          flexDirection: 'column',
          gap: '10px'
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px' }}>
          <span style={{ 
            fontSize: '0.72rem', 
            fontWeight: 700, 
            color: pri.text,
            backgroundColor: pri.bg,
            border: `1px solid ${pri.border}`,
            padding: '2px 7px',
            borderRadius: '4px'
          }}>
            {task.priority}
          </span>

          <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            {canModify && (
              <button 
                onClick={() => openEditModal(task)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#94a3b8', padding: '2px' }}
                title={isStudent ? "Update Status" : "Edit"}
              >
                <Edit2 size={13} />
              </button>
            )}
            {isFacultyOrAdmin && (
              <button 
                onClick={() => handleDeleteTask(task.id)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#ef4444', padding: '2px' }}
                title="Delete"
              >
                <Trash2 size={13} />
              </button>
            )}
          </div>
        </div>

        <div>
          <div style={{ 
            fontWeight: 700, 
            fontSize: '0.9rem', 
            color: task.status === 'COMPLETED' ? '#94a3b8' : 'var(--text-main)',
            textDecoration: task.status === 'COMPLETED' ? 'line-through' : 'none'
          }}>
            {task.title}
          </div>
          {task.description && (
            <div style={{ fontSize: '0.78rem', color: 'var(--text-soft)', marginTop: '4px', lineHeight: 1.4 }}>
              {task.description.slice(0, 90)}{task.description.length > 90 ? '...' : ''}
            </div>
          )}
        </div>

        {task.milestone_title && (
          <div style={{ fontSize: '0.72rem', color: '#475569', backgroundColor: '#f1f5f9', padding: '2px 8px', borderRadius: '4px', alignSelf: 'flex-start' }}>
            🎯 {task.milestone_title.split(':')[0]}
          </div>
        )}

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingTop: '8px', borderTop: '1px solid #f1f5f9', fontSize: '0.78rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '4px', color: 'var(--text-soft)' }}>
            <User size={13} />
            <span style={{ fontWeight: 600 }}>{task.assigned_student_name || 'Unassigned'}</span>
          </div>

          <div style={{ 
            display: 'flex', 
            alignItems: 'center', 
            gap: '3px',
            fontWeight: isOverdue ? 700 : 500,
            color: isOverdue ? '#ef4444' : 'var(--text-soft)'
          }}>
            <Calendar size={13} />
            <span>{task.due_date}</span>
          </div>
        </div>

        {/* Quick Stage Shifters */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '2px' }}>
          {canModify && task.status !== 'TODO' ? (
            <button 
              onClick={() => handleStatusChange(task, task.status === 'COMPLETED' ? 'IN_PROGRESS' : 'TODO')}
              className="btn btn-secondary btn-sm"
              style={{ fontSize: '0.72rem', padding: '2px 6px', display: 'flex', alignItems: 'center', gap: '3px' }}
              title="Move backward"
            >
              <ArrowLeft size={11} /> {task.status === 'COMPLETED' ? 'In Progress' : 'To Do'}
            </button>
          ) : <div></div>}

          {canModify && task.status !== 'COMPLETED' ? (
            <button 
              onClick={() => handleStatusChange(task, task.status === 'TODO' ? 'IN_PROGRESS' : 'COMPLETED')}
              className="btn btn-primary btn-sm"
              style={{ fontSize: '0.72rem', padding: '2px 6px', display: 'flex', alignItems: 'center', gap: '3px' }}
              title="Advance forward"
            >
              {task.status === 'TODO' ? 'In Progress' : 'Done'} <ArrowRight size={11} />
            </button>
          ) : task.status === 'COMPLETED' ? (
            <span style={{ fontSize: '0.72rem', color: '#10b981', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '3px' }}>
              <CheckCircle2 size={13} /> Completed
            </span>
          ) : !canModify ? (
            <span style={{ fontSize: '0.7rem', color: 'var(--text-soft)' }}>
              Assigned to {task.assigned_student_name?.split(' ')[0] || 'member'}
            </span>
          ) : null}
        </div>
      </div>
    );
  }
};
