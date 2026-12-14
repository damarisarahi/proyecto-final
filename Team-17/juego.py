
def ganador(jugador, computadora):

    if jugador == computadora:
        return "¡EMPATE!"

    if (
        (jugador == "piedra" and computadora == "tijera") or
        (jugador == "papel" and computadora == "piedra") or
        (jugador == "tijera" and computadora == "papel")
    ):
        return "¡GANASTE!"

    return "¡PERDISTE!"
