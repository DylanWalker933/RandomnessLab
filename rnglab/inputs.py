"""Convert files into immutable, packed snapshots before sending work to subprocesses."""

from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

import numpy as np

from .bsi import disjointness
from .generate import validate
from .i18n import INPUT_ERROR_TEXT


FORMATS = ("auto", "raw", "bits", "hex")
WHITESPACE = b" \n\r\t\v\f"
CHUNK = 1024 * 1024


@dataclass(frozen=True)
class Sample:
    id: int
    packed_file: str
    file_id: int
    offset: int
    length: int


def file_format(path, mode):
    if mode != "auto":
        return mode
    suffix = Path(path).suffix.lower()
    if suffix in {".txt", ".bits", ".ascii", ".01"}:
        return "bits"
    if suffix in {".hex", ".hexdump"}:
        return "hex"
    return "raw"


def snapshot(path, target, mode):
    digest = sha256()
    remainder = b""
    length = 0
    first = True
    with open(path, "rb") as source, open(target, "wb") as output:
        while chunk := source.read(CHUNK):
            digest.update(chunk)
            if mode == "raw":
                output.write(chunk)
                length += 8 * len(chunk)
                continue
            if first:
                chunk = chunk.removeprefix(b"\xef\xbb\xbf")
                first = False
            data = remainder + chunk.translate(None, WHITESPACE)
            if mode == "bits":
                if data.translate(None, b"01"):
                    raise ValueError("01 文本只能包含 0、1 和空白字符")
                complete = len(data) // 8 * 8
                output.write(np.packbits(np.frombuffer(data[:complete], dtype=np.uint8) - 48))
                remainder = data[complete:]
                length += complete
            else:
                if data.translate(None, b"0123456789abcdefABCDEF"):
                    raise ValueError("十六进制文本只能包含 0–9、A–F 和空白字符")
                complete = len(data) // 2 * 2
                output.write(bytes.fromhex(data[:complete].decode("ascii")))
                remainder = data[complete:]
                length += complete * 4
        if remainder and mode == "bits":
            output.write(np.packbits(np.frombuffer(remainder, dtype=np.uint8) - 48))
            length += len(remainder)
        if remainder and mode == "hex":
            output.write(bytes.fromhex(remainder.decode("ascii") + "0"))
            length += 4
    if length == 0:
        raise ValueError("文件没有可检测的比特")
    return length, digest.hexdigest()


def prepare(files, directory, length, keep_tail, notify, *, t0=False, screen_only=False):
    sources, samples = [], []
    for file_id, item in enumerate(files, 1):
        filename, preferred_mode, *origin = item
        generated = origin[0] if origin else None
        notify(f"正在读取 {Path(filename).name}")
        mode = file_format(filename, preferred_mode)
        target = str(Path(directory) / f"{file_id}.bin")
        try:
            size, digest = snapshot(filename, target, mode)
            if generated is not None:
                if (generated.get("sha256") != digest or generated.get("bits") != size
                        or mode != ("bits" if size % 8 else "raw")):
                    raise ValueError(INPUT_ERROR_TEXT["changed"][0])
                kind = generated["kind"]
                seed = validate(kind, size, generated.get("seed"))
                generated = dict(kind=kind, bits=size, sha256=digest, seed=seed)
        except (OSError, ValueError) as error:
            raise ValueError(f"{Path(filename).name}：{error}") from error
        complete, tail = (0, 0) if screen_only else divmod(size, length)
        count = complete + int(bool(keep_tail and tail))
        sources.append({"id": file_id, "path": filename, "format": mode, "bits": size,
                        "sha256": digest, "samples": count, "dropped": 0 if keep_tail else tail})
        if generated:
            sources[-1]["generated"] = generated
        if t0:
            sources[-1]["t0"] = disjointness(target, size)
        if len(samples) + count > 100_000:
            raise ValueError("单次任务最多 100,000 个样本，请增大切分长度或分批运行")
        for index in range(count):
            offset = index * length
            samples.append(Sample(len(samples) + 1, target, file_id, offset, min(length, size - offset)))
    if not samples and not t0:
        raise ValueError("输入长度不足。可缩短切分长度或启用保留尾段。")
    return sources, samples


def load(sample):
    start = sample.offset // 8
    bit_shift = sample.offset % 8
    count = (sample.length + bit_shift + 7) // 8
    with open(sample.packed_file, "rb") as stream:
        stream.seek(start)
        data = stream.read(count)
    if len(data) != count:
        raise OSError("样本快照不完整")
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8))[bit_shift:bit_shift + sample.length]
    packed = np.packbits(bits) if bit_shift or sample.length % 8 else data
    metadata = asdict(sample)
    del metadata["packed_file"]
    metadata["sha256"] = sha256(packed).hexdigest()
    return bits, metadata
