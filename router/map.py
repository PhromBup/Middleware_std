from fastapi import APIRouter, Depends, Request, File, UploadFile, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Any, Optional, Dict
import models, schemas
import dependencies
import json
import datetime
from datetime import timedelta
from datetime import date
from dateutil import parser
import cv2
import io
import os 
import sys
import base64
import traceback
import numpy as np
from PIL import Image
import yaml


from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, and_, or_, not_

from fastapi import HTTPException, status
from fastapi.responses import JSONResponse, FileResponse, Response, StreamingResponse
import requests
import threading
import configparser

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



router = APIRouter(
	prefix="/map",
    tags=["Map"],
    # dependencies=[Depends(dependencies.get_db)],
    responses={404: {"message": "Endpoint Not found"}}
)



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


# @router.get('map_info/{map_name}', status_code=200)
# def get_map_info_by_name(request: Request, map_name:str, db: Session = Depends(get_db)):
#     try:


#     except Exception as e:
#         info = sys.exc_info()
#         test = traceback.format_exception(*info)
#         request.app.logger.error(test)

@router.get('/all_map', status_code=200)
def get_all_map_name(request: Request, db: Session = Depends(get_db)):
    try:
        name_list = []
        data_dict = {}
        db_map = db.query(models.Map).all()
        
        if not db_map:
            return JSONResponse(status_code=404, content={'message': 'No maps found'})

        for map in db_map:
            name = map.map_name
            header, width, height, maxval, image_data = parse_pgm(map.map_image)

            # print(width, height)
            image_array = np.frombuffer(image_data, dtype=np.uint8)

            image_array = image_array.reshape((height, width))

            image = Image.fromarray(image_array, mode='L')


            resized_image = image.resize((100, 100))

            buffer = io.BytesIO()
            resized_image.save(buffer, format="PNG")
            buffer.seek(0)

            image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

            # img_url = 'http://' + main_server_ip +':'+ main_server_port + "/map/map_name/" + str(name) #### for local use
            # img_url = f'{ngrok_ip}/map/map_name/{str(name)}'
            
            data_dict = {'name': name, 'info':image_base64}
            name_list.append(data_dict)

            
        return {'message': 'get all map data succesful', 'info': name_list}
        
    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.get('/map_name_original_with_mod/{map_name}', status_code=200)
def get_map_base64_wth_mod(map_name: str, request: Request, db: Session = Depends(get_db)):
    try:
        db_map = db.query(models.Map).filter(models.Map.map_name == map_name).one_or_none()
        if db_map is None:
            return JSONResponse(status_code=404, content={'message': 'Map not found'})
        # print(db_map.map_image)

        header, width, height, maxval, image_data = parse_pgm(db_map.map_image_ori)

        # print(width, height)
        image_array = np.frombuffer(image_data, dtype=np.uint8)

        image_array = image_array.reshape((height, width))

        image = Image.fromarray(image_array, mode='L')


        # resized_image = image.resize((100, 100))

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)

        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

        # if db_map.map_image_mod is None:

        #     mod = db_map.map_image_mod

      
        return {"map_name": map_name, "info": image_base64, 'mod': db_map.map_image_mod, 'width': width,'height': height}

        # return StreamingResponse(buffer, media_type="image/png")
    


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.get('/map_name/{map_name}', status_code=200) #### Tey use ######
def get_map_base64_wth_mapdata(map_name: str, request: Request, db: Session = Depends(get_db)):
    try:
        db_map = db.query(models.Map).filter(models.Map.map_name == map_name).one_or_none()
        if db_map is None:
            return JSONResponse(status_code=404, content={'message': 'Map not found'})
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

        data_ori = db_map.origin.split(',') 

        info_json = {
            'map_name': db_map.map_name,
            'width': db_map.width,
            'height': db_map.height,
            'origin':{'x': float(data_ori[0]),'y': float(data_ori[1]),'z': float(data_ori[2])},
            'resolution': float(data_ori[3])
        }


      
        return {"map_name": map_name, "base64": image_base64, 'info': info_json}

        # return StreamingResponse(buffer, media_type="image/png")
    


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)


@router.get('/map_name_as_image/{map_name}', status_code=200)
def get_map_png(map_name: str, request: Request, db: Session = Depends(get_db)):
    try:
        db_map = db.query(models.Map).filter(models.Map.map_name == map_name).one_or_none()
        if db_map is None:
            return JSONResponse(status_code=404, content={'message': 'Map not found'})
        # print(db_map.map_image)

        header, width, height, maxval, image_data = parse_pgm(db_map.map_image)

        print(width, height)
        image_array = np.frombuffer(image_data, dtype=np.uint8)

        image_array = image_array.reshape((height, width))

        image = Image.fromarray(image_array, mode='L')


        # resized_image = image.resize((100, 100))

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)

        # image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

      
        # return {"map_name": map_name, "info": image_base64}

        return StreamingResponse(buffer, media_type="image/png")
    


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

    


