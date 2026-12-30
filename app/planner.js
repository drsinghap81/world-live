// The trip planner on the Shops tab. Everything is worked out on this phone. Only the place names (Open-Meteo) and
// the start and end points (OSRM) leave it, to find a place that is not listed and to measure the road.
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const LEVELS = {Saver: 0.4, Middle: 1, Comfort: 2.7};  // budgetyourtrip.com's own ratio between its three levels
const money = n => '$' + Math.round(n).toLocaleString('en-AU');
const hours = h => { const m = Math.round(h * 12) * 5; return `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}`; };
const el = (tag, text, ...kids) => { const e = document.createElement(tag); if (text) e.textContent = text; e.append(...kids.filter(Boolean)); return e; };
const link = (text, url) => Object.assign(el('a', text), {href: url, target: '_blank', rel: 'noopener'});
const line = (a, b, note) => el('tr', '', el('td', a), el('td', '', el('b', b), note && el('br'), note && el('small', note)));
const flat = (a, b) => Math.hypot((a.lon - b.lon) * Math.cos((a.lat + b.lat) / 2 * Math.PI / 180), a.lat - b.lat) * 111.2;
export function sky(a, b) {
  const r = Math.PI / 180, h = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(h));
}
const island = p => p.lat < -39.2 && p.lon > 143 && p.lon < 149;  // Tasmania: no road

// Towns close to the road, about every two hours; where a day would pass ten hours, the stop is for the night.
export function pitstops(road, stops, h) {
  const path = road.path, run = [0];
  for (let i = 1; i < path.length; i++) run.push(run[i - 1] + flat(path[i - 1], path[i]));
  const total = run[run.length - 1], seen = [];
  for (const [name, lat, lon, why] of stops) {
    let best = 1e9, at = 0;
    for (let i = 1; i < path.length; i++) {
      const a = path[i - 1], b = path[i], k = Math.cos(lat * Math.PI / 180), dx = (b.lon - a.lon) * k, dy = b.lat - a.lat, len = dx * dx + dy * dy;
      const t = len ? Math.max(0, Math.min(1, ((lon - a.lon) * k * dx + (lat - a.lat) * dy) / len)) : 0;
      const d = Math.hypot((a.lon - lon) * k + t * dx, a.lat - lat + t * dy) * 111.2;
      if (d < best) best = d, at = run[i - 1] + t * (run[i] - run[i - 1]);
    }
    if (best < 12) seen.push({name, why, hour: at / total * h, lat, lon});
  }
  const out = [], days = Math.ceil(h / 10), breaks = Math.max(0, Math.ceil(h / 2) - 1);
  for (let i = 1; i <= breaks; i++) {
    const want = i * h / (breaks + 1), last = out.length ? out[out.length - 1].hour : 0;
    const pick = seen.filter(s => s.hour > last + 0.8 && s.hour < h - 0.6 && Math.abs(s.hour - want) < 1.1).sort((a, b) => Math.abs(a.hour - want) - Math.abs(b.hour - want))[0];
    if (pick) out.push({...pick});
  }
  for (let d = 1; d < days; d++) {
    const want = d * h / days, s = out.slice().sort((a, b) => Math.abs(a.hour - want) - Math.abs(b.hour - want))[0];
    if (s) s.night = true;
  }
  return out;
}

// The whole budget for one way of going. Every amount is Australian dollars.
export function budget(t, c) {
  const people = t.adults + t.kids, rooms = Math.max(Math.ceil(t.adults / 2), Math.ceil(people / 4)), share = t.adults + t.kids / 2;
  const x = {rooms, travel: 0, road: 0, stay: rooms * c.room * t.nights, food: share * c.food * (t.nights + 1), local: share * c.local * (t.nights + 1)};
  if (t.mode === 'drive') {
    x.travel = 2 * t.km * t.litres / 100 * t.petrol;
    x.road = 2 * t.stopovers * (rooms * c.homeRoom + share * c.homeFood);
    x.local = 0.15 * x.travel;  // driving around once there
  } else x.travel = people * t.fare;
  x.spare = (x.travel + x.road + x.stay + x.food + x.local) * (c.old ? 0.25 : 0.1);
  x.total = x.travel + x.road + x.stay + x.food + x.local + x.spare;
  return x;
}

