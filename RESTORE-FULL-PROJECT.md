# DroneOps Pakistan — Full Project Restore

This is the COMPLETE project (frontend + backend + docs), with all fixes included:
- Clean professional English UI (no Roman Urdu)
- Demo accounts hidden on login
- 5-minute idle session timeout with 60s warning + Stay signed in
- Tab close = logout (sessionStorage); tab switch does NOT log out
- Mobile responsive (sidebar drawer, maps, tables)
- Railway backend config (backend/railway.json, Procfile, runtime.txt)
- Railway healthcheck fix (psycopg2 driver pin, / and /health endpoints)
- Vercel frontend config (frontend/vercel.json, VITE_API_URL)

## Restore to GitHub (fixes the incomplete push)
Extract this zip, then in terminal:

```powershell
cd $HOME\Downloads\droneops-full-restore\droneops-pakistan
git init
git add .
git commit -m "Restore full DroneOps project with all fixes"
git branch -M main
git remote add origin https://github.com/Nouman-Builds/droneops-pakistan.git
git push -f origin main
```

Vercel (frontend, Root Directory: frontend, VITE_API_URL = Railway backend URL)
and Railway (backend, Root Directory: backend, DATABASE_URL / SECRET_KEY /
CORS_ORIGINS variables) will redeploy automatically from GitHub.

Keep this zip as the master backup. Do not delete SQE SCD Project.zip either.
