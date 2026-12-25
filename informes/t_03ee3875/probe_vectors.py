# -*- coding: utf-8 -*-
"""Test-vector detail, naive-reader counters and stock-zlib recompress check.

Usage: python probe_vectors.py <IDX> <BIN> <out.json> [--indices 1,2,3] [--full]

Read-only on the container. Never prints payload bytes (digests only).
"""
import hashlib
import json
import struct
import sys
import zlib
from collections import Counter

BLOCK_ALIGN = 128


def align(n, a):
    return (n + a - 1) // a * a


def read_index(path):
    raw = open(path, "rb").read()
    return [struct.unpack_from("<qqqq", raw, i * 32) for i in range(len(raw) // 32)]


def decode_block(chunk, want):
    if len(chunk) > 4 and chunk[4] == 0x78:
        dec = zlib.decompressobj()
        try:
            data = dec.decompress(chunk[4:]) + dec.flush()
        except zlib.error:
            data = None
        if data is not None and dec.eof and len(data) == want:
            return data, "comp"
    if len(chunk) == want:
        return chunk, "raw"
    raise ValueError("undecodable block")


def unpack(recs, i, bin_data):
    off, raw, pack, flag = recs[i]
    if pack == 0:
        return b"", []
    if flag == 0:
        return bin_data[off:off + raw], []
    bs, nb, hraw = struct.unpack_from("<III", bin_data, off)
    table = struct.unpack_from("<%dI" % nb, bin_data, off + 12)
    pos = align(12 + nb * 4, BLOCK_ALIGN)
    parts, kinds = [], []
    for b in range(nb):
        slot = table[b]
        want = min(bs, raw - b * bs)
        chunk = bin_data[off + pos:off + pos + slot]
        data, kind = decode_block(chunk, want)
        parts.append(data)
        kinds.append(kind)
        pos = align(pos + slot, BLOCK_ALIGN)
    return b"".join(parts), list(zip(table, kinds))


def detail(recs, bin_data, i):
    off, raw, pack, flag = recs[i]
    out = {"index": i, "offset": off, "rawSize": raw, "packedSize": pack, "flag": flag}
    slot = bin_data[off:off + pack]
    out["slot_sha256"] = hashlib.sha256(slot).hexdigest()
    if flag == 1 and pack:
        bs, nb, hraw = struct.unpack_from("<III", bin_data, off)
        table = struct.unpack_from("<%dI" % nb, bin_data, off + 12)
        out.update(blockSize=bs, nBlocks=nb, header_rawSize=hraw,
                   slotSizes=list(table))
        blob, kinds = unpack(recs, i, bin_data)
        out["block_kinds"] = [k for _, k in kinds]
        out["first_block_at"] = align(12 + nb * 4, BLOCK_ALIGN)
        out["walk_end"] = None
        pos = align(12 + nb * 4, BLOCK_ALIGN)
        for s in table:
            pos = align(pos + s, BLOCK_ALIGN)
        out["walk_end"] = pos
    else:
        blob = bin_data[off:off + raw]
    out["payload_sha256"] = hashlib.sha256(blob).hexdigest()
    out["payload_len"] = len(blob)
    return out


def naive(recs, bin_data):
    """A reader that hard-codes blockSize 0x10000 and always reads [u32 len][zlib]."""
    bad_records = 0
    failed_checks = 0
    first = None
    bs_only = 0
    nb_only = 0
    zlib_only = 0
    for i, (off, raw, pack, flag) in enumerate(recs):
        if flag != 1 or pack == 0:
            continue
        failed = False
        bs, nb, hraw = struct.unpack_from("<III", bin_data, off)
        if bs != 0x10000:
            bs_only += 1
            failed = True
            failed_checks += 1
        exp_nb = -(-raw // 0x10000)
        if nb != exp_nb:
            nb_only += 1
            failed = True
            failed_checks += 1
        # walk with fixed blockSize and unconditional [len][zlib]
        pos = align(12 + nb * 4, BLOCK_ALIGN)
        for b in range(nb):
            slot = struct.unpack_from("<I", bin_data, off + 12 + 4 * b)[0]
            want = min(0x10000, raw - b * 0x10000)
            chunk = bin_data[off + pos:off + pos + slot]
            ok = False
            if len(chunk) > 4:
                dec = zlib.decompressobj()
                try:
                    data = dec.decompress(chunk[4:]) + dec.flush()
                    ok = dec.eof and len(data) == want
                except zlib.error:
                    ok = False
            if not ok:
                zlib_only += 1
                failed = True
                failed_checks += 1
                break
            pos = align(pos + slot, BLOCK_ALIGN)
        if failed:
            bad_records += 1
            if first is None:
                first = i
    return {"bad_records": bad_records, "failed_checks": failed_checks,
            "first_failing_record": first, "records_with_other_blockSize": bs_only,
            "records_with_wrong_nblocks_at_0x10000": nb_only,
            "records_failing_unconditional_zlib_parse": zlib_only}


def recompress_check(recs, bin_data, full=False, sample=200):
    """Recompress every compressed block with stock zlib level 9 and compare."""
    ids = [i for i, r in enumerate(recs) if r[3] == 1 and r[2] > 0]
    if not full:
        step = max(1, len(ids) // sample)
        ids = ids[::step][:sample]
    blocks = comp_ok = raw_blocks = 0
    sample_info = None
    for i in ids:
        off, raw, pack, flag = recs[i]
        bs, nb, hraw = struct.unpack_from("<III", bin_data, off)
        table = struct.unpack_from("<%dI" % nb, bin_data, off + 12)
        pos = align(12 + nb * 4, BLOCK_ALIGN)
        stored_size = 0
        rebuilt = bytearray(struct.pack("<III", bs, nb, raw))
        tb = bytearray(nb * 4)
        body = bytearray()
        body.extend(b"\x00" * (pos - 12 - nb * 4))
        for b in range(nb):
            slot = table[b]
            want = min(bs, raw - b * bs)
            chunk = bin_data[off + pos:off + pos + slot]
            stored_size += slot
            data, kind = decode_block(chunk, want)
            comp = zlib.compress(data, 9)
            if len(comp) + 4 >= len(data):
                slot_new = data
                raw_blocks += 1
            else:
                slot_new = struct.pack("<I", len(comp)) + comp
            blocks += 1
            if slot_new == chunk:
                comp_ok += 1
            struct.pack_into("<I", tb, b * 4, len(slot_new))
            body.extend(slot_new)
            nxt = align(pos + len(slot_new), BLOCK_ALIGN)
            body.extend(b"\x00" * (nxt - pos - len(slot_new)))
            pos = nxt
        new_slot = bytes(rebuilt + tb + body)
        if sample_info is None:
            sample_info = {"index": i, "stored_slot_len": pack, "rebuilt_slot_len": len(new_slot),
                           "slot_identical": new_slot == bin_data[off:off + pack]}
    return {"entries_checked": len(ids), "blocks": blocks, "blocks_reproduced": comp_ok,
            "raw_blocks": raw_blocks, "sample": sample_info}


def main():
    args = sys.argv[1:]
    idx, binp, outp = args[0], args[1], args[2]
    indices = []
    full = "--full" in args
    if "--indices" in args:
        indices = [int(x) for x in args[args.index("--indices") + 1].split(",")]
    recs = read_index(idx)
    bin_data = open(binp, "rb").read()
    out = {
        "naive": naive(recs, bin_data),
        "recompress_200": recompress_check(recs, bin_data, full=False, sample=200),
    }
    if full:
        out["recompress_all"] = recompress_check(recs, bin_data, full=True)
    out["vectors"] = [detail(recs, bin_data, i) for i in indices]
    with open(outp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
