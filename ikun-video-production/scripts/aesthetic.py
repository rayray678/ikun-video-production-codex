"""Optional offline LAION L/14 scoring. Never install or download during a review."""
from importlib.util import find_spec
import json
import math
import os
from pathlib import Path
from statistics import mean
import subprocess
import sys

NIMA = "weights_mobilenet_aesthetic_0.07.hdf5"
HEAD = "sac+logos+ava1-l14-linearMSE.pth"


def folder():
    return Path(os.environ.get("IKUN_MODELS") or Path.home()/".cache/ikun")


def backends():
    models = []
    if all(find_spec(k) for k in ("torch", "clip", "PIL")) and all(
            (folder()/f).is_file() for f in (HEAD, "ViT-L-14.pt")):
        models.append("LAION")
    if (folder()/NIMA).is_file() and find_spec("tensorflow") and find_spec("PIL"):
        models.append("NIMA")
    return models


def notice():
    available = backends()
    if not available:
        return "仅客观数据，缺少本地美感权重或依赖"
    return " / ".join(available) + " 本地文件已发现，审片时验证推理"


def nima(paths):
    import tensorflow as tf
    import numpy as np
    keras = tf.keras
    base = keras.applications.MobileNet(include_top=False, weights=None,
                                         input_shape=(224,224,3), pooling="avg")
    ratings = keras.layers.Dense(10, activation="softmax")(base.output)
    model = keras.Model(base.input, ratings)
    model.load_weights(str(folder()/NIMA))
    images = [keras.utils.img_to_array(keras.utils.load_img(p, target_size=(224,224)))
              for p in paths]
    probs = model(keras.applications.mobilenet.preprocess_input(np.stack(images)), training=False)
    return (probs.numpy() @ np.arange(1,11)).tolist()


def predict(paths):
    import torch
    import clip
    from PIL import Image
    model, prep = clip.load(str(folder()/"ViT-L-14.pt"), device="cpu")
    head = torch.load(folder()/HEAD, map_location="cpu", weights_only=True)
    with torch.inference_mode():
        images = []
        for path in paths:
            with Image.open(path) as im:
                images.append(prep(im))
        x = torch.nn.functional.normalize(model.eval().encode_image(torch.stack(images)).float())
        # Inference for the linearMSE head. Dropout is inactive at inference.
        for layer in (0, 2, 4, 6, 7):
            prefix = f"layers.{layer}."
            x = torch.nn.functional.linear(x, head[prefix+"weight"], head[prefix+"bias"])
        return x.flatten().tolist()


def score(paths):
    errors = []
    try:
        available = backends()
    except Exception as exc:
        return {"status": "仅客观数据，模型检查失败 " + type(exc).__name__}
    for name in available:
        try:
            result = subprocess.run([sys.executable, "-B", __file__, name, *paths],
                                    capture_output=True, check=True, timeout=60)
            values = json.loads(result.stdout)
            if len(values) != len(paths) or len(values) < 2 or not all(map(math.isfinite, values)):
                raise ValueError("invalid scores")
            return dict(status=name, mean=round(mean(values), 3), peak=round(max(values), 3),
                        warnings=errors)
        except Exception as exc:
            errors.append(name + " " + type(exc).__name__)
    return {"status": "仅客观数据，" + (" / ".join(errors) or "缺少本地美感权重或依赖")}


if __name__ == "__main__":
    fn = predict if sys.argv[1] == "LAION" else nima
    print(json.dumps(fn(sys.argv[2:]), allow_nan=False))
