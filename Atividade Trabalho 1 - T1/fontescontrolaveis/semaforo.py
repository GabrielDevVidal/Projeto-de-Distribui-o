import socket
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
PORT = 6000

state = "VERMELHO"
enabled = True

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

server_socket.bind((HOST, PORT))

server_socket.listen()

print(f"[SEMAFORO] Aguardando comandos em {HOST}:{PORT}")

def discovery_listener():

    global state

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

    print("[SEMAFORO] Escutando multicast")

    while True:

        data, addr = sock.recvfrom(1024)

        if data.decode() == "DISCOVER":

            print("[SEMAFORO] Discovery recebido")

            response = messages_pb2.DiscoveryMessage()

            response.device_id = "SEMAFORO_01"
            response.device_type = "SEMAFORO"
            response.ip = "127.0.0.1"
            response.port = 6000

            response.status = state

            response_socket = socket.socket(
                socket.AF_INET,
                socket.SOCK_DGRAM
            )

            response_socket.sendto(
                response.SerializeToString(),
                ("127.0.0.1", DISCOVERY_RESPONSE_PORT)
            )

            print("[SEMAFORO] Resposta enviada ao gateway")

threading.Thread(
    target=discovery_listener,
    daemon=True
).start()

while True:

    conn, addr = server_socket.accept()

    print(f"\n[SEMAFORO] Conexão recebida de {addr}")

    data = conn.recv(1024)

    command_msg = messages_pb2.TrafficLightCommand()

    command_msg.ParseFromString(data)

    command = command_msg.command

    print(f"[SEMAFORO] Comando recebido: {command}")

    if command == "ATIVAR":

        enabled = True

    elif command == "DESATIVAR":

        enabled = False

    elif enabled:

        if command == "VERDE":
            state = "VERDE"

        elif command == "AMARELO":
            state = "AMARELO"

        elif command == "VERMELHO":
            state = "VERMELHO"

    else:

        print("[SEMAFORO] Dispositivo desativado. Comando ignorado.")

    response_msg = messages_pb2.TrafficLightState()

    response_msg.device_id = "SEMAFORO_01"
    response_msg.state = state
    if enabled:
        response_msg.status = "ONLINE"
    else:
        response_msg.status = "OFFLINE"

    response_data = response_msg.SerializeToString()

    conn.send(response_data)

    print(f"[SEMAFORO] Estado atual: {state}")

    conn.close()