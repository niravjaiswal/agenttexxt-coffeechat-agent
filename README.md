# Coffee Chat Planning API

A FastAPI application that processes chat messages to extract meeting details using OpenAI and automatically sends Google Calendar invites from the user's own Google account.

## Features

- Accepts a list of chat messages via POST request
- Uses OpenAI GPT-4 to extract:
  - Attendee names
  - Date and time
  - Location (physical or virtual)
  - Email addresses
- Automatically creates and sends Google Calendar invites to all attendees
- Calendar invites are sent from the user's own Google account (not a service account)

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your actual values:
- `OPENAI_API_KEY`: Your OpenAI API key from https://platform.openai.com/api-keys
- `GOOGLE_CLIENT_ID`: (Optional) Your Google OAuth client ID - only needed if you want to support refresh tokens
- `GOOGLE_CLIENT_SECRET`: (Optional) Your Google OAuth client secret - only needed if you want to support refresh tokens

### 3. Set Up Google OAuth2

#### Option A: For Testing (Quick Start)

Use the included helper script to get your access token:

```bash
python get_google_token.py
```

This will:
1. Open a browser for you to authorize the app
2. Print your access token to use in API requests
3. Optionally save the refresh token for long-term use

#### Option B: For Production (Full OAuth Flow)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the Google Calendar API:
   - Go to "APIs & Services" > "Library"
   - Search for "Google Calendar API"
   - Click "Enable"
4. Create OAuth 2.0 credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Choose "Web application" or "Desktop app"
   - Add authorized redirect URIs (e.g., `http://localhost:8080`)
   - Save the Client ID and Client Secret to your `.env` file
5. Implement OAuth flow in your frontend to get user access tokens

### 4. Run the Application

```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

## API Usage

### Process Coffee Chat

**Endpoint:** `POST /process-chat`

**Request Body:**
```json
{
  "messages": [
    "Hey! Want to grab coffee next Tuesday at 2pm?",
    "Sure! How about meeting at Blue Bottle on Market St?",
    "Perfect! I'll invite john@example.com and sarah@example.com too"
  ],
  "message_count": 3,
  "google_access_token": "ya29.a0ARrdaM...",
  "google_refresh_token": "1//0g...",
  "timezone": "America/New_York"
}
```

**Parameters:**
- `messages`: List of chat messages to process
- `message_count`: Number of messages (must match the length of messages array)
- `google_access_token`: The user's Google OAuth access token (required)
- `google_refresh_token`: The user's Google OAuth refresh token (optional)
- `timezone`: Timezone for the calendar event (optional, defaults to "America/New_York")

**Response:**
```json
{
  "status": "success",
  "meeting_details": {
    "attendees": ["John", "Sarah"],
    "date_time": "2025-12-03T14:00:00",
    "location": "Blue Bottle on Market St",
    "emails": ["john@example.com", "sarah@example.com"]
  },
  "calendar_invites_sent": {
    "event_id": "abc123...",
    "event_link": "https://calendar.google.com/...",
    "invites_sent_to": ["john@example.com", "sarah@example.com"]
  }
}
```

### Health Check

**Endpoint:** `GET /health`

**Response:**
```json
{
  "status": "healthy"
}
```

## Getting Your Google Access Token

### Quick Method (For Testing)

Use the included helper script:

```bash
python get_google_token.py
```

Follow the prompts to authenticate and get your token.

### Manual Method

You can also get a temporary access token using OAuth 2.0 Playground:

1. Go to https://developers.google.com/oauthplayground/
2. Click the gear icon (Settings) in the top right
3. Check "Use your own OAuth credentials"
4. Enter your Client ID and Client Secret
5. In Step 1, select "Google Calendar API v3" and the scope: `https://www.googleapis.com/auth/calendar`
6. Click "Authorize APIs"
7. Sign in with your Google account
8. In Step 2, click "Exchange authorization code for tokens"
9. Copy the "Access token" value

Note: Access tokens expire after 1 hour. For production use, implement proper OAuth flow with refresh tokens.

## Testing with curl

```bash
curl -X POST "http://localhost:8000/process-chat" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      "Hey! Want to grab coffee next Tuesday at 2pm?",
      "Sure! How about meeting at Blue Bottle on Market St?",
      "Perfect! I will invite john@example.com and sarah@example.com"
    ],
    "message_count": 3,
    "google_access_token": "ya29.a0ARrdaM...",
    "timezone": "America/Los_Angeles"
  }'
```

## Notes

- The API uses GPT-4o-mini for cost efficiency. You can change the model in [main.py](main.py:67)
- Calendar events are created with 1 hour duration by default
- Calendar invites are sent from the user's Google account (the one that authorized the access token)
- Access tokens expire after ~1 hour. For production, implement token refresh logic
- The user must grant calendar access when authorizing

## Interactive API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Security Considerations

- Never commit `.env` files or access tokens to version control
- Access tokens should be transmitted securely (HTTPS in production)
- Consider implementing rate limiting for production use
- Store refresh tokens securely (encrypted database, not in code)
