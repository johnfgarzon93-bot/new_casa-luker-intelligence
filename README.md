# Casa Luker Intelligence – portal modular

```
app.py                         ← entrada (Streamlit corre este archivo)
core/
  registry.py                  ← ÁREAS Y MÓDULOS: aquí se agrega todo lo nuevo
  theme.py                     ← colores y estilos (CSS)
  ui.py                        ← encabezado, migas de pan, "próximamente", pie
  datos.py                     ← lectura de datos compartida
views/
  inicio.py                    ← panel inicial con las tarjetas
  calidad/temperatura.py       ← el reporte de temperatura (antes app.py)
  calidad/inspecciones.py      ← próximamente
  logistica/chiller.py         ← próximamente
  estrategia/informes.py       ← próximamente
data/chart_reconstruction.csv  ← lo genera actualizar_datos.py
.streamlit/config.toml
requirements.txt
```

## Agregar un módulo
1. En `core/registry.py`, agrega `Modulo('id', 'Título', ':material/icono:', 'Descripción')` dentro del área.
2. Crea `views/<area>/<id>.py`.
3. Cuando esté listo, quita `activo=False`.

## Actualizar datos de temperatura
Corre `actualizar_datos.py` y sube `salida/chart_reconstruction.csv` a `data/chart_reconstruction.csv`.
