from datetime import date, datetime, time, timedelta
from decimal import Decimal

from extensions import db
from models import (
    ImportSlip,
    ImportSlipDetail,
    Ingredient,
    IngredientBatch,
    Order,
    OrderIngredientMovement,
    OrderItem,
    Product,
    ProductIngredient,
)
from reports import get_report_data


def _create_costing_order(
    app,
    *,
    ingredient_quantity,
    recipe_quantity,
    batch_costs=(),
    legacy_price=None,
    previous_legacy_price=None,
):
    today = date.today()
    with app.app_context():
        ingredient = Ingredient(
            name="Nguyên liệu báo cáo",
            unit="kg",
            quantity=ingredient_quantity,
        )
        product = Product(
            name="Trà sữa báo cáo",
            category="Trà sữa",
            price=50000,
        )
        order = Order(
            total=50000,
            status="Chờ xác nhận",
            created_at=datetime.combine(today, time(12, 0)),
        )
        db.session.add_all([ingredient, product, order])
        db.session.flush()
        db.session.add_all([
            OrderItem(
                order=order,
                product=product,
                quantity=1,
                unit_price=50000,
            ),
            ProductIngredient(
                product=product,
                ingredient=ingredient,
                quantity=recipe_quantity,
            ),
        ])

        if batch_costs or legacy_price is not None:
            if previous_legacy_price is not None:
                previous_slip = ImportSlip(
                    slip_code=f"PN-REPORT-OLD-{order.id}",
                    total_amount=Decimal("1000"),
                    created_at=(
                        datetime.combine(today, time.min)
                        - timedelta(days=1)
                    ),
                )
                db.session.add(previous_slip)
                db.session.flush()
                db.session.add(ImportSlipDetail(
                    import_slip=previous_slip,
                    ingredient=ingredient,
                    quantity=1,
                    unit_price=Decimal(str(previous_legacy_price)),
                    line_total=Decimal(str(previous_legacy_price)),
                ))

            slip = ImportSlip(
                slip_code=f"PN-REPORT-{order.id}",
                total_amount=Decimal("1000"),
            )
            db.session.add(slip)
            db.session.flush()

            if legacy_price is not None:
                db.session.add(ImportSlipDetail(
                    import_slip=slip,
                    ingredient=ingredient,
                    quantity=1,
                    unit_price=Decimal(str(legacy_price)),
                    line_total=Decimal(str(legacy_price)),
                ))

            for index, (quantity, unit_price, expiry_days) in enumerate(
                batch_costs,
                start=1,
            ):
                detail = ImportSlipDetail(
                    import_slip=slip,
                    ingredient=ingredient,
                    quantity=quantity,
                    unit_price=Decimal(str(unit_price)),
                    line_total=Decimal(str(quantity * unit_price)),
                )
                db.session.add(detail)
                db.session.flush()
                db.session.add(IngredientBatch(
                    batch_code=f"REPORT-BATCH-{order.id}-{index}",
                    ingredient=ingredient,
                    import_slip_detail=detail,
                    received_quantity=quantity,
                    remaining_quantity=quantity,
                    expiry_date=today + timedelta(days=expiry_days),
                ))

        db.session.commit()
        return order.id, ingredient.id


def _complete_order(client, order_id):
    return client.post(
        f"/orders/{order_id}/status",
        data={"status": "Hoàn thành"},
    )


def test_profit_report_uses_actual_fefo_batch_cost_and_restores_batches(
    app, client, login_admin
):
    order_id, ingredient_id = _create_costing_order(
        app,
        ingredient_quantity=0.5,
        recipe_quantity=0.5,
        batch_costs=[
            (0.25, 100, 1),
            (0.25, 200, 5),
        ],
    )
    login_admin()

    response = _complete_order(client, order_id)
    assert response.status_code == 302
    with app.app_context():
        report = get_report_data(date.today(), date.today())
        assert report["ingredient_cost"] == Decimal("75.00")
        assert report["gross_profit"] == Decimal("49925.00")
        assert report["cost_missing_orders"] == 0
        movements = OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="OUT",
        ).order_by(OrderIngredientMovement.id).all()
        assert len(movements) == 2
        assert movements[0].cost_amount == Decimal("25.00")
        assert movements[1].cost_amount == Decimal("50.00")

    report_page = client.get(
        f"/reports/?start_date={date.today().isoformat()}"
        f"&end_date={date.today().isoformat()}"
    )
    assert report_page.status_code == 200
    assert "49,925 đ" in report_page.get_data(as_text=True)
    csv_response = client.get(
    f"/reports/export?start_date={date.today().isoformat()}"
    f"&end_date={date.today().isoformat()}"
    )
    assert csv_response.status_code == 200
    assert "Chi phi nguyen lieu" in csv_response.get_data(as_text=True)
    assert "Lai gop" in csv_response.get_data(as_text=True)

    cancel_response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã hủy", "cancel_reason": "Hủy kiểm thử"},
    )
    assert cancel_response.status_code == 302
    with app.app_context():
        ingredient = db.session.get(Ingredient, ingredient_id)
        batches = IngredientBatch.query.order_by(
            IngredientBatch.expiry_date
        ).all()
        assert ingredient.quantity == 0.5
        assert [batch.remaining_quantity for batch in batches] == [0.25, 0.25]
        returns = OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="IN",
        ).all()
        assert sum(item.cost_amount for item in returns) == Decimal("75.00")


def test_legacy_stock_uses_latest_import_price(app, client, login_admin):
    order_id, _ = _create_costing_order(
        app,
        ingredient_quantity=1,
        recipe_quantity=0.5,
        legacy_price=800,
        previous_legacy_price=500,
    )
    login_admin()

    response = _complete_order(client, order_id)

    assert response.status_code == 302
    with app.app_context():
        movement = OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="OUT",
        ).one()
        report = get_report_data(date.today(), date.today())
        assert movement.cost_amount == Decimal("400.00")
        assert report["ingredient_cost"] == Decimal("400.00")
        assert report["gross_profit"] == Decimal("49600.00")
        assert report["cost_data_complete"] is True


def test_report_with_unknown_legacy_cost_does_not_claim_gross_profit(
    app, client, login_admin
):
    order_id, _ = _create_costing_order(
        app,
        ingredient_quantity=1,
        recipe_quantity=0.5,
    )
    login_admin()
    _complete_order(client, order_id)

    with app.app_context():
        movement = OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="OUT",
        ).one()
        report = get_report_data(date.today(), date.today())
        assert movement.cost_amount is None
        assert report["cost_missing_orders"] == 1
        assert report["cost_data_complete"] is False
        assert report["gross_profit"] is None
