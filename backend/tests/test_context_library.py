import pytest
from httpx import AsyncClient

DOC_PAYLOAD = {
    "name": "Style Guide",
    "content": "Use consistent naming conventions.",
    "tags": ["style", "guide"],
}


@pytest.mark.asyncio
async def test_create_document(client: AsyncClient):
    resp = await client.post("/api/context-documents", json=DOC_PAYLOAD)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Style Guide"
    assert data["content"] == "Use consistent naming conventions."
    assert data["tags"] == ["style", "guide"]
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_list_documents(client: AsyncClient):
    await client.post("/api/context-documents", json=DOC_PAYLOAD)
    await client.post(
        "/api/context-documents",
        json={"name": "Doc2", "content": "c2", "tags": ["other"]},
    )
    resp = await client.get("/api/context-documents")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_list_documents_filter_by_tag(client: AsyncClient):
    await client.post("/api/context-documents", json=DOC_PAYLOAD)
    await client.post(
        "/api/context-documents",
        json={"name": "Doc2", "content": "c2", "tags": ["other"]},
    )
    resp = await client.get("/api/context-documents?tag=style")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["name"] == "Style Guide"


@pytest.mark.asyncio
async def test_get_document(client: AsyncClient):
    created = await client.post("/api/context-documents", json=DOC_PAYLOAD)
    doc_id = created.json()["id"]
    resp = await client.get(f"/api/context-documents/{doc_id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Style Guide"


@pytest.mark.asyncio
async def test_get_document_not_found(client: AsyncClient):
    resp = await client.get(
        "/api/context-documents/00000000-0000-0000-0000-000000000000"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_document(client: AsyncClient):
    created = await client.post("/api/context-documents", json=DOC_PAYLOAD)
    doc_id = created.json()["id"]
    resp = await client.patch(
        f"/api/context-documents/{doc_id}",
        json={"name": "Updated Guide", "tags": ["updated"]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Updated Guide"
    assert data["tags"] == ["updated"]
    # content should be unchanged
    assert data["content"] == "Use consistent naming conventions."


@pytest.mark.asyncio
async def test_update_document_not_found(client: AsyncClient):
    resp = await client.patch(
        "/api/context-documents/00000000-0000-0000-0000-000000000000",
        json={"name": "Nope"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_document_not_found(client: AsyncClient):
    resp = await client.delete(
        "/api/context-documents/00000000-0000-0000-0000-000000000000"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_document(client: AsyncClient):
    created = await client.post("/api/context-documents", json=DOC_PAYLOAD)
    doc_id = created.json()["id"]
    resp = await client.delete(f"/api/context-documents/{doc_id}")
    assert resp.status_code == 204

    # Verify deleted
    get_resp = await client.get(f"/api/context-documents/{doc_id}")
    assert get_resp.status_code == 404
