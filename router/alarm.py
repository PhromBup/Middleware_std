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
from sqlalchemy import text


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
# config.read('/home/gs/middleware/middleware/config.ini')
# config.read('C:\\Users\\SCG\\Desktop\\pathfinder\\scripts\\config.ini')	#Windows
main_server_ip = config['DEFAULT']['mainserver_ip']
main_server_port = config['DEFAULT']['mainserver_port']
robot_name = 'turtle'
# ngrok_ip = config['DEFAULT']['ngrok_ip']

get_db = dependencies.get_db
force_log_out = dependencies.force_log_out




router = APIRouter(
	prefix="/alarm",
    tags=["Alarm"],
    # dependencies=[Depends(dependencies.get_db)],
    responses={404: {"message": "Endpoint Not found"}}
)


@router.post('/create_alarm', status_code=201)
def create_alarm(request: Request, alarm_data: schemas.CreateAlarm, db: Session = Depends(get_db)):
    try:
        # db.execute(text('TRUNCATE TABLE "Alarm" RESTART IDENTITY CASCADE;'))
        # db.commit()
        db_error = db.query(models.Error).filter(models.Error.name == alarm_data.name).one_or_none()

        if db_error is None:
            return JSONResponse(status_code=404, content={'message':'No Error'})
        
        new_alarm = models.Alarm(
            name = db_error.name,
            description = db_error.description,
            vehicle_name = alarm_data.vehicle_name,
        )

        db.add(new_alarm)

        print(new_alarm.name)

        try:
            db.commit()
            db.refresh(new_alarm)
            return {'mission': 'Create Alarm succesful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.get('/all_alarm', status_code=200)
def create_alarm(request: Request, db: Session = Depends(get_db)):
    try:
        
        db_alarm = db.query(models.Alarm).all()

        if db_alarm is None:
            return JSONResponse(status_code=404, content={'message':'No Alarm'})
        
       
        return {'message': 'Get Alaem successful','info': db_alarm}

    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)
