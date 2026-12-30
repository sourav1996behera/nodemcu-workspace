import network
import socket
import time
from machine import Pin

# 1. Setup Onboard LED (GPIO 2 / D4 is active-low: 0 = ON, 1 = OFF)
led = Pin(2, Pin.OUT)
led.value(1)  # Start with LED OFF

# 2. Connect to 2.4 GHz Wi-Fi
SSID = "Airtel_sour_2007"
PASSWORD = "air73930"

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

print("Connecting to Wi-Fi...", end="")
while not wlan.isconnected():
    print(".", end="")
    time.sleep(0.5)

ip = wlan.ifconfig()[0]
print("\nConnected! Open this URL in your browser:")
print("http://" + ip)


# 3. Load HTML from nodemcu-led-control.html
def web_page():
    state = "ON" if led.value() == 0 else "OFF"
    with open("nodemcu-led-control.html", "r") as f:
        html = f.read()
    return html.replace("{{STATE}}", state)


# 4. Start Web Server on Port 80
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("", 80))
server.listen(5)

try:
    while True:
        conn, addr = server.accept()
        request = conn.recv(1024).decode()

        if "GET /?led=on" in request:
            led.value(0)
            print("LED turned ON")
        elif "GET /?led=off" in request:
            led.value(1)
            print("LED turned OFF")

        response = web_page()
        conn.send("HTTP/1.1 200 OK\r\n")
        conn.send("Content-Type: text/html\r\n")
        conn.send("Connection: close\r\n\r\n")
        conn.sendall(response)
        conn.close()
except KeyboardInterrupt:
    server.close()
    led.value(1)
    print("Server stopped.")
