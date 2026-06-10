import socket
import threading
import sys
import os
import time
import struct
import statistics

# Permite importar arquivos da pasta proto
sys.path.append(os.path.abspath("../proto"))

import messages_pb2

# Dispositivos conhecidos pelo gateway
devices = {}

historico_temperatura = []

historico_co2 = []

MULTICAST_GROUP = '224.1.1.1'
MULTICAST_PORT = 10000

DISCOVERY_RESPONSE_PORT = 10001


def udp_sensores():

    HOST = '127.0.0.1'
    PORT = 5000

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    server_socket.bind((HOST, PORT))

    print(f"[UDP] Gateway escutando em {HOST}:{PORT}")

    while True:

        data, address = server_socket.recvfrom(1024)

        msg = messages_pb2.SensorData()

        msg.ParseFromString(data)

        print(f"\n[UDP] Mensagem recebida de {address}")
        print(f"[UDP] Sensor ID: {msg.sensor_id}")
        print(f"[UDP] Tipo: {msg.type}")
        print(f"[UDP] Valor: {msg.value}")
       
        if msg.type == "temperature":
            historico_temperatura.append(msg.value)

        elif msg.type == "air_quality":
            historico_co2.append(msg.value)


def tcp_server():

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    server.bind(("127.0.0.1", 7000))

    server.listen()

    print("[TCP] Gateway aguardando clientes")

    while True:

        conn, addr = server.accept()

        print(f"\n[TCP] Cliente conectado: {addr}")

        data = conn.recv(1024)

        cmd_msg = messages_pb2.ClientCommand()

        cmd_msg.ParseFromString(data)

        command = cmd_msg.command
        partes = command.split()
        

        print(f"[TCP] Comando recebido: {command}")

        if command == "MEDIA_TEMP":

            if len(historico_temperatura) == 0:

                response_text = "Nenhuma leitura disponível."

            else:

                media = sum(historico_temperatura) / len(historico_temperatura)

                response_text = (
                    f"Média de temperatura: {media:.2f} °C"
                )

        elif command == "MEDIA_CO2":

            if len(historico_co2) == 0:

                response_text = "Nenhuma leitura disponível."

            else:

                media = sum(historico_co2) / len(historico_co2)

                response_text = (
                    f"Média de CO2: {media:.2f} ppm"
                )

        elif command == "DESVIO_CO2":

            if len(historico_co2) < 2:

                response_text = (
                    "São necessárias pelo menos 2 leituras de CO2."
                )

            else:

                desvio = statistics.stdev(historico_co2)

                response_text = (
                    f"Desvio padrão do CO2: {desvio:.2f} ppm"
                )

        elif command == "LISTAR":

            if not devices:
                response_text = "Nenhum dispositivo registrado."

            else:

                linhas = []

                for device_id, info in devices.items():

                    if "temperature" in info:

                        linhas.append(
                            f"{device_id} | Tipo: {info['type']} | "
                            f"Status: {info['status']} | "
                            f"Temperatura: {info['temperature']}°C"
                        )

                    elif "state" in info:

                        linhas.append(
                            f"{device_id} | Tipo: {info['type']} | "
                            f"Estado: {info['state']} | "
                            f"Status: {info['status']}"
                        )

                    else:

                        linhas.append(
                            f"{device_id} | Tipo: {info['type']} | "
                            f"Status: {info['status']}"
                        )

                response_text = "\n".join(linhas)

        elif partes[0] == "ATIVAR":

            if len(partes) < 2:

                response_text = "Uso: ATIVAR <DISPOSITIVO>"

            else:

                device_id = partes[1]

                if device_id == "SEMAFORO_01":

                    enviar_comando_semaforo("ATIVAR")

                    response_text = "Semáforo ativado"

                elif device_id == "AR_01":

                    enviar_comando_ar("ATIVAR")

                    response_text = "Ar-condicionado ativado"

                else:

                    response_text = "Dispositivo não encontrado"

        elif partes[0] == "DESATIVAR":

            if len(partes) < 2:

                response_text = "Uso: DESATIVAR <DISPOSITIVO>"

            else:

                device_id = partes[1]

                if device_id == "SEMAFORO_01":

                    enviar_comando_semaforo("DESATIVAR")

                    response_text = "Semáforo desativado"

                elif device_id == "AR_01":

                    enviar_comando_ar("DESATIVAR")

                    response_text = "Ar-condicionado desativado"

                else:

                    response_text = "Dispositivo não encontrado"

        elif partes[0] == "SET_TEMP":

            if len(partes) < 3:

                response_text = "Uso: SET_TEMP AR_01 <temperatura>"

            else:

                device_id = partes[1]
                temperatura = partes[2]

                if device_id == "AR_01":

                    enviar_comando_ar(
                        f"SET_TEMP {temperatura}"
                    )

                    response_text = (
                        f"Temperatura alterada para {temperatura}°C"
                    )

                else:

                    response_text = "Dispositivo não encontrado"

        else:

            enviar_comando_semaforo(command)

            response_text = f"Comando '{command}' enviado ao semáforo"

        resp_msg = messages_pb2.GatewayResponse()

        resp_msg.message = response_text

        conn.send(resp_msg.SerializeToString())

        conn.close()


