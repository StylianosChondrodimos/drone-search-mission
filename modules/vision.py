# Σκαλί 5: κλείδωμα σε έναν άνθρωπο (ID) μέσα στο βίντεο, χωρίς drone
from ultralytics import YOLO
import cv2

model = YOLO('other/yolo26n.pt')
capture = cv2.VideoCapture('other/video.mp4')

target = 3          # το ID του ανθρώπου που ακολουθούμε
limit = 150          # καρέ αναμονής πριν αρχίσει να ψάχνει
search_limit = 450  # καρέ συνολικά πριν τα παρατήσει
counter = 0
lost = 0
last_side = ''
previous_state = ''

while True:
    ok, frame = capture.read()
    if not ok:
        break
    counter += 1

    results = model.track(frame, persist=True, classes=[0], verbose=False)
    found = False
    for box in results[0].boxes:
        if box.id is not None and int(box.id) == target:  # box.id είναι None αν δεν πήρε ακόμα ID
            found = True
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            if (x1 + x2) // 2 > frame.shape[1] // 2:
                last_side = 'right'
            else:
                last_side = 'left'

    if found:
        lost = 0
        state = f'locked ({last_side})'
    else:
        lost += 1
        if lost < limit:
            state = 'waiting'
        elif lost < search_limit:
            state = f'searching {last_side}'
        else:
            state = 'returning'

    if state != previous_state:  # τυπώνει μόνο όταν αλλάζει η κατάσταση
        print(f'frame {counter}: {state}')
        previous_state = state

    cv2.imshow('video', results[0].plot())
    if cv2.waitKey(1) == ord('q'):  # πάτα q για να σταματήσει
        break

capture.release()
cv2.destroyAllWindows()
print(f'Total frames: {counter}')
