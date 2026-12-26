# DroneOps Pakistan — Run karne ka asaan tareeqa

## Sab se asaan (Windows, double-click)

1. Pehle `START-BACKEND.bat` par double-click karo. Window khuli rehne do.
   Jab `Uvicorn running on http://127.0.0.1:8000` aa jaye, backend chal gaya.
2. Phir `START-FRONTEND.bat` par double-click karo. Ye window bhi khuli rehne do.
   Jab `Local: http://localhost:5173/` aa jaye, frontend chal gaya.
3. Browser me kholo: http://localhost:5173
   - Email: `admin@droneops.pk`
   - Password: `Admin@123`
4. Sidebar se **Fleet Management** kholo — 4 demo drones (D-001…D-004) nazar aane chahiye.
   Khud ek naya drone add karke aur kisi ki battery badal ke check karo.
5. Band karne ke liye dono windows me `Ctrl+C`, phir window close kar do.

> Note: Dono `.bat` files usi folder me honi chahiye jahan `backend` aur `frontend`
> folders hain (andar wala `droneops-pakistan` folder). Agar zip extract karne se
> folder ke andar ek aur same-name folder ban gaya hai, to andar wale folder ko use karo.

## Commands se (VS Code terminal)

Backend terminal:
```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\backend
python -m pip install -r requirements.txt
python -m app.seed
python -m uvicorn app.main:app --reload
```

Frontend terminal (naya terminal `+` button se):
```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\frontend
npm install
npm run dev
```

## Aam errors

- `uvicorn is not recognized` → hamesha `python -m uvicorn ...` likho (Windows PATH issue).
- `Cannot find path ...\backend` → tum galat folder me ho; `dir` chalao, agar ek aur
  `droneops-pakistan` folder dikhe to pehle `cd droneops-pakistan` karo.
- Login fail / API not connected → backend window chal rahi hai ya nahi check karo,
  phir browser me http://localhost:8000/docs khol ke dekho.
- Purana page dikh raha hai → browser me `Ctrl+F5` (hard refresh).

## Step 3 check — Mission Management

1. Naya zip purane folder par replace karke `START-BACKEND.bat` phir
   `START-FRONTEND.bat` chalao, browser me `Ctrl+F5` karo.
2. Note: backend start hone par seed chalta hai, to Fleet me demo drones
   D-001…D-004 bhi add ho jayenge — tumhare manual drones (D-01, D-02, D-03)
   ke sath total 7 dikhenge. Ye normal hai, data delete nahi hua.
3. Sidebar → **Mission Management** → **New Mission**: title, category,
   priority aur scheduled start/end (end, start ke baad) bharo.
4. Order ye hai: **✓ Validate → 🚁 Assign Drone → 🗓 Schedule → ▶ Start →
   ✓ Complete**. Schedule se pehle scheduled start time lazmi hai.
5. Maintenance wala drone assign karne par system wajah ke sath mana karega —
   ye bug nahi, yehi test hai jo demo me dikhana hai.
6. Drone ka status khud sync hota hai: mission **Start** par Fleet me drone
   **In Mission**, **Complete/Failed** par wapas **Available** ho jata hai.
   Sirf assign/schedule par Available hi rehta hai (booked hai, ura nahi).

## Step 5 check — Recommendation Engine (VS Code commands)

Ye ek hi zip (`droneops-pakistan-step5.zip`) purane saare step4 zips ko
supersede karta hai — what-if warning wali update bhi isi me shamil hai,
alag se kuch nahi lagana. Tumhara data (drones/missions) mehfooz rahega,
database file zip me hai hi nahi.

1. Naye VS Code terminal me update copy karo:
```powershell
Expand-Archive -Path "$env:USERPROFILE\Downloads\droneops-pakistan-step5.zip" -DestinationPath "$env:USERPROFILE\Downloads\droneops-step5" -Force
robocopy "$env:USERPROFILE\Downloads\droneops-step5\droneops-pakistan" "C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan" /E /XD node_modules .venv __pycache__ .pytest_cache /XF *.db
Select-String -Path "C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\frontend\src\pages\PlannerPage.jsx" -Pattern "Recommend Best Drone"
```
   Aakhri command me `Recommend Best Drone` wali line ani chahiye — yehi
   proof hai ke naya code sahi folder me gaya.
2. Backend terminal (agar chal raha hai to pehle `Ctrl+C`, phir):
```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\backend
python -m uvicorn app.main:app --reload
```
3. Frontend terminal (naya terminal `+` se, agar band tha):
```powershell
cd C:\Users\GS\Downloads\droneops-pakistan\droneops-pakistan\frontend
npm run dev
```
   Sirf `npm run dev` — port pehle se config me hai, kuch aur mat jorna.
4. Browser `localhost:5173` → `Ctrl+F5` → login → **Mission Planner**.
   Heading ke sath **Step 5 — Recommendation Engine** badge ana chahiye.
5. Apni Lahore wali mission (3 waypoints wali) select karo →
   **Recommend Best Drone** dabao.
   - Best drone trophy ke sath #1 aur score /100 ke sath ana chahiye.
   - D-02 Hassan (maintenance) aur jo drone in-mission hai, wo
     **Rejected** me wajah ke sath ane chahiye.
6. Optional test: Required payload `5` likh ke dobara recommend karo —
   chhote payload wale drones wajah ke sath reject honge.
7. Best drone par **Use … for feasibility check** dabao, phir
   **Calculate Route & Feasibility** — GO panel ana chahiye.
   Screenshot bhejo, phir Step 6 Scenario Lab.
