"""
Mapa del portal: areas y modulos.

Para agregar un modulo nuevo:
  1. Agrega una linea Modulo(...) en el area que corresponda (o un Area nueva).
  2. Crea el archivo  views/<id_area>/<id_modulo>.py
     (mientras no este listo, puede tener solo:  from core import ui; ui.proximamente(...)  )
Nada mas: el inicio, el menu y las rutas se generan solos a partir de esta lista.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Modulo:
    id: str            # nombre del archivo, sin .py
    titulo: str
    icono: str         # icono Material: https://fonts.google.com/icons  (formato ":material/nombre:")
    descripcion: str
    activo: bool = True


@dataclass(frozen=True)
class Area:
    id: str            # nombre de la carpeta dentro de views/
    titulo: str
    descripcion: str
    color: str         # color de acento de la tarjeta
    modulos: tuple = field(default_factory=tuple)


AREAS = (
    Area('calidad', 'Calidad',
         'Control de condiciones de almacenamiento y cumplimiento de estándares.',
         '#59dfd0',
         (Modulo('temperatura', 'Temperatura', ':material/thermostat:',
                 'Chiller vs. objetivo 18–20 °C y clima de Londres'),
          Modulo('inspecciones', 'Inspecciones', ':material/fact_check:',
                 'Registro y seguimiento de inspecciones de calidad', activo=False))),
    Area('logistica', 'Logística',
         'Operación de almacenamiento, inventario y movimiento de producto.',
         '#71aaf2',
         (Modulo('chiller', 'Chiller', ':material/ac_unit:',
                 'Operación y capacidad del chiller', activo=False),)),
    Area('estrategia', 'Estrategia',
         'Visión consolidada para la toma de decisiones.',
         '#f1b94e',
         (Modulo('informes', 'Informes alto nivel', ':material/insights:',
                 'Resumen ejecutivo de todas las áreas', activo=False),)),
)

PAGINA_INICIO = 'views/inicio.py'


def archivo(area: Area, modulo: Modulo) -> str:
    return f'views/{area.id}/{modulo.id}.py'


def ruta(area: Area, modulo: Modulo) -> str:
    return f'{area.id}-{modulo.id}'


def buscar(url_path: str):
    """Devuelve (area, modulo) de una ruta como 'calidad-temperatura', o None."""
    for a in AREAS:
        for m in a.modulos:
            if ruta(a, m) == url_path:
                return a, m
    return None
