"""Del dibujo de las manos a "cuánto giro, acelero o freno".

Esquema "volante invisible" (decidido por Valentin el 2026-12-16):
- Giro: ángulo de la línea que une el centro de las dos palmas, da igual si
  las manos están abiertas o cerradas.
- Mano IZQUIERDA cerrada = gas; abierta = soltar el gas.
- Mano DERECHA abierta = freno; cerrada = sin freno.
  Así, conduciendo normal (dos puños, como agarrando el volante) se acelera;
  se abre la izquierda para soltar y la derecha para frenar. Gas y freno son
  independientes (se pueden pisar los dos, como en el juego).
- "Izquierda/derecha" son las manos reales de Valentin: la imagen va en espejo,
  así que su mano izquierda sale a la izquierda de la pantalla.
- Si se pierde alguna mano más de PERDIDA_MAX_S, se suelta todo (nunca debe
  quedarse el acelerador pegado).

Fase 1: esto solo se calcula y se dibuja; todavía no manda nada al juego.
"""

import math
import time
from dataclasses import dataclass

import numpy as np

from .ajustes import Ajustes
from .manos import CORAZON, INDICE, MENIQUE, MUNECA, ANULAR

# --- Ajustes (luego irán a un archivo de configuración y a la calibración) ---
# Zona muerta y giro máximo: ahora en ajustes.py (giro_minimo, giro_maximo),
# cambiables desde el panel de la ventana.
CERRADA_SI_MENOS = 0.35    # apertura por debajo → puño
ABIERTA_SI_MAS = 0.65      # apertura por encima → mano abierta
# Entre los dos umbrales se mantiene el estado anterior (histéresis): así una
# mano a medio cerrar no hace que el gas parpadee.
PERDIDA_MAX_S = 0.15       # margen antes de soltar todo al perder una mano
# Predicción del giro (ajustes.prediccion_ms): como mucho se adelanta esto,
# para que un salto raro de la detección no dé un volantazo.
PREDICCION_MAX_GRADOS = 15.0


class FiltroOneEuro:
    """Filtro "One Euro" (Casiez et al., 2012).

    Suaviza mucho cuando la señal está casi quieta (quita el temblor de los
    puntos) y casi nada cuando se mueve rápido (no añade retraso en un giro
    brusco). Es el filtro típico para seguir manos o ratones.
    """

    def __init__(self, min_corte=1.0, beta=0.05, corte_derivada=1.0):
        self.min_corte = min_corte
        self.beta = beta
        self.corte_derivada = corte_derivada
        self._x = None
        self._dx = 0.0
        self._t = None

    @staticmethod
    def _alfa(corte, dt):
        tau = 1.0 / (2 * math.pi * corte)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self._x is None:
            self._x, self._t = x, t
            return x
        dt = max(t - self._t, 1e-4)
        self._t = t
        dx = (x - self._x) / dt
        a_d = self._alfa(self.corte_derivada, dt)
        self._dx = a_d * dx + (1 - a_d) * self._dx
        corte = self.min_corte + self.beta * abs(self._dx)
        a = self._alfa(corte, dt)
        self._x = a * x + (1 - a) * self._x
        return self._x

    def reiniciar(self):
        self._x = None


def apertura(mano):
    """De 0 (puño) a 1 (mano abierta), mirando los cuatro dedos largos.

    Para cada dedo se compara la distancia muñeca→punta con muñeca→nudillo.
    Al ser un cociente da igual lo cerca que esté la mano de la cámara.
    Dedo estirado ≈ 1,9; dedo doblado ≈ 1,0. El pulgar no cuenta: al agarrar
    un volante a veces queda fuera y confundiría.
    """
    p = mano.puntos
    muneca = p[MUNECA]
    valores = []
    for dedo in (INDICE, CORAZON, ANULAR, MENIQUE):
        nudillo, punta = p[dedo[0]], p[dedo[3]]
        d_nudillo = np.linalg.norm(nudillo - muneca) + 1e-6
        cociente = np.linalg.norm(punta - muneca) / d_nudillo
        valores.append(np.clip((cociente - 1.1) / (1.7 - 1.1), 0.0, 1.0))
    return float(np.mean(valores))


