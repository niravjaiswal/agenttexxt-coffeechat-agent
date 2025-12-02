from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional, Dict
import os
from openai import OpenAI
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import json
from dotenv import load_dotenv
import logging

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Coffee Chat Planning Agent for AgentText")

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# AgentText API Models
class Message(BaseModel):
    text: str
    isFromMe: bool
    sender: Optional[str]
    date: str

class AgentTextRequest(BaseModel):
    messages: List[Message]
    count: int
    integrations: Optional[Dict[str, str]] = None

class AgentTextResponse(BaseModel):
    message: str

@app.post("/agent")
async def process_coffee_chat(request: AgentTextRequest):
    """
    AgentText-compatible endpoint for coffee chat planning.

    Receives conversation context from AgentText, extracts meeting details using OpenAI,
    and creates Google Calendar invites using the user's Google Calendar integration.

    Expected integration: google_calendar (user's OAuth access token)
    """
    try:
        # Debug: Log the incoming request
        logger.info("=" * 80)
        logger.info("RECEIVED REQUEST FROM AGENTTEXT")
        logger.info("=" * 80)
        logger.info(f"Message Count: {request.count}")
        logger.info(f"Number of Messages: {len(request.messages)}")

        # Log each message
        for i, msg in enumerate(request.messages, 1):
            logger.info(f"\nMessage {i}:")
            logger.info(f"  From: {'You' if msg.isFromMe else msg.sender}")
            logger.info(f"  Text: {msg.text}")
            logger.info(f"  Date: {msg.date}")

        # Log integrations (mask the token for security)
        if request.integrations:
            logger.info(f"\nIntegrations provided: {list(request.integrations.keys())}")
            if "google_calendar" in request.integrations:
                token = request.integrations["google_calendar"]
                masked_token = f"{token[:10]}...{token[-10:]}" if len(token) > 20 else "***"
                logger.info(f"  Google Calendar token: {masked_token}")
        else:
            logger.info("\nNo integrations provided")

        logger.info("=" * 80)

        # Check if we have any messages to process
        if request.count == 0 or len(request.messages) == 0:
            return AgentTextResponse(
                message="Please mention me with some context messages! For example: '@CoffeeChatAgent 5' to include the last 5 messages."
            )

        # Check for Google Calendar integration
        if not request.integrations or "google_calendar" not in request.integrations:
            error_msg = "Please configure the Google Calendar integration to use this agent. I need access to create calendar events."
            logger.warning(f"Missing integration: {error_msg}")
            return AgentTextResponse(message=error_msg)

        google_token = request.integrations["google_calendar"]

        # Combine all messages into conversation context
        conversation_text = "\n".join([
            f"{'You' if msg.isFromMe else msg.sender or 'Other'}: {msg.text}"
            for msg in request.messages
        ])

        # Call OpenAI API to extract meeting details
        logger.info("\nCalling OpenAI to extract meeting details...")
        meeting_details = await extract_meeting_details(conversation_text)
        logger.info(f"OpenAI extracted details: {json.dumps(meeting_details, indent=2)}")

        # Validate that we found meeting details
        if not meeting_details.get('emails') or len(meeting_details.get('emails', [])) == 0:
            return AgentTextResponse(
                message="I couldn't find any email addresses in the conversation. Please make sure to mention the attendees' emails."
            )

        # Send Google Calendar invites using user's credentials
        logger.info("\nCreating Google Calendar event...")
        calendar_response = await send_calendar_invites(
            meeting_details,
            google_token,
            timezone=os.getenv("DEFAULT_TIMEZONE", "America/New_York")
        )
        logger.info(f"Calendar event created successfully: {calendar_response.get('event_id')}")

        # Format a nice response message
        attendees_str = ", ".join(meeting_details.get('attendees', []))
        location_str = meeting_details.get('location', 'TBD')
        date_time_str = meeting_details.get('date_time', 'TBD')

        response_message = (
            f"✅ Coffee chat scheduled!\n\n"
            f"📅 When: {date_time_str}\n"
            f"📍 Where: {location_str}\n"
            f"👥 With: {attendees_str}\n\n"
            f"Calendar invites sent to: {', '.join(meeting_details.get('emails', []))}\n"
            f"🔗 {calendar_response.get('event_link', '')}"
        )

        logger.info(f"\nReturning success response to user")
        return AgentTextResponse(message=response_message)

    except Exception as e:
        # Return user-friendly error message
        logger.error(f"ERROR: {str(e)}", exc_info=True)
        return AgentTextResponse(
            message=f"Sorry, I encountered an error: {str(e)}"
        )

