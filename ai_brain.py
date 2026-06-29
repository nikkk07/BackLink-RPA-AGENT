import json
import urllib.request
import urllib.error

OLLAMA_URL = "http://localhost:11434/api/chat"

def clean_html_for_llm(html_content):
    """
    Strips away scripts, styles, and heavy clutter from the DOM,
    leaving only interactive interactive input forms, buttons, and context tags.
    This saves massive amounts of LLM context window tokens.
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html_content, "html.parser")
    
    # Remove useless heavy tags
    for tag in soup(["script", "style", "svg", "path", "head", "meta", "noscript", "header", "footer"]):
        tag.decompose()
        
    # Extract structural form and interactive layouts
    interactive_elements = []
    for elem in soup.find_all(['form', 'input', 'textarea', 'button', 'a']):
        # Clean attributes to minimize size
        attrs = {k: v for k, v in elem.attrs.items() if k in ['id', 'class', 'name', 'type', 'placeholder', 'href']}
        elem.attrs = attrs
        interactive_elements.append(str(elem))
        
    return "\n".join(interactive_elements[:150]) # Cap text to prevent token overflows

def analyze_page_elements(html_snapshot, context_mode="login"):
    """
    Sends the stripped DOM snippet to the local Ollama instance 
    and requests a deterministic JSON execution map.
    """
    cleaned_dom = clean_html_for_llm(html_snapshot)
    
    system_prompt = (
        "You are an expert RPA automation engine. Analyze the provided HTML interactive elements "
        "and isolate the exact CSS Selectors needed to perform operations. "
        "You MUST respond with raw JSON matching this structure exactly: "
        '{"username_field": "css_selector", "password_field": "css_selector", "submit_button": "css_selector"}. '
        "Do not include any Markdown, conversational prose, or backticks. Only pure valid JSON."
    )
    
    user_prompt = f"Context Execution Mode: {context_mode}\n\nHTML Code Snippet:\n{cleaned_dom}"
    
    payload = {
        "model": "qwen2.5:7b",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "stream": False,
        "options": {
            "temperature": 0.0 # Force maximum determinism
        }
    }
    
    try:
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(OLLAMA_URL, data=data, headers={'Content-Type': 'application/json'})
        
        with urllib.request.urlopen(req, timeout=30) as response:
            res_body = json.loads(response.read().decode('utf-8'))
            raw_text = res_body['message']['content'].strip()
            
            # Sanitization logic in case the LLM wrapped it in markdown code blocks
            if "```json" in raw_text:
                raw_text = raw_text.split("```json")[1].split("```")[0].strip()
            elif "```" in raw_text:
                raw_text = raw_text.split("```")[1].split("```")[0].strip()
                
            return json.loads(raw_text)
            
    except urllib.error.URLError as e:
        print(f"[X] AI Brain Error: Cannot connect to Ollama. Is it running? ({e})")
    except Exception as e:
        print(f"[X] AI Brain Parsing Error: Failed to evaluate response schema. ({e})")
        
    return {}