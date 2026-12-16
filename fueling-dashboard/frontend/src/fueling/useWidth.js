import { useEffect, useState } from 'react';

export default function useWidth(ref) {
  const [width, setWidth] = useState(800);
  useEffect(() => {
    const measure = () => ref.current && setWidth(ref.current.clientWidth);
    measure();
    window.addEventListener('resize', measure);
    return () => window.removeEventListener('resize', measure);
  }, [ref]);
  return width;
}
