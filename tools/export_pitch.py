"""Writes the weights of SwiftF0, which hears the note of whoever sings, as the page reads them (frontend/src/pitch.ts).

pip install onnx swift-f0==0.3.0
python tools/export_pitch.py
"""
from importlib.util import find_spec
from pathlib import Path

import numpy as np
import onnx
from onnx import numpy_helper

BINS = 128
model = onnx.load(Path(find_spec("swift_f0").origin).with_name("model.onnx"))
values = {tensor.name: numpy_helper.to_array(tensor) for tensor in model.graph.initializer}

# First which rows of the three spectra go to each of the 128 bins: the first and one past the last. Then how much of each of those rows. They follow the order of the inputs of the network.
ranges, shares = [], []
for node in model.graph.node:
    if node.op_type == "ScatterElements":
        places, amounts = values[node.input[1]], values[node.input[2]]
        for b in range(BINS):
            mine = places % BINS == b
            rows = places[mine] // BINS
            assert (np.diff(rows) == 1).all()
            ranges += [rows[0], rows[-1] + 1]
            shares.append(amounts[mine].astype("<f4"))
# Then the weights and the offsets of every convolution, in the order in which they are written in the model.
weights = [values[name].astype("<f4").ravel() for node in model.graph.node if node.op_type == "Conv" for name in node.input[1:]]
target = Path(__file__).parents[1] / "chordmaker/models/swiftf0.bin"
target.write_bytes(np.array(ranges, "<u2").tobytes() + np.concatenate(shares + weights).tobytes())
print(target, target.stat().st_size, [values[n.input[1]].shape for n in model.graph.node if n.op_type == "Conv"])
