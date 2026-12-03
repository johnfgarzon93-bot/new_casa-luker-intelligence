"""
Mapa del portal: areas y modulos. Los textos van en pares ('Español', 'English').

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
    titulo: tuple      # ('Español', 'English')
    icono: str         # icono Material: https://fonts.google.com/icons  (formato ":material/nombre:")
    descripcion: tuple
    activo: bool = True


@dataclass(frozen=True)
class Area:
    id: str            # nombre de la carpeta dentro de views/
    titulo: tuple
    descripcion: tuple
    color: str         # color de acento de la tarjeta
    modulos: tuple = field(default_factory=tuple)


AREAS = (
    Area('calidad', ('Calidad', 'Quality'),
         ('Control de condiciones de almacenamiento y cumplimiento de estándares.',
          'Storage conditions control and standards compliance.'),
         '#59dfd0',
         (Modulo('temperatura', ('Temperatura', 'Temperature'), ':material/thermostat:',
                 ('Chiller vs. objetivo 18–20 °C y clima de Londres',
                  'Chiller vs. 18–20 °C target and London weather')),
          Modulo('inspecciones', ('Inspecciones', 'Inspections'), ':material/fact_check:',
                 ('Cajas semanales e informe BPA de bodega (F-052)',
                  'Weekly boxes and warehouse GMP report (F-052)'), activo=True))),
    Area('logistica', ('Logística', 'Logistics'),
         ('Operación de almacenamiento, inventario y movimiento de producto.',
          'Storage operations, inventory and product movement.'),
         '#71aaf2',
         (Modulo('chiller', ('Chiller', 'Chiller'), ':material/ac_unit:',
                 ('Operación y capacidad del chiller', 'Chiller operation and capacity'), activo=False),)),
    Area('estrategia', ('Estrategia', 'Strategy'),
         ('Visión consolidada para la toma de decisiones.',
          'Consolidated view for decision-making.'),
         '#f1b94e',
         (Modulo('informes', ('Inteligencia estratégica', 'Strategic intelligence'), ':material/insights:',
                 ('Cacao, divisas, noticias, competidores y elasticidad, actualizado a diario',
                  'Cocoa, FX, news, competitors and elasticity, updated daily')),)),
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
