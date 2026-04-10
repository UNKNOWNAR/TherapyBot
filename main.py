import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pipeline import TherapyPipeline
from memory import PersonalMemory
from sessions_store import list_sessions, load_session, save_session, delete_session, SESSIONS_DIR

app = FastAPI()

# Enable CORS for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the pipeline once
pipeline = TherapyPipeline()

class ChatRequest(BaseModel):
    message: str
    session_id: str
    history: list

@app.post("/chat")
async def chat(request: ChatRequest):
    try:
        # Create memory handler for this session
        memory = PersonalMemory(request.session_id)
        
        # Process through the pipeline
        result = pipeline.process_message(
            user_message=request.message,
            conversation_history=request.history,
            memory=memory
        )
        
        # Persistent storage update
        new_history = request.history + [
            {"role": "user", "content": request.message},
            {"role": "assistant", "content": result["response"]}
        ]
        save_session(request.session_id, new_history, [result["signal"]])
        
        return result
    except Exception as e:
        print(f"Error in chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/session/new")
async def create_session():
    import uuid
    session_id = uuid.uuid4().hex[:16]
    return {"session_id": session_id}

@app.get("/session/{session_id}")
async def get_session_history(session_id: str):
    history = load_session(session_id)
    if history:
        return history
    return {"session_id": session_id, "conversation_history": []}

@app.delete("/session/{session_id}")
async def delete_specific_session(session_id: str):
    try:
        delete_session(session_id)
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/reset")
async def reset_platform():
    try:
        # 1. Wipe session files
        if os.path.exists(SESSIONS_DIR):
            for f in os.listdir(SESSIONS_DIR):
                if f.endswith(".json"):
                    os.remove(os.path.join(SESSIONS_DIR, f))
        
        # 2. Wipe Long Term Memory
        memory = PersonalMemory("reset")
        try:
            memory.client.delete_collection(name=memory.collection_name)
        except:
            pass
        # Recreate fresh
        memory.client.get_or_create_collection(
            name=memory.collection_name, 
            embedding_function=memory.ef
        )
        return {"status": "reset successful"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sessions")
async def get_all_sessions():
    return list_sessions()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
