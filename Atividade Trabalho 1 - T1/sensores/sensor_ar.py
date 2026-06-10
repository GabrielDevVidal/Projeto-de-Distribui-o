import socket
import time
import random
import sys
import os
import threading
import struct

MULTICAST_GROUP = '224.1.1.1'
MULTICAST_PORT = 10000

DISCOVERY_RESPONSE_PORT = 10001

sys.path.append(os.path.abspath("../proto"))

import messages_pb2

HOST = '127.0.0.1'
PORT = 5000

client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

sensor_id = "AIR_01"

def discovery_listener():

    sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM,
        socket.IPPROTO_UDP
    )

    sock.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    sock.bind(('', MULTICAST_PORT))

    mreq = struct.pack(
        "4sl",
        socket.inet_aton(MULTICAST_GROUP),
        socket.INADDR_ANY
    )

    sock.setsockopt(
        socket.IPPROTO_IP,
        socket.IP_ADD_MEMBERSHIP,
        mreq
    )

    print("[AIR] Escutando multicast")

    while True:

        data, addr = sock.recvfrom(1024)

        if data.decode() == "DISCOVER":

            print("[AIR] Discovery recebido")

            response = messages_pb2.DiscoveryMessage()

            response.device_id = "AIR_01"
            response.device_type = "QUALIDADE_AR"
            response.ip = "127.0.0.1"
            response.port = 5000
            response.status = "ONLINE"

            response_socket = socket.socket(
                socket.AF_INET,
                socket.SOCK_DGRAM
            )

            response_socket.sendto(
                response.SerializeToString(),
                ("127.0.0.1", DISCOVERY_RESPONSE_PORT)
            )

            print("[AIR] Resposta enviada ao gateway")

threading.Thread(
    target=discovery_listener,
    daemon=True
).start()

while True:

    co2 = random.randint(300, 600)

    msg = messages_pb2.SensorData()

    msg.sensor_id = sensor_id
    msg.type = "air_quality"
    msg.value = co2

    data = msg.SerializeToString()

    client_socket.sendto(data, (HOST, PORT))

    print(f"[AIR] CO2 enviado: {co2} ppm")

    time.sleep(5)