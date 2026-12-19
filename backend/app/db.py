import os
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
import pandas as pd

load_dotenv()

pool = ConnectionPool(
    os.environ["DATABASE_URL"],
    min_size=1,
    max_size=5,
    configure=register_vector,
    kwargs={"row_factory": dict_row},
)


def similar_products(product_id, category=None, color=None, gender=None,
                     usage=None, limit=10):
    where, params = ["p.id <> %s"], [product_id]
    if category:
        where.append("lower(p.category) = lower(%s)")
        params.append(category)
    if color:
        where.append("lower(p.color) = lower(%s)")
        params.append(color)
    if gender:
        where.append("p.gender in (%s, 'Unisex')")
        params.append(gender)
    if usage:
        where.append("lower(p.usage) = lower(%s)")
        params.append(usage)

    sql = f"""
        select p.id, p.name, p.category, p.color, p.gender, p.usage, p.image_url,
               round((1 - (p.embedding <=> q.embedding))::numeric, 4) as score
        from products p,
             (select embedding from products where id = %s) q
        where {" and ".join(where)}
        order by p.embedding <=> q.embedding
        limit %s
    """
    with pool.connection() as conn:
        return conn.execute(sql, [product_id, *params, limit]).fetchall()


def load_catalog() -> pd.DataFrame:
        with pool.connection() as conn:
            rows = conn.execute(
            "select id, name, gender, category, article_type, color, season, usage, image_url from products"
        ).fetchall()
        return pd.DataFrame(rows)