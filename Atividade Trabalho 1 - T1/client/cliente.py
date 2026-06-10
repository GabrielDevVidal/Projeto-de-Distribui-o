import socket
import sys
import os

sys.path.append(os.path.abspath("../proto"))

import messages_pb2

HOST = '127.0.0.1'
PORT = 7000

while True:

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    client_socket.connect((HOST, PORT))

    command = input("\nDigite um comando: ")

    if command == "sair":
        print("Encerrando cliente...")
        break

    command_msg = messages_pb2.ClientCommand()

    command_msg.command = command

    client_socket.send(
        command_msg.SerializeToString()
    )

    response_data = client_socket.recv(1024)

    response_msg = messages_pb2.GatewayResponse()

    response_msg.ParseFromString(response_data)

    print("\nResposta do gateway:")
    print(response_msg.message)

    client_socket.close()