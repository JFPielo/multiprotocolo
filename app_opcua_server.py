import time
from asyncua.sync import Server
import argparse


#Arranca el servidor OPC UA y publica las variables
def run_opcua_server(port=4840, runtime_sec=0):
    #Crea el servidor e indica su dirección
    server = Server()
    server.set_endpoint(f"opc.tcp://127.0.0.1:{port}/freeopcua/server/")
    #Registra el espacio de nombres y obtiene su número
    uri = "urn:freeopcua:python:server"
    idx = server.register_namespace(uri)

    #Crea la carpeta y las variables del robot
    robot1 = server.nodes.objects.add_object(idx, "Robot1")

    R1Pos_x = robot1.add_variable(idx, "R1Pos_x", 0.0)
    R1Pos_y = robot1.add_variable(idx, "R1Pos_y", 0.0)
    TempMotor = robot1.add_variable(idx, "TempMotor", 0.0)
    Estado = robot1.add_variable(idx, "Estado", "SIN_DATOS")
    Bateria = robot1.add_variable(idx, "Bateria", 100.0)

    #Permite que los clientes escriban en las variables
    R1Pos_x.set_writable()
    R1Pos_y.set_writable()
    Bateria.set_writable()
    TempMotor.set_writable()
    Estado.set_writable()

    #Crea la carpeta y la variable de la planta
    planta = server.nodes.objects.add_object(idx, "PlantaIndustrial")
    Temperatura = planta.add_variable(idx, "Temperatura", 20.0)
    Temperatura.set_writable()

    #Arranca el servidor cuando ya están creadas las variables
    server.start()
    inicio = time.time()
    try:
        #Se mantiene encendido runtime_sec segundos (0 = sin fin)
        while runtime_sec == 0 or time.time() - inicio < runtime_sec:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        #Detiene el servidor
        server.stop()

if __name__ == "__main__":
    #Define los argumentos de línea de comandos
    parser = argparse.ArgumentParser()
    #Indica el puerto donde escucha
    parser.add_argument("--port", type=int, default=4840)
    #Indica los segundos que permanece encendido (0 = sin fin)
    parser.add_argument("--runtime", type=int, default=0)
    args = parser.parse_args()
    run_opcua_server(args.port, args.runtime)