@router.put("/upload_map_metadata", status_code=201)
async def upload_map_meta(request: Request, map_name: str = Form(...), map_metadata: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        map_data = db.query(models.Map).filter(models.Map.map_name == map_name).one_or_none()

        if map_data is None:
            return JSONResponse(status_code=404, content={'message':'Map not found'})

        map_metadata_binary = await map_metadata.read()


        map_data.map_metadata = map_metadata_binary

        # new_map = models.Map(map_name = map_name, map_image=map_image_binary, map_metadata=map_metadata_binary)
        try:
            db.commit()
            return {"message": "Map has been updated", 'id':map_data.id, 'name': map_data.map_name}
        
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()
        
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.put("/upload_map_image", status_code=201)
async def upload_map_image(request: Request, map_mod: str = Form(...), map_name: str = Form(...), map_image: UploadFile = File(...), db: Session = Depends(get_db)):

    try:
        map_data = db.query(models.Map).filter(models.Map.map_name == map_name).one_or_none()

        if map_data is None:
            return JSONResponse(status_code=404, content={'message':'Map not found'})
        
        print(map_mod)

        map_image_binary = await map_image.read()
        map_mod_list = json.loads(map_mod)

        map_data.map_image = map_image_binary
        map_data.map_image_mod = map_mod_list


        # new_map = models.Map(map_name = map_name, map_image=map_image_binary, map_metadata=map_metadata_binary)
        try:
            db.commit()
            trigger_url = f'http://{robot_server_ip}:{robot_server_port}/trigger_update'
            trigger_map_update = requests.post(trigger_url)
            print(trigger_map_update.status_code)
            return {"message": "Map has been updated", 'id':map_data.id, 'name': map_data.map_name}
        
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

            
    
            
        
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.post("/upload_map", status_code=201)
async def upload_map(request: Request, map_mod: Optional[str] = Form(None),  map_name: str = Form(...), map_image: UploadFile = File(...), map_image_ori: UploadFile = File(...), map_metadata: UploadFile = File(...) ,db: Session = Depends(get_db)):


    try:
        map_data = db.query(models.Map).filter(models.Map.map_name == map_name).one_or_none()
        ###################### decided later ####################
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == 'turtle').one_or_none() 
        if map_mod is not None:
            map_mod_list = json.loads(map_mod)

        elif map_mod is None:
            map_mod_list = None

        if map_data is not None:
            return JSONResponse(status_code=404, content={'message', f'Map name: {map_name} already used'})

        
        map_image_binary = await map_image.read()
        map_metadata_binary = await map_metadata.read()
        map_image_ori_binary = await map_image_ori.read()

        

        # Save to the database prevent overwrite original
        if map_data is not None:
            map_data.map_image = map_image_binary
            map_data.map_image_mod = map_mod_list
            db_vehicle.map_name = new_map.map_name
            # new_map = models.Map(map_name = map_name,map_image_ori = map_image_ori_binary, map_image_mod = map_mod_list, map_image=map_image_binary, map_metadata=map_metadata_binary)
        else:
            new_map = models.Map(map_name = map_name,map_image_ori = map_image_binary, map_image_mod = map_mod_list, map_image=map_image_binary, map_metadata=map_metadata_binary)
            db_vehicle.map_name = new_map.map_name
            try:
                db.add(new_map)
                db.commit()
                db.refresh(new_map)
                return {"message": "Map has been uploaded", "id": new_map.id, 'name': new_map.map_name}
            except Exception as e:
                db.rollback()
                print(e)
            finally:
                db.close()
        

        

            
        
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.get("/image/{map_name}", status_code=200)
async def download_show_image_for_user(request: Request, map_name: str, db: Session = Depends(get_db)):
    try:

        map_record = db.query(models.Map).filter(models.Map.map_name == map_name).first()

        if not map_record or not map_record.map_image:
            return JSONResponse(status_code=404, content={'message':'Image not found'})
        result_url = f'http://{main_server_ip}:{main_server_port}/map/image_robot{map_name}'
        show_url = f'http://{main_server_ip}:{main_server_port}/map/map_name_original/{map_name}'

        # result_url = f'{ngrok_ip}/map/image_robot{map_name}'
        # show_url = f'{ngrok_ip}/map/map_name_original/{map_name}'

        return {'message':'Download Map Successful', 'info':{'download': result_url,'show': show_url}}
    
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.get("/image_navi_robot/{map_name}", status_code=200)
async def download_robot_image(request: Request, map_name: str, db: Session = Depends(get_db)):
    try:

        map_record = db.query(models.Map).filter(models.Map.map_name == map_name).first()

        if not map_record or not map_record.map_image:
            return JSONResponse(status_code=404, content={'message':'Image not found'})

        image_io = io.BytesIO(map_record.map_image)


        headers = {
            'Content-Disposition': f'inline; filename="{map_name}_edited.pgm"'
        }

        return StreamingResponse(image_io, headers=headers, media_type="image/x-portable-graymap")
    
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)



