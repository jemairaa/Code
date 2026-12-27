const number = (value) => Number(value) || 0;

// Every FORCE part counts as one "FORCE" when checking what an aircraft can use.
export function itemKey(category, name) {
  return category && category.startsWith('FORCE') ? 'FORCE' : name;
}

// Fuel servicing vehicles and FORCE can be brought in, but a hydrant can't, so hydrant equipment only works where the
// airfield's fuel_dispensing_method is "hydrants".
export const hydrantEquipment = ['Hydrant pit', 'R-12', 'Hose Cart (MH-2 Series)'];

export function hasNoHydrant(airfield) {
  const how = airfield && airfield.dispensing_method ? airfield.dispensing_method.trim().toLowerCase() : '';
  return how !== '' && how !== 'hydrants';
}

export function whoCantUse(aircraftTypes, aircraftNames, category, name) {
  const item = itemKey(category, name);
  return aircraftNames.filter((aircraft) => item in ((aircraftTypes[aircraft] || {}).not_compatible || {}));
}

// Grayed out: none of the selected aircraft can use it.
export function noneCanUse(aircraftTypes, aircraftNames, category, name) {
  const cannot = whoCantUse(aircraftTypes, aircraftNames, category, name);
  return cannot.length > 0 && cannot.length === aircraftNames.length;
}

export function enteredEquipment(equipment) {
  return equipment.flatMap((group) =>
    group.items
      .filter((item) => group.category && item.name && number(item.units) > 0)
      .map((item) => ({ category: group.category, name: item.name, units: number(item.units) })),
  );
}

// Fillstands don't fuel aircraft.
export function fuelingEquipmentNames(equipment) {
  const rows = enteredEquipment(equipment).filter((row) => row.category !== 'Fillstands');
  return [...new Set(rows.map((row) => itemKey(row.category, row.name)))];
}

// Trucks start full, and that fuel is extra on top of fuel on hand.
export function fuelInTrucks(equipment) {
  return equipment
    .filter((group) => group.category === 'Fuel servicing vehicles')
    .flatMap((group) => group.items)
    .reduce((sum, item) => sum + number(item.units) * number(item.capacity), 0);
}
