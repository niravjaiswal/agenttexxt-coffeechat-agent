from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import os
from openai import OpenAI
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import json
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Coffee Chat Planning API")

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

class ChatRequest(BaseModel):
    messages: List[str]
    message_count: int
    google_access_token: str
    google_refresh_token: Optional[str] = None
    timezone: Optional[str] = "America/New_York"

class MeetingDetails(BaseModel):
    attendees: List[str]
    date_time: str
    location: str
    emails: List[str]

@app.post("/process-chat")
async def process_coffee_chat(request: ChatRequest):
    """
    Process chat messages to extract meeting details and send calendar invites.
    Uses the user's Google OAuth token to create calendar events from their account.
    """
    try:
        # Validate message count
        if len(request.messages) != request.message_count:
            raise HTTPException(
                status_code=400,
                detail=f"Message count mismatch. Expected {request.message_count}, got {len(request.messages)}"
            )

        # Combine all messages into a single text
        combined_text = "\n".join(request.messages)

        # Call OpenAI API to extract meeting details
        meeting_details = await extract_meeting_details(combined_text)

        # Send Google Calendar invites using user's credentials
        calendar_response = await send_calendar_invites(
            meeting_details,
            request.google_access_token,
            request.google_refresh_token,
            request.timezone
        )

        return {
            "status": "success",
            "meeting_details": meeting_details,
            "calendar_invites_sent": calendar_response
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def extract_meeting_details(text: str) -> dict:
    """
    Use OpenAI to extract meeting details from chat messages.
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """You are an assistant that extracts meeting details from chat messages.
                    Extract the following information and return it as a JSON object:
                    - attendees: list of attendee names
                    - date_time: the date and time in ISO 8601 format (YYYY-MM-DDTHH:MM:SS)
                    - location: the meeting location (could be physical address or virtual link)
                    - emails: list of email addresses of attendees

                    If any information is not available, use reasonable defaults or empty lists.
                    Return ONLY valid JSON, no other text."""
                },
                {
                    "role": "user",
                    "content": f"Extract meeting details from this conversation:\n\n{text}"
                }
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )

        meeting_data = json.loads(response.choices[0].message.content)
        return meeting_data

    except Exception as e:
        raise Exception(f"Error calling OpenAI API: {str(e)}")

async def send_calendar_invites(
    meeting_details: dict,
    access_token: str,
    refresh_token: Optional[str] = None,
    timezone: str = "America/New_York"
) -> dict:
    """
    Send Google Calendar invites to all attendees using user's OAuth credentials.
    """
    try:
        # Create credentials from user's access token
        credentials = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.getenv("GOOGLE_CLIENT_ID"),
            client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
            scopes=['https://www.googleapis.com/auth/calendar']
        )

        service = build('calendar', 'v3', credentials=credentials)

        # Parse date_time and add 1 hour duration
        start_time = meeting_details.get('date_time', datetime.now().isoformat())

        # Calculate end time (1 hour after start)
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = start_dt + timedelta(hours=1)
            end_time = end_dt.isoformat()
        except:
            end_time = start_time

        # Create event
        event = {
            'summary': 'Coffee Chat',
            'location': meeting_details.get('location', 'TBD'),
            'description': f"Coffee chat with: {', '.join(meeting_details.get('attendees', []))}",
            'start': {
                'dateTime': start_time,
                'timeZone': timezone,
            },
            'end': {
                'dateTime': end_time,
                'timeZone': timezone,
            },
            'attendees': [{'email': email} for email in meeting_details.get('emails', [])],
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'email', 'minutes': 24 * 60},
                    {'method': 'popup', 'minutes': 30},
                ],
            },
        }

        # Create the event
        created_event = service.events().insert(
            calendarId='primary',
            body=event,
            sendUpdates='all'  # Send email invites to all attendees
        ).execute()

        return {
            "event_id": created_event.get('id'),
            "event_link": created_event.get('htmlLink'),
            "invites_sent_to": meeting_details.get('emails', [])
        }

    except Exception as e:
        raise Exception(f"Error sending calendar invites: {str(e)}")

@app.get("/")
async def root():
    return {"message": "Coffee Chat Planning API is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
