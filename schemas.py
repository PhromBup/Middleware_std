from pydantic import BaseModel, Field,  condecimal, root_validator
from typing import Optional,Union, AnyStr, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Vehicle(BaseModel):
    id: int
    name: str
    ip_address: str
    assign_mission: Optional[int] = None
    state: int
    battery: int
    location: str
    node: str
    home: str
    map_name: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class ChangeModeVehicle(BaseModel):
    mode: str
    
    class Config():
        orm_mode = True


    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values



class UpdateMapData(BaseModel):
    width: int
    height: int
    origin: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class UpdateVehicle(BaseModel):
    name: str
    ip_address: str
    assign_mission: Optional[int] = None
    state: int
    battery: Optional[int] = None
    velocity: float
    location:  Optional[str] = None
    orientation: Optional[str] = None
    node: Optional[str] = None
    home: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class UpdateMapVehicle(BaseModel):
    map_name: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class UpdateNodeVehicle(BaseModel):
    node: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class UpdateStateVehicle(BaseModel):
    name: str
    state: int

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
        
class UpdatePosandVel(BaseModel):
    velocity: float
    location: str
    orientation: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values

class UpdateBatt(BaseModel):
    batt: float

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values

class CreateVehicle(BaseModel):
    name:str
    ip_address: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values


class SendGoal(BaseModel):
    x: str
    y: str
    yaw: str

    class Config:
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values

# class SendGoal(BaseModel):
#     x: float
#     y: float
#     yaw: float


#     class Config():
#         orm_mode = True
        
class SendNode(BaseModel):
    node_name: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values

          
class SendPath(BaseModel):
    path_name: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class Mission(BaseModel):
    id: int
    position: str
    path: str
    location: str 
    status: int
    vehicle_assign: str
    timestamp_start: str
    timestamp_end: str
    duration: str
    mileage: float
    task_type: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class Node(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = None
    x: Optional[float] = None
    y: Optional[float] = None
    yaw: Optional[float] = None
    map_name: Optional[str] = None
    reserved_by : Optional[str] = None


    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class CreateNode(BaseModel):
    node_name: Optional[str] = None
    x: Optional[float] = None
    y: Optional[float] = None
    yaw: Optional[float] = None
    map_name: Optional[str] = None


    class Config():
        orm_mode = True

    # @root_validator(pre=True)
    # def validate_fields(cls, values):
    #     for field_name, field_value in values.items():
    #         field_type = cls.__annotations__.get(field_name)
    #         if not isinstance(field_value, field_type):
    #             logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
    #             raise ValueError(f"{field_name} must be of type {field_type.__name__}")
    #     return values
class UpdateNodeName(BaseModel):
    node_name: str

    class Config():
        orm_mode = True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class InitData(BaseModel):

    x: str
    y: str
    yaw: str

    class Config():
        orm_mode = True


    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class UpdateMap(BaseModel):
    map_name: str

    class Config():
        orm_mode = True
    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class Mod(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int
    size: int
    isErase: Optional[bool] = False

    class Config():
        orm_mode: True
    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class ListMod(BaseModel):
    List[Mod]

    class Config():
        orm_mode: True

    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
class UploadPath(BaseModel):
    name: str
    from_node: str
    to_node: str
    distance: float
    map_name: str

    class Config():
        orm_mode: True
        
    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values  


class CreateError(BaseModel):
    name: str
    description: str

    class Config():
        orm_mode: True
        
    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
    

class CreateAlarm(BaseModel):
    name: str
    vehicle_name: str

    class Config():
        orm_mode: True
        
    @root_validator(pre=True)
    def validate_fields(cls, values):
        for field_name, field_value in values.items():
            field_type = cls.__annotations__.get(field_name)
            if not isinstance(field_value, field_type):
                logger.error(f"Validation error: {field_name} must be of type {field_type.__name__}")
                raise ValueError(f"{field_name} must be of type {field_type.__name__}")
        return values
