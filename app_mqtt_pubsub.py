import paho.mqtt.client as mqtt
import json
import argparse
import time
import random
import threading

#Variable para almacenar los mensajes recibidos
mensajes = []

#Se ejecuta cada vez que llega un mensaje
def on_message(client, userdata, msg):
    #Convierte el texto JSON en un diccionario
    data = json.loads(msg.payload.decode())
    print(f"Mensaje recibido en {msg.topic}: {data["robot_id"]} - {data["seq"]} - {data["temp_motor"]} - {data["battery"]} - {data["server_status"]}")
    #Si es una alarma, escribe además la línea de aviso
    if data["server_status"] == "ALARM_HIGH_TEMP" or data["server_status"] == "ALARM_LOW_BATTERY":
        #Obtiene el valor que ha provocado la alarma
        if data["server_status"] == "ALARM_HIGH_TEMP":
            value = f"temp_motor={data['temp_motor']} °C"
        else:
            value = f"battery={data['battery']}"
        print(f"[ALARMA] {data['robot_id']} seq={data['seq']} {data['server_status']} {value}")
    #Guarda todos los mensajes, sean alarma o no
    mensajes.append(data)


#Se suscribe, espera count mensajes y los devuelve
def  run_mqtt_demo(broker, port, count, topic_base):
    mensajes.clear()
    #Crea el cliente, lo conecta y lo suscribe
    client = mqtt.Client()
    client.on_message = on_message
    client.connect(broker, port, 60)
    client.subscribe(topic_base + "/+")

    #Atiende la red hasta tener count mensajes (0 = sin fin, se corta con Ctrl+C)
    try:
        while count == 0 or len(mensajes) < count:
            client.loop()
    except KeyboardInterrupt:
        pass

    #Cuenta las alarmas recorriendo la lista
    alarmas = 0
    for m in mensajes:
        if m["server_status"].startswith("ALARM_"):
            alarmas += 1
    print(f"Mensajes: {len(mensajes)}  Alarmas: {alarmas}")
    return mensajes

#Publica tramas de prueba inventadas cada 0.5 segundos
def publicador(broker, port, count, topic_base):
    client = mqtt.Client()
    client.connect(broker, port, 60)

    seq = 1
    #Publica count tramas (0 = sin fin)
    while count == 0 or seq <= count:
        #Genera valores aleatorios de temperatura y batería
        temp_motor = round(random.uniform(30, 45), 1)
        battery = round(random.uniform(10, 100), 1)

        #Simula el estado que pondría el servidor TCP
        if temp_motor > 40:
            server_status = "ALARM_HIGH_TEMP"
        elif battery < 20:
            server_status = "ALARM_LOW_BATTERY"
        else:
            server_status = "NORMAL"

        #Se estructura de la trama y se publica
        trama = {
            "robot_id": "ROBOT_AGV_01",
            "seq": seq,
            "temp_motor": temp_motor,
            "battery": battery,
            "server_status": server_status
        }
        client.publish(topic_base + "/telemetria", json.dumps(trama), qos=1)
        client.loop()
        time.sleep(0.5)
        seq += 1

    client.disconnect()


if __name__ == "__main__":
    #Define los argumentos de línea de comandos
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--mode", choices=["sub", "pub", "both"], default="sub")
    parser.add_argument("--topic-base", default="planta1/celda1/robots")
    #Indica el número de mensajes (0 = sin fin)
    parser.add_argument("--num-iter", type=int, default=360)
    args = parser.parse_args()

    #Según el modo, arranca el monitor, el publicador o los dos
    if args.mode == "sub":
        run_mqtt_demo("127.0.0.1", args.port, args.num_iter, args.topic_base)
    elif args.mode == "pub":
        publicador("127.0.0.1", args.port, args.num_iter, args.topic_base)
    else:
        #El publicador va en un hilo y el monitor en el principal
        threading.Timer(1, publicador, args=("127.0.0.1", args.port, args.num_iter, args.topic_base)).start()
        run_mqtt_demo("127.0.0.1", args.port, args.num_iter, args.topic_base)