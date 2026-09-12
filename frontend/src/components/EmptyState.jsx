import React from 'react';
import { FolderOpen } from 'lucide-react';

export const EmptyState = ({ 
  icon = <FolderOpen size={48} color="#94a3b8" />, 
  title = "No data available", 
  description = "There are no records matching your criteria.", 
  action = null 
}) => {
  return (
    <div style={{ textAlign: 'center', padding: '48px 24px', backgroundColor: '#ffffff', borderRadius: 'var(--radius-lg)', border: '1px dashed var(--border-subtle)' }}>
      <div style={{ display: 'flex', justifyContent: 'center', marginBottom: '14px' }}>
        {icon}
      </div>
      <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '6px' }}>
        {title}
      </h3>
      <p style={{ fontSize: '0.86rem', color: 'var(--text-soft)', maxWidth: '400px', margin: '0 auto 18px' }}>
        {description}
      </p>
      {action && (
        <div>
          {action}
        </div>
      )}
    </div>
  );
};
