import { useEffect, useRef, useState } from 'react';

// Anything with a data-tip attribute gets a hover box. The first line is the heading.
export default function Tooltip() {
  const [tip, setTip] = useState(null);
  const box = useRef(null);

  useEffect(() => {
    function onMove(e) {
      const target = e.target.closest && e.target.closest('[data-tip]');
      if (!target || !target.dataset.tip) {
        setTip(null);
        return;
      }
      setTip({ text: target.dataset.tip, x: e.clientX, y: e.clientY });
    }
    window.addEventListener('mousemove', onMove);
    return () => window.removeEventListener('mousemove', onMove);
  }, []);

  if (!tip) return null;
  const [heading, ...rest] = tip.text.split('\n');
  const width = box.current ? box.current.offsetWidth : 320;
  const height = box.current ? box.current.offsetHeight : 80;
  const left = Math.min(tip.x + 14, window.innerWidth - width - 8);
  const top = tip.y + 16 + height > window.innerHeight ? tip.y - height - 10 : tip.y + 16;

  return (
    <div className="tl-tip" ref={box} style={{ left, top }}>
      <strong>{heading}</strong>
      {rest.join('\n')}
    </div>
  );
}
