# file: dual_servo_ultrasonic.py
import time
import pigpio

# ----- Pin map (BCM numbering) -----
TRIG = 23
ECHO = 24
SERVO1 = 12
SERVO2 = 13

# ----- Setup -----
pi = pigpio.pi()
if not pi.connected:
    raise RuntimeError("pigpio daemon not running. Start with: sudo systemctl start pigpiod")

# HC-SR04
pi.set_mode(TRIG, pigpio.OUTPUT)
pi.set_mode(ECHO, pigpio.INPUT)
pi.write(TRIG, 0)  # idle low

# Servos (pigpio uses pulse width in microseconds, ~500–2500)
def angle_to_us(angle):
    # Map 0..180 deg -> 500..2500 us (adjust min/max per your servos)
    angle = max(0, min(180, angle))
    return int(500 + (2000 * angle / 180.0))

def servo_write(servo_gpio, angle):
    pi.set_servo_pulsewidth(servo_gpio, angle_to_us(angle))

# Utility: measure distance in cm
def read_distance_cm(timeout_s=0.04):
    # Send 10us pulse
    pi.gpio_trigger(TRIG, 10, 1)

    # Wait for ECHO to go high
    t0 = time.time()
    while pi.read(ECHO) == 0:
        if time.time() - t0 > timeout_s:
            return None

    start = time.time()

    # Wait for ECHO to go low
    while pi.read(ECHO) == 1:
        if time.time() - start > timeout_s:
            return None

    end = time.time()

    # Duration in seconds
    dt = end - start
    # Sound speed ~34300 cm/s; distance is (dt * 34300) / 2
    return (dt * 34300.0) / 2.0

def center_servos():
    servo_write(SERVO1, 90)
    servo_write(SERVO2, 90)

try:
    center_servos()
    time.sleep(0.5)

    while True:
        d = read_distance_cm()
        if d is not None:
            print(f"Distance: {d:.1f} cm")
        else:
            print("Distance: timeout")

        if d is not None and d < 20.0:
            # Obstacle behavior (match your Arduino logic)
            servo_write(SERVO1, 90)
            servo_write(SERVO2, 90)
            time.sleep(0.5)

            servo_write(SERVO1, 180)  # right
            servo_write(SERVO2, 0)    # left
            time.sleep(1.0)

            servo_write(SERVO1, 0)    # left
            servo_write(SERVO2, 180)  # right
            time.sleep(1.0)

            center_servos()
            time.sleep(0.5)
        else:
            # “Move straight” pattern — adjust to your mechanism
            servo_write(SERVO1, 0)
            servo_write(SERVO2, 180)

        time.sleep(0.1)

except KeyboardInterrupt:
    pass
finally:
    # Stop servo pulses and cleanup
    pi.set_servo_pulsewidth(SERVO1, 0)
    pi.set_servo_pulsewidth(SERVO2, 0)
    pi.stop()
