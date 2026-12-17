"""Hilo que va de la cámara al input sin esperar a la ventana.

Por qué (2026-12-16, para bajar latencia): antes todo iba en un único bucle
(detectar → dibujar → mostrar → esperar tecla) y el input del fotograma
siguiente tenía que esperar a que la ventana terminara de pintarse. Ahora:

  hilo procesador:  cámara → espejo → manos → volante → enviar al juego
  hilo principal:   recoge el último resultado → dibuja → ventana

El input se decide en cuanto está la detección; la ventana va detrás, y si
alguna vez se atrasa simplemente se salta fotogramas (no frena al juego).
OpenCV exige que la ventana viva en el hilo principal, por eso es la detección
la que se va a otro hilo y no al revés.
"""

import threading
import time
from dataclasses import dataclass

import cv2


@dataclass
class Resultado:
    frame: object          # imagen ya en espejo, SIN dibujar (la ventana la pinta)
    manos: list
    estado: object         # EstadoVolante
    camara: object         # TiemposCamara: llegada por USB, recogida, descompresión
    t_inicio: float        # cuándo este hilo empezó a procesarla (tras la cola)
    t_detectado: float     # cuándo terminó la detección de manos
    t_listo: float         # cuándo quedó decidido y enviado el input
    numero: int


class Procesador:
    def __init__(self, camara, detector, volante, control=None, tamano=(640, 480)):
        self.camara = camara
        # Tamaño en el que se dan las coordenadas de las manos, sea cual sea la
        # resolución de la cámara (ver manos.py). La ventana usa el mismo.
        self.tamano = tamano
        self.detector = detector
        self.volante = volante
        # control (control.py) manda el input al mando virtual. Se llama aquí,
        # antes de que nada se dibuje.
        self.control = control
        self._cond = threading.Condition()
        self._ultimo = None
        self._activo = True
        self.error = None
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()

    def _bucle(self):
        numero = 0
        try:
            while self._activo:
                frame, tiempos, numero = self.camara.siguiente(numero)
                if frame is None:
                    raise RuntimeError("La cámara no manda imágenes")
                t_inicio = time.perf_counter()
                # Espejo: mover la mano a la derecha la mueve a la derecha en
                # pantalla. Se hace ANTES de detectar para que izquierda y
                # derecha cuadren con lo que se ve.
                frame = cv2.flip(frame, 1)
                manos = self.detector.detectar(frame, self.tamano)
                t_detectado = time.perf_counter()
                estado = self.volante.actualizar(manos)
                if self.control is not None:
                    self.control.actualizar(manos, estado, self.tamano[1])
                r = Resultado(frame, manos, estado, tiempos, t_inicio, t_detectado,
                              time.perf_counter(), numero)
                with self._cond:
                    self._ultimo = r
                    self._cond.notify_all()
        except Exception as e:  # se avisa al hilo principal para que cierre
            self.error = e
            with self._cond:
                self._cond.notify_all()

    def siguiente(self, ultimo_numero, espera=1.0):
        """Devuelve el resultado más nuevo que `ultimo_numero` (o None)."""
        with self._cond:
            self._cond.wait_for(
                lambda: self.error is not None or
                (self._ultimo is not None and self._ultimo.numero > ultimo_numero),
                timeout=espera)
            if self.error is not None:
                raise self.error
            if self._ultimo is None or self._ultimo.numero <= ultimo_numero:
                return None
            return self._ultimo

    def parar(self):
        self._activo = False
        self._hilo.join(timeout=2)
