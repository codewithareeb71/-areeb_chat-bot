# Miti_Chat AI

A professional AI chatbot application powered by Ollama and Llama 3, built with Python and PyQt6.

## Features

### AI Capabilities
- Ollama Integration with multiple model support
- Llama 3, Code Llama, Mistral, Mixtral, and more
- Dynamic model switching
- Code generation, debugging, explanation, and optimization
- File analysis (PDF, DOCX, Excel, images via OCR)
- Drag and drop file support
- Copy, regenerate, and stop generation
- Conversation and long-term memory

### User System
- Registration, login, and logout
- Password hashing and secure authentication
- Forgot password and password reset
- Remember me functionality
- User profiles with avatars
- Theme preferences (dark/light)

### Chat Interface
- Modern ChatGPT-like UI
- Multi-session chat management
- Chat history with search
- Pin, rename, and delete chats
- Markdown rendering with syntax highlighting
- Code blocks with copy functionality
- Typing indicators and timestamps
- Chat export (TXT, JSON, Markdown)

### Workspace
- Code editor with syntax highlighting
- Python code execution
- Output console

## Installation

### Prerequisites

1. **Python 3.10+** installed on your system
2. **Ollama** installed and running (https://ollama.ai)
3. At least one Ollama model pulled (e.g., `ollama pull llama3`)

### Setup

1. Clone or download the project:
```bash
cd Miti_Chat
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install optional dependencies for file analysis:
```bash
pip install PyPDF2 python-docx openpyxl pytesseract Pillow
```

5. Run the application:
```bash
python main.py
```

### OCR Setup (Optional)
To use image OCR functionality, install Tesseract:
- **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki
- **Linux**: `sudo apt install tesseract-ocr`
- **Mac**: `brew install tesseract`

## Usage

1. Launch the application
2. Create an account or sign in
3. Start chatting with the AI
4. Use the sidebar to manage chats
5. Use the workspace for code execution
6. Attach files for analysis

## Project Structure

```
Miti_Chat/
├── main.py              # Application entry point
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── database/           # Database layer
│   ├── database.py     # Connection, migrations, backup
│   └── models.py       # ORM models
├── auth/               # Authentication
│   └── auth_manager.py # Login, register, sessions
├── ai/                 # AI Integration
│   ├── ollama_client.py # Ollama API client
│   └── context_engine.py # Context management
├── services/           # Business logic
│   ├── file_service.py  # File handling
│   └── export_service.py # Export functionality
├── memory/             # Memory system
│   └── memory_manager.py
├── settings/           # Configuration
│   └── settings_manager.py
├── ui/                 # User interface
│   ├── theme_manager.py
│   ├── styles.py
│   ├── main_window.py
│   ├── auth_window.py
│   ├── chat_widget.py
│   ├── sidebar_widget.py
│   ├── workspace_widget.py
│   ├── profile_window.py
│   ├── settings_window.py
│   └── components/
│       ├── chat_bubble.py
│       ├── code_block.py
│       ├── typing_indicator.py
│       └── markdown_renderer.py
├── assets/             # Static resources
├── exports/            # Exported chats
├── logs/               # Application logs
└── uploads/            # Uploaded files
```

## Technologies

- **Python** - Core programming language
- **PyQt6** - Desktop GUI framework
- **Ollama** - Local AI inference engine
- **Llama 3** - Default AI model
- **SQLite** - Local database
- **Requests** - HTTP client for Ollama API

## License

MIT License
