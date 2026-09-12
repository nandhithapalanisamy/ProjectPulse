import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { StatusBadge } from '../components/StatusBadge';
import { Award, Calendar, Plus, Users, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const ReviewsPage = () => {
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const { role } = useAuth();
  const navigate = useNavigate();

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

  return (
    <div className="page-body">
      <div className="page-header">
        <div>
          <h1 className="page-title">Department Review Panels & Evaluations</h1>
          <p className="page-subtitle">Scheduled project defense stages, evaluation criteria, and committee feedback.</p>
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
                <th>Score</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {reviews.map((r) => (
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
                    <div style={{ fontWeight: 600 }}>{new Date(r.scheduled_date).toLocaleDateString()}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-soft)' }}>{new Date(r.scheduled_date).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</div>
                  </td>
                  <td>{r.venue}</td>
                  <td>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      {(r.panel_members || []).join(', ') || 'Department Committee'}
                    </div>
                  </td>
                  <td>
                    <StatusBadge status={r.status} />
                  </td>
                  <td>
                    {r.overall_marks ? (
                      <span style={{ fontWeight: 800, color: '#10b981', fontSize: '0.95rem' }}>
                        {r.overall_marks} / {r.max_marks}
                      </span>
                    ) : (
                      <span style={{ color: 'var(--text-soft)', fontSize: '0.8rem' }}>Unscored</span>
                    )}
                  </td>
                  <td>
                    <button 
                      onClick={() => navigate(`/projects/${r.project_code}?tab=reviews`)}
                      className="btn btn-secondary btn-sm"
                    >
                      Inspect <ArrowRight size={14} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
