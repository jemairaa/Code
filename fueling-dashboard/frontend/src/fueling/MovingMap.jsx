import { formatClock } from './format';
import Icon, { IconKey, aircraftIcon, equipmentIcon, stepIcon } from './icons';
import {
  DRIVE_TO,
  DRIVING,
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

const CREW_SHOWN = 8;
const routeColors = { hydrant: '#5DCAA5', truck: '#f0a23a' };

// One small person per crew member, under the equipment marker. Light while the equipment is working.
function Crew({ count, working }) {
  const shown = Math.min(count, CREW_SHOWN);
  const color = working ? '#e6eef4' : '#6f8a9e';
  return (
    <>
      {Array.from({ length: shown }, (_, i) => (
        <Icon key={i} name="person" size={10} x={-MARKER_W / 2 + 6 + i * 10} y={MARKER_H / 2 + 6} color={color} />
      ))}
      {count > shown && (
        <text x={-MARKER_W / 2 + 8 + shown * 10} y={MARKER_H / 2 + 15} fontSize="10" fill={color}>
          +{count - shown}
        </text>
      )}
    </>
  );
}

function PeopleRow({ label, count, x, y }) {
  const shown = Math.min(count, 40);
  return (
    <>
      <text x={x} y={y + 9} fontSize="11" fill="#9db3c4">
        {label}: {count}
      </text>
      {Array.from({ length: shown }, (_, i) => (
        <Icon key={i} name="person" size={11} x={x + 190 + i * 12} y={y} color="#6f8a9e" />
      ))}
      {count > shown && (
        <text x={x + 194 + shown * 12} y={y + 9} fontSize="11" fill="#9db3c4">
          +{count - shown}
        </text>
      )}
    </>
  );
}

// People who aren't working right now: crews waiting with their equipment, and people not assigned to any.
function NotWorking({ data, moment, at }) {
  const waiting = (data.staffedPieces - moment.workingPieces.size) * data.perEquipment;
  const notAssigned = Math.max(0, data.available - data.staffedPieces * data.perEquipment);
  return (
    <g>
      <text x={at.x} y={at.y + 4} fontSize="12" fontWeight="700" fill="#b8cad7">
        People not working
      </text>
      <PeopleRow label="Waiting with their equipment" count={waiting} x={at.x} y={at.y + 14} />
      <PeopleRow label="Not assigned to equipment" count={notAssigned} x={at.x} y={at.y + 34} />
    </g>
  );
}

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
  const { states, pumpedInto, workingPieces } = moment;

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
  const parkingSpot = (slot) => [map.parking.x, map.parking.y + 18 + MARKER_H / 2 + slot * (MARKER_H + MARKER_GAP)];
  // Trucks start the day at their fillstand, everything else in the parking area.
  const startsAtStand = (k) => data.capacity[k] > 0 && map.stands.length > 0;
  const homeSpot = (k, slot) => (startsAtStand(k) ? standSpot(k, slot) : parkingSpot(slot));
  const between = (a, b, f) => [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  const usesHydrants = data.hydrantFed.some(Boolean);
  const routeColor = (k) => {
    if (data.hydrantFed[k]) return routeColors.hydrant;
    return data.capacity[k] ? routeColors.truck : 'none';
  };
  const followedAircraft = following && following.type === 'aircraft' ? data.tails.indexOf(following.key) : -1;

  const parked = states.map((state, k) => {
    if (state.place === 'aircraft') return aircraftSpot(state.aircraft, nextSlot(`aircraft ${state.aircraft}`));
    if (state.place === 'fillstand') return standSpot(k, nextSlot(`stand ${k % standCount}`));
    if (state.place === 'home') {
      return startsAtStand(k) ? standSpot(k, nextSlot(`stand ${k % standCount}`)) : parkingSpot(nextSlot('parking'));
    }
    return null;
  });

  const hoses = [];
  const markers = data.units.map((unit, k) => {
    const state = states[k];
    const current = state.current;
    let pos = parked[k];
    if (state.place === 'to fillstand') {
      let start = aircraftSpot(state.cameFromAircraft, 0);
      if (state.cameFrom === 'fillstand' || state.cameFrom === 'home') start = homeSpot(k, 0);
      pos = between(start, standSpot(k, 0), state.part);
    } else if (state.place === 'back') {
      pos = between(standSpot(k, 0), aircraftSpot(state.aircraft, 0), state.part);
    } else if (state.place === 'driving') {
      let start = aircraftSpot(state.cameFromAircraft, 0);
      if (state.cameFrom === 'home') start = homeSpot(k, 0);
      else if (state.cameFrom === 'fillstand') start = standSpot(k, 0);
      pos = between(start, aircraftSpot(state.aircraft, 0), state.part);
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

    // A drive with no time entered still glides on screen (the slide class) instead of jumping. Timed drives and
    // trips to and from the fillstand follow the clock instead.
    const doing = current ? `${current.name} at ${data.tails[current.aircraft]}` : 'Waiting for its next aircraft';
    let tip = `${unit.label}\n${doing}`;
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
        className={`clickable${lit ? '' : ' dim'}${state.place === 'aircraft' ? ' slide' : ''}`}
        style={{ transform: `translate(${pos[0]}px, ${pos[1]}px)` }}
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
          stroke={routeColor(k)}
          strokeWidth="2"
        />
        <Icon name={equipmentIcon(unit.name)} size={14} x={-MARKER_W / 2 + 4} y={-7} color="#0f2433" />
        <text y="4" textAnchor="middle" fontSize="11" fontWeight="700" fill="#0f2433">
          {shortName(unit.label)}
        </text>
        <Icon name={stepIcon(current && current.name)} size={14} x={MARKER_W / 2 - 18} y={-7} color="#0f2433" />
        {data.crewShown[k] && <Crew count={data.perEquipment} working={workingPieces.has(unit.piece_label)} />}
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
    // Flying or cooling down: the aircraft's own steps have no equipment.
    const away = data.aircraftSteps[i].find((step) => !step.who && step.from <= t && t < step.to);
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
        <Icon
          name={aircraftIcon((aircraftTypes[tail.split(' #')[0]] || {}).aircraft_type)}
          size={14}
          x={x - TILE_W / 2 + 2}
          y={y - TILE_H / 2 + 2}
          color="#9db3c4"
        />
        <text x={x} y={y - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="#e6eef4">
          #{tail.split('#')[1]}
        </text>
        <text x={x} y={y + 9} textAnchor="middle" fontSize="11" fill="#9db3c4">
          {away ? away.name.replace(' the sortie', '') : `${doneCount} of ${total}`}
        </text>
        <rect
          x={x - TILE_W / 2 + 4}
          y={y + TILE_H / 2 - 7}
          width={56 * Math.min(1, gallonsIn / load)}
          height="4"
          fill="#5fb0e6"
        />
        {usesHydrants && (
          <rect x={x + TILE_W / 2 + 3} y={y + TILE_H / 2 - 8} width="8" height="8" rx="1" fill={routeColors.hydrant} />
        )}
      </g>
    );
  });

  // The key names only the icons on this map.
  const steps = [...data.units.flatMap((unit) => data.steps[unit.label]), ...data.aircraftSteps.flat()].map((step) =>
    stepIcon(step.name),
  );
  const keyNames = [
    ...new Set([
      ...data.tails.map((tail) => aircraftIcon((aircraftTypes[tail.split(' #')[0]] || {}).aircraft_type)),
      ...data.units.map((unit) => equipmentIcon(unit.name)),
      ...(map.stands.length ? ['fillstand'] : []),
      ...['flying', 'coolDown', 'position', 'bond', 'hookup', 'pumping', 'unhooking', 'stow', 'drive', 'fill'].filter(
        (name) => steps.includes(name),
      ),
      'wait',
      'person',
    ]),
  ];

  return (
    <>
      <svg ref={svgRef} className="move-map" viewBox={`0 0 ${width} ${map.height}`}>
        {hoses}
        {map.typeLabels.map((label) => (
          <g key={label.type}>
            <Icon
              name={aircraftIcon((aircraftTypes[label.type] || {}).aircraft_type)}
              size={16}
              x={label.x}
              y={label.y - 12}
              color="#9db3c4"
            />
            <text x={label.x + 18} y={label.y} fontSize="12" fill="#9db3c4">
              {label.type}
            </text>
          </g>
        ))}
        {map.stands.length > 0 && (
          <text x={14} y={map.stands[0].y - 22} fontSize="11" fontWeight="700" fill={routeColors.truck}>
            Where trucks refill
          </text>
        )}
        {map.parking && (
          <text x={14} y={map.parking.y + 4} fontSize="11" fontWeight="700" fill="#b8cad7">
            Equipment parking
          </text>
        )}
        {map.stands.map((stand, i) => (
          <g key={i}>
            <rect x={14} y={stand.y - 13} width={MARKER_W} height="26" rx="3" fill="#183b52" stroke="#3b6683" />
            <Icon name="fillstand" size={14} x={18} y={stand.y - 7} color="#b8cad7" />
            <text x={stand.x + 7} y={stand.y + 4} textAnchor="middle" fontSize="12" fill="#b8cad7">
              Fillstand #{i + 1}
            </text>
          </g>
        ))}
        {tiles}
        {markers}
        <NotWorking data={data} moment={moment} at={map.notWorking} />
      </svg>

      <IconKey names={keyNames} />
      <ul className="legend">
        <li>
          <span className="swatch" style={{ background: stepColors.setup }} />
          Cool down, position, bond, hookup, unhooking, stow
        </li>
        <li>
          <span className="swatch" style={{ background: stepColors.pump }} />
          Pumping (each blue line is a hose)
        </li>
        {data.units.some((unit) => data.steps[unit.label].some((step) => [DRIVE_TO, DRIVING].includes(step.where))) && (
          <li>
            <span className="swatch" style={{ background: stepColors.trip }} />
            Driving, or at the fillstand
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
        {usesHydrants && (
          <li>
            <span className="swatch" style={{ border: `2px solid ${routeColors.hydrant}` }} />
            Hydrant equipment (connects at the hydrant pit beside each aircraft, the small square)
          </li>
        )}
        {data.capacity.some((capacity) => capacity > 0) && (
          <li>
            <span className="swatch" style={{ border: `2px solid ${routeColors.truck}` }} />
            Truck (refills at a fillstand)
          </li>
        )}
        <li>
          Click an aircraft or a piece of equipment to follow it. Equipment starts the day at its fillstand or in the
          parking area. Drives use the times entered on the Equipment step; a blank time takes no time, so the equipment
          slides there on screen.
        </li>
      </ul>
    </>
  );
}
