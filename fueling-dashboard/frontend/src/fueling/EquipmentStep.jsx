import StepBox from './StepBox';
import { newId } from './format';
import { hasNoHydrant, hydrantEquipment, hydrantPits, noneCanUse, whoCantUse } from './equipment';
import { defaultTimes, equipmentGroups, groundFuelEquipment, timeFields, truckOnlyFields } from './reference';

const columnNames = { units: 'Units', gpm: 'Max GPM per unit', capacity: 'Capacity (gal)' };

const number = (value) => Number(value) || 0;
const inUse = (item) => item.name && number(item.units) > 0;

function TimesBox({ category, times, onChange }) {
  const fields = timeFields.filter(([key]) => !truckOnlyFields.includes(key) || category === 'Truck / refueler');
  return (
    <details className="group-times">
      <summary>Times (min)</summary>
      <div className="times">
        {fields.map(([key, label]) => (
          <label key={key} className="time-field">
            {label}
            <input
              type="number"
              min="0"
              placeholder={key === 'drive_back' ? 'Same' : '—'}
              value={times[key] ?? ''}
              onChange={(e) => onChange(key, e.target.value)}
            />
          </label>
        ))}
      </div>
    </details>
  );
}

function hydrantNote(items) {
  const pit = items.find((item) => hydrantPits.includes(item.name) && inUse(item) && number(item.gpm) > 0);
  const feeders = items.filter((item) => !hydrantPits.includes(item.name) && inUse(item) && number(item.gpm) > 0);
  if (!pit || feeders.length === 0) return '';
  const fastest = feeders.reduce((best, item) => (number(item.gpm) > number(best.gpm) ? item : best));
  const limit = Math.min(number(pit.gpm), number(fastest.gpm));
  const setBy = limit === number(pit.gpm) ? 'the hydrant pit' : `the ${fastest.name}`;
  return `Up to ${limit.toLocaleString()} GPM per aircraft, set by ${setBy}.`;
}

function truckNote(items) {
  const fillstand = items.find((item) => item.name === 'Fillstand' && inUse(item) && number(item.gpm) > 0);
  const refills = fillstand
    ? items
        .filter((item) => item.name !== 'Fillstand' && inUse(item) && number(item.capacity) > 0)
        .map((item) => `${item.name} about ${Math.ceil(number(item.capacity) / number(fillstand.gpm))} min`)
    : [];
  const refillText = refills.length ? ` Refill time: ${refills.join(', ')}.` : '';
  return `Each truck fuels aircraft until its tank is empty, then refills at a fillstand.${refillText}`;
}

function forceNote(items) {
  const parts = 'All four parts are needed, and FORCE pumps at the lowest GPM of the four.';
  if (items.some(inUse)) return parts;
  return `No FORCE data for this airfield. Enter units and GPM to include it. ${parts}`;
}

const groupNotes = { Hydrant: hydrantNote, 'Truck / refueler': truckNote, FORCE: forceNote };

