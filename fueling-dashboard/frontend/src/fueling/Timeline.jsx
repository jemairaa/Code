import { useRef, useState } from 'react';
import { DAY, formatClock, isRefillStep, minutesText, plural } from './format';
import { aircraftColors } from './reference';
import useWidth from './useWidth';
import Icon, { aircraftIcon, equipmentIcon } from './icons';
import { visitsByTail, visitsOfUnit } from './plan';

const LABEL_WIDTH = 130;
const BAR_ROOM = 34;

function stepTotals(segs) {
  const totals = {};
  let refills = 0;
  segs.forEach(([kind, length, step]) => {
    const name = isRefillStep(kind) ? 'Truck refills' : step.replace(/ \d[\d,]* gal$/, '');
    totals[name] = (totals[name] || 0) + length;
    if (kind === 'fill') refills += 1;
  });
  return { lines: Object.entries(totals).map(([name, length]) => `${name}: ${length} min`), refills };
}

function fuelingTip(heading, visit) {
  const { lines, refills } = stepTotals(visit.segs);
  const refillText = refills
    ? `\n${refills} truck ${plural(refills, 'refill', 'refills')} in the middle of fueling`
    : '';
  // A fueling still going at 24:00 stops there.
  const end = visit.stopped ? DAY : visit.aircraft_done;
  const stoppedText = visit.stopped ? '\nStopped at 24:00. The fueling was not completed.' : '';
  return (
    `${heading}\n${formatClock(visit.start)} to ${formatClock(end)} ` +
    `(${minutesText(end - visit.start)})${stoppedText}${refillText}\n${lines.join('\n')}`
  );
}

// "F-16 #1–4" when the numbers run in order, otherwise each one listed.
function rowName(names) {
  if (names.length === 1) return names[0];
  if (names.every((name) => name.includes(' · hose '))) {
    const cart = names[0].split(' · hose ')[0];
    const hoses = names.map((name) => name.split(' · hose ')[1]);
    return `${cart} · hoses ${hoses[0]}–${hoses[hoses.length - 1]}`;
  }
  const type = names[0].split(' #')[0];
  const numbers = names.map((name) => Number(name.split('#')[1]));
  const inOrder = numbers.every((n, i) => i === 0 || n === numbers[i - 1] + 1);
  return inOrder ? `${type} #${numbers[0]}–${numbers[numbers.length - 1]}` : `${type} #${numbers.join(', #')}`;
}

// Rows that come out exactly the same are shown once, e.g. "F-16 #1–4".
function collapse(rows) {
  const groups = [];
  rows.forEach((row) => {
    const last = groups[groups.length - 1];
    if (last && last.key === row.key && last.type === row.type) last.rows.push(row);
    else groups.push({ key: row.key, type: row.type, rows: [row] });
  });
  return groups;
}

