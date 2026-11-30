from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, insert, update, delete, func
from sqlalchemy.exc import IntegrityError

from database import (
    get_db,
    products,
    suppliers,
    users,
    records,
)
from models import (
    ProductCreate,
    SupplierCreate,
    UserCreate,
    LoginRequest,
    FirstWeightRequest,
    SecondWeightRequest,
)
from security.authentication import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_admin,
)

router = APIRouter()


def public_user(user):
    return {
        "id": user["id"],
        "firstname": user["f_name"],
        "lastname": user["l_name"],
        "username": user["username"],
        "role": user["role"],
    }


def handle_integrity_error(connection, detail):
    connection.rollback()
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=detail,
    )


@router.get("/")
def home():
    return {
        "message": "Welcome to Weight Bridge Management System",
        "docs": "/docs",
    }


@router.get("/health")
def health():
    return {"status": "healthy"}


@router.post("/auth/login")
def login(data: LoginRequest, connection=Depends(get_db)):
    user = connection.execute(
        select(users).where(
            users.c.username == data.username
        )
    ).mappings().first()

    if user is None or not verify_password(
        data.password,
        user["password"],
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )

    token = create_access_token(
        user["id"],
        user["role"],
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": public_user(user),
    }


@router.get("/auth/me")
def get_me(current_user=Depends(get_current_user)):
    return public_user(current_user)


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    data: UserCreate,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    try:
        result = connection.execute(
            insert(users).values(
                f_name=data.firstname,
                l_name=data.lastname,
                username=data.username,
                password=hash_password(data.password),
                role=data.role,
            )
        )

        connection.commit()

        user = connection.execute(
            select(users).where(
                users.c.id == result.inserted_primary_key[0]
            )
        ).mappings().one()

        return public_user(user)

    except IntegrityError:
        handle_integrity_error(
            connection,
            "Username already exists",
        )


