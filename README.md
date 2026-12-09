# Topení Sunster – ovládání z telefonu

Webová aplikace pro naftové topení Sunster / BYD přes Bluetooth Low Energy, bez cloudu.

- `index.html` – celá aplikace v jednom souboru (HTML + JS, bez knihoven)
- `server.py` – most pro starý telefon (Termux) nebo Raspberry Pi, jen standardní Python
- `NAVOD.md` – návod krok za krokem

## Jak to funguje

```
topení ◄─Bluetooth─► starý telefon: Chrome (http://localhost:8080/#most) + Termux (server.py)
                                    ▲ Tailscale
                                    ▼
                           hlavní telefon: Chrome (http://<tailscale-ip>:8080/)
```

Stránka umí tři role: **přímo** (telefon u topení), **most** (starý telefon drží Bluetooth
a automatiku) a **dálkově** (hlavní telefon ovládá most).

Funkce: kulatý ovladač teploty/výkonu, zapnutí/vypnutí, termostat (topí do teploty), cyklus
(každé N hodin na M minut), telemetrie, odhad nafty a vypnutí při prázdné nádrži, upozornění
(chyby, přehřátí, baterie, CO) i přes ntfy.sh, aktualizace jedním tlačítkem.

## Protokol

Převzatý z [diesel-heater-ble](https://pypi.org/project/diesel-heater-ble/) a integrace
homeassistant-diesel-heater:

- BLE služba `FFE0` (`FFE1` zápis/notify, případně oddělené) nebo `FFF0`
- rodina AA55/AA66 (8 B povely `AA 55 PIN/100 PIN%100 cmd argL argH součet`, stav 18/20/48 B,
  48 B varianta XOR „password“) – 1 stav, 2 režim, 3 zap/vyp, 4 teplota, 5 stupeň
- rodina CBFF / Sunster V2.1 (FEAA povely, AA77 → přihlášení PINem, dvojitý XOR
  `passwordA2409PW` + MAC)

Topení nehlásí hladinu nafty ani příkon, ty jsou jen odhad.

## API mostu

`GET /api/state`, `POST /api/command`, `POST /api/config`, `POST /api/update`, `GET /api/version`,
pro most `POST /api/bridge/state` a `GET /api/bridge/poll`. Volitelný přístupový kód v hlavičce `X-Token`
(`python server.py --token KOD`).
