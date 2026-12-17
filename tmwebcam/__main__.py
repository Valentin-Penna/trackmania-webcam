"""Programa principal: cámara → manos → volante → dibujo.

Uso:
  python -m tmwebcam                 abre la ventana y crea el mando virtual
                                     (Q o Esc salir, C activar/desactivar el
                                     mando, F pantalla completa)
  python -m tmwebcam --prueba 10     10 s midiendo fps y latencia; al acabar
                                     muestra los números
  python -m tmwebcam --prueba 10 --guardar   además guarda una foto cada 2 s
                                     en capturas/
  python -m tmwebcam --guiado        sesión guiada: la ventana dice qué pose
                                     hacer, hace una foto por paso y guarda
                                     capturas/resumen.json (ver guiado.py)

Norma (pedida por Valentin el 2026-12-16): la cámara NUNCA se usa sin que se
vea. Por eso no existe modo sin ventana: la prueba también abre la ventana en
directo, y las fotos solo se guardan si se pide con --guardar.
"""

import argparse
import time
from pathlib import Path

import cv2
import numpy as np

from .ajustes import Ajustes
from .camara import Camara
from .control import Control
from .estadisticas import Estadisticas
from .optimizar import Optimizador
from . import textos
from .guiado import SesionGuiada
from .hud import dibujar_hud
from .manos import DetectorManos
from .mando import MandoVirtual
from .panel import Panel
from .procesador import Procesador
from .volante import Volante

VENTANA = "Trackmania webcam"
CARPETA_CAPTURAS = Path(__file__).resolve().parent.parent / "capturas"


# Tamaño con el que se enseña la imagen (y se dan las manos, ver procesador.py).
ANCHO_VISTA, ALTO_VISTA = 640, 480

