"""Textos de la ventana en español e inglés (botón ES/EN del panel).

Pedido por Valentin el 2026-12-17: botón para poner la app en inglés y un
botón "!" en cada etapa del retraso y en cada ajuste que, con el ratón
encima, explica qué es, si cambia el retraso y cómo se puede reducir.

Todo el texto de la ventana sale de aquí con tr(); así se cambia de idioma
al momento sin reiniciar. OpenCV 5 ya dibuja tildes y ñ (las fuentes
antiguas no podían, por eso antes todo iba sin tildes).
"""

# Idioma actual ("es" o "en"). Lo pone __main__.py al arrancar (desde
# ajustes.json) y lo cambia panel.py al pulsar el botón.
idioma = "es"

TEXTOS = {
    "es": {
        # --- barra de arriba y dibujo sobre la cámara (hud.py)
        "retraso": "retraso",
        "sin_manos": "SIN MANOS",
        "mando_on": "MANDO ON",
        "mando_off": "MANDO OFF",
        "dos_manos": "2 MANOS",
        "gas": "GAS",
        "freno": "FRENO",
        "activar": "activar",
        "desactivar": "desactivar",
        "linea_activar": "manos aquí 1 s = {}",
        "reiniciar": "reiniciar (R)",
        # --- panel
        "pestana_retraso": "Retraso",
        "pestana_ajustes": "Ajustes",
        "retraso_total": "Retraso total",
        "sin_juego": "sin contar el juego",
        "medido": "medido",
        "calculado": "calc.",
        "auto": "auto",
        "grafica": "Total, últimos 10 s",
        "pie_ajustes": "Arrastra con el ratón. Se guarda solo.",
        "decimal": ",",
        # --- pestaña Controles (teclas.py)
        "pestana_controles": "Controles",
        "tecla_LT": "Gatillo LT", "tecla_SPACE": "Espacio", "tecla_ENTER": "Enter",
        "tecla_BACKSPACE": "Borrar", "tecla_TAB": "Tab", "tecla_DELETE": "Supr",
        "tecla_UP": "Arriba", "tecla_DOWN": "Abajo", "tecla_LEFT": "Izquierda",
        "tecla_RIGHT": "Derecha", "tecla_LEFTSHIFT": "Mayús", "tecla_LEFTCTRL": "Ctrl",
        "pulsa_tecla": "Pulsa una tecla",
        "tecla_usada": "Esa tecla ya la usa \"{}\"",
        "tecla_no_vale": "Esa tecla no se puede usar",
        "pie_controles_1": "Clic en una tecla y pulsa la nueva.",
        "pie_controles_2": "Clic derecho: la de siempre. Esc: cancelar.",
        "gas_cerrada": "Cerrada = acelera     Abierta = suelta",
        "gas_abierta": "Abierta = acelera     Cerrada = suelta",
        "freno_abierta": "Abierta = frena     Cerrada = suelta",
        "freno_cerrada": "Cerrada = frena     Abierta = suelta",
        "gesto_reiniciar": "Gesto: manos juntas en el centro {} s",
        "gesto_girar": "Gesto: inclinar las manos (stick izquierdo)",
        "gesto_activar": "Gesto: manos arriba 1 s, o tecla C",
        # --- modo Optimizar (optimizar.py)
        "optimizar": "Optimizar",
        "cancelar": "Cancelar",
        "optimizar_info": ("Optimizar",
                           "Prueba sola varias resoluciones y exposiciones (subiendo la "
                           "ganancia para compensar) mientras tienes las manos delante de la "
                           "cámara, moviéndolas como al conducir, durante 1 minuto más o "
                           "menos. Si con alguna deja de verlas, la descarta. Solo cambia si "
                           "gana 2 ms o más y si con el ajuste nuevo sabe volver a encontrar "
                           "tus manos desde cero. Mientras tanto el mando está apagado. Tecla "
                           "O o Esc para cancelar."),
        "opt_titulo": "Optimizando {i}/{n}: {res}, exposición {exp} ms, ganancia {gan}",
        "opt_aplicando": "Cambiando los ajustes de la cámara...",
        "opt_esperando": "Pon las dos manos delante de la cámara para empezar",
        "opt_midiendo": "Midiendo: conduce con normalidad, puedes mover las manos  (Esc = cancelar)",
        "opt_fallo": "Con eso no se veían las manos: probando el siguiente...",
        "opt_mejor": "Listo: {res}, exposición {exp} ms, ganancia {gan}: {ms} ms (antes {antes})",
        "opt_igual": "Lo que tenías ya era lo mejor ({ms} ms)",
        "opt_detalle": "Manos vistas {det} %, temblor {tem}°. Guardado.",
        "opt_cancelado": "Optimización cancelada: todo sigue como estaba",
        "opt_sin_manos": "No se vieron las manos: todo sigue como estaba",
    },
    "en": {
        "retraso": "delay",
        "sin_manos": "NO HANDS",
        "mando_on": "PAD ON",
        "mando_off": "PAD OFF",
        "dos_manos": "2 HANDS",
        "gas": "GAS",
        "freno": "BRAKE",
        "activar": "turn on",
        "desactivar": "turn off",
        "linea_activar": "hands here 1 s = {}",
        "reiniciar": "restart (R)",
        "pestana_retraso": "Delay",
        "pestana_ajustes": "Settings",
        "retraso_total": "Total delay",
        "sin_juego": "game not included",
        "medido": "measured",
        "calculado": "calc.",
        "auto": "auto",
        "grafica": "Total, last 10 s",
        "pie_ajustes": "Drag with the mouse. Saved automatically.",
        "decimal": ".",
        "pestana_controles": "Controls",
        "tecla_LT": "LT trigger", "tecla_SPACE": "Space", "tecla_ENTER": "Enter",
        "tecla_BACKSPACE": "Backspace", "tecla_TAB": "Tab", "tecla_DELETE": "Delete",
        "tecla_UP": "Up", "tecla_DOWN": "Down", "tecla_LEFT": "Left",
        "tecla_RIGHT": "Right", "tecla_LEFTSHIFT": "Shift", "tecla_LEFTCTRL": "Ctrl",
        "pulsa_tecla": "Press a key",
        "tecla_usada": "\"{}\" already uses that key",
        "tecla_no_vale": "That key can't be used",
        "pie_controles_1": "Click a key and press the new one.",
        "pie_controles_2": "Right click: default. Esc: cancel.",
        "gas_cerrada": "Closed = gas     Open = release",
        "gas_abierta": "Open = gas     Closed = release",
        "freno_abierta": "Open = brake     Closed = release",
        "freno_cerrada": "Closed = brake     Open = release",
        "gesto_reiniciar": "Gesture: hands together in the middle {} s",
        "gesto_girar": "Gesture: tilt your hands (left stick)",
        "gesto_activar": "Gesture: hands up 1 s, or C key",
        "optimizar": "Optimize",
        "cancelar": "Cancel",
        "optimizar_info": ("Optimize",
                           "Tries several resolutions and exposures on its own (raising the "
                           "gain to make up) while you keep your hands in front of the "
                           "camera, moving them as when driving, for about a minute. Any "
                           "setting that loses your hands is dropped. It only changes if it "
                           "saves 2 ms or more and the new setting can find your hands from "
                           "scratch. The pad is off meanwhile. Press O or Esc to cancel."),
        "opt_titulo": "Optimizing {i}/{n}: {res}, exposure {exp} ms, gain {gan}",
        "opt_aplicando": "Changing camera settings...",
        "opt_esperando": "Put both hands in front of the camera to start",
        "opt_midiendo": "Measuring: drive normally, you can move your hands  (Esc = cancel)",
        "opt_fallo": "Hands were lost with that: trying the next one...",
        "opt_mejor": "Done: {res}, exposure {exp} ms, gain {gan}: {ms} ms (was {antes})",
        "opt_igual": "Your settings were already the best ({ms} ms)",
        "opt_detalle": "Hands seen {det} %, jitter {tem}°. Saved.",
        "opt_cancelado": "Optimization cancelled: everything stays as it was",
        "opt_sin_manos": "Hands not found: everything stays as it was",
    },
}

