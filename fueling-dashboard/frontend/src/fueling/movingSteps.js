import { DAY, isRefillStep } from './format';
import { visitsByTail, visitsOfUnit } from './plan';

export const AT_AIRCRAFT = 'at aircraft';
export const PUMPING = 'pumping';
export const DRIVE_TO = 'drive to';
export const AT_FILLSTAND = 'at fillstand';
export const DRIVE_BACK = 'drive back';
export const DRIVING = 'driving to aircraft';

export const MARKER_W = 88;
export const MARKER_H = 20;
export const MARKER_GAP = 18;
export const TILE_W = 64;
export const TILE_H = 44;
export const stepColors = { setup: '#e6eef4', pump: '#5fb0e6', trip: '#c9a14a', idle: '#6f8a9e' };

function stepWhere([kind, , label]) {
  if (kind === 'pumping') return PUMPING;
  if (kind === 'drive') return DRIVING;
  if (label.startsWith('Drive to')) return DRIVE_TO;
  if (label.startsWith('Drive back')) return DRIVE_BACK;
  if (isRefillStep(kind)) return AT_FILLSTAND;
  return AT_AIRCRAFT;
}

export function stepColor(where) {
  if (where === PUMPING) return stepColors.pump;
  if (where === AT_AIRCRAFT) return stepColors.setup;
  return stepColors.trip;
}

// "Hose Cart (MH-2 Series) #1 · hose 2" becomes "MH-2 #1". "R-11 #3" stays the same.
export function shortName(label) {
  const type = label.includes('MH-2') ? 'MH-2' : label.split(' ')[0];
  const number = label.split('#')[1].split(' ')[0];
  return `${type} #${number}`;
}

// "Pumping 1,100 gal" gives 1100.
function gallonsIn(stepName) {
  const match = stepName.match(/([\d,]+) gal/);
  return match ? Number(match[1].replace(/,/g, '')) : 0;
}

function timedSteps(visit) {
  const timed = [];
  let at = visit.pre_start;
  visit.pre_segs.forEach((seg) => {
    timed.push({ from: at, to: at + seg[1], seg });
    at += seg[1];
  });
  at = visit.start;
  visit.segs.forEach((seg) => {
    timed.push({ from: at, to: at + seg[1], seg });
    at += seg[1];
  });
  return timed;
}

export function buildSteps(result, aircraftTypes) {
  const tails = result.tails;
  const byTail = visitsByTail(result);
  const done = [];
  const aircraftSteps = tails.map((tail, aircraft) =>
    byTail[tail].flatMap((visit) => {
      done.push({ time: visit.aircraft_done, aircraft });
      const steps = timedSteps(visit)
        .filter(({ from, to }) => to > from)
        .map(({ from, to, seg }) => ({ from, to, name: seg[2], who: visit.unit, tail }));
      // Flying the sortie and cooling down are the aircraft's own steps, with no equipment.
      const landed = visit.ready - visit.cool_down;
      if (visit.cool_down) steps.unshift({ from: landed, to: visit.ready, name: 'Cool down', who: '', tail });
      if (visit.sortie_minutes) {
        steps.unshift({ from: landed - visit.sortie_minutes, to: landed, name: 'Flying the sortie', who: '', tail });
      }
      return steps;
    }),
  );

  const units = result.units.filter((unit) => visitsOfUnit(result, unit.label).length);
  const steps = {};
  units.forEach((unit) => {
    steps[unit.label] = visitsOfUnit(result, unit.label)
      .flatMap((visit) => {
        const points = (aircraftTypes[visit.aircraft] || {}).points || 1;
        const hoses = visit.paired || unit.lanes > 1 ? 1 : Math.min(unit.connections || 1, points);
        const gpm = Math.round(visit.paired ? visit.gpm / 2 : visit.gpm);
        return timedSteps(visit).map(({ from, to, seg }) => ({
          from,
          to,
          where: stepWhere(seg),
          aircraft: tails.indexOf(visit.tail),
          name: seg[2],
          gallons: seg[0] === 'pumping' || seg[0] === 'fill' ? gallonsIn(seg[2]) : 0,
          fill: seg[0] === 'fill',
          hoses,
          gpm,
        }));
      })
      .sort((a, b) => a.from - b.from);
  });

  return {
    tails,
    units,
    steps,
    aircraftSteps,
    done,
    log: aircraftSteps.flat().sort((a, b) => a.from - b.from),
    capacity: units.map((unit) => (unit.is_truck ? unit.capacity : 0)),
    hydrantFed: units.map((unit) => unit.hydrant_fed),
    // People: the same crew stays with its piece of equipment all day. A hose cart's crew shows on its first hose.
    perEquipment: result.per_equipment || 1,
    available: result.available,
    staffedPieces: new Set(result.units.filter((unit) => unit.staffed).map((unit) => unit.piece_label)).size,
    crewShown: units.map((unit) => unit.label === unit.piece_label || unit.label.endsWith(' · hose 1')),
    end: Math.min(DAY, Math.max(0, ...done.map((item) => item.time))),
  };
}

