import hashlib
import hmac
import io
import os
from typing import Literal

import chess
import chess.pgn
import httpx
from fastapi import FastAPI, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field

app = FastAPI(title="PeriChess Learning API", version="0.3.0")


class GameIn(BaseModel):
    engine_name: str = Field(default="PeriChess", max_length=80)
    engine_version: str = Field(max_length=40)
    opponent: str = Field(default="unknown", max_length=120)
    result: Literal["1-0", "0-1", "1/2-1/2", "*"]
    pgn: str = Field(min_length=8, max_length=1_000_000)
    source: str = Field(default="uci", max_length=40)


class GameBatchIn(BaseModel):
    games: list[GameIn] = Field(min_length=1, max_length=100)


def settings():
    return (
        os.getenv("SUPABASE_URL", "").rstrip("/"),
        os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
        os.getenv("INGEST_API_TOKEN", ""),
    )


def require_ingest_token(authorization: str | None, expected_token: str):
    supplied = authorization or ""
    expected = f"Bearer {expected_token}"
    if not expected_token or not hmac.compare_digest(supplied, expected):
        raise HTTPException(status_code=401, detail="Invalid bearer token.")


def parse_game(payload: GameIn):
    try:
        game = chess.pgn.read_game(io.StringIO(payload.pgn))
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Could not parse PGN.") from exc
    if game is None or game.errors:
        raise HTTPException(status_code=422, detail="Invalid PGN.")
    header_result = game.headers.get("Result", "*")
    if header_result != payload.result:
        raise HTTPException(status_code=422, detail="PGN result does not match result field.")

    board = game.board()
    positions = []
    for ply, move in enumerate(game.mainline_moves()):
        positions.append({
            "ply": ply,
            "fen": board.fen(),
            "move_uci": move.uci(),
            "side_to_move": "white" if board.turn == chess.WHITE else "black",
        })
        board.push(move)
        if ply >= 511:
            raise HTTPException(status_code=422, detail="Game is too long (maximum 512 plies).")
    if not positions:
        raise HTTPException(status_code=422, detail="Game has no moves.")
    return positions


def make_row(payload: GameIn):
    positions = parse_game(payload)
    return {
        "engine_name": payload.engine_name,
        "engine_version": payload.engine_version,
        "opponent": payload.opponent,
        "result": payload.result,
        "pgn": payload.pgn,
        "source": payload.source,
        "positions": positions,
        "plies": len(positions),
        "pgn_sha256": hashlib.sha256(payload.pgn.encode("utf-8")).hexdigest(),
    }


async def insert_rows(url: str, service_key: str, rows: list[dict]):
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
        "Prefer": "resolution=ignore-duplicates,return=representation",
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{url}/rest/v1/engine_games",
            params={"on_conflict": "pgn_sha256"},
            json=rows,
            headers=headers,
        )
    if response.status_code not in (200, 201):
        raise HTTPException(status_code=502, detail="Supabase rejected the game batch.")
    return response.json()


@app.get("/healthz")
async def healthz():
    url, key, token = settings()
    return {
        "status": "ok",
        "service": "perichess-learning-api",
        "storage_configured": bool(url and key),
        "ingest_auth_configured": bool(token),
    }


@app.post("/v1/games", status_code=201)
async def ingest_game(payload: GameIn, authorization: str | None = Header(default=None)):
    url, service_key, ingest_token = settings()
    if not url or not service_key or not ingest_token:
        raise HTTPException(status_code=503, detail="Learning storage is not configured yet.")
    require_ingest_token(authorization, ingest_token)
    records = await insert_rows(url, service_key, [make_row(payload)])
    record_id = records[0].get("id") if records else None
    return {
        "saved": bool(records),
        "duplicate": not bool(records),
        "game_id": record_id,
        "positions_saved": len(records[0].get("positions", [])) if records else 0,
    }


@app.post("/v1/games/batch")
async def ingest_games_batch(payload: GameBatchIn, authorization: str | None = Header(default=None)):
    url, service_key, ingest_token = settings()
    if not url or not service_key or not ingest_token:
        raise HTTPException(status_code=503, detail="Learning storage is not configured yet.")
    require_ingest_token(authorization, ingest_token)

    rows = [make_row(game) for game in payload.games]
    records = await insert_rows(url, service_key, rows)
    return {
        "received": len(rows),
        "inserted": len(records),
        "duplicates": len(rows) - len(records),
        "positions_inserted": sum(row["plies"] for row in records),
    }


