from fastapi import FastAPI, Request
import uvicorn
from database import engine
import models
from fastapi.middleware.cors import CORSMiddleware
# import router.authentication as authentication
import router.mission as mission
import router.node as node
# import router.user as user
import router.vehicle as vehicle
import router.map as map
import router.path as path
import router.error as error
import router.alarm as alarm
# import router.alarm as alarm
import configparser
import logging
from custom_logging import CustomizeLogger
from pathlib import Path
import sys ,traceback



config = configparser.ConfigParser()


# config.read('/home/kim/nhealth/scripts/config.ini')	
config.read('/home/softwarepk/ros2_ws/src/middleware/middleware/config.ini')

# config.read('C:\\Users\\SCG\\Desktop\\pathfinder\\scripts\\config.ini')	#Windows
main_server_ip = config['DEFAULT']['mainserver_ip']
main_server_port = config['DEFAULT']['mainserver_port']
robot_server_ip = config['DEFAULT']['robotserver_ip']
robot_server_port = config['DEFAULT']['robotserver_port']

logger = logging.getLogger(__name__)
config_path=Path(__file__).with_name("logging_config.json")
print(logger)

logger_mis = logging.getLogger(__name__)
config_path=Path(__file__).with_name("logging_config_mis.json")
######### create table database ##########
models.Base.metadata.create_all(engine)

def create_app() -> FastAPI:
    app = FastAPI(title='CustomLogger', debug=False)
    logger = CustomizeLogger.make_logger(config_path)
    app.logger = logger

    return app

app = create_app()
origins = ["*"]

app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],  # Replace with the list of allowed origins (domains)
    allow_methods=["GET","POST", "PUT","DELETE","OPTIONS"], # Allow all HTTP methods
    allow_credentials=True,
    allow_headers=["*"],  # Allow all headers
)


# app.include_router(authentication.router)
app.include_router(mission.router)
# app.include_router(node.router)
# app.include_router(user.router)
app.include_router(vehicle.router)
app.include_router(map.router)
app.include_router(node.router)
app.include_router(path.router)
app.include_router(error.router)
app.include_router(alarm.router)

# app.include_router(alarm.router)







@app.get('/', status_code=200)
async def root(request: Request):
    try:
  
        return {"message": "Server for NHealth"}
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)

@app.get('/HB', status_code=200)
async def root(request: Request):
    try:
  
        return {"message": "Server for SOFTWAREPARK",'info':1} # 1 : server ready , 0: server disconnect
    except Exception as e:
        info = sys.exc_info()
        error = traceback.format_exception(*info)
        request.app.logger.error(error)


if __name__ == '__main__':
    uvicorn.run("main:app", host=main_server_ip, port=int(main_server_port), reload=False)