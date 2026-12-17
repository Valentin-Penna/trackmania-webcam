"""Sesión guiada: la ventana dice qué pose hacer y guarda fotos y datos.

Para qué: ajustar los umbrales (cuándo una mano cuenta como abierta o
cerrada, cuánto ángulo es girar del todo) con poses conocidas. Valentin pidió
(2026-12-16) que las instrucciones salgan en tiempo real y con tiempo de sobra:
cada paso dura PASO_S segundos y los primeros CAMBIO_S son para cambiar de pose
(no cuentan en los datos). A mitad de la parte que cuenta se hace una foto.

Las fotos y un resumen (resumen.json) van a capturas/, que no se sube a Git.
"""

import json
import time

import cv2
import numpy as np

PASO_S = 10.0
CAMBIO_S = 3.0

# (instrucción en pantalla, nombre corto para el resumen)
# Sin tildes: las fuentes de OpenCV solo tienen ASCII.
PASOS = [
    ("Manos como un volante, rectas. Punos cerrados", "recto_punos"),
    ("Gira a la DERECHA (punos cerrados)", "derecha_punos"),
    ("Gira a la IZQUIERDA (punos cerrados)", "izquierda_punos"),
    ("Recto. ABRE la mano IZQUIERDA (soltar gas)", "abre_izquierda"),
    ("Recto. ABRE la mano DERECHA (freno)", "abre_derecha"),
    ("Recto. ABRE las DOS manos", "dos_abiertas"),
    ("Gira a la DERECHA con las manos ABIERTAS", "derecha_abiertas"),
    ("Gira a la IZQUIERDA con las manos ABIERTAS", "izquierda_abiertas"),
]


class SesionGuiada:
    def __init__(self, carpeta, t0=None):
        self.carpeta = carpeta
        carpeta.mkdir(exist_ok=True)
        # t0 tiene que ser el mismo reloj que el "ahora" del primer fotograma.
        # Si se tomaba aquí, salía unas milésimas DESPUÉS, el tiempo daba
        # negativo y el primer fotograma caía en el último paso (pasó el
        # 2026-12-16: la foto del paso 8 se hizo al empezar).
        self.t0 = time.perf_counter() if t0 is None else t0
        self.datos = {nombre: [] for _, nombre in PASOS}
        self.foto_hecha = set()

    def terminada(self, ahora):
        return ahora - self.t0 >= PASO_S * len(PASOS)

    def actualizar(self, img, estado, ahora):
        """Apunta datos del paso actual, hace la foto y dibuja la instrucción."""
        t = max(0.0, ahora - self.t0)
        i = min(int(t // PASO_S), len(PASOS) - 1)
        texto, nombre = PASOS[i]
        dentro = t - i * PASO_S
        cuenta = dentro >= CAMBIO_S

        if cuenta:
            self.datos[nombre].append({
                "manos_ok": estado.manos_ok,
                "angulo": round(estado.angulo, 1),
                "apertura_izq": round(estado.aperturas[0], 2),
                "apertura_der": round(estado.aperturas[1], 2),
                "gas": estado.gas,
                "freno": estado.freno,
            })

        self._dibujar(img, i, texto, dentro, cuenta)

        # Foto a mitad de la parte que cuenta (ya con la instrucción dibujada,
        # para saber luego qué se pedía en cada una).
        if dentro >= CAMBIO_S + (PASO_S - CAMBIO_S) / 2 and nombre not in self.foto_hecha:
            cv2.imwrite(str(self.carpeta / f"{i + 1:02d}_{nombre}.jpg"), img)
            self.foto_hecha.add(nombre)

    def _dibujar(self, img, i, texto, dentro, cuenta):
        if cuenta:
            sub = f"Paso {i + 1}/{len(PASOS)}  -  quedan {PASO_S - dentro:.0f} s"
            color = (151, 221, 192)
        else:
            sub = f"Paso {i + 1}/{len(PASOS)}  -  cambia de pose: {CAMBIO_S - dentro:.0f} s"
            color = (117, 199, 250)
        self.dibujar_texto(img, texto, sub, color, dentro / PASO_S)

    @staticmethod
    def dibujar_texto(img, texto, sub="", color=(151, 221, 192), progreso=None):
        """Recuadro de instrucciones arriba de la imagen (también para --mensaje)."""
        alto, ancho = img.shape[:2]
        y = 52
        zona = img[y:y + 70]
        img[y:y + 70] = cv2.addWeighted(zona, 0.35, zona * 0, 0.65, 0)
        escala = 0.62
        (w, _), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala, 2)
        while w > ancho - 20 and escala > 0.4:
            escala -= 0.04
            (w, _), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, escala, 2)
        cv2.putText(img, texto, ((ancho - w) // 2, y + 28), cv2.FONT_HERSHEY_SIMPLEX,
                    escala, (255, 255, 255), 2, cv2.LINE_AA)
        if sub:
            (w, _), _ = cv2.getTextSize(sub, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.putText(img, sub, ((ancho - w) // 2, y + 56), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, color, 1, cv2.LINE_AA)
        if progreso is not None:  # barra de progreso del paso
            cv2.rectangle(img, (0, y + 66), (int(ancho * progreso), y + 70), color, -1)

    def guardar_resumen(self):
        resumen = {}
        for _, nombre in PASOS:
            filas = self.datos[nombre]
            ok = [f for f in filas if f["manos_ok"]]
            r = {"fotogramas": len(filas),
                 "con_dos_manos_%": round(100 * len(ok) / max(1, len(filas)))}
            if ok:
                for k in ("angulo", "apertura_izq", "apertura_der"):
                    v = np.array([f[k] for f in ok])
                    r[k] = {"media": round(float(v.mean()), 2),
                            "min": round(float(v.min()), 2),
                            "max": round(float(v.max()), 2)}
                r["gas_%"] = round(100 * sum(f["gas"] for f in ok) / len(ok))
                r["freno_%"] = round(100 * sum(f["freno"] for f in ok) / len(ok))
            resumen[nombre] = r
        ruta = self.carpeta / "resumen.json"
        ruta.write_text(json.dumps(resumen, indent=2, ensure_ascii=False))
        return ruta
