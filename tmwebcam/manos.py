"""Detección de manos con MediaPipe Hand Landmarker.

MediaPipe devuelve 21 puntos por mano (muñeca, nudillos, articulaciones y
puntas de los dedos) en coordenadas de 0 a 1. Aquí se pasan a píxeles y se
ordenan de izquierda a derecha en pantalla.

No se usa la etiqueta "Left/Right" de MediaPipe: con las manos cruzadas o de
perfil se equivoca a menudo. Para un volante basta con saber cuál está a cada
lado de la imagen.
"""

import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

# Índices de los 21 puntos según MediaPipe.
MUNECA = 0
PULGAR = (1, 2, 3, 4)
INDICE = (5, 6, 7, 8)
CORAZON = (9, 10, 11, 12)
ANULAR = (13, 14, 15, 16)
MENIQUE = (17, 18, 19, 20)

# Líneas del esqueleto que se dibujan (pares de puntos).
CONEXIONES = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
]

RUTA_MODELO = Path(__file__).resolve().parent.parent / "modelos" / "hand_landmarker.task"


@dataclass
class Mano:
    puntos: np.ndarray   # (21, 2) en píxeles
    confianza: float

    @property
    def centro_palma(self):
        """Media de la muñeca y los nudillos del índice y el meñique.

        Se usa en vez de la muñeca sola porque tiembla menos: la muñeca se
        mueve al abrir y cerrar la mano, la palma casi no.
        """
        return self.puntos[[MUNECA, INDICE[0], MENIQUE[0]]].mean(axis=0)


class DetectorManos:
    def __init__(self, ruta_modelo=RUTA_MODELO, desde_cero=False):
        """desde_cero=True: busca las manos en cada imagen sin seguirlas de
        la anterior (modo IMAGE). Más lento; solo lo usa el modo Optimizar
        para comprobar que con un ajuste se pueden ENCONTRAR las manos, no
        solo seguirlas (2026-12-17)."""
        self._desde_cero = desde_cero
        if not Path(ruta_modelo).exists():
            raise FileNotFoundError(f"Falta el modelo: {ruta_modelo}")
        vision = mp.tasks.vision
        opciones = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(ruta_modelo)),
            # VIDEO: síncrono y usa el seguimiento entre fotogramas (tras
            # encontrar una mano solo la sigue, que es mucho más rápido que
            # buscarla de cero en cada imagen). LIVE_STREAM sería asíncrono y
            # añadiría una cola más entre cámara y salida.
            running_mode=vision.RunningMode.IMAGE if desde_cero else vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._detector = vision.HandLandmarker.create_from_options(opciones)
        self._t0 = time.perf_counter()
        self._ultimo_ms = -1

    def detectar(self, frame_bgr, tamano=None):
        """Devuelve la lista de manos encontradas, ordenadas de izquierda a derecha.

        tamano = (ancho, alto) en el que se dan los puntos. Por defecto el de la
        imagen; el procesador pide siempre 640×480 para que el dibujo y los
        gestos no cambien al bajar la resolución de la cámara (2026-12-17).
        """
        ancho, alto = tamano or (frame_bgr.shape[1], frame_bgr.shape[0])
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        imagen = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        # El modo VIDEO exige marcas de tiempo en ms siempre crecientes.
        ms = int((time.perf_counter() - self._t0) * 1000)
        if ms <= self._ultimo_ms:
            ms = self._ultimo_ms + 1
        self._ultimo_ms = ms

        if self._desde_cero:
            resultado = self._detector.detect(imagen)
        else:
            resultado = self._detector.detect_for_video(imagen, ms)

        manos = []
        for i, puntos in enumerate(resultado.hand_landmarks):
            xy = np.array([[p.x * ancho, p.y * alto] for p in puntos], dtype=np.float32)
            conf = resultado.handedness[i][0].score if resultado.handedness else 1.0
            manos.append(Mano(xy, conf))
        manos.sort(key=lambda m: m.centro_palma[0])
        return manos

    def cerrar(self):
        self._detector.close()
