export const DAY = 24 * 60;

export function formatClock(totalMinutes) {
  const h = Math.floor(totalMinutes / 60);
  const m = String(totalMinutes % 60).padStart(2, '0');
  return `${h}:${m}`;
}

export function minutesText(total) {
  const h = Math.floor(total / 60);
  const m = total % 60;
  return h ? `${h} h ${m} m` : `${m} m`;
}

export function gallons(value) {
  return Number(value || 0).toLocaleString();
}

export function plural(count, one, many) {
  return count === 1 ? one : many;
}

export const isRefillStep = (kind) => kind === 'refill' || kind === 'fill';

// Rows the user adds and removes need a steady key for React.
let lastId = 0;
export function newId() {
  lastId += 1;
  return lastId;
}
