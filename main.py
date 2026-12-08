from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field 
import os
from dotenv import load_dotenv

load_dotenv()
nvedia = os.getenv("API_KEY")
app=FastAPI(title="api calls")


@app.get("/")
def root():
    return {"message":"hellow FastAPI"}
@app.get("/hellow")
def message():
    return {"message":"hellow world FastAPI"}


@app.get("/users/{user_id}")
def get_user(user_id: int):
    return {"user_id":user_id,"type":str(type(user_id))}
@app.get("/search")
def search(q: str,page:int=1,limit:int=10):
    return {"q":q,"page":page,"limit":limit}
class usercreate(BaseModel):
    name:str
    mail:str
    age:int |None = None
@app.post("/createusers")
def create_users(payload:usercreate):
    return {"created":True,"user":payload.model_dump()}
class productcreate(BaseModel):
    name:str =Field(min_length=2,max_length=50)
    price: float=Field(gt=0)
    stock:float=Field(ge=0)
@app.post("/products")
def create_product(p:productcreate):
    return p.model_dump()
Fake_DB={1:"hellowworld",2:"Tom"}
@app.get("/user/db/{user_id}")
def user_from_db(user_id:int):
    if user_id not in Fake_DB:
        raise HTTPException(status_code=404,detail="user not found")
    return {"id":user_id,"name":Fake_DB[user_id],"stutus":"failed"}
    

