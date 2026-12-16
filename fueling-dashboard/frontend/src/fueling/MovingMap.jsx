import { formatClock } from './format';
import {
  DRIVE_TO,
  MARKER_GAP,
  MARKER_H,
  MARKER_W,
  PUMPING,
  TILE_H,
  TILE_W,
  shortName,
  stepColor,
  stepColors,
} from './movingSteps';

export default function MovingMap({
  svgRef,
  width,
  data,
  map,
  moment,
  t,
  following,
  onFollow,
  aircraftTypes,
  loadsPerTail,
}) {
  const { states, pumpedInto } = moment;

  // Equipment at the same aircraft or fillstand stacks in the order it's listed.
  const slotsUsed = {};
  const nextSlot = (place) => {
    slotsUsed[place] = (slotsUsed[place] || 0) + 1;
    return slotsUsed[place] - 1;
  };
  const standCount = map.stands.length || 1;
  const aircraftSpot = (index, slot) => {
    const spot = map.spots[index];
    return [spot.x, spot.y + TILE_H / 2 + 24 + MARKER_H / 2 + slot * (MARKER_H + MARKER_GAP)];
  };
  const standSpot = (k, slot) => {
    const stand = map.stands[k % standCount] || { x: 60, y: 26 };
    return [stand.x, stand.y + 18 + MARKER_H / 2 + slot * (MARKER_H + MARKER_GAP)];
  };
  const between = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  const followedAircraft = following && following.type === 'aircraft' ? data.tails.indexOf(following.key) : -1;

  const parked = states.map((state, k) => {
    if (state.place === 'aircraft') return aircraftSpot(state.aircraft, nextSlot(`aircraft ${state.aircraft}`));
    if (state.place === 'fillstand') return standSpot(k, nextSlot(`stand ${k % standCount}`));
    return null;
  });

  const hoses = [];
  const markers = data.units.map((unit, k) => {
    const state = states[k];
    const current = state.current;
    let pos = parked[k];
    if (state.place === 'to fillstand') {
      const start = state.cameFrom === 'fillstand' ? standSpot(k, 0) : aircraftSpot(state.cameFromAircraft, 0);
      pos = between(start, standSpot(k, 0), state.part);
    } else if (state.place === 'back') {
      pos = between(standSpot(k, 0), aircraftSpot(state.aircraft, 0), state.part);
    }
    const lit =
      !following ||
      (following.type === 'unit' ? following.key === unit.label : current && current.aircraft === followedAircraft);

    if (current && current.where === PUMPING) {
      const spot = map.spots[current.aircraft];
      for (let h = 0; h < current.hoses; h++) {
        // Two stacked markers: their hoses sit side by side in the gap under the aircraft.
        const offset = (h - (current.hoses - 1) / 2) * 8 + (pos[1] > spot.y + 70 ? 10 : -10);
        hoses.push(
          <line
            key={`${unit.label}-${h}`}
            x1={pos[0] + offset}
            y1={pos[1] - MARKER_H / 2}
            x2={spot.x + offset}
            y2={spot.y + TILE_H / 2}
            stroke="#5fb0e6"
            strokeWidth="2"
            className={lit ? '' : 'dim'}
          />,
        );
      }
    }

    let tip = `${unit.label}\n${current ? `${current.name} at ${data.tails[current.aircraft]}` : 'Waiting for its next aircraft'}`;
    if (current) {
      tip += `\n${formatClock(current.from)} to ${formatClock(current.to)} (${Math.ceil(current.to - t)} min left)`;
      if (current.where === PUMPING)
        tip += `\n${current.hoses} ${current.hoses === 1 ? 'hose' : 'hoses'}, ${current.gpm.toLocaleString()} GPM`;
    }
    const capacity = data.capacity[k];
    const aboard = Math.max(0, Math.round(state.fuel));
    if (capacity) tip += `\n${aboard.toLocaleString()} of ${capacity.toLocaleString()} gal aboard`;

    return (
      <g
        key={unit.label}
        className={`clickable${lit ? '' : ' dim'}`}
        transform={`translate(${pos[0]},${pos[1]})`}
        data-tip={tip}
        onClick={() => onFollow('unit', unit.label)}
      >
        <rect
          x={-MARKER_W / 2}
          y={-MARKER_H / 2}
          width={MARKER_W}
          height={MARKER_H}
          rx="10"
          fill={current ? stepColor(current.where) : stepColors.idle}
        />
        <text y="4" textAnchor="middle" fontSize="11" fontWeight="700" fill="#0f2433">
          {shortName(unit.label)}
        </text>
        {capacity > 0 && (
          <>
            <rect x={-MARKER_W / 2 + 6} y={MARKER_H / 2 + 1} width={MARKER_W - 12} height="3" fill="#0f2433" />
            <rect
              x={-MARKER_W / 2 + 6}
              y={MARKER_H / 2 + 1}
              width={(MARKER_W - 12) * Math.min(1, aboard / capacity)}
              height="3"
              fill="#4cc38a"
            />
          </>
        )}
      </g>
    );
  });

  const tiles = data.tails.map((tail, i) => {
    const { x, y } = map.spots[i];
    const doneTimes = data.done
      .filter((item) => item.aircraft === i)
      .map((item) => item.time)
      .sort((a, b) => a - b);
    const doneCount = doneTimes.filter((time) => time <= t).length;
    const since = doneCount ? doneTimes[doneCount - 1] : -1;
    let gallonsIn = 0;
    let flowing = false;
    if (doneCount < doneTimes.length) {
      pumpedInto[i].forEach((item) => {
        if (item.from < since) return;
        gallonsIn += item.gallons;
        if (item.flowing) flowing = true;
      });
    }
    const load = (aircraftTypes[tail.split(' #')[0]] || {}).fuel_load || 1;
    const total = loadsPerTail[tail] || doneTimes.length;
    const followedUnit =
      following && following.type === 'unit'
        ? states[data.units.findIndex((unit) => unit.label === following.key)]
        : null;
    const lit =
      !following ||
      following.key === tail ||
      (followedUnit && followedUnit.place === 'aircraft' && followedUnit.aircraft === i);
    let stroke = '#3b6683';
    if (flowing) stroke = '#5fb0e6';
    let strokeWidth = flowing ? 2 : 1;
    if (following && following.key === tail) strokeWidth = 3;
    const tip =
      `${tail}\n${doneCount} of ${total} loads fueled` +
      (gallonsIn ? `\nThis load: ${Math.round(gallonsIn).toLocaleString()} of ${load.toLocaleString()} gal` : '');

    return (
      <g
        key={tail}
        className={`clickable${lit ? '' : ' dim'}`}
        data-tip={tip}
        onClick={() => onFollow('aircraft', tail)}
      >
        <rect
          x={x - TILE_W / 2}
          y={y - TILE_H / 2}
          width={TILE_W}
          height={TILE_H}
          rx="3"
          fill="#1d4560"
          stroke={stroke}
          strokeWidth={strokeWidth}
        />
        <text x={x} y={y - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="#e6eef4">
          #{tail.split('#')[1]}
        </text>
        <text x={x} y={y + 9} textAnchor="middle" fontSize="11" fill="#9db3c4">
          {doneCount} of {total}
        </text>
        <rect
          x={x - TILE_W / 2 + 4}
          y={y + TILE_H / 2 - 7}
          width={56 * Math.min(1, gallonsIn / load)}
          height="4"
          fill="#5fb0e6"
        />
      </g>
    );
  });

  return (
    <>
      <svg ref={svgRef} className="move-map" viewBox={`0 0 ${width} ${map.height}`}>
        {hoses}
        {map.typeLabels.map((label) => (
          <text key={label.type} x={label.x} y={label.y} fontSize="12" fill="#9db3c4">
            {label.type}
          </text>
        ))}
        {map.stands.map((stand, i) => (
          <g key={i}>
            <rect x={14} y={stand.y - 13} width={MARKER_W} height="26" rx="3" fill="#183b52" stroke="#3b6683" />
            <text x={stand.x} y={stand.y + 4} textAnchor="middle" fontSize="12" fill="#b8cad7">
              C-300 #{i + 1}
            </text>
          </g>
        ))}
        {tiles}
        {markers}
      </svg>

      <ul className="legend">
        <li>
          <span className="swatch" style={{ background: stepColors.setup }} />
          Cool down, position, bond, hookup, unhooking, stow
        </li>
        <li>
          <span className="swatch" style={{ background: stepColors.pump }} />
          Pumping (blue line = a hose)
        </li>
        {data.units.some((unit) => data.steps[unit.label].some((step) => step.where === DRIVE_TO)) && (
          <li>
            <span className="swatch" style={{ background: stepColors.trip }} />
            Truck driving to, at, or back from the fillstand
          </li>
        )}
        {data.capacity.some((capacity) => capacity > 0) && (
          <li>
            <span className="swatch" style={{ background: '#4cc38a' }} />
            Fuel in the truck
          </li>
        )}
        <li>
          <span className="swatch" style={{ background: stepColors.idle }} />
          Waiting for its next aircraft
        </li>
        <li>
          Click an aircraft or a piece of equipment to follow it. Movement to the next aircraft has no time yet, so
          equipment jumps there.
        </li>
      </ul>
    </>
  );
}
