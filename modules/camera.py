from ultralytics import YOLO
import cv2


# Έξω από τις συναρτήσεις: φορτώνονται μία φορά,
# και το βίντεο συνεχίζει από εκεί που έμεινε σε κάθε κλήση.
model = YOLO('other/yolo26n.pt')
capture = cv2.VideoCapture('other/video.mp4')
target = 3  # το ID του ανθρώπου που ακολουθεί το drone


# Κοιτάει ένα καρέ. Επιστρέφει 'right', 'left', 'None' (δεν βλέπει τον στόχο) ή 'end' (κανένα καρέ)
def target_side():
    ok, frame = capture.read()
    if not ok:
        return 'end'
    results = model.track(frame, persist=True, classes=[0], verbose=False)
    cv2.imshow('camera', results[0].plot())
    cv2.waitKey(1)
    for box in results[0].boxes:
        if box.id is not None:           # έχει πάρει αριθμό;
            if int(box.id) == target:    # είναι ο στόχος;
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                if (x1 + x2) // 2 > frame.shape[1] // 2:
                    return 'right'
                else:
                    return 'left'
    return 'None'


# True αν βλέπει άνθρωπο σε αυτό το καρέ
def see_person():
    ok,frame=capture.read()
    if not ok:
        return False
    results=model.track(frame,persist=True,classes=[0],verbose=False)
    picture=results[0].plot()
    cv2.imshow("camera",picture)
    key=cv2.waitKey(1)
    if len(results[0].boxes)>0:
        return True
    else:
        return False


# Κλείνει το βίντεο και το παράθυρο της κάμερας
def close_camera():
    capture.release()
    cv2.destroyAllWindows()
