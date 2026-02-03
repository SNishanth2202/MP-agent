
import streamlit as st
import sys
import os
import time
from dotenv import load_dotenv

# Ensure src is in the python path
if "src" not in sys.path:
    sys.path.append(os.path.join(os.getcwd(), "src"))

# Load environment variables
load_dotenv(os.path.join(os.getcwd(), "src", ".env"))
load_dotenv()

from src.intent_agent import IntentClassificationAgent
from src.planner_agent import PlannerAgent
from src.executor_agent import ExecutorAgent
from src.verifier_agent import VerifierAgent
from src.llm_service import MockLLMProvider, GroqLLMProvider
from src.tools import ToolService

st.set_page_config(page_title="Gov Service Agent", page_icon="🏛️")

st.title("🏛️ Government Service Agent")
st.caption("Powered by Multi-Agent System (Intent -> Planner -> Executor -> Verifier) using Groq")

# --- Initialization ---

@st.cache_resource
def init_agents():
    # Check for Groq API Key
    api_key = os.getenv("GROQ_API_KEY")
    llm_provider = None

    if api_key:
        try:
            llm_provider = GroqLLMProvider(api_key=api_key)
        except Exception:
            llm_provider = MockLLMProvider()
    else:
        llm_provider = MockLLMProvider()

    tools = ToolService()
    
    return (
        IntentClassificationAgent(llm_provider=llm_provider),
        PlannerAgent(llm_provider=llm_provider),
        ExecutorAgent(tool_service=tools),
        VerifierAgent(llm_provider=llm_provider)
    )

intent_agent, planner_agent, executor_agent, verifier_agent = init_agents()

# --- Session State ---

if "messages" not in st.session_state:
    st.session_state.messages = []

if "conversation_state" not in st.session_state:
    st.session_state.conversation_state = {"current_step_index": 0}

if "current_plan" not in st.session_state:
    st.session_state.current_plan = []

if "current_intent" not in st.session_state:
    st.session_state.current_intent = None

# --- UI ---

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input handling
if prompt := st.chat_input("Type your request here..."):
    # 1. Display User Message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. Processing Logic
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        # Check if we are resuming (ANSWERING a question from the agent)
        is_resuming = st.session_state.conversation_state.get("awaiting_user_input", False)

        if is_resuming:
            st.session_state.conversation_state["last_user_input"] = prompt
            # We don't re-classify or re-plan, we just execute
        else:
            # New Request
            with st.status("Thinking...", expanded=False) as status:
                status.write("Classifying Intent...")
                classification = intent_agent.classify(prompt)
                current_intent = classification.get("intent", "OTHER")
                st.session_state.current_intent = current_intent
                status.write(f"Intent detected: **{current_intent}**")
                
                # Reset State for new conversation
                st.session_state.conversation_state = {
                    "current_step_index": 0, 
                    "intent": current_intent,
                    "last_user_input": prompt
                }
                
                status.write("Generating Plan...")
                plan_result = planner_agent.generate_plan(current_intent, prompt)
                st.session_state.current_plan = plan_result.get("plan", [])
                
                status.write(f"Plan generated ({len(st.session_state.current_plan)} steps).")
                status.update(label="Planning Complete", state="complete")

        # Execution Loop
        active_execution = True
        
        while active_execution:
            # Execute step
            result = executor_agent.execute_plan(
                st.session_state.current_plan, 
                st.session_state.conversation_state
            )
            
            # Update internal state
            if result.get("updated_state"):
                st.session_state.conversation_state.update(result["updated_state"])

            # Verify
            verification = verifier_agent.verify(
                st.session_state.current_intent,
                st.session_state.current_plan,
                result,
                st.session_state.conversation_state
            )
            
            final_msg = verification.get('final_message_to_user') or result.get('message_to_user')
            decision = verification.get('decision', 'REJECTED')
            
            status_code = result.get('status')
            action = result.get('action_taken')
            
            if decision == 'APPROVED':
                # If there is a message to show, show it. 
                # Note: We might have intermediate messages (e.g. "Checking database..."). 
                # For a cleaner chat, we usually only show the "ASK_USER" or "COMPLETED" message, 
                # or significant status updates.
                
                if final_msg:
                    # Append this to the response we build up
                    full_response += f"{final_msg}\n\n"
                    message_placeholder.markdown(full_response)
                
                if status_code == 'COMPLETED':
                    active_execution = False
                    # Reset plan for next time (optional, or keep history)
                    # st.session_state.current_plan = [] 
                
                elif action == 'ASK_USER':
                    # Stop loop, wait for user input next turn
                    active_execution = False
                
                elif action == 'CALL_TOOL':
                    # Tool done, continue to next step immediately
                    time.sleep(0.5) # small UI pause
                    continue
                    
                elif action == 'ERROR':
                     active_execution = False
            else:
                # Rejected
                full_response += f"⚠️ Response blocked by Verifier: {verification.get('reason')}\n\n"
                if final_msg:
                    full_response += f"{final_msg}"
                message_placeholder.markdown(full_response)
                active_execution = False

        # Add final response to history
        st.session_state.messages.append({"role": "assistant", "content": full_response})

