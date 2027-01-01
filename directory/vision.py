from functools import lru_cache
from io import BytesIO
from hashlib import sha256

import numpy as np
from PIL import Image, ImageOps
from django.conf import settings
from setup_vision import MODEL, DIGEST

ROOMS = ['Living room','Bedroom','Kitchen','Dining room','Bathroom','Office','Exterior','Other']
EXAMPLES = [0,0,0,0,5,6,0,2,1,6,1,1,0]


@lru_cache(maxsize=1)
def engine():
    if not MODEL.exists():
        return None
    import onnxruntime as ort
    weights = MODEL.read_bytes()
    if sha256(weights).hexdigest() != DIGEST:
        raise ValueError('Invalid model checksum')
    config = ort.SessionOptions()
    config.intra_op_num_threads = 2
    return ort.InferenceSession(weights, config, providers=['CPUExecutionProvider'])


def unit(v):
    return v / max(float(np.linalg.norm(v)), 0.000001)


def vector(data):
    with Image.open(BytesIO(data)) as image:
        rgb = ImageOps.fit(image.convert('RGB'),(224,224))
    grid = np.asarray(rgb.resize((6,6)),dtype=np.float32) / 255
    layout = unit((grid-0.5).flatten())
    session = engine()
    if session is None:
        return layout
    tensor = (np.asarray(rgb,dtype=np.float32)/255-[.485,.456,.406])/[.229,.224,.225]
    inputs = {session.get_inputs()[0].name:tensor.transpose(2,0,1)[None].astype(np.float32)}
    scores = session.run(None,inputs)[0].flatten()
    return unit(np.concatenate([unit(scores-scores.mean()),0.45*layout]))


@lru_cache(maxsize=1)
def examples():
    return np.stack([vector((settings.BASE_DIR/'static'/f'{i}.jpg').read_bytes())
                     for i in range(len(EXAMPLES))])


def describe(data):
    v = vector(data)
    closest = int(np.argmax(examples() @ v))
    return ROOMS[EXAMPLES[closest]], v.tobytes()


def features(photo):
    raw = bytes(photo.features)
    expected = 1108 if engine() else 108
    if len(raw) != expected * 4:
        return vector(bytes(photo.jpeg))
    return np.frombuffer(raw,dtype=np.float32)
