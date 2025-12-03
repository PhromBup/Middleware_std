#!/usr/bin/env python3

from fastapi import APIRouter, Depends, Request, File, UploadFile, Form, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict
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


from sqlalchemy.orm import Session
from sqlalchemy import asc, desc, and_, or_, not_

from fastapi import HTTPException, status
from fastapi.responses import JSONResponse, FileResponse, Response, StreamingResponse
import requests
import threading
import configparser
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
import logging
from custom_logging import CustomizeLogger
from pathlib import Path


# from middleware.middleware import Middleware
# from ..middleware import Middleware


config = configparser.ConfigParser()


# config.read('/home/kim/nhealth/scripts/config.ini')	
config.read('/home/softwarepk/ros2_ws/src/middleware/middleware/config.ini')

# config.read('C:\\Users\\SCG\\Desktop\\pathfinder\\scripts\\config.ini')	#Windows
main_server_ip = config['DEFAULT']['mainserver_ip']
main_server_port = config['DEFAULT']['mainserver_port']
robot_name = 'turtle'
# ngrok_ip = config['DEFAULT']['ngrok_ip']

get_db = dependencies.get_db
force_log_out = dependencies.force_log_out




router = APIRouter(
	prefix="/mission",
    tags=["Mission"],
    # dependencies=[Depends(dependencies.get_db)],
    responses={404: {"message": "Endpoint Not found"}}
)


@router.post('/flex_point/{vehicle_name}', status_code=201)
def send_nav2_goal(request: Request, vehicle_name: str ,mission: schemas.SendGoal, db: Session = Depends(get_db)):
    try:

        pos_x = mission.x
        pos_y = mission.y
        yaw = mission.yaw
        # task_type = 'flex_point'

        flex_mission = models.Mission(
            position = str(pos_x) + ',' + str(pos_y) + ',' + str(yaw),
            status = 0,
            location = 'Dummy',
            task_type = 'flex_point',
            assign_vehicle = vehicle_name
        )
        print(flex_mission)
        db.add(flex_mission)
        # db.commit()
        # db.refresh(flex_mission)
        # return {'message':'Create Flex Goal successful', 'info': flex_mission}

        try:
            db.commit()
            db.refresh(flex_mission)
            return {'message':'Create Flex Goal successful', 'info': flex_mission}
        
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger_mis.error(test)