@router.get("/users")
def list_users(
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    result = connection.execute(
        select(users)
    ).mappings().all()

    return {
        "users": [public_user(user) for user in result]
    }


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    if user_id == admin["id"]:
        raise HTTPException(
            status_code=400,
            detail="You cannot delete your own account",
        )

    result = connection.execute(
        delete(users).where(users.c.id == user_id)
    )

    if result.rowcount == 0:
        raise HTTPException(404, "User not found")

    connection.commit()

    return {"message": "User deleted successfully"}


@router.post(
    "/products",
    status_code=status.HTTP_201_CREATED,
)
def add_product(
    data: ProductCreate,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    try:
        connection.execute(
            insert(products).values(
                id=data.id,
                name=data.name,
            )
        )
        connection.commit()

        return {
            "message": "Product created successfully",
            "product": data.model_dump(),
        }

    except IntegrityError:
        handle_integrity_error(
            connection,
            "Product ID or name already exists",
        )


@router.get("/products")
def get_products(
    connection=Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = connection.execute(
        select(products).order_by(products.c.id)
    ).mappings().all()

    return {"products": [dict(row) for row in result]}


@router.put("/products/{product_id}")
def update_product(
    product_id: int,
    data: ProductCreate,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    if product_id != data.id:
        raise HTTPException(
            400,
            "The product ID in the URL and body must match",
        )

    result = connection.execute(
        update(products)
        .where(products.c.id == product_id)
        .values(name=data.name)
    )

    if result.rowcount == 0:
        raise HTTPException(404, "Product not found")

    try:
        connection.commit()
    except IntegrityError:
        handle_integrity_error(
            connection,
            "Product name already exists",
        )

    return {"message": "Product updated successfully"}


@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    try:
        result = connection.execute(
            delete(products).where(
                products.c.id == product_id
            )
        )

        if result.rowcount == 0:
            raise HTTPException(404, "Product not found")

        connection.commit()

        return {"message": "Product deleted successfully"}

    except IntegrityError:
        handle_integrity_error(
            connection,
            "This product is already used in weighment records",
        )


# --------------------------------------------------
# SUPPLIERS
# --------------------------------------------------

@router.post(
    "/suppliers",
    status_code=status.HTTP_201_CREATED,
)
def add_supplier(
    data: SupplierCreate,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    try:
        connection.execute(
            insert(suppliers).values(
                id=data.id,
                name=data.name,
            )
        )
        connection.commit()

        return {
            "message": "Supplier created successfully",
            "supplier": data.model_dump(),
        }

    except IntegrityError:
        handle_integrity_error(
            connection,
            "Supplier ID already exists",
        )


@router.get("/suppliers")
def get_suppliers(
    connection=Depends(get_db),
    current_user=Depends(get_current_user),
):
    result = connection.execute(
        select(suppliers).order_by(suppliers.c.name)
    ).mappings().all()

    return {"suppliers": [dict(row) for row in result]}


@router.put("/suppliers/{supplier_id}")
def update_supplier(
    supplier_id: str,
    data: SupplierCreate,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    if supplier_id != data.id:
        raise HTTPException(
            400,
            "The supplier ID in the URL and body must match",
        )

    result = connection.execute(
        update(suppliers)
        .where(suppliers.c.id == supplier_id)
        .values(name=data.name)
    )

    if result.rowcount == 0:
        raise HTTPException(404, "Supplier not found")

    connection.commit()

    return {"message": "Supplier updated successfully"}


@router.delete("/suppliers/{supplier_id}")
def delete_supplier(
    supplier_id: str,
    connection=Depends(get_db),
    admin=Depends(require_admin),
):
    try:
        result = connection.execute(
            delete(suppliers).where(
                suppliers.c.id == supplier_id
            )
        )

        if result.rowcount == 0:
            raise HTTPException(404, "Supplier not found")

        connection.commit()

        return {"message": "Supplier deleted successfully"}

    except IntegrityError:
        handle_integrity_error(
            connection,
            "This supplier is already used in weighment records",
        )


@router.post(
    "/records/first-weight",
    status_code=status.HTTP_201_CREATED,
)
def first_weight(
    data: FirstWeightRequest,
    connection=Depends(get_db),
    current_user=Depends(get_current_user),
):
    product = connection.execute(
        select(products.c.id).where(
            products.c.id == data.product_id
        )
    ).first()

    supplier = connection.execute(
        select(suppliers.c.id).where(
            suppliers.c.id == data.supplier_id
        )
    ).first()

    if product is None:
        raise HTTPException(404, "Product not found")

    if supplier is None:
        raise HTTPException(404, "Supplier not found")

    ticket_number = (
        "WB-" + datetime.now(timezone.utc).strftime("%Y%m%d")
        + "-" + uuid4().hex[:8].upper()
    )

    try:
        result = connection.execute(
            insert(records).values(
                product_id=data.product_id,
                supplier_id=data.supplier_id,
                tare_weight=data.tare_weight,
                gross_weight=None,
                net_weight=None,
                date_time=datetime.now(timezone.utc),
                ticket_number=ticket_number,
                status="PENDING",
            )
        )

        connection.commit()

        record_id = result.inserted_primary_key[0]

        return {
            "message": "First weighment saved successfully",
            "record_id": record_id,
            "ticket_number": ticket_number,
            "tare_weight": data.tare_weight,
            "status": "PENDING",
        }

    except IntegrityError:
        handle_integrity_error(
            connection,
            "Unable to create weighment record",
        )


@router.put("/records/{ticket_number}/second-weight")
def second_weight(
    ticket_number: str,
    data: SecondWeightRequest,
    connection=Depends(get_db),
    current_user=Depends(get_current_user),
):
    record = connection.execute(
        select(records).where(
            records.c.ticket_number == ticket_number
        )
    ).mappings().first()

    if record is None:
        raise HTTPException(
            404,
            "Weighment ticket not found",
        )

    if record["status"] == "COMPLETED":
        raise HTTPException(
            409,
            "This ticket has already been completed",
        )

    net_weight = data.gross_weight - record["tare_weight"]

    if net_weight < 0:
        raise HTTPException(
            400,
            "Gross weight cannot be less than tare weight",
        )

    connection.execute(
        update(records)
        .where(records.c.ticket_number == ticket_number)
        .values(
            gross_weight=data.gross_weight,
            net_weight=net_weight,
            status="COMPLETED",
        )
    )

    connection.commit()

    return {
        "message": "Second weighment completed successfully",
        "ticket_number": ticket_number,
        "tare_weight": record["tare_weight"],
        "gross_weight": data.gross_weight,
        "net_weight": net_weight,
        "status": "COMPLETED",
    }


@router.get("/records")
def get_records(
    status_filter: str | None = None,
    ticket_number: str | None = None,
    connection=Depends(get_db),
    current_user=Depends(get_current_user),
):
    query = select(records).order_by(
        records.c.date_time.desc()
    )

    if status_filter:
        normalized = status_filter.upper()

        if normalized not in {"PENDING", "COMPLETED"}:
            raise HTTPException(
                400,
                "Status must be PENDING or COMPLETED",
            )

        query = query.where(
            records.c.status == normalized
        )

    if ticket_number:
        query = query.where(
            records.c.ticket_number == ticket_number
        )

    result = connection.execute(query).mappings().all()

    return {"records": [dict(row) for row in result]}


@router.get("/records/{ticket_number}")
def get_record(
    ticket_number: str,
    connection=Depends(get_db),
    current_user=Depends(get_current_user),
):
    record = connection.execute(
        select(records).where(
            records.c.ticket_number == ticket_number
        )
    ).mappings().first()

    if record is None:
        raise HTTPException(404, "Record not found")

    return dict(record)

@router.get("/dashboard")
def dashboard(
    connection=Depends(get_db),
    current_user=Depends(get_current_user),
):
    total_records = connection.execute(
        select(func.count()).select_from(records)
    ).scalar_one()

    pending_records = connection.execute(
        select(func.count())
        .select_from(records)
        .where(records.c.status == "PENDING")
    ).scalar_one()

    completed_records = connection.execute(
        select(func.count())
        .select_from(records)
        .where(records.c.status == "COMPLETED")
    ).scalar_one()

    total_net_weight = connection.execute(
        select(func.coalesce(func.sum(records.c.net_weight), 0))
    ).scalar_one()

    return {
        "total_records": total_records,
        "pending_records": pending_records,
        "completed_records": completed_records,
        "total_net_weight": total_net_weight,
    }
