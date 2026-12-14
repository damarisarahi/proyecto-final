import os
import math
import struct
import random
import socket
import threading
import tkinter as tk
import pygame

from PIL import Image, ImageTk, ImageOps

# ================= LÓGICA DEL JUEGO =================

try:
    from juego.logica import ganador
except ImportError:
    try:
        from game_logic import ganador
    except ImportError:
        def ganador(jugada1, jugada2):
            if jugada1 == jugada2:
                return "¡Empate!"
            gana = {
                ("piedra", "tijera"),
                ("papel", "piedra"),
                ("tijera", "papel")
            }
            if (jugada1, jugada2) in gana:
                return "¡Ganaste!"
            return "¡Perdiste!"


# ================= CONFIGURACIÓN =================

BASE = os.path.dirname(os.path.abspath(__file__))
RUTA_IMAGENES = os.path.join(BASE, "Imagenes")

FONDO = "#090914"
PANEL = "#17172B"
TARJETA = "#22223D"
BLANCO = "#FFFFFF"
CYAN = "#00F5FF"
MAGENTA = "#FF00E5"
VERDE = "#39FF14"
AMARILLO = "#FFE600"
ROJO = "#FF3864"
MORADO = "#8B5CF6"

PUERTO = 5000

ventana = tk.Tk()
ventana.title("TEAM 17 ARCADE SYSTEM")
ventana.geometry("1100x750")
ventana.configure(bg=FONDO)
ventana.resizable(False, False)

victorias = 0
derrotas = 0
empates = 0
cliente_lan = None
botones_lan = []
partida_lan = 0


# ================= SISTEMA DE SONIDO =================

MUSICA_MENU = None
SONIDO_DISPONIBLE = False


def crear_musica_arcade():
    global MUSICA_MENU, SONIDO_DISPONIBLE

    try:
        frecuencia_muestreo = 22050

        pygame.mixer.init(
            frequency=frecuencia_muestreo,
            size=-16,
            channels=1,
            buffer=512
        )

        # Melodía original estilo videojuego retro de 8 bits
        notas = [
            523, 659, 784, 1047,
            784, 1047, 1175, 1047,
            880, 784, 659, 784,
            523, 659, 784, 659,
            523, 392, 440, 523,
            659, 784, 1047, 784,
            659, 523, 392, 523
        ]

        audio = bytearray()

        for nota in notas:
            duracion = 0.16
            cantidad = int(frecuencia_muestreo * duracion)

            for i in range(cantidad):
                tiempo = i / frecuencia_muestreo

                onda = (
                    1 if math.sin(2 * math.pi * nota * tiempo) >= 0
                    else -1
                )

                volumen = 0.16

                if i < 250:
                    volumen *= i / 250

                if i > cantidad - 400:
                    volumen *= max(0, (cantidad - i) / 400)

                muestra = int(32767 * volumen * onda)
                audio.extend(struct.pack("<h", muestra))

        MUSICA_MENU = pygame.mixer.Sound(buffer=bytes(audio))
        MUSICA_MENU.set_volume(0.35)
        SONIDO_DISPONIBLE = True

    except Exception as error:
        SONIDO_DISPONIBLE = False
        MUSICA_MENU = None
        print("No se pudo crear la música:", error)


crear_musica_arcade()


def reproducir_musica_menu():
    if SONIDO_DISPONIBLE and MUSICA_MENU:
        try:
            if not pygame.mixer.get_busy():
                MUSICA_MENU.play(-1)
        except Exception as error:
            print("Error al reproducir música:", error)


def detener_musica_menu():
    if SONIDO_DISPONIBLE and MUSICA_MENU:
        try:
            MUSICA_MENU.stop()
        except Exception as error:
            print("Error al detener música:", error)


# ================= FONDO DE ESTRELLAS =================

lienzo = tk.Canvas(
    ventana,
    bg=FONDO,
    highlightthickness=0
)
lienzo.place(x=0, y=0, relwidth=1, relheight=1)

