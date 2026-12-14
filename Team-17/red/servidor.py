import os
import random
import socket
import threading
import tkinter as tk

try:
    from PIL import Image, ImageTk, ImageOps
    PIL_DISPONIBLE = True
except ImportError:
    PIL_DISPONIBLE = False

# La logica puede estar en juego/logica.py o en game_logic.py.
# Si no se encuentra ninguna, se usa esta version de respaldo.
try:
    from juego.logica import ganador
except ImportError:
    try:
        from game_logic import ganador
    except ImportError:
        def ganador(jugada1, jugada2):
            """Resultado desde el punto de vista de jugada1."""
            if jugada1 == jugada2:
                return "¡Empate!"
            gana = {("piedra", "tijera"), ("papel", "piedra"), ("tijera", "papel")}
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

HOST = "0.0.0.0"
PUERTO = 5000
OPCIONES = ["piedra", "papel", "tijera"]

ventana = tk.Tk()
ventana.title("TEAM 17 ARCADE SYSTEM - SERVIDOR")
ventana.geometry("1100x750")
ventana.configure(bg=FONDO)
ventana.resizable(False, False)

servidor = None        # socket que escucha
conexion = None        # socket del Jugador 2 en la ronda actual
botones = []
ronda_actual = 0       # sirve para ignorar respuestas de rondas viejas
cerrando = False


# ================= FONDO DE ESTRELLAS =================

lienzo = tk.Canvas(ventana, bg=FONDO, highlightthickness=0)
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
            fill=color, outline=""
        )

        estrellas.append((estrella, velocidad, tamano))


def animar_estrellas():
    for estrella, velocidad, tamano in estrellas:
        lienzo.move(estrella, 0, velocidad)
        posicion = lienzo.coords(estrella)

        if posicion and posicion[1] > 750:
            x = random.randint(0, 1100)
            lienzo.coords(estrella, x, 0, x + tamano, tamano)

    ventana.after(40, animar_estrellas)


# ================= IMÁGENES =================

def cargar_imagen(nombre, tamaño=(180, 160)):
    if not PIL_DISPONIBLE:
        return None

    ruta = os.path.join(RUTA_IMAGENES, nombre)

    try:
        imagen = Image.open(ruta).convert("RGBA")
        imagen = ImageOps.contain(imagen, tamaño)

        fondo = Image.new("RGBA", tamaño, (255, 255, 255, 255))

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
    global botones

    for widget in ventana.winfo_children():
        if widget != lienzo:
            widget.destroy()

    botones = []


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


def crear_tarjeta(parent, nombre, imagen, columna, color, comando):
    tarjeta = tk.Frame(
        parent,
        bg=TARJETA,
        padx=12,
        pady=12,
        highlightbackground=color,
        highlightthickness=3
    )

    tarjeta.grid(row=0, column=columna, padx=12, pady=8)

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


def recibir_mensaje(sock):
    datos = bytearray()

    while not datos.endswith(b"\n"):
        parte = sock.recv(1)

        if not parte:
            raise ConnectionError("El Jugador 2 se desconectó.")

        datos.extend(parte)

    return datos.decode("utf-8").strip()


def enviar_mensaje(sock, mensaje):
    sock.sendall((mensaje + "\n").encode("utf-8"))


def resultado_por_jugadas(mia, otra):
    """Devuelve 'ganaste', 'perdiste' o 'empate' segun las dos jugadas."""
    mia = str(mia).lower().strip()
    otra = str(otra).lower().strip()

    if mia == otra:
        return "empate"

    gana = {("piedra", "tijera"), ("papel", "piedra"), ("tijera", "papel")}

    if (mia, otra) in gana:
        return "ganaste"

    return "perdiste"


def en_ventana(funcion):
    """Ejecuta una funcion en el hilo de la interfaz (se usa desde los hilos)."""
    try:
        ventana.after(0, funcion)
    except (RuntimeError, tk.TclError):
        pass


def obtener_ip():
    """IP de esta maquina en la red de las VMs (solo para mostrarla)."""
    try:
        prueba = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        prueba.connect(("192.168.50.11", 1))
        ip = prueba.getsockname()[0]
        prueba.close()
        return ip
    except OSError:
        try:
            return socket.gethostbyname(socket.gethostname())
        except OSError:
            return "desconocida"


# ================= SERVIDOR =================

def iniciar_servidor():
    global servidor

    nuevo = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    nuevo.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    try:
        nuevo.bind((HOST, PUERTO))
        nuevo.listen(1)
    except OSError:
        nuevo.close()
        raise

    nuevo.settimeout(0.5)
    servidor = nuevo


def esperar_cliente(id_ronda):
    """Hilo: espera a que el Jugador 2 se conecte."""
    while not cerrando and id_ronda == ronda_actual:
        try:
            cliente, direccion = servidor.accept()
        except socket.timeout:
            continue
        except OSError:
            return

        try:
            cliente.settimeout(None)
            enviar_mensaje(cliente, "Conectado al servidor. ¡Elige tu jugada!")
        except OSError:
            cliente.close()
            continue

        en_ventana(lambda: pantalla_jugada(cliente, direccion[0], id_ronda))
        return


