# AgriSmart local MVP
Run from project root in VS Code PowerShell. Python 3.10+ and Node 20+ required.

Terminal 1:
```
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```
Terminal 2:
```
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. API docs http://127.0.0.1:8000/docs.
Demo accounts: farmer@agri.local / Farmer123! and admin@agri.local / Admin123!.
SQLite database created automatically. Generate sensor readings from dashboard. Pump is simulated. Crop recommendation uses illustrative rules, not trained AI. No disease model, yield model, weather API, physical hardware, automatic irrigation or production deployment included. Sessions are in memory; restart requires login. Demo credentials are not suitable for production.

## Advanced modules
Install updated requirements. Dashboard includes live weather (internet required), synthetic Random Forest crop and yield demos, and plant image color screening. For a supervised plant classifier, add at least ten labeled images across two or more folders in datasets/plant_images (folder names are labels). This classifier is not validated; use separate real training/test datasets before deployment. Yield demo accepts moisture 20–90%, temperature 15–40 C, area up to 20 hectares and rainfall up to 250 mm.

ESP32: install Arduino ESP32 board support and DHT sensor library. Configure Wi-Fi, PC LAN IP and device key in iot/esp32_code.ino. In PowerShell set `$env:AGRI_DEVICE_KEY='replace-with-a-long-random-key'` before starting `python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000`. Use trusted local network only; HTTP is not encrypted. Device owner defaults to farmer@agri.local. GPIO34 moisture and GPIO4 DHT22; calibrate ADC and use appropriate voltage. pH is a placeholder, not measured. Physical pump control is intentionally not enabled; dashboard pump is simulated. Do not connect mains pumps to this prototype. Default credentials are demo only.
