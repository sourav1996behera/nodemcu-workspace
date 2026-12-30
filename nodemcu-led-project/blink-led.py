from machine import Pin
import time

led = Pin(2, Pin.OUT)  # D4 onboard blue LED (active-low)

try:
    while True:
        print("LED ON")
        led.value(0)  # Turn LED on (active-low)
        time.sleep(1)
        print("LED OFF")
        led.value(1)  # Turn LED off
        time.sleep(1)
except KeyboardInterrupt:
    print("Program stopped by user.")
finally:
    led.value(1)  # Ensure LED is turned off before exiting
    print("Exiting program.")