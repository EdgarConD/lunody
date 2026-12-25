"""Convert the official BTC large-vocabulary checkpoint to ONNX.

Only needed to regenerate chordmaker/models/btc_large.onnx:
    git clone https://github.com/jayg996/BTC-ISMIR19
    pip install torch onnx onnxscript pyyaml
    python tools/export_btc.py path/to/BTC-ISMIR19
"""
import sys
from pathlib import Path

import numpy as np
import torch
import yaml

np.float = float  # BTC predates NumPy 1.24, which removed this alias

repo = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(repo))
from btc_model import BTC_model  # noqa: E402
from utils.hparams import HParams  # noqa: E402

out = Path(__file__).resolve().parent.parent / "chordmaker" / "models" / "btc_large.onnx"
config = HParams(**yaml.safe_load((repo / "run_config.yaml").read_text()))
config.model["num_chords"] = 170
checkpoint = torch.load(repo / "test" / "btc_model_large_voca.pt", map_location="cpu", weights_only=False)
btc = BTC_model(config=config.model)
btc.load_state_dict(checkpoint["model"])
btc.eval()


class Exportable(torch.nn.Module):
    """Raw log-CQT frames in, chord log-probabilities out."""

    def __init__(self):
        super().__init__()
        self.btc = btc
        self.register_buffer("mean", torch.tensor(float(checkpoint["mean"])))
        self.register_buffer("std", torch.tensor(float(checkpoint["std"])))

    def forward(self, log_cqt):
        hidden, _ = self.btc.self_attn_layers((log_cqt - self.mean) / self.std)
        return torch.log_softmax(self.btc.output_layer.output_projection(hidden), -1)


model = Exportable().eval()
sample = torch.randn(1, 108, 144)
torch.onnx.export(model, (sample,), str(out), input_names=["log_cqt"], output_names=["log_probs"], dynamo=False,
                  opset_version=17)

import onnxruntime  # noqa: E402

got = onnxruntime.InferenceSession(str(out)).run(None, {"log_cqt": sample.numpy()})[0]
print("max difference vs PyTorch:", np.abs(got - model(sample).detach().numpy()).max())
