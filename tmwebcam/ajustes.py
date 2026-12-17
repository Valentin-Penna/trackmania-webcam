"""Ajustes que Valentin cambia desde el panel de la ventana (ver panel.py).

Se guardan en ajustes.json (en la raíz del proyecto, fuera de Git porque son
los gustos de cada uno) y se leen al arrancar. volante.py y control.py los
consultan en cada fotograma, así que un cambio en el panel se nota al momento.

Los valores por defecto son los que se fueron ajustando probando en el juego
el 2026-12-16 (ver los comentarios de cada uno).
"""

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

RUTA = Path(__file__).resolve().parent.parent / "ajustes.json"


@dataclass
class Ajuste:
    """Descripción de un ajuste para el panel: rango, paso y cómo mostrarlo.

    El nombre, la unidad y la explicación están en textos.py, en los dos
    idiomas (2026-12-17).
    """
    campo: str
    minimo: float
    maximo: float
    paso: float
    decimales: int     # decimales con los que se enseña el valor
    escala: float = 1  # valor mostrado = valor guardado × escala


@dataclass
class Ajustes:
    # Fracción de la altura de la imagen: las dos palmas por encima de esta
    # línea durante 1 s activan/desactivan el mando (empezó en 0,22).
    altura_activar: float = 0.22
    # Segundos con las manos juntas para reiniciar (R). Era 1 s; Valentin lo
    # bajó a 0,5 s.
    tiempo_aplauso: float = 0.5
    # Distancia máxima entre palmas, en anchos de palma, para que cuente como
    # aplauso. Era 1,8; se subió a 2,5 porque con poca luz se perdía una mano.
    distancia_aplauso: float = 2.5
    # Ángulo de las manos con el que se gira al máximo. Era 40°; Valentin
    # pidió un 15 % menos (34°).
    giro_maximo: float = 34.0
    # Por debajo de este ángulo el coche va recto (zona muerta). Era 3°;
    # Valentin pidió 1,5° para que empiece a girar antes.
    giro_minimo: float = 1.5
    # Predicción del giro en ms (2026-12-17, para compensar parte del retraso
    # de la cámara): se adelanta el ángulo según la velocidad de las manos.
    # 0 = desactivada. Con mucha, en los cambios bruscos gira de más.
    prediccion_ms: float = 0.0
    # Exposición de la cámara en ms y ganancia 0-100 (2026-12-17). Más
    # exposición = imagen más clara pero más retraso (media exposición) y manos
    # más movidas. Más ganancia = más clara sin retraso, pero con más grano.
    # 5 ms: Valentin prefiere menos retraso aunque la imagen salga oscura.
    exposicion_ms: float = 5.0
    ganancia: float = 70.0
    # Ancho de la imagen de la cámara: 640 (640×480) o 320 (320×240). La
    # cámara da 30 fps en las dos; a 320 solo se ahorra descomprimir y algo de
    # USB (1-3 ms) y puede costar ver las manos de lejos (2026-12-17).
    resolucion: float = 640.0
    # Pestaña "Controles" (2026-12-17): qué tecla pulsa cada acción (nombre
    # evdev, ver teclas.py; el freno puede ser "LT", el gatillo del mando) y
    # si acelerar/frenar va con la mano cerrada o abierta.
    tecla_gas: str = "KEY_W"
    tecla_freno: str = "LT"
    tecla_reiniciar: str = "KEY_R"
    gas_mano_cerrada: bool = True     # False = acelera con la izquierda ABIERTA
    freno_mano_abierta: bool = True   # False = frena con la derecha CERRADA
    # Idioma de la ventana: "es" o "en" (botón ES/EN del panel, 2026-12-17).
    idioma: str = "es"

    @classmethod
    def cargar(cls):
        a = cls()
        if RUTA.exists():
            try:
                datos = json.loads(RUTA.read_text())
                for f in fields(cls):
                    if f.name in datos:
                        # Mismo tipo que el valor por defecto (número o texto).
                        setattr(a, f.name, type(getattr(a, f.name))(datos[f.name]))
            except (ValueError, OSError) as e:
                # Archivo roto: se sigue con los valores por defecto.
                print(f"ajustes.json no se pudo leer ({e}); uso los de por defecto")
        # Una tecla que no está en la lista (archivo tocado a mano) vuelve a
        # la de por defecto; si no, el teclado virtual no podría pulsarla.
        from .teclas import valida
        for campo, lt in (("tecla_gas", False), ("tecla_freno", True), ("tecla_reiniciar", False)):
            if not valida(getattr(a, campo), lt):
                setattr(a, campo, getattr(cls, campo))
        return a

    def guardar(self):
        RUTA.write_text(json.dumps(asdict(self), indent=2) + "\n")


# Orden, rangos y textos del panel. Los rangos evitan valores sin sentido:
# - distancia del aplauso hasta 3,5 palmas: conduciendo las manos van a 4-6,
#   y más cerca reiniciaría en plena carrera.
# - el giro mínimo nunca puede llegar al máximo (lo vigila panel.py).
LISTA = [
    Ajuste("altura_activar", 0.05, 0.50, 0.01, 0, 100),
    Ajuste("tiempo_aplauso", 0.2, 2.0, 0.1, 1),
    Ajuste("distancia_aplauso", 1.0, 3.5, 0.1, 1),
    Ajuste("giro_maximo", 10, 60, 1, 0),
    Ajuste("giro_minimo", 0, 10, 0.5, 1),
    Ajuste("prediccion_ms", 0, 40, 1, 0),
    Ajuste("exposicion_ms", 1, 33, 0.5, 1),
    Ajuste("ganancia", 0, 100, 1, 0),
    Ajuste("resolucion", 320, 640, 320, 0),
]
# Ajustes que hay que mandar a la cámara al cambiarlos (ver panel.py).
DE_CAMARA = {"exposicion_ms", "ganancia", "resolucion"}