@router.get("/metadata_navi_robot/{map_name}", status_code=200)
async def download_robot_metadata(request: Request, map_name: str, db: Session = Depends(get_db)):

    try:

        map_record = db.query(models.Map).filter(models.Map.map_name == map_name).first()


        if not map_record or not map_record.map_metadata:
            return JSONResponse(status_code=404, content={'message':'Metadata not found'})

        yaml_io = io.BytesIO(map_record.map_metadata)


        yaml_io_size = len(map_record.map_metadata)


        yaml_io.seek(0)


        return StreamingResponse(
            yaml_io,
            media_type="application/x-yaml",
            headers={
                "Content-Length": str(yaml_io_size),
                "Content-Disposition": f'attachment; filename="{map_name}.yaml"'
            }
        )
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.get("/image_robot/{map_name}", status_code=200)
async def download_robot_image(request: Request, map_name: str, db: Session = Depends(get_db)):
    try:

        map_record = db.query(models.Map).filter(models.Map.map_name == map_name).first()

        if not map_record or not map_record.map_image_ori:
            return JSONResponse(status_code=404, content={'message':'Image not found'})

        image_io = io.BytesIO(map_record.map_image_ori)


        headers = {
            'Content-Disposition': f'inline; filename="{map_name}.pgm"'
        }

        return StreamingResponse(image_io, headers=headers, media_type="image/x-portable-graymap")
    
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.get("/metadata_robot/{map_name}", status_code=200)
async def download_robot_metadata(request: Request, map_name: str, db: Session = Depends(get_db)):

    try:

        map_record = db.query(models.Map).filter(models.Map.map_name == map_name).first()


        if not map_record or not map_record.map_metadata:
            return JSONResponse(status_code=404, content={'message':'Metadata not found'})

        yaml_io = io.BytesIO(map_record.map_metadata)


        yaml_io_size = len(map_record.map_metadata)


        yaml_io.seek(0)


        return StreamingResponse(
            yaml_io,
            media_type="application/x-yaml",
            headers={
                "Content-Length": str(yaml_io_size),
                "Content-Disposition": f'attachment; filename="{map_name}.yaml"'
            }
        )
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

 
@router.put('/update_name/{old_map_name}',status_code=201)
def update_name(request: Request, map: schemas.UpdateMap, old_map_name: str, db: Session = Depends(get_db)):
    try:
        db_map = db.query(models.Map).filter(models.Map.map_name == old_map_name).one_or_none()

        if db_map is None:
            return JSONResponse(status_code=404, content={'message':'No Map found'})
        binary_data_yaml = db_map.map_metadata
        yaml_string = binary_data_yaml.decode("utf-8")
        data = yaml.safe_load(yaml_string)

        data["image"] = f"{map.map_name}.pgm"
        updated_yaml_string = yaml.dump(data, default_flow_style=False)

        updated_binary_data = updated_yaml_string.encode("utf-8")



        db_map.map_name = map.map_name
        db_map.map_metadata = updated_binary_data

        try:
            db.commit()
            return {'message':'Update Map Name successful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error) 

@router.delete('/remove_map/{map_name}',status_code=201)
def remove_map(request: Request, map_name: str, db: Session = Depends(get_db)):
    try:
        db_map = db.query(models.Map).filter(models.Map.map_name == map_name).one_or_none()

        if db_map is None:
            return JSONResponse(status_code=404, content={'message':'No Map found'})
        
        db.delete(db_map)

        try:
            db.commit()
            return {'message': 'Map has been deleted'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()


    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error) 


@router.post('/update_map_data/{map_name}', status_code=201)
def update_map_info(request: Request, map_data: schemas.UpdateMapData, map_name: str, db: Session = Depends(get_db)):
    try:

        db_map = db.query(models.Map).filter(models.Map.map_name == map_name) .one_or_none()

        if db_map is None:
            return JSONResponse(status_code=404, content={'message':'Map not found'})
        
        db_map.width = map_data.width
        db_map.height = map_data.height
        db_map.origin = map_data.origin

        try:
            db.commit()
            return {'message':'Update Map Data Successful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error) 

        