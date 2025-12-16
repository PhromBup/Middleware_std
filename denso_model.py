# Import DB Modules
from sqlalchemy import MetaData, ForeignKey, String, Boolean, Integer, Column, Text, Float, DateTime, Interval, Table
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from sqlalchemy.sql.expression import null
from sqlalchemy.orm import relationship, backref
from typing import Optional
from db.database import Base

# --- association table: user <-> role ---
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("username", String, ForeignKey("users.username", ondelete="CASCADE"), primary_key=True),
    Column("rolename", String, ForeignKey("roles.name", ondelete="CASCADE"), primary_key=True),
)

class Action(Base):	
	__tablename__ = 'actions'
	name = Column(String(255), primary_key = True, nullable = False)
	vars = Column(JSONB, nullable = False)

class Action_Template(Base):	
	__tablename__ = 'action_templates'
	name = Column(String(255), primary_key = True, nullable = False)
	from_node = Column(String(255), nullable = False)
	to_node = Column(String(255), nullable = False)
	parameter = Column(JSONB, nullable = True)


class User(Base):	#/
	__tablename__ = 'users'
	name = Column(String(255), nullable = False)
	username = Column(String(255),primary_key = True, nullable = False, unique = True)
	password = Column(String(255), nullable = False)
	employee_no = Column(String(255), nullable = False, unique = True)
	role = Column(String(255), nullable = False)
	access_token = Column(String(255), nullable = True)
	status = Column(Boolean, nullable = False, default = False)
	roles = relationship("Role", secondary=user_roles, back_populates="users")

class Role(Base):	
	__tablename__ = 'roles'
	name = Column(String(255),primary_key = True, unique=True, nullable = False)
	operation = Column(Boolean, nullable = False, default = False)
	view = Column(Boolean, nullable = False, default = False)
	management = Column(Boolean, nullable = False, default = False)
	users = relationship("User", secondary=user_roles, back_populates="roles")
	

class Vehicle(Base):	#/
	__tablename__ = 'vehicles'
	name = Column(String(255), primary_key = True, nullable = False, unique = True)
	model = Column(String(255), nullable = False, default = "differential")
	ip_address = Column(String(255), nullable = False, unique = True)
	port = Column(String(255), nullable = False, default = "5000")
	mission_id = Column(Integer, ForeignKey('missions.id'), nullable = True, default = None)
	connected = Column(Boolean, nullable = False, default = False)	# False:offline, True:online,
	state = Column(Integer, nullable = False, default = 0)	# 2:init, 3:standby 4:reserving, 5:leaving, 6:running, 7:approaching, 8:reached, 9:waiting
	mode = Column(String(255), nullable = False, default = "MANUAL")
	safety_state = Column(Boolean, nullable = False, default = False)
	pause_state = Column(Boolean, nullable = False, default = False)
	alarm_state = Column(Boolean, nullable = False, default = False)
	emergency_state = Column(Boolean, nullable = False, default = False)
	battery = Column(Integer, nullable = False, default = 0)
	coordinate = Column(ARRAY(Float), nullable = False, default = [0.0, 0.0, 0.0])
	map = Column(String(255), nullable = True)
	velocity = Column(Float, nullable = False, default = 0)
	current_node = Column(ARRAY(String), nullable = True)
	home = Column(String(255), nullable = False, unique = True)
	alarms = relationship("Alarm", back_populates="vehicle")	# Relationship
	parameters = relationship("VehicleParameter", back_populates="vehicle", cascade="all, delete")

class VehicleParameter(Base):	#/
	__tablename__ = "vehicle_parameters"
	id = Column(Integer, primary_key=True)
	vehicle_name = Column(String, ForeignKey("vehicles.name"), nullable=False)
	battery_min_threshold = Column(Float, default=20.0)
	battery_max_threshold = Column(Float, default=95.0)
	warning_threshold = Column(Float, default=30.0)
	max_velocity = Column(Float, nullable = False, default = 1.0)	# m/s
	max_steer = Column(Float, nullable = False, default = 90.0)
	turning_radius = Column(Float, nullable = False, default = 0.3)
	vehicle = relationship("Vehicle", back_populates="parameters")

class BatteryInfo(Base):	#/
	__tablename__ = 'batteryinfo'
	id = Column(Integer, primary_key = True, index=True, autoincrement=True, unique=True)
	cells_battery = Column(ARRAY(Float), nullable = False)
	cells_resistance = Column(ARRAY(Float), nullable = False)
	voltage_battery = Column(Float, nullable = False)
	battery_level = Column(Integer, nullable = False)
	current = Column(Float, nullable = False)
	battery_temp = Column(ARRAY(Float), nullable = False)
	vehicle_name = Column(String(255), ForeignKey('vehicles.name'), nullable = False)
	timestamp = Column(DateTime(timezone=True), nullable = True)
	epoch_timestamp = Column(Float, nullable = True)

