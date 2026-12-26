# DroneOps Pakistan — Free Deployment Guide

Muft setup, koi card nahi:

- **Frontend:** Vercel (Hobby/free)
- **Backend:** Render (Free web service)
- **Database:** Neon PostgreSQL (Free)
- **Code:** GitHub repository

Sachai pehle: Render free backend kuch dair istemal na ho to so jata hai. Pehli request par jagney me taqreeban 1 minute lag sakta hai. Demo se 5 minute pehle link khol kar login kar lena. Neon free database Render ke free database ki tarah 30 din baad khatam nahi hota, is liye database Neon par rakha hai.

## Step 1 — Code GitHub par rakho

1. github.com par login karo.
2. **New repository** banao, naam `droneops-pakistan`, **Private** ya **Public** apni marzi.
3. Is pack ka poora `droneops-pakistan` folder repository me upload karo.
4. Check karo ke repository ke andar `render.yaml`, `backend`, aur `frontend` nazar aa rahe hain.

Database password, `.env`, ya koi secret GitHub par upload nahi karna.

## Step 2 — Neon par free PostgreSQL banao

1. neon.tech par GitHub se sign in karo.
2. **New Project** banao, naam `droneops-pakistan`.
3. Region qareeb wala chuno, phir **Create**.
4. **Connection string** copy karo. Ye `postgresql://...` se shuru hogi.
5. Ye string kisi ko chat/screenshot me mat bhejna. Sirf Render me paste karni hai.

## Step 3 — Render par backend lagao

1. render.com par GitHub se sign in karo.
2. **New + → Blueprint** chuno.
3. `droneops-pakistan` repository select karo. Render khud `render.yaml` parh lega.
4. Jab values mange:
   - `DATABASE_URL` me Neon wali connection string paste karo.
   - `CORS_ORIGINS` me filhal `http://localhost:5173` likh do. Vercel link milne par badlenge.
   - `SECRET_KEY` Render khud bana dega.
5. **Apply / Create** dabao aur deploy khatam honay do.
6. Backend link milega, maslan `https://droneops-pakistan-api.onrender.com`.
7. Browser me us link ke aakhir me `/api/health` laga kar kholo. Healthy jawab aana chahiye.

Backend har start par demo users aur demo drones seed karta hai. Seed idempotent hai: jo record pehle se hai wo dobara nahi banta, tumhara data delete nahi hota.

## Step 4 — Vercel par frontend lagao

1. vercel.com par GitHub se sign in karo.
2. **Add New → Project** aur wahi `droneops-pakistan` repository import karo.
3. **Root Directory** me `frontend` select karo.
4. Framework **Vite** khud aa jayega.
5. **Environment Variables** me ye add karo:
   - Name: `VITE_API_URL`
   - Value: Render backend link, maslan `https://droneops-pakistan-api.onrender.com` — aakhir me `/` nahi lagana.
6. **Deploy** dabao. Frontend link milega, maslan `https://droneops-pakistan.vercel.app`.

## Step 5 — CORS me frontend link dalo

1. Render dashboard me `droneops-pakistan-api` kholo.
2. **Environment** me `CORS_ORIGINS` ki value ye kar do:

   `https://droneops-pakistan.vercel.app,http://localhost:5173`

   Pehla hissa apne asal Vercel link se badal lena, aakhir me `/` nahi.
3. **Save** karo. Render backend dobara deploy karega, 2–3 minute lag sakte hain.

## Step 6 — Check karo

1. Vercel link kholo.
2. Login karo:
   - `admin@droneops.pk` / `Admin@123`
   - `planner@droneops.pk` / `Planner@123`
   - `operator@droneops.pk` / `Operator@123`
3. Dashboard, Fleet, Missions, Planner map, Simulator aur Analytics ek ek karke kholo.
4. Ek drone add karke page refresh karo — data Neon PostgreSQL se wapas aana chahiye.

## Ahem baatein

- Ye demo logins sab ko maloom ho sakte hain kyunke report/demo me use hotay hain. Public link par koi bhi login karke demo data badal sakta hai. Asal istemal se pehle passwords badalna lazmi hoga.
- Local laptop wala purana tareeqa waisa hi chalta hai: backend `python -m uvicorn app.main:app --reload`, frontend `npm run dev`. Local par `VITE_API_URL` set karne ki zaroorat nahi, Vite proxy kaam karega.
- Code badlo to GitHub par push karo; Render aur Vercel khud naya version deploy kar denge.
- Agar login par network error aaye to pehle backend `/api/health` kholo. Backend so raha ho to pehli dafa waqt lagega. Phir bhi masla ho to `CORS_ORIGINS` me Vercel link bilkul sahi likha hai ya nahi, ye check karo.
- Kahin bhi paid plan ya card wala button mat dabana. Teeno services free plan par chalengi.
