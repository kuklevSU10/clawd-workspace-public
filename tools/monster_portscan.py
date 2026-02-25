import socket

IP = "100.105.16.68"
ports = [18789, 18790, 18791, 18792, 18800, 18809, 18810, 19789]

for port in ports:
    tcp = socket.socket()
    tcp.settimeout(2)
    result = tcp.connect_ex((IP, port))
    tcp.close()
    status = "OPEN" if result == 0 else f"closed({result})"
    print(f"{IP}:{port} -> {status}", flush=True)