@router.post('/fixed_point/{vehicle_name}', status_code=201)
def send_point(request: Request, vehicle_name: str,mission: schemas.SendNode, db: Session = Depends(get_db)):
    try:
        
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        cur_map = db_vehicle.map_name
        result = None
        all_point = mission.node_name.split(',')
        print(all_point)

        # db_all_point = db.query(models.Node).filter(models.Node.map_name == cur_map).all()

        # for db_point in db_all_point:

        for point in all_point:
    
            # if point == db_point.node_name:

            db_node = db.query(models.Node).filter(models.Node.map_name == cur_map ,models.Node.node_name == point).one_or_none()

            if db_node is None:
                return JSONResponse(status_code=404, content={'message':'Node not found'})


            if result is None:
                result = str(db_node.x) + ',' + str(db_node.y) + ',' + str(db_node.yaw)

            else:
                result = result + '|' + str(db_node.x) + ',' + str(db_node.y) + ',' + str(db_node.yaw)



        new_mission = models.Mission(
            position = result,
            location = mission.node_name,
            status = 0,
            task_type = 'fixed_point',
            assign_vehicle = vehicle_name
        )

        db.add(new_mission)

        try:
            db.commit()
            db.refresh(new_mission)
            return {'mission': 'Create Fixed Goal succesful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()
    
    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.post('/send_path', status_code=201)
def send_path_mission(request: Request, path_mis : schemas.SendPath,db: Session = Depends(get_db)):
    try:
        
        new_mission = models.Mission(
            position = '',
            location = path_mis.path_name,
            status = 0,
            task_type = 'path'
        )

        db.add(new_mission)

        try:
            db.commit()
            db.refresh(new_mission)
            return {'mission': 'Create Fixed Goal succesful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()
        
        
    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.get('/get_mission_path', status_code=200)
def get_mission_type_path(request: Request, db: Session = Depends(get_db)):
    try:
        result_path = []
        db_mission = db.query(models.Mission).filter(models.Mission.task_type == 'path', models.Mission.status == 0).one_or_none()
        if db_mission is None:
            return JSONResponse(status_code=404, content={'message':'No mission'})
        

        nodes = db_mission.location.split(',')
        if len(nodes) > 1:
            flag = True
            index = 0
        else:
            return JSONResponse(status_code=404, content={'message':'Cannot find path'})

        while flag:
            path = nodes[index] + '-' + nodes[index + 1]
            print(path)
            result_path.append(path)

            index = index + 1

            if index == len(nodes) -1:
                flag = False
                
                break
        update = ''
        for path in result_path:
            if update == '':
                update = path
            else:
                update = update + ',' + path

        db_mission.position = update


        # db_mission.status = 1

        try:
            db.commit()
            return db_mission
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()
            
    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.get('/get_mission', status_code=200)
def get_mission(request: Request, db: Session = Depends(get_db)):
    try:
       
        db_mission = db.query(models.Mission).filter(models.Mission.status == 0).first()

        print(db_mission)
        if db_mission is None:
            return JSONResponse(status_code=404, content={'message': 'No mission'})


        return db_mission  

    except Exception as e:
        info = sys.exc_info()
        error_message = traceback.format_exception(*info)
        request.app.logger.error(f"An error occurred: {error_message}")
        raise HTTPException(status_code=500, detail={'message': 'Internal Server Error'})

@router.get('/get_all_mission', status_code=200)
def get_mission(request: Request, db: Session = Depends(get_db)):
    try:
       
        db_mission = db.query(models.Mission).filter(models.Mission.status == 0).all()

        # print(db_mission)
        if db_mission is None:
            return JSONResponse(status_code=404, content={'message': 'No mission'})


        return db_mission  

    except Exception as e:
        info = sys.exc_info()
        error_message = traceback.format_exception(*info)
        request.app.logger.error(f"An error occurred: {error_message}")
        raise HTTPException(status_code=500, detail={'message': 'Internal Server Error'})

@router.delete('/del_mission/{mission_id}', status_code=201)
def delete_mission(request: Request,mission_id: int, db: Session = Depends(get_db)):
    try:
       
        db_mission = db.query(models.Mission).filter(models.Mission.id == mission_id).one_or_none()

        # print(db_mission)
        if db_mission is None:
            return JSONResponse(status_code=404, content={'message': 'No mission'})

        db.delete(db_mission)

        try:
            db.commit()
            return {'message': 'Mission has been deleted'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()


        

    except Exception as e:
        info = sys.exc_info()
        error_message = traceback.format_exception(*info)
        request.app.logger.error(f"An error occurred: {error_message}")
        raise HTTPException(status_code=500, detail={'message': 'Internal Server Error'})



@router.put('/accept_mission/{mission_id}/{vehicle_name}', status_code=201)
def update_status(request: Request, mission_id: int, vehicle_name: str, db: Session = Depends(get_db)):
    try:
        db_mission = db.query(models.Mission).filter(models.Mission.id == mission_id).one_or_none()

        if db_mission is None:
            return JSONResponse(status_code=404, content={'message': 'No mission'})
        
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message': 'No vehicle'})
        
        db_vehicle.assign_mission = mission_id
        db_mission.status = 1
        db_mission.assign_vehicle = vehicle_name

        try:
            db.commit()
            return {'message':f'Mission {mission_id} has been updated'}
        
        except Exception as e:
            db.rollback()
            print(e)

        finally:
            db.close()


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)


@router.put('/process_mission/{mission_id}', status_code=201)
def update_status(request: Request, mission_id: int, db: Session = Depends(get_db)):
    try:
        db_mission = db.query(models.Mission).filter(models.Mission.id == mission_id).one_or_none()

        if db_mission is None:
            return JSONResponse(status_code=404, content={'message': 'No mission'})

        db_mission.status = 2

        try:
            db.commit()
            return {'message':f'Mission {mission_id} has been updated'}
        
        except Exception as e:
            db.rollback()
            print(e)

        finally:
            db.close()


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.put('/finish_mission/{mission_id}/{vehicle_name}', status_code=201)
def update_status(request: Request, mission_id: int, vehicle_name: str,db: Session = Depends(get_db)):
    try:
        db_mission = db.query(models.Mission).filter(models.Mission.id == mission_id).one_or_none()

        if db_mission is None:
            return JSONResponse(status_code=404, content={'message': 'No mission'})
        
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message': 'No vehicle'})
        
        db_vehicle.assign_mission = None
        db_mission.status = 3

        try:
            db.commit()
            return {'message':f'Mission {mission_id} has been updated'}
        
        except Exception as e:
            db.rollback()
            print(e)

        finally:
            db.close()


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)