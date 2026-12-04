"""Original host-only single-member USTAR/LZ4 transport candidate, not a flasher.

Uses existing liblz4 1.9.4's public API and the measured stock frame parameters.
No mounts, sparse/DONT_CARE ranges, arbitrary member names or handset access.
"""
import ctypes as C
import ctypes.util
import hashlib
import re
import struct
import tarfile

CHUNK = 1 << 20
MAX_ROOT = 32 << 30
MAX_MEMBER = (1 << 33)-1


def need(condition, reason="root_archive_refused"):
    if not condition:
        raise ValueError(reason)


class Frame(C.Structure):
    _fields_ = [("block", C.c_int), ("independent", C.c_int),
                ("checksum", C.c_int), ("kind", C.c_int), ("size", C.c_ulonglong),
                ("dictionary", C.c_uint), ("block_checksum", C.c_int)]


class Preferences(C.Structure):
    _fields_ = [("frame", Frame), ("level", C.c_int), ("flush", C.c_uint),
                ("decode_speed", C.c_uint), ("reserved", C.c_uint * 3)]


class Codec:
    def __init__(self):
        need(C.sizeof(Frame) == 32 and C.sizeof(Preferences) == 56)
        name = ctypes.util.find_library("lz4")
        need(name is not None, "existing_lz4_unavailable")
        self.lib = C.CDLL(name)
        bindings = {
            "LZ4F_isError": ([C.c_size_t], C.c_uint),
            "LZ4_versionString": ([], C.c_char_p),
            "LZ4F_createCompressionContext": ([C.POINTER(C.c_void_p), C.c_uint], C.c_size_t),
            "LZ4F_freeCompressionContext": ([C.c_void_p], C.c_size_t),
            "LZ4F_compressBound": ([C.c_size_t, C.POINTER(Preferences)], C.c_size_t),
            "LZ4F_compressBegin": ([C.c_void_p, C.c_void_p, C.c_size_t,
                                   C.POINTER(Preferences)], C.c_size_t),
            "LZ4F_compressUpdate": ([C.c_void_p, C.c_void_p, C.c_size_t,
                                    C.c_void_p, C.c_size_t, C.c_void_p], C.c_size_t),
            "LZ4F_compressEnd": ([C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p], C.c_size_t),
            "LZ4F_createDecompressionContext": ([C.POINTER(C.c_void_p), C.c_uint], C.c_size_t),
            "LZ4F_freeDecompressionContext": ([C.c_void_p], C.c_size_t),
            "LZ4F_decompress": ([C.c_void_p, C.c_void_p, C.POINTER(C.c_size_t),
                                C.c_void_p, C.POINTER(C.c_size_t), C.c_void_p], C.c_size_t)}
        for symbol, (arguments, result) in bindings.items():
            function = getattr(self.lib, symbol)
            function.argtypes, function.restype = arguments, result
        need(self.lib.LZ4_versionString() == b"1.9.4", "existing_lz4_version_refused")

    def check(self, result):
        need(not self.lib.LZ4F_isError(result), "lz4_codec_refused")
        return result

    def encode(self, source, size, hasher=None):
        prefs = Preferences()
        prefs.frame = Frame(6, 1, 1, 0, size, 0, 0)
        prefs.level, prefs.flush = 9, 1
        bound = self.check(self.lib.LZ4F_compressBound(CHUNK, C.byref(prefs)))
        need(19 <= bound <= 2 * CHUNK + 64)
        output, context = C.create_string_buffer(bound), C.c_void_p()
        self.check(self.lib.LZ4F_createCompressionContext(C.byref(context), 100))
        try:
            written = self.check(self.lib.LZ4F_compressBegin(context, output, bound, C.byref(prefs)))
            yield output.raw[:written]
            remaining = size
            while remaining:
                take = min(CHUNK, remaining)
                data = source.read(take)
                need(type(data) is bytes and len(data) == take, "root_source_short_read")
                if hasher is not None:
                    hasher.update(data)
                written = self.check(self.lib.LZ4F_compressUpdate(
                    context, output, bound, data, len(data), None))
                yield output.raw[:written]
                remaining -= take
            need(source.read(1) == b"", "root_source_extra_bytes")
            written = self.check(self.lib.LZ4F_compressEnd(context, output, bound, None))
            yield output.raw[:written]
        finally:
            self.lib.LZ4F_freeCompressionContext(context)

    def decode(self, source, compressed_bytes):
        output, context = C.create_string_buffer(CHUNK), C.c_void_p()
        self.check(self.lib.LZ4F_createDecompressionContext(C.byref(context), 100))
        remaining, hint = compressed_bytes, 1
        try:
            while remaining:
                take = min(CHUNK, remaining)
                data = source.read(take)
                need(type(data) is bytes and len(data) == take, "root_archive_short_read")
                remaining -= take
                at = 0
                while at < len(data):
                    available, produced = C.c_size_t(len(data)-at), C.c_size_t(CHUNK)
                    hint = self.check(self.lib.LZ4F_decompress(
                        context, output, C.byref(produced), data[at:], C.byref(available), None))
                    need(available.value <= len(data)-at and produced.value <= CHUNK)
                    need(available.value or produced.value, "lz4_no_progress")
                    at += available.value
                    yield output.raw[:produced.value]
                    if hint == 0:
                        need(at == len(data) and remaining == 0, "lz4_extra_frame_or_bytes")
            need(hint == 0, "lz4_truncated_frame")
        finally:
            self.lib.LZ4F_freeDecompressionContext(context)


