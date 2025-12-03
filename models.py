from sqlalchemy import Boolean, String, Integer, Column, Date, Time, Float, Numeric, text, LargeBinary, TIMESTAMP, JSON
from database import Base
from datetime import datetime
import pytz
from sqlalchemy.sql import func


# class User(Base):
#     __tablename__ = 'User'

#     id = Column(Integer, primary_key=True, index=True, autoincrement=True)
#     name = Column(String)
#     username = Column(String)
#     password = Column(String)
#     role = Column(String)
#     employee_no = Column(String)
#     session_token = Column(String(255))
#     assign_mission = Column(Integer, nullable= True, unique = True)
#     status = Column(Boolean)

class Vehicle(Base):

    __tablename__ = 'Vehicle'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)
    ip_address = Column(String, unique=True, nullable=False)
    assign_mission = Column(Integer, unique=True, nullable=True)
    state = Column(Integer, default=0)
    mode = Column(String, nullable=True)
    battery = Column(Integer, default=0)
    velocity = Column(Float, default=0.00)
    location = Column(String, default="0,0,0")
    orientation = Column(String, default="0,0,0,0")
    node = Column(String, nullable=True)
    init_state = Column(Boolean, nullable=True)
    init_pose = Column(String, nullable=True)
    map_name = Column(String, default="floor1")


class Error(Base):

    __tablename__ = 'Error'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(String, nullable=False)


class Alarm(Base):

    __tablename__ = 'Alarm'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    vehicle_name = Column(String, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())



class Path(Base):

    __tablename__ = 'Path'

    id = Column(Integer, primary_key=True, nullable=False, autoincrement=True)
    name = Column(String, nullable=False)
    path_data = Column(LargeBinary, nullable=False)
    reserved = Column(String, nullable=True)
    released = Column(String, nullable=True)
    from_node = Column(String, nullable=False)
    to_node = Column(String, nullable=False)
    path_weight = Column(Integer, nullable=False)
    distance = Column(Float, nullable=False)
    map_name = Column(String, nullable=False)
    enable = Column(Boolean, nullable=False)


class Map(Base):

    __tablename__ = "Map"
    id = Column(Integer, primary_key=True, index=True)
    map_name = Column(String, nullable=False)
    map_image = Column(LargeBinary, nullable=False)
    map_image_ori = Column(LargeBinary, nullable=True)
    map_image_mod = Column(JSON, nullable=True)
    map_metadata = Column(LargeBinary, nullable=False)  
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    origin = Column(String, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())


class Node(Base):

    __tablename__ = 'Node'
    id = Column(Integer, primary_key=True, index=True)
    node_name = Column(String, nullable=False)
    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)
    yaw = Column(Float, nullable=False)
    map_name = Column(String, nullable=False)
    reserved_by = Column(String, nullable=True)

class Mission(Base):

    __tablename__ = 'Mission'

    id = Column(Integer, primary_key=True, nullable=False, autoincrement=True)
    location = Column(String, nullable=False)
    position = Column(String, nullable=False)
    status = Column(Integer, nullable=True, default=0)
    assign_vehicle = Column(String, nullable=True)
    task_type = Column(String, nullable=True)
# class Alarm(Base):

#     __tablename__ = 'Alarm'

#     id = Column(Integer, primary_key=True, nullable=False, autoincrement=True)
#     name = Column(String, nullable=False)
#     error_type = Column(Integer, nullable=False)
#     status_code = Column(Integer, nullable=False)
#     description = Column(String, nullable=False)
#     location = Column(String, nullable=False)
#     map_name = Column(String, nullable=False)
#     posted_time = Column(String, nullable=False)



