import os
from fastapi import FastAPI,HTTPException,status,Request
import requests
import logging
from contextlib import asynccontextmanager
from pydantic import BaseModel,Field,EmailStr,ConfigDict,field_validator
from openai import OpenAI,APIStatusError,APIError
from dotenv import load_dotenv
from beanie import Document,init_beanie
from typing import Any
from datetime import datetime, timezone
from pymongo import AsyncMongoClient
load_dotenv()
nvedia_api = os.getenv("nvedia_api")
mongodb_api = os.getenv("MONGODB_URI")
ALLOWED_DOMAINS = {"gmail.com", "outlook.com","github.com"}
class users(Document):
    #model_config = ConfigDict(str_strip_whitespace=True)
    name: str
    mailid:str
    password:str
    plan: str ="free"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
class createuser(BaseModel):
    name: str =Field(min_length=6)
    mailid: EmailStr
    password:str
    @field_validator("mailid")
    @classmethod
    def normalize_and_check_domain(cls, value: str) -> str:
        normalized = value.strip().lower()
        domain = normalized.split("@", 1)[1]
        if domain not in ALLOWED_DOMAINS:
            raise ValueError(f"Email domain '{domain}' is not allowed.")
       
@asynccontextmanager
async def lifespan(app: FastAPI):
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise RuntimeError("Missing MONGODB_URI in environment or .env file.")

    client = AsyncMongoClient(uri)
    #await client.admin.command("ping")

    # Reads the database name directly from the URI path (optional fallback name if omitted)
    db = client.get_default_database("fallback_db")
   # print(str("DB:"+str(db.name)))

    await init_beanie(
        database=db,
        document_models=[users],
    )
    app.state.mongo_client = client
    app.state.db = db

    try:
        yield
    finally:
        client.close()


app = FastAPI(lifespan=lifespan)

def askai(message:str):
    stream=False
    api_key=nvedia_api
    base_url="https://integrate.api.nvidia.com/v1/chat/completions"
    payload={
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "type": "text",
          "text": message
        },
      ]
    }
  ],
  "model": "moonshotai/kimi-k3.1-pro",
  "max_tokens": 1024,
  "seed": 0,
  "stream": stream,
  "reasoning_effort": "low"
}
    for i  in range(3):
        try:
            resp=requests.post(
        base_url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "text/event-stream" if stream else "application/json",
        },
        json=payload,
       timeout=60
    )
#             raw = client.chat.completions.create(
#             model="moonshotai/kimi-k3.1-pro",
#             messages=[{"role": "user", "content": message}],
#             max_tokens=1900,
# )           
#             response=raw.parse()
#         #print(response)
#             #print(response.choices[0].message.content)
#             usage = response.usage
#             return {"message":response.choices[0].message.content,"token":usage.prompt_token}
            if stream:
                    for line in resp.iter_lines():
                        if line:
                            print(line.decode("utf-8"))
            else:
                    #print(resp.json())
                   
                    return resp.json()
                    
        except APIStatusError as e:
        # Raised for non-2xx HTTP responses (400, 401, 404, 422, 429, 500, etc.)
            if(i==2):
                print("Status code:", e.status_code)
                print("Error message:", e.message)
                print("Response body:", e.body)
        except APIError as e:
    # Raised for connection, timeout, or other SDK/API errors without a status code
            if(i==2):
                print("API error:", e.message)
def get_db(request: Request):
    return request.app.state.db
@app.get("/health/db")
async def db_health(request: Request) -> dict[str, Any]:
    pong = await request.app.state.mongo_client.admin.command("ping")
    return {"connected": pong.get("ok") == 1}

@app.post("/createuser")
async def createuser(payload:createuser,status_code=status.HTTP_201_CREATED):
    user=users(**payload.dump())
    await user.insert()
    return {"id":users.id,"email":users.mailid,"status":"sucess"}


class prompt(BaseModel):
    prompt :str
@app.post("/ask")
def asking(datas:prompt):
   try:
    print(datas.prompt)
    data=askai(datas.prompt)
    #print(data)
    datas=data.get("choices")
    #print(datas[0]["message"]["content"])
    return {"message":datas[0]["message"]["content"]}
   except APIError,APIStatusError :
       print("{e}response error or limit ")
       return {"message":"response-failed-api-error"} 
   except TypeError:
       print("the request was failed due to heavy load")
       return {"message":"response-failed"} 
@app.get("/")
def root():
    return  {"message":"hellow FastAPI"}

#completed the ai api  problem it was done post method
#askai(message)

    