def main():
    args = argparse.ArgumentParser()
    args.add_argument("--camara", type=int, default=0, help="número de /dev/videoN")
    args.add_argument("--prueba", type=float, default=0,
                      help="segundos de prueba midiendo fps y latencia (0 = sin límite)")
    args.add_argument("--guardar", action="store_true",
                      help="en la prueba, guardar una foto cada 2 s en capturas/")
    args.add_argument("--guiado", action="store_true",
                      help="sesión guiada con instrucciones en pantalla y fotos")
    # Exposición y ganancia: por defecto las del panel de ajustes
    # (ajustes.json). Por línea de órdenes se pueden forzar; 0 = automática.
    args.add_argument("--exposicion", type=int, default=None,
                      help="exposición manual en décimas de ms (50 = 5 ms); 0 = automática")
    args.add_argument("--ganancia", type=int, default=None,
                      help="ganancia 0-100 para compensar la exposición corta")
    args.add_argument("--mensaje", default=None,
                      help="texto fijo arriba de la ventana (instrucciones de una prueba)")
    args.add_argument("--sin-mando", action="store_true",
                      help="no crear el mando virtual (solo ver la detección)")
    args.add_argument("--activo", action="store_true",
                      help="empezar con el mando ya activado (por defecto, desactivado)")
    args = args.parse_args()
    sesion = None
    brillos = []

    # Ajustes compartidos: el panel los cambia y volante/control los leen en
    # cada fotograma (ver ajustes.py).
    ajustes = Ajustes.cargar()
    # Idioma guardado (botón ES/EN del panel).
    textos.idioma = ajustes.idioma if ajustes.idioma in textos.TEXTOS else "es"
    if args.exposicion is None:
        exposicion = round(ajustes.exposicion_ms * 10)
        ganancia = round(args.ganancia if args.ganancia is not None else ajustes.ganancia)
    else:
        exposicion = args.exposicion or None   # 0 → automática
        ganancia = args.ganancia if args.exposicion else None
    # Resolución del panel de ajustes (640×480 o 320×240).
    ancho = int(ajustes.resolucion)
    camara = Camara(args.camara, ancho, ancho * 3 // 4, exposicion=exposicion, ganancia=ganancia)
    detector = DetectorManos()
    volante = Volante(ajustes)
    print(f"Cámara a {camara.resolucion()}")
    # La detección y el input van en su propio hilo (ver procesador.py); este
    # bucle solo pinta la ventana con el último resultado.
    mando = None if args.sin_mando else MandoVirtual(ajustes)
    if mando:
        print(f"Mando virtual creado en {mando.ruta}")
    control = Control(mando, activo=args.activo, ajustes=ajustes)
    procesador = Procesador(camara, detector, volante, control)

    numero = 0
    # Retraso por etapas y fps (ver estadisticas.py); lo enseñan la barra de
    # arriba de la cámara (total) y la pestaña "Retraso" del panel.
    stats = Estadisticas(camara.exposicion_ms)
    t_inicio = time.perf_counter()
    latencias, con_dos_manos, total = [], 0, 0
    capturas_guardadas = 0
    if args.guardar:
        CARPETA_CAPTURAS.mkdir(exist_ok=True)
    # Siempre con ventana: la cámara nunca funciona sin que se vea.
    cv2.namedWindow(VENTANA, cv2.WINDOW_NORMAL)
    # A pantalla completa por defecto (pedido por Valentin, 2026-12-16): así
    # se ven bien las instrucciones y el volante desde lejos. F lo alterna.
    completa = True
    cv2.setWindowProperty(VENTANA, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    # Panel (pestañas Retraso/Ajustes) a la derecha de la imagen, con ratón.
    def aplicar_camara(resolucion, exposicion_ms, ganancia):
        """Pone resolución, exposición y ganancia (panel y modo Optimizar)."""
        ajustes.resolucion, ajustes.exposicion_ms, ajustes.ganancia = resolucion, exposicion_ms, ganancia
        camara.poner_exposicion(exposicion_ms, ganancia)
        # Si cambia la resolución se reabre la cámara (~1 s); al abrirse vuelve
        # a recibir la exposición y la ganancia de arriba (ver camara.py).
        camara.cambiar_resolucion(int(resolucion), int(resolucion) * 3 // 4)
        stats.exposicion_ms = exposicion_ms

    def cambiar_camara():
        aplicar_camara(ajustes.resolucion, ajustes.exposicion_ms, ajustes.ganancia)

    # Segundo detector, "desde cero", solo para el modo Optimizar (se crea al
    # usarlo la primera vez: tarda ~1 s y gasta memoria).
    detector_cero = []

    def crear_optimizador():
        if not detector_cero:
            detector_cero.append(DetectorManos(desde_cero=True))
        optimizador.detector_cero = detector_cero[0]

    optimizador = Optimizador(ajustes, aplicar_camara, control)
    ahora = time.perf_counter()

    def alternar_optimizar():
        if optimizador.activo:
            optimizador.cancelar()
        else:
            crear_optimizador()
            optimizador.empezar(ahora)

    # La imagen se enseña siempre a 640×480 (si la cámara va a 320×240 se
    # amplía solo para verla), así el panel siempre empieza en x = 640.
    panel = Panel(ajustes, stats, x0=ANCHO_VISTA, al_cambiar_camara=cambiar_camara,
                  al_optimizar=alternar_optimizar)
    cv2.setMouseCallback(VENTANA, panel.raton)

    try:
        while True:
            r = procesador.siguiente(numero)
            if r is None:
                print("La cámara no manda imágenes")
                break
            ahora = r.t_listo
            # Retraso total = todas las etapas desde que mueves la mano hasta
            # que sale el input (sin el juego). Antes solo se contaba el
            # proceso (~16 ms) y el real era bastante mayor (2026-12-17).
            stats.actualizar(r)
            latencia_ms, fps = stats.total, stats.fps
            numero = r.numero
            frame, estado = r.frame, r.estado
            if frame.shape[1] != ANCHO_VISTA:
                frame = cv2.resize(frame, (ANCHO_VISTA, ALTO_VISTA))
            optimizador.actualizar(r, stats, ahora)
            panel.optimizando = optimizador.activo

            dibujar_hud(frame, r.manos, estado, fps, latencia_ms, control)

            if args.mensaje:
                # Mismo recuadro que la sesión guiada, con un texto fijo.
                SesionGuiada.dibujar_texto(frame, args.mensaje,
                                           f"quedan {max(0, args.prueba - (ahora - t_inicio)):.0f} s"
                                           if args.prueba else "")

            if args.guiado:
                if sesion is None:
                    sesion = SesionGuiada(CARPETA_CAPTURAS, t0=ahora)
                sesion.actualizar(frame, estado, ahora)

            optimizador.dibujar(frame, ahora)
            ventana = np.hstack([frame, panel.dibujar(frame.shape[0])])
            # El globo del botón "!" va encima de todo (puede tapar la cámara).
            panel.dibujar_globo(ventana)
            cv2.imshow(VENTANA, ventana)
            # waitKeyEx da también flechas y teclas especiales (pestaña
            # Controles). Si la tecla era para elegir una, no es un atajo.
            codigo = cv2.waitKeyEx(1)
            if panel.tecla(codigo):
                codigo = -1
            # Atajos solo con teclas normales: una flecha (65361…) tiene en sus
            # 8 bits bajos el código de "Q" y cerraría el programa.
            tecla = codigo if 0 <= codigo < 256 else -1
            # Esc con el modo Optimizar en marcha lo cancela (no cierra).
            if tecla == 27 and optimizador.activo:
                optimizador.cancelar()
            elif tecla in (ord("q"), 27):
                break
            # Botón "×" del panel.
            if panel.cerrar:
                break
            if tecla == ord("o"):
                alternar_optimizar()
            if tecla == ord("c"):
                control.alternar()
            if tecla == ord("f"):
                completa = not completa
                cv2.setWindowProperty(VENTANA, cv2.WND_PROP_FULLSCREEN,
                                      cv2.WINDOW_FULLSCREEN if completa else cv2.WINDOW_NORMAL)
            if sesion is not None and sesion.terminada(ahora):
                break

            if args.prueba:
                total += 1
                latencias.append(latencia_ms)
                con_dos_manos += estado.manos_ok
                # Brillo medio de la imagen (0-255), para comparar exposiciones.
                if total % 10 == 0:
                    brillos.append(float(r.frame.mean()))
                # Solo con --guardar: una foto cada 2 s para revisar el dibujo.
                if args.guardar and ahora - t_inicio > capturas_guardadas * 2:
                    cv2.imwrite(str(CARPETA_CAPTURAS / f"prueba_{capturas_guardadas:02d}.jpg"), frame)
                    capturas_guardadas += 1
                if ahora - t_inicio >= args.prueba:
                    break
    finally:
        procesador.parar()
        if mando:
            mando.cerrar()  # suelta todo antes de desaparecer
        camara.cerrar()
        detector.cerrar()
        for d in detector_cero:
            d.cerrar()
        cv2.destroyAllWindows()

    if sesion is not None:
        print(f"Sesión guiada guardada en {sesion.guardar_resumen()}")

    if args.prueba and latencias:
        latencias.sort()
        dur = time.perf_counter() - t_inicio
        print(f"Fotogramas: {total} en {dur:.1f} s → {total / dur:.1f} fps")
        print(f"Retraso total (sin el juego): mediana {latencias[len(latencias) // 2]:.0f} ms, "
              f"peor 5 % {latencias[int(len(latencias) * 0.95)]:.0f} ms")
        print(f"Con dos manos: {100 * con_dos_manos / total:.0f} % de los fotogramas")
        print(f"Brillo medio de la imagen: {sum(brillos) / max(1, len(brillos)):.0f} / 255")
        if args.guardar:
            print(f"Fotos guardadas en {CARPETA_CAPTURAS}")


if __name__ == "__main__":
    main()
