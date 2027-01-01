"""Install the pinned ONNX Model Zoo SqueezeNet 1.1 weights locally."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

URL = 'https://media.githubusercontent.com/media/onnx/models/main/validated/vision/classification/squeezenet/model/squeezenet1.1-7.onnx'
DIGEST = '1eeff551a67ae8d565ca33b572fc4b66e3ef357b0eb2863bb9ff47a918cc4088'
MODEL = Path(__file__).resolve().parent / 'squeezenet.onnx'

if __name__ == '__main__':
    with urlopen(URL,timeout=90) as response:
        data = response.read(5000000)
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError('Unexpected weight file')
    MODEL.write_bytes(data)
