
import cv2
import numpy as np
import random
import os
import yt_dlp
import time


# ==========================================
# CLASSIC CRT TV EMULATOR
# ==========================================

WIDTH = 640
HEIGHT = 480
WINDOW_NAME = "Classic CRT TV"

CHANNELS = {
    "1": {
        "name": "MTV / TMF (Retro Music)",
        "source": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    },
    "2": {
        "name": "Cartoon Network / Fox Kids",
        "source": "https://www.youtube.com/watch?v=L_LUpnjgPso"
    },
    "3": {
        "name": "Classic TV Testcard",
        "source": None
    },
    "0": {
        "name": "Static Noise / Off-Air",
        "source": None
    }
}


# ==========================================
# YOUTUBE VIDEO STREAM
# ==========================================

def get_video_stream(source):

    if not source:
        return None

    if os.path.isfile(source):
        return {
            "url": source,
            "headers": {}
        }

    ydl_opts = {
        "format": "best[ext=mp4]/best",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 20,
        "retries": 3,
        "extractor_args": {
            "youtube": {
                "player_client": ["android"]
            }
        }
    }

    try:

        print("[TV] Connecting to YouTube...")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:

            info = ydl.extract_info(
                source,
                download=False
            )

            url = info.get("url")

            if not url:
                return None

            headers = info.get("http_headers", {})

            print("[TV] Stream found!")

            return {
                "url": url,
                "headers": headers
            }

    except Exception as error:

        print(f"[TV] YouTube error: {error}")

        return None


# ==========================================
# OPEN VIDEO
# ==========================================

def open_channel(channel_key):

    source = CHANNELS[channel_key]["source"]

    if not source:
        return None

    stream = get_video_stream(source)

    if not stream:
        return None

    url = stream["url"]
    headers = stream["headers"]

    cap = cv2.VideoCapture()

    if headers:

        header_string = "".join(
            f"{key}: {value}\r\n"
            for key, value in headers.items()
        )

        params = [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
            20000,
            cv2.CAP_PROP_READ_TIMEOUT_MSEC,
            15000,
            cv2.CAP_PROP_FORMAT,
            -1
        ]

        # FFmpeg HTTP headers
        cap.open(
            url,
            cv2.CAP_FFMPEG,
            [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 20000,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 15000
            ]
        )

    else:

        cap.open(
            url,
            cv2.CAP_FFMPEG
        )

    if not cap.isOpened():

        print("[TV] FFmpeg could not open stream.")

        cap.release()

        return None

    print("[TV] Video successfully opened!")

    return cap


# ==========================================
# TESTCARD
# ==========================================