# Etapas del retraso: (nombre, explicación del botón "!"). Mismas claves que
# estadisticas.ETAPAS; "total" es el del número grande.
ETAPAS = {
    "es": {
        "total": ("Retraso total",
                  "Suma de todas las etapas de abajo: desde que mueves la mano hasta "
                  "que el mando virtual manda el input. No incluye lo que tarda el "
                  "juego en usarlo ni el monitor en enseñarlo, que depende de los fps "
                  "del juego y de la pantalla."),
        "espera": ("Espera al fotograma",
                   "La cámara hace una foto cada 1/fps segundos y tu mano se mueve en "
                   "cualquier momento, así que de media espera medio intervalo hasta la "
                   "siguiente foto. Se calcula con los fps. Solo baja con una cámara más "
                   "rápida: a 60 fps serían 8 ms y a 120 fps unos 4 ms."),
        "exposicion": ("Exposición",
                       "Cada foto se toma durante todo el tiempo de exposición, así que de "
                       "media llega la mitad de ese tiempo tarde. Se calcula con el ajuste "
                       "\"Exposición cámara\". Bajarla reduce el retraso pero oscurece la "
                       "imagen; se compensa con más luz o más ganancia."),
        "usb": ("USB + driver",
                "Desde que la imagen llega al ordenador por USB hasta que el programa la "
                "recoge. Se mide con la marca de tiempo que pone Linux. Si sube, conecta "
                "la cámara directamente al PC (sin hub ni alargador) y cierra otros "
                "programas que la usen."),
        "descomprimir": ("Descomprimir",
                         "La cámara manda cada imagen comprimida en JPEG para que quepan 30 "
                         "fps por el USB, y el programa tiene que descomprimirla. A 640×480 "
                         "son unos 2 ms; depende del procesador y apenas se puede bajar."),
        "cola": ("Cola",
                 "Lo que espera la imagen hasta que la detección termina con la anterior. "
                 "Lo normal es casi 0. Si sube, el ordenador va justo: cierra programas "
                 "pesados o baja los gráficos del juego."),
        "deteccion": ("Detección manos",
                      "MediaPipe busca las manos y sus 21 puntos en la imagen. Es la parte "
                      "más pesada del programa y la hace el procesador, así que baja si el "
                      "ordenador va menos cargado (el juego compite con ella)."),
        "mando": ("Volante + mando",
                  "Calcula el ángulo del volante, si cada mano está abierta o cerrada y "
                  "los gestos, y manda el input al mando virtual. Tarda menos de 1 ms; "
                  "no hace falta reducirlo."),
    },
    "en": {
        "total": ("Total delay",
                  "Sum of all the stages below: from when you move your hand until the "
                  "virtual pad sends the input. It does not include how long the game "
                  "takes to use it or the monitor to show it, which depends on the "
                  "game's fps and your screen."),
        "espera": ("Waiting for frame",
                   "The camera takes a photo every 1/fps seconds and your hand moves at "
                   "any moment, so on average it waits half an interval for the next "
                   "photo. Calculated from the fps. Only a faster camera lowers it: "
                   "8 ms at 60 fps and about 4 ms at 120 fps."),
        "exposicion": ("Exposure",
                       "Each photo is taken over the whole exposure time, so on average it "
                       "arrives half of that time late. Calculated from the \"Camera "
                       "exposure\" setting. Lowering it reduces the delay but darkens the "
                       "image; make up for it with more light or more gain."),
        "usb": ("USB + driver",
                "From when the image reaches the computer over USB until the program "
                "picks it up. Measured with the timestamp Linux adds. If it rises, plug "
                "the camera straight into the PC (no hub or extension) and close other "
                "programs using it."),
        "descomprimir": ("Decoding",
                         "The camera sends each image compressed as JPEG so 30 fps fit "
                         "through USB, and the program has to decode it. At 640×480 it "
                         "takes about 2 ms; it depends on the CPU and can barely be lowered."),
        "cola": ("Queue",
                 "How long the image waits until detection finishes the previous one. "
                 "Normally close to 0. If it rises, the computer is struggling: close "
                 "heavy programs or lower the game's graphics."),
        "deteccion": ("Hand detection",
                      "MediaPipe finds the hands and their 21 points in the image. It is "
                      "the heaviest part of the program and runs on the CPU, so it drops "
                      "when the computer is less busy (the game competes with it)."),
        "mando": ("Wheel + pad",
                  "Works out the wheel angle, whether each hand is open or closed and "
                  "the gestures, and sends the input to the virtual pad. Takes under "
                  "1 ms; no need to reduce it."),
    },
}