@dataclass
class EstadoVolante:
    manos_ok: bool = False
    angulo: float = 0.0        # grados, ya filtrado (+ = derecha)
    giro: float = 0.0          # -1 (izquierda) … +1 (derecha)
    gas: bool = False          # mano izquierda cerrada (o abierta si se invierte)
    freno: bool = False        # mano derecha abierta (o cerrada si se invierte)
    aperturas: tuple = (0.0, 0.0)
    centros: tuple = None      # centros de las palmas (izq, der) para dibujar


class Volante:
    def __init__(self, ajustes=None):
        self.ajustes = ajustes or Ajustes()
        # beta 0,5 (antes 0,05), elegido con una simulación a 30 fps el
        # 2026-12-16: con un giro rápido (150°/s) quita un fotograma entero de
        # retraso (33 ms → 0) y el temblor en recta pasa de 0,23° a 0,44°, que
        # queda muy por debajo de la zona muerta de 3° y no se nota.
        self._filtro = FiltroOneEuro(min_corte=1.0, beta=0.5)
        self._cerradas = [False, False]  # estado con histéresis de cada mano
        self._ultima_vez_ok = 0.0
        self._angulo_prev = None   # para la velocidad del giro (predicción)
        self._t_prev = 0.0
        self._velocidad = 0.0      # grados por segundo, suavizada
        self.estado = EstadoVolante()

    def actualizar(self, manos, t=None):
        t = time.perf_counter() if t is None else t
        if len(manos) < 2:
            # Margen corto: un fotograma suelto sin manos no debe cortar el gas.
            if t - self._ultima_vez_ok > PERDIDA_MAX_S:
                self._filtro.reiniciar()
                self._angulo_prev = None
                self._velocidad = 0.0
                self.estado = EstadoVolante(manos_ok=False)
            return self.estado

        self._ultima_vez_ok = t
        # Si hay más de dos (alguien detrás), nos quedamos con las de los extremos.
        izq, der = manos[0], manos[-1]
        ci, cd = izq.centro_palma, der.centro_palma

        # En la imagen la y crece hacia abajo: si la mano derecha está más baja,
        # el ángulo sale positivo = girar a la derecha (como un volante real).
        bruto = math.degrees(math.atan2(cd[1] - ci[1], cd[0] - ci[0]))
        angulo = self._filtro(bruto, t)

        # Predicción: la imagen llega ~40 ms tarde, así que se adelanta el
        # ángulo lo que se habría movido en `prediccion_ms` a la velocidad
        # actual. La velocidad se suaviza a medias para que el temblor no la
        # haga saltar. El ángulo que se dibuja sigue siendo el real.
        if self._angulo_prev is not None and t > self._t_prev:
            v = (angulo - self._angulo_prev) / (t - self._t_prev)
            self._velocidad += 0.5 * (v - self._velocidad)
        self._angulo_prev, self._t_prev = angulo, t
        adelanto = self._velocidad * self.ajustes.prediccion_ms / 1000
        adelanto = max(-PREDICCION_MAX_GRADOS, min(PREDICCION_MAX_GRADOS, adelanto))
        angulo_giro = angulo + adelanto

        minimo, maximo = self.ajustes.giro_minimo, self.ajustes.giro_maximo
        magnitud = max(0.0, abs(angulo_giro) - minimo)
        giro = math.copysign(min(1.0, magnitud / max(0.5, maximo - minimo)), angulo_giro)

        aperturas = (apertura(izq), apertura(der))
        for i, a in enumerate(aperturas):
            if a < CERRADA_SI_MENOS:
                self._cerradas[i] = True
            elif a > ABIERTA_SI_MAS:
                self._cerradas[i] = False

        # Por defecto: izquierda cerrada = gas, derecha abierta = freno. Desde
        # la pestaña Controles se puede invertir cada uno (2026-12-17).
        izq_cerrada, der_cerrada = self._cerradas
        gas = izq_cerrada if self.ajustes.gas_mano_cerrada else not izq_cerrada
        freno = (not der_cerrada) if self.ajustes.freno_mano_abierta else der_cerrada

        self.estado = EstadoVolante(True, angulo, giro, gas, freno, aperturas, (ci, cd))
        return self.estado
