from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import supabase
from auth import get_curr_user

router = APIRouter(
    tags=["projects"]
)

@router.get("/api/projects") 
def get_projects(clerk_id: str = Depends(get_curr_user)): ### WE DO NOT directly pass clerk_id, as it would create security vulnarability

    """
    Retrieve all projects for the authenticated user
    """
    try:
        result = supabase.table('projects').select('*').eq('clerk_id', clerk_id).execute()
 
        return { 
            "success": True,
            "message": "Projects retrieved successfully",
            "data": result.data
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get projects: {str(e)}")

# Pydantic model for request validation
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None

@router.post("/api/projects")
def create_project(project: ProjectCreate, clerk_id:str=Depends(get_curr_user)):
    try:
        project_results=supabase.table("projects").insert({
            "name":project.name,
            "description":project.description,
            "clerk_id":clerk_id
        }).execute()

        if not project_results.data:
            raise HTTPException(status_code=500, detail="Failed to create project")
        
        created_project=project_results.data[0]
        project_id=created_project["id"]

        #default settings for project
        # as the settings for each projects needed to be created at the same time when the project is created, so we use default settigns to go in the sql table

        setting_results=supabase.table("project_settings").insert({
            "project_id":project_id,
            "embedding_model":"text-embedding-3-large",
            "rag_strategy":"basic",
            "agent_type":"agentic",
            "chunks_per_search":10,
            "final_context_size":5,
            "similarity_threshold":0.6,
            "number_of_queries":5,
            "reranking_enabled":True,
            "reranking_model":"rerank-english-v3.0",
            "vector_weight":0.7,
            "keyword_weight":0.3,
        }).execute()

        if not setting_results.data:  # this means the data was not created in the sql db so we need to delete the created project so that we can again create the projet successfully along with its settings data as well
            supabase.table("projects").delete().eq("id",project_id).execute() #deleting the project if the setting was not created
            raise HTTPException(status_code=500, detail="Failed to create project")

        return {
            "success":True,
            "message":"Project created successfully",
            "data":created_project
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create project: {str(e)}")
        

@router.delete("/api/projects/{project_id}")
def delete_project(project_id:str,clerk_id=Depends(get_curr_user)):
    try: #first verify if project exits
        project_result=supabase.table("projects").select("*").eq("id",project_id).eq("clerk_id",clerk_id).execute()
        if not project_result.data: #if this is empty then 
            raise HTTPException(status_code=404, detail="Project not found")
        
        #if found, delete projects and all the realted table associated to it(like settings, project chats, documents,etc)
        deleted_result=supabase.table("projects").delete().eq("id",project_id).eq("clerk_id",clerk_id).execute()

        if not deleted_result.data: #if this is empty then  
            raise HTTPException(status_code=500, detail="failed to delete project")

        return{
            "success":True,
            "message":"Project deleted successfully"
        }  

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete project: {str(e)}")

@router.get("/api/projects/{project_id}")
async def get_project(project_id:str,clerk_id=Depends(get_curr_user)):
    try: #first verify if project exits
        result=supabase.table("projects").select("*").eq("id",project_id).eq("clerk_id",clerk_id).execute()
        if not result.data: #if this is empty then 
            raise HTTPException(status_code=404, detail="Project not found")
        
        return{
            "success":True,
            "message":"Project retrieved successfully",
            "data":result.data[0]
        }  

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get project: {str(e)}")

@router.get("/api/projects/{project_id}/chats")
async def get_project_chats(project_id:str,clerk_id=Depends(get_curr_user)):
    try:
        result=supabase.table("chats").select("*").eq("project_id",project_id).eq("clerk_id",clerk_id).order("created_at", desc=True).execute()
        return{
            "success":True,
            "message":"Chats retrieved successfully",
            "data":result.data or []
        }  

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chats for project: {str(e)}")

@router.get("/api/projects/{project_id}/settings")
async def get_project_settings(project_id:str,clerk_id=Depends(get_curr_user)):
    try:
        result=supabase.table("project_settings").select("*").eq("project_id",project_id).execute()
        if not result.data: #if this is empty then 
            raise HTTPException(status_code=404, detail="Settings not found")
        
        return{
            "success":True,
            "message":"Documents retrieved successfully",
            "data":result.data
        }  

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get documents for project: {str(e)}")