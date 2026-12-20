from datetime import date, timedelta

def login_as_admin(client):
    return client.post(
        "/login",
        data={
            "username": "admin",
            "password": "Admin@123"
        },
        follow_redirects=True
    )


def test_reports_requires_login(client):
    response = client.get("/reports/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_reports_page_loads_for_admin(client):
    login_as_admin(client)

    response = client.get("/reports/")

    assert response.status_code == 200
    assert "Báo cáo thống kê".encode("utf-8") in response.data


def test_reports_export_requires_login(client):
    response = client.get("/reports/export")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_reports_export_for_admin(client):
    login_as_admin(client)

    response = client.get("/reports/export")

    assert response.status_code == 200
    assert "text/csv" in response.content_type
    assert "attachment" in response.headers["Content-Disposition"]
    
    
def test_reports_filter_today(client):
    login_as_admin(client)

    today = date.today().isoformat()

    response = client.get("/reports/?period=today")

    assert response.status_code == 200
    assert response.data.count(
        f'value="{today}"'.encode("utf-8")
    ) >= 2    
    
    
def test_reports_filter_yesterday(client):
    login_as_admin(client)

    yesterday = (date.today() - timedelta(days=1)).isoformat()

    response = client.get("/reports/?period=yesterday")

    assert response.status_code == 200
    assert response.data.count(
        f'value="{yesterday}"'.encode("utf-8")
    ) >= 2    