estrellas = []


def crear_estrellas():
    for _ in range(85):
        x = random.randint(0, 1100)
        y = random.randint(0, 750)
        tamano = random.choice([1, 2, 3])
        velocidad = random.uniform(0.3, 1.2)
        color = random.choice([CYAN, MAGENTA, VERDE, BLANCO])

        estrella = lienzo.create_oval(
            x, y, x + tamano, y + tamano,
            fill=color,
            outline=""
        )

        estrellas.append((estrella, velocidad, tamano))


def animar_estrellas():
    for estrella, velocidad, tamano in estrellas:
        lienzo.move(estrella, 0, velocidad)
        posicion = lienzo.coords(estrella)

        if posicion and posicion[1] > 750:
            x = random.randint(0, 1100)
            lienzo.coords(
                estrella,
                x, 0,
                x + tamano, tamano
            )

    ventana.after(40, animar_estrellas)


# ================= IMÁGENES =================

def cargar_imagen(nombre, tamaño=(180, 160)):
    ruta = os.path.join(RUTA_IMAGENES, nombre)

    try:
        imagen = Image.open(ruta).convert("RGBA")
        imagen = ImageOps.contain(imagen, tamaño)

        fondo = Image.new(
            "RGBA",
            tamaño,
            (255, 255, 255, 255)
        )

        x = (tamaño[0] - imagen.width) // 2
        y = (tamaño[1] - imagen.height) // 2

        fondo.alpha_composite(imagen, (x, y))

        return ImageTk.PhotoImage(fondo)

    except Exception as error:
        print("Error al cargar imagen:", ruta, error)
        return None


img_piedra = cargar_imagen("piedra.png")
img_papel = cargar_imagen("papel.png")
img_tijera = cargar_imagen("tijera.png")
img_empate = cargar_imagen("empate.png", (210, 120))


# ================= FUNCIONES GENERALES =================

def limpiar():
    global botones_lan

    for widget in ventana.winfo_children():
        if widget != lienzo:
            widget.destroy()

    botones_lan = []


def crear_titulo(titulo, subtitulo):
    tk.Label(
        ventana,
        text="★ TEAM 17 ARCADE SYSTEM ★",
        font=("Consolas", 14, "bold"),
        bg=FONDO,
        fg=VERDE
    ).pack(pady=(15, 3))

    tk.Label(
        ventana,
        text=titulo,
        font=("Consolas", 30, "bold"),
        bg=FONDO,
        fg=CYAN
    ).pack(pady=5)

    tk.Label(
        ventana,
        text=subtitulo,
        font=("Consolas", 12, "bold"),
        bg=FONDO,
        fg=MAGENTA
    ).pack(pady=5)


def crear_panel(parent, color=CYAN):
    return tk.Frame(
        parent,
        bg=PANEL,
        highlightbackground=color,
        highlightthickness=2
    )


def crear_boton(parent, texto, comando, color=MORADO):
    boton = tk.Button(
        parent,
        text=texto,
        command=comando,
        font=("Consolas", 12, "bold"),
        bg=color,
        fg=BLANCO,
        activebackground=VERDE,
        activeforeground=FONDO,
        relief="flat",
        bd=0,
        cursor="hand2",
        width=25,
        height=2
    )

    boton.pack(pady=7)

    boton.bind(
        "<Enter>",
        lambda e: boton.config(bg=VERDE, fg=FONDO)
    )

    boton.bind(
        "<Leave>",
        lambda e: boton.config(bg=color, fg=BLANCO)
    )

    return boton


def recibir_mensaje(conexion):
    datos = bytearray()

    while not datos.endswith(b"\n"):
        parte = conexion.recv(1)

        if not parte:
            raise ConnectionError(
                "El servidor cerró la conexión."
            )

        datos.extend(parte)

    return datos.decode("utf-8").strip()


