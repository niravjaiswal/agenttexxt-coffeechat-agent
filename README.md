# Coffee Chat Planning Agent for AgentText

An AgentText-compatible agent that analyzes iMessage conversations to automatically schedule coffee chats and send Google Calendar invites.

## Features

- **Conversation Analysis**: Uses OpenAI GPT-4.1 Nano to extract meeting details from natural conversations
- **Smart Extraction**: Automatically identifies:
  - Attendee names
  - Date and time
  - Location (physical or virtual)
  - Email addresses
- **Calendar Integration**: Creates Google Calendar events from the user's own calendar
- **AgentText Compatible**: Follows the AgentText API specification for seamless integration

## How It Works

1. User mentions the agent in an iMessage conversation: `@CoffeeChatAgent 5`
2. Agent receives the last 5 messages from AgentText
3. OpenAI analyzes the conversation to extract meeting details
4. Agent creates a Google Calendar event using the user's account
5. Calendar invites are automatically sent to all attendees
6. User receives a confirmation message with event details

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# Required: OpenAI API key
OPENAI_API_KEY=your_openai_api_key_here

# Optional: For token refresh support
GOOGLE_CLIENT_ID=your_google_client_id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your_google_client_secret

# Optional: Default timezone for calendar events
DEFAULT_TIMEZONE=America/New_York
```

### 3. Get Your OpenAI API Key

1. Go to https://platform.openai.com/api-keys
2. Create a new API key
3. Add it to your `.env` file

### 4. Run the Application

**Quick Start (Port 6767):**
```bash
python run.py
```

**Or manually with uvicorn:**
```bash
uvicorn main:app --host 0.0.0.0 --port 6767 --reload
```

The API will be available at `http://localhost:6767`

For production deployment on a different port, use:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## AgentText Integration

### Required Integration

This agent requires the **Google Calendar** integration to be configured in AgentText.

- **Integration Name**: `google_calendar`
- **Type**: OAuth2 Access Token
- **Scope**: `https://www.googleapis.com/auth/calendar`

### Registering Your Agent in AgentText

1. Open AgentText Developer Console
2. Create a new agent with these details:
   - **Name**: Coffee Chat Agent
   - **Endpoint**: `https://your-domain.com/agent`
   - **Required Integrations**: `google_calendar`
   - **Description**: "Analyzes conversations to schedule coffee chats and send calendar invites"

3. Users will need to configure their Google Calendar integration in AgentText

## API Specification

### Endpoint

```
POST /agent
```

### Request Format (AgentText Standard)

```json
{
  "messages": [
    {
      "text": "Want to grab coffee tomorrow at 2pm?",
      "isFromMe": false,
      "sender": "Alice",
      "date": "2024-01-15T10:00:00Z"
    },
    {
      "text": "Sure! Let's meet at Blue Bottle. I'll invite bob@example.com",
      "isFromMe": true,
      "sender": "You",
      "date": "2024-01-15T10:05:00Z"
    }
  ],
  "count": 2,
  "integrations": {
    "google_calendar": "ya29.a0ARrdaM..."
  }
}
```

### Response Format (AgentText Standard)

```json
{
  "message": "✅ Coffee chat scheduled!\n\n📅 When: 2024-01-16T14:00:00\n📍 Where: Blue Bottle\n👥 With: Alice\n\nCalendar invites sent to: bob@example.com\n🔗 https://calendar.google.com/..."
}
```

## Usage Examples

### Example 1: Scheduling a Coffee Chat

**Conversation in iMessage:**
```
Alice: Hey! Want to grab coffee next Tuesday at 2pm?
You: Sure! How about Blue Bottle on Market St?
Alice: Perfect! Can you invite john@example.com and sarah@example.com?
You: @CoffeeChatAgent 3
```

**Agent Response:**
```
✅ Coffee chat scheduled!

📅 When: 2025-12-03T14:00:00
📍 Where: Blue Bottle on Market St
👥 With: Alice

Calendar invites sent to: john@example.com, sarah@example.com
🔗 https://calendar.google.com/calendar/event?eid=...
```

### Example 2: No Email Addresses Found

**User:** `@CoffeeChatAgent 5`

**Agent Response:**
```
I couldn't find any email addresses in the conversation. Please make sure to mention the attendees' emails.
```

### Example 3: No Context Provided

**User:** `@CoffeeChatAgent`

**Agent Response:**
```
Please mention me with some context messages! For example: '@CoffeeChatAgent 5' to include the last 5 messages.
```

## Testing

### Testing with curl

