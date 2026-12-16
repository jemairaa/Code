import StepBox from './StepBox';
import { newId } from './format';
import { noneCanUse, whoCantUse } from './equipment';
import { defaultTimes, equipmentCatalog, timeFields, truckOnlyFields } from './reference';

function TimesBox({ category, times, onChange }) {
  if (!category || category === 'Fillstands') return null;
  const fields = timeFields.filter(([key]) => !truckOnlyFields.includes(key) || category === 'Truck / refueler');
  return (
    <div className="times">
      <span className="times-label">Times (min)</span>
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
  );
}

export default function EquipmentStep({ equipment, onChange, aircraftNames, aircraftTypes }) {
  const usedCategories = equipment.map((group) => group.category);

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
      connections: '',
      gpm: '',
      connection_gpm: '',
      capacity: '',
      times: { ...defaultTimes[group.category] },
    };
    updateGroup(group.id, () => ({ items: [...group.items, item] }));
  }

  // Equipment none of the selected aircraft can use is grayed out. If only some can't, they're named.
  const isUnusable = (category, name) => noneCanUse(aircraftTypes, aircraftNames, category, name);

  const summaryGroups = equipment
    .map((group) => {
      const items = group.items
        .filter((item) => item.name && Number(item.units) > 0 && !isUnusable(group.category, item.name))
        .map((item) => `${item.units} ${item.name}`);
      return items.length ? `${group.category}: ${items.join(', ')}` : null;
    })
    .filter(Boolean);
  const unusable = equipment.flatMap((group) =>
    group.items.filter((item) => item.name && isUnusable(group.category, item.name)).map((item) => item.name),
  );
  const summary = (
    <>
      {summaryGroups.join(' · ') || 'No equipment entered'}
      {unusable.length > 0 && (
        <>
          <br />
          <span className="bad">The selected aircraft can't use: {unusable.join(', ')}</span>
        </>
      )}
    </>
  );

  return (
    <StepBox title="3. Fuel equipment at airfield" summary={summary}>
      <p className="note">
        From fuel_airfield_points, matched on ICAO. Edit to match what you have. Each piece of equipment has its own
        times.
      </p>

      {equipment.map((group) => {
        const picked = group.items.map((item) => item.name);
        const choices = equipmentCatalog[group.category] || [];
        return (
          <div key={group.id} className="category-card">
            <div className="category-head">
              <select
                className="category-name"
                value={group.category}
                onChange={(e) => updateGroup(group.id, () => ({ category: e.target.value, items: [] }))}
              >
                <option value="">Choose category</option>
                {Object.keys(equipmentCatalog).map((category) => (
                  <option key={category} disabled={category !== group.category && usedCategories.includes(category)}>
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
                  <col style={{ width: 46 }} />
                  <col style={{ width: 78 }} />
                  <col style={{ width: 52 }} />
                  <col style={{ width: 68 }} />
                  <col style={{ width: 58 }} />
                  <col style={{ width: 32 }} />
                </colgroup>
                <thead>
                  <tr>
                    <th>Equipment</th>
                    <th>Units</th>
                    <th>Connections per unit</th>
                    <th>GPM per unit</th>
                    <th>GPM per connection</th>
                    <th>Capacity (gal)</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {group.items.map((item) => {
                    const cannot = item.name ? whoCantUse(aircraftTypes, aircraftNames, group.category, item.name) : [];
                    const unusableRow = item.name && isUnusable(group.category, item.name);
                    let note = '';
                    if (unusableRow) note = "The selected aircraft can't use this";
                    else if (cannot.length) note = `${cannot.join(', ')} can't use this`;
                    const field = (key) => (
                      <input
                        type="number"
                        min="0"
                        placeholder="—"
                        value={item[key]}
                        onChange={(e) => updateItem(group.id, item.id, () => ({ [key]: e.target.value }))}
                      />
                    );
                    return [
                      <tr key={item.id} className={unusableRow ? 'unusable' : ''}>
                        <td className="item-cell">
                          <select
                            value={item.name}
                            onChange={(e) => updateItem(group.id, item.id, () => ({ name: e.target.value }))}
                          >
                            <option value="">Choose equipment</option>
                            {choices.map((choice) => (
                              <option key={choice} disabled={choice !== item.name && picked.includes(choice)}>
                                {choice}
                              </option>
                            ))}
                          </select>
                          {note && <span className="use-note">{note}</span>}
                        </td>
                        <td>{field('units')}</td>
                        <td>{field('connections')}</td>
                        <td>{field('gpm')}</td>
                        <td>{field('connection_gpm')}</td>
                        <td>{field('capacity')}</td>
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
                      <tr key={`${item.id}-times`} className={unusableRow ? 'item-times unusable' : 'item-times'}>
                        <td colSpan={7}>
                          <TimesBox
                            category={group.category}
                            times={item.times}
                            onChange={(key, value) =>
                              updateItem(group.id, item.id, (old) => ({ times: { ...old.times, [key]: value } }))
                            }
                          />
                        </td>
                      </tr>,
                    ];
                  })}
                </tbody>
              </table>
            </div>
            <button
              type="button"
              className="add-equipment"
              disabled={choices.every((choice) => picked.includes(choice))}
              onClick={() => addItem(group)}
            >
              + Add equipment
            </button>
          </div>
        );
      })}

      <button
        type="button"
        disabled={Object.keys(equipmentCatalog).every((category) => usedCategories.includes(category))}
        onClick={() => onChange([...equipment, { id: newId(), category: '', items: [] }])}
      >
        + Add category
      </button>

      <details className="how">
        <summary>Flow rules from TO 00-25-172</summary>
        <ul className="caveats">
          <li>
            A hose cart (MH-2 series) may be equipped with a Y-adapter to refuel two aircraft at the same time (TO
            00-25-172, 1.2.19).
          </li>
          <li>
            Normally only one refueling truck at a time services an Air Force aircraft. R-11s may multiple-source refuel
            any aircraft with more than one single point refueling receptacle (TO 4.3, 4.3.1).
          </li>
          <li>
            First fill of new or recently repaired aircraft fuel tanks with foam (bladder tanks) uses a reduced flow
            rate; with a hydrant system, only one hydrant pump runs (TO 4.6).
          </li>
          <li>
            Maximum flow by nozzle/hose diameter for static safety; these limits don't apply to fuel with at least 50 CU
            of additive (TO 2.6).
          </li>
        </ul>
      </details>
    </StepBox>
  );
}
