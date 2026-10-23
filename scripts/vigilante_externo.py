#!/usr/bin/env python3
"""vigilante_externo.py — chequeo EXTERNO de PROD desde un runner de GitHub (fuera de nuestra red).

Verifica la API (readiness: 200 + status ok + db up) y el portal (200) por sus URLs PÚBLICAS.
Cada objetivo se reintenta VIGILANTE_TRIES veces (default 3) separados VIGILANTE_DELAY s (10): un
parpadeo aislado no es una caída. Sale 1 si algún objetivo falló en TODOS sus intentos.

  vigilante_externo.py [--out resultado.json] [--dry-run]

--dry-run: sin esperas entre intentos (para pruebas rápidas). Solo stdlib.
Objetivos: VIGILANTE_TARGETS="nombre=url[,nombre=url]" (default API + portal de PROD).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

DEFAULT_TARGETS = "api=https://api.pagatodo.com.do/api/ready,portal=https://www.pagatodo.com.do/"
UA = "pagatodo-vigilante-externo/1.0 (+github-actions)"


def fetch(url: str, timeout: float = 15.0) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310
            return r.status, r.read(2000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(500).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 — DNS, TLS, timeout, reset: todo es caída
        return 0, f"{type(e).__name__}: {e}"


def healthy(name: str, code: int, body: str) -> tuple[bool, str]:
    if name == "api":
        if code != 200:
            return False, f"HTTP {code}"
        try:
            j = json.loads(body)
        except ValueError:
            return False, "200 pero el cuerpo no es JSON"
        if j.get("status") == "ok" and j.get("db") == "up":
            return True, "200 ok db=up"
        return False, f"200 pero status={j.get('status')} db={j.get('db')}"
    return (200 <= code < 400), (f"HTTP {code}" if code else body[:100])


def check_target(name: str, url: str, tries: int, delay: float, get=fetch, sleep=time.sleep) -> dict:
    last = "sin intentos"
    for i in range(1, tries + 1):
        code, body = get(url)
        ok, why = healthy(name, code, body)
        last = why if ok or code else f"sin respuesta ({body[:100]})"
        if ok:
            return {"name": name, "url": url, "ok": True, "attempts": i, "detail": last}
        if i < tries:
            sleep(delay)
    return {"name": name, "url": url, "ok": False, "attempts": tries, "detail": last}


def parse_targets(spec: str) -> list[tuple[str, str]]:
    return [tuple(p.split("=", 1)) for p in spec.split(",") if "=" in p]  # type: ignore[misc]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="escribe el resultado en JSON")
    ap.add_argument("--dry-run", action="store_true", help="sin esperas entre intentos")
    a = ap.parse_args(argv)
    tries = int(os.environ.get("VIGILANTE_TRIES", "3"))
    delay = 0.0 if a.dry_run else float(os.environ.get("VIGILANTE_DELAY", "10"))
    results = [check_target(n, u, tries, delay) for n, u in parse_targets(os.environ.get("VIGILANTE_TARGETS", DEFAULT_TARGETS))]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    failed = [r for r in results if not r["ok"]]
    for r in results:
        print(f"{'✅' if r['ok'] else '❌'} {r['name']} {r['url']} · {r['detail']} · intento {r['attempts']}/{tries}")
    if a.out:
        with open(a.out, "w") as f:
            json.dump({"at": now, "ok": not failed, "results": results}, f, indent=1)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
