# pagatodo-uptime

Chequeo externo de disponibilidad de PagaTodo, **independiente de nuestra red y de New Relic**.
Repo público a propósito (los minutos de Actions son gratis). **No contiene secretos ni hostnames internos.**

- `uptime` — cada 5 min un runner de GitHub prueba `https://api.pagatodo.com.do/api/ready`
  (200 + `status: ok` + `db: up`) y `https://www.pagatodo.com.do/`. Tres intentos separados 10 s: un
  parpadeo aislado no cuenta.
- **Cómo avisa**: si fallan los 3 intentos el run queda en rojo y GitHub envía el correo de
  "workflow run failed" al usuario que editó por última vez la línea `cron` de `uptime.yml`
  (`josuegrullon`; requiere Settings → Notifications → Actions con correo activo). No se abren issues
  para no publicar caídas.
- `keepalive` — GitHub apaga los cron de repos públicos tras 60 días sin commits. El día 1 de cada mes
  este workflow hace un commit (`.keepalive`) y re-habilita `uptime`.
- Probar a mano: `python3 scripts/vigilante_externo.py` (usa solo la librería estándar).

La vigilancia interna (PROD01: base de datos, reinicios, transacciones) está en `pagatodo-infra`.
