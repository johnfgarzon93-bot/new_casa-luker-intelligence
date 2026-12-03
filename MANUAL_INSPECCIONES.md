# Manual – Inspecciones (Casa Luker Intelligence)

Portal: https://casa-luker-intelligence.streamlit.app → Calidad › Inspecciones (pide código de acceso).

## Uso semanal (lo único que hay que hacer)
Las inspecciones se organizan por **semana laboral (lunes a viernes)**, desde la semana del 23 al 27 nov 2026.

**BPA bodega**
1. Diligenciar el Excel F-052 de la semana (copiar el de la semana anterior y actualizarlo).
2. Portal → 🏭 Inspección BPA bodega → **➕ Cargar inspección de la semana**.
3. Elegir la semana (por defecto la actual), subir el Excel. El portal valida el formato y muestra un resumen.
4. **💾 Guardar en el portal**. El informe aparece al instante. Si la semana ya tenía Excel, se reemplaza.

**Cajas**
1. Portal → 📦 Inspección cajas → **➕ Cargar inspección de la semana**.
2. Elegir la semana y subir fotos, PDF/Word/Excel y videos cortos (máx. 25 MB por archivo).
3. Videos pesados: dejarlos en SharePoint/Teams y pegar el link en el recuadro de links (`Título | link`).
4. **💾 Guardar en el portal**. Los archivos nuevos se suman a los de esa semana.

Las semanas sin inspección aparecen en el selector con "⚠ sin inspección".

## Reglas del Excel F-052
El portal busca los encabezados por nombre; se pueden agregar/quitar filas, programas o columnas y cambiar el nombre de la hoja.
Debe mantenerse:
- Columnas que empiecen por **PROGRAMA**, **RESULTADO** y **Qué debe evaluar…** (criterio).
- RESULTADO solo con: **Conforme / Mayor / Menor / Crítico / No aplica**.
Opcionales (si existen se usan): Observación, Análisis de causa, Acción, Responsable, Entregable, Fecha de cumplimiento,
**Estado**, **Fecha de cierre** (marcan las NC como cerradas) y **Hallazgo** (título corto de la tarjeta).
Celdas opcionales arriba de la tabla: "Nombre del evaluador", "Fecha de evaluación", "Semana del".

## Cómo calcula
- Conformidad simple = conformes / criterios aplicables ("No aplica" excluido).
- Cumplimiento ponderado por programa = 100% − 20% por Crítica − 10% por Mayor − 5% por Menor (regla del formato).
- Estado: Cerrado (estado "cerrado" o fecha de cierre), Vencido (pasó la fecha de cumplimiento), Abierto.
- Recurrencia: mismo criterio con NC en semanas anteriores. "Cerrados": NC de la semana anterior que ahora es Conforme.
- Frentes: agrupación automática por palabras clave (puertas, agua, segregación, almacenamiento, limpieza, mantenimiento).

## Configuración única (Streamlit › app › Settings › Secrets)
```toml
[codigos]
inspecciones = "CODIGO-DE-ACCESO"

[inspecciones]
inicio = "2026-11-23"          # primera semana de inspecciones

[github]
token  = "github_pat_XXXX"
repo   = "johnfgarzon93-bot/new_casa-luker-intelligence"
branch = "main"
```
### Crear el token de GitHub (5 min)
1. GitHub → foto de perfil → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Nombre: `portal-inspecciones`. Expiration: la máxima permitida (anotar la fecha para renovarlo).
3. Repository access: **Only select repositories** → `new_casa-luker-intelligence`.
4. Permissions → Repository permissions → **Contents: Read and write**.
5. Generate token → copiarlo (empieza por `github_pat_`) y pegarlo en Secrets. Nunca subirlo al repositorio.

Los archivos quedan en `data/inspecciones/bpa/AAAA-MM-DD/` y `data/inspecciones/cajas/AAAA-MM-DD/` (fecha = lunes de la semana).

## Si algo falla
- "Modo solo lectura": falta o venció el token → crear uno nuevo y pegarlo en Secrets.
- Aviso amarillo "No se pudo leer…": el Excel cambió un encabezado clave; revisar las reglas del F-052.
- Botón **↻ Actualizar** recarga los datos.

## Traspaso (antes del 15-dic-2026)
- Transferir el repositorio de GitHub y la app de Streamlit a una cuenta de la empresa y crear un token nuevo con esa cuenta.
- Mover las carpetas de OneDrive personal (BPA, Quality Inspections) a un SharePoint/Teams del equipo.
- Cambiar el código de acceso cuando cambie el equipo.
