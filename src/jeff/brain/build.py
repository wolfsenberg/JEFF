"""Extract the mushroom-body circuit from FlyWire v783. Needs the optional `brain` extra (pyarrow)."""

from __future__ import annotations

import csv
import gzip
import json
from collections import Counter
from pathlib import Path

from .sources import SOURCES, verify

PN_CLASS = "ALPN"
KC_CLASS = "Kenyon_Cell"
MBON_CLASS = "MBON"
DAN_CLASS = "DAN"


def build(raw_dir: Path, out_file: Path, log=print) -> dict:
    status = verify(raw_dir)
    bad = {k: v for k, v in status.items() if v != "ok"}
    if bad:
        raise RuntimeError(f"source data not ready: {bad}. Run: jeff brain download")
    try:
        import pyarrow.compute as pc
        import pyarrow.parquet as pq
    except ImportError as e:  # pragma: no cover - depends on environment
        raise RuntimeError("building the circuit needs pyarrow: install jeff with the 'brain' extra") from e

    log("  reading cell types…")
    meta: dict[int, dict[str, str]] = {}
    with (raw_dir / SOURCES[0].filename).open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["cell_class"] in (PN_CLASS, KC_CLASS, MBON_CLASS, DAN_CLASS) or r["cell_type"] == "APL":
                meta[int(r["root_id"])] = {
                    "class": "APL" if r["cell_type"] == "APL" else r["cell_class"],
                    "type": r["cell_type"],
                    "sub": r["cell_sub_class"],
                    "side": r["side"],
                    "nt": r["top_nt"],
                }
    ids_by_class: dict[str, set[int]] = {}
    for rid, m in meta.items():
        ids_by_class.setdefault(m["class"], set()).add(rid)

    log("  reading 15M connections…")
    table = pq.read_table(raw_dir / SOURCES[1].filename,
                          columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity", "Excitatory"])
    total_edges = table.num_rows
    mb_ids = list(meta)
    import pyarrow as pa
    mask = pc.and_(pc.is_in(table["Presynaptic_ID"], pa.array(mb_ids, pa.int64())),
                   pc.is_in(table["Postsynaptic_ID"], pa.array(mb_ids, pa.int64())))
    sub = table.filter(mask).to_pylist()

    def edges(pre_cls: str, post_cls: str) -> list[tuple[int, int, int]]:
        pre, post = ids_by_class.get(pre_cls, set()), ids_by_class.get(post_cls, set())
        return [(e["Presynaptic_ID"], e["Postsynaptic_ID"], e["Connectivity"])
                for e in sub if e["Presynaptic_ID"] in pre and e["Postsynaptic_ID"] in post]

    pn_kc = edges(PN_CLASS, KC_CLASS)
    kc_mbon = edges(KC_CLASS, MBON_CLASS)
    dan_kc = edges(DAN_CLASS, KC_CLASS)
    apl_kc = edges("APL", KC_CLASS)
    kc_apl = edges(KC_CLASS, "APL")

    pns = sorted({p for p, _, _ in pn_kc})
    kcs = sorted(ids_by_class[KC_CLASS])
    mbons = sorted(ids_by_class.get(MBON_CLASS, set()))
    pn_i = {r: i for i, r in enumerate(pns)}
    kc_i = {r: i for i, r in enumerate(kcs)}
    mb_i = {r: i for i, r in enumerate(mbons)}

    kc_in = Counter(k for _, k, _ in pn_kc)
    circuit = {
        "format": "jeff-mushroom-body/1",
        "sources": [{"name": s.name, "version": s.version, "sha256": s.sha256, "url": s.url, "note": s.license_note}
                    for s in SOURCES],
        "counts": {
            "connectome_edges_total": total_edges,
            "pn_total_annotated": len(ids_by_class.get(PN_CLASS, ())),
            "pn_with_kc_output": len(pns),
            "kc": len(kcs),
            "kc_with_pn_input": len(kc_in),
            "mbon": len(mbons),
            "dan": len(ids_by_class.get(DAN_CLASS, ())),
            "apl": len(ids_by_class.get("APL", ())),
            "pn_kc_edges": len(pn_kc),
            "pn_kc_synapses": sum(w for _, _, w in pn_kc),
            "kc_mbon_edges": len(kc_mbon),
            "dan_kc_edges": len(dan_kc),
            "apl_kc_edges": len(apl_kc),
            "kc_apl_edges": len(kc_apl),
            "min_edge_synapses": min(w for _, _, w in pn_kc),
        },
        "pn": [{"id": str(r), "type": meta[r]["type"], "sub": meta[r]["sub"], "side": meta[r]["side"]} for r in pns],
        "kc": [{"id": str(r), "type": meta[r]["type"], "side": meta[r]["side"]} for r in kcs],
        "mbon": [{"id": str(r), "type": meta[r]["type"], "side": meta[r]["side"]} for r in mbons],
        "pn_kc": [[pn_i[p], kc_i[k], w] for p, k, w in pn_kc],
        "kc_mbon": [[kc_i[k], mb_i[m], w] for k, m, w in kc_mbon],
    }
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out_file, "wt", encoding="utf-8") as f:
        json.dump(circuit, f, separators=(",", ":"))
    return circuit["counts"]
