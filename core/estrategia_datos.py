"""
Datos de referencia (curados a mano, con fuente y fecha) para el modulo de Estrategia.
A diferencia de precios y divisas, estos datos NO se actualizan solos: revisalos cada trimestre.
Ultima revision: 1 dic 2026. Textos en pares ('Español', 'English').
"""
REVISION = ('1 dic 2026', '1 Dec 2026')

LONDRES = (51.507, -0.128)

# ------------------------------------------------------------------ presencia y mercados de Luker
# categoria -> (etiqueta ES, etiqueta EN, color)
CATEGORIAS = {
    'origen':    ('Origen y sede', 'Origin & HQ', '#f1b94e'),
    'operacion': ('Operación propia', 'Own operations', '#59dfd0'),
    'nucleo':    ('Mercado núcleo', 'Core market', '#71aaf2'),
    'potencial': ('Potencial para crecer ingresos', 'Revenue growth potential', '#a78bfa'),
    'explorar':  ('Por explorar / profundizar', 'To explore / deepen', '#f472b6'),
    'bastion':   ('Bastión de competidores', 'Competitor stronghold', '#f17b85'),
}

# (nombre ES, nombre EN, ISO3 o None si es region, lat, lon, categoria, detalle ES, detalle EN)
PRESENCIA = [
    ('Colombia', 'Colombia', 'COL', 4.6, -74.1, 'origen',
     'Cacao fino de aroma, plantas en Colombia, chocolate hecho en origen.',
     'Fine-flavour cocoa, plants in Colombia, chocolate crafted at origin.'),
    ('Reino Unido', 'United Kingdom', 'GBR', 52.5, -1.5, 'operacion',
     'Casa Luker UK Limited (oct. 2020), contrato con Aldi UK, distribución vía Keylink y HB Ingredients.',
     'Casa Luker UK Limited (Oct 2020), Aldi UK contract, distribution via Keylink and HB Ingredients.'),
    ('Estados Unidos', 'United States', 'USA', 39.8, -98.6, 'operacion',
     'CasaLuker USA Inc. desde 2008. El mercado más atractivo en volumen.',
     'CasaLuker USA Inc. since 2008. The most attractive market by volume.'),
    ('Eslovaquia (Lyra)', 'Slovakia (Lyra)', 'SVK', 48.7, 19.7, 'operacion',
     'Participación mayoritaria en Lyra Group (2022): logística en Europa y acceso a Asia y Europa del Este.',
     'Majority stake in Lyra Group (2022): European logistics and access to Asia and Eastern Europe.'),
    ('Canadá', 'Canada', 'CAN', 56.1, -106.3, 'potencial',
     'Entrada en 2015; mercado norteamericano con espacio para crecer junto a EE. UU.',
     'Entered in 2015; North American market with room to grow alongside the US.'),
    ('Europa occidental', 'Western Europe', None, 49.5, 8.5, 'nucleo',
     'Mercado más antiguo y consolidado de Luker; 48% del consumo mundial de chocolate está en Europa.',
     "Luker's longest-standing, most consolidated market; Europe accounts for 48% of world chocolate consumption."),
    ('Asia-Pacífico', 'Asia-Pacific', None, 25.0, 115.0, 'explorar',
     'Mercado de chocolate de USD 19.100 M (2025); más de la mitad de la población mundial y ~¼ del consumo de cacao.',
     'USD 19.1bn chocolate market (2025); over half the world population but ~¼ of cocoa consumption.'),
    ('Medio Oriente', 'Middle East', None, 24.5, 46.0, 'explorar',
     'Crecimiento de chocolate y compuestos; regalos premium. Marcas colombianas ya llegan a Arabia Saudita.',
     'Growing chocolate and compound demand; premium gifting. Colombian brands already reach Saudi Arabia.'),
    ('Europa del Este', 'Eastern Europe', None, 50.5, 27.0, 'potencial',
     'Puerta de entrada natural desde la planta de Lyra en Eslovaquia.',
     'Natural gateway from the Lyra plant in Slovakia.'),
    ('Bélgica', 'Belgium', 'BEL', 50.6, 4.6, 'bastion',
     'Casa de Callebaut (Barry Callebaut), líder mundial en chocolate para industria y profesionales.',
     'Home of Callebaut (Barry Callebaut), world leader in chocolate for industry and professionals.'),
    ('Francia', 'France', 'FRA', 46.6, 2.4, 'bastion',
     'Casa de Valrhona y Cacao Barry, referentes del segmento premium de pastelería.',
     'Home of Valrhona and Cacao Barry, benchmarks of the premium pastry segment.'),
    ('Suiza', 'Switzerland', 'CHE', 46.8, 8.2, 'bastion',
     'Sede de Barry Callebaut y gran centro de procesamiento de cacao en Europa.',
     'Barry Callebaut headquarters and a major cocoa processing hub in Europe.'),
    ('Italia', 'Italy', 'ITA', 42.8, 12.6, 'bastion',
     'Casa de Domori, que lanzó su línea profesional en el Reino Unido en 2026.',
     'Home of Domori, which launched its professional range in the UK in 2026.'),
]

