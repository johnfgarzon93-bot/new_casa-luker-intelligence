"""
Carpetas de inspecciones: lee Google Drive (si esta configurado) o, como respaldo, la carpeta del repositorio.

Configuracion en Streamlit > Settings > Secrets (ver MANUAL_INSPECCIONES.md):

    [inspecciones]
    drive_carpeta_cajas = "https://drive.google.com/drive/folders/XXXX"   # carpeta madre de Cajas
    drive_carpeta_bpa   = "https://drive.google.com/drive/folders/YYYY"   # carpeta madre de BPA Bodega

    [gcp_service_account]
    type = "service_account"
    ...  (contenido del JSON de la cuenta de servicio)

Estructura esperada (en Drive o en data/inspecciones/ del repositorio):
    Cajas/       2026-S49/  fotos, videos, PDF, informes...
    BPA Bodega/  2026-S49/  F052_2026-12-02.xlsx
El nombre de la carpeta semanal puede ser "2026-S49", "Semana 49 2026" o una fecha ("2026-12-02").

Carga desde el portal (opcion recomendada): el boton "Cargar inspeccion" guarda los archivos en el repositorio de
GitHub (data/inspecciones/<cajas|bpa>/<lunes AAAA-MM-DD>/). Necesita en Secrets:

    [github]
    token  = "github_pat_..."     # token con permiso Contents: Read and write sobre este repositorio
    repo   = "usuario/new_casa-luker-intelligence"
    branch = "main"
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
import re
import time

import requests
import streamlit as st

from core.bpa import semana_desde_texto
from core.datos import RAIZ

CARPETA_REPO = RAIZ / 'data' / 'inspecciones'
MIME_CARPETA = 'application/vnd.google-apps.folder'
MIME_SHEET = 'application/vnd.google-apps.spreadsheet'
XLSX = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


@dataclass
class Archivo:
    nombre: str
    tipo: str                 # imagen, video, pdf, excel, word, presentacion, carpeta, otro
    origen: str               # drive | repo
    ref: str                  # id de Drive o ruta local
    tamano: int = 0
    modificado: datetime | None = None
    link: str = ''
    mime: str = ''
    sha: str = ''
    miniatura: str = ''   # thumbnailLink de Drive (imagen liviana)


@dataclass
class Carpeta:
    nombre: str
    fecha: date | None
    origen: str
    link: str = ''
    archivos: list = field(default_factory=list)


def _tipo(nombre: str, mime: str = '') -> str:
    n, m = nombre.lower(), mime or ''
    if m == MIME_CARPETA:
        return 'carpeta'
    if m == MIME_SHEET or n.endswith(('.xlsx', '.xlsm', '.xls', '.csv')):
        return 'excel'
    if m.startswith('image/') or n.endswith(('.jpg', '.jpeg', '.png', '.heic', '.webp', '.gif')):
        return 'imagen'
    if m.startswith('video/') or n.endswith(('.mp4', '.mov', '.avi', '.m4v', '.webm')):
        return 'video'
    if 'pdf' in m or n.endswith('.pdf'):
        return 'pdf'
    if 'document' in m or n.endswith(('.doc', '.docx')):
        return 'word'
    if 'presentation' in m or n.endswith(('.ppt', '.pptx')):
        return 'presentacion'
    return 'otro'


# ------------------------------------------------------------------ configuracion
def _secretos(seccion: str) -> dict:
    try:
        # Clave de la cuenta de servicio pegada como JSON en Secrets: seccion [gcp], campo json
        if seccion == 'gcp_service_account' and 'gcp_service_account' not in st.secrets and 'gcp' in st.secrets:
            import json
            return json.loads(st.secrets['gcp']['json'])
        return dict(st.secrets.get(seccion, {}))
    except Exception as e:
        if seccion == 'gcp_service_account':
            st.warning(f'No se pudo leer la clave de Google en Secrets ([gcp] json): {type(e).__name__}: {str(e)[:150]}')
        return {}


def _id_carpeta(valor: str) -> str:
    m = re.search(r'folders/([A-Za-z0-9_-]+)', valor or '') or re.search(r'[?&]id=([A-Za-z0-9_-]+)', valor or '')
    return m.group(1) if m else (valor or '').strip()


def carpeta_drive(clave: str) -> str:
    """'cajas' o 'bpa' -> id de la carpeta madre en Drive ('' si no esta configurada)."""
    return _id_carpeta(_secretos('inspecciones').get(f'drive_carpeta_{clave}', ''))


def drive_configurado(clave: str) -> bool:
    return bool(carpeta_drive(clave) and _secretos('gcp_service_account'))


# ------------------------------------------------------------------ Google Drive (API REST con cuenta de servicio)
_token_cache = {'token': None, 'vence': 0}


def _token() -> str:
    if _token_cache['token'] and time.time() < _token_cache['vence'] - 120:
        return _token_cache['token']
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account
    cred = service_account.Credentials.from_service_account_info(
        _secretos('gcp_service_account'), scopes=['https://www.googleapis.com/auth/drive.readonly'])
    cred.refresh(Request())
    _token_cache.update(token=cred.token, vence=time.time() + 3300)
    return cred.token


def _api(ruta: str, **params):
    r = requests.get(f'https://www.googleapis.com/drive/v3/{ruta}', params=params,
                     headers={'Authorization': f'Bearer {_token()}'}, timeout=30)
    r.raise_for_status()
    return r


def _listar_drive(carpeta_id: str) -> list:
    archivos, pagina = [], None
    while True:
        j = _api('files', q=f"'{carpeta_id}' in parents and trashed=false", pageSize=1000, pageToken=pagina,
                 fields='nextPageToken,files(id,name,mimeType,size,modifiedTime,webViewLink,thumbnailLink)',
                 supportsAllDrives='true', includeItemsFromAllDrives='true', orderBy='name').json()
        for f in j.get('files', []):
            archivos.append(Archivo(nombre=f['name'], tipo=_tipo(f['name'], f['mimeType']), origen='drive', ref=f['id'],
                                    tamano=int(f.get('size') or 0), mime=f['mimeType'], link=f.get('webViewLink', ''), miniatura=f.get('thumbnailLink', ''),
                                    modificado=datetime.fromisoformat(f['modifiedTime'].replace('Z', '+00:00'))))
        pagina = j.get('nextPageToken')
        if not pagina:
            return archivos


def _listar_drive_todo(carpeta_id: str, ruta: str = '', nivel: int = 0) -> list:
    """Carpeta semanal con sus subcarpetas (cliente / lote / ...), leidas en paralelo. Las subcarpetas de primer nivel
    se conservan como enlaces y cada archivo se nombra con su ruta, ej. 'Dincer / 9900318984 / IMG_2995.JPG'."""
    from concurrent.futures import ThreadPoolExecutor
    hijos = _listar_drive(carpeta_id)
    salida = [a for a in hijos if a.tipo == 'carpeta' and nivel == 0]
    for a in hijos:
        if a.tipo != 'carpeta':
            a.nombre = ruta + a.nombre
            salida.append(a)
    subs = [a for a in hijos if a.tipo == 'carpeta'] if nivel < 5 else []
    if subs:
        with ThreadPoolExecutor(max_workers=6) as ex:
            for r in ex.map(lambda s: _listar_drive_todo(s.ref, f'{ruta}{s.nombre.strip()} / ', nivel + 1), subs):
                salida += r
    return salida


# ------------------------------------------------------------------ GitHub (carga desde el portal)
GH_API = 'https://api.github.com'


def github_cfg() -> dict:
    g = _secretos('github')
    return {'token': g.get('token', ''), 'repo': g.get('repo', ''), 'branch': g.get('branch', 'main')}


def github_configurado() -> bool:
    g = github_cfg()
    return bool(g['token'] and g['repo'])


def _gh(metodo: str, ruta: str, raw=False, **kw):
    g = github_cfg()
    h = {'Authorization': f"Bearer {g['token']}", 'X-GitHub-Api-Version': '2022-11-28',
         'Accept': 'application/vnd.github.raw' if raw else 'application/vnd.github+json'}
    r = requests.request(metodo, f"{GH_API}/repos/{g['repo']}/contents/{ruta}", headers=h, timeout=60, **kw)
    return r


def _ruta_gh(clave: str) -> str:
    return f"data/inspecciones/{'cajas' if clave == 'cajas' else 'bpa'}"


def _listar_github(ruta: str) -> list:
    r = _gh('GET', ruta, params={'ref': github_cfg()['branch']})
    if r.status_code == 404:
        return []
    r.raise_for_status()
    salida = []
    for f in sorted(r.json(), key=lambda x: x['name']):
        if f['name'].startswith(('.', '~$')) or f['name'].lower() in ('readme.md', 'leeme.txt'):
            continue
        es_dir = f['type'] == 'dir'
        salida.append(Archivo(nombre=f['name'], tipo='carpeta' if es_dir else _tipo(f['name']), origen='github', ref=f['path'],
                              tamano=int(f.get('size') or 0), sha=f.get('sha', ''), link=f.get('html_url', '')))
    return salida


def subir(clave: str, lunes_semana: date, nombre: str, datos: bytes, mensaje: str = '') -> None:
    """Guarda (o reemplaza) un archivo en data/inspecciones/<clave>/<AAAA-MM-DD>/ del repositorio."""
    import base64
    nombre = re.sub(r'[^\w.\- ()áéíóúñÁÉÍÓÚÑ]', '_', nombre).strip()
    ruta = f"{_ruta_gh(clave)}/{lunes_semana.isoformat()}/{nombre}"
    previo = _gh('GET', ruta, params={'ref': github_cfg()['branch']})
    cuerpo = {'message': mensaje or f'Inspeccion {clave} semana {lunes_semana}: {nombre}',
              'content': base64.b64encode(datos).decode(), 'branch': github_cfg()['branch']}
    if previo.status_code == 200:
        cuerpo['sha'] = previo.json().get('sha')
    r = _gh('PUT', ruta, json=cuerpo)
    if r.status_code not in (200, 201):
        raise RuntimeError(f'GitHub respondió {r.status_code}: {r.text[:200]}')


def borrar(ruta: str, sha: str, mensaje: str = '') -> None:
    r = _gh('DELETE', ruta, json={'message': mensaje or f'Elimina {ruta}', 'sha': sha, 'branch': github_cfg()['branch']})
    if r.status_code not in (200, 204):
        raise RuntimeError(f'GitHub respondió {r.status_code}: {r.text[:200]}')


def limpiar_cache():
    semanas.clear()
    contenido.clear()


# ------------------------------------------------------------------ miniaturas (fotos livianas para la galeria)
def _bajar_miniatura(url: str, tam: int) -> bytes:
    if not url:
        return b''
    try:
        r = requests.get(re.sub(r'=s\d+$', f'=s{tam}', url), headers={'Authorization': f'Bearer {_token()}'}, timeout=20)
        return r.content if r.ok and r.headers.get('content-type', '').startswith('image') else b''
    except Exception:
        return b''


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=300)
def miniaturas(pares: tuple, tam: int = 480) -> dict:
    """pares = ((id, thumbnailLink), ...) -> {id: bytes}. Se bajan en paralelo (~30 KB cada una en vez de ~4 MB)."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=12) as ex:
        datos = list(ex.map(lambda p: _bajar_miniatura(p[1], tam), pares))
    return {ref: dat for (ref, _), dat in zip(pares, datos)}