export default function Timeline({ result, aircraftTypes, clock, onClockChange }) {
  const [view, setView] = useState('aircraft');
  const [zoomed, setZoomed] = useState(false);
  const scrollRef = useRef(null);
  const timelineRef = useRef(null);
  const width = useWidth(scrollRef);

  const hourWidth = zoomed ? 60 : Math.max(12, Math.floor((width - LABEL_WIDTH - 2) / 24));
  const px = (minutes) => (minutes * hourWidth) / 60;
  const used = new Set();
  const { units, available, per_equipment: perEquipment, total_loads: totalLoads } = result;
  const unitVisits = Object.fromEntries(units.map((unit) => [unit.label, visitsOfUnit(result, unit.label)]));
  const aircraftVisits = visitsByTail(result);

  function bar(key, start, segs, color, label, tip, icon) {
    if (start >= DAY) return null;
    const length = segs.reduce((sum, seg) => sum + seg[1], 0);
    const width = Math.min(length, DAY - start);
    const strips = [];
    let at = start;
    segs.forEach(([kind, minutes], i) => {
      if (isRefillStep(kind) && at < DAY) {
        strips.push(
          <span key={i} className="paused" style={{ left: px(at - start), width: px(Math.min(minutes, DAY - at)) }} />,
        );
        used.add('paused');
      }
      at += minutes;
    });
    const refills = segs.filter(([kind]) => kind === 'fill').length;
    const full = refills ? `${label} · ${refills} ${plural(refills, 'refill', 'refills')}` : label;
    const showIcon = icon && px(width) >= 18;
    const room = px(width) - (showIcon ? 16 : 0);
    let shown = '';
    if (room >= full.length * 6.5 + 10) shown = full;
    else if (room >= label.length * 6.5 + 10) shown = label;
    return (
      <div
        key={key}
        className="visit bar"
        style={{ left: px(start), width: px(width), background: color }}
        data-tip={tip}
      >
        {strips}
        {showIcon && <Icon name={icon} size={14} color="#0f2433" />}
        {shown && <span className={showIcon ? 'visit-name after-icon' : 'visit-name'}>{shown}</span>}
      </div>
    );
  }

  function wait(key, from, to, heading, why) {
    if (from >= DAY || to <= from) return null;
    const end = Math.min(to, DAY);
    used.add('waiting');
    const tip = `${heading}\n${formatClock(from)} to ${formatClock(end)} (${minutesText(end - from)})\n${why}`;
    return <div key={key} className="visit waiting" style={{ left: px(from), width: px(end - from) }} data-tip={tip} />;
  }

  function row(key, label, sub, inner, tip, extraClass = '', icon = null) {
    return (
      <div key={key} className={`tl-row${extraClass}`}>
        <div className="tl-label" data-tip={tip}>
          {icon && <Icon name={icon} />}
          {label}
          <small>{sub}</small>
        </div>
        <div className="tl-track">{inner}</div>
      </div>
    );
  }

  function equipmentRows() {
    const rows = units.map((unit) => {
      const inner = [];
      unitVisits[unit.label].forEach((visit, i) => {
        if (visit.pre_segs.length && visit.pre_start < DAY) {
          // Before a fueling, equipment either refills first or drives to the aircraft, never both.
          const driving = visit.pre_segs[0][0] === 'drive';
          const kind = driving ? 'driving' : 'refill';
          const end = visit.pre_start + visit.pre_segs.reduce((sum, seg) => sum + seg[1], 0);
          const tip = driving
            ? `${unit.label}: ${visit.pre_segs[0][2]} (${visit.tail})\n${formatClock(visit.pre_start)} to ${formatClock(end)}`
            : `${unit.label} refilling before ${visit.tail}\n${formatClock(visit.pre_start)} to ` +
              `${formatClock(end)}\nIt refills first so it has enough fuel for the whole aircraft.`;
          used.add(kind);
          inner.push(
            <div
              key={`${kind}-${i}`}
              className={`visit ${kind}`}
              style={{ left: px(visit.pre_start), width: px(Math.min(end, DAY) - visit.pre_start) }}
              data-tip={tip}
            >
              {px(Math.min(end, DAY) - visit.pre_start) >= 18 && (
                <Icon name={driving ? 'drive' : 'fill'} size={14} color="#0f2433" />
              )}
            </div>,
          );
        }
        used.add(`type:${visit.aircraft}`);
        inner.push(
          bar(
            `bar-${i}`,
            visit.start,
            visit.segs,
            aircraftColors[visit.aircraft] || '#5fb0e6',
            visit.aircraft,
            fuelingTip(`${unit.label} fueling ${visit.tail}`, visit),
            aircraftIcon((aircraftTypes[visit.aircraft] || {}).aircraft_type),
          ),
        );
        if (visit.aircraft_done < DAY) {
          used.add('movement');
          inner.push(
            <div
              key={`move-${i}`}
              className="movement"
              style={{ left: px(visit.aircraft_done) }}
              data-tip={'Movement to the next aircraft\nNo time has been assigned to movement.'}
            />,
          );
        }
      });
      let key = unit.staffed
        ? JSON.stringify(unitVisits[unit.label].map((v) => [v.aircraft, v.pre_start, v.start, v.aircraft_done]))
        : unit.not_running;
      // Hose lanes only merge with the other hose of the same cart.
      if (unit.lanes > 1) key = `${unit.piece_label} ${key}`;
      return { name: unit.label, type: unit.name, unit, inner, key };
    });

    if (rows.length === 0) return [row('none', '—', '', null, '')];
    return collapse(rows).map((group) => {
      const { unit, inner } = group.rows[0];
      const name = rowName(group.rows.map((r) => r.name));
      if (!unit.staffed) {
        const why =
          unit.not_running === 'Not staffed'
            ? `Not staffed. Each piece requires ${perEquipment} people to operate.`
            : 'All hydrant pits are in use, so no crew is assigned to this equipment.';
        return row(name, name, unit.not_running, null, `${name}\n${why}`, ' unstaffed', equipmentIcon(unit.name));
      }
      let sub = `${unitVisits[unit.label].length} aircraft`;
      if (unit.is_truck) sub += ` · ${unit.refills} ${plural(unit.refills, 'refill', 'refills')}`;
      if (group.rows.length > 1) sub += ' each';
      const tip = `${name}\n${
        unitVisits[unit.label].length
          ? unitVisits[unit.label]
              .map((v) => `${v.aircraft}: ${formatClock(v.start)} to ${formatClock(v.aircraft_done)}`)
              .join('\n')
          : 'No aircraft fueled.'
      }`;
      return row(name, name, sub, inner, tip, '', equipmentIcon(unit.name));
    });
  }

  function aircraftRows() {
    const rows = Object.entries(aircraftVisits).map(([tail, visits]) => {
      const inner = [];
      visits.forEach((visit, i) => {
        let why = 'The aircraft is ready, but no compatible staffed equipment is available.';
        if (visit.pre_segs.length && visit.pre_segs[0][0] === 'drive') why = `${visit.unit} is driving to it.`;
        else if (visit.pre_segs.length) why = `${visit.unit} refills first so it has enough fuel.`;
        const landed = visit.ready - visit.cool_down;
        if (visit.sortie_minutes && landed - visit.sortie_minutes < DAY) {
          const from = landed - visit.sortie_minutes;
          const to = Math.min(landed, DAY);
          used.add('flying');
          inner.push(
            <div
              key={`fly-${i}`}
              className="visit flying"
              style={{ left: px(from), width: px(to - from) }}
              data-tip={`${tail} flying its sortie\n${formatClock(from)} to ${formatClock(to)}`}
            >
              {px(to - from) >= 18 && <Icon name="flying" size={14} color="#0f2433" />}
            </div>,
          );
        }
        if (visit.cool_down && visit.ready - visit.cool_down < DAY) {
          const from = visit.ready - visit.cool_down;
          const to = Math.min(visit.ready, DAY);
          used.add('cooling');
          inner.push(
            <div
              key={`cool-${i}`}
              className="visit cooling"
              style={{ left: px(from), width: px(to - from) }}
              data-tip={`${tail} cooling down\n${formatClock(from)} to ${formatClock(to)}\nThe equipment is free during this time.`}
            >
              {px(to - from) >= 18 && <Icon name="coolDown" size={14} color="#0f2433" />}
            </div>,
          );
        }
        inner.push(wait(`wait-${i}`, visit.ready, visit.start, `${tail} waiting for equipment`, why));
        used.add('fueling');
        inner.push(
          bar(
            `bar-${i}`,
            visit.start,
            visit.segs,
            '#5fb0e6',
            visit.unit.split(' #')[0],
            fuelingTip(`${tail} fueled by ${visit.unit}`, visit),
            equipmentIcon(visit.unit),
          ),
        );
      });
      if (tail in result.aircraft_missed) {
        inner.push(wait('missed', result.aircraft_missed[tail], DAY, `${tail} not fueled`, result.missed_why[tail]));
      }
      const done = visits.filter((visit) => visit.aircraft_done <= DAY).length;
      const planned = result.loads_per_tail[tail] || 0;
      const key = JSON.stringify([
        visits.map((v) => [v.ready, v.start, v.aircraft_done]),
        result.aircraft_missed[tail],
      ]);
      return { name: tail, type: tail.split(' #')[0], visits, inner, done, planned, key };
    });

    if (rows.length === 0) return [row('none', '—', '', null, '')];
    return collapse(rows).map((group) => {
      const first = group.rows[0];
      const name = rowName(group.rows.map((r) => r.name));
      let sub = `${first.done} of ${first.planned} ${plural(first.planned, 'load', 'loads')} fueled`;
      if (group.rows.length > 1) sub += ' each';
      const tip = group.rows
        .map((r) => `${r.name}: ${r.visits.map((v) => v.unit).join(', ') || 'not fueled'}`)
        .join('\n');
      return row(
        name,
        name,
        sub,
        first.inner,
        `${name}\n${tip}`,
        first.done < first.planned ? ' short-loads' : '',
        aircraftIcon((aircraftTypes[first.type] || {}).aircraft_type),
      );
    });
  }

  // People needed each hour: people per piece times the pieces working in that hour.
  const hours = [];
  for (let h = 0; h < 24; h++) {
    const from = h * 60;
    const to = from + 60;
    const busy = [];
    const busyPieces = new Set();
    units.forEach((unit) => {
      const doing = unitVisits[unit.label].filter((visit) => visit.pre_start < to && visit.aircraft_done > from);
      if (doing.length) {
        busy.push(`${unit.label}: ${doing.map((visit) => visit.tail).join(', ')}`);
        busyPieces.add(unit.piece_label);
      }
    });
    hours.push({ h, from, to, busy, needed: busyPieces.size * perEquipment });
  }
  const top = Math.max(available, ...hours.map((hour) => hour.needed), 1);

  function barNumber(value, barHeight) {
    if (hourWidth < 22 || !value) return null;
    const inside = barHeight >= 14;
    const bottom = inside ? 4 + barHeight - 13 : 4 + barHeight + 1;
    return (
      <span className={`people-number${inside ? ' inside' : ''}`} style={{ bottom }}>
        {value}
      </span>
    );
  }

  const doneTimes = Object.values(aircraftVisits)
    .flat()
    .map((visit) => visit.aircraft_done)
    .filter((time) => time <= DAY);
  const allLoadsReached = totalLoads > 0 && doneTimes.length === totalLoads;

  const hourLabels = [];
  for (let h = 0; h < 24; h += hourWidth < 24 ? 2 : 1) {
    hourLabels.push(
      <span key={h} className="tl-hour" style={{ left: h * hourWidth + 3 }}>
        {h}
      </span>,
    );
  }

  const bodyRows = view === 'equipment' ? equipmentRows() : aircraftRows();

  const peopleRow = (
    <div className="tl-row tl-people">
      <div className="tl-label">
        People needed by hour<small>{available} available</small>
      </div>
      <div className="tl-track">
        <span
          className="available-line"
          style={{ bottom: (available / top) * BAR_ROOM + 4 }}
          data-tip={`${available} people available`}
        />
        {hours.map((hour) => {
          const short = hour.needed > available;
          if (short) used.add('short');
          const height = (hour.needed / top) * BAR_ROOM;
          const tip =
            `Hour ${hour.h} (${formatClock(hour.from)} to ${formatClock(hour.to)})\n` +
            `${hour.needed} people needed, ${available} available\n` +
            (hour.busy.length
              ? `Working (${perEquipment} people each):\n${hour.busy.join('\n')}`
              : 'No equipment working');
          return (
            <div key={hour.h} className="people-cell" data-tip={tip}>
              <span className={`people-bar${short ? ' short' : ''}`} style={{ height }} />
              {barNumber(hour.needed, height)}
            </div>
          );
        })}
      </div>
    </div>
  );

  const loadsRow = totalLoads > 0 && (
    <div className="tl-row tl-people">
      <div className="tl-label">
        Loads fueled so far<small>N = {totalLoads}</small>
      </div>
      <div className="tl-track">
        <span className="target-line" style={{ bottom: BAR_ROOM + 4 }} data-tip={`N = ${totalLoads} loads`} />
        {hours.map((hour) => {
          const soFar = doneTimes.filter((time) => time <= hour.to).length;
          const height = (soFar / totalLoads) * BAR_ROOM;
          const reached = soFar === totalLoads;
          return (
            <div
              key={hour.h}
              className="people-cell"
              data-tip={`By ${formatClock(hour.to)}\n${soFar} of ${totalLoads} loads fueled`}
            >
              <span className={`loads-bar${reached ? ' reached' : ''}`} style={{ height }} />
              {barNumber(soFar, height)}
            </div>
          );
        })}
      </div>
    </div>
  );

  function moveClock(e) {
    const x = e.clientX - timelineRef.current.getBoundingClientRect().left - LABEL_WIDTH;
    if (x >= 0) onClockChange(Math.max(0, Math.min(DAY, Math.round((x / hourWidth) * 60))));
  }

  // The legend lists only what's on the screen. The rows above record what they drew in `used`, so this comes after them.
  const legend = [];
  const swatch = (key, style, label) => (
    <li key={key}>
      <span className="swatch" style={style} />
      {label}
    </li>
  );
  Object.keys(aircraftColors).forEach((type) => {
    if (used.has(`type:${type}`)) legend.push(swatch(type, { background: aircraftColors[type] }, `Fueling ${type}`));
  });
  if (used.has('fueling')) legend.push(swatch('fueling', { background: '#5fb0e6' }, 'Being fueled'));
  if (used.has('paused'))
    legend.push(swatch('paused', { background: '#b9dcf3' }, 'Lighter part: fueling paused while the truck refills'));
  if (used.has('refill'))
    legend.push(swatch('refill', { background: '#c9a14a' }, 'Truck refilling before its next aircraft'));
  if (used.has('driving')) legend.push(swatch('driving', { background: '#d9b98a' }, 'Driving to the aircraft'));
  if (used.has('flying')) legend.push(swatch('flying', { background: '#c3b4ea' }, 'Aircraft flying its sortie'));
  if (used.has('cooling'))
    legend.push(swatch('cooling', { background: '#9fd3c7' }, 'Aircraft cooling down before its next load'));
  if (used.has('waiting'))
    legend.push(
      <li key="waiting">
        <span className="swatch waiting" />
        Waiting for equipment
      </li>,
    );
  if (used.has('movement'))
    legend.push(
      <li key="movement">
        <span className="swatch movement-swatch" />
        Movement to the next aircraft (no time assigned)
      </li>,
    );
  legend.push(
    <li key="available">
      <span className="swatch available-swatch" />
      People available
    </li>,
  );
  legend.push(
    swatch(
      'clock',
      { background: '#f0a23a', width: 3 },
      'Clock of "How everything is moving" (click the timeline to move it)',
    ),
  );
  if (allLoadsReached) legend.push(swatch('reached', { background: '#8fd19e' }, 'All N loads fueled'));
  if (used.has('short')) legend.push(swatch('short', { background: '#f0a23a' }, 'More people needed than available'));

  return (
    <div className="panel">
      <div className="panel-body">
        <div className="timeline-head">
          <h3>Fueling timeline</h3>
          <div className="timeline-controls">
            <div className="view-switch">
              <button type="button" className={view === 'aircraft' ? 'active' : ''} onClick={() => setView('aircraft')}>
                By aircraft
              </button>
              <button
                type="button"
                className={view === 'equipment' ? 'active' : ''}
                onClick={() => setView('equipment')}
              >
                By equipment
              </button>
            </div>
            <button type="button" onClick={() => setZoomed(!zoomed)}>
              {zoomed ? 'Fit 24 hours' : 'Zoom in'}
            </button>
          </div>
        </div>
        <div className="timeline-scroll" ref={scrollRef}>
          <div className="timeline" ref={timelineRef} style={{ '--hour': `${hourWidth}px` }} onClick={moveClock}>
            <div className="tl-row tl-hours">
              <div className="tl-label">Hour</div>
              <div className="tl-track">{hourLabels}</div>
            </div>
            {bodyRows}
            {peopleRow}
            {loadsRow}
            <div className="now-line" style={{ left: LABEL_WIDTH + px(clock) }} />
          </div>
        </div>
        <ul className="legend">{legend}</ul>
      </div>
    </div>
  );
}