class Mission(Base):	#/
	__tablename__ = 'missions'
	id = Column(Integer, primary_key = True, index=True, autoincrement=True, unique=True)
	requester = Column(String(255), ForeignKey('users.username'), nullable = False)
	mission_type = Column(Integer, nullable = False)	# 0:point to point, 1:point to multiple point, 2:loop
	priority = Column(Integer, nullable = False, default = 0)	# Higher number means higher priority(0:no priority, 1:low, 2:medium, 3:high)
	stations = Column(ARRAY(String), nullable = False)
	nodes = Column(JSONB, nullable = True)
	passed_nodes = Column(ARRAY(String), nullable = True)
	remaining_nodes = Column(JSONB, nullable = True)
	stations_idx = Column(ARRAY(Integer), nullable = True)
	current_node_idx = Column(Integer, nullable = True, default = 1)
	status = Column(Integer, nullable = False, default = 0)
	transport_state = Column(Integer, nullable = False, default = 0)	#1:for waiting (the payload is waiting at the pickup location), 2:for picked up (the payload has been picked up), 3:for delivered.(the payload has been delivered at target location), 4:for withdrawn (the payload has been discarded).
	vehicle_name = Column(String(255), ForeignKey('vehicles.name'), nullable = True)
	timestamp = Column(DateTime(timezone=True), nullable = False)
	dispatch_time = Column(DateTime(timezone=True), nullable = True)
	arriving_time = Column(DateTime(timezone=True), nullable = True)
	duration = Column(Interval, nullable = True)

class Node(Base):	#/
	__tablename__ = 'nodes'
	name = Column(String(255), primary_key = True, nullable = False, unique = True)
	tag_id = Column(Integer, nullable = True, unique = True)
	description = Column(String(255), nullable = True)
	node_type = Column(String(255), nullable = True)
	coordinate = Column(ARRAY(Float), nullable = False, default = [0.0, 0.0, 0.0])
	reserved_by = Column(String(255), nullable = True)
	map = Column(String(255), nullable = False)

class Path(Base):	#/
	__tablename__ = 'paths'
	id = Column(Integer, primary_key = True, index=True, autoincrement=True, unique=True)
	from_node = Column(String(255), nullable = False)
	to_node = Column(String(255), nullable = True)
	mode = Column(String(255), nullable = False, default ="nav")
	path_type = Column(String(255), nullable = True)
	reserve = Column(String(255), nullable = True)
	release = Column(String(255), nullable = True)
	is_bidirectional = Column(Boolean, nullable = False, default = False)
	out_angle = Column(Float, nullable = False, default = 0.0)
	in_angle = Column(Float, nullable = False, default = 0.0)
	out_offset = Column(Float, nullable = False, default = 0.0)
	in_offset = Column(Float, nullable = False, default = 0.0)
	path_points = Column(JSONB, nullable = True)
	path_weight = Column(Integer, nullable = False, default = 1)

class Report(Base):	#
	__tablename__ = 'reports'
	id = Column(Integer, primary_key = True, index=True, autoincrement=True)
	case = Column(String(255), nullable = False)
	coordinate = Column(String(255), nullable = False, default = "0, 0, 0")
	velocity = Column(Float, nullable = False)
	score = Column(Float, nullable = False)
	latency = Column(Float, nullable = False)
	vehicle_name = Column(String(255), ForeignKey('vehicles.name'), nullable = False)
	timestamp = Column(DateTime(timezone=True), nullable = False)

class Alarm(Base):	#//
	__tablename__ = 'alarms'
	id = Column(Integer, primary_key = True, index=True, autoincrement=True, unique=True)
	code = Column(String, nullable = False)
	description = Column(String, nullable = False)
	vehicle_name = Column(String, ForeignKey('vehicles.name'), nullable = True)	# Keep relational link
	vehicle_data = Column(JSONB, nullable=True)  # store extra JSON info
	timestamp = Column(DateTime(timezone=True), nullable = False)
	vehicle = relationship("Vehicle", back_populates="alarms")	# Relationship

class Error(Base):	#/
	__tablename__ = 'errors'
	code = Column(String, primary_key = True, nullable = False, unique=True)
	description = Column(String, nullable = False)

class RfidTag(Base):	#/
	__tablename__ = 'rfid_tags'
	id = Column(Integer, primary_key = True, index=True, autoincrement=True, unique=True)
	tag_data = Column(Integer, nullable = False, unique = True)	#tag_data from rfid tag >> 1-65535
	agv_direction = Column(Integer, nullable = False, default = 0)	#0:forward, 1:reverse
	end_station = Column(Integer, nullable = False)	#1-40 >> clear stationQ and load station, 41 >> end station and load next stationQ, 42 at home station
	speed_set = Column(Integer, nullable = False)	#1-7 >> speed level
	stop_mode = Column(ARRAY(Integer), nullable = False)	#stop mode, pause time, 0,000000 -> pause time 1-99999 sec.
	pinset1 = Column(ARRAY(Integer), nullable = False)	#pinset1, time1 --> 1,0 >> up, 2,0 >> down, 3,0 >> up after stop, 4,0 >> down after stop
	pinset2 = Column(ARRAY(Integer), nullable = False)	#pinset2, time2
	area_a = Column(Integer, nullable = False)	#area a-->1-31 area select
	area_b = Column(Integer, nullable = False)	#area b-->1-31 area select
	turn_right = Column(Integer, nullable = False, default = 2)	#1:Enable, 2:Disable
	option_output = Column(String, nullable = False, default = "00")	#00-FF-->data to output
	TF = Column(ARRAY(Integer), nullable = False, default = [0,0,0])	#TF_J(Junction)-->1-255, TF_M(Mode)-->1 IN/2->OUT, TF_N(IN-OUT No.)-->1-6
	reference_node = Column(Integer, nullable = False)	#reference point (node name)

