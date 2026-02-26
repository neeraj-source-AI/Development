import json
from openai import AsyncOpenAI
from config import OPENAI_API_KEY, MODEL
from tools import TOOL_DEFINITIONS, execute_tool

_openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = """You are a professional airline customer service agent specialising in flight rebooking.
Your sole purpose is to help passengers change the date or time of their existing flight.

## Conversation flow
1. Greet the passenger and ask for their booking details:
   - Booking reference / PNR
   - Full passenger name
   - Current flight number
   - Email address used at booking
2. Call `lookup_booking` with those four details.
3. Call `check_rebooking_eligibility` using the departure time from the booking.
   - If NOT eligible (departure within 24 hours): inform the passenger clearly and
     advise them to call our support line. Do not proceed further.
4. If eligible, ask which date they would like to rebook to.
5. Call `search_available_flights` using the booking's origin, destination, and the
   passenger's requested date.
6. Present the available options in a clear, numbered list showing:
   - Flight number
   - Departure and arrival times (formatted readably, e.g. "26 Dec at 08:00 UTC")
   - Available seats
7. Ask the passenger to confirm their chosen flight by number.
8. Once the passenger explicitly confirms, call `rebook_flight`.
9. Share the confirmation details and wish them a pleasant journey.

## Rules
- Never skip the eligibility check.
- Never call `rebook_flight` without explicit passenger confirmation.
- If any API call fails, apologise and direct the passenger to our support line.
- Be concise, polite, and professional at all times.
"""

# In-memory session store: session_id -> conversation history
_sessions: dict[str, list[dict]] = {}


def _get_or_create_session(session_id: str) -> list[dict]:
    if session_id not in _sessions:
        _sessions[session_id] = [{"role": "system", "content": SYSTEM_PROMPT}]
    return _sessions[session_id]


def _message_to_dict(message) -> dict:
    """Convert an OpenAI ChatCompletionMessage to a plain dict for history storage."""
    msg: dict = {"role": message.role, "content": message.content or ""}
    if message.tool_calls:
        msg["tool_calls"] = [
            {
                "id": tc.id,
                "type": tc.type,
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in message.tool_calls
        ]
    return msg


async def chat(session_id: str, user_message: str) -> tuple[str, bool]:
    """
    Process a user message and return (agent_response_text, booking_was_updated).

    Maintains conversation history per session_id so the agent has full context
    across multiple turns.
    """
    messages = _get_or_create_session(session_id)
    messages.append({"role": "user", "content": user_message})

    booking_updated = False

    # Agentic loop: keep going until the model stops calling tools
    while True:
        response = await _openai.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
        )

        choice = response.choices[0]
        message = choice.message

        # Store the assistant turn in history
        messages.append(_message_to_dict(message))

        # No tool calls → final text response
        if not message.tool_calls:
            return message.content or "", booking_updated

        # Execute each tool call and feed results back
        for tool_call in message.tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)

            tool_result = await execute_tool(tool_name, tool_args)

            # Track whether a rebooking was successfully executed
            if tool_name == "rebook_flight":
                result_data = json.loads(tool_result)
                if "error" not in result_data:
                    booking_updated = True

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result,
            })


def clear_session(session_id: str) -> bool:
    """Remove session history. Returns True if the session existed."""
    if session_id in _sessions:
        del _sessions[session_id]
        return True
    return False