def enviar_mensaje(conexion, mensaje):
    conexion.sendall(
        (mensaje + "\n").encode("utf-8")
    )


def cerrar_conexion_lan():
    global cliente_lan, partida_lan

    partida_lan += 1

    if cliente_lan is not None:
        try:
            cliente_lan.close()
        except OSError:
            pass

        cliente_lan = None


# ================= MENÚ PRINCIPAL =================

def menu_principal():
    limpiar()
    cerrar_conexion_lan()

    reproducir_musica_menu()

    crear_titulo(
        "PIEDRA • PAPEL • TIJERA",
        "¡DEMUESTRA QUIÉN ES EL MEJOR!"
    )

    panel = crear_panel(ventana, MAGENTA)
    panel.pack(pady=35, padx=230, fill="x")

    tk.Label(
        panel,
        text="INSERT COIN",
        font=("Consolas", 34, "bold"),
        bg=PANEL,
        fg=AMARILLO
    ).pack(pady=20)

    tk.Label(
        panel,
        text="PRESS START TO PLAY",
        font=("Consolas", 14, "bold"),
        bg=PANEL,
        fg=VERDE
    ).pack(pady=8)

    crear_boton(
        panel,
        "▶ MODO LOCAL",
        modo_local,
        MORADO
    )

    crear_boton(
        panel,
        "🌐 MULTIJUGADOR LAN",
        modo_multijugador,
        "#087F9C"
    )

    crear_boton(
        panel,
        "✖ SALIR",
        cerrar_juego,
        "#B91C3C"
    )

    tk.Label(
        ventana,
        text="★ INSERT COIN • SELECT PLAYER • HAVE FUN ★",
        font=("Consolas", 10, "bold"),
        bg=FONDO,
        fg=MAGENTA
    ).pack(side="bottom", pady=15)


def cerrar_juego():
    detener_musica_menu()

    if SONIDO_DISPONIBLE:
        pygame.mixer.quit()

    ventana.destroy()


# ================= TARJETAS =================

def crear_tarjeta(
    parent,
    nombre,
    imagen,
    columna,
    color,
    comando=None
):
    if comando is None:
        comando = lambda: jugar(nombre)

    tarjeta = tk.Frame(
        parent,
        bg=TARJETA,
        padx=12,
        pady=12,
        highlightbackground=color,
        highlightthickness=3
    )

    tarjeta.grid(
        row=0,
        column=columna,
        padx=12,
        pady=8
    )

    if imagen:
        boton = tk.Button(
            tarjeta,
            image=imagen,
            command=comando,
            bg=TARJETA,
            activebackground=TARJETA,
            relief="flat",
            bd=0,
            cursor="hand2"
        )

        boton.image = imagen

    else:
        boton = tk.Button(
            tarjeta,
            text=nombre.upper(),
            command=comando,
            font=("Consolas", 18, "bold"),
            fg=color,
            bg=TARJETA,
            relief="flat",
            bd=0
        )

    boton.pack(pady=5)

    tk.Label(
        tarjeta,
        text=nombre.upper(),
        font=("Consolas", 14, "bold"),
        bg=TARJETA,
        fg=color
    ).pack(pady=5)

    return boton


# ================= MODO LOCAL =================

