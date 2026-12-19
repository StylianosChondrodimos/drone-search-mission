# το drone πετάει τη διαδρομή του planner.py (χωρίς ελέγχους ασφαλείας)
from pymavlink import mavutil
import time
from planner import points
from geopy.distance import geodesic


# Στέλνει το drone σε σημείο GPS, σε ύψος height μέτρων
def go_to(lat, lon, height):
    drone.mav.set_position_target_global_int_send(
        0, drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
        0b110111111000,  # μάσκα: χρησιμοποίησε μόνο τη θέση
        int(lat * 1e7), int(lon * 1e7), height,
        0, 0, 0, 0, 0, 0, 0, 0)


# Περιμένει μέχρι το drone να φτάσει σε απόσταση 2 μέτρων από το σημείο
def wait_arrival(point):
    while True:
        msg = drone.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
        here = (msg.lat / 1e7, msg.lon / 1e7)
        if geodesic(here, point).meters <= 2:
            return


drone = mavutil.mavlink_connection('tcp:127.0.0.1:5762')
drone.wait_heartbeat()
print('Connected to the drone.')

drone.set_mode('GUIDED')
drone.arducopter_arm()
drone.motors_armed_wait()
print('Drone is armed, taking off.')

# ζητάει από το drone να στέλνει τη θέση του 4 φορές το δευτερόλεπτο
drone.mav.request_data_stream_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_POSITION, 4, 1)

drone.mav.command_long_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
    0, 0, 0, 0, 0, 0, 0, 10)
time.sleep(15)  # χρόνος να φτάσει στα 10 μέτρα

for point in points + [points[0]]:
    print(f'Flying to {point}')
    go_to(point[0], point[1], 10)
    wait_arrival(point)

print('Route completed, landing.')
drone.set_mode('LAND')
