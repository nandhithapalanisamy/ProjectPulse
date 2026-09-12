import React from 'react';
import { CheckCircle, AlertTriangle, AlertCircle, Clock, ShieldCheck } from 'lucide-react';

export const StatusBadge = ({ status, type = 'status' }) => {
  if (!status) return null;

  const normalized = status.toUpperCase().replace(/\s+/g, '_');

  // Health categories
  if (type === 'health' || ['HEALTHY', 'NEEDS_ATTENTION', 'AT_RISK'].includes(normalized)) {
    if (normalized === 'HEALTHY') {
      return (
        <span className="badge badge-healthy">
          <CheckCircle size={12} />
          Healthy
        </span>
      );
    }
    if (normalized === 'NEEDS_ATTENTION') {
      return (
        <span className="badge badge-attention">
          <AlertTriangle size={12} />
          Needs Attention
        </span>
      );
    }
    if (normalized === 'AT_RISK') {
      return (
        <span className="badge badge-risk">
          <AlertCircle size={12} />
          At Risk
        </span>
      );
    }
  }

  // Project / Milestone statuses
  if (normalized === 'APPROVED' || normalized === 'COMPLETED') {
    return (
      <span className="badge badge-healthy">
        <CheckCircle size={12} />
        {status}
      </span>
    );
  }

  if (normalized === 'IN_PROGRESS') {
    return (
      <span className="badge badge-blue">
        <Clock size={12} />
        In Progress
      </span>
    );
  }

  if (normalized === 'DELAYED' || normalized === 'OVERDUE' || normalized === 'REJECTED') {
    return (
      <span className="badge badge-risk">
        <AlertCircle size={12} />
        {status}
      </span>
    );
  }

  if (normalized === 'PENDING_APPROVAL' || normalized === 'UNDER_REVIEW' || normalized === 'SUBMITTED') {
    return (
      <span className="badge badge-attention">
        <Clock size={12} />
        {status}
      </span>
    );
  }

  return (
    <span className="badge badge-gray">
      {status}
    </span>
  );
};
