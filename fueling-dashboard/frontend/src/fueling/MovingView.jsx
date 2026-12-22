import { useEffect, useMemo, useRef, useState } from 'react';
import { formatClock } from './format';
import useWidth from './useWidth';
import FollowBox from './FollowBox';
import Icon, { equipmentIcon, stepIcon } from './icons';
import MovingMap from './MovingMap';
import { buildSteps, layoutMap, statesAt } from './movingSteps';

export default function MovingView({ result, aircraftTypes, clock, onClockChange }) {
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(5);
  const [following, setFollowing] = useState(null);
  const mapRef = useRef(null);
  const width = useWidth(mapRef);

  const data = useMemo(() => buildSteps(result, aircraftTypes), [result, aircraftTypes]);
  const map = useMemo(() => layoutMap(data, width, result.fillstand_units), [data, width, result.fillstand_units]);
  const t = Math.min(clock, data.end);

  useEffect(() => {
    if (!following) return;
    const stillThere =
      following.type === 'unit'
        ? data.units.some((unit) => unit.label === following.key)
        : data.tails.includes(following.key);
    if (!stillThere) setFollowing(null);
  }, [data, following]);

  const clockRef = useRef(clock);
  clockRef.current = clock;
  useEffect(() => {
    if (!playing) return undefined;
    let last = null;
    let frame;
    function tick(now) {
      if (last !== null) {
        const next = clockRef.current + ((now - last) / 1000) * speed;
        onClockChange(Math.min(next, data.end));
        if (next >= data.end) {
          setPlaying(false);
          return;
        }
      }
      last = now;
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [playing, speed, data.end, onClockChange]);

  // When following, Previous and Next change only stop at the followed item's steps.
  function changeTimes() {
    let list = data.log.map((entry) => entry.from);
    if (following && following.type === 'unit') list = data.steps[following.key].map((step) => step.from);
    if (following && following.type === 'aircraft')
      list = data.aircraftSteps[data.tails.indexOf(following.key)].map((step) => step.from);
    return [...new Set(list)].sort((a, b) => a - b);
  }

  function stepTo(direction) {
    setPlaying(false);
    const now = Math.floor(t);
    const times = changeTimes();
    const target = direction > 0 ? times.find((time) => time > now) : [...times].reverse().find((time) => time < now);
    if (target !== undefined) onClockChange(target);
  }

  function follow(type, key) {
    setFollowing(following && following.key === key ? null : { type, key });
  }

  const moment = statesAt(data, t);
  const { states, pumpingNow, refills, byRoute, peopleWorking } = moment;

  const loadsFueled = data.done.filter((item) => item.time <= t).length;

  const involves = (entry) =>
    !following ||
    (following.type === 'unit' ? entry.who.split(' + ').includes(following.key) : entry.tail === following.key);
  const logEntries = data.log.filter((entry) => entry.from <= t && involves(entry));
  const lastTime = logEntries.length ? logEntries[logEntries.length - 1].from : null;
  const latest = logEntries.filter((entry) => entry.from === lastTime);
  const logLine = (entry) => (
    <>
      <span className="log-time">{formatClock(entry.from)}</span>{' '}
      {entry.who && (
        <>
          <Icon name={equipmentIcon(entry.who)} />
          {entry.who} ·{' '}
        </>
      )}
      <Icon name={stepIcon(entry.name)} />
      <strong>{entry.name}</strong> ({entry.to - entry.from} min, {formatClock(entry.from)} to {formatClock(entry.to)})
      · {entry.tail}
    </>
  );

  return (
    <div className="panel">
      <div className="panel-body">
        <div className="timeline-head">
          <h3>How everything is moving</h3>
          <div className="timeline-controls">
            <button type="button" onClick={() => stepTo(-1)}>
              ◀ Previous change
            </button>
            <button
              type="button"
              onClick={() => {
                if (t >= data.end) onClockChange(0);
                setPlaying(!playing);
              }}
            >
              {playing ? 'Pause' : 'Play'}
            </button>
            <button type="button" onClick={() => stepTo(1)}>
              Next change ▶
            </button>
            <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
              {[2, 5, 10, 20].map((value) => (
                <option key={value} value={value}>
                  {value} min per second
                </option>
              ))}
            </select>
          </div>
        </div>
        <input
          type="range"
          className="move-time"
          min="0"
          max={data.end}
          step="1"
          value={Math.floor(t)}
          onChange={(e) => onClockChange(Number(e.target.value))}
        />

        <div className="move-stats">
          <span>
            Clock<strong>{formatClock(Math.floor(t))}</strong>
          </span>
          <span>
            Loads fueled
            <strong>
              {loadsFueled} of {result.total_loads}
            </strong>
          </span>
          <span>
            Truck refills<strong>{refills}</strong>
          </span>
          <span>
            Pumping now<strong>{pumpingNow}</strong>
          </span>
          <span>
            Hydrant<strong>{byRoute.hydrantPumping} pumping</strong>
          </span>
          <span>
            Trucks
            <strong>
              {byRoute.truckPumping} pumping, {byRoute.truckRefilling} refilling
            </strong>
          </span>
          <span>
            People working now
            <strong>
              {peopleWorking} of {data.available}
            </strong>
          </span>
        </div>

        <p className="move-change">
          {latest.length ? (
            <>
              Last change:{' '}
              {latest.map((entry) => (
                <span key={`${entry.who}-${entry.name}`}>
                  {logLine(entry)}
                  <br />
                </span>
              ))}
            </>
          ) : (
            'Nothing has started yet. Press Play or Next change.'
          )}
        </p>

        <FollowBox data={data} following={following} t={t} states={states} onStop={() => setFollowing(null)} />

        <MovingMap
          svgRef={mapRef}
          width={width}
          data={data}
          map={map}
          moment={moment}
          t={t}
          following={following}
          onFollow={follow}
          aircraftTypes={aircraftTypes}
          loadsPerTail={result.loads_per_tail}
        />

        <h4 className="move-log-head">
          {following ? `Running log for ${following.key} (newest first)` : 'Running log (newest first)'}
        </h4>
        <ol className="move-log">
          {logEntries
            .slice(-80)
            .reverse()
            .map((entry) => (
              <li key={`${entry.from}-${entry.who}-${entry.name}-${entry.tail}`}>{logLine(entry)}</li>
            ))}
        </ol>
      </div>
    </div>
  );
}
