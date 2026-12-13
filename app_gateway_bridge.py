import socket
import json
import argparse
import paho.mqtt.client as mqtt

class DataGatewayBridge:
    #Guardamos los puertos y el número de iteraciones
    def __init__(self, udp_port=3000, tcp_port=5000, num_iter=360, mqtt_port=1883, opcua_port=4840):
        self.udp_port = udp_port
        self.tcp_port = tcp_port
        self.num_iter = num_iter
        self.mqtt_port = mqtt_port
        self.opcua_port = opcua_port

    #Arranca el bridge y va pasando cada trama por todos los pasos
    def start_bridge(self):
        #Primero abrimos las conexiones, una sola vez
        self.connect_tcp()
        self.start_udp_server()
        self.start_mqtt_client()

        count = 0
        #Repetimos hasta llegar al límite (0 = sin fin)
        while self.num_iter == 0 or count < self.num_iter:
            #Recibimos la trama y la enviamos al servidor TCP
            trama = self.receive_udp_data()
            result = self.send_to_tcp(trama)

            #Añadimos a la trama el estado que ha decidido el servidor
            data = json.loads(trama)
            data["server_status"] = self.get_status_from_tcp(result)
            print(data)
            self.publish_mqtt(data)
            count += 1

        #Cerramos las conexiones
        self.udp_socket.close()
        self.reader.close()
        self.tcp_socket.close()
        self.client.disconnect()

    #Nos conectamos al servidor TCP como clientes
    def connect_tcp(self):
        self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_socket.connect(("127.0.0.1", self.tcp_port))
        #Lector para recibir la respuesta línea a línea
        self.reader = self.tcp_socket.makefile("r", encoding="utf-8")

    #Envía la trama por TCP y devuelve la respuesta
    def send_to_tcp(self, trama):
        #La trama siempre tiene que acabar en salto de línea
        self.tcp_socket.sendall((trama + "\n").encode())
        return self.reader.readline()

    #Creamos el socket UDP para escuchar al sensor
    def start_udp_server(self):
        self.udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp_socket.bind(("127.0.0.1", self.udp_port))

    #Espera una trama del sensor y la devuelve como texto
    def receive_udp_data(self):
        data_udp, client_udp = self.udp_socket.recvfrom(4096)
        return data_udp.decode()

    #Saca el estado de la respuesta del servidor TCP
    def get_status_from_tcp(self, result):
        try:
            response = json.loads(result)
        except json.JSONDecodeError:
            #No ha llegado una respuesta válida
            return "SIN_EVALUAR"

        if response["status"] == "ACK":
            return response["server_status"]
        #Ha llegado un NACK
        return "SIN_EVALUAR"

    #Se conecta al bróker MQTT, una sola vez
    def start_mqtt_client(self):
        self.client = mqtt.Client()
        self.client.connect("127.0.0.1", self.mqtt_port, 60)
        
    #Publica la trama con su estado
    def publish_mqtt(self, data):
        self.client.publish("planta1/celda1/robots/telemetria", json.dumps(data), qos=1)
        self.client.loop()
    #Pendiente: escribir en OPC UA
    def start_opcua_client(self):
        pass

if __name__ == "__main__":
    #Argumentos de línea de comandos
    parser = argparse.ArgumentParser()
    #Puerto donde escucha al sensor
    parser.add_argument("--udp-port", type=int, default=3000)
    #Puerto del servidor TCP
    parser.add_argument("--tcp-port", type=int, default=5000)
    #Puerto del bróker MQTT
    parser.add_argument("--mqtt-port", type=int, default=1883)
    #Puerto del servidor OPC UA
    parser.add_argument("--opcua-port", type=int, default=4840)
    #Número de tramas (0 = sin fin)
    parser.add_argument("--num-iter", type=int, default=360)
    args = parser.parse_args()

    bridge = DataGatewayBridge(args.udp_port, args.tcp_port, args.num_iter, args.mqtt_port, args.opcua_port)
    bridge.start_bridge()