import sys
import os
from dotenv import load_dotenv

# Ensure src is in the python path
sys.path.append(os.path.join(os.getcwd(), "src"))

# Load environment variables
# Try loading from src/.env since that's where the user seems to have it
load_dotenv(os.path.join(os.getcwd(), "src", ".env"))
# Also try default root .env just in case
load_dotenv()

from src.intent_agent import IntentClassificationAgent
from src.planner_agent import PlannerAgent
from src.executor_agent import ExecutorAgent
from src.verifier_agent import VerifierAgent
from src.llm_service import MockLLMProvider, GeminiLLMProvider
from src.tools import ToolService

def main():
    print("Initializing Agents...")
    
    # Check for Gemini API Key
    api_key = os.getenv("GEMINI_API_KEY")
    llm_provider = None

    if api_key:
        print(" -> GEMINI_API_KEY found. Initializing Gemini LLM Provider...")
        try:
            llm_provider = GeminiLLMProvider(api_key=api_key)
        except Exception as e:
            print(f" -> Error initializing Gemini: {e}")
            print(" -> Falling back to Mock LLM.")
            llm_provider = MockLLMProvider()
    else:
        print(" -> GEMINI_API_KEY not found. Using Mock LLM.")
        print("    (To use Gemini Flash, set GEMINI_API_KEY environment variable)")
        llm_provider = MockLLMProvider()

    tools = ToolService()
    
    intent_agent = IntentClassificationAgent(llm_provider=llm_provider)
    planner_agent = PlannerAgent(llm_provider=llm_provider)
    executor_agent = ExecutorAgent(tool_service=tools)
    verifier_agent = VerifierAgent(llm_provider=llm_provider)

    # Scenarios to test
    scenarios = [
        {
            "user_messages": ["I want to file a complaint."],
            "responses": ["Water is leaking in my colony."] 
        },
        {
            "user_messages": ["Check status of CMP-1234"],
            "responses": []
        }
    ]

    print("\n--- Starting Simulation ---\n")

    for i, scenario in enumerate(scenarios):
        print(f"Scenario {i+1}:")
        conversation_state = {"current_step_index": 0} 
        
        # 1. Initial User Input
        user_input = scenario["user_messages"][0]
        print(f"User: {user_input}")

        # 2. Intent Classification
        classification = intent_agent.classify(user_input)
        intent = classification.get("intent", "OTHER")
        print(f"  -> Detected Intent: {intent}")
        conversation_state["intent"] = intent

        # 3. Plan Generation
        plan_result = planner_agent.generate_plan(intent, user_input)
        plan = plan_result.get("plan", [])
        print(f"  -> Plan: {[s['action'] for s in plan]}")

        # 4. Execution Loop
        print("  -> Execution & Verification:")
        
        # --- Helper to process step results ---
        def process_step(result, plan, intent):
             # 5. Verification
             verification = verifier_agent.verify(intent, plan, result, conversation_state)
             
             status = result.get('status')
             action = result.get('action_taken')
             
             if verification['decision'] == 'APPROVED':
                 msg = verification.get('final_message_to_user') or result.get('message_to_user')
                 print(f"     [VERIFIED] Action: {action} | Msg: {msg}")
                 return True, msg
             else:
                 print(f"     [REJECTED] Reason: {verification.get('reason')}")
                 return False, verification.get('final_message_to_user')
        # --------------------------------------

        # Step 1 execution
        result = executor_agent.execute_plan(plan, conversation_state)
        
        if result.get("updated_state"):
            conversation_state.update(result["updated_state"])
            
        success, msg = process_step(result, plan, intent)

        # If it asked for user input, simulate providing it
        if success and result['status'] == 'IN_PROGRESS' and result['action_taken'] == 'ASK_USER':
             if scenario['responses']:
                 response = scenario['responses'].pop(0)
                 print(f"User (responding): {response}")
                 conversation_state["last_user_input"] = response
                 
                 # Execute next step
                 result_2 = executor_agent.execute_plan(plan, conversation_state)
                 if result_2.get("updated_state"):
                    conversation_state.update(result_2["updated_state"])
                    
                 success_2, msg_2 = process_step(result_2, plan, intent)
                 
                 # Execute final step if needed
                 if success_2 and (result_2['status'] == 'IN_PROGRESS' or result_2['status'] == 'COMPLETED'):
                      result_3 = executor_agent.execute_plan(plan, conversation_state)
                      if result_3.get("updated_state"):
                         conversation_state.update(result_3["updated_state"])

                 if result_3['action_taken'] != 'END_EXECUTION':
                       process_step(result_3, plan, intent)
        
        print("-" * 50)

if __name__ == "__main__":
    main()
