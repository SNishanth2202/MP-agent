
import sys
import os
import json
from dotenv import load_dotenv

# Ensure src is in the python path
sys.path.append(os.path.join(os.getcwd(), "src"))

# Load environment variables
load_dotenv(os.path.join(os.getcwd(), "src", ".env"))
load_dotenv() # Fallback

from src.intent_agent import IntentClassificationAgent
from src.planner_agent import PlannerAgent
from src.executor_agent import ExecutorAgent
from src.verifier_agent import VerifierAgent
from src.llm_service import MockLLMProvider, GroqLLMProvider
from src.tools import ToolService

def main():
    print("Initializing Agents...")
    
    # Check for Groq API Key
    api_key = os.getenv("GROQ_API_KEY")
    llm_provider = None

    if api_key:
        print(" -> GROQ_API_KEY found. Initializing Groq LLM Provider...")
        try:
            llm_provider = GroqLLMProvider(api_key=api_key)
        except Exception as e:
            print(f" -> Error initializing Groq: {e}")
            print(" -> Falling back to Mock LLM.")
            llm_provider = MockLLMProvider()
    else:
        print(" -> GROQ_API_KEY not found. Using Mock LLM.")
        llm_provider = MockLLMProvider()

    tools = ToolService()
    
    intent_agent = IntentClassificationAgent(llm_provider=llm_provider)
    planner_agent = PlannerAgent(llm_provider=llm_provider)
    executor_agent = ExecutorAgent(tool_service=tools)
    verifier_agent = VerifierAgent(llm_provider=llm_provider)

    print("\n" + "="*50)
    print(" GOVERNMENT SERVICE AGENT (CLI)")
    print(" Type 'exit' or 'quit' to ensure the session.")
    print("="*50 + "\n")

    conversation_state = {"current_step_index": 0}
    current_plan = []
    current_intent = None
    first_turn = True

    while True:
        try:
            user_input = input("You: ").strip()
        except EOFError:
            break

        if not user_input:
            continue
            
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        # Check if we are in the middle of a plan (expecting user input)
        is_resuming = conversation_state.get("awaiting_user_input", False)

        if is_resuming:
            # We are resuming an existing plan with new input
            conversation_state["last_user_input"] = user_input
            print(f"  [System] Received input for step {conversation_state.get('current_step_index') + 1}...")
        else:
            # Start of a new flow
            print("  [System] Classifying Intent...")
            classification = intent_agent.classify(user_input)
            current_intent = classification.get("intent", "OTHER")
            print(f"  [Intent] {current_intent} (Confidence: {classification.get('confidence')})")

            conversation_state = {
                "current_step_index": 0, 
                "intent": current_intent,
                "last_user_input": user_input
            }
            
            print("  [System] Generating Plan...")
            plan_result = planner_agent.generate_plan(current_intent, user_input)
            current_plan = plan_result.get("plan", [])
            
            if not current_plan:
                 print("  [Agent] I'm sorry, I didn't understand how to proceed with that request.")
                 continue

            print(f"  [Plan] Generated {len(current_plan)} steps.")


        # --- Execution Loop ---
        # We loop until we either need user input (ASK_USER) or we finish (COMPLETED).
        
        while True:
            # Execute one step (or continue plan)
            result = executor_agent.execute_plan(current_plan, conversation_state)
            
            # Update state if returned
            if result.get("updated_state"):
                conversation_state.update(result["updated_state"])

            # Verify the result
            verification = verifier_agent.verify(current_intent, current_plan, result, conversation_state)
            
            final_msg = verification.get('final_message_to_user') or result.get('message_to_user')
            decision = verification.get('decision')
            
            if decision == 'APPROVED':
                # Show message to user
                if final_msg:
                    print(f"Agent: {final_msg}")
                
                status = result.get('status')
                action = result.get('action_taken')
                
                if status == 'COMPLETED':
                    # Plan is done
                    print("  [System] Plan Completed.")
                    # Reset generic state for next fresh request, though we keep history if we wanted to be smarter
                    current_plan = []
                    conversation_state = {"current_step_index": 0}
                    break # Break inner loop, wait for new user input
                
                elif action == 'ASK_USER':
                    # Agent needs input, so we break inner loop and wait for outer loop input
                    break
                
                elif action == 'CALL_TOOL':
                     # Tool was called successfully, we should probably auto-advance to next step 
                     # unless the plan says otherwise. The loop continues typically.
                     # However, execute_plan increments index, so next call handles next step.
                     continue
                
                elif action == 'ERROR':
                     print("  [System] Error encountered during execution.")
                     break
                     
            else:
                # Rejected or Needs Clarification
                print(f"  [System] Response Rejected: {verification.get('reason')}")
                print(f"Agent: {final_msg}")
                # If rejected, usually we stop or ask user to rephrase.
                # Use simple logic: break and wait for user.
                break

if __name__ == "__main__":
    main()
