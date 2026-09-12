import React from 'react';

export const ProgressBar = ({ progress = 0, color = null, showLabel = true, height = 8 }) => {
  const clamped = Math.max(0, Math.min(100, Math.round(progress)));
  
  // Default color based on progress percentage
  let barColor = color;
  if (!barColor) {
    if (clamped >= 75) barColor = '#10b981';
    else if (clamped >= 40) barColor = '#3b82f6';
    else if (clamped >= 20) barColor = '#f59e0b';
    else barColor = '#ef4444';
  }

  return (
    <div style={{ width: '100%' }}>
      {showLabel && (
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-soft)' }}>
          <span>Completion</span>
          <span>{clamped}%</span>
        </div>
      )}
      <div className="progress-bar-bg" style={{ height: `${height}px` }}>
        <div 
          className="progress-bar-fill" 
          style={{ width: `${clamped}%`, backgroundColor: barColor, height: '100%' }}
        />
      </div>
    </div>
  );
};
