import os
from dotenv import load_dotenv
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import CodeInterpreterToolDefinition
load_dotenv()

def main(): 
    project_endpoint= os.getenv("PROJECT_ENDPOINT")
    model_deployment = os.getenv("MODEL_DEPLOYMENT")

    # Display the data to be analyzed
    script_dir = Path(__file__).parent  # Get the directory of the script
    file_path = script_dir / 'data.txt'

    with file_path.open('r') as file:
        data = file.read() + "\n"
        print(data)

    # Connect to the AI Project and OpenAI clients
    project_client = AIProjectClient(
        credential=DefaultAzureCredential(),
        endpoint=project_endpoint,
        api_version="2025-05-15-preview"
    )

    # Upload the data file and create a CodeInterpreterTool
    file = project_client.agents.files.upload_and_poll(
        file=open(file_path, "rb"), purpose="assistants"
    )
    print(f"Uploaded {file.filename}")

    code_interpreter = CodeInterpreterToolDefinition()
    

    # Define an agent that uses the CodeInterpreterTool
    agent = project_client.agents.create_agent(
        name="data-agent",
        model=model_deployment,
        instructions="You are an AI agent that analyzes the data in the file that has been uploaded. Use Python to calculate statistical metrics as necessary.",
        tools=[code_interpreter]
    )
    print(f"Using agent: {agent.name}")

    # Create a conversation for the chat session
    thread = project_client.agents.threads.create(body={
        "tool_resources": {
                "code_interpreter": {
                    "file_ids": [file.id]
                }
            }
    })
    print(f"Created thread: {thread.id}")

    # Loop until the user types 'quit'
    while True:
        # Get input text
        user_prompt = input("Enter a prompt (or type 'quit' to exit): ")
        if user_prompt.lower() == "quit":
            break
        if len(user_prompt) == 0:
            print("Please enter a prompt.")
            continue

        # Send a prompt to the agent
        project_client.agents.messages.create(
            thread_id=thread.id,
            body={
                "role": "user",
                "content": user_prompt
            }
        )

        # Check the response status for failures
        run = project_client.agents.runs.create_and_process(
            thread_id=thread.id,
            agent_id=agent.id
        )
        
        # Check the run status
        if run.status == "failed":
            print(f"Run failed: {run.last_error}")
            continue

        # Get the messages from the thread
        messages = project_client.agents.messages.list(
            thread_id=thread.id
        )

        # Get the last assistant message (messages are in reverse chronological order)
        for msg in messages:
            if msg.role == "assistant":
                # Get the text content from the message
                for content in msg.content:
                    print(f"Agent: {content}")
                break

     # Clean up
    project_client.agents.threads.delete(thread_id=thread.id)
    print("Thread deleted")

    project_client.agents.delete_agent(agent_id=agent.id)
    print("Agent deleted")

if __name__ == '__main__': 
    main()