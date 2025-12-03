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
	prefix="/error",
    tags=["Error"],
    # dependencies=[Depends(dependencies.get_db)],
    responses={404: {"message": "Endpoint Not found"}}
)


@router.get('/all_error', status_code = 200)
def get_all_error(request: Request,  db: Session = Depends(get_db)):
    try:
        db_error = db.query(models.Error).all()

        if db_error == []:
            return JSONResponse(status_code=404, content={'message':'No Error'})

        return {'message':'Get all errors successful', 'info': db_error}


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)


@router.get('/error_by_name/{error_name}', status_code = 200)
def get_all_error(request: Request, error_name: str, db: Session = Depends(get_db)):
    try:
        db_error = db.query(models.Error).filter(models.Error.name == error_name).one_or_none()

        if db_error is None:
            return JSONResponse(status_code=404, content={'message':'No Error'})

        return {'message':'Get all errors successful', 'info': db_error}


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.post("/create_all_error", status_code=201)
def create_error_list(request: Request, error_data: List[schemas.CreateError], db: Session = Depends(get_db)):
    try:
        
        db.execute(text('TRUNCATE TABLE "Error" RESTART IDENTITY CASCADE;'))
        db.commit()  

        created_errors = []

        for e in error_data:
            new_error = models.Error(name=e.name, description=e.description)
            db.add(new_error)
            created_errors.append(new_error)

        try:
            db.commit()
            
         
            for e in created_errors:
                db.refresh(e)
    
            result = [{"id": e.id, "name": e.name, "description": e.description} for e in created_errors]
            print(result)
            return {"message": "All errors replaced", "info": result}
        
        except Exception as e:
            db.rollback()
            print(e)
            return JSONResponse(status_code=500, content={"message": "Database commit failed"})

        finally:
            db.close()
   

        # convert to JSON-serializable list
        result = [{"id": e.id, "name": e.name, "description": e.description} for e in created_errors]
        return {"message": "Errors created", "data": result}

    except Exception as ex:

        info = sys.exc_info()
        trace = traceback.format_exception(*info)
        request.app.logger.error(trace)



