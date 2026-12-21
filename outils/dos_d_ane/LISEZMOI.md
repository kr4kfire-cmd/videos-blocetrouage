# 100 dos-d'âne (21/12/2026)
Simulation physique (cannon-es RaycastVehicle) + rendu three.js r159 dans Chromium headless.
- npm i cannon-es three@0.159.0 puppeteer-core dans ~/rend
- veh.js = véhicules (profil, couleurs, vitesse, casses programmées : events {bump, wheel|part|roll/pitch/yaw})
- node sim.mjs → sim_<id>.json ; node render.js raw.mp4 (≈15 min, écrit timeline.json) ; python3 audio.py → sfx.wav
- Mix : acompressor -30dB r6 + volume 24dB + alimiter 0.6 → -14,6 LUFS ; x264 2 passes 2700k → 23,5 Mo pour 65 s.
- Pièges : cannon-es ne met pas à jour l'AABB des corps statiques déplacés après création → appeler body.updateAABB() ; ne pas utiliser C.Plane (raycast raté), une grosse Box à la place ; applyForce(f) sans 2e argument.