# ------------------------------------------------------------------ repositorio (respaldo)
def _listar_repo(ruta: Path) -> list:
    if not ruta.is_dir():
        return []
    salida = []
    for p in sorted(ruta.iterdir()):
        if p.name.startswith(('.', '~$')) or p.name.lower() in ('readme.md', 'leeme.txt'):
            continue
        salida.append(Archivo(nombre=p.name, tipo='carpeta' if p.is_dir() else _tipo(p.name), origen='repo', ref=str(p),
                              tamano=0 if p.is_dir() else p.stat().st_size,
                              modificado=datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc)))
    return salida


# ------------------------------------------------------------------ API publica
@st.cache_data(ttl=1800, show_spinner=False)
def semanas(clave: str) -> tuple:
    """Carpetas semanales de 'cajas' o 'bpa', de la mas reciente a la mas antigua.
    Devuelve (lista de Carpeta, origen, mensaje de error o '')."""
    error = ''
    if drive_configurado(clave):
        try:
            madre = carpeta_drive(clave)
            hijos = _listar_drive(madre)
            carpetas = []
            sueltos = [a for a in hijos if a.tipo != 'carpeta']
            from concurrent.futures import ThreadPoolExecutor
            subs = [a for a in hijos if a.tipo == 'carpeta']
            listar = _listar_drive_todo   # con subcarpetas (ej. BPA / Soportes)
            with ThreadPoolExecutor(max_workers=8) as ex:   # todas las semanas a la vez
                contenidos = list(ex.map(lambda c: listar(c.ref), subs))
            for c, arch in zip(subs, contenidos):
                carpetas.append(Carpeta(c.nombre, semana_desde_texto(c.nombre) or c.modificado.date(), 'drive', c.link, arch))
            for a in sueltos:   # archivo suelto en la carpeta madre (ej. F-052_Inspeccion_BPA_2026-11-23.xlsx): una semana por archivo
                carpetas.append(Carpeta(a.nombre, semana_desde_texto(a.nombre) or a.modificado.date(), 'drive', a.link, [a]))
            return _ordenar(carpetas), 'drive', ''
        except Exception as e:
            error = f'{type(e).__name__}: {e}'
    if github_configurado():
        try:
            carpetas = []
            for c in _listar_github(_ruta_gh(clave)):
                if c.tipo == 'carpeta':
                    carpetas.append(Carpeta(c.nombre, semana_desde_texto(c.nombre), 'github', c.link, _listar_github(c.ref)))
                else:
                    carpetas.append(Carpeta(c.nombre, semana_desde_texto(c.nombre), 'github', '', [c]))
            return _ordenar(carpetas), 'github', error
        except Exception as e:
            error = (error + ' | ' if error else '') + f'GitHub {type(e).__name__}: {e}'
    base = CARPETA_REPO / ('cajas' if clave == 'cajas' else 'bpa')
    carpetas = []
    for c in _listar_repo(base):
        if c.tipo == 'carpeta':
            carpetas.append(Carpeta(c.nombre, semana_desde_texto(c.nombre) or c.modificado.date(), 'repo', '',
                                    _listar_repo(Path(c.ref))))
        else:
            carpetas.append(Carpeta(c.nombre, semana_desde_texto(c.nombre) or c.modificado.date(), 'repo', '', [c]))
    return _ordenar(carpetas), 'repo', error


def _ordenar(carpetas):
    return sorted(carpetas, key=lambda c: (c.fecha or date.min, c.nombre), reverse=True)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=60)
def contenido(origen: str, ref: str, mime: str = '', modificado: str = '') -> bytes:
    """Bytes de un archivo (Drive o repo). 'modificado' solo sirve para renovar la cache si el archivo cambia."""
    if origen == 'repo':
        return Path(ref).read_bytes()
    if origen == 'github':
        r = _gh('GET', ref, raw=True, params={'ref': github_cfg()['branch']})
        r.raise_for_status()
        return r.content
    if mime == MIME_SHEET:
        return _api(f'files/{ref}/export', mimeType=XLSX).content
    return _api(f'files/{ref}', alt='media', supportsAllDrives='true').content
