import { useState } from 'react';
import StepBox from './StepBox';
import { enteredEquipment, noneCanUse } from './equipment';
import { allPositions, positionsForEquipment } from './reference';

// "A", "A and B", "A, B and C"
function listInWords(names) {
  return names.length < 2 ? names.join('') : `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;
}

export default function PersonnelStep({
  people,
  onPeopleChange,
  perEquipment,
  onPerEquipmentChange,
  equipment,
  aircraftNames,
  aircraftTypes,
}) {
  const [added, setAdded] = useState([]);

  const inUse = enteredEquipment(equipment)
    .filter((row) => !noneCanUse(aircraftTypes, aircraftNames, row.category, row.name))
    .map((row) => row.name);

  const usedBy = {};
  inUse.forEach((name) => {
    (positionsForEquipment[name] || []).forEach((position) => {
      usedBy[position] = usedBy[position] || [];
      if (!usedBy[position].includes(name)) usedBy[position].push(name);
    });
  });
  const shown = [
    ...new Set([...Object.keys(usedBy), ...added, ...Object.keys(people).filter((name) => people[name] > 0)]),
  ];
  const noRoles = [...new Set(inUse.filter((name) => !positionsForEquipment[name]))];
  const others = allPositions.filter((name) => !shown.includes(name)).sort((a, b) => a.localeCompare(b));

  function setCount(name, value) {
    onPeopleChange({ ...people, [name]: Number(value) || 0 });
  }

  function remove(name) {
    setAdded(added.filter((other) => other !== name));
    const rest = { ...people };
    delete rest[name];
    onPeopleChange(rest);
  }

  const total = Object.values(people).reduce((sum, count) => sum + count, 0);
  const summary = `${total} people · ${perEquipment} per piece of equipment`;

  return (
    <StepBox title="4. Personnel" summary={summary}>
      <label className="inline-field">
        People per piece of equipment
        <input type="number" min="1" value={perEquipment} onChange={(e) => onPerEquipmentChange(e.target.value)} />
      </label>
      <p className="note">
        Positions named for the selected equipment, as TO 00-25-172, CL-4 and CL-5 name them. Enter how many of each are
        available.
      </p>

      {shown.map((name) => {
        let forText = 'Not named for the selected equipment';
        if (usedBy[name]) forText = `For ${usedBy[name].join(', ')}`;
        else if (added.includes(name)) forText = 'Added';
        return (
          <div key={name} className="position">
            <span>
              {name}
              <small>{forText}</small>
            </span>
            <input type="number" min="0" value={people[name] || 0} onChange={(e) => setCount(name, e.target.value)} />
            {usedBy[name] ? (
              <span />
            ) : (
              <button type="button" className="remove-x" title="Remove position" onClick={() => remove(name)}>
                ✕
              </button>
            )}
          </div>
        );
      })}

      {noRoles.length > 0 && (
        <p className="note">CL-4 and CL-5 do not list personnel for the {listInWords(noRoles)}.</p>
      )}

      <select
        className="add-position"
        value=""
        onChange={(e) => e.target.value && setAdded([...added, e.target.value])}
      >
        <option value="">+ Add position</option>
        {others.map((name) => (
          <option key={name}>{name}</option>
        ))}
      </select>
    </StepBox>
  );
}
