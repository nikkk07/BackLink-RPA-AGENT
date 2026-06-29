# Autonomous SEO RPA Agent

An enterprise-grade Robotic Process Automation (RPA) pipeline built in Python to autonomously manage the account lifecycle, validation execution, and content injection sequences across dynamic web platforms. This system completely eliminates fragile, hardcoded element selection by utilizing a local Vision-Language Model (VLM) / LLM interface to dynamically interact with the web DOM tree.

## 🚀 Key Features

* **Dynamic DOM Element Mapping:** Leverages local LLMs (`Qwen2.5-7B` / `Llama3`) via Ollama to intelligently discover login, registration, and input selectors dynamically on runtime.
* **Anti-Fingerprinting Stealth Browser:** Utilizes custom Playwright routing hooks, modified User-Agents, and randomized behavioral typing vectors to bypass standard bot-detection countermeasures.
* **Asynchronous Lifecycle Synchronization:** Uses an async execution pipeline driven by a persistent SQLite state machine tracking tasks through `Pending`, `Processing`, `Awaiting-Verification`, and `Completed` statuses.
* **Automated Email Verification Loop:** Programmatically connects to mail servers using secure IMAP channels, deploying Regular Expressions (Regex) to isolate, parse, and click account activation links automatically.

## 🛠️ Tech Stack

* **Core Architecture:** Python 3.11+, Asyncio
* **Browser Automation:** Playwright Stealth Framework
* **AI Engine:** Ollama API Interface (`qwen2.5:7b`)
* **Data Layer:** SQLite3, Pandas (Data Wrangling Engine)
* **Protocols:** IMAP, SSL/TLS, Regular Expressions

## 📦 Installation & Setup

1. Clone the repository:
   ```bash
   git clone [https://github.com/nikkk07/BackLink-RPA-AGENT.git](https://github.com/nikkk07/BackLink-RPA-AGENT.git)
   cd BackLink-RPA-AGENT