import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { Award, Calendar, Plus, Users, ArrowRight, Edit3, Search, Filter, Lock } from 'lucide-react';
import { Modal } from '../components/Modal';
import { useAuth } from '../context/AuthContext';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  Cell, 
  ReferenceLine 
} from 'recharts';

export const ReviewsPage = () => {
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [stageFilter, setStageFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');
  
  // Edit schedule modal
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [editForm, setEditForm] = useState({
    review_id: '',
    title: '',
    scheduled_date: '',
    scheduled_time: '10:00 AM',
    venue: '',
    panel_members_text: '',
    notes: ''
  });

  // Faculty Evaluation modal
  const [isEvalModalOpen, setIsEvalModalOpen] = useState(false);
  const [evalForm, setEvalForm] = useState({
    review_id: '',
    title: '',
    project_code: '',
    overall_marks: 85,
    rating: 'EXCELLENT',
    decision: 'APPROVED',
    reviewer_comments: '',
    strengths: '',
    required_improvements: ''
  });

  const { role } = useAuth();
  const navigate = useNavigate();
  const isFaculty = ['PROJECT_GUIDE', 'COORDINATOR', 'DEPARTMENT_ADMIN'].includes(role);

  useEffect(() => {
    fetchReviews();
  }, []);

  const fetchReviews = async () => {
    try {
      setLoading(true);
      const res = await api.get('/reviews/');
      setReviews(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const openEditModal = (r) => {
    setEditForm({
      review_id: r.id,
      title: r.title,
      scheduled_date: r.scheduled_date ? r.scheduled_date.split('T')[0] : '',
      scheduled_time: r.scheduled_time || '10:00 AM',
      venue: r.venue || 'Seminar Hall 2',
      panel_members_text: (r.panel_members || []).join(', '),
      notes: r.notes || ''
    });
    setIsEditModalOpen(true);
  };

  const openEvalModal = (r) => {
    setEvalForm({
      review_id: r.id,
      title: r.title,
      project_code: r.project_code,
      overall_marks: r.overall_marks || 80,
      rating: r.rating || 'GOOD',
      decision: r.decision || 'APPROVED',
      reviewer_comments: r.reviewer_comments || '',
      strengths: (r.strengths || []).join('\n'),
      required_improvements: (r.required_improvements || []).join('\n')
    });
    setIsEvalModalOpen(true);
  };

  const handleSaveEvaluation = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/reviews/${evalForm.review_id}/evaluate`, {
        overall_marks: Number(evalForm.overall_marks),
        rating: evalForm.rating,
        decision: evalForm.decision,
        reviewer_comments: evalForm.reviewer_comments || 'Evaluation completed by faculty reviewer.',
        strengths: evalForm.strengths.split('\n').map(s => s.trim()).filter(Boolean),
        required_improvements: evalForm.required_improvements.split('\n').map(s => s.trim()).filter(Boolean),
        status: 'Completed'
      });
      setIsEvalModalOpen(false);
      fetchReviews();
    } catch (err) {
      alert("Failed to submit evaluation: " + (err.response?.data?.detail || err.message));
    }
  };

  const handleSaveSchedule = async (e) => {
    e.preventDefault();
    try {
      await api.put(`/reviews/${editForm.review_id}`, {
        title: editForm.title,
        scheduled_date: editForm.scheduled_date ? `${editForm.scheduled_date}T10:00:00Z` : undefined,
        scheduled_time: editForm.scheduled_time,
        venue: editForm.venue,
        panel_members: editForm.panel_members_text.split(',').map(s => s.trim()).filter(Boolean),
        notes: editForm.notes
      });
      setIsEditModalOpen(false);
      fetchReviews();
    } catch (err) {
      alert("Failed to update schedule: " + (err.response?.data?.detail || err.message));
    }
  };

  const filteredReviews = reviews.filter((r) => {
    if (stageFilter !== 'ALL' && r.review_type !== stageFilter) return false;
    if (statusFilter !== 'ALL' && r.status !== statusFilter) return false;
    if (search) {
      const q = search.toLowerCase();
      const matchProj = r.project_code?.toLowerCase().includes(q) || r.project_title?.toLowerCase().includes(q);
      const matchTitle = r.title?.toLowerCase().includes(q);
      const matchVenue = r.venue?.toLowerCase().includes(q);
      if (!matchProj && !matchTitle && !matchVenue) return false;
    }
    return true;
  });

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Department Review Panels & Lifecycle Defense</h1>
          <p className="page-subtitle">Review 0 through Review 6 defense schedules, committee panels, structured scores, and student feedback.</p>
        </div>
      </div>

      {/* Defense Scores Progression Chart */}
      {reviews.some(r => r.overall_marks !== null && r.overall_marks !== undefined) && (
        <div className="card" style={{ padding: '16px 20px', marginBottom: '20px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, marginBottom: '14px' }}>
            Defense Review Marks Progression (Scores Awarded out of 100)
          </h3>
          <div style={{ width: '100%', height: 210 }}>
            <ResponsiveContainer width="100%" height={210}>
              <BarChart 
                data={reviews
                  .filter(r => r.overall_marks !== null && r.overall_marks !== undefined)
                  .map(r => ({
                    name: `${r.review_type} (${r.project_code})`,
                    marks: r.overall_marks || 0,
                    status: r.status
                  }))}
                margin={{ top: 10, right: 20, left: -10, bottom: 25 }}
              >
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={11} tickLine={false} />
                <Tooltip 
                  formatter={(val) => [`${val} / 100`, 'Defense Score']}
                  contentStyle={{ backgroundColor: '#ffffff', borderRadius: '8px', border: '1px solid #e2e8f0', fontSize: '0.82rem' }} 
                />
                <ReferenceLine y={50} stroke="#ef4444" strokeDasharray="3 3" label={{ value: 'Cutoff 50', fill: '#ef4444', fontSize: 10 }} />
                <Bar dataKey="marks" radius={[4, 4, 0, 0]}>
                  {reviews
                    .filter(r => r.overall_marks !== null && r.overall_marks !== undefined)
                    .map((r, index) => (
                      <Cell key={`cell-${index}`} fill={r.overall_marks >= 75 ? '#10b981' : r.overall_marks >= 50 ? '#2563eb' : '#ef4444'} />
                    ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Filter & Search Bar */}
      <div className="card" style={{ marginBottom: '20px', padding: '16px' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '14px', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px', alignItems: 'center' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.82rem', color: 'var(--text-soft)', fontWeight: 600 }}>
              <Filter size={14} />
              <span>Filters:</span>
            </div>

            {/* Stage Filter */}
            <select 
              className="form-select"
              style={{ width: 'auto', padding: '6px 12px', fontSize: '0.82rem' }}
              value={stageFilter}
              onChange={(e) => setStageFilter(e.target.value)}
            >
              <option value="ALL">All Stages (Review 0 - 6)</option>
              <option value="Review 0">Review 0 (Project Title / Proposal)</option>
              <option value="Review 1">Review 1 (Literature Survey & Planning)</option>
              <option value="Review 2">Review 2 (System Analysis & Architecture)</option>
              <option value="Review 3">Review 3 (Implementation Progress)</option>
              <option value="Review 4">Review 4 (Testing & Results)</option>
              <option value="Review 5">Review 5 (Final Implementation & Thesis)</option>
              <option value="Review 6">Review 6 (Final Review / Viva Voce)</option>
            </select>

            {/* Status Filter */}
            <select 
              className="form-select"
              style={{ width: 'auto', padding: '6px 12px', fontSize: '0.82rem' }}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="ALL">All Statuses</option>
              <option value="Approved">Approved</option>
              <option value="Completed">Completed</option>
              <option value="Scheduled">Scheduled</option>
              <option value="Submitted">Submitted</option>
              <option value="Under Review">Under Review</option>
              <option value="Changes Requested">Changes Requested</option>
              <option value="Not Started">Not Started</option>
            </select>
          </div>

          {/* Search Box */}
          <div style={{ position: 'relative', minWidth: '240px' }}>
            <Search size={15} color="#94a3b8" style={{ position: 'absolute', left: '10px', top: '10px' }} />
            <input 
              type="text" 
              className="form-input" 
              placeholder="Search project code, title, venue..."
              style={{ paddingLeft: '32px', fontSize: '0.82rem' }}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Review Stage</th>
                <th>Project Code & Title</th>
                <th>Scheduled Date & Time</th>
                <th>Evaluation Venue</th>
                <th>Panel Members</th>
                <th>Status</th>
                <th>Score & Rating</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredReviews.map((r) => (
                <tr key={r.id}>
                  <td>
                    <span className="badge badge-blue">{r.review_type}</span>
                    <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-main)', marginTop: '4px' }}>
                      {r.title}
                    </div>
                  </td>
                  <td>
                    <div style={{ fontWeight: 800, color: '#2563eb' }}>{r.project_code}</div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-soft)', maxWidth: '280px' }}>
                      {r.project_title}
                    </div>
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{r.scheduled_date ? new Date(r.scheduled_date).toLocaleDateString() : 'TBD'}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{r.scheduled_time || '10:00 AM'}</div>
                  </td>
                  <td>{r.venue}</td>
                  <td>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      {(r.panel_members || []).join(', ') || 'Department Committee'}
                    </div>
                  </td>
                  <td>
                    <StatusBadge status={r.status} />
                    {r.is_locked && (
                      <div style={{ marginTop: '4px' }}>
                        <span className="badge badge-secondary" title={r.lock_reason || 'Sequential prerequisite review stage must be approved'} style={{ display: 'inline-flex', alignItems: 'center', gap: '3px', fontSize: '0.7rem' }}>
                          <Lock size={10} /> Locked
                        </span>
                      </div>
                    )}
                  </td>
                  <td>
                    {r.overall_marks ? (
                      <div>
                        <span style={{ fontWeight: 800, color: '#10b981', fontSize: '0.95rem' }}>
                          {r.overall_marks} / {r.max_marks}
                        </span>
                        {r.rating && (
                          <div style={{ fontSize: '0.72rem', fontWeight: 700, color: '#047857' }}>
                            {r.rating}
                          </div>
                        )}
                      </div>
                    ) : (
                      <span style={{ color: 'var(--text-soft)', fontSize: '0.8rem' }}>Unscored</span>
                    )}
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                      {isFaculty && (
                        <>
                          <button 
                            onClick={() => openEditModal(r)}
                            className="btn btn-secondary btn-sm"
                            title="Edit review schedule date"
                          >
                            <Edit3 size={13} /> Edit
                          </button>
                          <button 
                            onClick={() => openEvalModal(r)}
                            className="btn btn-secondary btn-sm"
                            title="Evaluate / Grade this review"
                            style={{ borderColor: '#10b981', color: '#047857', fontWeight: 600 }}
                          >
                            <Award size={13} /> Evaluate
                          </button>
                        </>
                      )}
                      <button 
                        onClick={() => navigate(`/projects/${r.project_code}?tab=reviews`)}
                        className="btn btn-primary btn-sm"
                      >
                        Inspect <ArrowRight size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Edit Review Date Modal */}
      <Modal isOpen={isEditModalOpen} onClose={() => setIsEditModalOpen(false)} title={`Edit Review Schedule: ${editForm.title}`}>
        <form onSubmit={handleSaveSchedule}>
          <div className="form-group">
            <label className="form-label">Review Title</label>
            <input 
              type="text" 
              className="form-input" 
              value={editForm.title} 
              onChange={(e) => setEditForm({ ...editForm, title: e.target.value })} 
              required 
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Scheduled Date *</label>
              <input 
                type="date" 
                className="form-input" 
                value={editForm.scheduled_date} 
                onChange={(e) => setEditForm({ ...editForm, scheduled_date: e.target.value })} 
                required 
              />
            </div>
            <div className="form-group">
              <label className="form-label">Scheduled Time *</label>
              <input 
                type="text" 
                className="form-input" 
                placeholder="10:00 AM"
                value={editForm.scheduled_time} 
                onChange={(e) => setEditForm({ ...editForm, scheduled_time: e.target.value })} 
                required 
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Venue / Room</label>
            <input 
              type="text" 
              className="form-input" 
              value={editForm.venue} 
              onChange={(e) => setEditForm({ ...editForm, venue: e.target.value })} 
              required 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Panel Members (comma-separated)</label>
            <input 
              type="text" 
              className="form-input" 
              value={editForm.panel_members_text} 
              onChange={(e) => setEditForm({ ...editForm, panel_members_text: e.target.value })} 
            />
          </div>

          <div className="form-group">
            <label className="form-label">Notes & Directives</label>
            <textarea 
              className="form-textarea" 
              rows="2" 
              value={editForm.notes} 
              onChange={(e) => setEditForm({ ...editForm, notes: e.target.value })} 
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '16px' }}>
            <button type="button" onClick={() => setIsEditModalOpen(false)} className="btn btn-secondary">Cancel</button>
            <button type="submit" className="btn btn-primary">Save Changes</button>
          </div>
        </form>
      </Modal>

      {/* Faculty Evaluation Modal */}
      <Modal isOpen={isEvalModalOpen} onClose={() => setIsEvalModalOpen(false)} title={`Evaluate Review: ${evalForm.title}`}>
        <form onSubmit={handleSaveEvaluation}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Marks Awarded (out of 100) *</label>
              <input 
                type="number" 
                min="0" 
                max="100" 
                step="0.5"
                className="form-input" 
                value={evalForm.overall_marks} 
                onChange={(e) => {
                  const m = Number(e.target.value);
                  let r = 'GOOD';
                  if (m >= 85) r = 'EXCELLENT';
                  else if (m >= 70) r = 'GOOD';
                  else if (m >= 50) r = 'SATISFACTORY';
                  else r = 'NEEDS_IMPROVEMENT';
                  setEvalForm({ ...evalForm, overall_marks: e.target.value, rating: r });
                }} 
                required 
              />
            </div>

            <div className="form-group">
              <label className="form-label">Performance Rating</label>
              <select 
                className="form-select"
                value={evalForm.rating}
                onChange={(e) => setEvalForm({ ...evalForm, rating: e.target.value })}
              >
                <option value="EXCELLENT">EXCELLENT (85-100)</option>
                <option value="GOOD">GOOD (70-84)</option>
                <option value="SATISFACTORY">SATISFACTORY (50-69)</option>
                <option value="NEEDS_IMPROVEMENT">NEEDS IMPROVEMENT (&lt;50)</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Committee Decision</label>
              <select 
                className="form-select"
                value={evalForm.decision}
                onChange={(e) => setEvalForm({ ...evalForm, decision: e.target.value })}
              >
                <option value="APPROVED">APPROVED</option>
                <option value="APPROVED_WITH_CHANGES">APPROVED WITH CHANGES</option>
                <option value="RESUBMIT">RESUBMIT</option>
                <option value="REJECTED">REJECTED</option>
              </select>
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">Reviewer Comments / Academic Feedback *</label>
            <textarea 
              className="form-textarea" 
              rows="3" 
              placeholder="Detailed constructive feedback on technical progress and presentation..."
              value={evalForm.reviewer_comments} 
              onChange={(e) => setEvalForm({ ...evalForm, reviewer_comments: e.target.value })} 
              required
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '12px' }}>
            <div className="form-group">
              <label className="form-label">Strengths (one per line)</label>
              <textarea 
                className="form-textarea" 
                rows="2" 
                placeholder="• Sound theoretical foundation&#10;• Good experimental validation"
                value={evalForm.strengths} 
                onChange={(e) => setEvalForm({ ...evalForm, strengths: e.target.value })} 
              />
            </div>
            <div className="form-group">
              <label className="form-label">Required Improvements (one per line)</label>
              <textarea 
                className="form-textarea" 
                rows="2" 
                placeholder="• Complete SRS document before next phase&#10;• Benchmark memory usage"
                value={evalForm.required_improvements} 
                onChange={(e) => setEvalForm({ ...evalForm, required_improvements: e.target.value })} 
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '16px' }}>
            <button type="button" onClick={() => setIsEvalModalOpen(false)} className="btn btn-secondary">Cancel</button>
            <button type="submit" className="btn btn-primary" style={{ backgroundColor: '#10b981', borderColor: '#059669' }}>
              Submit Evaluation
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