async def extract_meeting_details(text: str) -> dict:
    """
    Use OpenAI to extract meeting details from chat messages.
    """
    try:
        response = client.chat.completions.create(
            model="gpt-4.1-nano",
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
        logger.info("Setting up Google Calendar credentials...")
        logger.info(f"  Token length: {len(access_token)}")
        logger.info(f"  Has refresh token: {refresh_token is not None}")
        logger.info(f"  Has client ID: {os.getenv('GOOGLE_CLIENT_ID') is not None}")
        logger.info(f"  Has client secret: {os.getenv('GOOGLE_CLIENT_SECRET') is not None}")

        # Create credentials from user's access token
        credentials = Credentials(
            token=access_token,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.getenv("GOOGLE_CLIENT_ID"),
            client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
            scopes=['https://www.googleapis.com/auth/calendar']
        )

        logger.info("Building Calendar API service...")
        service = build('calendar', 'v3', credentials=credentials)

        # Test: Get calendar info to verify access
        try:
            calendar = service.calendars().get(calendarId='primary').execute()
            logger.info(f"Calendar access confirmed:")
            logger.info(f"  Calendar ID: {calendar.get('id')}")
            logger.info(f"  Calendar Summary: {calendar.get('summary')}")
            logger.info(f"  Time Zone: {calendar.get('timeZone')}")
        except Exception as cal_error:
            logger.error(f"Failed to access calendar: {cal_error}")
            raise Exception(f"Cannot access Google Calendar. The token may be invalid or lack permissions: {cal_error}")

        # Parse date_time and add 1 hour duration
        start_time = meeting_details.get('date_time', datetime.now().isoformat())
        logger.info(f"Start time from OpenAI: {start_time}")

        # Calculate end time (1 hour after start)
        try:
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            end_dt = start_dt + timedelta(hours=1)
            end_time = end_dt.isoformat()
            logger.info(f"Calculated end time: {end_time}")
        except Exception as time_error:
            logger.warning(f"Error parsing time, using start time for end: {time_error}")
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

        logger.info("Event object to be created:")
        logger.info(json.dumps(event, indent=2))

        # Create the event
        logger.info("Calling Google Calendar API to insert event...")
        created_event = service.events().insert(
            calendarId='primary',
            body=event,
            sendUpdates='all'  # Send email invites to all attendees
        ).execute()

        logger.info("Event created successfully!")
        logger.info(f"  Event ID: {created_event.get('id')}")
        logger.info(f"  HTML Link: {created_event.get('htmlLink')}")
        logger.info(f"  Status: {created_event.get('status')}")
        logger.info(f"  Created: {created_event.get('created')}")
        logger.info(f"  Organizer: {created_event.get('organizer', {}).get('email')}")

        # Log full response for debugging
        logger.debug(f"Full Calendar API response: {json.dumps(created_event, indent=2, default=str)}")

        # Verification: Try to fetch the event back to confirm it exists
        try:
            logger.info("\nVerifying event exists by fetching it back...")
            verified_event = service.events().get(
                calendarId='primary',
                eventId=created_event.get('id')
            ).execute()
            logger.info(f"✓ Event verified! It exists in the calendar.")
            logger.info(f"  Verified Event Summary: {verified_event.get('summary')}")
            logger.info(f"  Verified Start Time: {verified_event.get('start', {}).get('dateTime')}")
        except Exception as verify_error:
            logger.error(f"⚠ WARNING: Event was created but cannot be verified: {verify_error}")

        return {
            "event_id": created_event.get('id'),
            "event_link": created_event.get('htmlLink'),
            "invites_sent_to": meeting_details.get('emails', [])
        }

    except Exception as e:
        logger.error(f"Google Calendar API Error: {str(e)}", exc_info=True)
        raise Exception(f"Error sending calendar invites: {str(e)}")

@app.get("/")
async def root():
    return {
        "name": "Coffee Chat Planning Agent",
        "description": "An AgentText agent that analyzes conversations to schedule coffee chats and send Google Calendar invites",
        "version": "1.0.0",
        "required_integrations": ["google_calendar"],
        "endpoint": "/agent"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
