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

import sys
import traceback
import configparser

# from middleware.middleware import Middleware
# from ..middleware import Middleware


config = configparser.ConfigParser()


# config.read('/home/kim/nhealth/scripts/config.ini')	
config.read('/home/softwarepk/ros2_ws/src/middleware/middleware/config.ini')

# config.read('C:\\Users\\SCG\\Desktop\\pathfinder\\scripts\\config.ini')	#Windows
main_server_ip = config['DEFAULT']['mainserver_ip']
main_server_port = config['DEFAULT']['mainserver_port']

get_db = dependencies.get_db
force_log_out = dependencies.force_log_out



router = APIRouter(
	prefix="/node",
    tags=["Node"],
    # dependencies=[Depends(dependencies.get_db)],
    responses={404: {"message": "Endpoint Not found"}}
)

@router.get("/get_all_node/{map_name}", status_code=200)
async def get_all_node(request: Request, map_name: str, db: Session = Depends(get_db)):

    # all_node = db.query(models.Node).all()

    # if all_node == []:
    #     return JSONResponse(status_code=404, content={'message':'Node not found'})
    
    
    try:
        all_node = db.query(models.Node).filter(models.Node.map_name == map_name).order_by(asc(models.Node.node_name)).all()

        if all_node == []:
            return {'info':all_node}
        
        return {'info':all_node}
    

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.post("/create_node", status_code=201)
async def create_node(request: Request, node : schemas.CreateNode, db: Session = Depends(get_db)):
  

    try:
        
        db_node_by_map = db.query(models.Node).filter(models.Node.map_name == node.map_name).all()

        if db_node_by_map != []:
            for nodes in db_node_by_map:
                if node.node_name == nodes.node_name:
                    return JSONResponse(status_code=404, content={'message':f'Node {node.node_name} has already used'})
                else:
                    new_node = models.Node(
                    node_name = node.node_name,
                    x = node.x,
                    y = node.y,
                    yaw = node.yaw,
                    map_name = node.map_name,
                    reserved_by = 'turtle'
                )

                    db.add(new_node)
                    try:
                        
                        db.commit()
                        db.refresh(new_node)
                        return {'message':'create Node successful', 'info':new_node}

                    except Exception as e:
                        db.rollback()
                        print(e)
                    finally:
                        db.close()
        else:
            new_node = models.Node(
                node_name = node.node_name,
                x = node.x,
                y = node.y,
                yaw = node.yaw,
                map_name = node.map_name,
                reserved_by = 'turtle'
            )

            db.add(new_node)
            try:
                
                db.commit()
                db.refresh(new_node)
                return {'message':'create Node successful', 'info':new_node}

            except Exception as e:
                db.rollback()
                print(e)
            finally:
                db.close()
        # if db_node is not None:
        #     return JSONResponse(status_code=404, content={'message':f'Node {node.node_name} has already used'})
        
        

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


@router.put('/update_node/{vehicle_name}', status_code=201)
def update_node(request: Request, vehicle_name: str, node : schemas.UpdateNodeVehicle, db: Session = Depends(get_db)):

    try:

        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        

        db_vehicle.node = node.node

        try:
            db.commit()
            return {'message':'Update Node Successful'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.delete('/delete_node/{vehicle_name}/{node_name}', status_code=201)
def delete_node(request: Request, vehicle_name: str,node_name: str, db: Session = Depends(get_db)):
    try:
        db_vehicle = db.query(models.Vehicle).filter(models.Vehicle.name == vehicle_name).one_or_none()

        if db_vehicle is None:
            return JSONResponse(status_code=404, content={'message':'Vehicle not found'})
        
        db_node = db.query(models.Node).filter(models.Node.map_name == db_vehicle.map_name, models.Node.node_name == node_name).one_or_none()

        if db_node is None:
            return JSONResponse(status_code=404, content={'message':'Node not found'})
        
        db.delete(db_node)

        try:
            db.commit()
            return {'message': 'Node has been deleted'}
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@router.put('/change_node_name/{node_name}', status_code=201)
def change_node_name(request: Request, node_name: str, node_data: schemas.UpdateNodeName, db: Session = Depends(get_db)):
    try:
        cur_map_url = f'http://{main_server_ip}:{main_server_port}/vehicle/current_map/turtle'
        cur_map = requests.get(cur_map_url)
        cur_map_data = cur_map.json()

        map_name = cur_map_data['info']['map_name']
        print(map_name)
        print(node_name)

        db_node = db.query(models.Node).filter(models.Node.map_name == map_name and models.Node.node_name == node_name).all()

        if db_node == []:
            return JSONResponse(status_code=404, content={'message':'Node not found'})
        # print(node_name)
        for node in db_node:
            # print('for',node.node_name)
            
            if str(node.node_name) == str(node_name):
                # print('in')
                node.node_name = node_data.node_name

                try:
                    db.commit()
                    return {'message':f'Update Node to Name:{node_data.node_name} successful'}
                
                except Exception as e:
                    db.rollback()
                    print(e)
                finally:
                    db.close()
            else:
                pass
                # return JSONResponse(status_code=404, content={'message':'Node not found'})




        
        # if db_node is None:
        #     return JSONResponse(status_code=404, content={'message':'Node not found'})
        
        # db_node.node_name = node_data.node_name

        # try:
        #     db.commit()
        #     return {'message':f'Update Node Name:{node_data.node_name} successful'}
        
        # except Exception as e:
        #     db.rollback()
        #     print(e)
        # finally:
        #     db.close()
            

    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)
