from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
class ParticipantCreate(BaseModel):
    name:str=Field(min_length=1,max_length=160)
    email:str|None=None
    phone:str|None=None
    is_leader:bool=False
    @field_validator("name")
    @classmethod
    def strip_name(cls,v):
        v=v.strip()
        if not v: raise ValueError("Participant name is required")
        return v
class TeamCreate(BaseModel):
    registration_id:str=Field(min_length=1,max_length=64)
    name:str=Field(min_length=1,max_length=160)
    college:str=Field(min_length=1,max_length=200)
    participants:list[ParticipantCreate]=Field(min_length=1,max_length=4)
    @model_validator(mode="after")
    def exactly_one_leader(self):
        leaders=sum(p.is_leader for p in self.participants)
        if leaders!=1: raise ValueError(f"Team must have exactly one leader; got {leaders}")
        return self
class ParticipantOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:int; name:str; email:str|None; phone:str|None; is_leader:bool
class QrPassSummary(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:int; token:str; is_active:bool
class TeamOut(BaseModel):
    model_config=ConfigDict(from_attributes=True)
    id:int; registration_id:str; name:str; college:str; status:str='active'; admin_note:str=''; created_at:datetime; participants:list[ParticipantOut]; qr_pass:QrPassSummary|None=None

class TeamUpdate(BaseModel):
    registration_id:str|None=Field(default=None,min_length=1,max_length=64)
    name:str|None=Field(default=None,min_length=1,max_length=160)
    college:str|None=Field(default=None,min_length=1,max_length=200)
class ParticipantUpdate(BaseModel):
    name:str|None=Field(default=None,min_length=1,max_length=160)
    email:str|None=None
    phone:str|None=None
class LeaderIn(BaseModel):
    participant_id:int
