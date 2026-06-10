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

HOST = "127.0.0.1"
PORT = 6500

status = "ONLINE"
temperature = 24

server_socket = socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
)

server_socket.bind((HOST, PORT))
server_socket.listen()

print(f"[AR] Aguardando comandos em {HOST}:{PORT}")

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

    print("[AR] Escutando multicast")

    while True:

        data, addr = sock.recvfrom(1024)

        if data.decode() == "DISCOVER":

            print("[AR] Discovery recebido")

            response = messages_pb2.DiscoveryMessage()

            response.device_id = "AR_01"
            response.device_type = "AR_CONDICIONADO"
            response.ip = HOST
            response.port = PORT
            response.status = status

            response_socket = socket.socket(
                socket.AF_INET,
                socket.SOCK_DGRAM
            )

            response_socket.sendto(
                response.SerializeToString(),
                ("127.0.0.1", DISCOVERY_RESPONSE_PORT)
            )

            print("[AR] Resposta enviada ao gateway")

threading.Thread(
    target=discovery_listener,
    daemon=True
).start()

while True:

    try:

        conn, addr = server_socket.accept()

        data = conn.recv(1024)

        cmd_msg = messages_pb2.AirConditionerCommand()
        cmd_msg.ParseFromString(data)

        command = cmd_msg.command

        print(f"[AR] Comando recebido: {command}")

        if command == "ATIVAR":
            status = "ONLINE"

        elif command == "DESATIVAR":
            status = "OFFLINE"

        elif command.startswith("SET_TEMP"):

            partes = command.split()

            if len(partes) == 2:
                temperature = int(partes[1])

        response = messages_pb2.AirConditionerState()

        response.device_id = "AR_01"
        response.status = status
        response.temperature = temperature

        conn.send(
            response.SerializeToString()
        )

        conn.close()

    except Exception as e:

        print(f"[ERRO AR] {e}")