def modo_local():
    global marcador
    global resultado
    global texto_resultado
    global imagen_resultado

    detener_musica_menu()
    limpiar()

    crear_titulo(
        "PLAYER 1",
        "SELECCIONA TU JUGADA"
    )

    marcador = tk.Label(
        ventana,
        text="GANADAS: 0     PERDIDAS: 0     EMPATES: 0",
        font=("Consolas", 13, "bold"),
        bg=PANEL,
        fg=AMARILLO,
        padx=20,
        pady=10
    )

    marcador.pack(pady=10)

    tk.Label(
        ventana,
        text="▼ ELIGE TU PODER ▼",
        font=("Consolas", 14, "bold"),
        bg=FONDO,
        fg=VERDE
    ).pack(pady=8)

    marco = tk.Frame(ventana, bg=FONDO)
    marco.pack(pady=10)

    crear_tarjeta(marco, "piedra", img_piedra, 0, CYAN)
    crear_tarjeta(marco, "papel", img_papel, 1, MAGENTA)
    crear_tarjeta(marco, "tijera", img_tijera, 2, AMARILLO)

    panel = crear_panel(ventana, MAGENTA)
    panel.pack(fill="x", padx=90, pady=10)

    resultado = tk.Label(
        panel,
        text="¡ESPERANDO JUGADA!",
        font=("Consolas", 22, "bold"),
        bg=PANEL,
        fg=CYAN
    )

    resultado.pack(pady=8)

    texto_resultado = tk.Label(
        panel,
        text="Selecciona piedra, papel o tijera.",
        font=("Consolas", 12, "bold"),
        bg=PANEL,
        fg=BLANCO
    )

    texto_resultado.pack()

    imagen_resultado = tk.Label(
        panel,
        bg=PANEL
    )

    imagen_resultado.pack(pady=5)

    crear_boton(
        ventana,
        "◀ VOLVER AL MENÚ",
        menu_principal,
        "#475569"
    )


def actualizar_marcador():
    marcador.config(
        text=(
            f"GANADAS: {victorias}     "
            f"PERDIDAS: {derrotas}     "
            f"EMPATES: {empates}"
        )
    )


def resultado_por_jugadas(mia, otra):
    mia = str(mia).lower().strip()
    otra = str(otra).lower().strip()

    if mia == otra:
        return "empate"

    gana = {
        ("piedra", "tijera"),
        ("papel", "piedra"),
        ("tijera", "papel")
    }

    if (mia, otra) in gana:
        return "ganaste"

    return "perdiste"


def clasificar_resultado(texto):
    texto = str(texto).lower()

    if "empate" in texto:
        return "empate"

    if any(
        x in texto
        for x in [
            "ganaste",
            "ganas",
            "ganador",
            "victoria"
        ]
    ):
        return "ganaste"

    if any(
        x in texto
        for x in [
            "perdiste",
            "pierdes",
            "perdedor",
            "derrota"
        ]
    ):
        return "perdiste"

    return "otro"


def jugar(jugada):
    global victorias, derrotas, empates

    computadora = random.choice(
        ["piedra", "papel", "tijera"]
    )

    resultado_texto = ganador(jugada, computadora)
    tipo = resultado_por_jugadas(jugada, computadora)

    if tipo == "ganaste":
        victorias += 1
        titulo = "★ ¡GANASTE! ★"
        color = VERDE
        imagen = None

    elif tipo == "perdiste":
        derrotas += 1
        titulo = "✖ ¡PERDISTE! ✖"
        color = ROJO
        imagen = None

    elif tipo == "empate":
        empates += 1
        titulo = "◆ ¡EMPATE! ◆"
        color = AMARILLO
        imagen = img_empate

    else:
        titulo = str(resultado_texto).upper()
        color = CYAN
        imagen = None

    resultado.config(
        text=titulo,
        fg=color,
        font=("Consolas", 27, "bold")
    )

    texto_resultado.config(
        text=(
            f"TU JUGADA: {jugada.upper()}  |  "
            f"COMPUTADORA: {computadora.upper()}"
        )
    )

    if imagen:
        imagen_resultado.config(image=imagen)
        imagen_resultado.image = imagen

    else:
        imagen_resultado.config(image="")
        imagen_resultado.image = None

    actualizar_marcador()


# ================= MULTIJUGADOR LAN =================

