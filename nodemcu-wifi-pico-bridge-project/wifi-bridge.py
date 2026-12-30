import network
import socket
import time
import uos
from machine import UART, Pin

# 1. Connect to 2.4 GHz Wi-Fi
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
print("\nConnected! Open this URL in your browser: http://" + ip)
time.sleep(1)

# 2. Detach USB REPL from UART0 and map UART0 to D8 (TX=GPIO15) & D7 (RX=GPIO13)
uos.dupterm(None, 1)
print("UART0 on D8/D7 for Pico communication.")
uart = UART(0, baudrate=9600, tx=Pin(15), rx=Pin(13))

pico_state = "UNKNOWN"

def send_to_pico(command):
    global pico_state
    # Clear old bytes if any
    while uart.any():
        uart.read()

    uart.write(command + "\n")

    # Wait up to 1 second for Pico's ON / OFF reply
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < 1000:
        if uart.any():
            msg = uart.readline()
            if msg:
                text = msg.decode().strip()
                if text in ("ON", "OFF"):
                    pico_state = text
                    return
        time.sleep(0.02)

    # No reply within 1 second -> Pico disconnected
    raise RuntimeError("Pico disconnected on UART")

def web_page():
    with open("nodemcu-led-control.html", "r") as f:
        html = f.read()
    return html.replace("{{STATE}}", pico_state)


# 3. Start Web Server on Port 80
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("", 80))
server.listen(5)

try:
    # Ask Pico for its initial state on startup
    send_to_pico("STARTED...")

    while True:
        conn, addr = server.accept()
        request = conn.recv(1024).decode()

        if "GET /stop" in request:
            send_to_pico("OFF")
            conn.send("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nConnection: close\r\n\r\n<h1>Bridge Stopped.</h1>")
            conn.close()
            raise KeyboardInterrupt("Stopped via browser (/stop)")
        elif "GET /?led=on" in request:
            send_to_pico("ON")
            # Redirect browser URL back to "/" so Refresh never re-sends ON
            conn.send("HTTP/1.1 303 See Other\r\nLocation: /\r\nConnection: close\r\n\r\n")
            conn.close()
            continue
        elif "GET /?led=off" in request:
            send_to_pico("OFF")
            # Redirect browser URL back to "/" so Refresh never re-sends OFF
            conn.send("HTTP/1.1 303 See Other\r\nLocation: /\r\nConnection: close\r\n\r\n")
            conn.close()
            continue
        elif "GET /favicon.ico" in request:
            conn.send("HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n")
            conn.close()
            continue

        response = web_page()
        conn.send("HTTP/1.1 200 OK\r\n")
        conn.send("Content-Type: text/html\r\n")
        conn.send("Connection: close\r\n\r\n")
        conn.sendall(response)
        conn.close()

except (KeyboardInterrupt, Exception) as e:
    stop_reason = str(e)

finally:
    send_to_pico("STOPPED...")
    server.close()
    uos.dupterm(UART(0, 115200), 1)
    time.sleep(0.1)
    print("\nProgram stopped:", stop_reason if "stop_reason" in locals() else "Unknown")
    print("Exiting program.")