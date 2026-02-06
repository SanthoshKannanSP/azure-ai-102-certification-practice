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

    deployments = project_client.deployments.list()
    for deployment in deployments:
        print(deployment)
except Exception:
    print("Unable to connect to Microsoft Foundry Project")