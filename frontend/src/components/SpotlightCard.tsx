import type { CSSProperties, ReactNode } from 'react';

/* React Bits "SpotlightCard" adapted in-house (no extra dependency):
   a soft cyan/magenta radial glow follows the cursor across the card. */
export default function SpotlightCard({
  className = '',
  children,
}: {
  className?: string;
  children: ReactNode;
}) {
  function onMove(e: React.MouseEvent<HTMLDivElement>) {
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty('--spot-x', `${e.clientX - r.left}px`);
    e.currentTarget.style.setProperty('--spot-y', `${e.clientY - r.top}px`);
  }
  return (
    <div
      onMouseMove={onMove}
      style={{ '--spot-x': '50%', '--spot-y': '50%' } as CSSProperties}
      className={`cyber-card spotlight-card rounded-xl border border-slate-200 bg-white p-4 shadow-sm ${className}`}
    >
      {children}
    </div>
  );
}