# Ajustes: (nombre, unidad, explicación del botón "!"). Mismas claves que
# ajustes.LISTA. Cada explicación dice si cambia el retraso.
AJUSTES = {
    "es": {
        "altura_activar": ("Altura línea activar", "%",
                           "Altura de la línea discontinua de arriba, en % de la imagen. "
                           "Con las dos manos por encima 1 s se activa o desactiva el mando. "
                           "Más baja es más cómoda, pero es más fácil activarlo sin querer. "
                           "No cambia el retraso."),
        "tiempo_aplauso": ("Tiempo manos juntas (R)", "s",
                           "Cuánto hay que mantener las manos juntas en el centro para pulsar "
                           "R y reiniciar el mapa. Menos tiempo reinicia antes, pero es más "
                           "fácil reiniciar sin querer al juntar las manos. No cambia el "
                           "retraso del volante."),
        "distancia_aplauso": ("Distancia manos juntas", "palmas",
                              "Lo cerca que tienen que estar las manos para que cuenten como "
                              "juntas (y reinicie), en anchos de palma. Más alto lo detecta mejor con poca "
                              "luz, pero puede reiniciar si conduces con las manos muy juntas. "
                              "No cambia el retraso."),
        "giro_maximo": ("Giro máximo", "grados",
                        "Ángulo de las manos con el que el coche gira al máximo. Con menos "
                        "grados giras más moviendo menos, pero cuesta más ser preciso. No "
                        "cambia el retraso, aunque con menos grados llegas antes al giro "
                        "completo."),
        "giro_minimo": ("Giro mínimo (zona muerta)", "grados",
                        "Por debajo de este ángulo el coche va recto, para que el temblor de "
                        "las manos no lo haga girar. Más bajo responde antes a giros pequeños, "
                        "pero el coche puede culebrear en las rectas. No cambia el retraso."),
        "prediccion_ms": ("Predicción del giro", "ms",
                          "Adelanta el giro según lo rápido que mueves las manos, para "
                          "compensar el retraso de la cámara. Con 20-40 ms el coche empieza "
                          "a girar antes, pero en los volantazos puede pasarse un poco. 0 = "
                          "apagada. Solo afecta al giro, no al gas ni al freno."),
        "exposicion_ms": ("Exposición cámara", "ms",
                          "Tiempo que la cámara recoge luz en cada foto. Más exposición da "
                          "una imagen más clara, pero cada 2 ms añaden 1 ms de retraso y las "
                          "manos en movimiento salen más borrosas. Antes de subirla, mejor "
                          "más luz o más ganancia."),
        "ganancia": ("Ganancia cámara", "",
                     "Amplifica la señal de la cámara para aclarar la imagen sin añadir "
                     "retraso. Con mucha, la imagen sale con más grano y la detección de las "
                     "manos puede fallar algo más. Es lo primero que conviene subir si la "
                     "imagen sale oscura."),
        "resolucion": ("Resolución cámara", "",
                       "Tamaño de la imagen que manda la cámara. Tu cámara da 30 fps en "
                       "las dos, así que bajarla solo ahorra descomprimir y algo de USB "
                       "(1-3 ms). A cambio, con menos píxeles puede costar más ver las "
                       "manos si estás lejos o hay poca luz."),
    },
    "en": {
        "altura_activar": ("Activation line height", "%",
                           "Height of the dashed line at the top, as % of the image. Holding "
                           "both hands above it for 1 s turns the pad on or off. Lower is more "
                           "comfortable, but easier to trigger by accident. Does not change "
                           "the delay."),
        "tiempo_aplauso": ("Hands-together time (R)", "s",
                           "How long you must keep your hands together in the middle to "
                           "press R and restart the map. Less time restarts sooner, but makes "
                           "accidental restarts easier. Does not change the steering delay."),
        "distancia_aplauso": ("Hands-together distance", "palms",
                              "How close the hands must be to count as together (and restart), in palm "
                              "widths. Higher detects it better in low light, but may restart "
                              "if you drive with your hands very close. Does not change the "
                              "delay."),
        "giro_maximo": ("Max steering", "degrees",
                        "Hand angle at which the car steers fully. Fewer degrees means more "
                        "steering with less movement, but it is harder to be precise. Does "
                        "not change the delay, though with fewer degrees you reach full lock "
                        "sooner."),
        "giro_minimo": ("Min steering (deadzone)", "degrees",
                        "Below this angle the car goes straight, so shaky hands do not make "
                        "it steer. Lower reacts sooner to small turns, but the car may wobble "
                        "on straights. Does not change the delay."),
        "prediccion_ms": ("Steering prediction", "ms",
                          "Moves the steering ahead based on how fast your hands move, to "
                          "make up for the camera delay. With 20-40 ms the car starts turning "
                          "sooner, but may overshoot a little on sharp turns. 0 = off. Only "
                          "affects steering, not gas or brake."),
        "exposicion_ms": ("Camera exposure", "ms",
                          "How long the camera collects light for each photo. More exposure "
                          "gives a brighter image, but every 2 ms adds 1 ms of delay and "
                          "moving hands get blurrier. Try more light or more gain first."),
        "ganancia": ("Camera gain", "",
                     "Amplifies the camera signal to brighten the image without adding "
                     "delay. Too much makes the image grainy and hand detection may fail a "
                     "bit more. The first thing to raise if the image is dark."),
        "resolucion": ("Camera resolution", "",
                       "Size of the image the camera sends. Your camera gives 30 fps at "
                       "both, so lowering it only saves decoding and a bit of USB "
                       "(1-3 ms). In exchange, with fewer pixels it may be harder to see "
                       "your hands if you are far away or the light is low."),
    },
}

