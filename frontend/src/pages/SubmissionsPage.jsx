import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { Modal } from '../components/Modal';
import { 
  FileText, 
  Download, 
  CheckCircle, 
  Clock, 
  AlertTriangle, 
  Upload, 
  Award, 
  MessageSquare, 
  Filter,
  CheckCircle2,
  XCircle,
  AlertCircle
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Cell, 
  PieChart, 
  Pie, 
  Legend 
} from 'recharts';

export const SubmissionsPage = () => {
  const [projects, setProjects] = useState([]);
  const [selectedProjectId, setSelectedProjectId] = useState('');
  const [submissions, setSubmissions] = useState([]);
  const [milestones, setMilestones] = useState([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [statusFilter, setStatusFilter] = useState('ALL');

  // Modals
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isReviewModalOpen, setIsReviewModalOpen] = useState(false);
  const [selectedSubmission, setSelectedSubmission] = useState(null);

  // Upload Form State
  const [uploadData, setUploadData] = useState({
    milestone_id: '',
    title: '',
    notes: '',
    file: null
  });
  const [uploading, setUploading] = useState(false);

  // Review Form State
  const [reviewData, setReviewData] = useState({
    status: 'Approved',
    marks_awarded: 85,
    faculty_feedback: ''
  });
  const [reviewing, setReviewing] = useState(false);

  const { user, role } = useAuth();
  const navigate = useNavigate();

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
        const firstId = res.data[0].project_id;
        setSelectedProjectId(firstId);
        loadProjectContext(firstId);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const loadProjectContext = async (pId) => {
    try {
      const [sRes, mRes] = await Promise.all([
        api.get(`/submissions/project/${pId}`),
        api.get(`/milestones/project/${pId}`).catch(() => ({ data: [] }))
      ]);
      setSubmissions(sRes.data);
      setMilestones(mRes.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleProjectSelect = (e) => {
    const pId = e.target.value;
    setSelectedProjectId(pId);
    loadProjectContext(pId);
  };

  const openUploadModal = (prefilledMilestoneId = '') => {
    setUploadData({
      milestone_id: prefilledMilestoneId || milestones[0]?.id || '',
      title: '',
      notes: '',
      file: null
    });
    setIsUploadModalOpen(true);
  };

  const openReviewModal = (submission) => {
    setSelectedSubmission(submission);
    setReviewData({
      status: submission.status || 'Approved',
      marks_awarded: submission.marks_awarded || 85,
      faculty_feedback: submission.faculty_feedback || ''
    });
    setIsReviewModalOpen(true);
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!uploadData.file) {
      alert('Please select a deliverable file to upload');
      return;
    }
    if (!uploadData.milestone_id) {
      alert('Please select the milestone this deliverable belongs to');
      return;
    }

    setUploading(true);
    try {
      const form = new FormData();
      form.append('project_id', selectedProjectId);
      form.append('milestone_id', uploadData.milestone_id);
      form.append('title', uploadData.title);
      form.append('notes', uploadData.notes || '');
      form.append('file', uploadData.file);

      await api.post('/submissions/upload', form, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      setIsUploadModalOpen(false);
      loadProjectContext(selectedProjectId);
      alert('Deliverable uploaded successfully!');
    } catch (err) {
      alert('Upload failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setUploading(false);
    }
  };

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    if (!selectedSubmission) return;

    setReviewing(true);
    try {
      await api.put(`/submissions/${selectedSubmission.id}/review`, {
        status: reviewData.status,
        marks_awarded: Number(reviewData.marks_awarded),
        faculty_feedback: reviewData.faculty_feedback
      });

      setIsReviewModalOpen(false);
      setSelectedSubmission(null);
      loadProjectContext(selectedProjectId);
      alert('Evaluation and feedback recorded successfully!');
    } catch (err) {
      alert('Review failed: ' + (err.response?.data?.detail || err.message));
    } finally {
      setReviewing(false);
    }
  };

  // Filtered submissions
  const filteredSubmissions = submissions.filter(s => {
    if (statusFilter !== 'ALL' && s.status !== statusFilter) return false;
    return true;
  });

  // KPI Calculations
  const totalSubmissions = submissions.length;
  const approvedCount = submissions.filter(s => s.status === 'Approved').length;
  const underReviewCount = submissions.filter(s => s.status === 'Under Review' || s.status === 'Submitted').length;
  const rejectedCount = submissions.filter(s => s.status === 'Rejected').length;
  const lateCount = submissions.filter(s => s.is_late).length;

  return (
    <div className="page-body">
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Document Submissions & Deliverables</h1>
          <p className="page-subtitle">Department audit of project reports, code archives, evaluation marks, and timestamps.</p>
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

          <button onClick={() => openUploadModal()} className="btn btn-primary btn-sm">
            <Upload size={16} /> Upload Deliverable
          </button>
        </div>
      </div>

      {/* KPI Stats */}
      <div className="kpi-grid" style={{ marginBottom: '20px' }}>
        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Total Deliverables</span>
            <FileText size={18} color="#3b82f6" />
          </div>
          <div className="kpi-value">{totalSubmissions}</div>
          <div className="kpi-footer">Across all milestones</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Faculty Approved</span>
            <CheckCircle2 size={18} color="#10b981" />
          </div>
          <div className="kpi-value" style={{ color: '#10b981' }}>{approvedCount}</div>
          <div className="kpi-footer">Verified deliverables</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Awaiting Review</span>
            <Clock size={18} color="#f59e0b" />
          </div>
          <div className="kpi-value" style={{ color: '#f59e0b' }}>{underReviewCount}</div>
          <div className="kpi-footer">Pending faculty evaluation</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-header">
            <span className="kpi-title">Correction Requests</span>
            <AlertCircle size={18} color={rejectedCount > 0 ? '#ef4444' : '#64748b'} />
          </div>
          <div className="kpi-value" style={{ color: rejectedCount > 0 ? '#ef4444' : 'inherit' }}>{rejectedCount}</div>
          <div className="kpi-footer">{lateCount > 0 ? `${lateCount} submitted past deadline` : 'All on time'}</div>
        </div>
      </div>

      {/* Visualizations Row */}
      {totalSubmissions > 0 && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px', marginBottom: '20px' }}>
          {/* Submission Status Pie */}
          <div className="card" style={{ padding: '16px 20px' }}>
            <h3 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px' }}>
              Deliverable Approval Statuses
            </h3>
            <div style={{ width: '100%', height: 200 }}>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie
                    data={[
                      { name: 'Approved', count: approvedCount, color: '#10b981' },
                      { name: 'Under Review', count: underReviewCount, color: '#f59e0b' },
                      { name: 'Rejected', count: rejectedCount, color: '#ef4444' }
                    ]}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={65}
                    label={({ name, count }) => count > 0 ? `${name}: ${count}` : ''}
                    fontSize={11}
                  >
                    <Cell fill="#10b981" />
                    <Cell fill="#f59e0b" />
                    <Cell fill="#ef4444" />
                  </Pie>
                  <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.8rem' }} />
                  <Legend wrapperStyle={{ fontSize: '0.8rem' }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Timeliness Bar */}
          <div className="card" style={{ padding: '16px 20px' }}>
            <h3 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px' }}>
              Submission Timeliness Breakdown
            </h3>
            <div style={{ width: '100%', height: 200 }}>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart 
                  data={[
                    { name: 'On-Time', count: totalSubmissions - lateCount, color: '#10b981' },
                    { name: 'Late', count: lateCount, color: '#ef4444' }
                  ]}
                  margin={{ top: 10, right: 10, left: -20, bottom: 5 }}
                >
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.8rem' }} />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    <Cell fill="#10b981" />
                    <Cell fill="#ef4444" />
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Filter Bar */}
      <div className="card" style={{ padding: '12px 20px', marginBottom: '20px', display: 'flex', alignItems: 'center', gap: '14px' }}>
        <Filter size={16} color="var(--text-soft)" />
        <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-soft)' }}>Filter by Status:</span>
        <div style={{ display: 'flex', gap: '8px' }}>
          {['ALL', 'Submitted', 'Under Review', 'Approved', 'Rejected'].map(st => (
            <button
              key={st}
              onClick={() => setStatusFilter(st)}
              className={`btn btn-sm ${statusFilter === st ? 'btn-primary' : 'btn-secondary'}`}
              style={{ fontSize: '0.78rem', padding: '4px 10px' }}
            >
              {st === 'ALL' ? 'All Deliverables' : st}
            </button>
          ))}
        </div>
      </div>

      {/* Submissions Table */}
      <div className="card">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Deliverable Title</th>
                <th>Version</th>
                <th>Target Milestone</th>
                <th>Author</th>
                <th>Timeliness</th>
                <th>Status</th>
                <th>Marks</th>
                <th>Faculty Feedback</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredSubmissions.map((s) => (
                <tr key={s.id}>
                  <td>
                    <div style={{ fontWeight: 700, color: 'var(--text-main)' }}>{s.title}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)', marginTop: '2px' }}>
                      {s.file_name} • {(s.file_size_bytes / (1024 * 1024)).toFixed(2)} MB
                    </div>
                  </td>
                  <td>
                    <span className="badge badge-gray" style={{ fontWeight: 700 }}>v{s.version}</span>
                  </td>
                  <td>
                    <span style={{ fontSize: '0.82rem', color: 'var(--text-soft)' }}>
                      {s.milestone_title || 'General Milestone'}
                    </span>
                  </td>
                  <td>
                    <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{s.submitted_by_name}</div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-soft)' }}>{s.submission_date?.split('T')[0]}</div>
                  </td>
                  <td>
                    <span style={{ 
                      fontSize: '0.75rem', 
                      fontWeight: 700, 
                      color: s.is_late ? '#ef4444' : '#10b981',
                      backgroundColor: s.is_late ? '#fef2f2' : '#ecfdf5',
                      padding: '3px 8px',
                      borderRadius: '4px'
                    }}>
                      {s.timeliness_label || (s.is_late ? 'LATE' : 'ON TIME')}
                    </span>
                  </td>
                  <td>
                    <StatusBadge status={s.status} />
                  </td>
                  <td>
                    {s.marks_awarded !== null && s.marks_awarded !== undefined ? (
                      <span style={{ fontWeight: 800, color: '#10b981', fontSize: '0.9rem' }}>
                        {s.marks_awarded}/100
                      </span>
                    ) : (
                      <span style={{ color: 'var(--text-soft)', fontSize: '0.8rem' }}>Pending</span>
                    )}
                  </td>
                  <td>
                    {s.faculty_feedback ? (
                      <div style={{ fontSize: '0.8rem', maxWidth: '240px', color: 'var(--text-main)' }}>
                        <span style={{ fontWeight: 600, color: '#475569' }}>{s.faculty_reviewed_by}: </span>
                        <span>"{s.faculty_feedback}"</span>
                      </div>
                    ) : (
                      <span style={{ color: '#94a3b8', fontSize: '0.78rem' }}>Awaiting evaluation</span>
                    )}
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '6px' }}>
                      <a 
                        href={s.file_url} 
                        target="_blank" 
                        rel="noopener noreferrer" 
                        className="btn btn-secondary btn-sm"
                        style={{ padding: '4px 8px', display: 'flex', alignItems: 'center', gap: '4px' }}
                        title="Download Document"
                      >
                        <Download size={13} />
                      </a>

                      {isFacultyOrAdmin && (
                        <button 
                          onClick={() => openReviewModal(s)}
                          className="btn btn-primary btn-sm"
                          style={{ padding: '4px 8px', fontSize: '0.78rem', display: 'flex', alignItems: 'center', gap: '4px' }}
                          title="Evaluate & Enter Marks"
                        >
                          <Award size={13} /> Grade
                        </button>
                      )}

                      {!isFacultyOrAdmin && s.status === 'Rejected' && (
                        <button 
                          onClick={() => openUploadModal(s.milestone_id)}
                          className="btn btn-primary btn-sm"
                          style={{ padding: '4px 8px', fontSize: '0.78rem', display: 'flex', alignItems: 'center', gap: '4px' }}
                          title="Submit New Version"
                        >
                          <Upload size={13} /> Resubmit
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {filteredSubmissions.length === 0 && (
                <tr>
                  <td colSpan="9" style={{ textAlign: 'center', padding: '30px', color: '#94a3b8' }}>
                    No document submissions found for this filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* UPLOAD DELIVERABLE MODAL */}
      <Modal 
        isOpen={isUploadModalOpen} 
        onClose={() => setIsUploadModalOpen(false)} 
        title="Upload Milestone Deliverable"
        maxWidth="550px"
      >
        <form onSubmit={handleUploadSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Target Milestone *
            </label>
            <select 
              className="form-select"
              required
              value={uploadData.milestone_id}
              onChange={(e) => setUploadData({ ...uploadData, milestone_id: e.target.value })}
            >
              <option value="">Select Milestone...</option>
              {milestones.map((m) => (
                <option key={m.id} value={m.id}>{m.title} (Due: {m.deadline})</option>
              ))}
            </select>
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Deliverable Title *
            </label>
            <input 
              type="text" 
              required
              className="form-input" 
              placeholder="e.g. System Architecture Specification & SRS Report"
              value={uploadData.title}
              onChange={(e) => setUploadData({ ...uploadData, title: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Submission Notes / Change Summary
            </label>
            <textarea 
              rows="3"
              className="form-input" 
              placeholder="Provide comments for the faculty guide, link to code commits, or describe changes made in this revision..."
              value={uploadData.notes}
              onChange={(e) => setUploadData({ ...uploadData, notes: e.target.value })}
            />
          </div>

          <div>
            <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
              Select Document File (PDF, DOCX, ZIP) *
            </label>
            <input 
              type="file" 
              required
              className="form-input" 
              onChange={(e) => setUploadData({ ...uploadData, file: e.target.files[0] })}
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
            <button 
              type="button" 
              onClick={() => setIsUploadModalOpen(false)} 
              className="btn btn-secondary btn-sm"
              disabled={uploading}
            >
              Cancel
            </button>
            <button 
              type="submit" 
              className="btn btn-primary btn-sm"
              disabled={uploading}
            >
              {uploading ? 'Uploading Deliverable...' : 'Submit Deliverable'}
            </button>
          </div>
        </form>
      </Modal>

      {/* FACULTY GRADE / REVIEW MODAL */}
      <Modal 
        isOpen={isReviewModalOpen} 
        onClose={() => setIsReviewModalOpen(false)} 
        title="Faculty Deliverable Evaluation & Grading"
        maxWidth="550px"
      >
        {selectedSubmission && (
          <form onSubmit={handleReviewSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{ backgroundColor: '#f8fafc', padding: '12px 16px', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.85rem' }}>
              <div style={{ fontWeight: 700, color: 'var(--text-main)', marginBottom: '4px' }}>
                {selectedSubmission.title} (v{selectedSubmission.version})
              </div>
              <div style={{ color: 'var(--text-soft)' }}>
                Submitted by: <strong>{selectedSubmission.submitted_by_name}</strong> on {selectedSubmission.submission_date?.split('T')[0]}
              </div>
              <div style={{ marginTop: '4px' }}>
                Timeliness: <strong>{selectedSubmission.timeliness_label}</strong>
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
              <div>
                <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                  Evaluation Decision *
                </label>
                <select 
                  className="form-select"
                  value={reviewData.status}
                  onChange={(e) => setReviewData({ ...reviewData, status: e.target.value })}
                >
                  <option value="Approved">Approved</option>
                  <option value="Under Review">Under Review</option>
                  <option value="Rejected">Rejected (Corrections Requested)</option>
                </select>
              </div>

              <div>
                <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                  Marks Awarded (0 - 100) *
                </label>
                <input 
                  type="number" 
                  min="0" 
                  max="100"
                  required
                  className="form-input" 
                  value={reviewData.marks_awarded}
                  onChange={(e) => setReviewData({ ...reviewData, marks_awarded: e.target.value })}
                />
              </div>
            </div>

            <div>
              <label className="form-label" style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: '4px', display: 'block' }}>
                Faculty Remarks & Correction Guidance *
              </label>
              <textarea 
                rows="4"
                required
                className="form-input" 
                placeholder="Enter specific academic feedback, strengths, deficiencies, or required changes..."
                value={reviewData.faculty_feedback}
                onChange={(e) => setReviewData({ ...reviewData, faculty_feedback: e.target.value })}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '10px' }}>
              <button 
                type="button" 
                onClick={() => setIsReviewModalOpen(false)} 
                className="btn btn-secondary btn-sm"
                disabled={reviewing}
              >
                Cancel
              </button>
              <button 
                type="submit" 
                className="btn btn-primary btn-sm"
                disabled={reviewing}
              >
                {reviewing ? 'Saving Evaluation...' : 'Save Evaluation'}
              </button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  );
};
