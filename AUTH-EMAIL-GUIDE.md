# DroneOps — Create Account + Forgot Password (Real Email)

Voltrix jaisa auth: login screen par **Create an account** aur **Forgot password?**
- Naya account = **Operator** role (Admin baad me role badal sakta hai).
- Forgot password: real email par 6-digit code, 15 minute valid, 5 galat try par band.
- Planner / Operator dummy accounts waisay hi: planner@droneops.pk, operator@droneops.pk — in par reset email nahi jata.
- Administrator = tumhari **real email** (neeche Step 2).

## Step 1 — Brevo free email (card nahi)
Brevo free plan: 300 email/day, card nahi, domain bhi lazmi nahi — ek sender email verify karna hai.
1. brevo.com par free account banao, apni real email se.
2. Settings → Senders, Domains, IPs → Senders → Add a sender → apni real email likho → inbox me confirmation link click karo (Spam bhi dekho).
3. Settings → SMTP & API → SMTP tab → wahan **Login** aur **Generate a new SMTP key** milega.
   SMTP key chat/screenshot me kabhi mat bhejna.

## Step 2 — Railway variables
Railway → droneops-pakistan-api → Variables → ye add karo:
- `ADMIN_EMAIL` = tumhari real email
- `ADMIN_PASSWORD` = apna mazboot password (sirf pehli migration par lagta hai)
- `SMTP_HOST` = smtp-relay.brevo.com
- `SMTP_PORT` = 587
- `SMTP_USER` = Brevo SMTP tab wala Login
- `SMTP_PASS` = Brevo SMTP key
- `SMTP_FROM` = Step 1 me verify ki hui sender email
- `SMTP_FROM_NAME` = DroneOps Pakistan

## Step 3 — Code push
Zip extract karke final-neat folder par copy (overwrite), phir:
```powershell
cd $HOME\Downloads\droneops-final-neat\droneops-pakistan
git add .
git commit -m "Create account and forgot password with real email"
git push
```
Railway/Vercel khud redeploy karenge. Seed chalne par dummy admin tumhari real email me migrate ho jayega; planner/operator dummy rehte hain.

## Step 4 — Test
1. Live link Ctrl+F5 → apni real email + ADMIN_PASSWORD se login.
2. Sign out → Forgot password? → real email → code inbox me (Spam dekho) → naya password.
3. Create an account se naya Operator bana kar bhi dekho.

Note: Brevo se pehli email Spam me ja sakti hai. Code na aye to Brevo → Transactional → Logs dekho, aur check karo SMTP_FROM verify shuda sender hi hai.
