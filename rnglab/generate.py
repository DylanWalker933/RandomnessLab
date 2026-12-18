"""Offline experiment sources. STS ports follow NIST STS 2.1.2 src/generators.c."""
from hashlib import sha256
from pathlib import Path
from secrets import token_bytes
from struct import pack, unpack
from uuid import uuid4

import numpy as np

from .i18n import INPUT_ERROR_TEXT

DATA = Path(__file__).resolve().parent / "data" / "nist"
SOURCES = {
    "system": ("系统随机源", "System randomness", "Source système"),
    "sha256": ("SHA-256 计数器", "SHA-256 counter", "Compteur SHA-256"),
    "nist_lcg": ("NIST STS · 线性同余 LCG", "NIST STS · LCG", "NIST STS · LCG"),
    "nist_sha1": ("NIST STS · SHA-1",) * 3,
}
SEEDS = {"sha256": "RandomnessLab", "nist_lcg": "23482349",
         "nist_sha1": "ec822a619d6ed5d9492218a7a4c5b15d57c61601"}
REFERENCES = {
    "data.pi": (1_004_882, "π"), "data.e": (1_004_882, "e"),
    "data.sqrt2": (1_004_883, "√2"), "data.sqrt3": (1_004_883, "√3"),
    "data.sha1": (1_000_000, "SHA-1"), "data.bad_rng": (12_582_912, "Bad RNG"),
}
for _name, (_, _label) in REFERENCES.items():
    SOURCES["reference:" + _name] = (f"{_label} · {_name}",) * 3


def generators():
    return [dict(kind=k, names=v, seed=SEEDS.get(k), reference=k.startswith("reference:"),
                 limit=REFERENCES[k[10:]][0] if k.startswith("reference:") else
                 100_000_000 if k in ("system", "sha256") else 20_000_000)
            for k, v in SOURCES.items()]


def _lcg(size, seed):
    # Equivalent integer recurrence, one output bit per update.
    state = int(seed)
    bits = bytearray(size * 8)
    for i in range(len(bits)):
        state = state * 950706376 % 2147483647
        bits[i] = state >> 30
    return np.packbits(np.frombuffer(bits, dtype=np.uint8)).tobytes()


def _sts_sha1(size, seed):
    # STS uses one *un-padded* compression of XKEY || 0^352, not hashlib.sha1.
    iv = (0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0)
    mask = 0xffffffff
    state = int(seed, 16)
    output = bytearray()
    while len(output) < size:
        words = list(unpack(">5I", state.to_bytes(20, "big"))) + [0] * 11
        a, b, c, d, e = iv
        for i in range(80):
            if i >= 16:
                x = words[i-3] ^ words[i-8] ^ words[i-14] ^ words[i-16]
                words.append(((x << 1) | (x >> 31)) & mask)
            if i < 20:
                f, k = (b & c) | (~b & d), 0x5a827999
            elif i < 40:
                f, k = b ^ c ^ d, 0x6ed9eba1
            elif i < 60:
                f, k = (b & c) | (b & d) | (c & d), 0x8f1bbcdc
            else:
                f, k = b ^ c ^ d, 0xca62c1d6
            value = ((a << 5) | (a >> 27)) + f + e + k + words[i]
            a, b, c, d, e = value & mask, a, ((b << 30) | (b >> 2)) & mask, c, d
        block = pack(">5I", *((v + h) & mask for v, h in zip((a, b, c, d, e), iv)))
        output.extend(block)
        state = (state + 1 + int.from_bytes(block, "big")) % (1 << 160)
    return bytes(output[:size])


def _reference(name, size):
    data = (DATA / name).read_bytes()
    if name not in ("data.sha1", "data.bad_rng"):
        data = b"".join(data.split())
        if len(data) != REFERENCES[name][0] or data.translate(None, b"01"):
            raise ValueError(INPUT_ERROR_TEXT["reference"][0])
        data = np.packbits(np.frombuffer(data, dtype=np.uint8) - 48).tobytes()
    elif len(data) * 8 != REFERENCES[name][0]:
        raise ValueError(INPUT_ERROR_TEXT["reference"][0])
    return data[:size]


