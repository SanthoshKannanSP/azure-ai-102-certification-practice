import os
from dotenv import load_dotenv
from pathlib import Path

import json
import uuid
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.agents.models import FunctionToolDefinition, FunctionDefinition

load_dotenv()

# Create a function to submit a support ticket
def submit_support_ticket(email_address: str, description: str) -> str:
    script_dir = Path(__file__).parent  # Get the directory of the script
    ticket_number = str(uuid.uuid4()).replace('-', '')[:6]
    file_name = f"ticket-{ticket_number}.txt"
    file_path = script_dir / file_name
    text = f"Support ticket: {ticket_number}\nSubmitted by: {email_address}\nDescription:\n{description}"
    file_path.write_text(text)

    message_json = json.dumps({"message": f"Support ticket {ticket_number} submitted. The ticket file is saved as {file_name}"})
    return message_json

def execute_tool_calls(tool_calls, function_map):
    """Helper to execute tool calls and return outputs"""
    tool_outputs = []
    for tool_call in tool_calls:
        function_name = tool_call.function.name
        if function_name in function_map:
            args = json.loads(tool_call.function.arguments)
            result = function_map[function_name](**args)
            tool_outputs.append({
                "tool_call_id": tool_call.id,
                "output": result
            })
    return tool_outputs

def main(): 
    project_endpoint= os.getenv("PROJECT_ENDPOINT")
    model_deployment = os.getenv("MODEL_DEPLOYMENT")

    # Connect to the AI Project and OpenAI clients
    project_client = AIProjectClient(
        credential=DefaultAzureCredential(),
        endpoint=project_endpoint,
        api_version="2025-05-15-preview"
    )

    tool = FunctionToolDefinition(
        function=FunctionDefinition(
            name="submit_support_ticket",
            parameters={
                "type": "object",
                "properties": {
                    "email_address": {"type": "string", "description": "The user's email address"},
                    "description": {"type": "string", "description": "A description of the technical issue"},
                },
                "required": ["email_address", "description"],
                "additionalProperties": False,
            },
            description="Submit a support ticket for a technical issue"
        )
    )

    available_functions = {
        "submit_support_ticket": submit_support_ticket
    }
    

    # Define an agent that uses the CodeInterpreterTool
    agent = project_client.agents.create_agent(
        name="support-agent",
        model=model_deployment,
        instructions="""You are a technical support agent.
            When a user has a technical issue, you get their email address and a description of the issue.
            Then you use those values to submit a support ticket using the function available to you.
            If a file is saved, tell the user the file name.""",
        tools=[tool]
    )
    print(f"Using agent: {agent.name}")

    # Create a conversation for the chat session
    thread = project_client.agents.threads.create(body={})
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
        run = project_client.agents.runs.create(
            thread_id=thread.id,
            agent_id=agent.id
        )
        
        # Check the run status
        while run.status in ["queued", "in_progress", "requires_action"]:
            run = project_client.agents.runs.get(
                thread_id=thread.id,
                run_id=run.id
            )

            # If the run requires action (function call)
            if run.status == "requires_action":
                tool_outputs = execute_tool_calls(
                    run.required_action.submit_tool_outputs.tool_calls,
                    available_functions
                )
            
                # Submit the tool outputs back to the agent
                run = project_client.agents.runs.submit_tool_outputs(
                    thread_id=thread.id,
                    run_id=run.id,
                    tool_outputs=tool_outputs
                )
            # Add a small delay to avoid hammering the API
            import time
            time.sleep(0.5)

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
                    print(f"Agent: {content.text.value}")
                break

     # Clean up
    project_client.agents.threads.delete(thread_id=thread.id)
    print("Thread deleted")

    project_client.agents.delete_agent(agent_id=agent.id)
    print("Agent deleted")

if __name__ == '__main__': 
    main()