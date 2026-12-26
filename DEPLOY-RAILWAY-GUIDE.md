# DroneOps Backend — Railway (Free, No Card)
Render card mang raha hai, is liye backend Railway par jayega. Database Neon waisa hi, frontend Vercel.
## Steps
1. railway.com kholo, Login with GitHub (Nouman-Builds).
2. New Project -> Deploy from GitHub repo -> droneops-pakistan chuno.
3. Service Settings -> Root Directory: backend
4. Variables tab me ye add karo (values chat me mat bhejna):
   DATABASE_URL = Neon connection string
   SECRET_KEY = koi lambi random string khud banao
   CORS_ORIGINS = * (frontend banne ke baad Vercel link se badal dena)
   PYTHON_VERSION = 3.12.7
5. Settings -> Networking -> Generate Domain dabao. Ye backend link hai.
6. Link ke akhir me /api/health kholo, ok ana chahiye (pehli dafa 1 minute lag sakta hai).
7. Phir Vercel frontend: Root Directory frontend, VITE_API_URL = Railway link.
## Sachai
- Railway free: trial credit phir chhota monthly credit, card nahi chahiye. Service idle par so sakti hai, demo se 5 min pehle jaga lena.
- Credit khatam ho to service ruk sakti hai, bill nahi ayega kyunke card hi nahi diya.
