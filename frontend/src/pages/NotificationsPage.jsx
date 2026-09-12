import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';
import { Bell, CheckCheck, Clock, ArrowRight, AlertCircle, Award, FileText } from 'lucide-react';

export const NotificationsPage = () => {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    fetchNotifications();
  }, []);

  const fetchNotifications = async () => {
    try {
      setLoading(true);
      const res = await api.get('/notifications/');
      setNotifications(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const markAllAsRead = async () => {
    try {
      await api.put('/notifications/mark-all-read');
      fetchNotifications();
    } catch (err) {
      console.error(err);
    }
  };

  const markAsRead = async (id, link) => {
    try {
      await api.put(`/notifications/${id}/read`);
      if (link) navigate(link);
      else fetchNotifications();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="page-body" style={{ maxWidth: '850px' }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Notifications & Activity Center</h1>
          <p className="page-subtitle">Real-time alerts for reviews, submissions, AI health score shifts, and milestones.</p>
        </div>

        <button onClick={markAllAsRead} className="btn btn-secondary btn-sm">
          <CheckCheck size={16} /> Mark All as Read
        </button>
      </div>

      <div className="card">
        {notifications.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-soft)' }}>
            <Bell size={36} style={{ margin: '0 auto 12px', opacity: 0.5 }} />
            <p>You have no notifications at this time.</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {notifications.map((n) => (
              <div 
                key={n.id}
                onClick={() => markAsRead(n.id, n.link)}
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '16px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: n.is_read ? '#ffffff' : '#f0f7ff',
                  border: `1px solid ${n.is_read ? 'var(--border-light)' : '#bfdbfe'}`,
                  cursor: n.link ? 'pointer' : 'default',
                  transition: 'background-color 0.15s ease'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: '14px' }}>
                  <div style={{ 
                    width: '36px', 
                    height: '36px', 
                    borderRadius: '50%', 
                    backgroundColor: n.notification_type?.includes('Risk') ? '#fee2e2' : '#dbeafe',
                    color: n.notification_type?.includes('Risk') ? '#dc2626' : '#2563eb',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0
                  }}>
                    {n.notification_type?.includes('Risk') ? <AlertCircle size={18} /> : 
                     n.notification_type?.includes('Review') ? <Award size={18} /> : 
                     n.notification_type?.includes('Submission') ? <FileText size={18} /> : 
                     <Bell size={18} />}
                  </div>

                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <h4 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-main)' }}>
                        {n.title}
                      </h4>
                      {!n.is_read && (
                        <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#2563eb' }} />
                      )}
                    </div>
                    <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                      {n.message}
                    </p>
                    <div style={{ fontSize: '0.74rem', color: 'var(--text-soft)', marginTop: '4px' }}>
                      {new Date(n.created_at).toLocaleString()}
                    </div>
                  </div>
                </div>

                {n.link && (
                  <ArrowRight size={18} color="#94a3b8" />
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
