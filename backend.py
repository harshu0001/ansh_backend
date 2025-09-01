import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import firebase_admin
from firebase_admin import credentials, firestore, auth
from datetime import datetime
import os

app = FastAPI()


origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


MOCK_USERS = {
    "user1": {"name": "Ansh Singh", "phone": "+91-696969696"},
    "user2": {"name": "Ankit Kashyap", "phone": "+91-6699669969"},
}

# Firebase Admin SDK Initialization
try:
    cred_path = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    if cred_path and os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    else:
        # Fallback for local testing (replace with your creds)
        print("Warning: GOOGLE_APPLICATION_CREDENTIALS not found. Using mock credentials.")
        # Replace this with your actual credentials for a real deployment.
        mock_cred = {
            "type": "service_account",
            "project_id": "dummy-project-id",
            "private_key_id": "dummy-key-id",
            "private_key": "dummy-key",
            "client_email": "dummy-client-email",
            "client_id": "dummy-client-id",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_x509_cert_url": "dummy-client-cert-url"
        }
        cred = credentials.Certificate(mock_cred)
        firebase_admin.initialize_app(cred, {'databaseURL': 'https://dummy-project-id.firebaseio.com'})

    db = firestore.client()
except Exception as e:
    print(f"Failed to initialize Firebase Admin SDK: {e}")
    db = None

@app.get("/")
def read_root():
    return {"message": "Welcome to the N-Device Login API"}

# Example endpoint that would be used by Auth0 post-login hook
@app.post("/login_session")
async def login_session(request: Request):
    """
    Handles creating or updating a user's session.
    In a real app, this would be triggered by a post-login hook from Auth0.
    """
    data = await request.json()
    user_id = data.get("user_id")
    device_id = data.get("device_id")

    if not user_id or not device_id:
        return {"error": "user_id and device_id are required"}, 400

    if not db:
        return {"error": "Database not initialized"}, 500

    try:
        # Get the collection of sessions for this user
        sessions_ref = db.collection(f"artifacts/default-app-id/users/{user_id}/sessions")
        
        # Check if a session for this device already exists
        session_doc = sessions_ref.document(device_id)
        session_data = session_doc.get().to_dict()

        if session_data:
            # Session exists, just update the timestamp
            session_doc.update({"timestamp": firestore.SERVER_TIMESTAMP})
        else:
            # New session, add it
            session_doc.set({
                "timestamp": firestore.SERVER_TIMESTAMP,
                "is_active": True
            })

        return {"message": "Session created/updated successfully"}

    except Exception as e:
        print(f"Error handling login session: {e}")
        return {"error": "Internal server error"}, 500

@app.post("/logout_session")
async def logout_session(request: Request):
    """
    Handles deleting a user's session.
    """
    data = await request.json()
    user_id = data.get("user_id")
    device_id = data.get("device_id")

    if not user_id or not device_id:
        return {"error": "user_id and device_id are required"}, 400

    if not db:
        return {"error": "Database not initialized"}, 500

    try:
        session_doc = db.collection(f"artifacts/default-app-id/users/{user_id}/sessions").document(device_id)
        session_doc.delete()
        return {"message": "Session deleted successfully"}

    except Exception as e:
        print(f"Error handling logout session: {e}")
        return {"error": "Internal server error"}, 500

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
