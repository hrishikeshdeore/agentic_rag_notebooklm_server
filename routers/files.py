from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import supabase
from auth import get_curr_user

# Pydantic model for request validation
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None


router = APIRouter(
    tags=["files"]
)


@router.get("/api/projects/{project_id}/files")
async def get_project_chats(project_id:str,clerk_id=Depends(get_curr_user)):
    try: 
        #get all files ffor this project-FK constrains and ensure it exists and belongs to user

        result=supabase.table("project_documents").select("*").eq("project_id",project_id).eq("clerk_id",clerk_id).order("created_at", desc=True).execute()
        
        return{
            "success":True,
            "message":"Docs retrieved successfully",
            "data":result.data or []
        }  

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get docs for project: {str(e)}")
