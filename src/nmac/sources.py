"""Load source passages and build coding jobs (HANDOFF T5).

Layout, one folder per case:

    sources/<case_id>/names.txt          KIND: name lines, for masking
    sources/<case_id>/pre/*.md           passages about the situation before
    sources/<case_id>/outcome/*.md       passages about what happened

An attack split into sector rows (data/meta/<case_id>.json has attack_id):

    sources/<attack_id>/names.txt, pre/*.md     the shared situation, coded once
    sources/<case_id>/pre/*.md                  this sector's strength, width,
                                                objective (optional)
    sources/<case_id>/outcome/*.md              what happened in this sector

Each .md file starts with a line `source_id: <id>` (for example
`source_id: edmonds-1915-vol1-p170`); the rest is the passage text.
"""
from __future__ import annotations

from pathlib import Path

from .jobs import JobStore
from .masking import mask, read_names
from .schema import JobItem, Passage


def _read_passage(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    first, _, rest = text.partition("\n")
    key, sep, value = first.partition(":")
    if key.strip().lower() != "source_id" or not sep or not value.strip():
        raise ValueError(f"{path}: first line must be 'source_id: <id>'")
    return value.strip(), rest.strip()


def opaque_source(case_id: str, source_id: str) -> str:
    import hashlib
    return "src-" + hashlib.sha256(f"{case_id}:{source_id}".encode()).hexdigest()[:8]


def source_label(root: str | Path, case_id: str, opaque: str) -> str:
    """The real source id behind an opaque one (for reports and audits)."""
    for f in sorted((Path(root) / "sources" / case_id / "pre").glob("*.md")):
        sid, _ = _read_passage(f)
        if opaque_source(case_id, sid) == opaque:
            return sid
    return opaque


def load_passages(root: str | Path, case_id: str, tag: str,
                  extra_names: list[tuple[str, str]] = ()) -> tuple[Passage, ...]:
    case_dir = Path(root) / "sources" / case_id
    names = read_names(case_dir / "names.txt") + list(extra_names)
    out = []
    tokens: dict = {}                 # one token map for the whole item
    for f in sorted((case_dir / tag).glob("*.md")):
        source_id, text = _read_passage(f)
        if tag == "pre":
            # PL4: a source id like "boh-ii-p376" names the volume and page.
            # Masked passages carry an opaque id; source_label() maps it back.
            out.append(Passage(source_id=opaque_source(case_id, source_id), tag="pre",
                               masked=True, text=mask(text, names, tokens)))
        else:
            out.append(Passage(source_id=source_id, tag="outcome", masked=False,
                               text=text))
    return tuple(out)


def case_ids(root: str | Path) -> list[str]:
    d = Path(root) / "sources"
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.exists() else []


def read_prompt(root: str | Path, kind: str, version: str) -> str:
    p = Path(root) / "prompts" / kind / f"{version}.md"
    if not p.exists():
        raise FileNotFoundError(f"no prompt at {p}")
    return p.read_text(encoding="utf-8")


def sector_rows(root: str | Path) -> dict[str, str]:
    """case_id -> attack_id for every sector row (meta with an attack_id)."""
    import json
    d = Path(root) / "data" / "meta"
    out = {}
    for p in sorted(d.glob("*.json")) if d.exists() else []:
        a = json.loads(p.read_text(encoding="utf-8")).get("attack_id")
        if a:
            out[p.stem] = a
    return out


def build_jobs(root: str | Path, kind: str, prompt_version: str = "v1",
               batch: int = 10, cases: list[str] | None = None) -> dict:
    """Group items into jobs of `batch`. Which folders become items:

      code_pre      attack-level situation: unsplit cases, and attack folders
                    (sources/<attack_id>/) of split attacks. Coded once per
                    attack, so a coding error hits all its sectors alike.
      code_sector   the local fields (schema.LOCAL_FIELDS) of each sector row,
                    from sources/<case_id>/pre/. Masked with the attack's
                    names as well as the sector's.
      code_outcome  what happened, per case (per sector for split attacks).

    Folders without passages of the needed tag are skipped and reported."""
    if kind not in ("code_pre", "code_sector", "code_outcome"):
        raise ValueError("build_jobs handles code_pre, code_sector and code_outcome")
    sectors = sector_rows(root)
    attacks_split = set(sectors.values())
    folders = cases or case_ids(root)
    if kind == "code_pre":
        folders = [c for c in folders if c not in sectors]
    elif kind == "code_sector":
        folders = [c for c in folders if c in sectors]
    else:
        folders = [c for c in folders if c not in attacks_split]
    tag = "outcome" if kind == "code_outcome" else "pre"
    store = JobStore(root)
    instructions = read_prompt(root, kind, prompt_version)
    items, skipped = [], []
    # A case already accepted for this kind and prompt version is not issued
    # again (to re-code it, move its accepted job out of cache/accepted/).
    done_ids = {cid for cid, outs in store.accepted_outputs(kind).items()
                if any(o["prompt_version"] == prompt_version for o in outs)}
    already = [c for c in folders if c in done_ids]
    folders = [c for c in folders if c not in done_ids]
    for cid in folders:
        extra = (read_names(Path(root) / "sources" / sectors[cid] / "names.txt")
                 if cid in sectors else [])
        passages = load_passages(root, cid, tag, extra)
        if passages:
            items.append(JobItem(item_id=store.opaque_id(cid), passages=passages))
        else:
            skipped.append(cid)
    written = existing = 0
    for i in range(0, len(items), batch):
        _, new = store.build(kind, prompt_version, instructions, tuple(items[i:i + batch]))
        written += new
        existing += not new
    return {"items": len(items), "jobs_written": written, "jobs_existing": existing,
            "already_accepted": already, "skipped_no_passages": skipped}
