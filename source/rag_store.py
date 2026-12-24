import hashlib
import json
import math
import re
from pathlib import Path
from typing import Optional

import chromadb
from openai import OpenAI

from source.models import BabysitterProfile

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT_DIR / "data" / "babysitters.json"
CHROMA_DIR = ROOT_DIR / "chroma_db"
COLLECTION_NAME = "babysitter_profiles"
EMBED_DIM = 384

_ollama_client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
)


def _hashed_embedding(text: str, dim: int = EMBED_DIM) -> list[float]:
    vec = [0.0] * dim
    tokens = re.findall(r"\w+", text.lower())
    if not tokens:
        return vec
    for tok in tokens:
        h = hashlib.sha256(tok.encode("utf-8")).digest()
        idx = int.from_bytes(h[:4], "big") % dim
        sign = 1.0 if (h[4] % 2 == 0) else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec


def _embed_texts(texts: list[str]) -> list[list[float]]:
    try:
        resp = _ollama_client.embeddings.create(model="nomic-embed-text", input=texts)
        vectors = [item.embedding for item in resp.data]
        if vectors and len(vectors) == len(texts):
            return vectors
    except Exception:
        pass
    return [_hashed_embedding(t) for t in texts]


def _profile_id(profile: BabysitterProfile) -> str:
    raw = f"{profile.name.strip().lower()}|{profile.city.strip().lower()}|{profile.available_hours.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def load_profiles() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _get_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_or_create_collection(name=COLLECTION_NAME)


def save_profile(profile: BabysitterProfile) -> str:
    profiles = load_profiles()
    pid = _profile_id(profile)
    record = {"id": pid, **profile.model_dump()}

    updated = [p for p in profiles if p.get("id") != pid]
    updated.append(record)
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")

    collection = _get_collection()
    doc_text = (
        f"Name: {profile.name}. City: {profile.city}. "
        f"Days: {', '.join(profile.available_days)}. Hours: {profile.available_hours}. "
        f"Extra: {profile.extra_details}. Bio: {profile.free_text_bio}"
    )
    metadata = {
        "profile_id": pid,
        "city": profile.city.strip().lower(),
        "name": profile.name.strip(),
    }
    embeddings = _embed_texts([doc_text])
    collection.upsert(
        ids=[pid],
        documents=[doc_text],
        embeddings=embeddings,
        metadatas=[metadata],
    )
    return pid


def filter_profiles_deterministic(
    city: str,
    required_day: Optional[str] = None,
    required_hours_hint: Optional[str] = None,
) -> list[dict]:
    city_norm = city.strip().lower()
    day_norm = required_day.strip().lower() if required_day else None
    hours_norm = required_hours_hint.strip().lower() if required_hours_hint else None

    matches = []
    for p in load_profiles():
        if p.get("city", "").strip().lower() != city_norm:
            continue
        if day_norm:
            days_norm = [d.strip().lower() for d in p.get("available_days", [])]
            if days_norm and not any(day_norm in d or d in day_norm for d in days_norm):
                continue
        if hours_norm:
            hours_text = p.get("available_hours", "").strip().lower()
            if hours_text and hours_norm not in hours_text:
                continue
        matches.append(p)
    return matches


def semantic_rank_candidates(
    candidates: list[dict],
    preferences_text: str,
    top_k: int = 5,
) -> list[dict]:
    if not candidates:
        return []

    candidate_ids = [c["id"] for c in candidates]
    collection = _get_collection()
    query_embeddings = _embed_texts([preferences_text])

    query_res = collection.query(
        query_embeddings=query_embeddings,
        n_results=min(len(candidate_ids), max(top_k * 2, len(candidate_ids))),
        where={"profile_id": {"$in": candidate_ids}},
    )

    ids_returned = (query_res.get("ids") or [[]])[0]
    distances = (query_res.get("distances") or [[]])[0]
    distance_map = {pid: dist for pid, dist in zip(ids_returned, distances)}

    by_id = {c["id"]: c for c in candidates}
    ranked = []
    for pid in ids_returned:
        if pid in by_id:
            item = dict(by_id[pid])
            item["distance"] = distance_map.get(pid)
            ranked.append(item)

    for c in candidates:
        if c["id"] not in distance_map:
            item = dict(c)
            item["distance"] = None
            ranked.append(item)

    return ranked[:top_k]
