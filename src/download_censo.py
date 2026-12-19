"""Guía para obtener los datos del Censo Educativo (ESCALE, Minedu).

No descarga nada automáticamente: las URL de ESCALE cambian y no se asumen aquí.
Cuando las confirmes, registra la URL y la fecha de descarga en data/README.md.
"""
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    print("Descarga manualmente las bases del Censo Educativo (ESCALE, Minedu) y guárdalas en:")
    print(f"  {RAW}")
    print("Luego armoniza los rubros y construye el panel con src/build_panel.py.")
    print("Esquema esperado: ver data/README.md")
    existentes = sorted(p.name for p in RAW.iterdir() if p.is_file() and p.name != ".gitkeep")
    print(f"Archivos actuales en data/raw: {existentes or 'ninguno'}")


if __name__ == "__main__":
    main()
