import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { ProgressBar } from '../components/ProgressBar';
import { Modal } from '../components/Modal';
import { useAuth } from '../context/AuthContext';
import { 
  Calendar, 
  CheckCircle, 
  Clock, 
  Plus, 
  Edit3, 
  Trash2, 
  CheckSquare, 
  FileText, 
  Award, 
  AlertCircle,
  FolderKanban
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Cell 
} from 'recharts';

export const MilestonesPage = () => {
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [milestones, setMilestones] = useState([]);
  const [loading, setLoading] = useState(true);

  const [searchParams, setSearchParams] = useSearchParams();
  const queryProjectId = searchParams.get('project');

  const { role, user } = useAuth();
  const navigate = useNavigate();

  const isFaculty = ['PROJECT_GUIDE', 'COORDINATOR', 'PROJECT_COORDINATOR', 'DEPARTMENT_ADMIN', 'HOD', 'SUPER_ADMIN'].includes(role);

  // Modals state
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [selectedMilestone, setSelectedMilestone] = useState(null);

  const [addForm, setAddForm] = useState({
    title: '',
    description: '',
    start_date: '',
    due_date: '',
    order_index: 1,
    submission_requirement: 'Documentation & Prototype Source'
  });

  const [editForm, setEditForm] = useState({
    title: '',
    description: '',
    start_date: '',
    due_date: '',
    order_index: 1,
    submission_requirement: '',
    status: 'NOT_STARTED',
    completion_percentage: 0,
    faculty_score: 85,
    faculty_feedback: ''
  });

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    try {
      setLoading(true);
      const res = await api.get('/projects/');
      const projs = res.data || [];
      setProjects(projs);

      if (projs.length > 0) {
        const targetId = queryProjectId && projs.some(p => p.project_id === queryProjectId)
          ? queryProjectId
          : projs[0].project_id;
        setSelectedProjectId(targetId);
        fetchMilestones(targetId);
      }
    } catch (err) {
      console.error("Failed to load projects:", err);
    } finally {
      setLoading(false);
    }
  };

  const fetchMilestones = async (pId) => {
    try {
      const res = await api.get(`/milestones/project/${pId}`);
      setMilestones(res.data || []);
    } catch (err) {
      console.error("Failed to load milestones:", err);
    }
  };

  const handleProjectSelect = (e) => {
    const pId = e.target.value;
    setSelectedProjectId(pId);
    setSearchParams({ project: pId });
    fetchMilestones(pId);
  };

  const openAddModal = () => {
    const nextOrder = milestones.length + 1;
    setAddForm({
      title: `Milestone ${nextOrder}: `,
      description: '',
      start_date: new Date().toISOString().split('T')[0],
      due_date: '',
      order_index: nextOrder,
      submission_requirement: 'Code repository commit & documentation deliverable'
    });
    setIsAddModalOpen(true);
  };

  const handleAddMilestone = async (e) => {
    e.preventDefault();
    try {
      await api.post('/milestones/', {
        project_id: selectedProjectId,
        title: addForm.title,
        description: addForm.description,
        start_date: addForm.start_date,
        due_date: addForm.due_date,
        order_index: Number(addForm.order_index),
        submission_requirement: addForm.submission_requirement
      });
      setIsAddModalOpen(false);
      fetchMilestones(selectedProjectId);
    } catch (err) {
      alert("Failed to add milestone: " + (err.response?.data?.detail || err.message));
    }
  };

  const openEditModal = (m) => {
    setSelectedMilestone(m);
    setEditForm({
      title: m.title,
      description: m.description || '',
      start_date: m.start_date || '',
      due_date: m.due_date || '',
      order_index: m.order_index || 1,
      submission_requirement: m.submission_requirement || '',
      status: m.status || 'NOT_STARTED',
      completion_percentage: m.completion_percentage || 0,
      faculty_score: m.faculty_score || 85,
      faculty_feedback: m.faculty_feedback || ''
    });
    setIsEditModalOpen(true);
  };

  const handleEditMilestone = async (e) => {
    e.preventDefault();
    if (!selectedMilestone) return;
    try {
      await api.put(`/milestones/${selectedMilestone.id}`, {
        title: editForm.title,
        description: editForm.description,
        start_date: editForm.start_date,
        due_date: editForm.due_date,
        order_index: Number(editForm.order_index),
        submission_requirement: editForm.submission_requirement,
        status: editForm.status,
        completion_percentage: Number(editForm.completion_percentage),
        faculty_score: editForm.faculty_score ? Number(editForm.faculty_score) : undefined,
        faculty_feedback: editForm.faculty_feedback || undefined
      });
      setIsEditModalOpen(false);
      fetchMilestones(selectedProjectId);
    } catch (err) {
      alert("Failed to update milestone: " + (err.response?.data?.detail || err.message));
    }
  };

  const handleDeleteMilestone = async (mId) => {
    if (!confirm("Are you sure you want to delete this milestone?")) return;
    try {
      await api.delete(`/milestones/${mId}`);
      fetchMilestones(selectedProjectId);
    } catch (err) {
      alert("Failed to delete milestone: " + (err.response?.data?.detail || err.message));
    }
  };

  const completedCount = milestones.filter(m => m.status === 'COMPLETED' || m.status === 'Completed' || m.status === 'Approved').length;
  const inProgressCount = milestones.filter(m => m.status === 'IN_PROGRESS' || m.status === 'In Progress' || m.status === 'Submitted' || m.status === 'Under Review').length;
  const avgCompletion = milestones.length > 0 
    ? Math.round(milestones.reduce((acc, m) => acc + (m.completion_percentage || 0), 0) / milestones.length)
    : 0;

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Academic Milestones & Deliverables</h1>
          <p className="page-subtitle">Sequential delivery checkpoints, deadlines, and faculty reviews.</p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-soft)' }}>Project:</span>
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

          {isFaculty && (
            <button onClick={openAddModal} className="btn btn-primary btn-sm" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
              <Plus size={15} /> Add Milestone
            </button>
          )}
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Total Milestones</span>
            <Calendar size={18} color="#2563eb" />
          </div>
          <div className="kpi-value">{milestones.length}</div>
          <div className="kpi-footer">Standard capstone lifecycle phases</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Completed</span>
            <CheckCircle size={18} color="#10b981" />
          </div>
          <div className="kpi-value" style={{ color: '#10b981' }}>{completedCount}</div>
          <div className="kpi-footer">{milestones.length > 0 ? Math.round((completedCount / milestones.length) * 100) : 0}% achieved</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">In Progress / Active</span>
            <Clock size={18} color="#f59e0b" />
          </div>
          <div className="kpi-value" style={{ color: '#f59e0b' }}>{inProgressCount}</div>
          <div className="kpi-footer">Currently active work phases</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Average Progress</span>
            <Award size={18} color="#8b5cf6" />
          </div>
          <div className="kpi-value" style={{ color: '#8b5cf6' }}>{avgCompletion}%</div>
          <div className="kpi-footer">Milestone execution rate</div>
        </div>
      </div>

      {/* Milestone Completion Progress Bar Chart */}
      {milestones.length > 0 && (
        <div className="card" style={{ padding: '16px 20px', marginBottom: '20px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '14px' }}>
            Milestone Completion Progression (%)
          </h3>
          <div style={{ width: '100%', height: 220 }}>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart 
                data={milestones.map(m => ({
                  name: `Phase ${m.order_index}: ${m.title.slice(0, 18)}...`,
                  completion: m.completion_percentage || 0
                }))}
                margin={{ top: 10, right: 20, left: 0, bottom: 25 }}
              >
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={11} tickLine={false} />
                <Tooltip 
                  formatter={(val) => [`${val}%`, 'Completion']}
                  contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.82rem' }} 
                />
                <Bar dataKey="completion" radius={[4, 4, 0, 0]}>
                  {milestones.map((m, index) => (
                    <Cell 
                      key={`cell-${index}`} 
                      fill={m.completion_percentage >= 100 ? '#10b981' : m.completion_percentage > 40 ? '#2563eb' : '#f59e0b'} 
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Milestones Timeline List */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {milestones.length === 0 ? (
          <div className="card" style={{ textAlign: 'center', padding: '40px' }}>
            <Calendar size={40} color="#94a3b8" style={{ margin: '0 auto 12px' }} />
            <h3>No Milestones Configured</h3>
            <p style={{ color: 'var(--text-soft)', marginTop: '4px' }}>
              No milestones have been defined for project {selectedProjectId}.
            </p>
            {isFaculty && (
              <button onClick={openAddModal} className="btn btn-primary" style={{ marginTop: '14px' }}>
                <Plus size={14} /> Add First Milestone
              </button>
            )}
          </div>
        ) : (
          milestones.map((m) => {
            const isCompleted = m.status === 'COMPLETED' || m.status === 'Approved';
            const isCurrent = m.status === 'IN_PROGRESS' || m.status === 'Submitted';

            return (
              <div 
                key={m.id} 
                className="card"
                style={{
                  borderLeft: `5px solid ${isCompleted ? '#10b981' : isCurrent ? '#2563eb' : '#cbd5e1'}`,
                  backgroundColor: '#ffffff'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '12px' }}>
                  <div style={{ flex: 1, minWidth: '280px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                      <span className="badge badge-gray">Phase #{m.order_index}</span>
                      <StatusBadge status={m.status} />
                      {m.faculty_score && (
                        <span style={{ fontSize: '0.78rem', fontWeight: 800, color: '#10b981', padding: '2px 8px', borderRadius: '4px', backgroundColor: '#ecfdf5', border: '1px solid #a7f3d0' }}>
                          Score: {m.faculty_score}/100
                        </span>
                      )}
                    </div>

                    <h3 style={{ fontSize: '1.15rem', fontWeight: 800, color: '#1e293b' }}>
                      {m.title}
                    </h3>

                    <p style={{ fontSize: '0.86rem', color: 'var(--text-muted)', marginTop: '4px', lineHeight: 1.4 }}>
                      {m.description}
                    </p>

                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '14px', fontSize: '0.8rem', color: 'var(--text-soft)', marginTop: '10px' }}>
                      <span>Start: <strong>{m.start_date || 'TBD'}</strong></span>
                      <span>•</span>
                      <span>Due: <strong>{m.due_date || 'TBD'}</strong></span>
                      <span>•</span>
                      <span>Tasks: <strong>{m.completed_task_count || 0} / {m.task_count || 0} completed</strong></span>
                    </div>

                    {m.submission_requirement && (
                      <div style={{ marginTop: '10px', padding: '8px 12px', backgroundColor: '#f8fafc', borderRadius: '6px', fontSize: '0.82rem', border: '1px solid var(--border-light)' }}>
                        <strong>Deliverable Requirement:</strong> {m.submission_requirement}
                      </div>
                    )}

                    {m.faculty_feedback && (
                      <div style={{ marginTop: '8px', padding: '8px 12px', backgroundColor: '#eff6ff', borderRadius: '6px', fontSize: '0.82rem', color: '#1e40af', fontStyle: 'italic' }}>
                        "{m.faculty_feedback}"
                      </div>
                    )}
                  </div>

                  {/* Actions & Progress */}
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '10px' }}>
                    <div style={{ textAlign: 'right', minWidth: '130px' }}>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', fontWeight: 600 }}>COMPLETION</div>
                      <div style={{ fontSize: '1.25rem', fontWeight: 900, color: '#2563eb' }}>
                        {m.completion_percentage || 0}%
                      </div>
                      <div style={{ width: '130px', marginTop: '4px' }}>
                        <ProgressBar progress={m.completion_percentage || 0} />
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                      <button 
                        onClick={() => navigate(`/tasks?project=${selectedProjectId}`)}
                        className="btn btn-secondary btn-sm"
                        title="View linked tasks"
                        style={{ display: 'flex', alignItems: 'center', gap: '4px' }}
                      >
                        <CheckSquare size={13} /> Tasks
                      </button>

                      <button 
                        onClick={() => navigate(`/projects/${selectedProjectId}?tab=submissions`)}
                        className="btn btn-secondary btn-sm"
                        title="Submit or view deliverable"
                        style={{ display: 'flex', alignItems: 'center', gap: '4px' }}
                      >
                        <FileText size={13} /> Deliverable
                      </button>

                      {isFaculty && (
                        <>
                          <button 
                            onClick={() => openEditModal(m)}
                            className="btn btn-secondary btn-sm"
                            title="Edit milestone"
                            style={{ display: 'flex', alignItems: 'center', gap: '4px' }}
                          >
                            <Edit3 size={13} /> Edit
                          </button>

                          <button 
                            onClick={() => handleDeleteMilestone(m.id)}
                            className="btn btn-secondary btn-sm"
                            style={{ color: '#ef4444' }}
                            title="Delete milestone"
                          >
                            <Trash2 size={13} />
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* MODAL: ADD MILESTONE */}
      <Modal isOpen={isAddModalOpen} onClose={() => setIsAddModalOpen(false)} title="Add Academic Milestone">
        <form onSubmit={handleAddMilestone}>
          <div className="form-group">
            <label className="form-label">Milestone Title *</label>
            <input 
              type="text" 
              className="form-input" 
              value={addForm.title} 
              onChange={(e) => setAddForm({ ...addForm, title: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Description & Scope</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              value={addForm.description} 
              onChange={(e) => setAddForm({ ...addForm, description: e.target.value })} 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Sequence #</label>
              <input 
                type="number" 
                min="1" 
                max="20" 
                className="form-input" 
                value={addForm.order_index} 
                onChange={(e) => setAddForm({ ...addForm, order_index: e.target.value })} 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Start Date</label>
              <input 
                type="date" 
                className="form-input" 
                value={addForm.start_date} 
                onChange={(e) => setAddForm({ ...addForm, start_date: e.target.value })} 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Due Date *</label>
              <input 
                type="date" 
                className="form-input" 
                value={addForm.due_date} 
                onChange={(e) => setAddForm({ ...addForm, due_date: e.target.value })} 
                required 
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Deliverable Requirement</label>
            <input 
              type="text" 
              className="form-input" 
              placeholder="e.g. SRS Document, Test Suite Matrix, Final Thesis" 
              value={addForm.submission_requirement} 
              onChange={(e) => setAddForm({ ...addForm, submission_requirement: e.target.value })} 
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '16px' }}>
            <button type="button" onClick={() => setIsAddModalOpen(false)} className="btn btn-secondary">Cancel</button>
            <button type="submit" className="btn btn-primary">Create Milestone</button>
          </div>
        </form>
      </Modal>

      {/* MODAL: EDIT MILESTONE */}
      <Modal isOpen={isEditModalOpen} onClose={() => setIsEditModalOpen(false)} title={`Edit Milestone: ${selectedMilestone?.title}`}>
        <form onSubmit={handleEditMilestone}>
          <div className="form-group">
            <label className="form-label">Milestone Title *</label>
            <input 
              type="text" 
              className="form-input" 
              value={editForm.title} 
              onChange={(e) => setEditForm({ ...editForm, title: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Description & Scope</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              value={editForm.description} 
              onChange={(e) => setEditForm({ ...editForm, description: e.target.value })} 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Start Date</label>
              <input 
                type="date" 
                className="form-input" 
                value={editForm.start_date} 
                onChange={(e) => setEditForm({ ...editForm, start_date: e.target.value })} 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Due Date *</label>
              <input 
                type="date" 
                className="form-input" 
                value={editForm.due_date} 
                onChange={(e) => setEditForm({ ...editForm, due_date: e.target.value })} 
                required 
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Milestone Status</label>
              <select 
                className="form-select"
                value={editForm.status}
                onChange={(e) => setEditForm({ ...editForm, status: e.target.value })}
              >
                <option value="Not Started">Not Started</option>
                <option value="In Progress">In Progress</option>
                <option value="Submitted">Submitted</option>
                <option value="Under Review">Under Review</option>
                <option value="Approved">Approved</option>
                <option value="Completed">Completed</option>
                <option value="Delayed">Delayed</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Completion Percentage (%)</label>
              <input 
                type="number" 
                min="0" 
                max="100" 
                className="form-input" 
                value={editForm.completion_percentage} 
                onChange={(e) => setEditForm({ ...editForm, completion_percentage: e.target.value })} 
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Deliverable Requirement</label>
            <input 
              type="text" 
              className="form-input" 
              value={editForm.submission_requirement} 
              onChange={(e) => setEditForm({ ...editForm, submission_requirement: e.target.value })} 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Faculty Score (/100)</label>
              <input 
                type="number" 
                min="0" 
                max="100" 
                className="form-input" 
                value={editForm.faculty_score} 
                onChange={(e) => setEditForm({ ...editForm, faculty_score: e.target.value })} 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Faculty Evaluation Feedback</label>
              <input 
                type="text" 
                className="form-input" 
                placeholder="Remarks on deliverable quality" 
                value={editForm.faculty_feedback} 
                onChange={(e) => setEditForm({ ...editForm, faculty_feedback: e.target.value })} 
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '16px' }}>
            <button type="button" onClick={() => setIsEditModalOpen(false)} className="btn btn-secondary">Cancel</button>
            <button type="submit" className="btn btn-primary">Save Changes</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
