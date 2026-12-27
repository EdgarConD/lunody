"""Rewrites two models so that they take less time, with the same numbers they learned.

    pip install onnx onnxruntime
    python tools/faster.py beats chordmaker/models/beat_this_small.onnx chordmaker/models/beat_this_pieces.onnx
    python tools/faster.py ears MODELS_FOLDER/placer/model.int8.onnx chordmaker/models/placer_ears.onnx
    python tools/faster.py placer MODELS_FOLDER/placer/model.int8.onnx chordmaker/models/placer.onnx

- In both, attention compared every moment with all the others for all its heads at once: hundreds of megabytes that no processor
  keeps at hand. Here it goes in blocks that fit in its cache.
- The one for the beats also took each of its first steps for all the moments and bands of the piece at once, and most of its time
  went by waiting for the memory. Here it finishes some of them before it goes on to the next ones. That needs to know how long the
  piece is, so the original is still there for songs shorter than one piece. What they find is the same but for the rounding, in the
  sixth decimal.
- In the one that places the lyrics, the convolutions worked with whole numbers, and onnxruntime has no fast way to do that. Here
  they use the same weights as decimals, which also skips the rounding of what goes in.
- That model comes out in two: its ears, which hear 25 milliseconds at a time and need a lot of memory, can be given the sound in
  short pieces. The rest compares the whole piece.
- The new files only say what to do, and point to the weights inside the original ones.
"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
from onnx import helper, numpy_helper
from onnx.external_data_helper import set_external_data

FRAMES, BLOCK = 1500, 250  # what the beat model hears at once, and in each step of its attention
SOME = 100  # frames that go together through the steps that compare the bands of one moment
FRONT = ((32, 1), (16, 2), (8, 4))  # bands and heads of its first three blocks
HEADS = 16  # of the model that places the lyrics
EARS = "/model/feature_extractor/Transpose_output_0"  # what they give to the rest of the model
SMALL = 4096  # bytes: what is not worth looking for in the other file


def numbers(graph: onnx.GraphProto, name: str, value: list[int]) -> str:
    if name not in {i.name for i in graph.initializer}:
        graph.initializer.append(numpy_helper.from_array(np.array(value, np.int64), name))
    return name


def part(graph: onnx.GraphProto, steps: list, source: str, axis: int, start: int, end: int, name: str) -> str:
    edges = [numbers(graph, f"at_{n}", [n]) for n in (start, end)]
    steps.append(helper.make_node("Slice", [source, *edges, numbers(graph, f"axis_{axis}", [axis])], [name]))
    return name


def readers(graph: onnx.GraphProto) -> tuple[dict, dict]:
    """Which step makes each value, and which ones use it."""
    makes, uses = {o: n for n in graph.node for o in n.output}, {}
    for node in graph.node:
        for name in node.input:
            uses.setdefault(name, []).append(node)
    return makes, uses


def replace(graph: onnx.GraphProto, new: dict[int, list], gone: set[int]) -> None:
    """Puts the new steps in, in an order where each one finds what it needs."""
    left = [step for node in graph.node if id(node) not in gone for step in new.get(id(node), [node])]
    known, order = {""} | {i.name for i in graph.initializer} | {i.name for i in graph.input}, []
    while left:
        later = []
        for node in left:
            if known.issuperset(node.input):
                order.append(node)
                known.update(node.output)
            else:
                later.append(node)
        assert len(later) < len(left)
        left = later
    del graph.node[:]
    graph.node.extend(order)


def attention_in_blocks(graph: onnx.GraphProto, blocks) -> None:
    """`blocks` says, for the name of each softmax, along which axis to cut it, in how many pieces, and in how many blocks of frames."""
    makes, uses = readers(graph)
    new, gone = {}, set()
    for softmax in [n for n in graph.node if n.op_type == "Softmax"]:
        found = blocks(softmax.output[0])
        if not found:
            continue
        axis, pieces, rows = found
        product, last = makes[softmax.input[0]], uses[softmax.output[0]][0]
        (asks, keys), values, out = product.input, last.input[1], last.output[0]
        steps, done = [], []
        for i in range(pieces):
            here = f"{out}_{i}"
            q, k, v = (part(graph, steps, x, axis, i, i + 1, f"{here}_{t}") for t, x in (("q", asks), ("k", keys), ("v", values)))
            answers = []
            for row in range(rows):
                name = f"{here}_{row}"
                some = part(graph, steps, q, 2, row * BLOCK, (row + 1) * BLOCK, f"{name}_q") if rows > 1 else q
                steps += [helper.make_node("MatMul", [some, k], [f"{name}_fit"]), helper.make_node("Softmax", [f"{name}_fit"], [f"{name}_share"], axis=-1),
                          helper.make_node("MatMul", [f"{name}_share", v], [name])]
                answers.append(name)
            if rows > 1:
                steps.append(helper.make_node("Concat", answers, [f"{here}_all"], axis=2))
            done.append(f"{here}_all" if rows > 1 else answers[0])
        steps.append(helper.make_node("Concat", done, [out], axis=axis))
        new[id(last)] = steps
        gone |= {id(softmax), id(product)}
    replace(graph, new, gone)


def a_few_at_a_time(graph: onnx.GraphProto, start: str, end: str, size: int, each: int) -> None:
    """Takes the steps between two values for `each` of the `size` independent things in them, and then for the next ones."""
    makes, _ = readers(graph)
    known = {i.name: numpy_helper.to_array(i) for i in graph.initializer}
    known |= {n.output[0]: numpy_helper.to_array(n.attribute[0].t) for n in graph.node if n.op_type == "Constant"}
    between, left = set(), [end]
    while left:
        name = left.pop()
        if name and name != start and name not in known and id(makes[name]) not in between:
            between.add(id(makes[name]))
            left += makes[name].input
    inside = [node for node in graph.node if id(node) in between]
    shapes = {}
    for node in inside:
        if node.op_type in ("Reshape", "Expand"):
            shape = known[node.input[1]].tolist()
            assert shape[0] in (1, size) or node.op_type == "Reshape" and shape[0] % size == 0 and -1 not in shape
            shape[0] = 1 if node.op_type == "Expand" else -1
            shapes[id(node)] = numbers(graph, "shape_" + "_".join(str(n) if n > 0 else "all" for n in shape), shape)
    steps, done = [], []
    for at in range(0, size, each):
        here = {name: f"{name}_{at}" for node in inside for name in node.output}
        here[start] = part(graph, steps, start, 0, at, at + each, f"{start}_{at}")
        for node in inside:
            copy = onnx.NodeProto()
            copy.CopyFrom(node)
            copy.name = f"{node.name}_{at}"
            if id(node) in shapes:
                copy.input[1] = shapes[id(node)]
            for names in (copy.input, copy.output):
                names[:] = [here.get(name, name) for name in names]
            steps.append(copy)
        done.append(here[end])
    steps.append(helper.make_node("Concat", done, [end], axis=0))
    replace(graph, {id(makes[end]): steps}, between - {id(makes[end])})


def for_one_length(source: Path) -> onnx.ModelProto:
    """The model with everything that depends on the length of the piece already worked out."""
    model = onnx.load(source)
    for size, about in zip((1, FRAMES), model.graph.input[0].type.tensor_type.shape.dim):
        about.dim_value = size
    del model.graph.value_info[:]
    with tempfile.TemporaryDirectory() as folder:
        fixed = Path(folder) / "fixed.onnx"
        options = ort.SessionOptions()
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        options.optimized_model_filepath = str(fixed)
        ort.InferenceSession(model.SerializeToString(), options, providers=["CPUExecutionProvider"])
        model = onnx.load(fixed)
    del model.opset_import[1:]  # onnxruntime adds the ones it knows, and here they are not used
    assert not model.opset_import[0].domain and not any(node.domain for node in model.graph.node)
    return model


def once(graph: onnx.GraphProto) -> None:
    """Keeps one copy of the numbers that are repeated, and none of those that nobody uses."""
    used = {name for node in graph.node for name in node.input} | {o.name for o in graph.output}
    first, same, kept = {}, {}, []
    for tensor in graph.initializer:
        if tensor.name in used:
            value = numpy_helper.to_array(tensor)
            same[tensor.name] = first.setdefault((value.dtype.str, value.shape, value.tobytes()), tensor.name)
            if same[tensor.name] == tensor.name:
                kept.append(tensor)
    graph.ClearField("initializer")
    graph.initializer.extend(kept)
    for node in graph.node:
        node.input[:] = [same.get(name, name) for name in node.input]


def decimal_convolutions(graph: onnx.GraphProto) -> None:
    makes, uses = readers(graph)
    known = {i.name: i for i in graph.initializer}
    new, gone = {}, set()
    for conv in [n for n in graph.node if n.op_type == "ConvInteger"]:
        cast = uses[conv.output[0]][0]
        scaled = uses[cast.output[0]][0]
        scales = makes[next(name for name in scaled.input if name != cast.output[0])]
        scale = next(name for name in scales.input if name in known)
        rounded = makes[conv.input[0]]
        assert not numpy_helper.to_array(known[conv.input[3]]).any()
        about = {a.name: helper.get_attribute_value(a) for a in conv.attribute}
        new[id(conv)] = [helper.make_node("Cast", [conv.input[1]], [f"{conv.name}_decimal"], to=onnx.TensorProto.FLOAT),
                         helper.make_node("Mul", [f"{conv.name}_decimal", scale], [f"{conv.name}_weight"]),
                         helper.make_node("Conv", [rounded.input[0], f"{conv.name}_weight"], [scaled.output[0]], **about)]
        gone |= {id(cast), id(scaled), id(scales)}
        if all(id(node) in gone | {id(conv)} for name in rounded.output for node in uses.get(name, [])):
            gone.add(id(rounded))
    replace(graph, new, gone)


def only(graph: onnx.GraphProto, given: str, wanted: str) -> None:
    """Keeps the steps that lead from one value to another."""
    makes, _ = readers(graph)
    inside, needed, left = {i.name for i in graph.initializer}, set(), [wanted]
    while left:
        name = left.pop()
        if name and name != given and name not in needed | inside:
            needed.add(name)
            left += makes[name].input
    kept = [node for node in graph.node if needed.intersection(node.output)]
    used = {name for node in kept for name in node.input}
    weights = [i for i in graph.initializer if i.name in used]
    for field, values in (("node", kept), ("initializer", weights)):
        graph.ClearField(field)
        getattr(graph, field).extend(values)
    if given not in {i.name for i in graph.input}:
        graph.ClearField("input")
        graph.input.append(helper.make_tensor_value_info(given, onnx.TensorProto.FLOAT, [1, None, None]))
    if wanted not in {o.name for o in graph.output}:
        graph.ClearField("output")
        graph.output.append(helper.make_tensor_value_info(wanted, onnx.TensorProto.FLOAT, [1, None, None]))


def rename(graph: onnx.GraphProto, old: str, new: str) -> None:
    for value in (*graph.input, *graph.output):
        value.name = new if value.name == old else value.name
    for node in graph.node:
        for names in (node.input, node.output):
            names[:] = [new if name == old else name for name in names]


def point_to(graph: onnx.GraphProto, weights: Path) -> None:
    """Leaves the weights out, and says where they are in the other file."""
    data = weights.read_bytes()
    for tensor in graph.initializer:
        raw = numpy_helper.to_array(tensor).tobytes()
        if len(raw) < SMALL:
            continue
        at = data.find(raw)
        if at < 0:
            continue
        for field in ("float_data", "int32_data", "int64_data"):
            tensor.ClearField(field)
        tensor.raw_data = raw
        set_external_data(tensor, location=weights.name, offset=at, length=len(raw))
        tensor.ClearField("raw_data")
        tensor.data_location = onnx.TensorProto.EXTERNAL
    del graph.value_info[:]


def main(which: str, source: Path, target: Path) -> None:
    if which == "beats":
        model = for_one_length(source)
        for i, (bands, _) in enumerate(FRONT):
            here = f"/model/frontend/blocks/blocks.{i}/partial"
            a_few_at_a_time(model.graph, f"{here}/Reshape_output_0", f"{here}/Add_1_output_0", FRAMES, SOME)
            a_few_at_a_time(model.graph, f"{here}/Reshape_2_output_0", f"{here}/Add_3_output_0", bands, 1)
        heads = {f"blocks.{i}/partial": count for i, (_, count) in enumerate(FRONT)}

        def blocks(name: str):
            return None if "attnF" in name else (1, next((count for block, count in heads.items() if block in name), 4), FRAMES // BLOCK)

        attention_in_blocks(model.graph, blocks)
        once(model.graph)
    else:
        model = onnx.load(source)
        decimal_convolutions(model.graph)
        if which == "ears":
            only(model.graph, "x", EARS)
        else:
            attention_in_blocks(model.graph, lambda name: (1, HEADS, 1))
            only(model.graph, EARS, "logits")
        rename(model.graph, EARS, "heard")
    point_to(model.graph, source)
    target.write_bytes(model.SerializeToString())


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