# Pestaña Controles: (nombre, explicación del botón "!") de cada acción.
CONTROLES = {
    "es": {
        "gas": ("Acelerar (mano izquierda)",
                "Tecla que se mantiene pulsada mientras haces el gesto de acelerar (por "
                "defecto W, la de Trackmania). En el recuadro de abajo eliges el gesto: "
                "por defecto cerrar la mano izquierda acelera y abrirla suelta; haz clic "
                "en él para invertirlo. No cambia el retraso."),
        "freno": ("Frenar (mano derecha)",
                  "Lo que se usa para frenar: el gatillo LT del mando virtual (por defecto) "
                  "o una tecla, por ejemplo S. En el recuadro de abajo eliges el gesto: por "
                  "defecto abrir la mano derecha frena y cerrarla suelta; haz clic en él "
                  "para invertirlo. No cambia el retraso."),
        "reiniciar": ("Reiniciar",
                      "Tecla que se pulsa una vez al mantener las manos juntas en el centro, "
                      "para reiniciar el mapa (por defecto R). El tiempo y la distancia se "
                      "cambian en Ajustes. Solo funciona con el mando activado."),
        "girar": ("Girar",
                  "Como un volante invisible: el ángulo de la línea entre las dos palmas "
                  "mueve el stick izquierdo del mando virtual, poco o mucho según lo que "
                  "inclines. Da igual si las manos están abiertas o cerradas. Se ajusta en "
                  "Ajustes (giro máximo, mínimo y predicción)."),
        "activar": ("Activar el mando",
                    "Sube las dos manos por encima de la línea discontinua durante 1 s (o "
                    "pulsa C) para encender o apagar el mando. Apagado no se manda nada al "
                    "juego: sirve para usar el teclado o el ratón sin que el coche se mueva."),
    },
    "en": {
        "gas": ("Accelerate (left hand)",
                "Key held down while you make the accelerate gesture (W by default, "
                "Trackmania's). The box below sets the gesture: by default closing the "
                "left hand accelerates and opening it releases; click it to swap. Does "
                "not change the delay."),
        "freno": ("Brake (right hand)",
                  "What is used to brake: the virtual pad's LT trigger (default) or a key, "
                  "for example S. The box below sets the gesture: by default opening the "
                  "right hand brakes and closing it releases; click it to swap. Does not "
                  "change the delay."),
        "reiniciar": ("Restart",
                      "Key pressed once when you hold your hands together in the middle, to "
                      "restart the map (R by default). Time and distance are in Settings. "
                      "Only works with the pad turned on."),
        "girar": ("Steer",
                  "Like an invisible wheel: the angle of the line between your palms moves "
                  "the virtual pad's left stick, a little or a lot depending on the tilt. "
                  "Open or closed hands make no difference. Tuned in Settings (max, min "
                  "and prediction)."),
        "activar": ("Turn the pad on/off",
                    "Raise both hands above the dashed line for 1 s (or press C) to turn "
                    "the pad on or off. When off nothing is sent to the game: useful to use "
                    "the keyboard or mouse without the car moving."),
    },
}


def control(clave):
    """(nombre, explicación) de una acción de la pestaña Controles."""
    return CONTROLES[idioma][clave]


def tr(clave):
    """Texto suelto en el idioma actual."""
    return TEXTOS[idioma][clave]


def etapa(clave):
    """(nombre, explicación) de una etapa del retraso."""
    return ETAPAS[idioma][clave]


def ajuste(campo):
    """(nombre, unidad, explicación) de un ajuste."""
    return AJUSTES[idioma][campo]


def numero(valor, decimales):
    """Número con coma en español y punto en inglés."""
    return f"{valor:.{decimales}f}".replace(".", tr("decimal"))
