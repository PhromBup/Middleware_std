from fastapi import APIRouter, Depends, Request, Body
from pydantic import BaseModel
from typing import List
import models
import schemas
import dependencies
import json
from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
import requests

from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, and_
from typing import List

import numpy as np
from PIL import Image
import base64
import io

import sys
import traceback
import configparser
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

config = configparser.ConfigParser()


# config.read('/home/kim/nhealth/scripts/config.ini')	
config.read('/home/softwarepk/ros2_ws/src/middleware/middleware/config.ini')

# config.read('C:\\Users\\SCG\\Desktop\\pathfinder\\scripts\\config.ini')	#Windows
main_server_ip = config['DEFAULT']['mainserver_ip']
main_server_port = config['DEFAULT']['mainserver_port']
ngrok_ip = config['DEFAULT']['ngrok_ip']
robot_server_ip = config['DEFAULT']['robotserver_ip']
robot_server_port = config['DEFAULT']['robotserver_port']

get_db = dependencies.get_db
force_log_out = dependencies.force_log_out

def parse_pgm(binary_data):

    # Ensure the PGM file starts with 'P5' (indicating binary grayscale)
    if binary_data.startswith(b'P5'):
        flag_P = 'P5' 
        flag = True
        # raise ValueError("Not a valid PGM file (must start with P5).")
    elif binary_data.startswith(b'P2'):
        flag_P = 'P2'
        flag = True
    else:
        flag = False

    if flag == False:
        raise ValueError("Not a valid PGM file (must start with P5 and P2).")
    
    if flag_P == 'P5':

        # Split the header and image data
        header_end_idx = binary_data.index(b'\n255\n') + len(b'\n255\n')
        header_data = binary_data[:header_end_idx].decode('ascii')

        # Extract width and height from the header
        header_parts = header_data.splitlines()
        width, height = map(int, header_parts[2].split())

        # Extract the max pixel value (should be 255 for 8-bit)
        maxval = int(header_parts[3])
        if maxval != 255:
            raise ValueError("Only 8-bit PGM (maxval 255) is supported.")

        # Get the binary image data starting right after the header
        image_data = binary_data[header_end_idx:]

    elif flag_P == 'P2':
        binary_data = binary_data.decode('ascii')
    
        # Split lines and ignore comments
        lines = binary_data.splitlines()
        lines = [line for line in lines if not line.startswith('#')]
    
        # Extract header information
        header_data = lines[0]
        width, height = map(int, lines[1].split())
        maxval = int(lines[2])
        
        # Extract pixel values from remaining lines
        pixel_data = []
        for line in lines[3:]:
            pixel_data.extend(map(int, line.split()))
        
        # Convert pixel data to a NumPy array
        image_data = np.array(pixel_data, dtype=np.uint8)
        image_data = image_data.reshape((height, width))

    return header_data, width, height, maxval, image_data

# def parse_pgm(binary_data):
#     # Ensure the PGM file starts with 'P5' (binary grayscale) or 'P2' (ASCII grayscale)
#     if binary_data.startswith(b'P5'):
#         format_type = 'P5'
#     elif binary_data.startswith(b'P2'):
#         format_type = 'P2'
#     else:
#         raise ValueError("Not a valid PGM file (must start with P5 or P2).")
    
#     if format_type == 'P5':
#         # Parse binary P5 format
#         header_end_idx = binary_data.index(b'\n255\n') + len(b'\n255\n')
#         header_data = binary_data[:header_end_idx].decode('ascii')
        
#         # Extract width and height from the header
#         header_parts = header_data.splitlines()
#         if len(header_parts) < 3 or len(header_parts[2].split()) != 2:
#             raise ValueError("PGM header is malformed or missing width and height information.")
        
#         width, height = map(int, header_parts[2].split())
        
#         # Extract max pixel value and check for 8-bit
#         maxval = int(header_parts[3])
#         if maxval != 255:
#             raise ValueError("Only 8-bit PGM (maxval 255) is supported.")
        
#         # Get the binary image data starting right after the header
#         image_data = np.frombuffer(binary_data[header_end_idx:], dtype=np.uint8)
#         image_data = image_data.reshape((height, width))

