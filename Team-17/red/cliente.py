import socket

PORT = 5000
IP_POR_DEFECTO = "192.168.50.10"
OPCIONES = ["piedra", "papel", "tijera"]


def recibir_mensaje(conexion):
    datos = b""

    while not datos.endswith(b"\n"):
        parte = conexion.recv(1)

        if not parte:
            raise ConnectionError("El servidor cerró la conexión.")

        datos += parte

    return datos.decode("utf-8").strip()


def enviar_mensaje(conexion, mensaje):
    conexion.sendall((mensaje + "\n").encode("utf-8"))


def jugar_ronda(host):
    cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    cliente.settimeout(15)

    try:
        cliente.connect((host, PORT))
        cliente.settimeout(None)

        mensaje = recibir_mensaje(cliente)

        print("\n================================")
        print("   TEAM 17 ARCADE SYSTEM")
        print("================================")
        print(mensaje)

        while True:
            jugada = input(
                "Elige piedra, papel o tijera: "
            ).lower().strip()

            if jugada in OPCIONES:
                break

            print("Opción incorrecta. Intenta nuevamente.")

        enviar_mensaje(cliente, jugada)
        print("Esperando la jugada del Jugador 1...")

        jugada_servidor = recibir_mensaje(cliente)
        resultado = recibir_mensaje(cliente)

        print("\n================================")
        print("Tu jugada:      ", jugada)
        print("El servidor eligió:", jugada_servidor)
        print("================================")
        print("RESULTADO:", resultado)
        print("================================")

    except ConnectionRefusedError:
        print("No se pudo conectar: el servidor no está corriendo o el firewall bloquea el puerto 5000.")

    except (TimeoutError, socket.timeout):
        print("La conexión tardó demasiado. Revisa la IP y que el servidor esté activo.")

    except Exception as error:
        print("Error:", error)

    finally:
        cliente.close()


def main():
    host = input(f"Ingresa la IP del servidor [{IP_POR_DEFECTO}]: ").strip()

    if not host:
        host = IP_POR_DEFECTO

    while True:
        jugar_ronda(host)

        otra = input("\n¿Jugar otra vez? (s/n): ").lower().strip()

        if otra != "s":
            break


if __name__ == "__main__":
    main()