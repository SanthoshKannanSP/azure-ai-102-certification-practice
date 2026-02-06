from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from dotenv import load_dotenv
import os

load_dotenv()

project_endpoint = os.getenv("PROJECT_ENDPOINT")
deployment = os.getenv("MODEL_DEPLOYMENT")
api_version = os.getenv("API_VERSION")

try:
    project_client = AIProjectClient(            
        credential=DefaultAzureCredential(),
        endpoint=project_endpoint
    )
    print("Successfully connected to Microsoft Foundry Project")

    # Get a chat client
    chat_client = project_client.get_openai_client(api_version=api_version)
    user_prompt = input("Enter a question:")

    response = chat_client.chat.completions.create(
        model=deployment,
        messages=[
            {"role": "system", "content": "You are a helpful AI assistant."},
            {"role": "user", "content": user_prompt}
        ]
    )
    print(response.choices[0].message.content)

except Exception:
    print("Unable to connect to Microsoft Foundry Project")