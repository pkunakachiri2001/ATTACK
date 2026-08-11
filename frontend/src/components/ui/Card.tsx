import React, { ReactNode } from 'react';
import clsx from 'clsx';

export const Card = ({ children, className }: { children: ReactNode; className?: string }) => {
  return (
    <div className={clsx("bg-white border border-slate-200 rounded-lg shadow-sm overflow-hidden", className)}>
      {children}
    </div>
  );
};

export const CardHeader = ({ children, className }: { children: ReactNode; className?: string }) => {
  return (
    <div className={clsx("px-5 py-4 border-b border-slate-100 flex flex-col md:flex-row md:items-center justify-between gap-2", className)}>
      {children}
    </div>
  );
};

export const CardTitle = ({ children, className }: { children: ReactNode; className?: string }) => {
  return (
    <h3 className={clsx("text-base font-semibold text-slate-800", className)}>
      {children}
    </h3>
  );
};

export const CardContent = ({ children, className }: { children: ReactNode; className?: string }) => {
  return (
    <div className={clsx("px-5 py-4", className)}>
      {children}
    </div>
  );
};