@app.get("/v1/training/dataset")
async def get_training_dataset(
    authorization: str | None = Header(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    """Return stored game outcomes and positions to the authenticated trainer."""
    url, service_key, ingest_token = settings()
    if not url or not service_key or not ingest_token:
        raise HTTPException(status_code=503, detail="Learning storage is not configured yet.")
    require_ingest_token(authorization, ingest_token)

    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
    }
    params = {
        "select": "id,result,engine_version,positions,created_at",
        "order": "created_at.asc",
        "limit": str(limit),
        "offset": str(offset),
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            f"{url}/rest/v1/engine_games",
            params=params,
            headers=headers,
        )
    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Supabase could not provide the training dataset.")
    games = response.json()
    return {"games": games, "limit": limit, "offset": offset, "returned": len(games)}


# Private NNUE model distribution. Models are immutable and the manifest is
# switched only after the versioned model object has been uploaded successfully.
NNUE_BUCKET = "perichess-nnue"
NNUE_MODEL_BYTES = 205084


async def storage_request(method: str, url: str, service_key: str, **kwargs):
    headers = kwargs.pop("headers", {})
    headers.update({
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
    })
    async with httpx.AsyncClient(timeout=90.0) as client:
        response = await client.request(method, url, headers=headers, **kwargs)
    return response


async def ensure_nnue_bucket(url: str, service_key: str):
    response = await storage_request(
        "POST",
        f"{url}/storage/v1/bucket",
        service_key,
        json={"id": NNUE_BUCKET, "name": NNUE_BUCKET, "public": False},
    )
    if response.status_code not in (200, 201, 409):
        raise HTTPException(status_code=502, detail="Could not prepare private NNUE storage.")


def validate_nnue(data: bytes):
    import math
    import struct

    if len(data) != NNUE_MODEL_BYTES:
        raise HTTPException(status_code=422, detail="NNUE file has an unexpected size.")
    try:
        magic, version, features, accumulator, hidden = struct.unpack("<8sIIII", data[:24])
    except struct.error as exc:
        raise HTTPException(status_code=422, detail="NNUE header is invalid.") from exc
    if (magic, version, features, accumulator, hidden) != (b"PCNNUE01", 1, 768, 64, 32):
        raise HTTPException(status_code=422, detail="NNUE format or architecture is unsupported.")
    values = struct.unpack("<" + "f" * ((len(data) - 24) // 4), data[24:])
    if not all(math.isfinite(value) for value in values):
        raise HTTPException(status_code=422, detail="NNUE contains non-finite weights.")


@app.post("/v1/nnue/publish")
async def publish_nnue(
    request: Request,
    authorization: str | None = Header(default=None),
    model_version: str = Header(alias="X-Model-Version"),
):
    """Publish a validated PCNNUE01 file; the ingest token is never exposed to clients."""
    import hashlib
    import re

    url, service_key, ingest_token = settings()
    if not url or not service_key or not ingest_token:
        raise HTTPException(status_code=503, detail="NNUE storage is not configured.")
    require_ingest_token(authorization, ingest_token)
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", model_version):
        raise HTTPException(status_code=422, detail="Invalid model version.")
    data = await request.body()
    validate_nnue(data)
    digest = hashlib.sha256(data).hexdigest()
    object_path = f"models/{digest}.nnue"
    await ensure_nnue_bucket(url, service_key)

    uploaded = await storage_request(
        "POST",
        f"{url}/storage/v1/object/{NNUE_BUCKET}/{object_path}",
        service_key,
        content=data,
        headers={"Content-Type": "application/octet-stream", "x-upsert": "false"},
    )
    if uploaded.status_code not in (200, 201):
        raise HTTPException(status_code=502, detail="Supabase could not store the NNUE model.")

    manifest = {
        "name": "PeriChess NNUE",
        "version": model_version,
        "format": "PCNNUE01",
        "sha256": digest,
        "size_bytes": len(data),
        "object": object_path,
    }
    manifest_response = await storage_request(
        "POST",
        f"{url}/storage/v1/object/{NNUE_BUCKET}/latest.json",
        service_key,
        content=__import__("json").dumps(manifest).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-upsert": "true"},
    )
    if manifest_response.status_code not in (200, 201):
        raise HTTPException(status_code=502, detail="Model uploaded but latest manifest could not be updated.")
    return {"published": True, "version": model_version, "sha256": digest, "size_bytes": len(data)}


@app.get("/v1/nnue/latest")
async def latest_nnue():
    url, service_key, _ = settings()
    if not url or not service_key:
        raise HTTPException(status_code=503, detail="NNUE storage is not configured.")
    response = await storage_request(
        "GET", f"{url}/storage/v1/object/{NNUE_BUCKET}/latest.json", service_key
    )
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="No NNUE model has been published yet.")
    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Could not read the NNUE manifest.")
    try:
        manifest = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="NNUE manifest is invalid.") from exc
    return {
        "name": manifest.get("name"),
        "version": manifest.get("version"),
        "format": manifest.get("format"),
        "sha256": manifest.get("sha256"),
        "size_bytes": manifest.get("size_bytes"),
        "download_url": "/v1/nnue/download",
    }


@app.get("/v1/nnue/download")
async def download_latest_nnue():
    from fastapi.responses import Response

    url, service_key, _ = settings()
    if not url or not service_key:
        raise HTTPException(status_code=503, detail="NNUE storage is not configured.")
    async with httpx.AsyncClient(timeout=90.0) as client:
        headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}"}
        manifest_response = await client.get(
            f"{url}/storage/v1/object/{NNUE_BUCKET}/latest.json", headers=headers
        )
        if manifest_response.status_code == 404:
            raise HTTPException(status_code=404, detail="No NNUE model has been published yet.")
        if manifest_response.status_code != 200:
            raise HTTPException(status_code=502, detail="Could not read the NNUE manifest.")
        manifest = manifest_response.json()
        object_path = manifest.get("object", "")
        digest = manifest.get("sha256", "")
        if not object_path.startswith("models/") or not object_path.endswith(".nnue") or len(digest) != 64:
            raise HTTPException(status_code=502, detail="NNUE manifest failed validation.")
        model_response = await client.get(
            f"{url}/storage/v1/object/{NNUE_BUCKET}/{object_path}", headers=headers
        )
    if model_response.status_code != 200:
        raise HTTPException(status_code=502, detail="Could not retrieve the published NNUE model.")
    import hashlib
    data = model_response.content
    if hashlib.sha256(data).hexdigest() != digest:
        raise HTTPException(status_code=502, detail="Stored NNUE checksum does not match the manifest.")
    validate_nnue(data)
    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": 'attachment; filename="PeriChess-latest.nnue"',
            "X-Model-Version": str(manifest.get("version", "unknown")),
            "X-Model-SHA256": digest,
            "Cache-Control": "no-store",
        },
    )
