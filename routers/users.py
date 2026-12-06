from fastapi import FastAPI, HTTPException, APIRouter
from supabase import create_client,Client
from database import supabase

router=APIRouter(
    tags=["users"]
)

@router.post("/create-user")
async def clerk_webhook(webhook_data: dict):
    """
    handle clerk user.create webhook event
    logical flow:
    1.validate webhook
    2.check event type
    3.extract and validate clerkid
    4.check for duplicate users
    5.create new user in db
    5.return success response
    """
    try:
        # Step 1: Validate webhook payload structure
        if not isinstance(clerk_webhook, dict): ## insnstance checks if our our input clerk_webhook is dictionary or not
            raise HTTPException(
                status_code=400, 
                detail="Invalid webhook payload format"
                    )

        # Step 2: Check event type
        """Webhook providers like Clerk treat a 200 OK response as "received, do not retry," 
        whereas any 4xx/5xx error triggers automatic retries and can eventually disable your endpoint. 
        Returning "success": True for ignored events (like user.updated) tells Clerk that your server
        received the event and intentionally skipped it, preventing wasted retry loops. This is the 
        same reason Step 5 returns success when a user already exists, keeping the webhook idempotent."""
        event_type = clerk_webhook.get("type")
        if event_type != "user.created": # Return success for other events (don't retry)
            return {
                "success": True,
                "message": f"Event type '{event_type}' ignored"
            }
        # Step 3: Extract and validate user data
        user_data = clerk_webhook.get("data")
        if not user_data or not isinstance(user_data, dict):
            raise HTTPException(
                status_code=400,
                detail="Missing or invalid user data in webhook payload"
            )
        
        # Step 4: Extract and validate clerk_id
        clerk_id = user_data.get("id")
        if not clerk_id or not isinstance(clerk_id, str):
            raise HTTPException(
                status_code=400, 
                detail="Missing or invalid clerk_id in user data"
            )

        # Step 5: Check if user already exists (webhook idempotency)
        existing_user = (
            supabase.table("users")
            .select("clerk_id")
            .eq("clerk_id", clerk_id)
            .execute()
        )
        
        if existing_user.data:
            # User already exists - return success (don't retry webhook)
            return {
                "success": True,
                "message": "User already exists",
                "clerk_id": clerk_id
            }

        # Step 6: Create new user in database
        result = supabase.table("users").insert({
            "clerk_id": clerk_id
        }).execute()
        
        # Step 7: Verify insertion was successful
        if not result.data:
            raise HTTPException(
                status_code=500, 
                detail="Failed to create user in database"
            )
        
        return {
            "success": True,
            "message": "User created successfully",
            "user": result.data[0]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Only catch unexpected exceptions (database errors, network errors, etc.)
        raise HTTPException(
            status_code=500,
            detail=f"An internal server error occurred while processing webhook: {str(e)}"
        )

       