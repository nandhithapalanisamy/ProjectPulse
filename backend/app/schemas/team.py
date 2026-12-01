from enum import Enum
from typing import List, Optional
from pydantic import BaseModel

class TeamRole(str, Enum):
    LEADER = "Team Leader"
    DEVELOPER = "Developer"
    RESEARCH = "Research"
    DOCUMENTATION = "Documentation"
    TESTING = "Testing"
    OTHER = "Other"

class TeamMember(BaseModel):
    student_id: str
    student_name: str
    student_email: str
    roll_number: Optional[str] = None
    role: TeamRole = TeamRole.DEVELOPER
    joined_at: str
    removed_at: Optional[str] = None
    is_former: bool = False
    replaced_by: Optional[str] = None

class TeamMemberAdd(BaseModel):
    student_id: str
    role: TeamRole = TeamRole.DEVELOPER

class TeamMemberUpdateRole(BaseModel):
    role: TeamRole

class TeamMemberReplace(BaseModel):
    replacement_student_id: str
    role: TeamRole = TeamRole.DEVELOPER
    reason: str

class TeamLeaderChange(BaseModel):
    student_id: str
    reason: str = "Team leadership update"

class TeamBase(BaseModel):
    project_id: str
    name: str
    members: List[TeamMember] = []

class TeamCreate(BaseModel):
    project_id: str
    name: str
    members: List[TeamMemberAdd] = []

class TeamResponse(BaseModel):
    id: str
    project_id: str
    name: str
    members: List[TeamMember]
    created_at: str
    updated_at: Optional[str] = None
