from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker


engine = create_engine("postgresql://postgres:root@localhost/dd_demo", echo=False, pool_size=50, max_overflow=30, pool_timeout=60)

Base = declarative_base()

SessionLocal = sessionmaker(bind = engine)