# Drone Search Mission (Python, simulation)

[Ελληνικά](README.el.md)

A small autonomous drone project written in Python. A simulated drone checks the weather,
flies a planned route, looks for people with a camera (YOLO), stops when it finds one,
marks the spot on a map, and follows the person. If it loses the person, it waits,
searches, and finally returns home.

Everything runs in simulation: ArduPilot SITL inside **Mission Planner** for the drone,
and a recorded video as the drone's camera.

![Mission map](docs/mission_map.png)

*Mission map: the planned route (blue) and the place where the person was found (red).*

## What it does

1. **Weather check:** gets live wind, gusts, rain and visibility from the Open-Meteo API.
   The drone does not take off if the weather is unsafe.
2. **Route planning:** computes route length, flight time and whether the battery is
   enough (with a 25% safety margin), and draws the route on a map.
3. **Autonomous flight:** takes off and flies the route waypoint by waypoint
   over MAVLink (pymavlink).
4. **Safety checks on every step:** geofence (max distance from home) and low battery.
   If either fails, the drone returns to launch (RTL).
5. **Person detection:** a YOLO model looks for people in the camera image while
   the drone flies.
6. **Mission map:** when a person is found, the drone stops and saves a map with the
   route and the location of the find.
7. **Target lock:** the drone follows one tracked person (by tracker ID) and moves
   left or right towards them. If the person is lost it **waits**, then **searches**
   towards the side where they were last seen, then returns home.

## Project structure

```
drone_project/
├── modules/
│   ├── pilot.py         # the full mission (run this)
│   ├── camera.py        # camera: YOLO detection and target side
│   ├── checkweather.py  # weather check (Open-Meteo)
│   ├── planner.py       # route, distance, flight time, map
│   ├── fly.py           # simple route flight, without safety checks
│   └── vision.py        # target lock test on the video, without a drone
├── other/
│   ├── video.mp4        # sample drone footage used as the camera
│   ├── yolo26n.pt       # YOLO model
│   ├── map.html         # route map (planner.py)
│   └── mission_map.html # mission map with the find (pilot.py)
└── requirements.txt
```

## Requirements

- Windows with Python 3.14 (other recent versions should also work)
- [Mission Planner](https://ardupilot.org/planner/) (ArduPilot ground station with built-in simulator)
- Python packages in `requirements.txt`

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## How to run

1. Open Mission Planner, go to the **Simulation** tab and choose a multicopter.
   In the extra command line field add the home position, so the drone starts at the
   first waypoint:

   ```
   --home=40.5190,22.9690,7,0
   ```

2. From the `drone_project` folder, run the mission:

   ```powershell
   python modules/pilot.py
   ```

   The script connects to the simulator at `tcp:127.0.0.1:5762`.

Other scripts:

```powershell
python modules/planner.py   # route numbers and other/map.html
python modules/vision.py    # target lock on the video only
```

### Example output

```
Connected to the drone.
Checking the weather...
Weather is safe for flight.
Drone is armed, taking off.
Flying to (40.519, 22.969), battery: 100%
Flying to (40.522, 22.969), battery: 100%
Flying to (40.522, 22.973), battery: 87%
Person found at (40.5220046, 22.9690008)
Start locking on the person.
Mission map saved to other/mission_map.html
locked (right)
locked (left)
No camera image, returning to home.
```

## Limitations

This is a learning project, and these are its known limits:

- **Simulation only.** Not tested on a real drone.
- **The camera is a recorded video.** It does not change when the drone moves, so the
  drone cannot really get closer to the person. The code only shows that the drone
  takes the right decisions.
- **The camera turns on after the second waypoint** (`camera_on` in `pilot.py`),
  because the sample video shows people from the first frame. With a real camera it
  should be on for the whole route.
- **The target ID is fixed** (`target = 3` in `camera.py`) and was chosen by watching
  the sample video.
- **The red marker is the drone's position** when it saw the person, not the exact
  position of the person.
- **The weather limits are relaxed for testing** (`min_visibility` in
  `checkweather.py`). Real flights need much stricter limits.
- The geofence and battery checks run during the route, but not while the drone
  follows the person.

## Next steps

- Gazebo simulation with a virtual camera that moves with the drone
- ROS 2
- Choose the target automatically and re-acquire it after an ID change

## Built with

Python, pymavlink, Mission Planner / ArduPilot SITL, Ultralytics YOLO, OpenCV,
folium, geopy, Open-Meteo API.

Sample video: free stock drone footage from Pexels (compressed copy, no audio).

## License

AGPL-3.0, the same license as Ultralytics YOLO, which this project uses. See `LICENSE`.
