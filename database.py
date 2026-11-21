import os
from dotenv import load_dotenv
from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
)

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./weight_bridge.db"
)

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite")
    else {},
    pool_pre_ping=True,
)

metadata = MetaData()

products = Table(
    "products",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(120), nullable=False, unique=True),
)

suppliers = Table(
    "suppliers",
    metadata,
    Column("id", String(50), primary_key=True),
    Column("name", String(120), nullable=False),
)

users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("f_name", String(80), nullable=False),
    Column("l_name", String(80), nullable=False),
    Column("username", String(80), nullable=False, unique=True),
    Column("password", String(255), nullable=False),
    Column("role", String(20), nullable=False),
)

records = Table(
    "records",
    metadata,
    Column("id", Integer, primary_key=True),
    Column(
        "product_id",
        Integer,
        ForeignKey("products.id"),
        nullable=False,
    ),
    Column(
        "supplier_id",
        String(50),
        ForeignKey("suppliers.id"),
        nullable=False,
    ),
    Column("tare_weight", Float, nullable=False),
    Column("gross_weight", Float, nullable=True),
    Column("net_weight", Float, nullable=True),
    Column("date_time", DateTime, nullable=False),
    Column("ticket_number", String(50), nullable=False, unique=True),
    Column("status", String(20), nullable=False),
    CheckConstraint(
        "tare_weight >= 0",
        name="check_tare_nonnegative",
    ),
    CheckConstraint(
        "gross_weight IS NULL OR gross_weight >= 0",
        name="check_gross_nonnegative",
    ),
    CheckConstraint(
        "net_weight IS NULL OR net_weight >= 0",
        name="check_net_nonnegative",
    ),
)


def init_db():
    metadata.create_all(bind=engine)


def get_db():
    with engine.connect() as connection:
        yield connection
