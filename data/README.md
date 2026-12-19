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

## Pendiente

- Verificar que las bases abiertas permitan calcular `retirados` y `matricula` por distrito y nivel.
- Armonizar los rubros que cambian entre años del censo y guardar el panel en `data/processed/panel.parquet`.
- Documentar aquí la fecha de descarga y la URL exacta de cada archivo.
