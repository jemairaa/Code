import StepBox from './StepBox';
import { newId } from './format';
import { hasNoHydrant, hydrantEquipment, noneCanUse, whoCantUse } from './equipment';
import { defaultTimes, equipmentCatalog, timeFields, truckOnlyFields } from './reference';

function TimesBox({ category, times, onChange }) {
  if (!category || category === 'Fillstands') return null;
  const fields = timeFields.filter(([key]) => !truckOnlyFields.includes(key) || category === 'Fuel servicing vehicles');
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

export default function EquipmentStep({ airfield, equipment, onChange, aircraftNames, aircraftTypes }) {
  const usedCategories = equipment.map((group) => group.category);
  const noHydrant = hasNoHydrant(airfield);
  const noHydrantHere = (name) => noHydrant && hydrantEquipment.includes(name);
  const onlyHydrant = (category) => (equipmentCatalog[category] || []).every((name) => hydrantEquipment.includes(name));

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
  const isUnusable = (category, name) =>
    noHydrantHere(name) || noneCanUse(aircraftTypes, aircraftNames, category, name);

  const summaryGroups = equipment
    .map((group) => {
      const items = group.items
        .filter((item) => item.name && Number(item.units) > 0 && !isUnusable(group.category, item.name))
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
        Loaded from fuel_airfield_points for the selected airfield. Edit the values as needed. Each piece of equipment
        has its own times.
      </p>
      {noHydrant && (
        <p className="note warn-note">
          This airfield has no hydrant system (fuel dispensing method: {airfield.dispensing_method}). Hydrant pits,
          R-12s and hose carts are not available.
        </p>
      )}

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
                    <th>Max GPM per unit</th>
                    <th>Max GPM per connection</th>
                    <th>Capacity (gal)</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {group.items.map((item) => {
                    const cannot = item.name ? whoCantUse(aircraftTypes, aircraftNames, group.category, item.name) : [];
                    const unusableRow = item.name && isUnusable(group.category, item.name);
                    let note = '';
                    if (noHydrantHere(item.name)) note = 'Not available. This airfield has no hydrant system.';
                    else if (unusableRow) note = `Not compatible with ${cannot.join(', ')}. Excluded from the plan.`;
                    else if (cannot.length) note = `Not compatible with ${cannot.join(', ')}.`;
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
                              <option
                                key={choice}
                                disabled={choice !== item.name && (picked.includes(choice) || noHydrantHere(choice))}
                              >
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
    </StepBox>
  );
}
