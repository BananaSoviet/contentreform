# -*- coding: utf-8 -*-
"""Cold walk of a Pokopia container (read-only) -> one JSON with every figure.

Usage: python probe_container.py <IDX> <BIN> <out.json>

Independent of pokopia.container.ktgl: reads the index, walks every entry and
every block, counts alignment, padding, empty-entry forms, compressor headers
and test-vector candidates. Never writes near the input files.
"""
import hashlib
import json
import os
import struct
import sys
import zlib
from collections import Counter

ENTRY_ALIGN = 256
BLOCK_ALIGN = 128


def align(n, a):
    return (n + a - 1) // a * a


def main(idx_path, bin_path, out_path):
    idx = open(idx_path, "rb").read()
    bin_data = open(bin_path, "rb").read()
    out = {
        "idx_size": len(idx), "bin_size": len(bin_data),
        "idx_md5": hashlib.md5(idx).hexdigest(),
        "bin_md5": hashlib.md5(bin_data).hexdigest(),
        "idx_sha256": hashlib.sha256(idx).hexdigest(),
        "bin_sha256": hashlib.sha256(bin_data).hexdigest(),
    }
    assert len(idx) % 32 == 0, "IDX size not a multiple of 32"
    n = len(idx) // 32
    out["entries"] = n
    recs = [struct.unpack_from("<qqqq", idx, i * 32) for i in range(n)]

    flags = Counter(r[3] for r in recs)
    out["flags"] = dict(flags)
    offs = [r[0] for r in recs]
    raws = [r[1] for r in recs]
    packs = [r[2] for r in recs]

    out["offset_min"], out["offset_max"] = min(offs), max(offs)
    out["raw_size_max"] = max(raws)
    out["packed_size_max"] = max(packs)
    out["raw_size_min"] = min(raws)
    out["packed_size_min"] = min(packs)
    out["neg_fields"] = sum(1 for r in recs for v in r if v < 0)
    out["offsets_ascending_violations"] = sum(1 for i in range(1, n) if offs[i] < offs[i - 1])
    out["distinct_offsets"] = len(set(offs))
    out["offsets_not_256_aligned"] = sum(1 for o in offs if o % ENTRY_ALIGN)
    out["first_offset"] = offs[0]
    last_nonempty = max(i for i in range(n) if packs[i] > 0)
    out["last_nonempty_index"] = last_nonempty
    out["last_nonempty_end"] = offs[last_nonempty] + packs[last_nonempty]
    out["last_record"] = list(recs[-1])
    out["last_record_prev"] = list(recs[-2])
    out["sum_raw"] = sum(raws)
    out["sum_packed"] = sum(packs)
    out["sum_padding"] = len(bin_data) - sum(packs)
    out["records_above_bin"] = sum(1 for i in range(n) if offs[i] + packs[i] > len(bin_data))

    # overlaps / gaps
    overlap = 0
    gaps_zero = 0
    gaps_nonzero = []
    gap_sizes = Counter()
    nonzero_pad_gaps = 0
    for i in range(n - 1):
        end = offs[i] + packs[i]
        gap = offs[i + 1] - end
        if gap < 0:
            overlap += 1
        elif gap == 0:
            gaps_zero += 1
        else:
            gaps_nonzero.append(gap)
            gap_sizes[gap] += 1
            if any(bin_data[end:offs[i + 1]]):
                nonzero_pad_gaps += 1
    out["overlaps"] = overlap
    out["gaps_zero_records"] = gaps_zero
    out["gaps_nonzero_records"] = len(gaps_nonzero)
    out["gap_min"] = min(gaps_nonzero) if gaps_nonzero else None
    out["gap_max"] = max(gaps_nonzero) if gaps_nonzero else None
    out["gap_distinct_sizes"] = len(gap_sizes)
    out["gap_nonzero_padding"] = nonzero_pad_gaps
    out["gap_size_hist"] = dict(sorted(gap_sizes.items()))

    # alignment trial over all records: offset[i+1] == align(offset[i]+packed, A)?
    align_trials = {}
    for a in (64, 128, 256, 512, 1024):
        bad = 0
        for i in range(n - 1):
            if offs[i + 1] != align(offs[i] + packs[i], a):
                bad += 1
        align_trials[a] = bad
    out["align_trials"] = align_trials

    # tail padding after the last non-zero record
    out["tail_after_last_nonempty"] = len(bin_data) - (offs[last_nonempty] + packs[last_nonempty])
    out["tail_all_zero"] = not any(bin_data[offs[last_nonempty] + packs[last_nonempty]:])

    # ---------- per-entry walk ----------
    raw_entries = dict(count=0, zero=0, eq=0, nonzero=0, total_payload=0,
                       min_payload=None, max_payload=None, max_index=None, min_index=None)
    comp_entries = dict(count=0, nonzero=0, zero=0, header_raw_mismatch=0, nblocks_mismatch=0,
                        walk_end_mismatch=0, nblocks0=0, nblocks1=0, nblocks_gt1=0)
    blocks = Counter()
    blocks_comp = 0
    blocks_raw = 0
    blocks_both = 0
    blocks_neither = 0
    raw_slot_sizes = Counter()
    comp_prefix_is_slotminus4 = 0
    comp_slot_also_equals_want = 0
    raw_slot_valid_looking_prefix = 0
    raw_slot_byte4_78 = 0
    block_align_trials = {a: 0 for a in (32, 64, 128, 256, 512, 1024)}
    block_align_checked = 0
    block_gap_nonzero = 0
    block_gap_nonzero_entries = 0
    block_size_hist = {}
    zlib_header_hist = Counter()
    zlib_fcheck_bad = 0
    zlib_stream_count = 0
    empty_forms = Counter()
    form3_records = []
    zero_payload_records = []
    # candidates for test vectors
    cand = {"raw_large": [], "comp_single": [], "comp_multi": [],
            "header_only": [], "big_block": [], "last_raw_block": [],
            "even_blocksize": [], "largest_payload": [], "raw_small": []}
    payload_sha = {"global_stream": None}
    h_global = hashlib.sha256()
    h_concat = hashlib.sha256()
    decoded = 0
    problems = 0

    for i, (off, raw, pack, flag) in enumerate(recs):
        if flag == 0:
            raw_entries["count"] += 1
            if raw == 0:
                raw_entries["zero"] += 1
            else:
                raw_entries["nonzero"] += 1
                if raw_entries["min_payload"] is None or raw < raw_entries["min_payload"]:
                    raw_entries["min_payload"] = raw
                    raw_entries["min_index"] = i
                if raw_entries["max_payload"] is None or raw > raw_entries["max_payload"]:
                    raw_entries["max_payload"] = raw
                    raw_entries["max_index"] = i
                cand["raw_large"].append((raw, i))
                if raw <= 4096:
                    cand["raw_small"].append((raw, i))
            if raw == pack:
                raw_entries["eq"] += 1
            raw_entries["total_payload"] += raw
            if raw == 0:
                empty_forms["form1_flag0_noslot" if pack == 0 else "other_zero_raw_flag0"] += 1
            if pack == 0:
                zero_payload_records.append(i)
        elif flag == 1:
            comp_entries["count"] += 1
            if raw == 0:
                comp_entries["zero"] += 1
            else:
                comp_entries["nonzero"] += 1
            if pack == 0:
                zero_payload_records.append(i)
                empty_forms["form2_flag1_noslot"] += 1
            else:
                base = off
                bs, nb, hraw = struct.unpack_from("<III", bin_data, base)
                if hraw != raw:
                    comp_entries["header_raw_mismatch"] += 1
                expect_nb = -(-raw // bs) if bs else None
                if nb != expect_nb:
                    comp_entries["nblocks_mismatch"] += 1
                if nb == 0:
                    comp_entries["nblocks0"] += 1
                    empty_forms["form3_header_nblocks0"] += 1
                    form3_records.append({
                        "index": i, "offset": off, "packed": pack, "blockSize": bs,
                        "header": [bs, nb, hraw],
                        "slot_sha256": hashlib.sha256(bin_data[off:off + pack]).hexdigest(),
                    })
                    if pack != 128 or any(bin_data[off + 12:off + pack]):
                        problems += 1
                elif nb == 1:
                    comp_entries["nblocks1"] += 1
                else:
                    comp_entries["nblocks_gt1"] += 1
                table = struct.unpack_from("<%dI" % nb, bin_data, off + 12)
                pos = align(12 + nb * 4, BLOCK_ALIGN)
                posttable_gap = bin_data[off + 12 + nb * 4: off + pos]
                if nb and any(posttable_gap):
                    block_gap_nonzero_entries += 1
                hloc = hashlib.sha256()
                entry_payloads = []
                kinds = []
                for b in range(nb):
                    slot = table[b]
                    want = min(bs, raw - b * bs)
                    chunk = bin_data[off + pos: off + pos + slot]
                    mcomp = False
                    mraw = False
                    data = None
                    if slot >= 4:
                        ln = struct.unpack_from("<I", chunk, 0)[0]
                        if len(chunk) > 4 and chunk[4] == 0x78:
                            pass
                        if ln == slot - 4 and len(chunk) > 4 and chunk[4] == 0x78:
                            dec = zlib.decompressobj()
                            try:
                                data = dec.decompress(chunk[4:]) + dec.flush()
                            except zlib.error:
                                data = None
                            if data is not None and dec.eof and len(data) == want:
                                mcomp = True
                    if slot == want:
                        mraw = True
                    if mcomp:
                        blocks_comp += 1
                        comp_prefix_is_slotminus4 += 1
                        zlib_stream_count += 1
                        zlib_header_hist[chunk[4:6].hex()] += 1
                        cmf, flg = chunk[4], chunk[5]
                        if (cmf * 256 + flg) % 31:
                            zlib_fcheck_bad += 1
                        if slot == want:
                            comp_slot_also_equals_want += 1
                        kinds.append("comp")
                    elif mraw:
                        blocks_raw += 1
                        raw_slot_sizes[slot] += 1
                        kinds.append("raw")
                        if slot >= 4:
                            ln = struct.unpack_from("<I", chunk, 0)[0]
                            if ln == slot - 4:
                                raw_slot_valid_looking_prefix += 1
                        if len(chunk) > 4 and chunk[4] == 0x78:
                            raw_slot_byte4_78 += 1
                        data = chunk
                    if mcomp and mraw:
                        blocks_both += 1
                    if not mcomp and not mraw:
                        blocks_neither += 1
                        problems += 1
                    if data is None:
                        data = b""
                    entry_payloads.append(data)
                    hloc.update(b"")
                    pos = align(pos + slot, BLOCK_ALIGN)
                if pos != pack:
                    comp_entries["walk_end_mismatch"] += 1
                    problems += 1
                blob = b"".join(entry_payloads)
                if len(blob) != raw:
                    problems += 1
                h_concat.update(blob)
                h_global.update(("%d:%d:%s\n" % (i, len(blob), hashlib.sha256(blob).hexdigest())).encode())
                decoded += 1
                key = hex(bs)
                d = block_size_hist.setdefault(key, dict(entries=0, blocks=0,
                                                         min_payload=None, max_payload=None,
                                                         min_index=None, max_index=None))
                d["entries"] += 1
                d["blocks"] += nb
                if d["min_payload"] is None or raw < d["min_payload"]:
                    d["min_payload"] = raw
                    d["min_index"] = i
                if d["max_payload"] is None or raw > d["max_payload"]:
                    d["max_payload"] = raw
                    d["max_index"] = i
                # block alignment trials, on this entry's own table
                for a in block_align_trials:
                    p2 = align(12 + nb * 4, a)
                    ok = True
                    for b in range(nb):
                        p2 = align(p2 + table[b], a)
                    if p2 != pack:
                        block_align_trials[a] += 1
                block_align_checked += 1
                # inter-block padding zero?
                pos2 = align(12 + nb * 4, BLOCK_ALIGN)
                badpad = False
                for b in range(nb):
                    nxt = align(pos2 + table[b], BLOCK_ALIGN)
                    if nxt - pos2 - table[b] > 0 and any(bin_data[off + pos2 + table[b]: off + nxt]):
                        badpad = True
                    pos2 = nxt
                if badpad:
                    block_gap_nonzero += 1
                # candidates
                if nb == 1 and kinds == ["comp"]:
                    cand["comp_single"].append((raw, i))
                if nb > 1:
                    cand["comp_multi"].append((raw, i))
                if kinds and kinds[-1] == "raw" and nb > 1:
                    cand["last_raw_block"].append((raw, i))
                if bs != 0x10000:
                    cand["big_block"].append((raw, i, hex(bs), nb))
                if nb >= 2:
                    cand["even_blocksize"].append((i, raw, bs, nb))
                if raw > 1000000:
                    cand["largest_payload"].append((raw, i))
    out["raw_entries"] = raw_entries
    out["comp_entries"] = comp_entries
    out["empty_forms"] = dict(empty_forms)
    out["form3_records"] = form3_records
    out["zero_payload_records_count"] = len(zero_payload_records)
    out["zero_payload_last_index"] = zero_payload_records[-3:] if zero_payload_records else []
    out["blocks_comp"] = blocks_comp
    out["blocks_raw"] = blocks_raw
    out["blocks_total"] = blocks_comp + blocks_raw
    out["blocks_both"] = blocks_both
    out["blocks_neither"] = blocks_neither
    out["raw_slot_sizes"] = {str(k): v for k, v in sorted(raw_slot_sizes.items())}
    out["comp_slot_also_equals_want"] = comp_slot_also_equals_want
    out["raw_slot_valid_looking_prefix"] = raw_slot_valid_looking_prefix
    out["raw_slot_byte4_78"] = raw_slot_byte4_78
    out["block_align_trials_mismatch"] = block_align_trials
    out["block_gap_nonzero"] = block_gap_nonzero
    out["block_gap_nonzero_entries"] = block_gap_nonzero_entries
    out["block_size_hist"] = block_size_hist
    out["zlib_headers"] = dict(zlib_header_hist)
    out["zlib_fcheck_bad"] = zlib_fcheck_bad
    out["payload_sha256_global_stream"] = h_global.hexdigest()
    out["payload_sha256_concat"] = h_concat.hexdigest()
    out["decoded_entries"] = decoded
    out["problems"] = problems

    # candidates: pick a few
    def top(lst, key=lambda x: x[0], rev=True, k=5):
        return sorted(lst, key=key, reverse=rev)[:k]

    out["cand"] = {
        "raw_large_top": top([(r, i) for r, i in cand["raw_large"]]),
        "comp_single_top": top(cand["comp_single"]),
        "comp_multi_top": top(cand["comp_multi"]),
        "last_raw_block_top": top(cand["last_raw_block"]),
        "big_block_smallest": sorted(cand["big_block"])[:8],
        "big_block_top": sorted(cand["big_block"], reverse=True)[:5],
        "header_only": form3_records,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print("entries %d raw %d comp %d blocks %d/%d problems %d"
          % (n, raw_entries["count"], comp_entries["count"], blocks_comp, blocks_raw, problems))
    print("wrote", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:4])
