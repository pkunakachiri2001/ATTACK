import React, { ReactNode } from 'react';
import clsx from 'clsx';

interface BadgeProps {
  children: ReactNode;
  variant?: 'normal' | 'warning' | 'critical' | 'online' | 'offline' | 'default';
  className?: string;
}

export const Badge = ({ children, variant = 'default', className }: BadgeProps) => {
  const variants = {
    normal: 'bg-green-100 text-green-800 border-green-200',
    online: 'bg-green-100 text-green-800 border-green-200',
    offline: 'bg-slate-100 text-slate-800 border-slate-200',
    warning: 'bg-amber-100 text-amber-800 border-amber-200',
    critical: 'bg-red-100 text-red-800 border-red-200',
    default: 'bg-slate-100 text-slate-800 border-slate-200'
  };

  return (
    <span className={clsx("px-2.5 py-0.5 rounded-full text-xs font-semibold uppercase tracking-wider border", variants[variant], className)}>
      {children}
    </span>
  );
};
