import pytest
from httpx import AsyncClient


async def _signup_org(
    client: AsyncClient,
    org_name: str,
    full_name: str,
    email: str,
    password: str = "Password123!",
) -> str:
    resp = await client.post(
        "/api/v1/auth/signup",
        json={
            "organization_name": org_name,
            "full_name": full_name,
            "email": email,
            "password": password,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_auth_signup_login_and_me(client: AsyncClient):
    token = await _signup_org(client, "Alpha Org", "Alice", "alice@alpha.io")
    me_resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alice@alpha.io"
    assert me_resp.json()["role"] == "ADMIN"

    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "alice@alpha.io", "password": "Password123!"},
    )
    assert login_resp.status_code == 200
    assert "access_token" in login_resp.json()
    assert "refresh_token" in login_resp.json()


@pytest.mark.asyncio
async def test_rbac_enforcement_and_ticket_crud(client: AsyncClient):
    admin_token = await _signup_org(client, "Beta Corp", "Admin User", "admin@beta.io")

    # Admin creates a Customer and an Agent
    cust_resp = await client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "cust@beta.io",
            "full_name": "Customer User",
            "password": "Password123!",
            "role": "CUSTOMER",
        },
    )
    assert cust_resp.status_code == 201

    agent_resp = await client.post(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": "agent@beta.io",
            "full_name": "Agent User",
            "password": "Password123!",
            "role": "AGENT",
        },
    )
    assert agent_resp.status_code == 201

    cust_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "cust@beta.io", "password": "Password123!"},
    )
    cust_token = cust_login.json()["access_token"]

    agent_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "agent@beta.io", "password": "Password123!"},
    )
    agent_token = agent_login.json()["access_token"]

    # Customer creates a ticket (AI triage mocked)
    ticket_resp = await client.post(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={
            "title": "Cannot export PDF",
            "description": "Clicking export PDF throws a 500 error.",
        },
    )
    assert ticket_resp.status_code == 201
    ticket_id = ticket_resp.json()["id"]
    assert ticket_resp.json()["priority"] == "HIGH"
    assert ticket_resp.json()["ai_summary"] == "Mocked AI summary for testing."

    # Customer cannot update ticket status
    forbidden_patch = await client.patch(
        f"/api/v1/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {cust_token}"},
        json={"status": "RESOLVED"},
    )
    assert forbidden_patch.status_code == 403

    # Customer cannot access admin analytics
    forbidden_analytics = await client.get(
        "/api/v1/analytics/summary",
        headers={"Authorization": f"Bearer {cust_token}"},
    )
    assert forbidden_analytics.status_code == 403

    # Agent can update ticket status and regenerate AI draft
    agent_patch = await client.patch(
        f"/api/v1/tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={"status": "IN_PROGRESS"},
    )
    assert agent_patch.status_code == 200
    assert agent_patch.json()["status"] == "IN_PROGRESS"

    draft_resp = await client.post(
        f"/api/v1/tickets/{ticket_id}/ai-draft",
        headers={"Authorization": f"Bearer {agent_token}"},
    )
    assert draft_resp.status_code == 200
    assert draft_resp.json()["ai_suggested_reply"] == "Updated AI draft reply."

    # Admin can view analytics
    analytics_resp = await client.get(
        "/api/v1/analytics/summary",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert analytics_resp.status_code == 200
    assert analytics_resp.json()["total_tickets"] == 1


@pytest.mark.asyncio
async def test_cross_tenant_isolation(client: AsyncClient):
    token_a = await _signup_org(client, "Tenant A", "User A", "a@tenanta.io")
    token_b = await _signup_org(client, "Tenant B", "User B", "b@tenantb.io")

    create_resp = await client.post(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "title": "Secret Tenant A Issue",
            "description": "Confidential details for Tenant A only.",
        },
    )
    assert create_resp.status_code == 201
    ticket_a_id = create_resp.json()["id"]

    # Tenant B cannot list Tenant A's ticket
    list_b = await client.get(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert list_b.status_code == 200
    assert len(list_b.json()) == 0

    # Tenant B cannot fetch Tenant A's ticket by ID
    get_b = await client.get(
        f"/api/v1/tickets/{ticket_a_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert get_b.status_code == 404
