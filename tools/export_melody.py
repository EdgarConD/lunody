"""Prepare the two models that listen to the voice.

Only needed to regenerate chordmaker/models/fcpe.onnx and chordmaker/models/spleeter_*.onnx:
    pip install torch torchaudio torchfcpe onnx onnxscript
    python tools/export_melody.py path/to/sherpa-onnx-spleeter-2stems

The Spleeter files are vocals.fp16.onnx and accompaniment.fp16.onnx from
https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems, copied as they are.
"""
import shutil
import sys
from pathlib import Path

import numpy as np
import onnx
import onnxruntime
import torch
from torchfcpe import spawn_bundled_infer_model

models = Path(__file__).resolve().parent.parent / "chordmaker" / "models"
for part in ("vocals", "accompaniment"):
    shutil.copyfile(Path(sys.argv[1]) / f"{part}.fp16.onnx", models / f"spleeter_{part}.onnx")

fcpe = spawn_bundled_infer_model("cpu").model.eval()  # log-mel frames in, how likely each of 360 pitches is out
sample = torch.randn(1, 300, 128)
torch.onnx.export(fcpe, (sample,), str(models / "fcpe.onnx"), input_names=["mel"], output_names=["pitch"], dynamo=False,
                  opset_version=17, dynamic_axes={"mel": {1: "frames"}, "pitch": {1: "frames"}})

# Half-precision weights take half the space, and the voice comes out the same.
graph = onnx.load(models / "fcpe.onnx")
for weight in list(graph.graph.initializer):
    values = onnx.numpy_helper.to_array(weight)
    if values.dtype == np.float32 and values.size > 1000:
        small = onnx.numpy_helper.from_array(values.astype(np.float16), weight.name + "_half")
        graph.graph.initializer.remove(weight)
        graph.graph.initializer.append(small)
        graph.graph.node.insert(0, onnx.helper.make_node("Cast", [small.name], [weight.name], to=onnx.TensorProto.FLOAT))
onnx.save(graph, models / "fcpe.onnx")

other = torch.randn(1, 777, 128)
got = onnxruntime.InferenceSession(str(models / "fcpe.onnx")).run(None, {"mel": other.numpy()})[0]
print("max difference vs PyTorch:", np.abs(got - fcpe(other).detach().numpy()).max())