export default function EquipmentStep({ airfield, equipment, otherEquipment, onChange, aircraftNames, aircraftTypes }) {
  const usedCategories = equipment.map((group) => group.category);
  const named = (rows) => rows.map((row) => `${row.units} ${row.name}`);
  const groundFuel = named(otherEquipment.filter((row) => groundFuelEquipment.includes(row.name)));
  const notInPlan = named(otherEquipment.filter((row) => !groundFuelEquipment.includes(row.name)));
  const noHydrant = hasNoHydrant(airfield);
  const noHydrantHere = (name) => noHydrant && hydrantEquipment.includes(name);
  const onlyHydrant = (category) => equipmentGroups[category].names.every((name) => hydrantEquipment.includes(name));

  function updateGroup(groupId, change) {
    onChange(equipment.map((group) => (group.id === groupId ? { ...group, ...change(group) } : group)));
  }

  function updateItem(groupId, itemId, change) {
    updateGroup(groupId, (group) => ({
      items: group.items.map((item) => (item.id === itemId ? { ...item, ...change(item) } : item)),
    }));
  }

  function addItem(group) {
    const item = {
      id: newId(),
      name: '',
      units: 0,
      max_units: null,
      connections: '',
      gpm: '',
      connection_gpm: '',
      capacity: '',
    };
    updateGroup(group.id, () => ({ items: [...group.items, item] }));
  }

  // Units can go down from what the airfield has, but not up.
  function setUnits(groupId, item, value) {
    const units = item.max_units !== null && value !== '' && Number(value) > item.max_units ? item.max_units : value;
    updateItem(groupId, item.id, () => ({ units }));
  }

  // Equipment none of the selected aircraft can use is grayed out. If only some can't, they're named.
  const isUnusable = (category, name) =>
    noHydrantHere(name) || noneCanUse(aircraftTypes, aircraftNames, category, name);

  const summaryGroups = equipment
    .map((group) => {
      const items = group.items
        .filter((item) => inUse(item) && !isUnusable(group.category, item.name))
        .map((item) => `${item.units} ${item.name}`);
      return items.length ? `${group.category}: ${items.join(', ')}` : null;
    })
    .filter(Boolean);
  const listed = equipment.flatMap((group) =>
    group.items.filter((item) => item.name).map((item) => [group.category, item]),
  );
  const unusable = listed
    .filter(([category, item]) => !noHydrantHere(item.name) && isUnusable(category, item.name))
    .map(([, item]) => item.name);
  const lockedOut = listed.filter(([, item]) => noHydrantHere(item.name)).map(([, item]) => item.name);
  const summary = (
    <>
      {summaryGroups.join(' · ') || 'No equipment entered'}
      {unusable.length > 0 && (
        <>
          <br />
          <span className="bad">Not compatible with the selected aircraft: {unusable.join(', ')}</span>
        </>
      )}
      {lockedOut.length > 0 && (
        <>
          <br />
          <span className="bad">Not available at this airfield (no hydrant system): {lockedOut.join(', ')}</span>
        </>
      )}
    </>
  );

  return (
    <StepBox title="3. Fuel equipment at airfield" summary={summary}>
      <p className="note">
        Loaded from fuel_airfield_points for the selected airfield. Units can be lowered, but not above what the
        airfield has. Each category has one set of times.
      </p>
      {noHydrant && (
        <p className="note warn-note">
          This airfield has no hydrant system (fuel dispensing method: {airfield.dispensing_method}). Hydrant pits,
          R-12s and hose carts are not available.
        </p>
      )}

      {equipment.map((group) => {
        const picked = group.items.map((item) => item.name);
        const { names: choices = [], columns = [] } = equipmentGroups[group.category] || {};
        const note = group.category ? groupNotes[group.category](group.items) : '';
        return (
          <div key={group.id} className="category-card">
            <div className="category-head">
              <select
                className="category-name"
                value={group.category}
                onChange={(e) =>
                  updateGroup(group.id, () => ({
                    category: e.target.value,
                    items: [],
                    times: { ...defaultTimes[e.target.value] },
                  }))
                }
              >
                <option value="">Choose category</option>
                {Object.keys(equipmentGroups).map((category) => (
                  <option
                    key={category}
                    disabled={
                      category !== group.category &&
                      (usedCategories.includes(category) || (noHydrant && onlyHydrant(category)))
                    }
                  >
                    {category}
                  </option>
                ))}
              </select>
              <button type="button" onClick={() => onChange(equipment.filter((other) => other.id !== group.id))}>
                Remove category
              </button>
            </div>
            <div className="scroll-x">
              <table className="equipment-table">
                <colgroup>
                  <col />
                  {columns.map((key) => (
                    <col key={key} style={{ width: 76 }} />
                  ))}
                  <col style={{ width: 32 }} />
                </colgroup>
                <thead>
                  <tr>
                    <th>Equipment</th>
                    {columns.map((key) => (
                      <th key={key}>{columnNames[key]}</th>
                    ))}
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {group.items.map((item) => {
                    const cannot = item.name ? whoCantUse(aircraftTypes, aircraftNames, group.category, item.name) : [];
                    const unusableRow = item.name && isUnusable(group.category, item.name);
                    let useNote = '';
                    if (noHydrantHere(item.name)) useNote = 'Not available. This airfield has no hydrant system.';
                    else if (unusableRow) useNote = `Not compatible with ${cannot.join(', ')}. Excluded from the plan.`;
                    else if (cannot.length) useNote = `Not compatible with ${cannot.join(', ')}.`;
                    const field = (key) => {
                      if (key === 'capacity' && item.name === 'Fillstand') return <span className="not-used">n/a</span>;
                      if (key === 'units') {
                        return (
                          <>
                            <input
                              type="number"
                              min="0"
                              max={item.max_units ?? undefined}
                              value={item.units}
                              onChange={(e) => setUnits(group.id, item, e.target.value)}
                            />
                            {item.max_units !== null && <span className="max-units">max {item.max_units}</span>}
                          </>
                        );
                      }
                      return (
                        <input
                          type="number"
                          min="0"
                          placeholder="—"
                          value={item[key]}
                          onChange={(e) => updateItem(group.id, item.id, () => ({ [key]: e.target.value }))}
                        />
                      );
                    };
                    return [
                      item.name === 'Fillstand' && (
                        <tr key={`${item.id}-label`} className="refill-label">
                          <td colSpan={columns.length + 2}>Where trucks refill</td>
                        </tr>
                      ),
                      <tr key={item.id} className={unusableRow ? 'unusable' : ''}>
                        <td className="item-cell">
                          <select
                            value={item.name}
                            onChange={(e) => updateItem(group.id, item.id, () => ({ name: e.target.value }))}
                          >
                            <option value="">Choose equipment</option>
                            {choices.map((choice) => (
                              <option
                                key={choice}
                                disabled={choice !== item.name && (picked.includes(choice) || noHydrantHere(choice))}
                              >
                                {choice}
                              </option>
                            ))}
                          </select>
                          {useNote && <span className="use-note">{useNote}</span>}
                        </td>
                        {columns.map((key) => (
                          <td key={key}>{field(key)}</td>
                        ))}
                        <td>
                          <button
                            type="button"
                            className="remove-x"
                            title="Remove equipment"
                            onClick={() =>
                              updateGroup(group.id, () => ({
                                items: group.items.filter((other) => other.id !== item.id),
                              }))
                            }
                          >
                            ✕
                          </button>
                        </td>
                      </tr>,
                    ];
                  })}
                </tbody>
              </table>
            </div>
            {note && <p className="note group-note">{note}</p>}
            {group.category && (
              <TimesBox
                category={group.category}
                times={group.times}
                onChange={(key, value) => updateGroup(group.id, (old) => ({ times: { ...old.times, [key]: value } }))}
              />
            )}
            <button
              type="button"
              className="add-equipment"
              disabled={!group.category || choices.every((choice) => picked.includes(choice))}
              onClick={() => addItem(group)}
            >
              + Add equipment
            </button>
          </div>
        );
      })}

      <button
        type="button"
        disabled={Object.keys(equipmentGroups).every((category) => usedCategories.includes(category))}
        onClick={() => onChange([...equipment, { id: newId(), category: '', times: {}, items: [] }])}
      >
        + Add category
      </button>

      {groundFuel.length > 0 && (
        <p className="note">Ground fuel only, not used for aircraft: {groundFuel.join(', ')}</p>
      )}
      {notInPlan.length > 0 && (
        <p className="note">At this airfield but not used by the plan yet: {notInPlan.join(', ')}</p>
      )}
    </StepBox>
  );
}