def header(size):
    info = tarfile.TarInfo("userdata.img.lz4")
    info.size, info.mode = size, 0o644
    return info.tobuf(format=tarfile.USTAR_FORMAT)


def padding(size):
    end = 512 + size + (-size % 512) + 1024
    return end + (-end % 10240) - (512 + size)


def pack(source, size, expected_sha256, output, *, compressed_limit=MAX_MEMBER):
    need(type(size) is int and 0 < size <= MAX_ROOT)
    need(type(compressed_limit) is int and 0 < compressed_limit <= MAX_MEMBER)
    need(type(expected_sha256) is str and re.fullmatch("[0-9a-f]{64}", expected_sha256))
    need(output.tell() == 0, "nonempty_archive_output")
    digest, packed = hashlib.sha256(), 0
    need(output.write(b"\0" * 512) == 512, "archive_short_write")
    pieces = Codec().encode(source, size, digest)
    try:
        for data in pieces:
            need(len(data) <= compressed_limit-packed, "ustar_compressed_member_limit")
            need(output.write(data) == len(data), "archive_short_write")
            packed += len(data)
    finally:
        pieces.close()
    need(digest.hexdigest() == expected_sha256, "root_source_hash_mismatch")
    tail = b"\0" * padding(packed)
    need(output.write(tail) == len(tail), "archive_short_write")
    end = output.tell()
    output.seek(0)
    need(output.write(header(packed)) == 512, "archive_short_write")
    output.seek(end)
    return packed


def verify(source, expected_bytes, expected_sha256):
    source.seek(0, 2)
    archive_bytes = source.tell()
    source.seek(0)
    raw_header = source.read(512)
    try:
        info = tarfile.TarInfo.frombuf(raw_header, "ascii", "strict")
    except (tarfile.HeaderError, UnicodeError) as error:
        raise ValueError("ustar_header_refused") from error
    need(0 < info.size <= MAX_MEMBER and raw_header == header(info.size))
    need(archive_bytes == 512 + info.size + padding(info.size), "archive_length_refused")
    frame_header = source.read(15)
    need(frame_header[:6] == b"\x04\x22\x4d\x18\x6c\x60", "stock_frame_profile_refused")
    need(struct.unpack_from("<Q", frame_header, 6)[0] == expected_bytes)
    source.seek(512)
    digest, decoded = hashlib.sha256(), 0
    for data in Codec().decode(source, info.size):
        need(len(data) <= expected_bytes-decoded, "decoded_root_limit")
        digest.update(data)
        decoded += len(data)
    need(decoded == expected_bytes and digest.hexdigest() == expected_sha256,
         "decoded_root_identity_mismatch")
    need(source.read(padding(info.size)) == b"\0" * padding(info.size), "archive_padding_refused")
    need(source.read(1) == b"")
    return {"decoded_bytes": decoded, "decoded_sha256": digest.hexdigest()}
