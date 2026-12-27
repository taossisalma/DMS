import cv2


_NIGHT_CLAHE = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))


def prepare_frame(frame, night_mode=False):
    if not night_mode:
        return frame
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    lightness, a_channel, b_channel = cv2.split(lab)
    lightness = _NIGHT_CLAHE.apply(lightness)
    return cv2.cvtColor(
        cv2.merge((lightness, a_channel, b_channel)), cv2.COLOR_LAB2BGR
    )
