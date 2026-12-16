async function getJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`${url} returned ${response.status}`);
  return response.json();
}

export function fetchAirfields() {
  return getJson('/api/fueling/airfields');
}

export function fetchAirfield(icao) {
  return getJson(`/api/fueling/airfields/${encodeURIComponent(icao)}`);
}

export function fetchAircraftTypes() {
  return getJson('/api/fueling/aircraft-types');
}

export function fetchPlan(body) {
  return getJson('/api/fueling/plan', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
}
