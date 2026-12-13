import socket
import json
import argparse
import paho.mqtt.client as mqtt
from asyncua.sync import Client

class DataGatewayBridge:
    #Guarda los puertos y el número de iteraciones
    def __init__(self, udp_port=3000, tcp_port=5000, num_iter=360, mqtt_port=1883, opcua_port=4840):
        self.udp_port = udp_port
        self.tcp_port = tcp_port
        self.num_iter = num_iter
        self.mqtt_port = mqtt_port
        self.opcua_port = opcua_port

    #Arranca el bridge y pasa cada trama por todos los pasos
    def start_bridge(self):
        #Abre las conexiones una sola vez
        self.connect_tcp()
        self.start_udp_server()
        self.start_mqtt_client()
        self.start_opcua_client()

        count = 0
        #Repite hasta llegar al límite (0 = sin fin)
        while self.num_iter == 0 or count < self.num_iter:
            #Recibe la trama y la envía al servidor TCP
            trama = self.receive_udp_data()
            result = self.send_to_tcp(trama)

            #Añade a la trama el estado que ha decidido el servidor
            data = json.loads(trama)
            data["server_status"] = self.get_status_from_tcp(result)
            print(data)
            #Publica en MQTT y escribe en OPC UA
            self.publish_mqtt(data)
            self.write_opcua(data)
            count += 1

        #Cierra las conexiones
        self.udp_socket.close()
        self.reader.close()
        self.tcp_socket.close()
        self.client_mqtt.disconnect()
        self.client_opcua.disconnect()

    #Se conecta al servidor TCP como cliente
    def connect_tcp(self):
        self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_socket.connect(("127.0.0.1", self.tcp_port))
        #Crea el lector que recibe la respuesta línea a línea
        self.reader = self.tcp_socket.makefile("r", encoding="utf-8")

    #Envía la trama por TCP y devuelve la respuesta
    def send_to_tcp(self, trama):
        #Añade el salto de línea con el que acaba cada trama
        self.tcp_socket.sendall((trama + "\n").encode())
        return self.reader.readline()

    #Crea el socket UDP que escucha al sensor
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
            #Indica que no ha llegado una respuesta válida
            return "SIN_EVALUAR"

        if response["status"] == "ACK":
            return response["server_status"]
        #Indica que ha llegado un NACK
        return "SIN_EVALUAR"

    #Se conecta al bróker MQTT una sola vez
    def start_mqtt_client(self):
        self.client_mqtt = mqtt.Client()
        self.client_mqtt.connect("127.0.0.1", self.mqtt_port, 60)

    #Publica la trama con su estado
    def publish_mqtt(self, data):
        self.client_mqtt.publish("planta1/celda1/robots/telemetria", json.dumps(data), qos=1)
        self.client_mqtt.loop()

    #Se conecta al servidor OPC UA y localiza las variables
    def start_opcua_client(self):
        self.client_opcua = Client(f"opc.tcp://127.0.0.1:{self.opcua_port}/freeopcua/server/")
        self.client_opcua.connect()
        idx = self.client_opcua.get_namespace_index("urn:freeopcua:python:server")
        #Localiza las cinco variables del robot
        self.pos_x = self.client_opcua.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:R1Pos_x"])
        self.pos_y = self.client_opcua.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:R1Pos_y"])
        self.Bateria = self.client_opcua.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:Bateria"])
        self.temp_motor = self.client_opcua.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:TempMotor"])
        self.status = self.client_opcua.nodes.root.get_child(["0:Objects", f"{idx}:Robot1", f"{idx}:Estado"])

    #Escribe los datos de la trama en las variables del robot
    def write_opcua(self,data):
        self.pos_x.write_value(float(data["pos_x"]))
        self.pos_y.write_value(float(data["pos_y"]))
        self.Bateria.write_value(float(data["battery"]))
        self.temp_motor.write_value(float(data["temp_motor"]))
        self.status.write_value(data["server_status"])

if __name__ == "__main__":
    #Define los argumentos de línea de comandos
    parser = argparse.ArgumentParser()
    #Indica el puerto donde escucha al sensor
    parser.add_argument("--udp-port", type=int, default=3000)
    #Indica el puerto del servidor TCP
    parser.add_argument("--tcp-port", type=int, default=5000)
    #Indica el puerto del bróker MQTT
    parser.add_argument("--mqtt-port", type=int, default=1883)
    #Indica el puerto del servidor OPC UA
    parser.add_argument("--opcua-port", type=int, default=4840)
    #Indica el número de tramas (0 = sin fin)
    parser.add_argument("--num-iter", type=int, default=360)
    args = parser.parse_args()

    bridge = DataGatewayBridge(args.udp_port, args.tcp_port, args.num_iter, args.mqtt_port, args.opcua_port)
    bridge.start_bridge()