import { useState } from 'react';
import StepBox from './StepBox';
import SortieLengths from './SortieLengths';
import { gallons, newId } from './format';
import { fuelInTrucks, fuelingEquipmentNames } from './equipment';

const number = (value) => Number(value) || 0;

export default function AircraftStep({
  rows,
  onChange,
  aircraftTypes,
  airfield,
  equipment,
  fuelingOrder,
  onFuelingOrderChange,
}) {
  const inUse = fuelingEquipmentNames(equipment);
  const onHand = airfield && airfield.fuel_on_hand !== null ? airfield.fuel_on_hand : 0;
  const inTrucks = fuelInTrucks(equipment);
  const available = onHand + inTrucks;

  const [openGrids, setOpenGrids] = useState([]);

  function update(id, field, value) {
    onChange(rows.map((row) => (row.id === id ? { ...row, [field]: value } : row)));
  }

  // The row's sortie length sets every aircraft and sortie at once.
  function updateAllSorties(id, value) {
    onChange(rows.map((row) => (row.id === id ? { ...row, sortie_minutes: value, sortie_lengths: null } : row)));
  }

  function toggleGrid(id) {
    setOpenGrids(openGrids.includes(id) ? openGrids.filter((other) => other !== id) : [...openGrids, id]);
  }

  // Tail numbers keep counting across rows of the same type, as the planner numbers them.
  const firstNumbers = [];
  const countSoFar = {};
  rows.forEach((row) => {
    firstNumbers.push((countSoFar[row.name] || 0) + 1);
    countSoFar[row.name] = (countSoFar[row.name] || 0) + number(row.quantity);
  });

  function addRow() {
    const name = 'F-16' in aircraftTypes ? 'F-16' : Object.keys(aircraftTypes)[0];
    onChange([
      ...rows,
      { id: newId(), name, quantity: 1, sorties: 1, sortie_minutes: 60, cool_down: 20, priority: '' },
    ]);
  }

  let totalQuantity = 0;
  let totalLoads = 0;
  let totalFuel = 0;
  const mismatched = [];
  const incompatible = [];
  const shown = rows.map((row) => {
    const info = aircraftTypes[row.name] || {};
    const loads = number(row.quantity) * number(row.sorties);
    const fuel = loads * (info.fuel_load || 0);
    totalQuantity += number(row.quantity);
    totalLoads += loads;
    totalFuel += fuel;
    // Aircraft with no fuel type in the data aren't compared with the airfield's fuel.
    const mismatch = Boolean(airfield) && Boolean(info.fuel_type) && info.fuel_type !== airfield.fuel_type;
    if (mismatch) mismatched.push(row.name);
    const blocked = info.not_compatible || {};
    const usable = inUse.filter((item) => !(item in blocked));
    const notUsable = inUse.filter((item) => item in blocked);
    if (notUsable.length) incompatible.push(`${row.name} is not compatible with ${notUsable.join(', ')}`);
    return { row, info, loads, fuel, mismatch, usable, notUsable, blocked };
  });

  const source = `${gallons(onHand)} gal on hand and ${gallons(inTrucks)} gal in the trucks`;
  const fuelShort = totalFuel > available;
  const fuelCheck = fuelShort
    ? `The loads require ${gallons(totalFuel)} gal, but only ${gallons(available)} gal is available (${source})`
    : `The loads require ${gallons(totalFuel)} gal of the ${gallons(available)} gal available (${source})`;

  const counts = rows.map((row) => `${row.quantity} ${row.name}`).join(', ') || 'No aircraft entered';
  const summary = (
    <>
      {counts} · {totalLoads} loads · {gallons(totalFuel)} gal
      {mismatched.length > 0 && (
        <>
          <br />
          <span className="bad">The fuel type for {mismatched.join(', ')} does not match the airfield's fuel</span>
        </>
      )}
      {fuelShort && (
        <>
          <br />
          <span className="bad">{fuelCheck}</span>
        </>
      )}
      {incompatible.length > 0 && (
        <>
          <br />
          <span className="bad">{incompatible.join('; ')}</span>
        </>
      )}
    </>
  );

  return (
    <StepBox title="2. Aircraft" summary={summary}>
      <div className="scroll-x">
        <table className="aircraft-table">
          <colgroup>
            <col />
            <col style={{ width: 48 }} />
            <col style={{ width: 48 }} />
            <col style={{ width: 52 }} />
            <col style={{ width: 48 }} />
            <col style={{ width: 40 }} />
            <col style={{ width: 56 }} />
            <col style={{ width: 60 }} />
            <col style={{ width: 30 }} />
          </colgroup>
          <thead>
            <tr>
              <th>Aircraft</th>
              <th>Quantity</th>
              <th>Sorties per day</th>
              <th>Sortie length (min)</th>
              <th>Cool down (min)</th>
              <th className="number">Loads per day</th>
              <th className="number">Fuel per load (gal)</th>
              <th className="number">Fuel per day (gal)</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {shown.map(({ row, info, loads, fuel, mismatch, usable, notUsable, blocked }, index) => [
              <tr key={row.id} className="aircraft-row">
                <td>
                  <select value={row.name} onChange={(e) => update(row.id, 'name', e.target.value)}>
                    {Object.keys(aircraftTypes).map((name) => (
                      <option key={name}>{name}</option>
                    ))}
                  </select>
                </td>
                <td>
                  <input
                    type="number"
                    min="0"
                    value={row.quantity}
                    onChange={(e) => update(row.id, 'quantity', e.target.value)}
                  />
                </td>
                <td>
                  <input
                    type="number"
                    min="0"
                    value={row.sorties}
                    onChange={(e) => update(row.id, 'sorties', e.target.value)}
                  />
                </td>
                <td>
                  <input
                    type="number"
                    min="0"
                    value={row.sortie_minutes}
                    onChange={(e) => updateAllSorties(row.id, e.target.value)}
                  />
                </td>
                <td>
                  <input
                    type="number"
                    min="0"
                    value={row.cool_down}
                    onChange={(e) => update(row.id, 'cool_down', e.target.value)}
                  />
                </td>
                <td className="number">{loads}</td>
                <td className="number">{gallons(info.fuel_load)}</td>
                <td className="number">{gallons(fuel)}</td>
                <td>
                  <button
                    type="button"
                    className="remove-x"
                    title="Remove aircraft"
                    onClick={() => onChange(rows.filter((other) => other.id !== row.id))}
                  >
                    ✕
                  </button>
                </td>
              </tr>,
              <tr key={`${row.id}-info`} className="aircraft-info">
                <td colSpan={9}>
                  <div className="details">
                    {info.aircraft_type} ·{' '}
                    {info.fuel_type && (
                      <>
                        <span
                          className={mismatch ? 'mismatch' : ''}
                          title={mismatch ? `Airfield has ${airfield.fuel_type}` : ''}
                        >
                          {info.fuel_type}
                        </span>{' '}
                        ·{' '}
                      </>
                    )}
                    {info.points} pt × {info.gpm_per_point} GPM
                  </div>
                  <div className="can-use">
                    <span>
                      <span className="can-use-label">Can refuel with</span> {usable.join(', ') || '—'}
                    </span>
                    <span>
                      <span className="can-use-label">Not compatible</span>{' '}
                      {notUsable.length ? (
                        <span className="bad" title={notUsable.map((item) => blocked[item]).join('; ')}>
                          {notUsable.join(', ')}
                        </span>
                      ) : (
                        '—'
                      )}
                    </span>
                  </div>
                  {fuelingOrder === 'manual' && (
                    <label className="priority-field">
                      Priority{' '}
                      <input
                        type="number"
                        min="1"
                        placeholder="—"
                        value={row.priority}
                        onChange={(e) => update(row.id, 'priority', e.target.value)}
                      />
                    </label>
                  )}
                  <div className="sortie-line">
                    Sortie lengths:{' '}
                    {(row.sortie_lengths || []).flat().some((value) => value !== '' && value !== null)
                      ? 'set per aircraft'
                      : `${row.sortie_minutes || 0} min for every sortie`}{' '}
                    <button type="button" className="link-button" onClick={() => toggleGrid(row.id)}>
                      {openGrids.includes(row.id) ? 'Hide' : 'Set each aircraft and sortie'}
                    </button>
                  </div>
                  {openGrids.includes(row.id) && (
                    <SortieLengths
                      row={row}
                      firstNumber={firstNumbers[index]}
                      onChange={(lengths) => update(row.id, 'sortie_lengths', lengths)}
                    />
                  )}
                </td>
              </tr>,
            ])}
          </tbody>
          <tfoot>
            <tr className="total">
              <td>Total</td>
              <td>{totalQuantity}</td>
              <td />
              <td />
              <td />
              <td className="number">{totalLoads}</td>
              <td />
              <td className="number">{gallons(totalFuel)}</td>
              <td />
            </tr>
          </tfoot>
        </table>
      </div>
      <div className="table-footer">
        <button type="button" onClick={addRow}>
          + Add aircraft
        </button>
        <span className={fuelShort ? 'fuel-check short' : 'fuel-check'}>{fuelCheck}</span>
      </div>

      <label className="inline-field">
        Fueling order
        <select value={fuelingOrder} onChange={(e) => onFuelingOrderChange(e.target.value)}>
          <option value="auto">Automatic (best plan)</option>
          <option value="manual">By priority</option>
        </select>
      </label>
      <p className="note">
        {fuelingOrder === 'manual'
          ? 'Lower numbers are fueled first. Aircraft with no number go last. Crews and equipment are still picked automatically.'
          : 'The plan that fuels the most loads is selected. Ties go to the fewest truck refills, then the fewest ' +
            'hose hookups, then the earliest finish.'}
      </p>
      <details className="how">
        <summary>How loads and time per aircraft are calculated</summary>
        <p>
          Loads per day = quantity × sorties per day. Each load is one full fill of the aircraft. Fuel per day = loads
          per day × fuel per load. The totals give N (all loads) and the fuel needed.
        </p>
        <p>
          Time per aircraft = position the equipment + bond + hookup + pumping (fuel per load ÷ GPM) + unhooking + stow.
          Movement to the next aircraft is shown but has no time assigned. Between loads the aircraft flies its sortie,
          lands and cools down; the equipment is free during that time.
        </p>
        <p>Can refuel with and not compatible are based on the equipment in section 3.</p>
      </details>
    </StepBox>
  );
}
