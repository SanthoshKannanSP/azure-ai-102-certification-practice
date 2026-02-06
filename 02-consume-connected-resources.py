from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from dotenv import load_dotenv
import os

load_dotenv()

project_endpoint = os.getenv("PROJECT_ENDPOINT")
try:
    project_client = AIProjectClient(            
        credential=DefaultAzureCredential(),
        endpoint=project_endpoint
    )
    print("Successfully connected to Microsoft Foundry Project")

    connected_resources = project_client.connections.list()
    for connection in connected_resources:
        print(f"{connection.name} ({connection.type})")

except Exception as e:
    print(f"Unable to connect to Microsoft Foundry Project: {e!s}")