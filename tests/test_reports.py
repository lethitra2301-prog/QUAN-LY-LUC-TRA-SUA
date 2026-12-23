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
    
    
def test_reports_filter_7days(client):
    login_as_admin(client)

    today = date.today()
    start_date = (today - timedelta(days=6)).isoformat()
    end_date = today.isoformat()

    response = client.get("/reports/?period=7days")

    assert response.status_code == 200
    assert response.data.count(
        f'value="{start_date}"'.encode("utf-8")
    ) >= 1
    assert response.data.count(
        f'value="{end_date}"'.encode("utf-8")
    ) >= 1
    
    
def test_reports_filter_1month(client):
    login_as_admin(client)

    today = date.today()
    previous_month = today.replace(day=1) - timedelta(days=1)
    start_date = previous_month.replace(
        day=min(today.day, previous_month.day)
    ).isoformat()
    end_date = today.isoformat()

    response = client.get("/reports/?period=1month")

    assert response.status_code == 200
    assert response.data.count(
        f'value="{start_date}"'.encode("utf-8")
    ) >= 1
    assert response.data.count(
        f'value="{end_date}"'.encode("utf-8")
    ) >= 1
    
    
def test_reports_filter_1year(client):
    login_as_admin(client)

    today = date.today()

    try:
        start_date = today.replace(year=today.year - 1)
    except ValueError:
        start_date = today.replace(
            year=today.year - 1,
            day=28
        )

    start_date = start_date.isoformat()
    end_date = today.isoformat()

    response = client.get("/reports/?period=1year")

    assert response.status_code == 200
    assert response.data.count(
        f'value="{start_date}"'.encode("utf-8")
    ) >= 1
    assert response.data.count(
        f'value="{end_date}"'.encode("utf-8")
    ) >= 1
def test_product_sales_chart_calculates_percentages():
    from types import SimpleNamespace
    from reports import build_product_sales_chart_data

    best_sellers = [
        SimpleNamespace(product_name="Sản phẩm A", total_quantity=30),
        SimpleNamespace(product_name="Sản phẩm B", total_quantity=20),
        SimpleNamespace(product_name="Sản phẩm C", total_quantity=10),
    ]

    result = build_product_sales_chart_data(best_sellers)

    assert result["labels"] == [
        "Sản phẩm A",
        "Sản phẩm B",
        "Sản phẩm C"
    ]
    assert result["quantities"] == [30, 20, 10]
    assert result["percentages"] == [50.0, 33.33, 16.67]


def test_reports_invalid_date_uses_default_period(client):
    login_as_admin(client)

    today = date.today()
    default_start = today.replace(day=1).isoformat()
    default_end = today.isoformat()

    response = client.get(
        "/reports/?start_date=invalid&end_date=2026-12-20"
    )

    assert response.status_code == 200
    assert response.data.count(
        f'value="{default_start}"'.encode("utf-8")
    ) >= 1
    assert response.data.count(
        f'value="{default_end}"'.encode("utf-8")
    ) >= 1


def test_reports_start_date_after_end_date(client):
    login_as_admin(client)

    start_date = "2026-01-20"
    end_date = "2026-01-05"

    response = client.get(
        f"/reports/?start_date={start_date}&end_date={end_date}"
    )

    assert response.status_code == 200
    assert response.data.count(
        f'value="{end_date}"'.encode("utf-8")
    ) >= 1
    assert response.data.count(
        f'value="{start_date}"'.encode("utf-8")
    ) >= 1


def test_reports_export_empty_data(client):
    login_as_admin(client)

    response = client.get("/reports/export")

    assert response.status_code == 200

    csv_content = response.get_data(as_text=True)

    assert csv_content.startswith("\ufeff")
    assert "BAO CAO DOANH THU QUAN TRA SUA" in csv_content
    assert "Tong so don,0" in csv_content
    assert "Don hoan thanh,0" in csv_content
    assert "Don da huy,0" in csv_content
    assert "Tong doanh thu,0" in csv_content
    assert "Gia tri don trung binh,0" in csv_content