def generate_testcard(
    width=WIDTH,
    height=HEIGHT,
    channel_name="TEST CHANNEL"
):

    img = np.zeros(
        (height, width, 3),
        dtype=np.uint8
    )

    colors = [
        (255, 255, 255),
        (0, 255, 255),
        (255, 255, 0),
        (0, 255, 0),
        (255, 0, 255),
        (0, 0, 255),
        (255, 0, 0),
        (0, 0, 0)
    ]

    col_width = width // len(colors)

    for i, color in enumerate(colors):

        img[
            0:int(height * 0.75),
            i * col_width:(i + 1) * col_width
        ] = color

    cv2.rectangle(
        img,
        (0, int(height * 0.75)),
        (width, height),
        (30, 30, 30),
        -1
    )

    cv2.putText(
        img,
        f"NO SIGNAL - {channel_name}",
        (30, height - 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2,
        cv2.LINE_AA
    )

    return img


# ==========================================
# STATIC NOISE
# ==========================================

def generate_static():

    return np.random.randint(
        0,
        256,
        (HEIGHT, WIDTH, 3),
        dtype=np.uint8
    )


# ==========================================
# CRT EFFECTS
# ==========================================

def apply_crt_effects(frame):

    h, w = frame.shape[:2]

    if h < 2 or w < 2:
        return frame

    # Low resolution

    low_res = cv2.resize(
        frame,
        (max(1, w // 2), max(1, h // 2)),
        interpolation=cv2.INTER_NEAREST
    )

    frame = cv2.resize(
        low_res,
        (w, h),
        interpolation=cv2.INTER_NEAREST
    )

    # Chromatic aberration

    b, g, r = cv2.split(frame)

    r = np.roll(r, 2, axis=1)
    b = np.roll(b, -2, axis=1)

    frame = cv2.merge([b, g, r])

    # Analog noise

    noise = np.random.randint(
        0,
        25,
        (h, w, 3),
        dtype=np.uint8
    )

    frame = cv2.add(frame, noise)

    # Scanlines

    frame[::2] = (
        frame[::2].astype(np.float32) * 0.75
    ).astype(np.uint8)

    # VHS distortion

    if random.random() < 0.10:

        y = random.randint(0, h - 1)

        stripe_height = random.randint(
            2,
            min(8, h - y)
        )

        stripe = frame[
            y:y + stripe_height
        ].copy()

        stripe = np.roll(
            stripe,
            random.randint(-15, 15),
            axis=1
        )

        stripe = cv2.add(
            stripe,
            np.full_like(
                stripe,
                random.randint(30, 80)
            )
        )

        frame[
            y:y + stripe_height
        ] = stripe

    return frame


# ==========================================
# WINDOW CHECK
# ==========================================

def is_window_open():

    try:

        return (
            cv2.getWindowProperty(
                WINDOW_NAME,
                cv2.WND_PROP_VISIBLE
            ) >= 1
        )

    except cv2.error:

        return False


# ==========================================
# LOADING SCREEN
# ==========================================

def show_loading_screen(channel_name):

    for _ in range(12):

        if not is_window_open():
            return False

        frame = generate_static()

        cv2.putText(
            frame,
            f"TUNING SIGNAL: {channel_name}",
            (55, 240),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )

        cv2.imshow(WINDOW_NAME, frame)

        if cv2.waitKey(30) & 0xFF == ord("q"):
            return False

    return True


# ==========================================
# MAIN TV
# ==========================================

def main():

    print("=" * 60)
    print("       CLASSIC 90s & 2000s TV EMULATOR")
    print("=" * 60)

    print("\nAvailable channels:\n")

    for key, info in CHANNELS.items():
        print(f" [{key}] - {info['name']}")

    print("\nPress 0-3 to change channel.")
    print("Press Q to turn off the TV.\n")

    current_key = "1"

    cap = None
    zapping_effect = 0

    cv2.namedWindow(
        WINDOW_NAME,
        cv2.WINDOW_NORMAL
    )

    cv2.resizeWindow(
        WINDOW_NAME,
        800,
        600
    )

    if not show_loading_screen(
        CHANNELS[current_key]["name"]
    ):
        cv2.destroyAllWindows()
        return

    cap = open_channel(current_key)

    try:

        while True:

            if not is_window_open():
                print("[TV] Window closed.")
                break

            frame = None

            # Read video

            if cap is not None and cap.isOpened():

                ret, video_frame = cap.read()

                if ret and video_frame is not None:

                    frame = video_frame

                else:

                    print("[TV] Video ended.")

                    cap.release()
                    cap = None

            # Fallback

            if frame is None:

                if current_key == "0":

                    frame = generate_static()

                else:

                    frame = generate_testcard(
                        channel_name=CHANNELS[current_key]["name"]
                    )

            else:

                frame = cv2.resize(
                    frame,
                    (WIDTH, HEIGHT),
                    interpolation=cv2.INTER_LINEAR
                )

            # Zapping

            if zapping_effect > 0:

                frame = generate_static()
                zapping_effect -= 1

            else:

                frame = apply_crt_effects(frame)

                cv2.putText(
                    frame,
                    f"CH {current_key} - {CHANNELS[current_key]['name']}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 255, 0),
                    2,
                    cv2.LINE_AA
                )

            cv2.imshow(WINDOW_NAME, frame)

            key = cv2.waitKey(30) & 0xFF

            if key == ord("q"):
                print("[TV] Turning off...")
                break

            if key != 255:

                key_char = chr(key)

                if (
                    key_char in CHANNELS
                    and key_char != current_key
                ):

                    current_key = key_char

                    print(
                        f"[TV] Switching to "
                        f"{CHANNELS[current_key]['name']}..."
                    )

                    zapping_effect = 5

                    if cap is not None:
                        cap.release()
                        cap = None

                    if not show_loading_screen(
                        CHANNELS[current_key]["name"]
                    ):
                        break

                    cap = open_channel(current_key)

    except KeyboardInterrupt:

        print("\n[TV] Interrupted.")

    finally:

        if cap is not None:
            cap.release()

        cv2.destroyAllWindows()

        print("[TV] Shutdown complete.")


# ==========================================
# START
# ==========================================

if __name__ == "__main__":
    main()
