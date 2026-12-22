export const methods = [
  { key: 'hydrant', name: 'Hydrant (R-12, hose carts)' },
  { key: 'trucks', name: 'Fuel trucks (R-9, R-11)' },
  { key: 'force', name: 'FORCE' },
  { key: 'all', name: 'All methods together' },
];

// Categories as fuel_airfield_points and the planner name them. The planner staffs equipment in this order.
export const equipmentCatalog = {
  Hydrant: ['Hydrant pit', 'Type III hydrant'],
  'Fuel servicing vehicles': ['R-9', 'R-11', 'R-12'],
  Fillstands: ['Fillstand'],
  'Hose carts': ['Hose Cart (MH-2 Series)'],
  FORCE: ['Bladder', 'R-18 pumping unit', 'R-19 filter separator', 'R-20 servicing platform'],
};

// Categories as the Equipment step shows them, with the columns each one needs. Trucks are the only equipment
// that carries fuel, so only they have a capacity.
export const equipmentGroups = {
  Hydrant: { names: ['Hydrant pit', 'Type III hydrant', 'R-12', 'Hose Cart (MH-2 Series)'], columns: ['units', 'gpm'] },
  'Truck / refueler': { names: ['R-9', 'R-11', 'Fillstand'], columns: ['units', 'gpm', 'capacity'] },
  FORCE: { names: equipmentCatalog.FORCE, columns: ['units', 'gpm'] },
};

// Equipment in fuel_airfield_points that carries ground fuel only, so it never fuels aircraft.
export const groundFuelEquipment = ['C-300', 'Ground fuel truck', 'R-13 (C-303)'];

// Sample starting times in minutes, one set per category on screen.
// Fillstands fill trucks, so they have no times of their own.
export const defaultTimes = {
  Hydrant: { position: 5, bond: 2, hookup: 10, unhooking: 5, stow: 3 },
  'Truck / refueler': {
    position: 5,
    bond: 2,
    hookup: 10,
    unhooking: 5,
    stow: 3,
    drive_to: 10,
    drive_back: '',
    fillstand_hookup: 10,
    fillstand_unhooking: 5,
  },
  FORCE: { position: 10, bond: 2, hookup: 10, unhooking: 5, stow: 5 },
};

export const timeFields = [
  ['drive_out', 'Drive to the first aircraft'],
  ['move', 'Move to the next aircraft'],
  ['position', 'Position the equipment'],
  ['bond', 'Bond'],
  ['hookup', 'Hookup'],
  ['unhooking', 'Unhooking'],
  ['stow', 'Stow'],
  ['drive_to', 'Drive to the fillstand'],
  ['drive_back', 'Drive back'],
  ['fillstand_hookup', 'Hookup at the fillstand'],
  ['fillstand_unhooking', 'Unhooking at the fillstand'],
];
export const truckOnlyFields = ['drive_to', 'drive_back', 'fillstand_hookup', 'fillstand_unhooking'];

// Positions named in TO 00-25-172 and checklists CL-4 and CL-5. Two differently named positions are not merged.
// Outside agencies, aircrew and commanders are left out.
export const allPositions = [
  'Aircraft servicing supervisor',
  'Servicing supervisor',
  'Refueling supervisor',
  'Aircraft refueling supervisor',
  'Hot Pad Refueling Supervisor (HPRS)',
  'Aircraft Turnaround Supervisor (ATS)',
  'Concurrent Servicing Supervisor (CSS)',
  'Chief Servicing Supervisor (CSS)',
  'FARP hot refueling supervisor',
  'Supervisory Contractor Representative (SCR)',
  'Fuels specialist (2F0X1)',
  'Fuel servicing operator',
  'Fuel servicing equipment operator',
  'Refueling unit operator',
  'Refueling operator',
  'Hydrant Servicing Vehicle operator',
  'Hydrant operator',
  'Hot Refueling Equipment Operator (REO)',
  'Refueling Panel Operator (RPO)',
  'Fuel control panel operator',
  'APU/panel operator',
  'Pump operator',
  'Fuel nozzle operator',
  'FORCE operator',
  'R-18 Pumping Unit operator',
  'R-20 Servicing Platform operator',
  'Tank truck operator',
  'SPR monitor (SPRM)',
  'Passenger compartment monitor',
  'Servicing crew member',
  'Aircraft servicing crew',
  'Fuel servicing team member',
  'Ground crew',
  'Spotter',
  'Safety observer',
  'Fire guard',
  'Crew chief',
  'Transient alert',
];

// Roles each checklist names for its equipment.
// R-9 and R-11: CL-4 chapter 2. R-12: CL-5. R-18 and R-20: CL-4 chapter 11 (FORCE).
export const positionsForEquipment = {
  'R-9': ['Refueling operator', 'Fuel servicing equipment operator', 'Servicing crew member', 'Spotter'],
  'R-11': ['Refueling operator', 'Fuel servicing equipment operator', 'Servicing crew member', 'Spotter'],
  'R-12': ['Hydrant Servicing Vehicle operator', 'Aircraft servicing supervisor', 'Aircraft servicing crew', 'Spotter'],
  'R-18 pumping unit': ['R-18 Pumping Unit operator', 'Servicing crew member'],
  'R-20 servicing platform': ['R-20 Servicing Platform operator', 'Servicing crew member'],
};

export const startingPeople = {
  'Servicing crew member': 1,
  'Refueling operator': 1,
  'Fuel servicing equipment operator': 1,
};

export const aircraftColors = {
  'F-16': '#5fb0e6',
  'F-35': '#7fc8f8',
  'C-130': '#e6c07a',
  'C-17': '#8fd19e',
  'KC-135R': '#c79ce6',
  'C-5': '#e8a0a0',
};