export function layoutMap(data, width, fillstandCount) {
  // Fillstands only matter to trucks.
  const fillstands = data.capacity.some((capacity) => capacity > 0) ? fillstandCount : 0;
  const truckCount = data.capacity.filter((capacity) => capacity > 0).length;
  const perStand = fillstands ? Math.ceil(truckCount / fillstands) : 0;
  const standGap = Math.max(70, 36 + perStand * (MARKER_H + MARKER_GAP));
  // Without a fillstand, trucks start the day in the parking area too.
  const parkedCount = fillstands ? data.capacity.filter((capacity) => !capacity).length : data.capacity.length;
  const left = fillstands || parkedCount ? MARKER_W + 40 : 10;
  const columnWidth = MARKER_W + 14;
  const rowHeight = TILE_H + 24 + 2 * (MARKER_H + MARKER_GAP) + 16;
  const perRow = Math.max(1, Math.floor((width - left - 10) / columnWidth));

  const spots = [];
  const typeLabels = [];
  let y = 20;
  [...new Set(data.tails.map((tail) => tail.split(' #')[0]))].forEach((type) => {
    typeLabels.push({ type, x: left, y });
    const ofType = data.tails.filter((tail) => tail.split(' #')[0] === type);
    ofType.forEach((tail, i) => {
      spots[data.tails.indexOf(tail)] = {
        x: left + (i % perRow) * columnWidth + columnWidth / 2,
        y: y + 8 + Math.floor(i / perRow) * rowHeight + TILE_H / 2,
      };
    });
    y += 8 + Math.ceil(ofType.length / perRow) * rowHeight;
  });

  const stands = [];
  for (let i = 0; i < fillstands; i++) stands.push({ x: 14 + MARKER_W / 2, y: 40 + i * standGap });
  // Equipment that never goes to a fillstand (R-12s, hose carts, FORCE) starts the day here.
  const parking = parkedCount ? { x: 14 + MARKER_W / 2, y: 40 + fillstands * standGap + 20 } : null;
  const leftHeight = parking ? parking.y + parkedCount * (MARKER_H + MARKER_GAP) + 10 : fillstands * standGap + 24;
  const height = Math.max(y, leftHeight);
  return { spots, stands, parking, typeLabels, notWorking: { x: 10, y: height + 10 }, height: height + 70 };
}

export function statesAt(data, t) {
  const pumpedInto = data.tails.map(() => []);
  const workingPieces = new Set();
  let pumpingNow = 0;
  let refills = 0;
  const byRoute = { hydrantPumping: 0, truckPumping: 0, truckRefilling: 0 };
  const states = data.units.map((unit, k) => {
    const list = data.steps[unit.label];
    const state = { place: 'home', aircraft: list[0].aircraft, current: null, part: 0, fuel: data.capacity[k] };
    for (const step of list) {
      if (step.from > t) break;
      const part = Math.min(1, (t - step.from) / Math.max(1, step.to - step.from));
      if (step.where === PUMPING) {
        state.fuel -= step.gallons * part;
        pumpedInto[step.aircraft].push({ from: step.from, gallons: step.gallons * part, flowing: t < step.to });
      }
      if (step.fill) state.fuel += step.gallons * part;
      if (step.where === DRIVE_TO) refills += 1;
      const atStand = step.where === DRIVE_TO || step.where === AT_FILLSTAND;
      if (t >= step.to) {
        state.place = atStand ? 'fillstand' : 'aircraft';
        state.aircraft = step.aircraft;
        continue;
      }
      state.cameFrom = state.place;
      state.cameFromAircraft = state.aircraft;
      state.current = step;
      workingPieces.add(data.units[k].piece_label);
      state.part = part;
      state.aircraft = step.aircraft;
      if (step.where === DRIVE_TO) state.place = 'to fillstand';
      else if (step.where === AT_FILLSTAND) state.place = 'fillstand';
      else if (step.where === DRIVE_BACK) state.place = 'back';
      else if (step.where === DRIVING) state.place = 'driving';
      else state.place = 'aircraft';
      if (step.where === PUMPING) {
        pumpingNow += 1;
        if (data.hydrantFed[k]) byRoute.hydrantPumping += 1;
        else if (data.capacity[k]) byRoute.truckPumping += 1;
      }
      if (['to fillstand', 'fillstand', 'back'].includes(state.place)) byRoute.truckRefilling += 1;
      break;
    }
    return state;
  });
  return {
    states,
    pumpedInto,
    pumpingNow,
    refills,
    byRoute,
    workingPieces,
    peopleWorking: workingPieces.size * data.perEquipment,
  };
}
