"""Lectura de la webcam en un hilo aparte.

Por qué un hilo: OpenCV guarda fotogramas en un búfer. Si el programa tarda un
poco más que la cámara en procesar uno, empieza a leer fotogramas viejos y el
retraso crece sin parar. Aquí un hilo lee todo lo que llega y solo se queda con
el último, así siempre trabajamos con la imagen más reciente.
"""

import subprocess
import threading
import time
from dataclasses import dataclass

import cv2


@dataclass
class TiemposCamara:
    """Instantes (reloj time.perf_counter) de un fotograma, para el panel de
    retraso (estadisticas.py). Añadido el 2026-12-17: antes solo se medía
    desde que la imagen estaba lista, y el retraso real era bastante mayor.
    """
    t_buffer: float | None  # cuando el driver (uvcvideo) la recibió por USB;
                            # None si la marca de tiempo no es fiable
    t_grab: float           # cuando el programa la recogió del driver
    t_decod: float          # cuando terminó de descomprimir el JPEG


class Camara:
    def __init__(self, indice=0, ancho=640, alto=480, fps=30, exposicion=None, ganancia=None):
        self.indice = indice
        self.fps = fps
        # Con poca luz la cámara alarga la exposición y baja de 30 a ~14 fps
        # (medido el 2026-12-16), lo que duplica el retraso. Se le prohíbe:
        # mejor una imagen algo más oscura que el doble de latencia. OpenCV no
        # tiene este ajuste, así que se usa v4l2-ctl (paquete v4l-utils).
        # Exposición manual (2026-12-16, para bajar latencia): la imagen se
        # "toma" a lo largo de la exposición, así que de media llega media
        # exposición tarde. Unidades de v4l2: décimas de ms (50 = 5 ms).
        # Ganancia 0-100. Sin exposición se pone la automática (3).
        self._controles = {"exposure_dynamic_framerate": 0}
        if exposicion is not None:
            self._controles.update(auto_exposure=1, exposure_time_absolute=exposicion)
        else:
            self._controles["auto_exposure"] = 3
        self._controles["gain"] = ganancia if ganancia is not None else 0

        # Exposición en ms para calcular su parte del retraso (None = automática,
        # que no se sabe cuánto dura).
        self.exposicion_ms = exposicion / 10 if exposicion is not None else None

        self._lock = threading.Condition()
        self._frame = None
        self._tiempos = None   # TiemposCamara del último fotograma
        self._numero = 0       # contador para saber si hay un fotograma nuevo
        self._abrir(ancho, alto)

    def _abrir(self, ancho, alto):
        # CAP_V4L2: la API nativa de cámaras de Linux (más directa que GStreamer).
        self.cap = cv2.VideoCapture(self.indice, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            raise RuntimeError(f"No se pudo abrir la cámara /dev/video{self.indice}")
        # MJPG: la UGREEN solo da 30 fps en MJPG (comprimido); en formato sin
        # comprimir el USB no da para tanto y baja los fps.
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)
        self.cap.set(cv2.CAP_PROP_FPS, self.fps)
        # Búfer de 2, NO de 1: con un solo hueco el driver no tiene dónde dejar
        # la siguiente imagen mientras leemos la anterior y se salta una de cada
        # dos (medido: 15 fps con 1, 30 fps con 2). Con 2 la cola sigue siendo
        # mínima y el hilo de abajo la vacía en cuanto llega algo.
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 2)
        self._activo = True
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()

    def cambiar_resolucion(self, ancho, alto):
        """Cierra y vuelve a abrir la cámara con otra resolución (~1 s).

        Para el ajuste "Resolución cámara" y el modo Optimizar (2026-12-17).
        El contador de fotogramas sigue, así el procesador no se lía.
        """
        if (ancho, alto) == self.resolucion():
            return
        self._activo = False
        self._hilo.join(timeout=2)
        self.cap.release()
        self._abrir(ancho, alto)

    def _asegurar_controles(self):
        """Manda exposición/ganancia y comprueba que la cámara se los queda.

        Arreglo del 2026-12-17: esta cámara vuelve a sus valores de fábrica
        (33 ms de exposición, ganancia 0) al EMPEZAR a mandar imágenes, así que
        mandarlos antes, al abrirla, no servía (se perdían ~14 ms de retraso).
        Ahora se mandan tras la primera imagen y se leen de vuelta; si no
        coinciden, se repite (hasta 5 veces).
        """
        for _ in range(5):
            self._v4l2([f"{k}={v}" for k, v in self._controles.items()])
            if self._leer_controles() == self._controles:
                return True
            time.sleep(0.3)
        print(f"La cámara no acepta los ajustes {self._controles}; "
              f"tiene {self._leer_controles()}")
        return False

    def _leer_controles(self):
        r = subprocess.run(["v4l2-ctl", "-d", f"/dev/video{self.indice}", "--get-ctrl",
                            ",".join(self._controles)], capture_output=True, text=True)
        valores = {}
        for linea in r.stdout.splitlines():
            if ":" in linea:
                k, v = linea.split(":", 1)
                valores[k.strip()] = int(v.split()[0])
        return valores

    def _bucle(self):
        primera = True
        while self._activo:
            # read() = grab() + retrieve(); se separan para medir por un lado
            # lo que tarda en llegar del driver y por otro la descompresión.
            if not self.cap.grab():
                time.sleep(0.01)
                continue
            t_grab = time.perf_counter()
            # Marca de tiempo del driver: en V4L2 OpenCV la da en ms del reloj
            # CLOCK_MONOTONIC (el mismo de time.monotonic()); uvcvideo la pone
            # al llegar el primer paquete USB de la imagen. Se pasa al reloj de
            # perf_counter restando cuánto hace de ella.
            pos_ms = self.cap.get(cv2.CAP_PROP_POS_MSEC)
            ahora_mono, ahora_perf = time.monotonic(), time.perf_counter()
            t_buffer = ahora_perf - (ahora_mono - pos_ms / 1000) if pos_ms > 0 else None
            # Si sale negativa o absurda (>250 ms), no es fiable: no se usa.
            if t_buffer is not None and not (0 <= t_grab - t_buffer < 0.25):
                t_buffer = None
            ok, frame = self.cap.retrieve()
            if not ok:
                continue
            t_decod = time.perf_counter()
            if primera:
                # En otro hilo para no frenar las imágenes mientras tanto.
                primera = False
                threading.Thread(target=self._asegurar_controles, daemon=True).start()
            with self._lock:
                self._frame = frame
                self._tiempos = TiemposCamara(t_buffer, t_grab, t_decod)
                self._numero += 1
                self._lock.notify_all()

    def siguiente(self, ultimo_numero, espera=5.0):
        """Espera a un fotograma más nuevo que `ultimo_numero` y lo devuelve.

        Devuelve (frame, TiemposCamara, numero) o (None, None, ultimo) si
        la cámara deja de mandar imágenes durante `espera` segundos.
        """
        with self._lock:
            self._lock.wait_for(lambda: self._numero > ultimo_numero, timeout=espera)
            if self._numero <= ultimo_numero:
                return None, None, ultimo_numero
            return self._frame, self._tiempos, self._numero

    def _v4l2(self, controles):
        for c in controles:
            subprocess.run(["v4l2-ctl", "-d", f"/dev/video{self.indice}", "-c", c],
                           check=False, capture_output=True)

    def poner_exposicion(self, exposicion_ms, ganancia):
        """Cambia exposición (ms) y ganancia con la cámara funcionando.

        Lo usa el panel de ajustes (2026-12-17). v4l2 cuenta la exposición en
        décimas de ms.
        """
        self.exposicion_ms = exposicion_ms
        self._controles.update(auto_exposure=1,
                               exposure_time_absolute=round(exposicion_ms * 10),
                               gain=round(ganancia))
        threading.Thread(target=self._asegurar_controles, daemon=True).start()

    def resolucion(self):
        return (int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))

    def cerrar(self):
        self._activo = False
        self._hilo.join(timeout=1)
        self.cap.release()