def enviar_comando_semaforo(command):

    HOST = '127.0.0.1'
    PORT = 6000

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    client_socket.connect((HOST, PORT))

    command_msg = messages_pb2.TrafficLightCommand()

    command_msg.command = command

    client_socket.send(
        command_msg.SerializeToString()
    )

    response_data = client_socket.recv(1024)

    response_msg = messages_pb2.TrafficLightState()

    response_msg.ParseFromString(response_data)

    print("\n[TCP] Resposta do semáforo:")
    print(f"Dispositivo: {response_msg.device_id}")
    print(f"Estado: {response_msg.state}")
    print(f"Status: {response_msg.status}")

    devices[response_msg.device_id] = {
        "state": response_msg.state,
        "status": response_msg.status
    }

    client_socket.close()

def enviar_comando_ar(command):

    HOST = "127.0.0.1"
    PORT = 6500

    client_socket = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    client_socket.connect((HOST, PORT))

    command_msg = messages_pb2.AirConditionerCommand()

    command_msg.command = command

    client_socket.send(
        command_msg.SerializeToString()
    )

    response_data = client_socket.recv(1024)

    response_msg = messages_pb2.AirConditionerState()

    response_msg.ParseFromString(response_data)

    print("\n[TCP] Resposta do ar-condicionado:")
    print(f"Dispositivo: {response_msg.device_id}")
    print(f"Status: {response_msg.status}")
    print(f"Temperatura: {response_msg.temperature}°C")

    devices[response_msg.device_id] = {
        "type": "AR_CONDICIONADO",
        "status": response_msg.status,
        "temperature": response_msg.temperature
    }

    client_socket.close()

def enviar_discovery():

    sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM,
        socket.IPPROTO_UDP
    )

    ttl = struct.pack('b', 1)

    sock.setsockopt(
        socket.IPPROTO_IP,
        socket.IP_MULTICAST_TTL,
        ttl
    )

    sock.sendto(
        b"DISCOVER",
        (MULTICAST_GROUP, MULTICAST_PORT)
    )

    print("\n[DISCOVERY] Mensagem multicast enviada.")

def receber_discovery():

    sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    )

    sock.bind(
        ("127.0.0.1", DISCOVERY_RESPONSE_PORT)
    )

    print(
        f"[DISCOVERY] Escutando respostas na porta {DISCOVERY_RESPONSE_PORT}"
    )

    while True:

        data, addr = sock.recvfrom(1024)

        msg = messages_pb2.DiscoveryMessage()

        msg.ParseFromString(data)

        devices[msg.device_id] = {
            "type": msg.device_type,
            "ip": msg.ip,
            "port": msg.port,
            "status": msg.status
        }

        print("\n===== DISPOSITIVO DESCOBERTO =====")
        print(f"ID: {msg.device_id}")
        print(f"Tipo: {msg.device_type}")
        print(f"IP: {msg.ip}")
        print(f"Porta: {msg.port}")
        print(f"Status: {msg.status}")

        print("\n[DISCOVERY] Dispositivo registrado com sucesso.")

        

if __name__ == "__main__":

    threading.Thread(
        target=udp_sensores,
        daemon=True
    ).start()

    threading.Thread(
        target=tcp_server,
        daemon=True
    ).start()

    threading.Thread(
        target=receber_discovery,
        daemon=True
    ).start()

    time.sleep(2)

    enviar_discovery()

    while True:
        time.sleep(1)