def proceso_ronda(jugada1, cliente, id_ronda):
    """Hilo: recibe la jugada del Jugador 2 y le envia el resultado."""
    try:
        jugada2 = recibir_mensaje(cliente).lower().strip()

        if jugada2 not in OPCIONES:
            raise ValueError("El Jugador 2 envió una jugada inválida.")

        resultado_j1 = ganador(jugada1, jugada2)
        resultado_j2 = ganador(jugada2, jugada1)

        enviar_mensaje(cliente, jugada1)
        enviar_mensaje(cliente, str(resultado_j2))

        def mostrar():
            if id_ronda == ronda_actual and not cerrando:
                mostrar_resultado(jugada1, jugada2, resultado_j1)

        en_ventana(mostrar)

    except Exception as error:
        texto = str(error)

        def mostrar_error_ronda():
            if id_ronda == ronda_actual and not cerrando:
                mostrar_error(texto)

        en_ventana(mostrar_error_ronda)

    finally:
        try:
            cliente.close()
        except OSError:
            pass


# ================= PANTALLAS =================

def pantalla_espera():
    global ronda_actual, conexion

    ronda_actual += 1
    conexion = None

    limpiar()

    if servidor is None:
        try:
            iniciar_servidor()
        except OSError as error:
            mostrar_error(f"No se pudo iniciar el servidor: {error}")
            return

    crear_titulo("SERVIDOR", "ERES EL JUGADOR 1")

    panel = crear_panel(ventana, CYAN)
    panel.pack(pady=30, padx=150, fill="x")

    tk.Label(
        panel,
        text="★ ESPERANDO AL JUGADOR 2 ★",
        font=("Consolas", 25, "bold"),
        bg=PANEL,
        fg=MAGENTA
    ).pack(pady=20)

    tk.Label(
        panel,
        text=f"IP DEL SERVIDOR: {obtener_ip()}",
        font=("Consolas", 17, "bold"),
        bg=PANEL,
        fg=AMARILLO
    ).pack(pady=8)

    tk.Label(
        panel,
        text=f"PUERTO: {PUERTO}",
        font=("Consolas", 14, "bold"),
        bg=PANEL,
        fg=BLANCO
    ).pack(pady=4)

    tk.Label(
        panel,
        text="El Jugador 2 debe escribir esa IP en su cliente y pulsar CONECTAR.",
        font=("Consolas", 12, "bold"),
        bg=PANEL,
        fg=VERDE,
        wraplength=700
    ).pack(pady=20)

    crear_boton(ventana, "✖ SALIR", cerrar_juego, "#B91C3C")

    threading.Thread(
        target=esperar_cliente,
        args=(ronda_actual,),
        daemon=True
    ).start()


def pantalla_jugada(cliente, ip_cliente, id_ronda):
    global conexion

    if id_ronda != ronda_actual or cerrando:
        cliente.close()
        return

    conexion = cliente

    limpiar()

    crear_titulo(
        "¡JUGADOR 2 CONECTADO!",
        "SELECCIONA TU JUGADA"
    )

    panel = crear_panel(ventana, VERDE)
    panel.pack(pady=15, padx=100, fill="x")

    tk.Label(
        panel,
        text=f"JUGADOR 2 CONECTADO DESDE {ip_cliente}",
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
            lambda j=nombre: jugar(j)
        )

        botones.append(boton)

    crear_boton(ventana, "✖ SALIR", cerrar_juego, "#B91C3C")


def jugar(jugada):
    for boton in botones:
        boton.config(state="disabled")

    tk.Label(
        ventana,
        text="ESPERANDO LA JUGADA DEL JUGADOR 2...",
        font=("Consolas", 13, "bold"),
        bg=FONDO,
        fg=AMARILLO
    ).pack(pady=5)

    threading.Thread(
        target=proceso_ronda,
        args=(jugada, conexion, ronda_actual),
        daemon=True
    ).start()


def mostrar_resultado(mi_jugada, rival, resultado_texto):
    limpiar()

    crear_titulo(
        "RESULTADO",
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
        text=f"JUGADOR 2: {rival.upper()}",
        font=("Consolas", 17, "bold"),
        bg=PANEL,
        fg=MAGENTA
    ).pack(pady=8)

    tipo = resultado_por_jugadas(mi_jugada, rival)

    if tipo == "ganaste":
        titulo, color, imagen = "★ ¡GANASTE! ★", VERDE, None
    elif tipo == "perdiste":
        titulo, color, imagen = "✖ ¡PERDISTE! ✖", ROJO, None
    else:
        titulo, color, imagen = "◆ ¡EMPATE! ◆", AMARILLO, img_empate

    tk.Label(
        panel,
        text=titulo,
        font=("Consolas", 28, "bold"),
        bg=PANEL,
        fg=color
    ).pack(pady=15)

    if imagen:
        etiqueta = tk.Label(panel, image=imagen, bg=PANEL)
        etiqueta.image = imagen
        etiqueta.pack(pady=5)

    crear_boton(panel, "▶ JUGAR OTRA VEZ", pantalla_espera, "#087F9C")
    crear_boton(panel, "✖ SALIR", cerrar_juego, "#B91C3C")


def mostrar_error(mensaje):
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

    crear_boton(panel, "▶ VOLVER A ESPERAR", pantalla_espera, "#087F9C")
    crear_boton(panel, "✖ SALIR", cerrar_juego, "#B91C3C")


def cerrar_juego():
    global cerrando

    cerrando = True

    for sock in (conexion, servidor):
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    ventana.destroy()


# ================= INICIAR =================

def main():
    crear_estrellas()
    pantalla_espera()
    animar_estrellas()

    ventana.protocol("WM_DELETE_WINDOW", cerrar_juego)
    ventana.mainloop()


if __name__ == "__main__":
    main()
