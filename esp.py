import network
import socket
import time
import json
import ntptime
from machine import Pin

# =====================================
# CONFIGURATION
# =====================================

WIFI_SSID = "Home"
WIFI_PASSWORD = "azerty.1"

STATIC_IP = "192.168.11.201"
SUBNET = "255.255.255.0"
GATEWAY = "192.168.11.1"
DNS = "1.1.1.1"

SERVER_PORT = 81

API_TOKEN = "w4kTCtCRGsdtmL29BuEuDY3Yw0gohu9XiVlI84H"

# Active LOW relay
relay = Pin(26, Pin.OUT, value=1)

# =====================================
# WIFI CONNECTION
# =====================================

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.ifconfig((STATIC_IP, SUBNET, GATEWAY, DNS))

if not wlan.isconnected():
    print("Connecting to WiFi...")
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)

    timeout = 30
    while not wlan.isconnected() and timeout > 0:
        print("Waiting for WiFi...")
        time.sleep(1)
        timeout -= 1

if not wlan.isconnected():
    raise RuntimeError("WiFi connection failed")

print("WiFi connected!")
print("IP:", wlan.ifconfig()[0])

# =====================================
# DATE AND TIME (NTP)
# =====================================

try:
    ntptime.host = "pool.ntp.org"
    ntptime.settime()
    print("NTP time synchronized!")
except Exception as e:
    print("NTP synchronization failed:", e)

def get_datetime():
    t = time.localtime()
    return "{:02d}/{:02d}/{:04d} {:02d}:{:02d}:{:02d}".format(
        t[2], t[1], t[0], t[3], t[4], t[5]
    )

# =====================================
# HTTP RESPONSE
# =====================================

def send_response(client, status, data):
    body = json.dumps(data)
    response = (
        "HTTP/1.1 " + status + "\r\n"
        "Content-Type: application/json\r\n"
        "Access-Control-Allow-Origin: *\r\n"
        "Connection: close\r\n"
        "Content-Length: " + str(len(body)) + "\r\n"
        "\r\n" + body
    )
    client.send(response.encode())

# =====================================
# HTTP REQUEST HANDLER
# =====================================

def handle_request(client):
    client.settimeout(5)
    request = b""

    while b"\r\n\r\n" not in request:
        chunk = client.recv(1024)
        if not chunk:
            return
        request += chunk

        if len(request) > 4096:
            send_response(client, "413 Payload Too Large", {"error": "Headers too large"})
            return

    header_data, body = request.split(b"\r\n\r\n", 1)
    headers = header_data.decode().split("\r\n")

    request_line = headers[0].split()

    if len(request_line) < 2:
        send_response(client, "400 Bad Request", {"error": "Invalid request"})
        return

    method = request_line[0]
    path = request_line[1]

    header_dict = {}

    for header in headers[1:]:
        if ":" in header:
            key, value = header.split(":", 1)
            header_dict[key.strip().lower()] = value.strip()

    # Only POST /relay
    if method != "POST" or path != "/relay":
        send_response(client, "404 Not Found", {"error": "Endpoint not found"})
        return

    # Bearer authentication
    auth = header_dict.get("authorization", "")

    if auth != "Bearer " + API_TOKEN:
        send_response(client, "401 Unauthorized", {"error": "Invalid token"})
        return

    # Read complete HTTP body
    try:
        content_length = int(header_dict.get("content-length", "0"))
    except ValueError:
        send_response(client, "400 Bad Request", {"error": "Invalid Content-Length"})
        return

    if content_length > 1024 or content_length <= 0:
        send_response(client, "413 Payload Too Large", {"error": "Invalid body size"})
        return

    while len(body) < content_length:
        chunk = client.recv(1024)
        if not chunk:
            break
        body += chunk

    if len(body) != content_length:
        send_response(client, "400 Bad Request", {"error": "Incomplete body"})
        return

    # Parse JSON
    try:
        data = json.loads(body.decode())
    except Exception:
        send_response(client, "400 Bad Request", {"error": "Invalid JSON"})
        return

    if not isinstance(data, dict):
        send_response(client, "400 Bad Request", {"error": "JSON object required"})
        return

    action = data.get("action", "")
    if not isinstance(action, str):
        send_response(client, "400 Bad Request", {"error": "Invalid action"})
        return

    action = action.lower()
    delay = data.get("sleep", 0)

    if action not in ("on", "off"):
        send_response(client, "400 Bad Request", {"error": "Action must be on or off"})
        return

    if not isinstance(delay, int) or isinstance(delay, bool) or delay < 0 or delay > 60000:
        send_response(client, "400 Bad Request", {"error": "Sleep must be 0-60000 ms"})
        return

    # Relay control (Active LOW)
    if action == "on":
        relay.value(0)
        print("Relay ON")

        if delay > 0:
            time.sleep_ms(delay)
            relay.value(1)
            print("Relay automatically OFF")
    else:
        relay.value(1)
        print("Relay OFF")

    relay_state = "OFF" if action == "off" or delay > 0 else "ON"

    send_response(client, "200 OK", {
        "success": True,
        "action": action,
        "relay": relay_state,
        "delay_ms": delay,
        "ip": wlan.ifconfig()[0],
        "datetime": get_datetime()
    })

# =====================================
# HTTP SERVER
# =====================================

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", SERVER_PORT))
server.listen(3)

print("================================")
print("ESP32 RELAY REST API")
print("================================")
print("Listening on:", wlan.ifconfig()[0])
print("Port:", SERVER_PORT)
print("Endpoint: POST /relay")
print("Datetime:", get_datetime())
print("================================")

while True:
    client, address = server.accept()
    print("Request from:", address)

    try:
        handle_request(client)
    except Exception as e:
        print("Request error:", e)
        try:
            send_response(client, "500 Internal Server Error", {
                "success": False,
                "error": "Internal server error",
                "datetime": get_datetime()
            })
        except Exception:
            pass
    finally:
        client.close()