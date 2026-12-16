import { useState } from 'react';

// One input step: a heading and summary that are always shown, and details behind the arrow.
export default function StepBox({ title, summary, children }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="panel step">
      <button type="button" className="step-head" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span>
          <h3>{title}</h3>
          <span className="step-summary">{summary}</span>
        </span>
        <span className="arrow" aria-hidden="true">
          ▾
        </span>
      </button>
      {open && <div className="step-body">{children}</div>}
    </div>
  );
}
