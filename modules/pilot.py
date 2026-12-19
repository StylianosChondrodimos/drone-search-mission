# Σκαλιά 4 και 6: αποστολή αναζήτησης με έλεγχο καιρού, μπαταρίας, φράχτη και κάμερα
from pymavlink import mavutil
import time
from planner import points
from geopy.distance import geodesic
from checkweather import drone_weather_check
from camera import see_person, target_side, close_camera
import folium


# Στέλνει το drone σε σημείο GPS, σε ύψος height μέτρων
def go_to(lat, lon, height):
    drone.mav.set_position_target_global_int_send(
        0, drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
        0b110111111000,  # μάσκα: χρησιμοποίησε μόνο τη θέση
        int(lat * 1e7), int(lon * 1e7), height,
        0, 0, 0, 0, 0, 0, 0, 0)


# Κινεί το drone με ταχύτητα (m/s) σε σχέση με το πού κοιτάει.
# forward: μπροστά(+)/πίσω(-), right: δεξιά(+)/αριστερά(-), down: κάτω(+)/πάνω(-)
# Αν δεν ξανασταλεί σε λίγα δευτερόλεπτα, το drone σταματάει μόνο του.
def set_velocity(forward, right, down):
    drone.mav.set_position_target_local_ned_send(
        0, drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED,  # κατευθύνσεις σε σχέση με το drone
        0b110111000111,                             # μάσκα: χρησιμοποίησε μόνο την ταχύτητα
        0, 0, 0,
        forward, right, down,
        0, 0, 0, 0, 0)


def get_battery():
    msg = drone.recv_match(type='SYS_STATUS', blocking=True)
    return msg.battery_remaining


# Πετάει προς το σημείο και ελέγχει φράχτη, μπαταρία και κάμερα σε κάθε γύρο.
# Επιστρέφει 'arrived', 'person' ή 'abort'.
def wait_arrival(point,camera_on):
    while True:
        msg = drone.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
        here = (msg.lat / 1e7, msg.lon / 1e7)

        # πρώτα η ασφάλεια
        if geodesic(here, points[0]).meters > max_distance:
            print('Outside the fence, returning to home.')
            drone.set_mode('RTL')
            return 'abort'

        battery = get_battery()
        if battery < min_battery:
            print(f'Low battery ({battery}%), returning to home.')
            drone.set_mode('RTL')
            return 'abort'


        # εδώ τα features
        if camera_on==True and see_person():
            go_to(here[0], here[1], 10)  # σταματάει εκεί που είναι
            print(f'Person found at {here}')
            return 'person'
        if geodesic(here, point).meters <= 2:
            return 'arrived'


# Μένει πάνω από τον άνθρωπο και κινείται προς την πλευρά του.
# Αν τον χάσει: περιμένει, μετά ψάχνει, και στο τέλος γυρνάει στη βάση.
def lock_on_person():
    lost = 0
    last_side = ''
    previous_state = ''
    while True:
        side = target_side()
        if side == 'end':
            print('No camera image, returning to home.')
            close_camera()
            drone.set_mode('RTL')
            return
        if side != 'None':
            lost = 0
            last_side = side
            state = f'locked ({side})'
            if side == 'right':
                set_velocity(0, 1, 0)
            else:
                set_velocity(0, -1, 0)
        else:
            lost += 1
            if lost < limit:
                state = 'waiting'
                set_velocity(0, 0, 0)  # μένει ακίνητο
            elif lost < search_limit:
                state = f'searching {last_side}'
                if last_side == 'right':
                    set_velocity(0, 1, 0)
                else:
                    set_velocity(0, -1, 0)
            else:
                print('Target lost, returning to home.')
                drone.set_mode('RTL')
                return

        if state != previous_state:  # τυπώνει μόνο όταν αλλάζει η κατάσταση
            print(state)
            previous_state = state

        # Όταν τελειώσει το βίντεο, ο γύρος γίνεται ακαριαίος.
        # Η παύση κρατάει κάθε γύρο τουλάχιστον 0.1 δευτ., ώστε τα όρια να μετράνε χρόνο.
        time.sleep(0.01)


def mission_map(person_location):
    drone_map = folium.Map(location=points[0], zoom_start=16)   # 1. φτιάχνει τον χάρτη
    for point in points:                                        # 2. ένα σημάδι για κάθε σημείο
        folium.Marker(point).add_to(drone_map)

    folium.PolyLine(points + [points[0]]).add_to(drone_map)     # 3. η γραμμή της διαδρομής
    folium.Marker(person_location, popup='Person found',icon=folium.Icon(color='red')).add_to(drone_map)  # 4. ο άνθρωπος
    drone_map.save("other/mission_map.html")                    # 5. αποθήκευση, πάντα τελευταία


min_battery = 30    # %
max_distance = 600  # μέτρα από το home (φράχτης)
limit = 50          # γύροι αναμονής πριν αρχίσει να ψάχνει
search_limit = 150  # γύροι συνολικά πριν γυρίσει στη βάση
camera_on=False     # η κάμερα ανοίγει μετά το points[1], το χρησημοποιω στην wait_arrival    

drone = mavutil.mavlink_connection('tcp:127.0.0.1:5762')
drone.wait_heartbeat()
print('Connected to the drone.')
drone.set_mode('GUIDED')
print('Checking the weather...')
if not drone_weather_check():
    print('Cannot take off because of the weather.')
    exit()

drone.arducopter_arm()
drone.motors_armed_wait()
print('Drone is armed, taking off.')

# ζητάει από το drone να στέλνει θέση και μπαταρία 4 φορές το δευτερόλεπτο
drone.mav.request_data_stream_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_POSITION, 4, 1)
drone.mav.request_data_stream_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_EXTENDED_STATUS, 4, 1)

drone.mav.command_long_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
    0, 0, 0, 0, 0, 0, 0, 10)
time.sleep(15)  # χρόνος να φτάσει στα 10 μέτρα

answer = ''
for point in points + [points[0]]:
    print(f'Flying to {point}, battery: {get_battery()}%')
    go_to(point[0], point[1], 10)
    answer = wait_arrival(point,camera_on)
    if point==points[1]:
        camera_on=True
    if answer != 'arrived':  # 'person' ή 'abort': σταματάει η διαδρομή
        break

if answer == 'arrived':
    print('Route completed, no person found. Landing.')
    drone.set_mode('LAND')
elif answer == 'person':
    print('Start locking on the person.')
    msg = drone.recv_match(type='GLOBAL_POSITION_INT', blocking=True)  # θέση του drone τώρα
    here = (msg.lat / 1e7, msg.lon / 1e7)
    mission_map(here)
    print('Mission map saved to other/mission_map.html')
    lock_on_person()
   
