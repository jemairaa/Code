import { formatClock } from './format';
import Icon, { stepIcon } from './icons';

export default function FollowBox({ data, following, t, states, onStop }) {
  if (!following) {
    return (
      <div className="move-follow">
        Click an aircraft or a piece of equipment on the map to follow it. Everything else dims, and its steps show
        here.
      </div>
    );
  }

  let list;
  let heading = following.key;
  if (following.type === 'unit') {
    const k = data.units.findIndex((unit) => unit.label === following.key);
    list = data.steps[following.key].map((step) => ({ ...step, place: data.tails[step.aircraft] }));
    if (data.capacity[k]) heading += ` · ${Math.max(0, Math.round(states[k].fuel)).toLocaleString()} gal aboard`;
  } else {
    list = data.aircraftSteps[data.tails.indexOf(following.key)].map((step) => ({ ...step, place: step.who }));
  }

  let currentIndex = list.findIndex((step) => step.from <= t && t < step.to);
  if (currentIndex < 0) currentIndex = list.filter((step) => step.to <= t).length;
  const shown = list.slice(Math.max(0, currentIndex - 3), currentIndex + 7);

  return (
    <div className="move-follow">
      <div className="move-follow-head">
        <strong>Following {heading}</strong>
        <button type="button" onClick={onStop}>
          Stop following
        </button>
      </div>
      <ol>
        {shown.length === 0 && <li>No steps.</li>}
        {shown.map((step) => {
          let status = '';
          if (step.to <= t) status = 'done';
          else if (step.from <= t) status = 'now';
          return (
            <li key={`${step.from}-${step.name}`} className={status}>
              <span className="step-time">
                {formatClock(step.from)}–{formatClock(step.to)}
              </span>
              <span>
                {status === 'done' && '✓ '}
                <Icon name={stepIcon(step.name)} />
                {step.name}
                {status === 'now' && ` (${Math.ceil(step.to - t)} min left)`}
                {step.place && ` · ${step.place}`}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