export function fareFor(name, month, data) {
  const f = data.fares[name], deal = data.deals.filter(d => d.kind === 'Flight' && d.name.split(' or ').includes(name) && d.fare).sort((a, b) => a.fare - b.fare)[0];
  const usual = f && (MONTHS[month] === f.dear[0] ? [f.dear[1], `usual ${f.dear[0]} fare, its dearest month`] : MONTHS[month] === f.cheap[0] ? [f.cheap[1], `usual ${f.cheap[0]} fare, its cheapest month`] : [f.usual, 'average fare over the year']);
  if (deal && deal.months.includes(month + 1) && (!usual || deal.fare < usual[0])) return [deal.fare, 'current deal fare, chosen dates only'];
  return usual || (deal ? [deal.fare, 'current deal fare; other dates may cost more'] : null);
}

export function planner(box, data, get) {
  const places = Object.entries(data.places).map(([name, [country, lat, lon, also]]) => ({name, country, lat, lon, also: also ? also.split('|') : []}));
  const start = new Date(Date.now() + 90 * 864e5).toISOString().slice(0, 10);
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem('trip') || '{}'); } catch (e) {}
  const fields = {
    from: ['Leaving from', 'text', 'Melbourne'], to: ['Destination', 'text', ''], date: ['Leaving on', 'date', start], nights: ['Nights there', 'number', 5, 1, 90],
    adults: ['Adults', 'number', 2, 1, 12], kids: ['Kids', 'number', 0, 0, 12], level: ['Spending', Object.keys(LEVELS), 'Middle'],
    goal: ['Choose the best by', ['Lowest cost', 'Shortest travel time', 'Mix of both'], 'Mix of both'], limit: ['Total budget $ (optional)', 'number', '', 0, 999999],
  }, own = {
    fare: ['Return fare each $', 'number', '', 0, 20000], room: ['Room a night $', 'number', '', 0, 9999], food: ['Food a day each $', 'number', '', 0, 999],
    litres: ['Litres per 100 km', 'number', 8, 0, 40], petrol: ['Petrol $ a litre', 'number', data.petrol, 0, 9],
  };
  const input = {}, css = el('style', '#trip-planner form>div,#trip-planner .own{display:grid;grid-template-columns:1fr 1fr;gap:10px}#trip-planner label{font-size:14px;display:block;min-width:0}#trip-planner input,#trip-planner select{font:inherit;font-size:16px;width:100%;box-sizing:border-box;padding:9px;margin-top:3px;border-radius:8px;border:1px solid #888;background:transparent;color:inherit}#trip-planner option{color:#111;background:#fff}#trip-planner button{font:inherit;font-weight:600;padding:12px;width:100%;margin-top:12px;border-radius:10px;border:0;background:#1b64be;color:#fff;cursor:pointer}#trip-planner .best{border:2px solid #1b64be;border-radius:12px;padding:12px;margin:14px 0}#trip-planner .best p{margin:4px 0}');
  const make = set => Object.entries(set).map(([id, [text, type, start, min, max]]) => {
    const i = Array.isArray(type) ? el('select', '', ...type.map(o => el('option', o))) : Object.assign(el('input'), {type});
    if (type === 'number') Object.assign(i, {min, max, step: 'any', inputMode: 'decimal'});
    i.value = start; if (saved[id] != null && !(id === 'date' && saved[id] < new Date().toISOString().slice(0, 10))) i.value = saved[id];
    input[id] = i;
    return el('label', text, i);
  });
  const list = Object.assign(el('datalist', '', ...places.map(p => Object.assign(el('option'), {value: p.name}))), {id: 'trip-places'});
  const form = el('form', '', el('div', '', ...make(fields)), el('details', '', el('summary', 'Use my own prices'), Object.assign(el('div', '', ...make(own)), {className: 'own'})), el('button', 'Plan my trip'));
  input.to.setAttribute('list', 'trip-places'); input.to.required = true; input.to.placeholder = 'Any city or town';
  const out = el('div'); out.setAttribute('aria-live', 'polite');
  box.replaceChildren(css, el('p', 'Type a place. The planner finds matching discounts, compares driving with flying, picks stops and works out the full cost.'), list, form, out);

  async function find(text, choose) {
    const q = text.trim().toLowerCase(), hit = q === 'melbourne' ? {name: 'Melbourne', country: 'AU', lat: -37.81, lon: 144.96} : places.find(p => p.name.toLowerCase() === q || p.also.includes(q));
    if (hit) return hit;
    const r = await get('https://geocoding-api.open-meteo.com/v1/search?count=6&name=' + encodeURIComponent(text.trim()), {signal: AbortSignal.timeout(15000)});
    if (!r.ok) throw Error('place');
    const rows = ((await r.json()).results || []).map(x => ({name: x.name, country: x.country_code, lat: x.latitude, lon: x.longitude, about: [x.admin1, x.country].filter(Boolean).join(', ')}));
    if (!rows.length) throw Error('none');
    return rows.length === 1 ? rows[0] : choose(rows);
  }
  const pick = rows => new Promise(done => out.replaceChildren(el('p', 'Which one?'), ...rows.map(r => { const b = el('button', `${r.name}, ${r.about}`); b.type = 'button'; b.onclick = () => done(r); return b; })));

  async function roads(a, b) {
    const r = await get(`https://router.project-osrm.org/route/v1/driving/${a.lon},${a.lat};${b.lon},${b.lat}?overview=full&geometries=geojson&alternatives=true`, {signal: AbortSignal.timeout(20000)});
    const j = await r.json();
    if (j.code !== 'Ok') return [];
    return j.routes.map(x => ({km: x.distance / 1000, h: x.duration / 3600, path: x.geometry.coordinates.map(([lon, lat]) => ({lon, lat}))})).sort((x, y) => x.h - y.h);
  }

  let turn = 0;
  form.onsubmit = async e => {
    e.preventDefault();
    const me = ++turn, v = Object.fromEntries(Object.entries(input).map(([k, i]) => [k, i.value]));
    try { localStorage.setItem('trip', JSON.stringify(v)); } catch (x) {}
    out.replaceChildren(el('p', 'Working it out…'));
    let a, b;
    try { a = await find(v.from || 'Melbourne', pick); b = await find(v.to, pick); }
    catch (x) { if (me === turn) out.replaceChildren(el('p', x.message === 'none' ? 'No place has that name. Check the spelling.' : 'That place could not be looked up. Listed places work without a connection.')); return; }
    if (me !== turn) return;
    out.replaceChildren(el('p', 'Measuring the way there…'));
    let way = [], guess = false;
    if (b.country === 'AU' && a.country === 'AU' && !island(a) === !island(b)) {
      try { way = await roads(a, b); } catch (x) { guess = true; way = [{km: sky(a, b) * 1.25, h: sky(a, b) * 1.25 / 88, path: null}]; }
    }
    if (me === turn) show(v, a, b, way, guess);
  };

  function show(v, a, b, way, guess) {
    const num = (k, d) => v[k] === '' || !isFinite(+v[k]) ? d : +v[k], when = new Date(v.date + 'T12:00:00'), month = when.getMonth();
    const adults = Math.max(1, Math.round(num('adults', 2))), kids = Math.max(0, Math.round(num('kids', 0))), nights = Math.max(1, Math.round(num('nights', 5))), people = adults + kids;
    const stand = data.standIn[b.country], day = data.daily[b.country] || (stand && data.daily[stand[0]]), home = data.daily.AU, scale = LEVELS[v.level], usd = data.usd, fromMelbourne = a.name === 'Melbourne';
    const match = data.deals.filter(d => (d.kind === 'Flight' ? fromMelbourne && d.name : d.place + ' ' + d.name).toString().toLowerCase().includes(b.name.replace(/ \(.*/, '').toLowerCase()))
      .concat(b.name === 'Melbourne' ? data.deals.filter(d => d.kind === 'Kids' && !/melbourne/i.test(d.place + d.name)) : []).filter(d => kids || d.kind !== 'Kids');
    let room = day ? day[0] * usd * scale : null, roomNote = day ? `${v.level.toLowerCase()} level` : '';
    const hotel = match.filter(d => d.kind === 'Hotel' && d.nights <= nights).sort((x, y) => x.price / x.nights - y.price / y.nights)[0];
    if (v.room !== '') room = +v.room, roomNote = 'your price';
    else if (hotel && (room === null || hotel.price / hotel.nights < room)) room = hotel.price / hotel.nights, roomNote = `${hotel.name} deal. Check it covers your dates and all ${nights} nights`;
    const food = v.food !== '' ? +v.food : day ? day[1] * usd * scale : null;
    const costs = {room, food, local: day ? (day[2] ?? day[1] / 2) * usd * scale : (food || 0) / 3, homeRoom: home[0] * usd * scale, homeFood: home[1] * usd * scale, old: !day || stand || !day[3] || day[3] < 2023};
    const fare = v.fare !== '' ? [+v.fare, 'your price'] : fromMelbourne ? fareFor(b.name, month, data) : null, far = sky(a, b);
    if (far < 5) return out.replaceChildren(el('p', 'The start and the destination are the same place.'));
    const road = way[0], short = way.slice().sort((x, y) => x.km - y.km)[0], stops = road?.path ? pitstops(road, data.stops, road.h) : [];
    const book = {adults, kids, nights, litres: num('litres', 8), petrol: num('petrol', data.petrol)};
    const google = `https://www.google.com/travel/flights?q=${encodeURIComponent(`flights from ${a.name} to ${b.name} on ${v.date}`)}`;
    const area = `${b.name}${b.about ? ', ' + b.about : ''}`;
    if (room === null || food === null) return out.replaceChildren(el('h3', area), el('p', `No daily costs are saved for this country. Open "Use my own prices", type ${[room === null && 'a room price', food === null && 'a food price', !fare && !road && 'a return fare'].filter(Boolean).join(', ')}, and plan again.`),
      ...found(match), el('p', '', link('See fares on Google Flights', google)));

    const ways = [];
    if (road) ways.push({mode: 'drive', name: 'Drive', time: road.h * (1 + 0.125) , ...budget({...book, mode: 'drive', km: road.km, stopovers: Math.ceil(road.h / 10) - 1}, costs)});
    if (fare && far > 250) ways.push({mode: 'fly', name: 'Fly', time: far / 800 + 3.5, ...budget({...book, mode: 'fly', fare: fare[0]}, costs)});
    if (!ways.length) return out.replaceChildren(el('h3', area), el('p', 'No fare is saved for this trip. See the price on Google Flights, type it under "Use my own prices", and plan again.'), el('p', '', link('See fares on Google Flights', google)), ...found(match));
    const score = w => v.goal === 'Lowest cost' ? w.total : v.goal === 'Shortest travel time' ? w.time : w.total + 2 * w.time * people * 20;
    ways.sort((x, y) => score(x) - score(y));
    const best = ways[0], other = ways[1], f = data.fares[b.name], limit = num('limit', 0);

    const why = other ? `${best.total <= other.total ? `${money(other.total - best.total)} cheaper` : `${money(best.total - other.total)} dearer`} and ${hours(Math.abs(best.time - other.time))} ${best.time <= other.time ? 'quicker' : 'slower'} each way than ${other.mode === 'fly' ? 'flying' : 'driving'}.` : best.mode === 'fly' ? '' : fare ? 'Too close to be worth flying.' : 'No saved fare to compare. Type one under "Use my own prices".';
    const top = Object.assign(el('div', '', el('h3', `Best: ${best.name.toLowerCase()} to ${b.name}, ${money(best.total)}`), el('p', `${money(best.total / people)} each for ${nights} night${nights > 1 ? 's' : ''}. About ${hours(best.time)} each way${best.mode === 'drive' ? ' with breaks' : ', airport time included'}.`), why && el('p', why)), {className: 'best'});
    if (limit) top.append(el('p', best.total <= limit ? `Inside your budget, with ${money(limit - best.total)} left.` : `${money(best.total - limit)} over your budget.`));

    const tips = [], redo = change => budget({...book, mode: best.mode, km: road?.km, stopovers: road ? Math.ceil(road.h / 10) - 1 : 0, fare: fare?.[0], ...change}, costs).total;
    const off = data.holidays.find(([x, y]) => v.date >= x && v.date <= y);
    if (off) tips.push('These dates are in the Victorian school holidays, when fares and rooms cost more.');
    if (best.mode === 'fly' && f && v.fare === '' && f.cheap[1] < fare[0]) tips.push(`Going in ${f.cheap[0]} would save about ${money(best.total - redo({fare: f.cheap[1]}))}.`);
    if (best.mode === 'fly' && f) { const by = new Date(when - f.weeks * 6048e5); tips.push(by > new Date() ? `Compare fares by ${by.getDate()} ${MONTHS[by.getMonth()]} ${by.getFullYear()}. This route is usually cheapest about ${f.weeks} weeks ahead.` : `This route is usually cheapest about ${f.weeks} weeks ahead, which has passed, so check fares now.`); }
    if (limit && best.total > limit) { let n = nights; while (n > 1 && redo({nights: n}) > limit) n--; tips.push(redo({nights: n}) <= limit ? `${n} night${n > 1 ? 's' : ''} would fit your budget.` : 'Even one night is over your budget. Try the Saver level or a cheaper month.'); }

    const source = day ? `${day[3] || 'undated'} prices from ` : '';
    const cost = el('table', '',
      best.mode === 'fly' ? line('Flights', money(best.travel), `${people} × ${money(fare[0])}, ${fare[1]}${kids ? '. Kids at the adult fare' : ''}`) : line('Petrol', money(best.travel), `${Math.round(2 * road.km)} km there and back, ${book.litres} litres per 100 km at $${book.petrol}`),
      best.road ? line('Nights on the road', money(best.road), 'Room and food both ways') : '',
      line('Rooms', money(best.stay), `${best.rooms} room${best.rooms > 1 ? 's' : ''} × ${nights} nights at ${money(room)}, ${roomNote}`),
      line('Food', money(best.food), `${money(food)} a day each, kids at half`), line('Getting around', money(best.local), best.mode === 'drive' ? 'Extra petrol while there' : 'Local transport, kids at half'),
      line('Spare money', money(best.spare), costs.old ? '25%, because the saved prices are old or missing' : '10% for surprises'), line('Total', money(best.total)));

    const parts = [top];
    if (tips.length) parts.push(el('ul', '', ...tips.map(t => el('li', t))));
    parts.push(el('h3', 'Budget'), cost);
    if (day) parts.push(el('p', '', el('small', 'Rooms, food and getting around use ' + source, link('Budget Your Trip', day[4]), `, a whole-country average${stand ? ` for ${stand[1]}. No prices are saved for this country, so ${stand[1]} stands in. Type your own prices for a closer total` : ''}. Activities and shopping are not included.`)));
    if (other) parts.push(el('h3', 'Compare'), el('table', '', ...ways.map(w => line(w.name, money(w.total), `About ${hours(w.time)} each way`))));
    parts.push(...found(match));
    if (road) {
      parts.push(el('h3', 'Distance and stops'), el('p', guess ? `About ${Math.round(road.km)} km and ${hours(road.h)} of driving. This is a rough estimate, because the road service could not be reached, so stops are not shown.` : `Quickest road: ${Math.round(road.km)} km, ${hours(road.h)} of driving.${short && road.km - short.km > 5 ? ` Shortest road: ${Math.round(short.km)} km, ${hours(short.h)}.` : ''}`));
      if (stops.length) parts.push(el('table', '', ...stops.map(s => line(s.name, `${hours(s.hour)} in`, s.why + (s.night ? '. Stay the night here' : '')))));
      const maps = `https://www.google.com/maps/dir/?api=1&travelmode=driving&origin=${encodeURIComponent(a.name + (a.about ? ', ' + a.about : ' VIC'))}&destination=${encodeURIComponent(b.lat + ',' + b.lon)}${stops.length ? '&waypoints=' + stops.slice(0, 9).map(s => encodeURIComponent(s.lat + ',' + s.lon)).join('%7C') : ''}`;
      parts.push(el('p', '', link('Open this drive in Google Maps', maps)));
    } else parts.push(el('h3', 'Distance'), el('p', `${Math.round(far).toLocaleString('en-AU')} km in a straight line.${far > 9000 ? ' Most fares this far have one stop. A few hours in Singapore, Kuala Lumpur or Bangkok breaks up the trip.' : ''}`));
    parts.push(el('h3', 'Check live prices'), el('ul', '', el('li', '', link('Google Flights', google)), f && el('li', '', link('KAYAK or Cheapflights fares by month', f.url)),
      el('li', '', link('Rooms on Booking.com', `https://www.booking.com/searchresults.html?ss=${encodeURIComponent(area)}&checkin=${v.date}&checkout=${new Date(new Date(v.date + 'T00:00:00Z').getTime() + nights * 864e5).toISOString().slice(0, 10)}&group_adults=${adults}&no_rooms=${best.rooms}&group_children=0`)),
      el('li', '', link(kids ? 'Things to do with kids' : 'Things to do', `https://www.google.com/maps/search/${encodeURIComponent(`${kids ? 'family attractions' : 'attractions'} in ${area}`)}`))),
      el('p', '', el('small', 'Roads: OSRM and OpenStreetMap. Places: Open-Meteo and GeoNames. "Mix of both" counts each hour of travel as $20 a person.')));
    out.replaceChildren(...parts);
  }

  function found(match) {
    const rows = match.sort((x, y) => (y.percent || 0) - (x.percent || 0)).slice(0, 8);
    return [el('h3', 'Discounts for this place'), rows.length ? el('table', '', ...rows.map(d => el('tr', '', el('td', '', link(d.name, d.url), el('br'), el('small', d.kind)),
      el('td', '', el('b', d.percent === 100 ? 'Free or kids free' : d.percent ? `${/up to/.test(d.basis) ? 'Up to ' : ''}${d.percent}% off` : 'Low fare'), d.basis && el('br'), d.basis && el('small', d.basis.replace(/^off /, '')), el('br'), d.terms))))
      : el('p', 'None in the current list.')];
  }
}
