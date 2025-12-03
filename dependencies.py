from database import SessionLocal
from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi.security import OAuth2PasswordBearer
from fastapi import Depends, HTTPException, status
import schemas
import models
from starlette.authentication import AuthCredentials, UnauthenticatedUser
from sqlalchemy.orm import Session
from fastapi.responses import JSONResponse
from typing import Optional, List

pwd_cxt = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440


blacklisted_tokens: List[str] = []

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

name = ''
user_dict = {}

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def bcrypt(password: str):

    return pwd_cxt.hash(password)

def verify_password(plain_password, hashed_password):

    return pwd_cxt.verify(plain_password, hashed_password)



async def create_access_token(data: dict):

    to_encode = data.copy()
    
    print(datetime.utcnow())
    expire_in = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
 
    print(expire_in)
    # expire_timestamp = expire_in.timestamp()
    
    # Update the token payload with the expiration time
    # to_encode.update({"exp": expire_timestamp})
   
    to_encode.update({"exp": expire_in})

    token = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    return token



def check_token(token: str, db: Session):
    global name, user_dict
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # print(payload)
        username: str = payload.get("sub")

    
        expiration_time = payload.get("exp")

        current_time = datetime.utcnow()

        expiration = datetime.utcfromtimestamp(expiration_time)


        print(current_time)
        print(expiration)
        if expiration_time == None:
                raise credentials_exception
        
   
    
        if username is None:
            raise credentials_exception
        token_data = schemas.TokenData(username=username)

        user = db.query(models.User).filter(models.User.username == token_data.username).first()
        if not user:
            raise credentials_exception
        
        # if current_time > expiration:
        #     force_log_out(db,name)
        #     return JSONResponse(status_code=401, content="Session has expired")

        if token != user.session_token:
            raise credentials_exception
        
        name = user.username
        session_token = user.session_token

        user_dict = {
            'username': name,
            'token': session_token
        }


        # return user
        return JSONResponse(status_code=200, content=user_dict)



    except JWTError as e:
        return JSONResponse(status_code=401, content=user_dict)
        # print(f"Error decoding token: {e}")
        
 

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    result = check_token(token, db)
    
    return result
    
def force_log_out(db: Session, username: str):
    user = db.query(models.User).filter(models.User.username == username).first()
    if user == None:
         return JSONResponse(status_code=401, content="User has expired")
    log_out = "logout"
    timenow = datetime.now().isoformat()

    user.session_token = ""
    user.status = False
    new_session = models.session(
        log_info = log_out,
        username = user.username,
        posted_time = timenow,
        role = user.role
    )

    try:
        db.add(new_session)
        db.commit()
        db.refresh(new_session)
        # return new_session
    except Exception as e:
        print(e)
        db.rollback()
    finally:
        db.close()

    return JSONResponse(status_code=404, content="Session has expired")

