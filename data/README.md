# Datos

Los datos **no se versionan** en este repositorio.

## Fuente

Censo Educativo, ESCALE, Ministerio de Educación del Perú (acceso abierto). Descarga los años disponibles de las bases de matrícula y de retiro (o situación de matrícula) por distrito y nivel, y guárdalas en `data/raw/`.

## Esquema que espera el código

`src/build_panel.py` espera una tabla ya armonizada con estas columnas:

| Columna | Descripción |
| --- | --- |
| `ubigeo` | Código del distrito |
| `departamento` | Departamento (bloque de validación) |
| `anio` | Año del censo |
| `nivel` | `primaria` o `secundaria` |
| `matricula` | Matrícula total del distrito en el nivel y el año |
| `retirados` | Estudiantes retirados en el mismo año |

Columnas opcionales de contexto, si se obtienen: `ruralidad`, `pobreza`, `lengua`, `region_natural`.

## Archivos que se usan (verificado con 2023)

Fuente: https://escale.minedu.gob.pe/uee → A. Censo Educativo → carpeta del año. Los archivos se descargan a mano desde el navegador (el sitio exige una verificación anti-robots, no se automatiza).

| Archivo (2023) | Uso |
| --- | --- |
| `52_Resultados_2023.zip` (`Resultados_2023.dbf`) | Retirados y situación del ejercicio por colegio. Es la fuente de `matricula` y `retirados` |
| `00 Diccionario de Datos CE 2023 Resultados.pdf` | Define cuadros y códigos |
| `00_Padron.zip` | Lista de servicios educativos (contexto opcional) |
| `01_Matricula01.zip` a `03_Matricula03.zip` | Matrícula detallada (no necesarios para la tasa de retiro) |

Para otros años, el número de prefijo del zip y los campos pueden cambiar: revisa el diccionario del año.

## Cómo se construye el panel

```bash
pip install -r requirements.txt
python src/load_censo.py --raw data/raw --out data/processed/panel_raw.parquet
python src/load_censo.py --raw data/raw --build    # con 2 o más años, genera panel.parquet con rezagos
```

Reglas aplicadas por `src/load_censo.py`:

- Cédulas 3BP (primaria) y 3BS (secundaria).
- Cuadro C101: `retirados` = situación `06`; `matricula` = suma de todas las situaciones (supuesto propio, pendiente de validar con el asesor).
- Cuadro C102 (retirados por motivo): su total debe coincidir con C101/06; el script cuenta las filas donde no coincide.
- `ubigeo` = `CODGEO`; `departamento` = primeros 2 dígitos.
- `ruralidad` = proporción de la matrícula en servicios con `AREA_CENSO = 2` (rural; codificación 1 urbana, 2 rural según el diccionario 2017, a confirmar para otros años).
- `prop_imputado` = proporción de la matrícula en servicios con datos imputados; se guarda como control de calidad y no entra como predictor.

## Validación con el año 2023

Con `Resultados_2023`: 1 887 distritos con primaria y 1 843 con secundaria; 21 822 retirados en primaria y 40 021 en secundaria (tasas de 0,56 % y 1,34 %); el total C101 coincide con C102 en todos los colegios. Los retiros son los reportados por el director al 30/11, por lo que subestiman la deserción real.

Problemas a resolver antes de modelar: tasas distritales iguales a 0 en el 48 % de los distritos de primaria y el 32 % de los de secundaria (empates en el quintil superior), distritos con matrícula muy baja (118 combinaciones con menos de 30 alumnos) y pocos años descargados.

## Pendiente

- Descargar `Resultados` de los demás años (objetivo: 2015–2024) y verificar nombres de campos y cuadros de cada uno.
- Contexto adicional (pobreza, lengua materna): fuentes del INEI por definir.
- Fijar el mínimo de matrícula por distrito-nivel y revisar la definición de alto riesgo con el asesor.
- Documentar aquí la fecha de descarga de cada archivo.