def modo_multijugador():
    global entrada_ip, estado_lan

    detener_musica_menu()
    limpiar()

    crear_titulo(
        "MULTIJUGADOR",
        "DESAFÍA A OTRO JUGADOR"
    )

    panel = crear_panel(ventana, CYAN)
    panel.pack(pady=30, padx=200, fill="x")

    tk.Label(
        panel,
        text="★ CONEXIÓN LAN ★",
        font=("Consolas", 25, "bold"),
        bg=PANEL,
        fg=MAGENTA
    ).pack(pady=20)

    tk.Label(
        panel,
        text="INGRESA LA IP DEL JUGADOR 1",
        font=("Consolas", 13, "bold"),
        bg=PANEL,
        fg=BLANCO
    ).pack(pady=10)

    entrada_ip = tk.Entry(
        panel,
        font=("Consolas", 17, "bold"),
        justify="center",
        bg=TARJETA,
        fg=CYAN,
        insertbackground=BLANCO,
        relief="flat",
        width=23
    )

    entrada_ip.insert(0, "192.168.50.10")
    entrada_ip.pack(ipady=8, pady=10)

    estado_lan = tk.Label(
        panel,
        text="ESPERANDO CONEXIÓN...",
        font=("Consolas", 12, "bold"),
        bg=PANEL,
        fg=AMARILLO
    )

    estado_lan.pack(pady=12)

    crear_boton(
        panel,
        "▶ CONECTAR",
        conectar_lan,
        "#087F9C"
    )

    crear_boton(
        ventana,
        "◀ VOLVER AL MENÚ",
        menu_principal,
        "#475569"
    )


def conectar_lan():
    ip = entrada_ip.get().strip()

    if not ip:
        estado_lan.config(
            text="INGRESA UNA IP VÁLIDA",
            fg=ROJO
        )
        return

    estado_lan.config(
        text="CONECTANDO...",
        fg=AMARILLO
    )

    threading.Thread(
        target=proceso_conexion,
        args=(ip, partida_lan),
        daemon=True
    ).start()


def proceso_conexion(ip, id_partida):
    conexion = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    conexion.settimeout(15)

    try:
        conexion.connect((ip, PUERTO))

        mensaje = recibir_mensaje(conexion)

        conexion.settimeout(None)

        def mostrar():
            global cliente_lan

            if id_partida != partida_lan:
                conexion.close()
                return

            cliente_lan = conexion
            pantalla_jugada_lan(mensaje)

        ventana.after(0, mostrar)

    except Exception as error:
        conexion.close()
        texto = str(error)

        def mostrar_error():
            if id_partida == partida_lan:
                error_conexion(texto)

        ventana.after(0, mostrar_error)


def error_conexion(mensaje):
    if estado_lan is not None and estado_lan.winfo_exists():
        estado_lan.config(
            text="ERROR: " + mensaje,
            fg=ROJO
        )


def pantalla_jugada_lan(mensaje):
    limpiar()

    crear_titulo(
        "¡JUGADOR CONECTADO!",
        "SELECCIONA TU JUGADA"
    )

    panel = crear_panel(ventana, VERDE)
    panel.pack(pady=15, padx=100, fill="x")

    tk.Label(
        panel,
        text=mensaje.upper(),
        font=("Consolas", 13, "bold"),
        bg=PANEL,
        fg=VERDE
    ).pack(pady=15)

    tk.Label(
        panel,
        text="▼ ELIGE TU PODER ▼",
        font=("Consolas", 14, "bold"),
        bg=PANEL,
        fg=CYAN
    ).pack(pady=8)

    marco = tk.Frame(panel, bg=PANEL)
    marco.pack(pady=10)

    opciones = [
        ("piedra", img_piedra, CYAN),
        ("papel", img_papel, MAGENTA),
        ("tijera", img_tijera, AMARILLO)
    ]

    for columna, (nombre, imagen, color) in enumerate(opciones):
        boton = crear_tarjeta(
            marco,
            nombre,
            imagen,
            columna,
            color,
            comando=lambda j=nombre: jugar_lan(j)
        )

        botones_lan.append(boton)

    crear_boton(
        ventana,
        "◀ VOLVER AL MENÚ",
        menu_principal,
        "#475569"
    )