```bash
curl -X POST "http://localhost:6767/agent" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {
        "text": "Want to grab coffee tomorrow at 2pm at Starbucks?",
        "isFromMe": false,
        "sender": "Alice",
        "date": "2024-01-15T10:00:00Z"
      },
      {
        "text": "Sure! I will invite bob@example.com",
        "isFromMe": true,
        "sender": "You",
        "date": "2024-01-15T10:05:00Z"
      }
    ],
    "count": 2,
    "integrations": {
      "google_calendar": "ya29.a0ARrdaM..."
    }
  }'
```

### Getting a Test Google Access Token

Use the helper script to get a token for testing:

```bash
python get_google_token.py
```

Or use the OAuth 2.0 Playground:
1. Go to https://developers.google.com/oauthplayground/
2. Select "Google Calendar API v3"
3. Authorize and get your access token

## Deployment

### Deploy to Railway, Render, or Heroku

1. Push your code to GitHub
2. Connect your repository to your hosting platform
3. Set environment variables:
   - `OPENAI_API_KEY`
   - `GOOGLE_CLIENT_ID` (optional)
   - `GOOGLE_CLIENT_SECRET` (optional)
   - `DEFAULT_TIMEZONE` (optional)
4. Deploy!

### Using ngrok for Local Testing

```bash
# Install ngrok
brew install ngrok

# Start your API
python run.py

# In another terminal, expose it
ngrok http 6767
```

Use the ngrok URL as your agent endpoint in AgentText.

## API Endpoints

### `POST /agent`
Main AgentText endpoint for processing coffee chat requests.

### `GET /`
Returns agent information and metadata.

**Response:**
```json
{
  "name": "Coffee Chat Planning Agent",
  "description": "An AgentText agent that analyzes conversations to schedule coffee chats and send Google Calendar invites",
  "version": "1.0.0",
  "required_integrations": ["google_calendar"],
  "endpoint": "/agent"
}
```

### `GET /health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy"
}
```

## Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | - | Your OpenAI API key |
| `GOOGLE_CLIENT_ID` | No | - | Google OAuth client ID (for refresh tokens) |
| `GOOGLE_CLIENT_SECRET` | No | - | Google OAuth client secret (for refresh tokens) |
| `DEFAULT_TIMEZONE` | No | `America/New_York` | Default timezone for calendar events |

### OpenAI Model

The agent uses `gpt-4.1-nano` for maximum cost efficiency and speed. You can change this in [main.py](main.py:149):

```python
model="gpt-4.1-nano",  # Change to "gpt-4o-mini" or "gpt-4o" for better accuracy
```

## Security Considerations

- ✅ **HTTPS Required**: Always use HTTPS in production
- ✅ **Token Security**: Access tokens are never logged or stored
- ✅ **Short-lived Tokens**: Google access tokens expire after ~1 hour
- ✅ **No Data Storage**: Agent doesn't store any conversation data
- ⚠️ **Rate Limiting**: Consider adding rate limiting for production
- ⚠️ **Input Validation**: All inputs are validated before processing

## Troubleshooting

### Agent Not Responding

**Issue**: AgentText shows no response from agent

**Solutions**:
- Check that your API is publicly accessible (use ngrok for local testing)
- Verify the endpoint URL is correct (`/agent`)
- Check server logs for errors
- Test the endpoint directly with curl

### "Please configure the Google Calendar integration"

**Issue**: Agent asks for Google Calendar integration

**Solutions**:
- Make sure you've configured the `google_calendar` integration in AgentText
- Verify the user has authorized Google Calendar access
- Check that the access token is being sent in the request

### "I couldn't find any email addresses"

**Issue**: Agent can't find emails in the conversation

**Solutions**:
- Make sure email addresses are explicitly mentioned in the messages
- Include more context messages (e.g., `@CoffeeChatAgent 10` instead of `@CoffeeChatAgent 3`)
- Verify the conversation actually contains email addresses

### OpenAI API Errors

**Issue**: Errors related to OpenAI API

**Solutions**:
- Verify your `OPENAI_API_KEY` is set correctly
- Check you have sufficient OpenAI API credits
- Review OpenAI API status page for outages

### Calendar Event Not Created

**Issue**: Agent responds but no calendar event appears

**Solutions**:
- Verify the Google access token is valid (tokens expire after ~1 hour)
- Check that the user has granted calendar access permissions
- Review server logs for Google Calendar API errors

## Interactive API Documentation

Once the server is running, visit:
- **Swagger UI**: `http://localhost:6767/docs`
- **ReDoc**: `http://localhost:6767/redoc`

## License

MIT

## Support

For issues or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Review server logs for errors
3. Test with the `/health` endpoint to verify the service is running
4. Create an issue on GitHub

## Future Enhancements

Potential features for future versions:
- Support for recurring coffee chats
- Custom meeting duration
- Integration with other calendar services (Outlook, Apple Calendar)
- Meeting location suggestions based on attendee locations
- Automatic follow-up reminders
