"""
Anwwn — TouchDesigner side of the SD bridge.
Paste into a Text DAT and run from a Timer CHOP execute every ~3 seconds.

Or add to a Script DAT set to Execute on Frame with a frame counter check:
  if absTime.frame % 90 == 0:  # every 3 seconds at 30fps
      send_frame_to_sd()
"""

import socket
import struct
import io
import numpy as np

SD_HOST = "127.0.0.1"
SD_PORT = 7778
_sock   = None

def get_sock():
    global _sock
    if _sock is None:
        _sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    return _sock

def send_frame_to_sd():
    """
    Call this from a TD timer/execute DAT to send the current particle frame
    and active core to the SD bridge.
    """
    try:
        # Get current core from tracking
        classifier = op('/project2/tracking/pose_classifier')
        core_id = int(round(classifier['active_core'].eval())) if classifier.numChans > 0 else 0
        core_id = max(0, min(5, core_id))

        # Get particle output frame — downsample for UDP
        particle_top = op('/project2/interactive/out1')
        arr = particle_top.numpyArray(delayed=True)
        if arr is None:
            return

        # Convert to PIL, resize small for transfer
        arr_uint8 = (np.clip(arr[:,:,:3], 0, 1) * 255).astype(np.uint8)
        img = __import__('PIL').Image.fromarray(arr_uint8)
        img = img.resize((256, 256))

        # JPEG encode
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=70)
        jpeg_bytes = buf.getvalue()

        # Send: [core_id 4B][jpeg_len 4B][jpeg_data]
        packet = struct.pack("!I", core_id) + struct.pack("!I", len(jpeg_bytes)) + jpeg_bytes
        if len(packet) <= 65507:  # UDP max
            get_sock().sendto(packet, (SD_HOST, SD_PORT))

    except Exception as e:
        print(f"SD send error: {e}")
