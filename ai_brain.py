import json
import ollama

def analyze_page_elements(elements_list, task_context):
    """
    Sends the interactive web elements to the local Ollama LLM 
    and asks it to find the required inputs for registration.
    """
    
    # 1. Construct a highly specific prompt instructing the local model to output ONLY JSON
    prompt = f"""
    You are an AI web automation routing agent. Your job is to analyze a list of interactive HTML elements and identify the selectors needed to fill out a registration form.

    Target Task Goal: Register an account using Username: "{task_context['username']}" and Password: "{task_context['password']}".

    Here is the list of interactive elements found on the web page:
    {json.dumps(elements_list, indent=2)}

    Analyze the elements and identify:
    1. The element identifier for the Username/Email field.
    2. The element identifier for the Password field.
    3. The element identifier for the Submit/Register button.

    Output your response in raw JSON format matching this EXACT structure. Do not include markdown code blocks, conversational filler, or explanations.
    {{
        "username_selector": "the exact selector value",
        "password_selector": "the exact selector value",
        "submit_selector": "the exact selector value"
    }}
    """

    try:
        # 2. Call the local Ollama instance
        response = ollama.generate(
            model='qwen2.5:7b',
            prompt=prompt,
            options={
                "temperature": 0.0 # Force deterministic, logical choices instead of creative ones
            }
        )
        
        # 3. Parse and return the AI's decision
        raw_output = response['response'].strip()
        
        # Clean up common LLM markdown wrappers if the model accidentally included them
        if raw_output.startswith("```json"):
            raw_output = raw_output.replace("```json", "").replace("```", "").strip()
            
        ai_decision = json.loads(raw_output)
        return ai_decision

    except Exception as e:
        print(f"[X] AI Brain Error: Failed to parse model response. Details: {e}")
        return None
    
# Add this import to the top of your browser_agent.py script
from ai_brain import analyze_page_elements

# ... [Inside your Phase 2 browser loop, right after page.goto() succeeds] ...

print("[*] Page loaded. Extracting interactive fields for AI analysis...")

# 1. Use JavaScript execution to harvest all input fields and buttons from the webpage DOM
interactive_elements = await page.evaluate('''() => {
    const fields = [];
    document.querySelectorAll('input, button, textarea, select').forEach((el, index) => {
        fields.push({
            index: index,
            tag: el.tagName.toLowerCase(),
            type: el.type || '',
            id: el.id || '',
            name: el.name || '',
            placeholder: el.placeholder || '',
            text: el.innerText || el.value || ''
        });
    });
    return fields.filter(f => f.type !== 'hidden'); // Exclude hidden tracking tokens
}''')

# 2. Package context tokens to feed into the prompt
task_context = {
    "username": username,
    "password": password
}

# 3. Call the local AI Brain module
ai_actions = analyze_page_elements(interactive_elements, task_context)

if ai_actions:
    print(f"[✓] AI Analysis Complete. Actions Decided: {ai_actions}")
    
    # 4. Execute the AI's tactical decisions dynamically using Playwright
    try:
        # Construct dynamic CSS selector strings based on what the AI matched (ID, Name, or Attribute)
        def build_selector(data):
            if data.get('id'): return f"#{data['id']}"
            if data.get('name'): return f"[name='{data['name']}']"
            return None

        # Execute typing workflows
        # (Real world requires matching selectors cleaner, this shows the dynamic hook execution)
        print(f"[*] AI is typing username into target node...")
        # Example execution: await page.fill(ui_selector, username)
        
    except Exception as interaction_error:
        print(f"[X] Execution of AI commands failed: {interaction_error}")
else:
    print("[X] AI failed to extract recognizable registration fields from this DOM layout.")