def validate(kind, bits, seed):
    spec = next((s for s in generators() if s["kind"] == kind), None)
    if not spec or type(bits) is not int or not 1 <= bits <= spec["limit"]:
        raise ValueError(INPUT_ERROR_TEXT["gen_length"][0])
    if spec["seed"] is None:
        return None
    if not isinstance(seed, str) or not seed.isprintable() or not seed.strip() or len(seed) > 80:
        raise ValueError(INPUT_ERROR_TEXT["gen_seed"][0])
    if kind == "nist_lcg" and not (seed.isascii() and seed.isdecimal() and 1 <= int(seed) < 2147483647):
        raise ValueError(INPUT_ERROR_TEXT["lcg_seed"][0])
    if kind == "nist_sha1" and (len(seed) != 40 or set(seed.lower()) - set("0123456789abcdef")):
        raise ValueError(INPUT_ERROR_TEXT["sha1_seed"][0])
    return seed


def _batch_seed(kind, seed, index):
    if not index or seed is None:
        return seed
    if kind == "nist_lcg":
        return str((int(seed) - 1 + index) % 2147483646 + 1)
    if kind == "nist_sha1":
        return f"{(int(seed, 16) + index) % (1 << 160):040x}"
    return sha256(f"{seed}\0{index}".encode("utf8")).hexdigest()


def generate_batch(req, folder, progress):
    kind, bits, count = req['kind'], req['bits'], req['count']
    seed = validate(kind, bits, req.get("seed", SEEDS.get(kind)))
    if type(count) is not int or not 2 <= count <= 1000 or kind.startswith('reference:'):
        raise ValueError(INPUT_ERROR_TEXT["gen_count"][0])
    parent = Path(req['directory']) if req.get('directory') else folder
    directory = parent / f"{kind}-{bits}-{uuid4().hex[:8]}"
    directory.mkdir(parents=True)
    suffix = ".bits" if bits % 8 else ".bin"
    files = []
    try:
        for index in range(count):
            path = directory / f"{kind}-{bits}-{index + 1:04d}{suffix}"
            files.append(generate(dict(kind=kind, bits=bits, path=path,
                                       seed=_batch_seed(kind, seed, index)), directory))
            progress("genBusy", index + 1, count)
    except Exception:
        # Never touch pre-existing files in the user's chosen parent directory.
        for item in files:
            Path(item['path']).unlink(missing_ok=True)
        directory.rmdir()
        raise
    return files


def generate(req, folder):
    kind, bits = req["kind"], req["bits"]
    seed = validate(kind, bits, req.get("seed", SEEDS.get(kind)))
    size = (bits + 7) // 8
    if kind == "system":
        data = token_bytes(size)
    elif kind == "sha256":
        prefix = seed.encode("utf8")
        data = b"".join(sha256(prefix + i.to_bytes(8, "big")).digest()
                        for i in range((size + 31) // 32))[:size]
    elif kind == "nist_lcg":
        data = _lcg(size, seed)
    elif kind == "nist_sha1":
        data = _sts_sha1(size, seed)
    else:
        data = _reference(kind[10:], size)
    mode = "bits" if bits % 8 else "raw"
    suffix = ".bits" if mode == "bits" else ".bin"
    if mode == "bits":
        data = (np.unpackbits(np.frombuffer(data, dtype=np.uint8), count=bits) + 48).tobytes()
    if req.get("path"):
        path = Path(req["path"])
    else:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{kind.split(':')[-1]}-{bits}-{uuid4().hex[:8]}{suffix}"
    if path.suffix.lower() != suffix:
        raise ValueError(INPUT_ERROR_TEXT["gen_suffix"][0] + suffix)
    try:
        stream = path.open("xb")
    except FileExistsError as exc:
        raise ValueError(INPUT_ERROR_TEXT["gen_exists"][0]) from exc
    try:
        with stream:
            stream.write(data)
    except OSError:
        path.unlink(missing_ok=True)
        raise
    origin = dict(kind=kind, seed=seed, bits=bits, sha256=sha256(data).hexdigest())
    return dict(path=str(path.resolve()), name=path.name, size=len(data), format=mode,
                selected=True, group="", memo="", generated=origin)
