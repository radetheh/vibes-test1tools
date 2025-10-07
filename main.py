import requests
import os

import json

def get_weather(city):
    """Fetch current weather for a city using Open-Meteo API (no API key required)."""
    # For demo, use fixed coordinates for a few cities
    city_coords = {
        "London": (51.5074, -0.1278),
        "New York": (40.7128, -74.0060),
        "Paris": (48.8566, 2.3522),
        "Berlin": (52.52, 13.4050),
        "Tokyo": (35.6895, 139.6917)
    }
    if city not in city_coords:
        return f"City '{city}' not supported. Try London, New York, Paris, Berlin, or Tokyo."
    lat, lon = city_coords[city]
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
    try:
        resp = requests.get(url)
        resp.raise_for_status()
        data = resp.json()
        weather = data.get("current_weather", {})
        temp = weather.get("temperature")
        wind = weather.get("windspeed")
        return f"Current weather in {city}: {temp}°C, wind speed {wind} km/h."
    except Exception as e:
        return f"Error fetching weather: {e}"

weather_tool_schema = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get current weather for a specific city.",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "City name (London, New York, Paris, Berlin, Tokyo)"
                }
            },
            "required": ["city"]
        }
    }
}

# Example: Connect to LMStudio local model via OpenAI-compatible API
LMSTUDIO_API_URL = os.getenv('LMSTUDIO_API_URL', 'http://127.0.0.1:1234/v1/chat/completions')

headers = {
    'Content-Type': 'application/json',
    'Authorization': f"Bearer {os.getenv('OPENAI_API_KEY', 'lmstudio-key')}"
}

def query_lmstudio(prompt, tools=None):
    payload = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }
    if tools:
        payload["tools"] = tools
    response = requests.post(LMSTUDIO_API_URL, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()

if __name__ == "__main__":
    # Example: Query LMStudio with tool support
    prompt = "would i need warm clothes in Madrid today?"
    result = query_lmstudio(prompt, tools=[weather_tool_schema])
    print("LMStudio response:", result)

    # If LMStudio requests a tool call, handle it
    choices = result.get("choices", [])
        tool_answer = None
        if choices:
            tool_calls = choices[0]["message"].get("tool_calls", [])
            for call in tool_calls:
                if call["function"] and call["function"]["name"] == "get_weather":
                    args = call["function"].get("arguments", {})
                    if isinstance(args, str):
                        args = json.loads(args)
                    city = args.get("city")
                    weather_result = get_weather(city)
                    print(f"Tool call result for city '{city}':", weather_result)
                    # Send tool result back to LMStudio for final answer
                    followup = [
                        {"role": "user", "content": prompt},
                        {"role": "tool", "tool_call_id": call["id"], "name": "get_weather", "content": weather_result}
                    ]
                    final_payload = {
                        "model": "openai/gpt-oss-20b",
                        "messages": followup
                    }
                    final_response = requests.post(LMSTUDIO_API_URL, json=final_payload, headers=headers)
                    final_response.raise_for_status()
                    final_result = final_response.json()
                    print("Final LMStudio answer:", final_result)
