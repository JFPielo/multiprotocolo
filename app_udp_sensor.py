import argparse
import json
import random
import socket
import time


def run_udp_sensor(port=3000, iterations=360, scada_port=0, period=0.5):
    # Crear un socket UDP
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp_socket:
        #Variables
        battery = 100
        pos_x = 0
        pos_y = 0
        status = "IDLE"
        count = 0
        temp_motor = 30

        while iterations == 0 or count < iterations:
            robot_id = "ROBOT_AGV_01"
            seq = count + 1     # la secuencia empieza en 1
            timestamp = time.strftime("%Y-%m-%dT%H:%M:%S")   # ej. "2026-11-23T18:05:12"

            #Simulación de comportamiento del robot.
            #Primero el estado en el que se encontrará en la iteración actual
            if battery < 15:
                status = "CHARGING"
            elif status == "CHARGING" and battery < 95:
                status = "CHARGING"   # sigue cargando
            elif status == "CHARGING":
                status = "MOVING"     # ha llegado a 95
            elif random.random() < 0.2:
                status = "IDLE"       # a veces se para
            else:
                status = "MOVING"

            #Luego, según el estado, se actualizan las variables de posición y nivel de batería
            match status:
                case "MOVING":
                    pos_x += random.uniform(0, 0.5)
                    pos_y += random.uniform(0, 0.5)
                    battery -= 0.5
                    temp_motor += random.uniform(0.2, 0.8)    # se calienta
                case "CHARGING":
                    battery += 2
                    if battery > 95:
                        battery = 95
                    temp_motor -= random.uniform(0.2, 0.6)    # se enfría
                case "IDLE":
                    temp_motor -= random.uniform(0.2, 0.6)    # se enfría

            #Con esto se asegura que la temperatura del motor se mantenga dentro de los límites
            temp_motor = max(30, min(temp_motor, 50))

            mensaje = json.dumps({
                "robot_id": robot_id,
                "seq": seq,
                "timestamp": timestamp,
                "pos_x": round(pos_x, 2),
                "pos_y": round(pos_y, 2),
                "battery": round(battery, 1),
                "temp_motor": round(temp_motor, 1),
                "status": status
                })

            udp_socket.sendto(mensaje.encode(), ('127.0.0.1', port))
            if scada_port != 0:
                udp_socket.sendto(mensaje.encode(), ('127.0.0.1', scada_port))
            count += 1
            time.sleep(period)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=3000)          # puerto destino
    parser.add_argument("--scada-port", type=int, default=0)       # copia opcional (0 = no enviar)
    parser.add_argument("--num-iter", type=int, default=360)       # 0 = sin fin
    parser.add_argument("--period", type=float, default=0.5)       # segundos entre envíos
    args = parser.parse_args()

    run_udp_sensor(args.port, args.num_iter, args.scada_port, args.period)