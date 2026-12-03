"""Comando de la Parte A: genera resultados.json y RESULTADOS.md.

Uso:
    docker compose run --rm backend python scripts/resultados.py
"""

from __future__ import annotations

from app.parte_a import main

if __name__ == "__main__":
    raise SystemExit(main())
