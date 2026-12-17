"""Modo "Optimizar": busca solo los ajustes de cámara con menos retraso.

Pedido por Valentin el 2026-12-17: dejar las manos en el centro y que el
programa vaya probando ajustes que bajen el retraso, pero sin quedarse con
uno que pierda las manos.

Cómo funciona:
1. Prueba combinaciones de resolución (la actual y la otra: 640 o 320) y
   exposición (la actual y tres más cortas). Al acortar la exposición sube la
   ganancia en la misma proporción para que la imagen no se oscurezca, hasta
   el máximo de 100.
2. En cada una: aplica los ajustes, espera a que la cámara se asiente y mide
   3 s mientras Valentin conduce con normalidad (puede mover las manos):
   retraso total medio, % de imágenes con las dos manos y temblor del ángulo.
   Solo en la primera (sus ajustes de siempre) se espera a ver las manos.
   Cambio del 2026-12-17, pedido por Valentin: si una combinación deja de ver
   las dos manos 0,7 s seguidos, se descarta al momento y se pasa a la
   siguiente (antes se quedaba esperando las manos con una imagen demasiado
   oscura). Y si una exposición falla, las más cortas de esa resolución
   (aún más oscuras) ni se prueban.
3. Una combinación vale si ve las manos casi tan bien como la actual y no
   tiembla mucho más. De las que valen, se queda con la de menos retraso,
   solo si gana al menos 2 ms (si no, no compensa el riesgo).

Arreglo del 2026-12-17 (Valentin: "suele dejar la exposición en un punto en
el que no se detectan mis manos"). MediaPipe primero BUSCA las manos en toda
la imagen (difícil, necesita luz) y luego solo las SIGUE (fácil). Como las
manos ya estaban encontradas desde la primera prueba, las combinaciones
oscuras solo tenían que seguirlas y salían al 100 %; luego, al sacar las
manos de la imagen, no había luz para volver a encontrarlas. Ahora:
- en 1 de cada 3 imágenes se buscan las manos DESDE CERO con otro detector
  (detector_cero) y la combinación solo vale si las encuentra casi siempre;
- se mide 5 s en vez de 3;
- la exposición justo anterior a una que perdió las manos (en la misma
  resolución) se descarta por estar al límite.

Mientras dura, el mando está desactivado para que no se mande nada al juego.
"""

import statistics

from . import textos
from .guiado import SesionGuiada
from .textos import tr

ASENTAR_S = 1.0           # tras cambiar exposición: la cámara y las medias se asientan
ASENTAR_RESOLUCION_S = 2.0  # tras cambiar resolución (hay que reabrir la cámara)
MEDIR_S = 5.0
CADA_CUANTAS_DESDE_CERO = 3   # 1 de cada 3 imágenes (es lento: ~20-30 ms)
ENCONTRAR_MIN = 90.0          # % de búsquedas desde cero que encuentran las dos manos
PERDIDA_ENCONTRAR_MAX = 5.0   # puntos de % por debajo de los ajustes de siempre
ESPERAR_MANOS_S = 15.0    # solo con los ajustes de siempre: sin manos, se cancela
SIN_MANOS_MAX_S = 0.7     # con otra combinación: tanto tiempo sin manos = descartada
MENSAJE_FINAL_S = 8.0
EXPOSICIONES = (1.0, 0.75, 0.5, 0.35)   # fracciones de la exposición actual
EXPOSICION_MIN_MS = 1.0
GANA_MINIMO_MS = 2.0
# Criterios para que una combinación "funcione" (relativos a la actual):
PERDIDA_DETECCION_MAX = 3.0   # puntos de % de imágenes con dos manos
DETECCION_MIN = 90.0          # y nunca por debajo de esto
TEMBLOR_FACTOR_MAX = 1.5      # temblor como mucho 1,5 veces el actual...
TEMBLOR_MIN_PERMITIDO = 0.5   # ...o hasta 0,5° aunque el actual sea menor

VERDE = (151, 221, 192)
AMBAR = (117, 199, 250)
ROJO = (193, 193, 247)


def _res(ancho):
    return f"{ancho:.0f}×{ancho * 3 / 4:.0f}"