MATRIZ = [
    ('nucleo', ('Reino Unido y Europa occidental', 'UK & Western Europe'),
     ('Defender y subir de nivel: pasar de "precio Callebaut" a "origen premium". El segmento premium del Reino Unido crece 6,45% anual (2026–2031).',
      'Defend and trade up: move from "Callebaut price" to "premium origin". UK premium chocolate grows 6.45% a year (2026–2031).')),
    ('potencial', ('Estados Unidos y Canadá', 'US & Canada'),
     ('Mayor volumen: Norteamérica es un mercado de chocolate de USD 34.700 M. Crecer con marcas desafiantes y marca blanca (co-manufactura).',
      'Largest volume: North America is a USD 34.7bn chocolate market. Grow with challenger brands and private label (co-manufacturing).')),
    ('potencial', ('Europa del Este vía Lyra', 'Eastern Europe via Lyra'),
     ('Aprovechar la planta en Eslovaquia para precio y logística más cercanos al cliente.',
      'Use the Slovak plant for closer-to-customer pricing and logistics.')),
    ('explorar', ('Asia-Pacífico y Medio Oriente', 'Asia-Pacific & Middle East'),
     ('Clase media en crecimiento y premiumización. Un estudio de consultoría (PUCP) señala alta dependencia de EE. UU. y Europa: diversificar reduce riesgo.',
      'Growing middle class and premiumisation. A consulting study (PUCP) flags high dependence on the US and Europe: diversifying reduces risk.')),
    ('bastion', ('Bélgica, Francia, Suiza, Italia', 'Belgium, France, Switzerland, Italy'),
     ('Casa de los grandes competidores: entrar con nicho (origen único, orgánico, sin lácteos) y no por precio.',
      'Home turf of the big competitors: enter with a niche (single origin, organic, dairy-free), not on price.')),
]

# ------------------------------------------------------------------ competidores en el Reino Unido
# (marca, grupo, origen ES, origen EN, lat, lon, canal UK, posicion ES, posicion EN, amenaza 1-3)
COMPETIDORES_UK = [
    ('Callebaut', 'Barry Callebaut', 'Bélgica', 'Belgium', 50.98, 4.07,
     'Keylink, Bako, Albion Fine Foods, Holdsworth, Woods',
     'El estándar del oficio: la marca de cobertura más usada en el Reino Unido. Compite de frente con Luker en precio por kilo.',
     'The trade standard: the most widely used couverture brand in the UK. Competes head-on with Luker on price per kilo.', 3),
    ('Cacao Barry', 'Barry Callebaut', 'Francia', 'France', 49.0, 1.9, 'Keylink',
     'Gama de orígenes y sabores para pastelería; más cara que Luker en chocolates de origen.',
     'Origin and flavour range for pastry; pricier than Luker in single-origin chocolate.', 2),
    ('Stewart & Arnold', 'Barry Callebaut', 'Reino Unido', 'United Kingdom', 52.06, -1.34, 'Keylink',
     'Cobertura hecha en Reino Unido "al gusto británico" con cacao de África Occidental: juega la carta local.',
     'UK-made couverture "for the British palate" with West African cocoa: plays the local card.', 2),
    ('Valrhona', 'Savencia', 'Francia', 'France', 45.07, 4.85, 'Classic Fine Foods, Keylink',
     'Referente de lujo para chefs; cuesta casi el doble por kilo que Luker.',
     'Luxury benchmark for chefs; costs almost twice as much per kilo as Luker.', 2),
    ('República del Cacao', 'Grupo Transmar', 'Ecuador', 'Ecuador', -2.19, -79.89, 'Henley Bridge / HB Ingredients (desde 2021)',
     'El rival más parecido: chocolate fino hecho en origen latinoamericano, trazable y B Corp.',
     'The most similar rival: fine Latin American chocolate made at origin, traceable and B Corp.', 3),
    ('Domori', 'Illy Group', 'Italia', 'Italy', 44.93, 7.54, 'CFW (Sephra) · 2026',
     'Entró en 2026 con su propia línea profesional para chocolateros, pastelerías y heladerías.',
     'Entered in 2026 with its own professional range for chocolatiers, patisseries and gelato makers.', 2),
    ('Chocovic', '—', 'España', 'Spain', 42.10, 2.22, 'Keylink',
     'Llegó por primera vez al Reino Unido: la opción más barata por kilo.',
     'New to the UK: the cheapest option per kilo.', 1),
    ('Win-Win', 'Startup', 'Reino Unido', 'United Kingdom', 51.53, -0.07, 'Keylink (exclusivo)',
     'Sustituto sin cacao: amenaza de sustitución si el cacao vuelve a dispararse.',
     'Cocoa-free substitute: a substitution threat if cocoa spikes again.', 1),
]

