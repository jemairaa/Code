// The API sends every fueling once, under the unit that did it (its "truck" field).
// When two R-11s fuel one aircraft, each truck has its own fueling; the aircraft counts it once.

export function visitsOfUnit(result, label) {
  return result.visits.filter((visit) => visit.truck === label);
}

export function visitsByTail(result) {
  const byTail = Object.fromEntries(result.tails.map((tail) => [tail, []]));
  result.visits
    .filter((visit) => visit.truck === visit.unit.split(' + ')[0])
    .forEach((visit) => byTail[visit.tail].push(visit));
  Object.values(byTail).forEach((visits) => visits.sort((a, b) => a.start - b.start));
  return byTail;
}
