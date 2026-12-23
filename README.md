# Voxora CPU Backend (Piper) — deploy today, free
14 Piper voices generate on CPU: Urdu, Russian, English x4, Hindi x2, Arabic, Bulgarian, Czech, Hungarian x2, Romanian. Models download on first use from rhasspy/piper-voices.
VoxCPM2 documentary/clone voices still need GPU host (~8GB VRAM) — API returns clear 503 for them.

## Deploy on Render (free)
1. Push this folder to a GitHub repo (e.g. voxora-cpu-backend).
2. render.com -> Sign in with GitHub -> New -> Blueprint -> select repo (render.yaml included) OR New Web Service -> Docker -> Free plan.
3. Wait for deploy, open https://<service>.onrender.com/health -> {"ok":true}
4. In Voxora site Settings -> Backend URL -> paste https://<service>.onrender.com -> Save -> Test connection.
Free tier: 512MB RAM, sleeps after 15 min idle, first request ~1 min wake + model download.
Optional env: VOXORA_OWNER_HASH, VOXORA_GUEST_HASHES (SHA-256 of access codes), CORS_ORIGINS.