#     elif format_type == 'P2':
#         # Parse ASCII P2 format
#         binary_data = binary_data.decode('ascii')
        
#         # Split lines, ignore comments
#         lines = [line for line in binary_data.splitlines() if not line.startswith('#')]
        
#         # Extract width, height, and maxval
#         if len(lines) < 3:
#             raise ValueError("PGM header is malformed or missing width, height, or maxval information.")
        
#         width, height = map(int, lines[1].split())
#         maxval = int(lines[2])
        
#         # Extract pixel values and convert to NumPy array
#         pixel_data = [int(value) for line in lines[3:] for value in line.split()]
#         image_data = np.array(pixel_data, dtype=np.uint8)
#         image_data = image_data.reshape((height, width))

#     return header_data, width, height, maxval, image_data

router = APIRouter(
	prefix="/vehicle",
    tags=["Vehicle"],
    # dependencies=[Depends(dependencies.get_db)],
    responses={404: {"message": "Endpoint Not found"}}
)


@router.get('/get_vehicle', status_code=200)
def get_vehicle(request:Request, db: Session = Depends(get_db)):
    try:

        db_vehicle = db.query(models.Vehicle).all()

        if db_vehicle == []:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        return db_vehicle
    
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.get('/get_state/{vehicle_name}', status_code=200)
def get_state(request:Request, vehicle_name: str, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})

        state = db_vehicle.state

        return {'message':'Get State successful', 'info': state}
    
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.get('/get_mode/{vehicle_name}', status_code=200)
def get_mode(request:Request, vehicle_name: str, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})

        mode = db_vehicle.mode

        return {'message':'Get Mode successful', 'info': mode}
    
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.get('/current_map/{vehicle_name}', status_code=200)
def get_current_map(request:Request, vehicle_name: str, db: Session = Depends(get_db)):

    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message','Vehicle not found'})
        
        current_map = db_vehicle.map_name
        # print(current_map)

        db_map = db.query(models.Map).filter(models.Map.map_name == current_map).one_or_none()

        if db_map is None:
            return JSONResponse(status_code=404, content={'message','Map not found'})
        # print(db_map.map_image)
        header, width, height, maxval, image_data = parse_pgm(db_map.map_image)

            # print(width, height)
        image_array = np.frombuffer(image_data, dtype=np.uint8)

        image_array = image_array.reshape((height, width))

        image = Image.fromarray(image_array, mode='L')


        # resized_image = image.resize((100, 100))

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)

        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        # result_url = f'http://{main_server_ip}:{main_server_port}/map/map_name_as_image/{current_map}'
        
        # result_url = f'{ngrok_ip}/map/map_name_as_image/{current_map}'

        data_ori = db_map.origin.split(',') 

        info_json = {
            'map_name': db_map.map_name,
            'width': db_map.width,
            'height': db_map.height,
            'origin':{'x': float(data_ori[0]),'y': float(data_ori[1]),'z': float(data_ori[2])},
            'resolution': float(data_ori[3])
        }


        return {'current_map':image_base64, 'info': info_json}



    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.get('/get_vehicle_name/{vehicle_name}', status_code=200)
