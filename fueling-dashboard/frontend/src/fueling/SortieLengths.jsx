// One box per aircraft and per sortie. A blank box uses the row's sortie length.
export default function SortieLengths({ row, firstNumber, onChange }) {
  const quantity = Number(row.quantity) || 0;
  const sorties = Number(row.sorties) || 0;
  const lengths = row.sortie_lengths || [];
  const valueAt = (aircraft, sortie) => (lengths[aircraft] && lengths[aircraft][sortie]) ?? '';

  function set(aircraft, sortie, value) {
    const next = [];
    for (let a = 0; a < quantity; a++) {
      next.push([]);
      for (let s = 0; s < sorties; s++) next[a].push(a === aircraft && s === sortie ? value : valueAt(a, s));
    }
    onChange(next);
  }

  const sortieNumbers = Array.from({ length: sorties }, (_, s) => s);
  return (
    <div className="sortie-lengths">
      <table>
        <thead>
          <tr>
            <th />
            {sortieNumbers.map((s) => (
              <th key={s}>Sortie {s + 1} (min)</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: quantity }, (_, a) => (
            <tr key={a}>
              <td>
                {row.name} #{firstNumber + a}
              </td>
              {sortieNumbers.map((s) => (
                <td key={s}>
                  <input
                    type="number"
                    min="0"
                    placeholder={String(row.sortie_minutes)}
                    value={valueAt(a, s)}
                    onChange={(e) => set(a, s, e.target.value)}
                  />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="note">
        Leave a box empty to use the row's sortie length. The last sortie of the day comes after the aircraft's last
        fueling, so it does not change the plan.
      </p>
    </div>
  );
}