def jugar_lan(jugada):
    conexion = cliente_lan

    for boton in botones_lan:
        boton.config(state="disabled")

    tk.Label(
        ventana,
        text="JUGANDO... ESPERA EL RESULTADO",
        font=("Consolas", 13, "bold"),
        bg=FONDO,
        fg=AMARILLO
    ).pack(pady=5)

    threading.Thread(
        target=proceso_jugada_lan,
        args=(jugada, conexion, partida_lan),
        daemon=True
    ).start()


def proceso_jugada_lan(jugada, conexion, id_partida):
    try:
        enviar_mensaje(conexion, jugada)

        jugada_servidor = recibir_mensaje(conexion)
        resultado_texto = recibir_mensaje(conexion)

        def mostrar():
            if id_partida == partida_lan:
                mostrar_resultado_lan(
                    jugada,
                    jugada_servidor,
                    resultado_texto
                )

        ventana.after(0, mostrar)

    except Exception as error:
        texto = str(error)

        def mostrar_error():
            if id_partida == partida_lan:
                mostrar_error_final(texto)

        ventana.after(0, mostrar_error)

    finally:
        try:
            conexion.close()
        except OSError:
            pass


def mostrar_resultado_lan(
    mi_jugada,
    rival,
    resultado_texto
):
    limpiar()

    crear_titulo(
        "RESULTADO MULTIJUGADOR",
        "TEAM 17 ARCADE SYSTEM"
    )

    panel = crear_panel(ventana, MAGENTA)
    panel.pack(pady=20, padx=100, fill="x")

    tk.Label(
        panel,
        text=f"TU JUGADA: {mi_jugada.upper()}",
        font=("Consolas", 17, "bold"),
        bg=PANEL,
        fg=CYAN
    ).pack(pady=8)

    tk.Label(
        panel,
        text=f"JUGADOR 1: {rival.upper()}",
        font=("Consolas", 17, "bold"),
        bg=PANEL,
        fg=MAGENTA
    ).pack(pady=8)

    tipo = resultado_por_jugadas(mi_jugada, rival)

    if tipo == "ganaste":
        titulo, color, imagen = "★ ¡GANASTE! ★", VERDE, None

    elif tipo == "perdiste":
        titulo, color, imagen = "✖ ¡PERDISTE! ✖", ROJO, None

    elif tipo == "empate":
        titulo, color, imagen = "◆ ¡EMPATE! ◆", AMARILLO, img_empate

    else:
        titulo, color, imagen = str(resultado_texto).upper(), CYAN, None

    tk.Label(
        panel,
        text=titulo,
        font=("Consolas", 28, "bold"),
        bg=PANEL,
        fg=color
    ).pack(pady=15)

    if imagen:
        etiqueta = tk.Label(
            panel,
            image=imagen,
            bg=PANEL
        )

        etiqueta.image = imagen
        etiqueta.pack(pady=5)

    crear_boton(
        panel,
        "◀ VOLVER AL MENÚ",
        menu_principal,
        "#475569"
    )


def mostrar_error_final(mensaje):
    limpiar()

    crear_titulo(
        "ERROR DE CONEXIÓN",
        "NO SE PUDO COMPLETAR LA PARTIDA"
    )

    panel = crear_panel(ventana, ROJO)
    panel.pack(pady=30, padx=100, fill="x")

    tk.Label(
        panel,
        text=mensaje,
        font=("Consolas", 13, "bold"),
        bg=PANEL,
        fg=ROJO,
        wraplength=700
    ).pack(pady=25)

    crear_boton(
        panel,
        "VOLVER AL MENÚ",
        menu_principal,
        "#475569"
    )


# ================= INICIAR =================

crear_estrellas()
menu_principal()
animar_estrellas()

ventana.protocol(
    "WM_DELETE_WINDOW",
    cerrar_juego
)
ventana.mainloop()