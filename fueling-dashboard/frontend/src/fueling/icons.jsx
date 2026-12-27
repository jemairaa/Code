// Filled icons drawn on a 24 x 24 grid, so the page needs no outside files.
const plane = 'M11 1.5h2l.5 7.5 8.5 5v2.2l-8.5-2.5-.4 5 2.9 2v1.8l-4-.9-4 .9v-1.8l2.9-2-.4-5-8.5 2.5V14l8.5-5Z';

const paths = {
  person: 'M12 2a4 4 0 1 0 0 8a4 4 0 1 0 0-8ZM4 22v-3a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v3Z',
  fighter:
    'M12 1L13.6 7.5L21.5 18.5V19.5L13.6 18.2V20.8L16.2 22.5V23.5H7.8V22.5L10.4 20.8V18.2L2.5 19.5V18.5L10.4 7.5Z',
  airlift:
    'M11 1.5h2l.6 6h9.4V10l-9.4 1-.4 7.5h3.8V21l-4.5-.5h-1L7 21v-2.5h3.8l-.4-7.5L1 10V7.5h9.4Z' +
    'M4 10.5h1.6v2H4ZM7.5 10.5h1.6v2H7.5ZM14.9 10.5h1.6v2h-1.6ZM18.4 10.5h1.6v2h-1.6Z',
  tanker: plane + 'M11.2 20.5h1.6l1.8 3.5h-1.8l-.8-1.8-.8 1.8H9.4Z',
  aircraft: plane,
  tankTruck:
    'M1.5 8.5H14A2.5 2.5 0 0 1 16.5 11v4.5h-15ZM17.5 10h3l2 3.2v3.3h-5ZM1.5 16h21v2h-21Z' +
    'M3.5 19.5a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM15.5 19.5a2 2 0 1 0 4 0a2 2 0 1 0-4 0Z',
  hydrantTruck:
    'M4 10a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0-7 0ZM11 12.5h4V14h-4ZM1.5 14h15.5v2H1.5ZM17.5 10h3l2 3.2v3.3h-5Z' +
    'M1.5 16h21v2h-21ZM3.5 19.5a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM15.5 19.5a2 2 0 1 0 4 0a2 2 0 1 0-4 0Z',
  hoseCart:
    'M6 7.5a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0-7 0ZM3 11h13v5H3ZM16 12.5h5V14h-5ZM20 10h1.5v4H20Z' +
    'M4 18a2 2 0 1 0 4 0a2 2 0 1 0-4 0ZM11 18a2 2 0 1 0 4 0a2 2 0 1 0-4 0Z',
  forceKit: 'M1.5 14c0-3 2.5-4.5 8-4.5s8 1.5 8 4.5-2.5 4.5-8 4.5-8-1.5-8-4.5ZM18 8h4.5v7H18ZM16.5 11H18v1.5h-1.5Z',
  fillstand: 'M4 2h4v18H4ZM8 4h10v2.5H8ZM15.5 6.5H18v5h-2.5ZM15 11.5h3.5l-1 2H16ZM2 20h8v2.5H2Z',
  flying: plane,
  coolDown: 'M10 4a2 2 0 0 1 4 0v9.7a4.5 4.5 0 1 1-4 0Z',
  position:
    'M12 1.5L15.5 5H13v5.5h5.5V8l3.5 3.5-3.5 3.5v-2.5H13V18h2.5L12 21.5 8.5 18H11v-5.5H5.5V15L2 11.5 5.5 8v2.5H11V5H8.5Z',
  bond: 'M13.5 1.5L4.5 13.5h6l-1.5 9 9-12h-6Z',
  hookup: 'M8 2h2v5h4V2h2v5h2.5v4.5A6.5 6.5 0 0 1 13 17.9V22h-2v-4.1a6.5 6.5 0 0 1-5.5-6.4V7H8Z',
  unhooking: 'M8 2h2v4h4V2h2v4h2.5v3h-13V6H8ZM5.5 12h13v.5a6.5 6.5 0 0 1-5.5 6.4V22h-2v-3.1a6.5 6.5 0 0 1-5.5-6.4Z',
  pumping: 'M12 2c4.5 5.5 7.5 9.5 7.5 13.5a7.5 7.5 0 0 1-15 0C4.5 11.5 7.5 7.5 12 2Z',
  stow: 'M3 13h18v8.5H3ZM10.5 2h3v5.5h3L12 12 7.5 7.5h3Z',
  drive: 'M2 9.5h12V5l8 7-8 7v-4.5H2Z',
  fill: 'M4 3h10v18.5H4ZM14 8h3v9.5a1.5 1.5 0 0 0 3 0V8.5L18.5 7l1-1 2 2v9.5a3 3 0 0 1-6 0V9.5H14Z',
  wait: 'M5.5 2h13v2.5L14 12l4.5 7.5V22h-13v-2.5L10 12 5.5 4.5Z',
};

export const iconNames = {
  person: 'Person',
  fighter: 'Fighter',
  airlift: 'Airlift',
  tanker: 'Tanker',
  aircraft: 'Aircraft',
  tankTruck: 'Tank truck (R-9, R-11)',
  hydrantTruck: 'Hydrant Servicing Vehicle (R-12)',
  hoseCart: 'Hose Cart (MH-2 Series)',
  forceKit: 'FORCE',
  fillstand: 'Fillstand',
  flying: 'Flying the sortie',
  coolDown: 'Cool down',
  position: 'Position the equipment',
  bond: 'Bond',
  hookup: 'Hookup',
  pumping: 'Pumping',
  unhooking: 'Unhooking',
  stow: 'Stow',
  drive: 'Driving to or from the fillstand',
  fill: 'Filling at the fillstand',
  wait: 'Waiting',
};

// Works inside an SVG (give x and y) or in normal text.
export default function Icon({ name, size = 16, x, y, color = 'currentColor' }) {
  return (
    <svg className="icon" x={x} y={y} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <path d={paths[name]} fill={color} />
    </svg>
  );
}

export function aircraftIcon(aircraftType) {
  const byType = { Fighter: 'fighter', Airlift: 'airlift', Tanker: 'tanker' };
  return byType[aircraftType] || 'aircraft';
}

export function equipmentIcon(name) {
  if (name === 'R-12') return 'hydrantTruck';
  if (name.includes('MH-2')) return 'hoseCart';
  if (name.startsWith('FORCE')) return 'forceKit';
  return 'tankTruck';
}

// Step names come from the planner: "Hookup", "Pumping 1,100 gal", "Drive to the fillstand", ...
export function stepIcon(stepName) {
  if (!stepName) return 'wait';
  const starts = [
    ['Cool down', 'coolDown'],
    ['Position', 'position'],
    ['Bond', 'bond'],
    ['Hookup', 'hookup'],
    ['Pumping', 'pumping'],
    ['Unhooking', 'unhooking'],
    ['Stow', 'stow'],
    ['Drive', 'drive'],
    ['Fill', 'fill'],
    ['Flying', 'flying'],
  ];
  const found = starts.find(([start]) => stepName.startsWith(start));
  return found ? found[1] : 'wait';
}

// One line naming every icon in use.
export function IconKey({ names }) {
  return (
    <div className="icon-key">
      {names.map((name) => (
        <span key={name}>
          <Icon name={name} />
          {iconNames[name]}
        </span>
      ))}
    </div>
  );
}
