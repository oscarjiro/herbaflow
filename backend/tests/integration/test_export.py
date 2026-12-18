"""Integration coverage for the results-handoff export endpoints (real PG)."""

from __future__ import annotations

import io
import json
import uuid
import zipfile
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker


def _stage_results(cid: str, stage2_only_cid: str, tid: str) -> dict:
    return {
        "2": {
            "passed": [
                {
                    "compound_id": cid,
                    "canonical_name": "CURCUMIN",
                    "descriptor_source": "etl",
                }
            ],
            "filtered": [
                {
                    "compound_id": stage2_only_cid,
                    "canonical_name": "ASPIRIN",
                    "descriptor_source": "etl",
                    "reason": "2 Lipinski violation(s)",
                }
            ],
            "count": 1,
        },
        "3": {
            "compound_targets": [
                {
                    "compound_id": cid,
                    "target_id": tid,
                    "prediction_method": "chembl_bioactivity",
                    "gene_symbol": "PPARG",
                }
            ],
            "count": 1,
        },
        "5": {
            "overlap": [
                {
                    "target_id": tid,
                    "gene_symbol": "PPARG",
                    "uniprot_accession": "P37231",
                    "opentargets_score": 0.8,
                }
            ],
            "count": 1,
            "compound_target_count": 180,
            "disease_target_count": 911,
        },
        "7": {"hubs": [{"rank": 1, "target_id": tid, "gene_symbol": "PPARG"}], "count": 1},
        "8": {
            "terms": [
                {
                    "source": "KEGG",
                    "term_id": "KEGG:04151",
                    "name": "PI3K-Akt",
                    "p_value": 1.2e-4,
                    "intersection": ["PPARG"],
                }
            ],
            "count": 1,
        },
    }


async def _seed_entities(maker) -> tuple[str, str, str]:
    cid = uuid.uuid4()
    stage2_only_cid = uuid.uuid4()
    tid = uuid.uuid4()
    async with maker() as s:
        await s.execute(
            text(
                "insert into compounds"
                "(compound_id, canonical_name, inchi_key, smiles, "
                " validation_status) "
                "values (:c, 'CURCUMIN', 'VFLDPWHFBUODDF-FCXRPNKRSA-N', "
                "'CC=O', 'externally_validated')"
            ),
            {"c": cid},
        )
        await s.execute(
            text(
                "insert into compounds"
                "(compound_id, canonical_name, inchi_key, smiles, "
                " validation_status) "
                "values (:c, 'ASPIRIN', 'BSYNRYMUTXBXSQ-UHFFFAOYSA-N', "
                "'CC(=O)OC1=CC=CC=C1C(=O)O', 'externally_validated')"
            ),
            {"c": stage2_only_cid},
        )
        await s.execute(
            text(
                "insert into targets(target_id, gene_symbol, uniprot_accession) "
                "values (:t, 'PPARG', 'P37231')"
            ),
            {"t": tid},
        )
        await s.commit()
    return str(cid), str(stage2_only_cid), str(tid)


async def _seed_run(maker, *, status: str, with_results: bool) -> uuid.UUID:
    cid, stage2_only_cid, tid = await _seed_entities(maker)
    aid = uuid.uuid4()
    sr = _stage_results(cid, stage2_only_cid, tid) if with_results else {}
    completed = datetime.now(UTC) if status == "complete" else None
    async with maker() as s:
        await s.execute(
            text(
                "insert into analysis_runs"
                "(analysis_id, analysis_name, status, mode, parameters, stage_results, "
                " created_at, completed_at, updated_at) "
                "values (:aid, 'Export run', :status, 'guided', cast(:params as jsonb), "
                "cast(:sr as jsonb), now(), :completed, now())"
            ),
            {
                "aid": aid,
                "status": status,
                "params": json.dumps({}),
                "sr": json.dumps(sr),
                "completed": completed,
            },
        )
        await s.commit()
    return aid


@pytest_asyncio.fixture()
async def seed_complete_run(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False)
    return await _seed_run(maker, status="complete", with_results=True)


@pytest_asyncio.fixture()
async def seed_incomplete_run(engine):
    maker = async_sessionmaker(engine, expire_on_commit=False)
    return await _seed_run(maker, status="stage_8_awaiting_approval", with_results=True)


@pytest.mark.asyncio
async def test_complete_run_export_zip_has_four_files(client, seed_complete_run):
    c, _ = client
    aid = seed_complete_run
    resp = await c.get(f"/analyses/{aid}/export/all-results.zip")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        names = set(zf.namelist())
    assert {
        "README.md",
        "network/README.md",
        "stages/README.md",
        "report.md",
        "network/ctp-nodes.csv",
        "stages/stage5_overlap.csv",
    } <= names


