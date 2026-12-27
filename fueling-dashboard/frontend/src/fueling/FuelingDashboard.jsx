import { useEffect, useMemo, useState } from 'react';
import { fetchAircraftTypes, fetchAirfield, fetchAirfields, fetchPlan } from './api';
import { defaultTimes, equipmentCatalog, equipmentGroups, startingPeople } from './reference';
import { dataCategory } from './equipment';
import { newId } from './format';
import AirfieldStep from './AirfieldStep';
import AircraftStep from './AircraftStep';
import EquipmentStep from './EquipmentStep';
import PersonnelStep from './PersonnelStep';
import AnswerBox from './AnswerBox';
import MethodTabs from './MethodTabs';
import Timeline from './Timeline';
import MovingView from './MovingView';
import Tooltip from './Tooltip';
import './fueling.css';

const planOrder = Object.values(equipmentCatalog).flat();

const toNumber = (value) => (value === '' || value === null || value === undefined ? 0 : Number(value));

function equipmentFromData(rows) {
  return Object.entries(equipmentGroups)
    .map(([category, { names }]) => ({
      id: newId(),
      category,
      times: { ...defaultTimes[category] },
      items: rows
        .filter((row) => names.includes(row.name))
        .sort((a, b) => names.indexOf(a.name) - names.indexOf(b.name))
        .map((row) => ({
          id: newId(),
          name: row.name,
          units: row.units,
          // The airfield's count is the most the user can pick.
          max_units: row.units,
          // Blank in the data shows as an empty box, not 0.
          connections: row.connections ?? '',
          gpm: row.gpm ?? '',
          connection_gpm: row.connection_gpm ?? '',
          capacity: row.capacity ?? '',
        })),
    }))
    .filter((group) => group.items.length > 0);
}

function planRequest({ icao, aircraftRows, equipment, people, perEquipment, fuelingOrder }) {
  const times = (values) =>
    Object.fromEntries(
      Object.entries(values || {}).map(([key, value]) => [key, value === '' || value === null ? null : Number(value)]),
    );
  return {
    icao: icao || null,
    aircraft: aircraftRows.map((row) => ({
      name: row.name,
      quantity: toNumber(row.quantity),
      sorties: toNumber(row.sorties),
      sortie_minutes: toNumber(row.sortie_minutes),
      sortie_lengths: row.sortie_lengths
        ? row.sortie_lengths.map((lengths) => lengths.map((value) => (value === '' ? null : Number(value))))
        : null,
      cool_down: toNumber(row.cool_down),
      priority: row.priority === '' ? null : toNumber(row.priority),
    })),
    // Sent in the catalog's order (R-9, R-11, R-12), since the planner uses that order when it staffs equipment.
    equipment: equipment
      .flatMap((group) =>
        group.items
          .filter((item) => item.name)
          .map((item) => ({
            category: dataCategory(item.name),
            name: item.name,
            units: toNumber(item.units),
            connections: toNumber(item.connections),
            gpm: toNumber(item.gpm),
            connection_gpm: toNumber(item.connection_gpm),
            capacity: toNumber(item.capacity),
            times: item.name === 'Fillstand' ? {} : times(group.times),
          })),
      )
      .sort((a, b) => planOrder.indexOf(a.name) - planOrder.indexOf(b.name)),
    people,
    per_equipment: toNumber(perEquipment) || 1,
    fueling_order: fuelingOrder,
  };
}

export default function FuelingDashboard() {
  const [airfields, setAirfields] = useState([]);
  const [aircraftTypes, setAircraftTypes] = useState({});
  const [icao, setIcao] = useState('');
  const [airfield, setAirfield] = useState(null);
  const [aircraftRows, setAircraftRows] = useState([]);
  const [equipment, setEquipment] = useState([]);
  const [otherEquipment, setOtherEquipment] = useState([]);
  const [people, setPeople] = useState(startingPeople);
  const [perEquipment, setPerEquipment] = useState(3);
  const [fuelingOrder, setFuelingOrder] = useState('auto');
  const [results, setResults] = useState(null);
  const [selectedMethod, setSelectedMethod] = useState('trucks');
  // The clock of "How everything is moving". The timeline draws a line at it and can move it.
  const [clock, setClock] = useState(0);

  useEffect(() => {
    fetchAirfields().then(setAirfields);
    fetchAircraftTypes().then(setAircraftTypes);
  }, []);

  useEffect(() => {
    if (!icao) {
      setAirfield(null);
      setEquipment([]);
      setOtherEquipment([]);
      return;
    }
    fetchAirfield(icao).then((data) => {
      setAirfield(data.airfield);
      setEquipment(equipmentFromData(data.equipment));
      setOtherEquipment(data.equipment.filter((row) => !dataCategory(row.name) && row.units > 0));
    });
  }, [icao]);

  const request = useMemo(
    () => planRequest({ icao, aircraftRows, equipment, people, perEquipment, fuelingOrder }),
    [icao, aircraftRows, equipment, people, perEquipment, fuelingOrder],
  );

  // Wait until typing stops before asking the API.
  useEffect(() => {
    let current = true;
    const timer = setTimeout(() => {
      fetchPlan(request).then((data) => {
        if (current) setResults(data);
      });
    }, 300);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [request]);

  const result = results ? results[selectedMethod] : null;
  const totalLoads = request.aircraft.reduce((sum, row) => sum + row.quantity * row.sorties, 0);
  const airfieldName = airfield ? airfield.name : 'this airfield';
  const aircraftNames = [...new Set(aircraftRows.map((row) => row.name))];

  return (
    <div className="fueling-layout">
      <div className="inputs-column">
        <div className="inputs-title">Inputs</div>
        <AirfieldStep airfields={airfields} icao={icao} airfield={airfield} onChange={setIcao} />
        <AircraftStep
          rows={aircraftRows}
          onChange={setAircraftRows}
          aircraftTypes={aircraftTypes}
          airfield={airfield}
          equipment={equipment}
          fuelingOrder={fuelingOrder}
          onFuelingOrderChange={setFuelingOrder}
        />
        <EquipmentStep
          airfield={airfield}
          equipment={equipment}
          otherEquipment={otherEquipment}
          onChange={setEquipment}
          aircraftNames={aircraftNames}
          aircraftTypes={aircraftTypes}
        />
        <PersonnelStep
          people={people}
          onPeopleChange={setPeople}
          perEquipment={perEquipment}
          onPerEquipmentChange={setPerEquipment}
          equipment={equipment}
          aircraftNames={aircraftNames}
          aircraftTypes={aircraftTypes}
        />
      </div>

      <div className="main-column">
        <p className="question">
          Can {airfieldName} fuel {totalLoads} aircraft loads in 24 hours?
        </p>
        {result ? (
          <>
            <AnswerBox result={result} />
            <MethodTabs results={results} selected={selectedMethod} onSelect={setSelectedMethod} />
            <Timeline result={result} aircraftTypes={aircraftTypes} clock={clock} onClockChange={setClock} />
            <MovingView result={result} aircraftTypes={aircraftTypes} clock={clock} onClockChange={setClock} />
          </>
        ) : (
          <p className="note">Calculating the plan...</p>
        )}
      </div>
      <Tooltip />
    </div>
  );
}
