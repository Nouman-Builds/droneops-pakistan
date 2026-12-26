# Railway Healthcheck Fix — DroneOps Backend

## Asal wajah
Neon `postgresql://` connection string deta hai. SQLAlchemy 2 is scheme ko
psycopg (v3) driver samajhta hai, lekin project me `psycopg2-binary` hai.
Is liye app start hotay hi crash ho jati thi:
`ModuleNotFoundError: No module named 'psycopg'`
Build aur Deploy theek thay, sirf Healthcheck fail hota tha kyunke
server kabhi chalta hi nahi tha.

## Kya theek kiya
- `backend/app/core/config.py` — DATABASE_URL ko
  `postgresql+psycopg2://` me badal deta hai (driver pin).
- `backend/app/main.py` — `/` aur `/health` bhi jawab dete hain
  (Railway ka default check `/` par hota hai); DB startup fail ho to
  bhi health endpoint chalta hai aur log me wajah likh jati hai.
- `backend/app/db/session.py` — 10 second connect timeout +
  pool_pre_ping, taake DB latke to healthcheck na latke.
- `backend/railway.json` + `backend/Procfile` — start command:
  seed ke baad `;` hai, `&&` nahi, is liye seed fail ho tab bhi
  server chalta hai. Port `${PORT:-8000}`, healthcheck `/api/health`,
  timeout 300 second.
- `backend/runtime.txt` + `backend/.python-version` — Python 3.12 pin.
  (PYTHON_VERSION variable Railway/Nixpacks nahi parhta, is liye
  pehle Python 3.13 chal raha tha.)

## Nouman ke steps
1. Zip extract karo, andar ki saari filein project folder
   `Downloads\droneops-free-deploy\droneops-pakistan` me copy karo
   (overwrite ho to Yes).
2. VS Code terminal:
   cd $HOME\Downloads\droneops-free-deploy\droneops-pakistan
   git add .
   git commit -m "Railway healthcheck fix"
   git push
3. Railway khud naya deploy shuru kar dega. Root Directory `backend`
   (chhota b) confirm karo. Variables waisay hi rehne do.
4. Deploy green ho to Settings -> Networking -> Generate Domain.
5. Link ke akhir me `/api/health` kholo — `{"status":"ok",...}` ana chahiye.
6. Agar phir fail ho to Deployments -> View logs ka screenshot bhejo
   (variables/secrets wala screenshot kabhi nahi).
