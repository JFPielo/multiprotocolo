import random
import time
from asyncua.sync import Client
import argparse

#Escribe la temperatura ambiente y vigila el estado del robot
def run_opcua_client(port=4840, num_iter=360):
    #Guarda los estados leídos
    estados = []

    #Abre una sola sesión para todos los ciclos
    with Client(f"opc.tcp://127.0.0.1:{port}/freeopcua/server/") as client:
        #Obtiene el número del espacio de nombres
        idx = client.get_namespace_index("urn:freeopcua:python:server")

        #Localiza la temperatura de la planta
        temperatura = client.nodes.root.get_child(["0:Objects", f"{idx}:PlantaIndustrial", f"{idx}:Temperatura"])
        #Localiza las cinco variables del robot
        pos_x = client.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:R1Pos_x"])
        pos_y = client.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:R1Pos_y"])
        bateria = client.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:Bateria"])
        temp_motor = client.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:TempMotor"])
        estado = client.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:Estado"])

        anterior = None
        count = 0
        #Repite hasta llegar al límite (0 = sin fin, se corta con Ctrl+C)
        try:
            while num_iter == 0 or count < num_iter:
                #Simula la temperatura ambiente y la escribe
                temp = round(random.uniform(18, 25), 1)
                temperatura.write_value(temp)

                #Lee las variables del robot y las muestra en una línea
                actual = estado.read_value()
                linea = f"x={pos_x.read_value()} y={pos_y.read_value()} bateria={bateria.read_value()} temp_motor={temp_motor.read_value()} estado={actual}"
                #Marca la línea si es una alarma
                if actual.startswith("ALARM_"):
                    linea = "[ALARMA] " + linea
                print(linea)

                #Avisa si el estado ha cambiado desde el ciclo anterior
                if anterior is not None and actual != anterior:
                    print(f"Robot1: {anterior} -> {actual}")

                anterior = actual
                estados.append(actual)
                count += 1
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass

    return estados


if __name__ == "__main__":
    #Define los argumentos de línea de comandos
    parser = argparse.ArgumentParser()
    #Indica el puerto del servidor
    parser.add_argument("--port", type=int, default=4840)
    #Indica el número de ciclos (0 = sin fin)
    parser.add_argument("--num-iter", type=int, default=360)
    args = parser.parse_args()
    run_opcua_client(args.port, args.num_iter)