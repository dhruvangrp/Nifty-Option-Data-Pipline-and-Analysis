import requests
import json

url = "https://api.openai.com/v1/chat/completions"

# You need to add your OpenAI API key here
headers = {
    "Authorization": "Bearer YOUR_API_KEY_HERE",
    "Content-Type": "application/json"
}

# The request body for chat completions
data = {
    "model": "gpt-3.5-turbo",
    "messages": [
        {"role": "user", "content": "Hello, how are you?"}
    ],
    "max_tokens": 100
}

# Use POST method instead of GET
response = requests.post(url, headers=headers, json=data)

# Check if the request was successful
if response.status_code == 200:
    print(response.json())
else:
    print(f"Error: {response.status_code}")
    print(response.text)










