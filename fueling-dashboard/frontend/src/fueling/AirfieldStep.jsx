import { useEffect, useState } from 'react';
import StepBox from './StepBox';
import { gallons } from './format';

function fuelOnHandText(airfield) {
  return airfield.fuel_on_hand === null
    ? 'no fuel on hand in the data'
    : `${gallons(airfield.fuel_on_hand)} gal on hand`;
}

export default function AirfieldStep({ airfields, icao, airfield, onChange }) {
  const [typed, setTyped] = useState('');

  useEffect(() => {
    if (airfield) setTyped(airfield.name);
  }, [airfield]);

  // The search box shows names; picking one sets the ICAO the data is matched on.
  function pick(name) {
    setTyped(name);
    const match = airfields.find((item) => item.name === name);
    onChange(match ? match.icao : '');
  }

  const summary = icao && airfield ? `${airfield.name} · ${fuelOnHandText(airfield)}` : 'No airfield selected';

  return (
    <StepBox title="1. Airfield" summary={summary}>
      <label className="field">
        <span>Airfield</span>
        <input
          list="airfield-list"
          placeholder="Search airfields..."
          value={typed}
          onChange={(e) => pick(e.target.value)}
        />
      </label>
      <datalist id="airfield-list">
        {airfields.map((item) => (
          <option key={item.icao} value={item.name} />
        ))}
      </datalist>
      {airfield ? (
        <p className="facts">
          <strong>{fuelOnHandText(airfield)}</strong> · Fuel <strong>{airfield.fuel_type}</strong> ·{' '}
          {airfield.fighter_rated ? 'fighter rated' : 'not fighter rated'} · dispersal{' '}
          <strong>{gallons(airfield.dispersal_gph)} gal/h</strong> · fuel dispensing method{' '}
          <strong>{airfield.dispensing_method || 'not in the data'}</strong>
        </p>
      ) : (
        <p className="facts">Select an airfield to view its fuel information.</p>
      )}
    </StepBox>
  );
}
