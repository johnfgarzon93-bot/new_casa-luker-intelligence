# Manual – Inspecciones (Casa Luker Intelligence)

## Uso semanal (lo único que hay que hacer)
1. **Cajas**: en Drive › `Inspecciones/Cajas`, crear carpeta de la semana (`2026-S50`) y subir fotos, videos e informes.
2. **BPA bodega**: en Drive › `Inspecciones/BPA Bodega`, crear carpeta de la semana (`2026-S50`) y dejar el Excel F-052 diligenciado.
3. Listo. El portal lo muestra solo en máx. 5 minutos (o botón **↻ Actualizar carpetas**).

Nombres de carpeta aceptados: `2026-S50`, `Semana 50 2026`, `2026-12-09`, `09-12-2026`. Si la fecha del Excel está vacía se usa la de la carpeta.
El Excel debe conservar las columnas del F-052 (PROGRAMA, CRITERIO, RESULTADO, OBSERVACIÓN, causa, acción, responsable, entregable, fecha de cumplimiento).
Recomendado: añadir columnas **ESTADO** y **FECHA DE CIERRE**; el portal las detecta solas y marca los hallazgos como Cerrados.

## Cómo calcula
- Cumplimiento por programa = criterios evaluados/aplicables − 20% por Crítica − 10% por Mayor − 5% por Menor. "No aplica" se excluye.
- Estado: Cerrado (si hay fecha de cierre o estado cerrado), Vencido (fecha de cumplimiento pasada), Abierto.
- Recurrencia: mismo criterio con NC en semanas anteriores. "Cerrados": NC de la semana anterior que ahora es Conforme.

## Configuración única (Google Drive)
1. Google Cloud Console › crear proyecto › habilitar **Google Drive API**.
2. IAM › Cuentas de servicio › crear › Claves › Agregar clave JSON (se descarga un .json).
3. En Drive, compartir las carpetas `Cajas` y `BPA Bodega` con el correo de la cuenta de servicio (…@….iam.gserviceaccount.com) como **Lector**.
4. Streamlit Cloud › app › Settings › Secrets, pegar:

```toml
[codigos]
inspecciones = "CODIGO-QUE-ELIJAN"

[inspecciones]
drive_carpeta_cajas = "https://drive.google.com/drive/folders/XXXX"
drive_carpeta_bpa   = "https://drive.google.com/drive/folders/YYYY"

[gcp_service_account]
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "...@....iam.gserviceaccount.com"
client_id = "..."
token_uri = "https://oauth2.googleapis.com/token"
```
(Copiar cada valor del .json. Nunca subir el .json a GitHub.)

Sin Drive configurado, el portal lee `data/inspecciones/` del repositorio y permite subir el Excel a mano para verlo.

## Traspaso (antes del 15-dic-2026)
- Mover las carpetas a una **unidad compartida** de la empresa (siguen funcionando si se comparten con la cuenta de servicio).
- Transferir el repositorio GitHub y la app de Streamlit a una cuenta de la empresa; dejar el proyecto de Google Cloud con un dueño de la empresa.
- Cambiar el código de acceso en Secrets cuando cambie el equipo.
