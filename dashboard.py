#!/usr/bin/env python3
"""Zero-dependency local web server & interactive Trinidad & Tobago Wildfire Dispatch Map."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
from wildfire_detection_router import WildfireDetectionRouter, TT_STATIONS, TT_CONSERVANCIES, KNOWN_LOCALITIES

ROUTER = WildfireDetectionRouter()

HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>T&T Wildfire & Dispatch Router</title>
  <link rel="stylesheet" href="https://unpkg.com" />
  <script src="https://unpkg.com"></script>
  <style>
    body { margin: 0; font-family: system-ui, sans-serif; background: #0f172a; color: #f8fafc; }
    header { padding: 12px 16px; background: #1e293b; border-bottom: 1px solid #334155; display: flex; justify-content: space-between; align-items: center; }
    h1 { font-size: 1.05rem; margin: 0; color: #f97316; }
    .grid { display: grid; grid-template-columns: 1fr; gap: 12px; padding: 12px; }
    @media(min-width: 820px){ .grid { grid-template-columns: 360px 1fr; } }
    .card { background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px; }
    label { display: block; font-size: 0.8rem; color: #94a3b8; margin-top: 8px; }
    input, select, button { width: 100%; box-sizing: border-box; padding: 8px; margin-top: 4px; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; }
    button { background: #ea580c; border: none; font-weight: 600; cursor: pointer; margin-top: 12px; }
    button:hover { background: #c2410c; }
    #map { height: 460px; border-radius: 10px; }
    pre { background: #020617; padding: 10px; border-radius: 6px; overflow-x: auto; font-size: 0.78rem; color: #38bdf8; }
  </style>
</head>
<body>
  <header>
    <h1>Trinidad & Tobago Wildfire Dispatch Router</h1>
    <span style="font-size:0.8rem;color:#94a3b8;">FWI + Haversine Dispatch</span>
  </header>
  <div class="grid">
    <div class="card">
      <label>Locality</label>
      <select id="loc">
        <option>Chaguanas</option><option>Port of Spain</option><option>Arima</option>
        <option>San Fernando</option><option>Sangre Grande</option><option>Mayaro</option>
        <option>Point Fortin</option><option>Couva</option><option>Maracas</option><option>Scarborough</option>
      </select>
      <label>Temperature (°C)</label><input id="temp" type="number" value="41" />
      <label>Humidity (%)</label><input id="hum" type="number" value="15" />
      <label>Smoke (PPM)</label><input id="smoke" type="number" value="820" />
      <label>Wind Speed (km/h)</label><input id="wind" type="number" value="32" />
      <label>Terrain Slope (°)</label><input id="slope" type="number" value="10" />
      <button onclick="runDispatch()">Simulate Sensor & Route Dispatch</button>
      <pre id="out">Click button or tap map to simulate...</pre>
    </div>
    <div class="card"><div id="map"></div></div>
  </div>
  <script>
    const map = L.map('map').setView([10.48, -61.30], 9);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '&copy; OpenStreetMap' }).addTo(map);
    let activeMarker = null;

    fetch('/api/stations').then(r => r.json()).then(data => {
      data.stations.forEach(s => {
        L.circleMarker([s.lat, s.lon], { radius: 6, color: '#38bdf8' })
          .bindPopup(`<b>${s.name}</b><br>${s.agency} (${s.division})`).addTo(map);
      });
    });

    async function runDispatch(customCoords=null) {
      const payload = {
        location: document.getElementById('loc').value,
        coords: customCoords,
        reading: {
          temp_c: +document.getElementById('temp').value,
          humidity: +document.getElementById('hum').value,
          smoke_ppm: +document.getElementById('smoke').value,
          wind_kmh: +document.getElementById('wind').value,
          slope_deg: +document.getElementById('slope').value
        }
      };
      const res = await fetch('/api/dispatch', { method: 'POST', body: JSON.stringify(payload) });
      const data = await res.json();
      document.getElementById('out').textContent = JSON.stringify(data, null, 2);
      if (activeMarker) map.removeLayer(activeMarker);
      const color = data.risk === 'HIGH_RISK' ? '#ef4444' : (data.risk === 'MEDIUM_RISK' ? '#f59e0b' : '#22c55e');
      activeMarker = L.circleMarker([data.coordinates.lat, data.coordinates.lon], { radius: 11, color })
        .bindPopup(`<b>${data.risk}</b> | FWI: ${data.fwi}<br>Primary: ${data.primary_fire_station.name} (${data.primary_fire_station.eta_minutes}m)`)
        .addTo(map).openPopup();
    }

    map.on('click', e => runDispatch([e.latlng.lat, e.latlng.lng]));
  </script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/stations":
            stations = [
                {"name": s.name, "agency": s.agency, "division": s.division, "lat": s.lat, "lon": s.lon}
                for s in (TT_STATIONS + TT_CONSERVANCIES)
            ]
            self._send(200, json.dumps({"stations": stations, "localities": KNOWN_LOCALITIES}).encode(), "application/json")
        else:
            self._send(200, HTML_PAGE.encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length) or b"{}")
        plan = ROUTER.dispatch_plan(
            data.get("reading", {}),
            data.get("location", "Chaguanas"),
            data.get("coords"),
        )
        self._send(200, json.dumps(plan).encode(), "application/json")


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8080), Handler)
    print("Wildfire Dispatch Dashboard running at http://127.0.0.1:8080 (Ctrl+C to stop)")
    server.serve_forever()