def get_vehicle_by_name(request: Request, vehicle_name: str, db :Session = Depends(get_db)):

    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        return db_vehicle

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.put('/update_state/{vehicle_name}',status_code=201)
def update_state_vehicle(request: Request, vehicle_name: str, state_data: schemas.UpdateStateVehicle, db :Session = Depends(get_db)):

    try:

        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        db_vehicle.state = state_data.state

        try:
            db.commit()
            return {'message':'Update Vehicle State Successful'}
        except Exception as e:
            db.rollback()
            print(e)

        finally:
            db.close()
        

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.put('/update_node/{vehicle_name}',status_code=201)
def update_state_vehicle(request: Request, vehicle_name: str, node_data: schemas.UpdateNodeVehicle, db :Session = Depends(get_db)):

    try:

        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        db_vehicle.node = node_data.node

        try:
            db.commit()
            return {'message':'Update Vehicle State Successful'}
        except Exception as e:
            db.rollback()
            print(e)

        finally:
            db.close()
        

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.put('/update_map/{vehicle_name}',status_code=201)
def update_map_vehicle(request: Request, vehicle_name: str, map_data: schemas.UpdateMapVehicle, db :Session = Depends(get_db)):

    try:

        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        db_vehicle.map_name = map_data.map_name

        try:
            db.commit()
            trigger_url = f'http://{robot_server_ip}:{robot_server_port}/trigger_update'
            trigger_map_update = requests.post(trigger_url)
            print(trigger_map_update.status_code)
            return {'message':'Update Vehicle Map Successful'}
        except Exception as e:
            db.rollback()
            print(e)

        finally:
            db.close()
        

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.put('/initial_pose/{vehicle_name}', status_code=201)
def init_pose(request: Request, vehicle_name: str, init_data: schemas.InitData, db: Session = Depends(get_db)):
    try:

        db_init = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_init is None:
            return JSONResponse(status_code=404, content={'message': 'Vehicle not found'})
        
        if db_init.state == 1 or db_init.state == 2:
        
            pose = str(init_data.x) + ',' + str(init_data.y) + ',' + str(init_data.yaw)
            
            db_init.init_pose = pose

            try:
                db.commit()
                return {'message': 'init successful'}
            except Exception as e:
                db.rollback()
                print(e)
            finally:
                db.close()
                
        else:
            return JSONResponse(status_code=500, content={'message': 'Cannot init in this state'})

        
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.put('/after_init/{vehicle_name}/{data}', status_code=201)
def update_after_init(request: Request, vehicle_name: str, data: bool, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message': 'Vehicle not found'})
        
        db_vehicle.init_state = data
        db_vehicle.init_pose = None

        try:
            db.commit()
            return {'message': 'Clear Successful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()


    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.get('/initial_data/{vehicle_name}', status_code=200)
def get_init_data(request: Request, vehicle_name: str, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message': 'Vehicle not found'})
        
        init_data = {'state': db_vehicle.init_state,
                     'pose': db_vehicle.init_pose}
        
        return init_data


    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.post('/create_vehicle', status_code=201)
def create_vehicle(request: Request,vehicle_data: schemas.CreateVehicle, db :Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_data.name).one_or_none()

        if db_vehicle is not None:
             return JSONResponse(status_code=404, content={'message':f'Vehicle {vehicle_data.name} has been used'})
        
        new_vehicle = models.Vehicle(
            name = vehicle_data.name,
            ip_address = vehicle_data.ip_address,
        )

        db.add(new_vehicle)

        try:
            db.commit()
            db.refresh(new_vehicle)
            return {'message':'Create Vehicle Successful'}
        
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.put('/change_mode/{vehicle_name}', status_code=201)
def change_mode_vehicle(request: Request, vehicle_name: str, mode_data: schemas.ChangeModeVehicle, db: Session = Depends(get_db)):
    try:

        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        data_mode = mode_data.mode
        
        db_vehicle.mode = data_mode

        # db.commit()
        # return {'message': f'Change mode to {mode_data.mode} successful'}

        try:
            db.commit()
            return {'message': f'Change mode to {mode_data.mode} successful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.get('/get_mode/{vehicle_name}', status_code=200)
def get_mode_vehicle(request: Request, vehicle_name: str, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        mode = db_vehicle.mode
        
        return mode

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.put('/update_pos_vel/{vehicle_name}', status_code=201)
def update_pos_vel(request: Request, vehicle_name: str, data : schemas.UpdatePosandVel, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        db_vehicle.velocity = data.velocity
        db_vehicle.location = data.location
        db_vehicle.orientation = data.orientation

        try:
            db.commit()
            return {'message': 'Update Pos and Velo'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.put('/update_batt/{vehicle_name}', status_code=201)
def update_pos_vel(request: Request, vehicle_name: str, data : schemas.UpdateBatt, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        db_vehicle.battery = data.batt

        print(db_vehicle.battery)
        try:
            db.commit()
            return {'message': 'Update Pos and Velo'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.get('/battery/{vehicle_name}', status_code=200)
def get_batt(request: Request, vehicle_name: str, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        
        battery = db_vehicle.battery
        
        try:
            
            return {'message': 'Get Battery of Robot', 'info': battery}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)