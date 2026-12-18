# Ufficio Creator

App desktop per Mac: un ufficio 3D con 12 reparti AI (Claude Code) che lavorano ai video del canale YouTube di Damiano Sette, e una Plancia con numeri, traguardi e piano delle uscite.

- Scarica l'ultima versione da [Releases](../../releases/latest): `arm64` per Mac con chip Apple, `x64` per Intel.
- Guida: [INSTALLA-L-APP.md](INSTALLA-L-APP.md).
- L'app si aggiorna da sola: a ogni avvio controlla l'ultima release di questo repository.

Per costruirla: `npm ci && node scripts/vendor.js && npx electron-builder --mac`. Una nuova versione si pubblica alzando `version` in package.json sul ramo main: GitHub Actions costruisce gli zip e crea la release `vX.Y.Z`.
