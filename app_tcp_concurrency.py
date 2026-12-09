import threading
import socket
import json
import argparse
import time

#Reglas de control: según la temperatura y la batería se decide el estado del robot
def evaluate_status(trama):
    if trama["temp_motor"] > 40:
        return "ALARM_HIGH_TEMP"      
    elif trama["battery"] < 20:
        return "ALARM_LOW_BATTERY"
    else:
        return "NORMAL"

#Convierte los datos a JSON y los envía terminados en salto de línea
def send_json(conn,datos):
    conn.sendall((json.dumps(datos) + "\n").encode("utf-8"))

#Servidor TCP que atiende a cada cliente en su propio hilo
class MultithreadedTCPApp:
    #Guardamos los parámetros y creamos el socket TCP
    def __init__(self, port=5000, num_iter=360):
        self.port = port
        self.num_iter = num_iter
        self.servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.servidor.bind(('127.0.0.1', self.port))

    #Atiende a un cliente: lee sus tramas y responde a cada una
    def client_handler_thread(self,conn,addr):
        #Lector para recibir el texto línea a línea
        reader = conn.makefile("r", encoding="utf-8")
        count = 0
        for line in reader:
            #Si la línea es un JSON válido se responde ACK, si no NACK
            try:
                line_to_json =json.loads(line)
                status =evaluate_status(line_to_json)
                message = {
                    "status": "ACK",
                    "robot_id": line_to_json["robot_id"],
                    "seq": line_to_json["seq"],
                    "server_status": status
                }
            except json.JSONDecodeError:
                message = {
                    "status": "NACK",
                    "reason": "INVALID_JSON"
                }
            #Mostramos la respuesta y la enviamos al cliente
            print("Respuesta a", addr, ":", message)
            send_json(conn, message)

            #Contamos las tramas atendidas y paramos al llegar al límite
            count += 1
            if self.num_iter != 0 and count >= self.num_iter:
                break

        #Cerramos el lector y la conexión
        reader.close()
        conn.close()

    #Espera clientes y crea un hilo para cada uno
    def run_application(self):
        while True:
            self.servidor.listen()
            conn, addr = self.servidor.accept()
            threading.Thread(target=self.client_handler_thread, args=(conn, addr)).start()

#Cliente de prueba: envía una trama y muestra la respuesta
def self_test(port):
    trama = {"robot_id": "ROBOT_AGV_01", "seq": 1, "temp_motor": 41.2, "battery": 87.5}
    cliente = socket.create_connection(('127.0.0.1', port))
    reader = cliente.makefile("r", encoding="utf-8")

    send_json(cliente, trama)
    print("Respuesta:", reader.readline().strip())

    reader.close()
    cliente.close()


if __name__ == "__main__":
    #Argumentos de línea de comandos
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5000)          # puerto de escucha
    parser.add_argument("--num-iter", type=int, default=360)       # 0 = sin fin
    parser.add_argument("--self-test", action="store_true")        # lanza el cliente de prueba
    args = parser.parse_args()

    app = MultithreadedTCPApp(port=args.port, num_iter=args.num_iter)

    if args.self_test:
        # el servidor va en un hilo aparte para poder lanzar el cliente
        threading.Thread(target=app.run_application, daemon=True).start()
        time.sleep(0.5)
        self_test(args.port)
    else:
        app.run_application()