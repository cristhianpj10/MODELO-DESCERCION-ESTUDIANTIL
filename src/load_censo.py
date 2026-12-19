"""Lectura de los archivos reales del Censo Educativo (ESCALE) y armado del panel.

Entrada: archivos `Resultados_AAAA.dbf` (o el zip que los contiene) guardados en data/raw/.
Salida: tabla distrito-año-nivel con las columnas que espera build_panel.py.

Qué hace, según el diccionario "Resultados" del Censo Educativo 2023:
  - Cédulas 3BP (primaria) y 3BS (secundaria).
  - Cuadro C101: situación del ejercicio educativo por grado y sexo.
      TIPDATO 06 = retirados. La matrícula se toma como la suma de todas las
      situaciones del cuadro (supuesto propio, pendiente de validar con el asesor).
  - Cuadro C102: retirados por motivo. Su total debe coincidir con C101/06.
  - El ubigeo viene en la propia tabla (CODGEO); el departamento son sus 2 primeros dígitos.

Verificado solo con el año 2023. Los años anteriores pueden usar otros nombres de
archivo, campos o cuadros: revisa el diccionario de cada año antes de usarlos.

Uso:
    python src/load_censo.py --raw data/raw --out data/processed/panel_raw.parquet
    python src/load_censo.py --raw data/raw --build   # además aplica build_panel
"""
from __future__ import annotations

import argparse
import re
import tempfile
import zipfile
from pathlib import Path

import pandas as pd

NIVELES = {"3BP": "primaria", "3BS": "secundaria"}
DCOLS = [f"D{i:02d}" for i in range(1, 13)]
COD_RETIRADOS = "06"
NEEDED = {"COD_MOD", "ANEXO", "NROCED", "CUADRO", "TIPDATO", "CODGEO", "AREA_CENSO", *DCOLS}


def _read_dbf(path: Path) -> pd.DataFrame:
    from dbfread import DBF  # pip install dbfread

    return pd.DataFrame(iter(DBF(str(path), encoding="latin1", char_decode_errors="replace")))


def find_resultados(raw_dir: Path) -> dict[int, Path]:
    """Busca Resultados_AAAA.dbf o *Resultados*AAAA*.zip en raw_dir (recursivo)."""
    found: dict[int, Path] = {}
    for p in sorted(raw_dir.rglob("*")):
        m = re.search(r"resultados?[_ -]*(\d{4})", p.name, flags=re.I)
        if m and p.suffix.lower() in {".dbf", ".zip"}:
            year = int(m.group(1))
            if year not in found or p.suffix.lower() == ".dbf":
                found[year] = p
    return found


def read_year(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".zip":
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(path) as z:
            dbfs = [n for n in z.namelist() if n.lower().endswith(".dbf")]
            if not dbfs:
                raise ValueError(f"{path.name} no contiene un .dbf")
            z.extract(dbfs[0], tmp)
            return _read_dbf(Path(tmp) / dbfs[0])
    return _read_dbf(path)


def year_to_rows(df: pd.DataFrame, anio: int) -> pd.DataFrame:
    """De la tabla de resultados de un año a filas distrito-nivel."""
    missing = NEEDED - set(df.columns)
    if missing:
        raise ValueError(f"Año {anio}: faltan columnas {sorted(missing)}. Revisa el diccionario de ese año.")
    x = df[df["NROCED"].isin(NIVELES) & df["CUADRO"].isin(["C101", "C102"])].copy()
    for c in DCOLS:
        x[c] = pd.to_numeric(x[c], errors="coerce").fillna(0)
    x["total"] = x[DCOLS].sum(axis=1)

    c101 = x[x["CUADRO"] == "C101"]
    # Una fila por servicio educativo: matrícula = suma de todas las situaciones; retirados = TIPDATO 06
    key = ["COD_MOD", "ANEXO", "NROCED"]
    mat = c101.groupby(key)["total"].sum().rename("matricula")
    ret = c101[c101["TIPDATO"] == COD_RETIRADOS].groupby(key)["total"].sum().rename("retirados")
    ret102 = x[x["CUADRO"] == "C102"].groupby(key)["total"].sum().rename("retirados_c102")
    svc = pd.concat([mat, ret, ret102], axis=1).fillna(0).reset_index()

    geo = c101.drop_duplicates(key)[key + ["CODGEO", "AREA_CENSO"] + (["IMPUTADO"] if "IMPUTADO" in c101 else [])]
    svc = svc.merge(geo, on=key, how="left")
    svc["rural_mat"] = svc["matricula"].where(svc["AREA_CENSO"].astype(str) == "2", 0)
    if "IMPUTADO" in svc:
        svc["imput_mat"] = svc["matricula"].where(~svc["IMPUTADO"].astype(str).str.startswith("1"), 0)
    else:
        svc["imput_mat"] = 0

    g = svc.groupby(["CODGEO", "NROCED"]).agg(
        matricula=("matricula", "sum"),
        retirados=("retirados", "sum"),
        retirados_c102=("retirados_c102", "sum"),
        rural_mat=("rural_mat", "sum"),
        imput_mat=("imput_mat", "sum"),
        n_servicios=("COD_MOD", "count"),
    ).reset_index()
    out = pd.DataFrame(
        {
            "ubigeo": g["CODGEO"].astype(str).str.zfill(6),
            "departamento": g["CODGEO"].astype(str).str.zfill(6).str[:2],
            "anio": anio,
            "nivel": g["NROCED"].map(NIVELES),
            "matricula": g["matricula"].astype(int),
            "retirados": g["retirados"].astype(int),
            "ruralidad": (g["rural_mat"] / g["matricula"].where(g["matricula"] > 0)).fillna(0.0),
            "prop_imputado": (g["imput_mat"] / g["matricula"].where(g["matricula"] > 0)).fillna(0.0),
            "n_servicios": g["n_servicios"],
            "ret_c102_distinto": (g["retirados"] != g["retirados_c102"]).astype(int),
        }
    )
    return out


def load_all(raw_dir: Path) -> pd.DataFrame:
    files = find_resultados(raw_dir)
    if not files:
        raise SystemExit(f"No encontré archivos Resultados_AAAA en {raw_dir}. Ver data/README.md.")
    parts = []
    for year, path in sorted(files.items()):
        print(f"Leyendo {year}: {path.name}")
        parts.append(year_to_rows(read_year(path), year))
    return pd.concat(parts, ignore_index=True)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(root / "data" / "raw"))
    ap.add_argument("--out", default=str(root / "data" / "processed" / "panel_raw.parquet"))
    ap.add_argument("--build", action="store_true", help="aplica build_panel y guarda panel.parquet")
    args = ap.parse_args()

    raw = load_all(Path(args.raw))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    raw.to_parquet(args.out, index=False)
    bad = int(raw["ret_c102_distinto"].sum())
    print(f"{len(raw)} filas distrito-nivel-año; años: {sorted(raw['anio'].unique())}")
    print(f"Filas donde retirados C101 != total C102: {bad}")
    print(f"Guardado: {args.out}")
    if args.build:
        import sys

        sys.path.insert(0, str(Path(__file__).parent))
        from build_panel import build_panel

        if raw["anio"].nunique() < 2:
            raise SystemExit("build_panel necesita al menos 2 años (usa rezagos).")
        panel = build_panel(raw)
        dest = Path(args.out).with_name("panel.parquet")
        panel.to_parquet(dest, index=False)
        print(f"Panel con rezagos: {len(panel)} filas -> {dest}")


if __name__ == "__main__":
    main()