class Optimizador:
    def __init__(self, ajustes, aplicar, control, detector_cero=None):
        self.ajustes = ajustes
        # Detector en modo "desde cero" (manos.py) para comprobar que con cada
        # ajuste se pueden encontrar las manos, no solo seguirlas.
        self.detector_cero = detector_cero
        self.aplicar = aplicar   # aplicar(resolucion, exposicion_ms, ganancia)
        self.control = control
        self.activo = False
        self._mensaje = None     # (texto, subtexto, color, hasta)

    # ------------------------------------------------------------ control
    def empezar(self, ahora):
        a = self.ajustes
        res, exp, gan = int(a.resolucion), a.exposicion_ms, a.ganancia
        self._base = (res, exp, gan)
        exposiciones = []
        for f in EXPOSICIONES:
            e = max(EXPOSICION_MIN_MS, round(exp * f * 2) / 2)  # a medios ms
            if e not in exposiciones:
                exposiciones.append(e)
        otra = 320 if res == 640 else 640
        self._pruebas = [(r, e, min(100, round(gan * exp / e)))
                         for r in (res, otra) for e in exposiciones]
        self._resultados = []
        self._fallidas = []      # (resolución, exposición) que perdieron las manos
        self._ultimo_fallo = False
        self._i = -1
        self._mando_antes = self.control.activo if self.control else False
        if self.control:
            self.control.activo = False
        self.activo = True
        self._mensaje = None
        self._siguiente(ahora)

    def cancelar(self, motivo="opt_cancelado"):
        if not self.activo:
            return
        self.aplicar(*self._base)
        self._terminar()
        self._mensaje = (tr(motivo), "", ROJO, None)

    def _terminar(self):
        self.activo = False
        if self.control:
            self.control.activo = self._mando_antes

    def _siguiente(self, ahora):
        self._i += 1
        # Saltar exposiciones más cortas que una que ya perdió las manos en
        # la misma resolución.
        while (self._i < len(self._pruebas)
               and any(r == self._pruebas[self._i][0] and e > self._pruebas[self._i][1]
                       for r, e in self._fallidas)):
            print(f"Optimizar {_res(self._pruebas[self._i][0])} exp "
                  f"{self._pruebas[self._i][1]} ms: saltada (más oscura que una que falló)")
            self._i += 1
        if self._i >= len(self._pruebas):
            self._elegir()
            return
        anterior = self._pruebas[self._i - 1] if self._i > 0 else None
        prueba = self._pruebas[self._i]
        self.aplicar(*prueba)
        cambia_res = anterior is not None and anterior[0] != prueba[0]
        self._fase = "aplicando"
        self._t_fase = ahora
        self._asentar = ASENTAR_RESOLUCION_S if cambia_res else ASENTAR_S
        self._medidas = []   # (manos_ok, angulo, total)
        self._desde_cero = []  # True/False: búsqueda desde cero con dos manos
        self._t_ultima_mano = None

    # ------------------------------------------------------------ cada fotograma
    def actualizar(self, r, stats, ahora):
        if self._mensaje and self._mensaje[3] is None:
            self._mensaje = (*self._mensaje[:3], ahora + MENSAJE_FINAL_S)
        if not self.activo:
            return
        # Que nadie active el mando con el gesto mientras se prueba.
        if self.control:
            self.control.activo = False
        t = ahora - self._t_fase
        if self._fase == "aplicando" and t >= self._asentar:
            # Solo se esperan las manos con los ajustes de siempre (la
            # referencia); con los demás se mide ya y, si no las ve, falla.
            self._fase = "esperando" if self._i == 0 else "midiendo"
            self._t_fase = ahora
            self._t_ultima_mano = ahora
        elif self._fase == "esperando":
            if r.estado.manos_ok:
                self._fase, self._t_fase = "midiendo", ahora
            elif t > ESPERAR_MANOS_S:
                self.cancelar("opt_sin_manos")
        elif self._fase == "midiendo":
            self._medidas.append((r.estado.manos_ok, r.estado.angulo, stats.total))
            if self.detector_cero and len(self._medidas) % CADA_CUANTAS_DESDE_CERO == 0:
                self._desde_cero.append(len(self.detector_cero.detectar(r.frame)) >= 2)
            if r.estado.manos_ok:
                self._t_ultima_mano = ahora
            elif self._i > 0 and ahora - self._t_ultima_mano > SIN_MANOS_MAX_S:
                res, exp, _ = self._pruebas[self._i]
                print(f"Optimizar {_res(res)} exp {exp} ms: pierde las manos, descartada")
                self._fallidas.append((res, exp))
                self._ultimo_fallo = True
                self._siguiente(ahora)
                return
            if t >= MEDIR_S:
                self._ultimo_fallo = False
                self._guardar_resultado()
                self._siguiente(ahora)

    def _guardar_resultado(self):
        m = self._medidas
        deteccion = 100 * sum(ok for ok, _, _ in m) / max(1, len(m))
        # Temblor: lo que el ángulo se aparta de una línea recta entre la
        # imagen anterior y la siguiente (segunda diferencia / 2). Un giro
        # suave de las manos sigue casi una recta y apenas cuenta; los saltos
        # sueltos de la detección sí. Antes era el salto entre imágenes y
        # mover las manos parecía temblor. Mediana: un volantazo no lo
        # dispara.
        segundas = [abs(c[1] - 2 * b[1] + a[1]) / 2
                    for a, b, c in zip(m, m[1:], m[2:]) if a[0] and b[0] and c[0]]
        temblor = statistics.median(segundas) if segundas else 99.0
        total = statistics.fmean(x[2] for x in m) if m else 999.0
        b = self._desde_cero
        encontrar = 100 * sum(b) / len(b) if b else 100.0
        self._resultados.append({"ajustes": self._pruebas[self._i], "deteccion": deteccion,
                                 "temblor": temblor, "total": total, "encontrar": encontrar})
        print(f"Optimizar {_res(self._pruebas[self._i][0])} exp {self._pruebas[self._i][1]} ms "
              f"gan {self._pruebas[self._i][2]}: {total:.1f} ms, manos {deteccion:.0f} %, "
              f"desde cero {encontrar:.0f} %, temblor {temblor:.2f}°")

    def _elegir(self):
        base = self._resultados[0]
        def al_limite(x):
            # La exposición probada justo antes (más clara) de una que perdió
            # las manos en la misma resolución.
            res, exp, _ = x["ajustes"]
            return any(r == res and e < exp and not any(
                y["ajustes"][0] == res and e < y["ajustes"][1] < exp for y in self._resultados)
                for r, e in self._fallidas)
        validas = [
            x for x in self._resultados
            if x["deteccion"] >= max(DETECCION_MIN, base["deteccion"] - PERDIDA_DETECCION_MAX)
            and x["encontrar"] >= max(ENCONTRAR_MIN, base["encontrar"] - PERDIDA_ENCONTRAR_MAX)
            and x["temblor"] <= max(TEMBLOR_MIN_PERMITIDO, base["temblor"] * TEMBLOR_FACTOR_MAX)
            and not al_limite(x)
        ]
        mejor = min(validas, key=lambda x: x["total"], default=base)
        if mejor is base or mejor["total"] > base["total"] - GANA_MINIMO_MS:
            mejor = base
        res, exp, gan = mejor["ajustes"]
        self.aplicar(res, exp, gan)
        self.ajustes.guardar()
        self._terminar()
        detalle = tr("opt_detalle").format(det=f"{mejor['deteccion']:.0f}",
                                           tem=textos.numero(mejor["temblor"], 2))
        if mejor is base:
            texto = tr("opt_igual").format(ms=f"{base['total']:.0f}")
        else:
            texto = tr("opt_mejor").format(res=_res(res), exp=textos.numero(exp, 1), gan=gan,
                                           ms=f"{mejor['total']:.0f}",
                                           antes=f"{base['total']:.0f}")
        self._mensaje = (texto, detalle, VERDE, None)

    # ------------------------------------------------------------ dibujo
    def dibujar(self, img, ahora):
        if self.activo:
            res, exp, gan = self._pruebas[self._i]
            titulo = tr("opt_titulo").format(i=self._i + 1, n=len(self._pruebas), res=_res(res),
                                             exp=textos.numero(exp, 1), gan=gan)
            sub = tr("opt_" + self._fase)
            if self._fase == "aplicando" and self._ultimo_fallo:
                sub = tr("opt_fallo")
            frac = 0.0
            if self._fase == "midiendo":
                frac = min(1.0, (ahora - self._t_fase) / MEDIR_S)
            SesionGuiada.dibujar_texto(img, titulo, sub, AMBAR,
                                       (self._i + frac) / len(self._pruebas))
        elif self._mensaje and (self._mensaje[3] is None or ahora < self._mensaje[3]):
            texto, sub, color, _ = self._mensaje
            SesionGuiada.dibujar_texto(img, texto, sub, color)