# Precio de lista en Keylink (Reino Unido), chocolate oscuro 54–70%, consultado 1 dic 2026
# (marca, producto, % cacao, kg del empaque, precio GBP)
PRECIOS_UK = [
    ('Chocovic', 'Tobado', 65, 5, 50.69),
    ('Luker', 'Macondo', 60, 2.5, 27.60),
    ('Callebaut', '811', 54.5, 2.5, 29.45),
    ('Luker', 'Palenque', 70, 2.5, 29.70),
    ('Luker', 'Santander (origen)', 65, 2.5, 32.70),
    ('Callebaut', '70-30-38', 70.5, 2.5, 33.05),
    ('Cacao Barry', 'Dark Excellence', 55, 5, 68.57),
    ('Luker', 'Huila (origen)', 70, 2.5, 35.37),
    ('Valrhona', 'Equatoriale Noire', 55, 3, 44.64),
    ('Cacao Barry', 'Ocoa', 70.4, 5, 82.78),
    ('Cacao Barry', 'Origin Mexique', 66.1, 2.5, 46.34),
    ('Valrhona', 'Caraïbe', 66, 3, 66.47),
    ('Valrhona', 'Guanaja', 70, 3, 67.84),
]

# ------------------------------------------------------------------ precios de proceso (cadena del cacao)
# (producto ES, producto EN, precio, unidad, fecha, fuente)
PRECIOS_PROCESO = [
    ('Licor (masa) de cacao', 'Cocoa liquor (mass)', '€4.954', 'EUR/t', 'feb 2026', 'Expana vía The Grocer'),
    ('Manteca de cacao (Europa)', 'Cocoa butter (Europe)', '€6.321', 'EUR/t', 'feb 2026', 'Expana vía The Grocer'),
    ('Manteca de cacao (Alemania)', 'Cocoa butter (Germany)', 'US$8.357', 'USD/t', 'T2 2026', 'IMARC'),
    ('Manteca de cacao (EE. UU.)', 'Cocoa butter (USA)', 'US$9.808', 'USD/t', 'T2 2026', 'IMARC'),
    ('Cacao en polvo', 'Cocoa powder', '€6.805', 'EUR/t', 'dic 2025', 'Vesper'),
    ('Cobertura profesional Reino Unido', 'UK professional couverture', '£10–23', 'GBP/kg', 'dic 2026', 'Keylink'),
]

# ------------------------------------------------------------------ datos curiosos
CURIOSOS = [
    ('🌱', ('Solo ~5–6% del cacao del mundo es fino de aroma, y en Colombia el 95% del cacao que se exporta lo es.',
            'Only ~5–6% of the world\'s cocoa is fine flavour, while in Colombia 95% of exported cocoa is.')),
    ('⚖️', ('De 1 tonelada de grano salen ~400–450 kg de manteca y ~350–400 kg de polvo de cacao.',
            '1 tonne of beans yields ~400–450 kg of butter and ~350–400 kg of cocoa powder.')),
    ('🎢', ('El cacao pasó de más de US$12.000/t (2024) a cerca de US$3.000/t a inicios de 2026: una caída de ~70%.',
            'Cocoa went from over US$12,000/t (2024) to around US$3,000/t in early 2026: a ~70% drop.')),
    ('🧈', ('La manteca de cacao llegó a €38.702/t en abril de 2024 y luego cayó más de 80%.',
            'Cocoa butter hit €38,702/t in April 2024 and then fell over 80%.')),
    ('🌍', ('Europa consume el 48% del chocolate del mundo; su mercado vale US$49.300 M, frente a US$34.700 M de Norteamérica.',
            'Europe consumes 48% of the world\'s chocolate; its market is worth US$49.3bn vs US$34.7bn in North America.')),
    ('🇬🇧', ('El 99% de los hogares británicos compra chocolate con regularidad; Mondelēz lidera, pero la marca blanca gana terreno.',
             '99% of UK households buy chocolate regularly; Mondelēz leads, but own-label is gaining ground.')),
    ('📦', ('Las existencias mundiales cubren solo el 27,4% de la molienda anual: por eso el precio es tan sensible al clima.',
            'World stocks cover only 27.4% of annual grindings: that is why price is so weather-sensitive.')),
    ('🏷️', ('En Keylink, el Palenque 70% de Luker cuesta ~£11,9/kg, frente a ~£22,6/kg del Guanaja 70% de Valrhona.',
            'At Keylink, Luker Palenque 70% costs ~£11.9/kg vs ~£22.6/kg for Valrhona Guanaja 70%.')),
]

FUENTES = [
    'Food in Canada (2024) · great.gov.uk / EBS · Portafolio · ConfectioneryNews (Lyra, 2022)',
    'Keylink (precios, dic 2026) · Valrhona UK · Callebaut UK · Henley Bridge / ConfectioneryNews (2021)',
    'Confectionery Production (Domori, abr 2026) · New Food Magazine (Win-Win) · chocolatier.co.uk',
    'CBI (mercados de cacao y especialidad) · Mordor Intelligence (Reino Unido 2025–2031) · Mintel · IBISWorld',
    'The Grocer / Expana (feb 2026) · IMARC (T2 2026) · Vesper · Chemtradeasia · FoodNavigator (2026)',
    'Repositorio PUCP: consultoría a Luker Chocolate',
]
