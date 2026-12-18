# Shoper Sync

Windows automation for Shoper 9 goods inwards, plus a small local web app to trigger it.

## Inward web app (Windows)

Jockey and Shoper should already be open. Then:

```powershell
cd $env:USERPROFILE\Desktop\shoper-sync
git pull
py -m pip install -r requirements.txt
py -m frontend.main
```

On this PC open `http://127.0.0.1:8080`. From a phone on the same Wi‑Fi use `https://sainath.local:8443`. The first visit shows a certificate warning; tap Advanced, then proceed. `http://sainath.local:8080` redirects there.
