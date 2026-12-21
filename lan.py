"""Serve localhost and the selected LAN address in the same process."""
import socket
import sys
import ipaddress
import uvicorn
from contextlib import ExitStack

if __name__ == "__main__":
    ip = ipaddress.IPv4Address(sys.argv[1])
    if not any(ip in ipaddress.ip_network(n) for n in ("192.168.0.0/16","172.16.0.0/12","10.0.0.0/8")):
        sys.exit("Expected a private LAN address")
    with ExitStack() as stack:
        listeners = []
        for host in ("127.0.0.1", str(ip)):
            listeners.append(stack.enter_context(socket.create_server((host, 8741))))
        uvicorn.Server(uvicorn.Config("server:app", proxy_headers=False,access_log=False)).run(sockets=listeners)
