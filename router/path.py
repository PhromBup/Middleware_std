from fastapi import FastAPI, APIRouter, Request, UploadFile, Depends, File, Form
from sqlalchemy.orm import Session
import schemas, models
import dependencies
import traceback
import sys
import configparser
from fastapi.responses import JSONResponse, FileResponse, Response, StreamingResponse
import io
import csv
config = configparser.ConfigParser()


# config.read('/home/kim/nhealth/scripts/config.ini')	
config.read('/home/softwarepk/ros2_ws/src/middleware/middleware/config.ini')

# config.read('C:\\Users\\SCG\\Desktop\\pathfinder\\scripts\\config.ini')	#Windows
main_server_ip = config['DEFAULT']['mainserver_ip']
main_server_port = config['DEFAULT']['mainserver_port']
ngrok_ip = config['DEFAULT']['ngrok_ip']
robot_server_ip = config['DEFAULT']['robotserver_ip']
robot_server_port = config['DEFAULT']['robotserver_port']


# class UploadPath(BaseModel):
#     name: str
#     from_node: str
#     to_node: str
#     distande: float
#     map_name: str

#     class Config():
#         orm_mode: True

get_db = dependencies.get_db

router = APIRouter(
    prefix='/path',
    tags=['Path'],
    responses={404: {"message": "Endpoint Not found"}}

)

@router.get('/get_all_path_name/{map_name}/{categories}', status_code=200)
def get_all_name(request: Request, map_name: str, categories: str, db: Session = Depends(get_db)):

    try:

        if categories == 'name':

            db_path = db.query(models.Path).filter(models.Path.map_name == map_name).all()
            if db_path == []:
                return []

            result_name = []

            for path in db_path:
                result_name.append(f'{path.name}')


            return result_name
        
        elif categories == 'data':
            result_ = []

            db_path = db.query(models.Path).filter(models.Path.map_name == map_name).all()

            if db_path is None:
                return []
            
            
            
            for path in db_path:
                
                path_list = []

                data_str = path.path_data.decode('utf-8')
                # print(data_str)
               
                path_info = data_str.replace('\r', '').split('\n') ##### just in case of window user upload eiei
                # print(path_info)
                key = path_info[0].split(',')

             
                for data in path_info[1:]:
             
                    if len(key) == 7:
                        
                        if data != '':
                            path_data = {f'{key[0]}': float(data.split(',')[0]),
                                        f'{key[1]}': float(data.split(',')[1]),
                                        f'{key[2]}': float(data.split(',')[2]),
                                        f'{key[3]}': float(data.split(',')[3]),
                                        f'{key[4]}': float(data.split(',')[4]),
                                        f'{key[5]}': float(data.split(',')[5]),
                                        f'{key[6]}': float(data.split(',')[6])}
                        
                            path_list.append(path_data)
                        else:
                            pass
                    else:
                        path_data = {}

                    # print(path_data)
                # print(path_list)

                format = {
                    'name': path.name,
                    'path_data': path_list
                }
                result_.append(format)
                    

            return result_
        
        else:

            return JSONResponse(status_code=404, content={'message':'Command not valid'})


    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)

@router.get('/get_by_name/{map_name}/{path_name}', status_code=200)
def get_by_name(request: Request, map_name : str, path_name: str, db: Session = Depends(get_db)):
    try:
        db_path = db.query(models.Path).filter(models.Path.map_name == map_name, models.Path.name == path_name).one_or_none()

        if db_path is None:
            return "None"

        path_data = db_path.path_data

        path_list = []

        data_str = path_data.decode('utf-8') 
        path_info = data_str.replace('\r', '').split('\n')

        key = path_info[0].split(',')


        for data in path_info[1:]:
            # print('path', path.name)
            # print(data)
  
                if data != '':
                    path_data = {f'{key[0]}': float(data.split(',')[0]),
                                f'{key[1]}': float(data.split(',')[1]),
                                f'{key[2]}': float(data.split(',')[2]),
                                f'{key[3]}': float(data.split(',')[3]),
                                f'{key[4]}': float(data.split(',')[4]),
                                f'{key[5]}': float(data.split(',')[5]),
                                f'{key[6]}': float(data.split(',')[6])}
                    
                    
                    path_list.append(path_data)
                else: 
                    pass

        return path_list
    
    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)


@router.put('/upload_csv', status_code=201)
def upload_csv_path(request: Request, file_csv: UploadFile = File(...), name: str = Form(...), distance: float = Form(...),map_name: str = Form(...), db: Session = Depends(get_db)):
    try:
        # print(file_csv)
        db_path = db.query(models.Path).filter(models.Path.map_name == map_name, models.Path.name == name).one_or_none()
        binary_data = file_csv.file.read()
            # print(binary_data)
        from_node = name.split('-')[0]
        to_node = name.split('-')[1]

        if db_path is None:
            new_path = models.Path(
                name = name,
                path_data = binary_data,
                from_node = from_node,
                to_node = to_node,
                distance = distance,
                map_name = map_name,
                path_weight = 1,
                enable = True
            )

            db.add(new_path)

            try: 
                db.commit()
                return {'message':'Upload Path successful'}
            
            except Exception as e:
                db.rollback()
                print(e)
            finally:
                db.close()

        elif db_path is not None:
            db_path.path_data = binary_data
            db_path.distance = distance

            try: 
                db.commit()
                return {'message':'Upload Path successful'}
            
            except Exception as e:
                db.rollback()
                print(e)
            finally:
                db.close()

        

    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)


@router.get('/download_path/{map_name}/{path_name}', status_code=200)
def download_path(request: Request, map_name:str, path_name: str, db: Session = Depends(get_db)):

    try:
        db_path = db.query(models.Path).filter(models.Path.map_name == map_name, models.Path.name == path_name).one_or_none()

        if db_path is None:
            return JSONResponse(status_code=404, content={'message':'Path not found'})
        
        csv_file = io.StringIO()
        writer = csv.writer(csv_file)
        
        # Convert binary data into CSV rows (assuming binary data is CSV encoded)
        binary_data = db_path.path_data.decode('utf-8')
        reader = csv.reader(io.StringIO(binary_data))
        for row in reader:
            writer.writerow(row)

        # Move the stream position to the beginning
        csv_file.seek(0)

        # Define the StreamingResponse with appropriate headers for CSV download
        response = StreamingResponse(csv_file, media_type="text/csv")
        response.headers["Content-Disposition"] = f"attachment; filename={path_name}.csv"
        
        return response
    
    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)


@router.delete('/del_path/{path_name}/{map_name}', status_code=201)
def del_path(request: Request, path_name: str,map_name : str, db: Session = Depends(get_db)):
    try:

        db_path = db.query(models.Path).filter(models.Path.name == path_name, models.Path.map_name == map_name).one_or_none()
        if db_path is None:
            return []
        
        db.delete(db_path)

        try:
            db.commit()
            return {'message':f'Path{path_name} has been removed'}
        
        except Exception as e:
            db.rollback()
            print(e)
        finally:
            db.close()

    except Exception as e:
        info = sys.exc_info()
        test = traceback.format_exception(*info)
        request.app.logger.error(test)