@pytest.mark.asyncio
async def test_incomplete_run_export_409(client, seed_incomplete_run):
    c, _ = client
    aid = seed_incomplete_run
    resp = await c.get(f"/analyses/{aid}/export/all-results.zip")
    assert resp.status_code == 409
    assert resp.headers["content-type"].startswith("application/problem+json")


@pytest.mark.asyncio
async def test_per_artifact_content_types(client, seed_complete_run):
    c, _ = client
    aid = seed_complete_run
    nodes = await c.get(f"/analyses/{aid}/export/ctp-nodes.csv")
    assert nodes.headers["content-type"].startswith("text/csv")
    report = await c.get(f"/analyses/{aid}/export/report.md")
    assert report.headers["content-type"].startswith("text/markdown")


@pytest.mark.asyncio
async def test_docking_csv_route_removed(client, seed_complete_run):
    """The docking.csv per-artifact route no longer exists; it must return 404."""
    c, _ = client
    aid = seed_complete_run
    resp = await c.get(f"/analyses/{aid}/export/docking.csv")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_unknown_run_404(client):
    c, _ = client
    resp = await c.get(f"/analyses/{uuid.uuid4()}/export/all-results.zip")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_bundle_endpoints(client, seed_complete_run):
    c, _ = client
    aid = seed_complete_run
    cases = [
        ("report.md", "text/markdown"),
        ("network.zip", "application/zip"),
        ("stages.zip", "application/zip"),
        ("all-results.zip", "application/zip"),
    ]
    for name, expected_type in cases:
        resp = await c.get(f"/analyses/{aid}/export/{name}")
        assert resp.status_code == 200, name
        assert expected_type in resp.headers["content-type"], name
        assert "filename=" in resp.headers["content-disposition"], name


@pytest.mark.asyncio
async def test_assemble_export_shape(engine, seed_complete_run, monkeypatch):
    from app.pipeline import results_handoff as rh
    from app.services.export import assemble_export

    original = rh.build_ctp_graph
    calls = 0

    def counted_graph(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(rh, "build_ctp_graph", counted_graph)

    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        art = await assemble_export(session, seed_complete_run)
    assert art.report.startswith("#")
    assert "VFLDPWHFBUODDF-FCXRPNKRSA-N,CURCUMIN,true" in art.stage_csvs[2]
    assert "BSYNRYMUTXBXSQ-UHFFFAOYSA-N,ASPIRIN,false" in art.stage_csvs[2]
    assert art.stage_csvs[5].splitlines()[0] == "gene_symbol,uniprot_accession,opentargets_score"
    assert art.stage_csvs[6].splitlines()[0] == "source,target,confidence"
    assert calls == 1
    with zipfile.ZipFile(io.BytesIO(art.network_bundle())) as zf:
        assert "ctp-nodes.csv" in zf.namelist()


@pytest.mark.asyncio
async def test_stage_csv_endpoint(client, seed_complete_run):
    c, _ = client
    aid = seed_complete_run
    resp = await c.get(f"/analyses/{aid}/export/stage5_overlap.csv")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/csv")
    assert "gene_symbol" in resp.text


@pytest.mark.asyncio
async def test_pngs_present_in_bundles(client, seed_complete_run):
    c, _ = client
    aid = seed_complete_run
    r = await c.get(f"/analyses/{aid}/export/stages.zip")
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert "stage5_venn.png" in names


@pytest.mark.asyncio
async def test_per_image_endpoint_serves_png(client, seed_complete_run):
    c, _ = client
    aid = seed_complete_run
    r = await c.get(f"/analyses/{aid}/export/stage5_venn.png")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("image/png")


@pytest.mark.asyncio
async def test_omitted_chart_404s(client, seed_complete_run):
    # the seed has no Stage-6 network -> PPI render omitted -> 404
    c, _ = client
    aid = seed_complete_run
    r = await c.get(f"/analyses/{aid}/export/stage6_ppi_network.png")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_network_zip_route_renamed(client, seed_complete_run):
    """network.zip (renamed) returns 200; the old network-and-docking.zip route is gone."""
    c, _ = client
    aid = seed_complete_run
    assert (await c.get(f"/analyses/{aid}/export/network.zip")).status_code == 200
    assert (await c.get(f"/analyses/{aid}/export/network-and-docking.zip")).status_code == 404


@pytest.mark.asyncio
async def test_network_zip_has_ctp_files_not_docking(client, seed_complete_run):
    """network.zip contains ctp-nodes.csv and ctp-edges.csv but NOT docking.csv."""
    c, _ = client
    aid = seed_complete_run
    resp = await c.get(f"/analyses/{aid}/export/network.zip")
    assert resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        names = zf.namelist()
    assert "ctp-nodes.csv" in names
    assert "ctp-edges.csv" in names
    assert "docking.csv" not in names
