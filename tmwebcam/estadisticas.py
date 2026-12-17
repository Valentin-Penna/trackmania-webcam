"""Retraso por etapas, para la pestaña "Retraso" y la barra de arriba.

Pedido por Valentin el 2026-12-17: el programa decía ~10-16 ms, pero eso era
solo el proceso. Desde que mueves la mano hasta que el juego recibe el input
hay más etapas; aquí se suman todas las que se pueden saber desde el programa.

  Espera al fotograma  CALCULADO  la mano se mueve en cualquier momento y la
                                  cámara solo hace una foto cada 1/fps: de
                                  media se espera medio intervalo (16,7 ms a
                                  30 fps). Con 60 fps serían 8,3 ms.
  Exposición           CALCULADO  la foto se toma durante toda la exposición;
                                  de media llega media exposición tarde.
  USB + driver         MEDIDO     desde que llega el primer paquete USB de la
                                  imagen (marca de tiempo del driver) hasta
                                  que el programa la recoge.
  Descomprimir         MEDIDO     descomprimir el JPEG (MJPG).
  Cola                 MEDIDO     lo que espera hasta que el hilo de detección
                                  está libre.
  Detección de manos   MEDIDO     MediaPipe.
  Volante + mando      MEDIDO     cálculos y envío al mando virtual.

Lo que NO se puede medir desde aquí: la lectura del sensor antes de mandar
la imagen por USB, y lo que tarda el juego en usar el input y la pantalla en
enseñarlo (depende de los fps del juego y del monitor).
"""

from collections import deque

# Media móvil exponencial: con 0,1 cada número cuenta ~10 fotogramas (1/3 s),
# así se lee sin que baile y aun así se ve enseguida si algo cambia.
SUAVIZADO = 0.1
HISTORIAL_S = 10.0

# (clave, nombre en pantalla sin tildes, medido=True / calculado=False)
ETAPAS = [
    ("espera", "Espera al fotograma", False),
    ("exposicion", "Exposicion", False),
    ("usb", "USB + driver", True),
    ("descomprimir", "Descomprimir", True),
    ("cola", "Cola", True),
    ("deteccion", "Deteccion manos", True),
    ("mando", "Volante + mando", True),
]


class Estadisticas:
    def __init__(self, exposicion_ms):
        self.exposicion_ms = exposicion_ms   # None = automática (desconocida)
        self.ms = {k: None for k, _, _ in ETAPAS}
        self.fps = 0.0
        self.total = 0.0
        self.historial = deque()             # (instante, total ms)
        self._prev = None

    def _media(self, clave, valor):
        if valor is None:
            return
        anterior = self.ms[clave]
        self.ms[clave] = valor if anterior is None else anterior + SUAVIZADO * (valor - anterior)

    def actualizar(self, r):
        """r: Resultado de procesador.py."""
        # fps reales del proceso (fotogramas entre dos resultados).
        if self._prev is not None and r.t_listo > self._prev.t_listo:
            inst = (r.numero - self._prev.numero) / (r.t_listo - self._prev.t_listo)
            self.fps = inst if self.fps == 0 else self.fps + SUAVIZADO * (inst - self.fps)
        self._prev = r

        c = r.camara
        if self.fps > 0:
            self._media("espera", 1000 / self.fps / 2)
        if self.exposicion_ms is not None:
            self.ms["exposicion"] = self.exposicion_ms / 2
        if c.t_buffer is not None:
            self._media("usb", (c.t_grab - c.t_buffer) * 1000)
        self._media("descomprimir", (c.t_decod - c.t_grab) * 1000)
        self._media("cola", (r.t_inicio - c.t_decod) * 1000)
        self._media("deteccion", (r.t_detectado - r.t_inicio) * 1000)
        self._media("mando", (r.t_listo - r.t_detectado) * 1000)

        self.total = sum(v for v in self.ms.values() if v is not None)
        self.historial.append((r.t_listo, self.total))
        while self.historial and r.t_listo - self.historial[0][0] > HISTORIAL_S:
            self.historial.popleft()
